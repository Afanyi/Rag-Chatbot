import os
os.environ["ANONYMIZED_TELEMETRY"] = "false"

from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse, HTMLResponse
from fastapi.middleware.cors import CORSMiddleware

from pydantic import BaseModel

from rag import RAGEngine
from monitoring import MonitoringMiddleware, get_metrics, render_dashboard_html


app = FastAPI(
    title="Business Insight / HR RAG Chatbot",
    description="RAG backend with ChromaDB and sentence-transformers.",
    version="1.0.0",
)

# Allow frontend (Next.js) to call this API from another origin (localhost:3000)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # you can restrict to ["http://localhost:3000"] later
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Monitoring middleware
app.add_middleware(MonitoringMiddleware)

rag_engine = RAGEngine()


class ChatRequest(BaseModel):
    question: str


class ChatResponse(BaseModel):
    answer: str
    sources: list[dict]


@app.get("/")
def root():
    return {"message": "Backend is running. Go to /docs for the API documentation."}


@app.get("/ping")
def ping():
    return {"status": "ok"}


@app.post("/chat", response_model=ChatResponse)
def chat(req: ChatRequest):
    try:
        result = rag_engine.answer(req.question, top_k=5)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=str(exc))

    return ChatResponse(answer=result["answer"], sources=result["sources"])


@app.get("/monitoring", response_class=JSONResponse)
def monitoring_json():
    return get_metrics()


@app.get("/monitoring/dashboard", response_class=HTMLResponse)
def monitoring_dashboard():
    return render_dashboard_html()
