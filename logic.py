import json
from google import genai
from google.genai import types

async def analyze_intent(client: genai.Client, query: str, faq_index: list) -> dict:
    """
    Uses Gemini to classify intent and determine if RAG is needed.
    """
    
    # Create a string representation of the available knowledge
    index_str = "\n".join([f"ID: {f['id']} | Cat: {f['category']} | Q: {f['question']}" for f in faq_index])
    
    prompt = f"""
    You are the routing system for a customer support AI.
    
    Current Knowledge Base Index:
    {index_str}
    
    User Query: "{query}"
    
    Analyze the query and determine:
    1. The user's intent.
    2. Whether we need to look up facts in the knowledge base (requiresRAG).
    3. Which specific FAQ IDs are relevant.
    """
    
    # We enforce a JSON schema for structured output
    analysis_schema = {
        "type": types.Type.OBJECT,
        "properties": {
            "intent": {"type": types.Type.STRING},
            "confidence": {"type": types.Type.NUMBER},
            "requiresRAG": {"type": types.Type.BOOLEAN},
            "relevantFAQIds": {
                "type": types.Type.ARRAY,
                "items": {"type": types.Type.INTEGER} 
            },
            "reasoning": {"type": types.Type.STRING}
        },
        "required": ["intent", "confidence", "requiresRAG", "relevantFAQIds"]
    }
    
    response = client.models.generate_content(
        model='gemini-2.5-flash',
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=analysis_schema,
            temperature=0.1
        )
    )
    
    return json.loads(response.text)

async def generate_response(client: genai.Client, query: str, analysis: dict, context_docs: list) -> str:
    """
    Generates the final natural language response using context.
    """
    
    context_text = ""
    if context_docs:
        context_text = "RETRIEVED KNOWLEDGE:\n" + "\n".join(
            [f"Q: {doc.question}\nA: {doc.answer}" for doc in context_docs]
        )
        
    prompt = f"""
    You are a helpful Support Assistant.
    
    User Query: "{query}"
    Intent detected: {analysis.get('intent')}
    
    {context_text}
    
    Instructions:
    - Answer the user politely.
    - STRICTLY use the provided Retrieved Knowledge if available.
    - If the answer is not in the knowledge base and the query is specific, apologize.
    """
    
    response = client.models.generate_content(
        model='gemini-2.5-flash',
        contents=prompt
    )
    
    return response.text
