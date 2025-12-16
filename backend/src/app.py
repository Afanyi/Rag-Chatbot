import os
os.environ["ANONYMIZED_TELEMETRY"] = "false"

import re
from dataclasses import dataclass, field
from typing import Optional, List, Dict

from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse, HTMLResponse
from analytics_engine import ChatbotAnalytics
from fastapi.middleware.cors import CORSMiddleware

from pydantic import BaseModel

from rag import RAGEngine
from monitoring import MonitoringMiddleware, get_metrics, render_dashboard_html
from analytics_engine import ChatbotAnalytics


app = FastAPI(
    title="Business Insight / HR RAG Chatbot",
    description="RAG backend with ChromaDB and sentence-transformers.",
    version="1.0.0",
)

# Allow frontend (Next.js) to call this API from another origin (localhost:3000)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # you can later restrict to e.g. ["http://localhost:3000"]
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Monitoring middleware
app.add_middleware(MonitoringMiddleware)

rag_engine = RAGEngine()

analytics = ChatbotAnalytics(data_dir="./data")  # Initialize Dummy Data


class ChatRequest(BaseModel):
    question: str


class ChatResponse(BaseModel):
    answer: str
    sources: List[Dict]
    ask_feedback: bool = False  # Flag to request feedback after sources


@dataclass
class ConversationState:
    """
    Small in-memory state for exactly one conversation.
    For multiple users later: dict[id -> ConversationState].
    """

    mode: str = "idle"  # "idle", "choose_policies", "await_policy_numbers", "confirm_answer"
    policies: List[Dict[str, str]] = field(default_factory=list)  # from rag_engine.list_policies()
    selected_doc_ids: Optional[List[str]] = None  # filenames; None = use all
    last_answer: Optional[str] = None
    last_question: Optional[str] = None
    last_used_all_policies: bool = True

    def reset(self) -> None:
        self.mode = "idle"
        self.policies.clear()
        self.selected_doc_ids = None
        self.last_answer = None
        self.last_question = None
        self.last_used_all_policies = True


# Global state for this simple bot
conversation_state = ConversationState()


def strip_hashes(text: str) -> str:
    """Remove all '#' from answers as a safety measure."""
    return text.replace("#", "") if text else text


def build_policy_list_message(policies: List[Dict[str, str]]) -> str:
    if not policies:
        return strip_hashes(
            "Currently no policy documents are stored. "
            "Please check the hr_policies folder on the server."
        )

    lines: List[str] = []
    lines.append("Here is the list of all available policies:")
    lines.append("")

    for idx, p in enumerate(policies, start=1):
        title = p.get("title") or p.get("doc_id") or "Unnamed Policy"
        doc_id = p.get("doc_id", "")
        lines.append(f"{idx}. {title} ({doc_id})")

    lines.append("")
    lines.append("How would you like to restrict the answers?")
    lines.append(
        "- Reply with yes or 1 if you want to select specific policy numbers."
    )
    lines.append(
        "- Reply directly with numbers, e.g. 1 3 or 2,4,5, to select these policies."
    )
    lines.append(
        "- Reply with no or 0 if all policies should be considered."
    )

    return strip_hashes("\n".join(lines))


def parse_policy_numbers(text: str, max_index: int) -> List[int]:
    tokens = re.split(r"[ ,;]+", text.strip())
    numbers: List[int] = []
    for token in tokens:
        if not token:
            continue
        if not token.isdigit():
            # invalid token → entire input invalid
            return []
        n = int(token)
        if 1 <= n <= max_index:
            if n not in numbers:
                numbers.append(n)
    return numbers


def handle_policy_selection(user_input: str) -> ChatResponse:
    """
    Reactions while we are in 'choose_policies' or 'await_policy_numbers' mode.
    """
    state = conversation_state
    norm = user_input.strip().lower()

    # yes / 1 → we want to select specific policies, ask for numbers
    if norm in {"yes", "y", "ja", "j", "1"}:
        state.mode = "await_policy_numbers"
        msg = (
            "All right. Please provide the policy numbers now, "
            "e.g. 1 3 or 1,2,5."
        )
        return ChatResponse(answer=strip_hashes(msg), sources=[])

    # no / 0 → use all policies
    if norm in {"no", "n", "nein", "0"}:
        state.selected_doc_ids = None
        state.mode = "idle"
        msg = (
            "Okay, I will use all policies to answer your questions. "
            "What would you like to know?"
        )
        return ChatResponse(answer=strip_hashes(msg), sources=[])

    # Try to parse numbers directly
    if state.policies:
        numbers = parse_policy_numbers(user_input, max_index=len(state.policies))
    else:
        numbers = []

    if numbers:
        selected_ids = [state.policies[i - 1]["doc_id"] for i in numbers]
        state.selected_doc_ids = selected_ids
        state.mode = "idle"
        names = ", ".join(selected_ids)
        msg = (
            f"All right, I will now use only these policies: {names}.\n\n"
            "Ask me your question now."
        )
        return ChatResponse(answer=strip_hashes(msg), sources=[])

    # everything else → unrecognized
    msg = (
        "Answer not recognized. Please reply with yes/1, no/0 or with "
        "policy numbers like 1 3 or 2,4,5."
    )
    return ChatResponse(answer=strip_hashes(msg), sources=[])


def handle_answer_confirmation(user_input: str) -> ChatResponse:
    """
    After an answer: ask if it was helpful.
    If user says 'no' and only a subset of policies was used before,
    the same question will be answered again with all policies.
    """
    state = conversation_state
    norm = user_input.strip().lower()

    # Positive confirmation
    if norm in {"yes", "y", "ja", "j", "1"}:
        state.mode = "idle"
        msg = (
            "Great, glad I could help. "
            "If you have more questions, just ask."
        )
        return ChatResponse(answer=strip_hashes(msg), sources=[])

    # Negative confirmation
    if norm in {"no", "n", "nein", "0"}:
        # If we had restricted before → try again with all policies
        if state.last_question and not state.last_used_all_policies:
            try:
                result = rag_engine.answer(
                    state.last_question,
                    top_k=5,
                    policy_doc_ids=None,  # now all policies
                )
            except Exception as exc:  # noqa: BLE001
                raise HTTPException(status_code=500, detail=str(exc))

            state.last_answer = result["answer"]
            state.last_used_all_policies = True
            state.mode = "confirm_answer"

            msg = (
                "Thank you for your feedback. I have now answered your question "
                "with all available policies:\n\n"
                f"{result['answer']}\n\n"
                "Was that more helpful? (yes/no)"
            )
            return ChatResponse(
                answer=strip_hashes(msg),
                sources=result.get("sources", []),
            )

        # We already had all policies → nothing more to unpack
        state.mode = "idle"
        msg = (
            "Even with all policies, there doesn't seem to be a clearly matching answer. "
            "You can reformulate your question or make it more specific."
        )
        return ChatResponse(answer=strip_hashes(msg), sources=[])

    # everything else → unrecognized, stay in confirm mode
    msg = (
        "Answer not recognized. Please reply with yes/1 or no/0, "
        "so I know if the answer helped you."
    )
    return ChatResponse(answer=strip_hashes(msg), sources=[])


@app.get("/")
def root():
    return {"message": "Backend is running. Go to /docs for the API documentation."}


@app.get("/ping")
def ping():
    return {"status": "ok"}

# --- DASHBOARD ENDPOINT  ---
@app.get("/dashboard", response_class=HTMLResponse)
def get_dashboard():
    """Generates the HTML page with all charts for the button."""
    
    # Generate images live
    sales_b64 = analytics.get_sales_chart()
    hr_b64 = analytics.get_hr_stats_chart()
    
    # HTML Template
    html_content = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <title>ChatN8 Analytics Dashboard</title>
        <style>
            body {{ font-family: 'Segoe UI', sans-serif; max_width: 900px; margin: 0 auto; padding: 40px; background-color: #f4f4f9; }}
            .header {{ text-align: center; margin-bottom: 40px; }}
            .card {{ background: white; padding: 30px; border-radius: 12px; box-shadow: 0 4px 6px rgba(0,0,0,0.1); margin-bottom: 30px; }}
            h1 {{ color: #333; }}
            h2 {{ color: #4F46E5; border-bottom: 2px solid #eee; padding-bottom: 10px; }}
            img {{ max_width: 100%; height: auto; border: 1px solid #eee; border-radius: 8px; }}
            .footer {{ text-align: center; color: #888; margin-top: 50px; font-size: 0.9em; }}
        </style>
    </head>
    <body>
        <div class="header">
            <h1> Business Insight Dashboard</h1>
            <p>Live analysis of company data</p>
        </div>
        
        <div class="card">
            <h2> Sales Development (YTD)</h2>
            <img src="{sales_b64}" alt="Sales Chart">
        </div>

        <div class="card">
            <h2> HR & IT Ticket Distribution</h2>
            <img src="{hr_b64}" alt="HR Chart">
        </div>
        <div class="footer">Generated by ChatN8 Analytics Module</div>
    </body>
    </html>
    """
    return HTMLResponse(content=html_content)


@app.post("/chat", response_model=ChatResponse)
def chat(req: ChatRequest):
    user_input = req.question or ""
    norm = user_input.strip().lower()

    # --- ANALYTICS INTERCEPTOR ---
    
    # Case A: Sales
    if "sales" in norm or "umsatz" in norm or "verkauf" in norm:
        image_b64 = analytics.get_sales_chart()
        msg = (
            "Here is the current sales development (YTD) based on live data:\n\n"
            f"![Sales Chart]({image_b64})"
        )
        return ChatResponse(answer=msg, sources=[])

    # Case B: HR / Tickets
    if "hr" in norm or "ticket" in norm or "themen" in norm or "probleme" in norm or "IT" in norm:
        image_b64 = analytics.get_hr_stats_chart()
        msg = (
            "Here is the distribution of the most common HR and IT requests from the last 30 days:\n\n"
            f"![HR Chart]({image_b64})"
        )
        return ChatResponse(answer=msg, sources=[])
    
    

    # Global commands for new chat
    if norm in {"new", "stop", "end"}:
        conversation_state.reset()
        msg = (
            "A new conversation has been started. "
            "You can e.g. type policy list to see all policies, "
            "or ask your question directly."
        )
        return ChatResponse(answer=strip_hashes(msg), sources=[])

    # List policies
    if norm in {"list", "policy list", "policylist", "policies"}:
        try:
            policies = rag_engine.list_policies()
        except Exception as exc:  # noqa: BLE001
            raise HTTPException(status_code=500, detail=str(exc))

        conversation_state.policies = policies
        conversation_state.mode = "choose_policies"
        conversation_state.selected_doc_ids = None

        answer = build_policy_list_message(policies)
        return ChatResponse(answer=answer, sources=[])

    # Route according to current mode
    if conversation_state.mode in {"choose_policies", "await_policy_numbers"}:
        return handle_policy_selection(user_input)

    if conversation_state.mode == "confirm_answer":
        return handle_answer_confirmation(user_input)

    # Normal question flow: RAG with selected policies (or all)
    policy_doc_ids = conversation_state.selected_doc_ids

    try:
        result = rag_engine.answer(
            user_input,
            top_k=5,
            policy_doc_ids=policy_doc_ids,
        )
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=str(exc))

    # Remember context for possible follow-up
    conversation_state.last_question = user_input
    conversation_state.last_answer = result["answer"]
    conversation_state.last_used_all_policies = policy_doc_ids is None
    conversation_state.mode = "confirm_answer"

    # Answer without feedback question (the question will be displayed after the sources in the frontend)
    return ChatResponse(
        answer=strip_hashes(result["answer"]),
        sources=result.get("sources", []),
        ask_feedback=True,  # The frontend will display the question after the sources
    )


@app.get("/monitoring", response_class=JSONResponse)
def monitoring_json():
    return get_metrics()


@app.get("/monitoring/dashboard", response_class=HTMLResponse)
def monitoring_dashboard():
    return render_dashboard_html()


