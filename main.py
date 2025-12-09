
import os
from contextlib import asynccontextmanager
from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from pydantic import BaseModel
from dotenv import load_dotenv
from google import genai

# Ensure these imports match your file structure
from database import get_db, init_db, FAQ
import logic

# Load environment variables
load_dotenv()

# Request/Response Models
class QueryRequest(BaseModel):
    query: str

class QueryResponse(BaseModel):
    answer: str
    intent: str
    confidence: float
    rag_used: bool

# FIX: Use lifespan context manager instead of on_event("startup")
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: Initialize DB
    print("Initializing Database...")
    init_db()
    yield
    # Shutdown logic (if needed)
    print("Shutting down...")

# Initialize FastAPI with lifespan
app = FastAPI(
    title="NeuroSupport AI",
    description="Customer Support AI with Intent Classification & RAG",
    version="1.0.0",
    lifespan=lifespan 
)

# Enable CORS for frontend communication
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, replace with specific frontend URL
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize the Gemini Client
api_key = os.environ.get("API_KEY")
client = None

if api_key:
    try:
        client = genai.Client(api_key=api_key)
    except Exception as e:
        print(f"Error initializing Gemini client: {e}")
else:
    print("WARNING: API_KEY not found in environment variables.")

# New Root Endpoint for Health Checks
@app.get("/")
async def health_check():
    return {"status": "online", "message": "NeuroSupport AI Backend is running"}

@app.post("/chat", response_model=QueryResponse)
async def chat_endpoint(request: QueryRequest, db: Session = Depends(get_db)):
    if not client:
        raise HTTPException(status_code=500, detail="GenAI Client not initialized. Check API_KEY.")
        
    try:
        # Step 1: Analyze Intent
        available_faqs = db.query(FAQ).all()
        faq_summaries = [{"id": f.id, "category": f.category, "question": f.question} for f in available_faqs]
        
        analysis = await logic.analyze_intent(client, request.query, faq_summaries)
        
        context_docs = []
        if analysis.get("requiresRAG"):
            # Step 2: RAG Retrieval
            relevant_ids = analysis.get("relevantFAQIds", [])
            if relevant_ids:
                context_docs = db.query(FAQ).filter(FAQ.id.in_(relevant_ids)).all()
        
        # Step 3: Generate Answer
        answer = await logic.generate_response(client, request.query, analysis, context_docs)
        
        return QueryResponse(
            answer=answer,
            intent=analysis.get("intent", "Unknown"),
            confidence=analysis.get("confidence", 0.0),
            rag_used=analysis.get("requiresRAG", False)
        )

    except Exception as e:
        print(f"Error processing request: {e}")
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    # Run on port 8000
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
