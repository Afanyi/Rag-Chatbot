import os
from dotenv import load_dotenv

# Loads variables from .env file (if present)
load_dotenv()

class Config:
    DATA_PATH = os.getenv("DATA_PATH", "data/")
    CHROMA_PATH = os.getenv("CHROMA_PATH", "chroma/")
    EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "all-MiniLM-L6-v2")
    COLLECTION_NAME = os.getenv("COLLECTION_NAME", "hr_documents")

    # Optional: OpenAI or API keys can be stored here later
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")

    # Monitoring / Logging
    LOG_DIR = os.getenv("LOG_DIR", "logs")
    REQUEST_LOG_FILE = os.getenv("REQUEST_LOG_FILE", "logs/requests.log")
    ERROR_LOG_FILE = os.getenv("ERROR_LOG_FILE", "logs/errors.log")

    # Ollama LLM (local, free)
    OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
    OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.2:3b")
    # If OLLAMA_ENABLED=false, simple concatenation is used
    OLLAMA_ENABLED = os.getenv("OLLAMA_ENABLED", "true").lower() == "true"