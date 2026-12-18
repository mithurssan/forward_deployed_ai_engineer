import os

from dotenv import load_dotenv
from langchain_core.rate_limiters import InMemoryRateLimiter
from langchain_google_genai import ChatGoogleGenerativeAI

from src.data.database_manager import DatabaseManager
from src.services.complaint_service import ComplaintService
from src.rag.retrieval_service import RetrievalService

load_dotenv()

db = DatabaseManager()
retrieval_service = RetrievalService()

chat_rate_limiter = InMemoryRateLimiter(
    requests_per_second=0.15,
    check_every_n_seconds=0.1,
    max_bucket_size=1,
)

chat_model: ChatGoogleGenerativeAI | None = None

def get_database_manager():
    return db

def get_complaint_service():
    return ComplaintService(db)

def get_retrieval_service():
    return retrieval_service

def get_chat_model() -> ChatGoogleGenerativeAI:
    global chat_model

    if chat_model is not None:
        return chat_model

    api_key = os.getenv("AI_API_KEY")

    if not api_key:
        raise RuntimeError(
            "AI_API_KEY is not configured."
        )

    chat_model = ChatGoogleGenerativeAI(
        model="gemini-3.5-flash-lite",
        google_api_key=api_key,
        rate_limiter=chat_rate_limiter,
        max_retries=3,
    )

    return chat_model