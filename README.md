You can copy-paste this over your current `README.md`:

````markdown
# Business Insight / HR Chatbot  
_ws25_26_apip_do1_grp02_

> **Kurzbeschreibung (DE)**  
> Diese Demo-Anwendung aus dem Python-Praktikum (WS25/26, h_da) erlaubt es Mitarbeitenden, in Alltagssprache Fragen zu internen HR-/Business-Richtlinien zu stellen.  
> Die Antworten basieren ausschließlich auf lokal gespeicherten Markdown-Dokumenten (keine Cloud-API, kein OpenAI-Key nötig).

A small full-stack demo application from the **Python Praktikum (WS25/26, h_da)**.  
Employees can ask natural-language questions about internal HR / Business policies and get answers based on uploaded Markdown documents.

---

## Contents

- [Overview](#overview)
- [Tech Stack](#tech-stack)
- [Project Structure](#project-structure)
- [How it Works](#how-it-works)
- [Interactive Policy Selection](#interactive-policy-selection)
- [Run with Docker](#run-with-docker)
- [Local Development (without Docker)](#local-development-without-docker)
- [Supported Questions / Data](#supported-questions--data)
- [Troubleshooting](#troubleshooting)
- [Authors / Course](#authors--course)
- [License](#license)

---

## Overview

The project consists of:

- a **Python FastAPI backend** implementing a Retrieval-Augmented Generation (RAG)-style API:
  - reads HR / Business policy documents in **Markdown**
  - embeds them using **sentence-transformers**
  - stores them in **ChromaDB** (local vector store)
  - exposes a `/chat` endpoint answering questions based on those documents
  - supports an **interactive policy selection flow** (see below)
- a **Next.js frontend** that provides a simple chat interface.

Both services are containerized and started via `docker-compose`.  
The system works **fully locally**, no OpenAI API key or external LLM is required.

---

## Tech Stack

**Backend**

- Python 3.11
- FastAPI + Uvicorn
- ChromaDB
- sentence-transformers
- Docker

**Frontend**

- Node.js / Next.js (React + TypeScript)
- Minimal CSS chat UI

---

## Project Structure

```text
ws25_26_apip_do1_grp02/
├── docker-compose.yml          # Orchestration for backend + frontend
├── backend/
│   ├── Dockerfile              # Backend image definition
│   ├── data/
│   │   ├── chroma/             # ChromaDB index (created/updated at runtime)
│   │   └── hr_policies/        # Markdown documents for ingestion
│   ├── logs/                   # Backend logs (requests + errors)
│   └── src/
│       ├── app.py              # FastAPI app (routes, CORS, chat logic)
│       ├── config.py           # Config (paths, model selection, etc.)
│       ├── ingest_md.py        # Markdown → ChromaDB ingestion pipeline
│       ├── monitoring.py       # Monitoring middleware + /monitoring endpoints
│       ├── rag.py              # RAG engine (embedding + retrieval + answer)
│       ├── main.py             # Optional entrypoint wrapper
│       └── requirements.txt    # Backend Python dependencies
└── frontend/
    ├── Dockerfile              # Frontend image definition
    ├── package.json            # Frontend dependencies & scripts
    └── app/
        ├── page.tsx            # Root page → renders ChatPage
        ├── layout.tsx          # Global layout
        ├── globals.css         # Global / chat styling
        ├── components/
        │   ├── ChatPage.tsx
        │   ├── ChatWindow.tsx
        │   ├── Composer.tsx
        │   └── MessageBubble.tsx
        ├── hooks/
        │   └── useChatState.ts # Chat state + HTTP calls to backend
        └── lib/
            ├── types.ts        # Message data types
            └── time.ts         # Timestamp formatting helper
````

---

## Security-Testing Toolkit

Dieses Projekt enthält ein eigenständiges Security-Testing-Modul im Ordner `/security/`.  
Das Modul ist vollständig unabhängig vom Haupt-RAG-System und dient der Sicherheitsprüfung sowie der Codequalität.

### ✨ Funktionen

- **Dependency Vulnerability Scan (pip-audit)**  
  Prüft Python-Abhängigkeiten auf bekannte Sicherheitslücken und erzeugt einen detaillierten JSON-Report.

- **Static Code Security Analysis (bandit)**  
  Statische Analyse des Python-Codes – Erkennung unsicherer Funktionen, potenzieller Injection-Vektoren, fehlender Validierung usw.

- **Endpoint Smoke Tests**  
  Testet grundlegende API-Endpunkte (`/ping`, `/message`) auf Erreichbarkeit, Timeout-Verhalten und korrekte Fehlerbehandlung.

### 📁 Ordnerstruktur

```text
security/
├── dependency_check.py       # pip-audit wrapper + JSON report
├── run_bandit.py             # Bandit static analysis + JSON report
├── endpoint_smoketests.py    # HTTP smoke tests for backend endpoints
└── README.md                 # Documentation of the security toolkit
```

###  Ausführung

```bash
cd security
python dependency_check.py
python run_bandit.py
python endpoint_smoketests.py
```

### Reports

- `dependency_report.json`  
- `bandit_report.json`

### Ziel

Das Security-Modul ist ein **unabhängiges Erweiterungsmodul**, wie im Praktikum gefordert.  
Es verbessert die Softwarequalität und kann optional in CI-Pipelines integriert werden.

---


## How it Works

### 1. Ingestion on Startup

When the backend container starts, it runs `ingest_md.py`:

1. Reads all `.md` files from `backend/data/hr_policies/`.
2. Parses optional front matter (e.g. `title`, `description`).
3. Splits the documents into text chunks (section-aware, based on headings and length).
4. Computes embeddings using `sentence-transformers`.
5. Stores chunks + embeddings + metadata (source path, chunk index, section title)
   in a ChromaDB collection under `backend/data/chroma/`.

If you add or modify Markdown files, restart the backend container to re-ingest.
Optionally, you can set `INGEST_RESET=1` to drop and rebuild the collection from scratch.

### 2. Answering Questions (RAG)

The frontend sends requests to:

```http
POST /chat
Content-Type: application/json

{
  "question": "How many vacation days do I have per year?"
}
```

The backend:

1. Embeds the question with the same sentence-transformer model used for ingestion.
2. Queries ChromaDB for the most relevant chunks (optionally restricted to selected policies).
3. Composes a textual answer out of these chunks (no external LLM, fully local).
4. Returns JSON:

```json
{
  "answer": "Antwort aus den vorhandenen Richtlinien:\n\n1. Auszug aus /app/data/hr_policies/gitlab_vacation_policy.md, Abschnitt 0:\n...",
  "sources": [
    {
      "label": "1",
      "source": "/app/data/hr_policies/gitlab_vacation_policy.md",
      "chunk_index": 0,
      "distance": 0.12
    }
  ]
}
```

The frontend displays:

* the user question (`role: 'user'`)
* the bot answer (`role: 'bot'`) with a timestamp.

After each answer, the backend appends a short follow-up question asking whether the answer was helpful.

### 3. Monitoring

The backend includes a small monitoring module:

* `GET /ping` – simple health check
* `GET /monitoring` – JSON metrics:

  * total requests, total errors, accumulated latency, per-path stats
  * last error log entries (`recent_errors`)
* `GET /monitoring/dashboard` – HTML dashboard view that:

  * renders a small HTML page
  * fetches `/monitoring` every 5 seconds via JavaScript
  * updates metrics and error logs live in the browser (no manual reload needed)

---

## Interactive Policy Selection

The `/chat` endpoint implements a simple **conversational state machine** to make the bot more user-friendly and controllable.

### List available policies

If the user types:

* `list`
* `policy list`
* `policylist`
* `policies`

the backend responds with a numbered list of all Markdown policy files (`hr_policies/*.md`), including their titles (from front matter or first heading), for example:

```text
Hier ist die Liste aller verfügbaren Policies:

1. Vacation Policy (gitlab_vacation_policy.md)
2. Working Hours (working_hours_policy.md)
3. Remote Work Policy (remote_work_policy.md)
...
```

Below the list, the bot explains how to proceed:

* reply with `yes` or `1` to select specific policy numbers
* reply directly with numbers like `1 3` or `2,4,5`
* reply with `no` or `0` to use **all** policies.

### Selecting specific policies

After the list, the user can:

* reply with `yes` / `1`
  → bot asks: “please enter policy numbers, e.g. `1 3` or `1,2,5`”

* reply immediately with numbers such as:

  * `1 3`
  * `1,3,5`
  * `2;4`
    → bot stores the selected policy document IDs and confirms:
    “I will now use only these policies … ask your question.”

* reply with `no` / `0`
  → bot will answer future questions using **all** available policies.

If the input cannot be understood in this context, the bot replies with an **“unrecognized answer”** hint and repeats what is expected (`yes/1`, `no/0`, or numbers).

### Answer confirmation & fallback to all policies

After answering a question, the backend always appends:

```text
War diese Antwort hilfreich und beantwortet sie deine Frage? (yes/1 oder no/0)
```

If the user replies:

* `yes` / `1`
  → bot acknowledges and returns to idle mode.

* `no` / `0`:

  * if the initial answer used only a **subset of policies**, the bot automatically:

    1. re-answers the *same question* using **all** policies,
    2. shows the new answer,
    3. asks again if this was more helpful.
  * if the initial answer already used all policies, the bot explains that there is no clearer answer in the current documents and suggests rephrasing the question.

Any other input is treated as “unrecognized” in confirmation mode and the bot asks again for `yes/1` or `no/0`.

### Starting a new conversation

At any time, the user can type:

* `new`
* `stop`
* `end`

This resets the conversation state (selected policies, last question/answer, mode).
The bot confirms that a new conversation has started and asks for a new question or suggests using `policy list` again.

---

## Run with Docker

### Prerequisites

* Docker
* Docker Compose (`docker compose` CLI)

### 1. Place your documents

Put your HR / Business policy `.md` files into:

```text
backend/data/hr_policies/
```

Example:

* `gitlab_vacation_policy.md`
* `celebrations.md`
* `remote_work_policy.md`
* `working_hours_policy.md`
* `travel_expense_policy.md`
* `performance_review_policy.md`

### 2. Build and start

From the project root:

```bash
docker compose down
docker compose up --build
```

What happens:

* Backend container starts:

  * sets telemetry environment variables to off
  * runs `ingest_md.py` (one-time ingestion)
  * starts FastAPI on port **8000**

* Frontend container starts:

  * Next.js dev server on port **3000**
  * `NEXT_PUBLIC_API_BASE_URL` is configured to call `http://localhost:8000`

### 3. Open the app

* Frontend (chat UI):
  [http://localhost:3000](http://localhost:3000)

* Backend API docs (Swagger UI):
  [http://localhost:8000/docs](http://localhost:8000/docs)

* Monitoring dashboard (live metrics):
  [http://localhost:8000/monitoring/dashboard](http://localhost:8000/monitoring/dashboard)

---

## Local Development (without Docker)

### Backend

```bash
cd backend/src
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# Ingest documents first
python ingest_md.py

# Start API server
uvicorn app:app --reload --host 0.0.0.0 --port 8000
```

### Frontend

```bash
cd frontend
npm install      # or pnpm / yarn

# Tell the frontend where the backend is running
export NEXT_PUBLIC_API_BASE_URL="http://localhost:8000"

npm run dev
```

Then open [http://localhost:3000](http://localhost:3000) in the browser.

---

## Supported Questions / Data

The chatbot can only answer questions about information present in the ingested Markdown files.

For the current sample setup:

* `gitlab_vacation_policy.md`
  → questions about:

  * number of vacation days
  * carry-over rules
  * vacation / remote-work policy details

* `celebrations.md`
  → questions about:

  * birthday or team celebrations
  * which rules apply
  * how to take a day off around celebrations, etc.

* `remote_work_policy.md`
  → questions about:

  * how many days per week you may work from home
  * which roles are eligible for remote work
  * required equipment and security rules

* `travel_expense_policy.md`
  → questions about:

  * which travel expenses are reimbursable
  * daily allowances / per diem
  * deadlines for submitting expense reports

* `working_hours_policy.md`
  → questions about:

  * core working hours
  * flex-time rules
  * overtime compensation or time-off-in-lieu

* `performance_review_policy.md`
  → questions about:

  * how often performance reviews happen
  * who participates in the review
  * how ratings affect salary or bonuses

* additional policies (e.g. `company_overview.md`, `employee_rights_and_obligations.md`,
  `roles_and_career_levels.md`, `data_protection_and_it_security.md`, …)
  → questions about:

  * company structure and business units
  * employee rights and obligations
  * junior / senior / manager roles
  * leadership, feedback, misconduct and disciplinary process
  * internal mobility, training and mentoring

To extend the knowledge:

1. Add new `.md` policy files under `backend/data/hr_policies/`.
2. Restart the backend container (or re-run `ingest_md.py` locally), which will re-ingest the documents.

---

## Troubleshooting

### Frontend shows “Backend: not reachable”

* Check backend health: open [http://localhost:8000/ping](http://localhost:8000/ping)
  It should return: `{"status": "ok"}`.

* Ensure `NEXT_PUBLIC_API_BASE_URL` in `docker-compose.yml` is set to:

  ```yaml
  NEXT_PUBLIC_API_BASE_URL: "http://localhost:8000"
  ```

* Rebuild frontend:

  ```bash
  docker compose build frontend
  docker compose up
  ```

### Hydration errors (time formatting)

If you see a Next.js hydration warning about timestamps, note that the app formats timestamps in UTC in `lib/time.ts` to keep server+client consistent. Do not switch back to `toLocaleTimeString` without handling timezone differences.

### Chroma telemetry warnings

Messages like:

```text
Failed to send telemetry event ClientStartEvent: capture() takes 1 positional argument but 3 were given
```

are harmless. To disable telemetry, we already set:

```python
import os
os.environ["ANONYMIZED_TELEMETRY"] = "false"
os.environ["CHROMA_DISABLE_TELEMETRY"] = "1"
```

at the top of `ingest_md.py` and `rag.py`.

---

## Authors / Course

* **Team:** ws25_26_apip_do1_grp02
* **Course:** Python – Praktikum (WS25/26), Hochschule Darmstadt
* **Supervisor:** Prof. Dr. Frank Bühler

---


