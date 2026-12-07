import os

from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI

from src.data.database_manager import DatabaseManager
from src.services.complaint_service import ComplaintService
from src.services.retrieval_service import RetrievalService

load_dotenv()

db = DatabaseManager()
retrieval_service = RetrievalService()

def get_database_manager():
    return db

def get_complaint_service():
    return ComplaintService(db)

def get_retrieval_service():
    return retrieval_service

def get_chat_model():
    api_key = os.getenv("AI_API_KEY")

    if not api_key:
        raise RuntimeError(
            "AI_API_KEY is not configured."
        )
    
    return ChatGoogleGenerativeAI(
        model="gemini-3.5-flash-lite",
        google_api_key=api_key,
        temperature=0,
    )