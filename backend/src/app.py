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
    allow_origins=["*"],  # du kannst später z. B. auf ["http://localhost:3000"] einschränken
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Monitoring middleware
app.add_middleware(MonitoringMiddleware)

rag_engine = RAGEngine()

analytics = ChatbotAnalytics(data_dir="./data")  #  Initialisiert Dummy-Daten


class ChatRequest(BaseModel):
    question: str


class ChatResponse(BaseModel):
    answer: str
    sources: List[Dict]
    ask_feedback: bool = False  # Flag pour demander le feedback après les sources


@dataclass
class ConversationState:
    """
    Kleiner In-Memory-State für genau eine Unterhaltung.
    Für mehrere Nutzer später: dict[id -> ConversationState].
    """

    mode: str = "idle"  # "idle", "choose_policies", "await_policy_numbers", "confirm_answer"
    policies: List[Dict[str, str]] = field(default_factory=list)  # aus rag_engine.list_policies()
    selected_doc_ids: Optional[List[str]] = None  # Dateinamen; None = alle verwenden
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


# Globaler State für diesen einfachen Bot
conversation_state = ConversationState()


def strip_hashes(text: str) -> str:
    """Sicherheitshalber alle '#' aus Antworten entfernen."""
    return text.replace("#", "") if text else text


def build_policy_list_message(policies: List[Dict[str, str]]) -> str:
    if not policies:
        return strip_hashes(
            "Aktuell sind keine Policy-Dokumente hinterlegt. "
            "Bitte prüfe den hr_policies Ordner auf dem Server."
        )

    lines: List[str] = []
    lines.append("Hier ist die Liste aller verfügbaren Policies:")
    lines.append("")

    for idx, p in enumerate(policies, start=1):
        title = p.get("title") or p.get("doc_id") or "Unbenannte Policy"
        doc_id = p.get("doc_id", "")
        lines.append(f"{idx}. {title} ({doc_id})")

    lines.append("")
    lines.append("Wie möchtest du die Antworten einschränken?")
    lines.append(
        "- Antworte mit yes oder 1, wenn du bestimmte Policy-Nummern auswählen möchtest."
    )
    lines.append(
        "- Antworte direkt mit den Nummern, z. B. 1 3 oder 2,4,5, um diese Policies zu wählen."
    )
    lines.append(
        "- Antworte mit no oder 0, wenn alle Policies berücksichtigt werden sollen."
    )

    return strip_hashes("\n".join(lines))


def parse_policy_numbers(text: str, max_index: int) -> List[int]:
    tokens = re.split(r"[ ,;]+", text.strip())
    numbers: List[int] = []
    for token in tokens:
        if not token:
            continue
        if not token.isdigit():
            # ungültiges Token → komplette Eingabe ungültig
            return []
        n = int(token)
        if 1 <= n <= max_index:
            if n not in numbers:
                numbers.append(n)
    return numbers


def handle_policy_selection(user_input: str) -> ChatResponse:
    """
    Reaktionen, solange wir im Modus 'choose_policies' oder 'await_policy_numbers' sind.
    """
    state = conversation_state
    norm = user_input.strip().lower()

    # yes / 1 → wir wollen bestimmte Policies auswählen, frage nach Nummern
    if norm in {"yes", "y", "ja", "j", "1"}:
        state.mode = "await_policy_numbers"
        msg = (
            "Alles klar. Bitte gib jetzt die Policy-Nummern an, "
            "z. B. 1 3 oder 1,2,5."
        )
        return ChatResponse(answer=strip_hashes(msg), sources=[])

    # no / 0 → alle Policies verwenden
    if norm in {"no", "n", "nein", "0"}:
        state.selected_doc_ids = None
        state.mode = "idle"
        msg = (
            "Okay, ich verwende alle Policies, um deine Fragen zu beantworten. "
            "Was möchtest du wissen?"
        )
        return ChatResponse(answer=strip_hashes(msg), sources=[])

    # Versuch, direkt Nummern zu parsen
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
            f"Alles klar, ich nutze ab jetzt nur diese Policies: {names}.\n\n"
            "Stelle mir jetzt deine Frage."
        )
        return ChatResponse(answer=strip_hashes(msg), sources=[])

    # alles andere → unrecognized
    msg = (
        "Antwort nicht erkannt. Bitte antworte mit yes/1, no/0 oder mit "
        "Policy-Nummern wie 1 3 oder 2,4,5."
    )
    return ChatResponse(answer=strip_hashes(msg), sources=[])


def handle_answer_confirmation(user_input: str) -> ChatResponse:
    """
    Nach einer Antwort: fragen, ob sie hilfreich war.
    Wenn Nutzer 'no' sagt und vorher nur ein Teil der Policies genutzt wurde,
    wird die gleiche Frage noch einmal mit allen Policies beantwortet.
    """
    state = conversation_state
    norm = user_input.strip().lower()

    # Positive Bestätigung
    if norm in {"yes", "y", "ja", "j", "1"}:
        state.mode = "idle"
        msg = (
            "Super, freut mich, dass ich helfen konnte. "
            "Wenn du weitere Fragen hast, stell sie einfach."
        )
        return ChatResponse(answer=strip_hashes(msg), sources=[])

    # Negative Bestätigung
    if norm in {"no", "n", "nein", "0"}:
        # Wenn wir vorher eingeschränkt hatten → nochmal mit allen Policies
        if state.last_question and not state.last_used_all_policies:
            try:
                result = rag_engine.answer(
                    state.last_question,
                    top_k=5,
                    policy_doc_ids=None,  # jetzt alle Policies
                )
            except Exception as exc:  # noqa: BLE001
                raise HTTPException(status_code=500, detail=str(exc))

            state.last_answer = result["answer"]
            state.last_used_all_policies = True
            state.mode = "confirm_answer"

            msg = (
                "Danke für deine Rückmeldung. Ich habe deine Frage jetzt "
                "mit allen verfügbaren Policies beantwortet:\n\n"
                f"{result['answer']}\n\n"
                "War das jetzt hilfreicher? (yes/no)"
            )
            return ChatResponse(
                answer=strip_hashes(msg),
                sources=result.get("sources", []),
            )

        # Wir hatten schon alle Policies → nichts mehr auszupacken
        state.mode = "idle"
        msg = (
            "Auch mit allen Policies scheint es keine eindeutig passende Antwort zu geben. "
            "Du kannst deine Frage gern anders formulieren oder konkreter machen."
        )
        return ChatResponse(answer=strip_hashes(msg), sources=[])

    # alles andere → unrecognized, im Confirm-Modus bleiben
    msg = (
        "Antwort nicht erkannt. Bitte antworte mit yes/1 oder no/0, "
        "damit ich weiß, ob dir die Antwort geholfen hat."
    )
    return ChatResponse(answer=strip_hashes(msg), sources=[])


@app.get("/")
def root():
    return {"message": "Backend is running. Go to /docs for the API documentation."}


@app.get("/ping")
def ping():
    return {"status": "ok"}

# --- DASHBOARD ENDPUNKT  ---
@app.get("/dashboard", response_class=HTMLResponse)
def get_dashboard():
    """Generiert die HTML-Seite mit allen Graphen für den Button."""
    
    # Bilder live generieren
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
            <h1>📊 Business Insight Dashboard</h1>
            <p>Live-Auswertung der Unternehmensdaten</p>
        </div>
        
        <div class="card">
            <h2>💰 Umsatzentwicklung (YTD)</h2>
            <img src="{sales_b64}" alt="Sales Chart">
        </div>

        <div class="card">
            <h2>👥 HR & IT Ticket-Verteilung</h2>
            <img src="{hr_b64}" alt="HR Chart">
        </div>
        <div class="footer">Generiert vom ChatN8 Analytics Modul</div>
    </body>
    </html>
    """
    return HTMLResponse(content=html_content)


@app.post("/chat", response_model=ChatResponse)
def chat(req: ChatRequest):
    user_input = req.question or ""
    norm = user_input.strip().lower()

    # --- ANALYTICS INTERCEPTOR ---
    
    # Fall A: Sales
    if "sales" in norm or "umsatz" in norm or "verkauf" in norm:
        image_b64 = analytics.get_sales_chart()
        msg = (
            "Hier ist die aktuelle Umsatzentwicklung (YTD) basierend auf den Live-Daten:\n\n"
            f"![Sales Chart]({image_b64})"
        )
        return ChatResponse(answer=msg, sources=[])

    # Fall B: HR / Tickets
    if "hr" in norm or "ticket" in norm or "themen" in norm or "probleme" in norm or "IT" in norm:
        image_b64 = analytics.get_hr_stats_chart()
        msg = (
            "Hier ist die Verteilung der häufigsten HR- und IT-Anfragen der letzten 30 Tage:\n\n"
            f"![HR Chart]({image_b64})"
        )
        return ChatResponse(answer=msg, sources=[])
    
    

    # Globale Kommandos für neuen Chat
    if norm in {"new", "stop", "end"}:
        conversation_state.reset()
        msg = (
            "Eine neue Unterhaltung wurde gestartet. "
            "Du kannst z. B. policy list schreiben, um alle Richtlinien zu sehen, "
            "oder direkt deine Frage stellen."
        )
        return ChatResponse(answer=strip_hashes(msg), sources=[])

    # Policies auflisten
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

    # Nach aktuellem Modus routen
    if conversation_state.mode in {"choose_policies", "await_policy_numbers"}:
        return handle_policy_selection(user_input)

    if conversation_state.mode == "confirm_answer":
        return handle_answer_confirmation(user_input)

    # Normaler Frage-Flow: RAG mit ausgewählten Policies (oder allen)
    policy_doc_ids = conversation_state.selected_doc_ids

    try:
        result = rag_engine.answer(
            user_input,
            top_k=5,
            policy_doc_ids=policy_doc_ids,
        )
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=str(exc))

    # Kontext für mögliche Nachfrage merken
    conversation_state.last_question = user_input
    conversation_state.last_answer = result["answer"]
    conversation_state.last_used_all_policies = policy_doc_ids is None
    conversation_state.mode = "confirm_answer"

    # Antwort ohne Feedback-Frage (la question sera affichée après les sources dans le frontend)
    return ChatResponse(
        answer=strip_hashes(result["answer"]),
        sources=result.get("sources", []),
        ask_feedback=True,  # Le frontend affichera la question après les sources
    )


@app.get("/monitoring", response_class=JSONResponse)
def monitoring_json():
    return get_metrics()


@app.get("/monitoring/dashboard", response_class=HTMLResponse)
def monitoring_dashboard():
    return render_dashboard_html()


