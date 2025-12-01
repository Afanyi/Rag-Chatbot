Here’s an updated `README.md` you can paste over the current GitLab template
# Business Insight / HR Chatbot  
_ws25_26_apip_do1_grp02_

A small full-stack demo application from the **Python Praktikum (WS25/26, h_da)**.  
Employees can ask natural-language questions about internal HR / Business policies and get answers based on uploaded Markdown documents.

---

## Contents

- [Overview](#overview)
- [Tech Stack](#tech-stack)
- [Project Structure](#project-structure)
- [How it Works](#how-it-works)
- [Run with Docker](#run-with-docker)
- [Local Development (without Docker)](#local-development-without-docker)
- [Supported Questions / Data](#supported-questions--data)
- [Troubleshooting](#troubleshooting)
- [Authors / Course](#authors--course)
- [License](#license)

---

## Overview

The project consists of:

- a **Python FastAPI backend** implementing a Retrieval-Augmented Generation (RAG) style API:
  - reads HR / Business policy documents in **Markdown**
  - embeds them using **sentence-transformers**
  - stores them in **ChromaDB** (local vector store)
  - exposes a `/chat` endpoint answering questions based on those documents
- a **Next.js frontend** that provides a simple chat interface.

Both services are containerized and started via `docker-compose`.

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
│       ├── app.py              # FastAPI app (routes, CORS, wiring)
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

## How it Works

### 1. Ingestion on Startup

When the backend container starts, it runs `ingest_md.py`:

1. Reads all `.md` files from `backend/data/hr_policies/`.
2. Splits them into text chunks.
3. Computes embeddings using `sentence-transformers`.
4. Stores chunks + embeddings in a ChromaDB collection in `backend/data/chroma/`.

If you add or modify Markdown files, just restart the backend container to re-ingest.

### 2. Answering Questions

The frontend sends requests to:

```http
POST /chat
Content-Type: application/json

{
  "question": "How many vacation days do I have per year?"
}
```

The backend:

1. Embeds the question.
2. Queries ChromaDB for the most relevant chunks.
3. Composes a textual answer (including citations / source snippets).
4. Returns JSON:

```json
{
  "answer": "Here are relevant excerpts from the HR/Business documents:\n[1] ...",
  "sources": [
    {
      "label": "[1]",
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

### 3. Monitoring

The backend includes a small monitoring module:

* `GET /ping` – simple health check
* `GET /monitoring` – JSON metrics (requests, errors, latencies)
* `GET /monitoring/dashboard` – HTML dashboard view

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

### 2. Build and start

From the project root:

```bash
docker compose down
docker compose up --build
```

What happens:

* Backend container starts:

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

* Monitoring dashboard (optional):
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

- `remote_work_policy.md`  
  → questions about:
  - how many days per week you may work from home
  - which roles are eligible for remote work
  - required equipment and security rules

- `travel_expense_policy.md`  
  → questions about:
  - which travel expenses are reimbursable
  - daily allowances / per diem
  - deadlines for submitting expense reports

- `working_hours_policy.md`  
  → questions about:
  - core working hours
  - flex-time rules
  - overtime compensation or time-off-in-lieu

- `performance_review_policy.md`  
  → questions about:
  - how often performance reviews happen
  - who participates in the review
  - how ratings affect salary or bonuses

To extend the knowledge:

1. Add new `.md` policy files under `backend/data/hr_policies/`.
2. Restart the backend container (`docker compose up --build backend`), which will re-ingest the documents.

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

are harmless. To disable telemetry, add:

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

## License

This project is intended for educational purposes in the context of the AI Practicum at Hochschule Darmstadt.
If you plan to open-source it or reuse it outside this context, add an explicit license here (e.g. MIT, Apache-2.0, or proprietary).

```

If you want, I can add a **short German section** at the top (Projektbeschreibung auf Deutsch) for your professor/teammates.
```
