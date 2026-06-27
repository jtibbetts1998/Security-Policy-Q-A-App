from pathlib import Path
import os

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

APP_NAME = os.getenv("APP_NAME", "GRC Navigator")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "").strip()
OPENAI_EMBEDDING_MODEL = os.getenv("OPENAI_EMBEDDING_MODEL", "text-embedding-3-small")
OPENAI_CHAT_MODEL = os.getenv("OPENAI_CHAT_MODEL", "gpt-4o-mini")
MAX_UPLOAD_MB = int(os.getenv("MAX_UPLOAD_MB", "20"))

DATA_DIR = BASE_DIR / "data"
UPLOAD_DIR = DATA_DIR / "uploads"
DATABASE_PATH = DATA_DIR / "grc_navigator.db"
STATIC_DIR = BASE_DIR / "static"

ALLOWED_EXTENSIONS = {".pdf", ".docx", ".txt", ".md"}
UNKNOWN_DOCUMENT_ANSWER = "I don't know based on the provided documents."
UNKNOWN_GRC_ANSWER = "I don't know based on the curated GRC knowledge base."
