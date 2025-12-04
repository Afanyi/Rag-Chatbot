# Business Insight / HR Chatbot  
_ws25_26_apip_do1_grp02_

> **Short Description**

> This demo application from the Python practical course (Winter Semester 2025/26) allows employees to ask questions about internal HR/business policies in everyday language.
> The answers are based on locally stored Markdown documents and are generated with **Ollama (LLM locally and free)** for natural, structured responses.

A small full-stack demo application from the **Python Praktikum (WS25/26, h_da)**.  
Employees can ask natural-language questions about internal HR / Business policies and get answers based on uploaded Markdown documents. The system uses **Ollama** (local, free LLM) for improved answer quality.

---

## Contents

- [Overview](#overview)
- [Tech Stack](#tech-stack)
- [Project Structure](#project-structure)
- [How it Works](#how-it-works)
- [Ollama Integration](#ollama-integration)
- [UI Features](#ui-features)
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
  - uses **Ollama** (local LLM) for natural, structured answer generation
  - exposes a `/chat` endpoint answering questions based on those documents
  - supports an **interactive policy selection flow** (see below)
- a **Next.js frontend** that provides a professional chat interface with:
  - **Dark Mode** toggle for comfortable viewing
  - **Fullscreen layout** for optimal space usage
  - **Source badges** showing document references
  - **Quick feedback buttons** (👍/👎) for answer quality
  - **Loading indicators** and typing animations
  - **Auto-focus** on input field for seamless typing
  - Clean, user-friendly design

Both services are containerized and started via `docker-compose`.  
The system works **fully locally**, no OpenAI API key or external LLM service required. Ollama runs locally and is completely free.

---

## Tech Stack

**Backend**

- Python 3.11
- FastAPI + Uvicorn
- ChromaDB
- sentence-transformers
- **Ollama** (local LLM, free)
- Docker

**Frontend**

- Node.js / Next.js (React + TypeScript)
- Professional CSS chat UI with animations
- Dark Mode support with system preference detection
- Source badges and loading indicators
- Quick feedback reactions (👍/👎)
- Auto-focus input for better UX

---

## Project Structure

```text
ws25_26_apip_do1_grp02/
├── docker-compose.yml          # Orchestration for backend + frontend + ollama
├── backend/
│   ├── Dockerfile              # Backend image definition
│   ├── data/
│   │   ├── chroma/             # ChromaDB index (created/updated at runtime)
│   │   └── hr_policies/        # Markdown documents for ingestion
│   ├── logs/                   # Backend logs (requests + errors)
│   └── src/
│       ├── app.py              # FastAPI app (routes, CORS, chat logic)
│       ├── config.py           # Config (paths, model selection, Ollama settings)
│       ├── ingest_md.py        # Markdown → ChromaDB ingestion pipeline
│       ├── monitoring.py       # Monitoring middleware + /monitoring endpoints
│       ├── rag.py              # RAG engine (embedding + retrieval + Ollama integration)
│       ├── main.py             # Optional entrypoint wrapper
│       └── requirements.txt    # Backend Python dependencies (includes requests)
└── frontend/
    ├── Dockerfile              # Frontend image definition
    ├── package.json            # Frontend dependencies & scripts
    └── app/
        ├── page.tsx            # Root page → renders ChatPage
        ├── layout.tsx          # Global layout
        ├── globas.css          # Global / chat styling with animations
        ├── components/
        │   ├── ChatPage.tsx     # Main chat page with header
        │   ├── ChatWindow.tsx  # Chat window with typing indicator
        │   ├── Composer.tsx    # Input with spinner
        │   └── MessageBubble.tsx # Messages with source badges
        ├── hooks/
        │   └── useChatState.ts # Chat state + HTTP calls to backend
        └── lib/
            ├── types.ts        # Message and Source data types
            └── time.ts         # Timestamp formatting helper
````

---

## Security-Testing Toolkit

Dieses Projekt enthält ein eigenständiges Security-Testing-Modul im Ordner `/security/`.  
Das Modul ist vollständig unabhängig vom Haupt-RAG-System und dient der Sicherheitsprüfung sowie der Codequalität.

### Funktionen

- **Dependency Vulnerability Scan (pip-audit)**  
  Prüft Python-Abhängigkeiten auf bekannte Sicherheitslücken und erzeugt einen detaillierten JSON-Report.

- **Static Code Security Analysis (bandit)**  
  Statische Analyse des Python-Codes – Erkennung unsicherer Funktionen, potenzieller Injection-Vektoren, fehlender Validierung usw.

- **Endpoint Smoke Tests**  
  Testet grundlegende API-Endpunkte (`/ping`, `/message`) auf Erreichbarkeit, Timeout-Verhalten und korrekte Fehlerbehandlung.

### Ordnerstruktur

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
3. **Uses Ollama LLM** to generate a natural, structured answer from the retrieved chunks (if Ollama is enabled).
4. Falls back to intelligent formatting if Ollama is unavailable.
5. Returns JSON:

```json
{
  "answer": "Mitarbeiter haben Anspruch auf 30 Urlaubstage pro Jahr.\n\nNicht genutzte Urlaubstage können bis zum 31. März des folgenden Jahres übertragen werden.",
  "sources": [
    {
      "label": "1",
      "source": "gitlab_vacation_policy",
      "chunk_index": 1,
      "distance": 0.12
    }
  ]
}
```

The frontend displays:

* the user question (`role: 'user'`)
* the bot answer (`role: 'bot'`) with a timestamp
* **source badges** showing which documents were used
* **loading indicators** during processing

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

## Ollama Integration

The system uses **Ollama** (a local, free LLM) to generate natural, structured answers instead of simple text concatenation.

### Setup

Ollama is automatically started via Docker Compose. After the first startup, download a model:

```bash
# Download a model (one-time setup)
docker exec -it ollama ollama pull llama3.2:3b

# Or for better quality (requires more RAM)
docker exec -it ollama ollama pull mistral:7b
```

### Configuration

Ollama settings can be configured in `docker-compose.yml`:

```yaml
OLLAMA_BASE_URL: "http://ollama:11434"
OLLAMA_MODEL: "llama3.2:3b"
OLLAMA_ENABLED: "true"
```

### Disable Ollama

To use the simple concatenation method instead:

```yaml
OLLAMA_ENABLED: "false"
```

### How it Works

1. **Retrieval**: ChromaDB finds relevant document chunks
2. **Generation**: Ollama generates a natural answer from the chunks
3. **Fallback**: If Ollama is unavailable, intelligent formatting is used
4. **Post-processing**: Answer is cleaned and structured

---

## UI Features

### 🌙 Dark Mode

The chat interface supports **Dark Mode** for comfortable viewing in low-light conditions:

- **Toggle button** in the header (🌙/☀️)
- **Automatic detection** of system preference
- **Persistent setting** saved in localStorage
- **Smooth transitions** between light and dark themes
- **Full theme support** for all UI elements (messages, inputs, badges, etc.)

To toggle: Click the moon/sun icon in the top-right corner of the header.

### 📱 Fullscreen Layout

The chatbot uses the **full screen space** for optimal user experience:

- **100vh/100vw** layout (no wasted space)
- **No padding/margins** around the chat interface
- **Responsive design** that adapts to screen size
- **Professional appearance** suitable for production use

### Source Badges

Each bot response displays **source badges** showing which documents were used:

- Clean file names (no paths, no `.md` extension)
- Hover effects for better interactivity
- Visual indication of information sources
- Positioned below the answer text

### Loading Indicators

- **Typing indicator**: "Bot schreibt..." animation during processing
- **Spinner**: Animated spinner in the Send button
- **Input disabled**: Prevents multiple simultaneous requests
- **Smooth animations** for better visual feedback

### Quick Feedback (👍/👎)

After each bot response, users can quickly provide feedback:

- **👍 Ja** button: Indicates the answer was helpful
- **👎 Nein** button: Indicates the answer was not helpful
- **No typing required**: Just click the button instead of typing "yes/no"
- **Positioned after sources**: Feedback section appears below source badges
- **Color-coded buttons**: Green for positive, red for negative feedback

This feedback helps improve the system and is used by the backend to refine responses.

### Auto-Focus Input

The message input field is **automatically focused** for seamless typing:

- **Focus on page load**: Input is ready immediately
- **Focus after sending**: Automatically refocuses after sending a message
- **Focus after response**: Refocuses when a bot response is received
- **No clicking needed**: Start typing immediately without clicking the input

### Professional Header

- **Title**: "HR-Chat" instead of generic "Chat"
- **Subtitle**: "Fragen zu Unternehmensrichtlinien"
- **Connection status**: Only shown when offline
- **Dark Mode toggle**: Easy access to theme switching
- **Modern design**: Clean, professional appearance

### Clean Answer Format

- No verbose "Auszug aus..." prefixes
- No section numbering in the main text
- Natural, readable text generated by Ollama
- Structured with bullet points when relevant
- Feedback question appears **after sources**, not in the main text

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
## Chatbot Analytics & Visualization Extension 

Tech Stack: Python, Pandas, Matplotlib, Seaborn

###  Projekt-Überblick
Dieses Modul ist die Analytics-Engine des Chatbots. Es ist verantwortlich für die Analyse von Unternehmensdaten (Sales & HR)
 und die Generierung von visuellen Reports (Diagrammen) in Echtzeit.


###  Architektur & Design-Entscheidungen

- Die gesamte Logik ist in der Klasse ChatbotAnalytics gekapselt. Das Hauptsystem ruft lediglich Methoden wie get_sales_chart() auf.

- Unabhängigkeit (Mocking): Das System nutzt einen Dummy Data Layer. 

- In-Memory Processing: Diagramme werden nicht als Dateien auf dem Server gespeichert (was I/O-Last und Müll verursacht), sondern direkt als Base64-Stream an das Frontend gesendet.

#### Warum Base64-Stream

Ein technisches Highlight dieses Moduls ist der Verzicht auf physische Datei-Operationen (File System I/O).

* **Problem bei herkömmlichen Ansätzen:** Normalerweise werden generierte Diagramme temporär auf der Festplatte gespeichert (`temp.png`), was zu I/O-Latenzen führt und "Dateileichen" hinterlässt, die regelmäßig bereinigt werden müssen (Garbage Collection).
* **Unsere Lösung (In-Memory Stream):** 
    1.  Matplotlib schreibt das Diagramm in einen virtuellen Byte-Buffer im RAM (`io.BytesIO`).
    2.  Dieser Buffer wird direkt in einen **Base64-String** encodiert.
    3.  Der String wird als Payload an das Frontend gesendet.
* **Vorteil:**
    * **Stateless:** Perfekt für Cloud-Hosting (Docker/Kubernetes), da kein persistenter Speicher (Volumes) benötigt wird.
    * **Schnelligkeit:** RAM-Zugriffe sind signifikant schneller als Festplatten-Schreibvorgänge.
    * **Frontend-Kompatibilität:** Der Base64-String kann nativ in HTML (`<img src="data:image/png;base64,...">`) oder Markdown gerendert werden.
          

###  Projektstruktur

chatbot_analytics

* analytics_engine.py   # CORE: Die Logik-Klasse und Chart-Generierung
* run.py           # DEMO: Simulations-Skript 
* requirements.txt      # DEPS: Abhängigkeiten
* data/                 # AUTO: Wird automatisch generiert (CSV Files)


### Installation & Ausführung

1. Umgebung vorbereiten
Installieren der exakten Abhängigkeiten für Reproduzierbarkeit:

pip install -r requirements.txt
(Inhalt der requirements.txt: pandas, matplotlib, seaborn, numpy)

2. "run.py" starten
die Agenten-Aufrufe werden simuliert und einen HTML-Report generiert:

python run_demo.py


### Was passiert im Hintergrund?

* Die Engine initialisiert sich und prüft die Datenintegrität.

* Falls Dateien fehlen, wird er samt CSV-Dateien (mock_sales.csv, mock_hr_issues.csv) erstellt.

* Die Graphen werden berechnet und gerendert.

* Eine "result.html" wird erstellt und automatisch im Browser geöffnet mit Graphen von Sales und HR.


## Erweiterungen & Geplante Features


### 1. Conversational Analytics (Chat-Integration)
Die Analytics-Engine wird direkt mit dem RAG-Backend verbunden.
* **Ablauf:** Wenn der Nutzer im Chat Fragen stellt wie *"Wie waren die Sales im letzten Quartal?"* oder *"Was sind die häufigsten IT-Probleme?"*, erkennt der Bot diese Absicht.
* **Output:** Der Bot antwortet nicht nur mit Text, sondern generiert **in Echtzeit** das passende Diagramm und fügt es als Bild direkt in die Chat-Blase ein.

### 2. Dashboard Access (UI-Integration)
Für Nutzer, die einen schnellen Gesamtüberblick benötigen, ohne zu chatten.
* **Feature:** Implementierung eines **"Analytics"-Buttons** auf der Chatbot-Weboberfläche.
* **Funktion:** Ein Klick auf diesen Button öffnet eine dedizierte **HTML-Dashboard-Seite**. Auf dieser Seite werden alle verfügbaren Metriken (Sales-Kurven, HR-Statistiken) gesammelt visualisiert dargestellt.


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

* **Ollama container starts:**
  * Ollama service on port **11434**
  * Download a model: `docker exec -it ollama ollama pull llama3.2:3b`

* **Backend container starts:**

  * sets telemetry environment variables to off
  * runs `ingest_md.py` (one-time ingestion)
  * starts FastAPI on port **8000**
  * connects to Ollama for answer generation

* **Frontend container starts:**

  * Next.js dev server on port **3000**
  * `NEXT_PUBLIC_API_BASE_URL` is configured to call `http://localhost:8000`

### 3. Download Ollama Model (First Time Only)

After starting the containers, download an Ollama model:

```bash
docker exec -it ollama ollama pull llama3.2:3b
```

This is a one-time setup. The model will be cached for future use.

### 4. Open the app

* **Frontend (chat UI):**
  [http://localhost:3000](http://localhost:3000)
  - Professional "HR-Chat" interface
  - Source badges and loading indicators
  - Clean, user-friendly design

* **Backend API docs (Swagger UI):**
  [http://localhost:8000/docs](http://localhost:8000/docs)

* **Monitoring dashboard (live metrics):**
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

### Ollama not responding

If answers are not using Ollama (fallback to simple formatting):

* Check Ollama is running: `docker ps | grep ollama`
* Check model is downloaded: `docker exec -it ollama ollama list`
* Download model: `docker exec -it ollama ollama pull llama3.2:3b`
* Check logs: `docker logs backend | grep -i ollama`

### TypeScript build errors

If you see TypeScript errors during build:

* Ensure all null checks are in place (e.g., `message.sources &&`)
* Check that all types are properly defined in `frontend/lib/types.ts`
* Run `npm run build` locally to catch errors early

### Dark Mode not persisting

If Dark Mode preference is not saved:

* Check browser localStorage is enabled
* Clear browser cache and try again
* The preference is saved with key `darkMode` in localStorage

### Feedback buttons not appearing

If the 👍/👎 buttons don't appear after bot responses:

* Ensure the backend is returning `ask_feedback: true` in the response
* Check browser console for any JavaScript errors
* Verify that `onReaction` prop is passed to `ChatWindow` component

---

## Authors / Course

* **Team:** ws25_26_apip_do1_grp02
* **Course:** Python – Praktikum (WS25/26), Hochschule Darmstadt
* **Supervisor:** Prof. Dr. Frank Bühler

---


