import os
from dotenv import load_dotenv

# Lädt Variablen aus .env-Datei (falls vorhanden)
load_dotenv()

class Config:
    DATA_PATH = os.getenv("DATA_PATH", "data/")
    CHROMA_PATH = os.getenv("CHROMA_PATH", "chroma/")
    EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "all-MiniLM-L6-v2")
    COLLECTION_NAME = os.getenv("COLLECTION_NAME", "hr_documents")

    # Optional: OpenAI- oder API-Keys später hier speichern
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")

    # Monitoring / Logging
    LOG_DIR = os.getenv("LOG_DIR", "logs")
    REQUEST_LOG_FILE = os.getenv("REQUEST_LOG_FILE", "logs/requests.log")
    ERROR_LOG_FILE = os.getenv("ERROR_LOG_FILE", "logs/errors.log")

    # Ollama LLM (local, gratuit)
    OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
    OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.2:3b")
    # Si OLLAMA_ENABLED=false, utilise la méthode de concaténation simple
    OLLAMA_ENABLED = os.getenv("OLLAMA_ENABLED", "true").lower() == "true"