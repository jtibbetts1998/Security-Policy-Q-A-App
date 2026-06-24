import os
from dotenv import load_dotenv

load_dotenv()

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
OPENAI_EMBEDDING_MODEL = os.getenv("OPENAI_EMBEDDING_MODEL", "text-embedding-3-small")
OPENAI_CHAT_MODEL = os.getenv("OPENAI_CHAT_MODEL", "gpt-4o-mini")

MAX_UPLOAD_MB = 20
ALLOWED_EXTENSIONS = {".pdf", ".docx", ".txt", ".md"}
UNKNOWN_ANSWER = "I don't know based on the provided documents."
