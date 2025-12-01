# === Backend Dockerfile (source in backend/src, data in backend/data) ===
FROM python:3.11-slim

# Install minimal system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Work in /app inside the container
WORKDIR /app

# Copy ONLY the Python source files (from backend/src) into /app
COPY src/ ./

# Install Python dependencies (requirements.txt is in backend/src on host,
# now copied to /app/requirements.txt inside container)
RUN pip install --no-cache-dir -r requirements.txt

# Environment variables (paths are relative to /app)
ENV DATA_PATH="data" \
    CHROMA_PATH="data/chroma" \
    LOG_DIR="/app/logs" \
    REQUEST_LOG_FILE="/app/logs/requests.log" \
    ERROR_LOG_FILE="/app/logs/errors.log"

# Ensure data and log directories exist in the container
RUN mkdir -p /app/data/hr_policies /app/data/chroma /app/logs

EXPOSE 8000

# 1) Ingest markdown files into ChromaDB
# 2) Start the FastAPI server
# Note: all Python files (ingest_md.py, config.py, app.py, etc.) are now in /app
CMD ["bash", "-c", "python ingest_md.py && uvicorn app:app --host 0.0.0.0 --port 8000"]
