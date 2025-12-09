from sqlalchemy import create_engine, Column, Integer, String, Text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

# Database Config
SQLALCHEMY_DATABASE_URL = "sqlite:///./neurosupport.db"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False}
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()

# Models
class FAQ(Base):
    __tablename__ = "faqs"

    id = Column(Integer, primary_key=True, index=True)
    category = Column(String, index=True)
    question = Column(String, index=True)
    answer = Column(Text)

# Dependency
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def init_db():
    """Creates tables and seeds initial data if empty"""
    Base.metadata.create_all(bind=engine)
    
    # Optional: Seed data
    db = SessionLocal()
    if db.query(FAQ).count() == 0:
        seed_data = [
            FAQ(category="Billing", question="How do I refund?", answer="Go to Settings > Billing."),
            FAQ(category="Technical", question="Reset password?", answer="Click Forgot Password on login."),
        ]
        db.add_all(seed_data)
        db.commit()
    db.close()
