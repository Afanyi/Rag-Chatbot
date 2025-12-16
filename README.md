
# Business Insight / HR Chatbot  
_ws25_26_apip_do1_grp02_

> **Short Description**
>
> This demo application from the Python practical course (Winter Semester 2025/26) allows employees to ask questions about internal HR/business policies in everyday language.
> The answers are based on locally stored Markdown documents and are generated with **Ollama (LLM locally and free)** for natural, structured responses.

A small full-stack demo application from the **Python Praktikum (WS25/26, h_da)**.  
Employees can ask natural-language questions about internal HR / Business policies and get answers based on uploaded Markdown documents. The system uses **Ollama** (local, free LLM) for improved answer quality and an **intent layer** so that logically equivalent questions get **identical answers**, even if they are phrased differently.

---

## Contents

- [Overview](#overview)
- [Tech Stack](#tech-stack)
- [Project Structure](#project-structure)
- [How it Works](#how-it-works)
- [Intent-Based Question Matching](#intent-based-question-matching)
- [Ollama Integration](#ollama-integration)
- [UI Features](#ui-features)
- [Interactive Policy Selection](#interactive-policy-selection)
- [Chatbot Analytics & Visualization Extension](#chatbot-analytics--visualization-extension)
- [Security-Testing Toolkit](#security-testing-toolkit)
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
  - uses an **intent matcher + answer cache** so that different phrasings of the same question lead to **exactly the same answer**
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
│   │   ├── hr_policies/        # Markdown policy documents for ingestion
│   │   └── question_intents.md # Intent definitions (NOT ingested into Chroma)
│   ├── logs/                   # Backend logs (requests + errors)
│   └── src/
│       ├── app.py              # FastAPI app (routes, CORS, chat logic, state machine)
│       ├── config.py           # Config (paths, model selection, Ollama settings)
│       ├── ingest_md.py        # Markdown → ChromaDB ingestion pipeline
│       ├── intents.py          # IntentMatcher + LLM-assisted classification & caching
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
        ├── globals.css         # Global / chat styling with animations
        ├── components/
        │   ├── ChatPage.tsx      # Main chat page with header
        │   ├── ChatWindow.tsx    # Chat window with typing indicator + feedback
        │   ├── Composer.tsx      # Input with spinner
        │   └── MessageBubble.tsx # Messages with source badges
        ├── hooks/
        │   └── useChatState.ts   # Chat state + HTTP calls to backend
        └── lib/
            ├── types.ts          # Message and Source data types
            └── time.ts           # Timestamp formatting helper
````

---

## How it Works

### 1. Ingestion on Startup

When the backend container starts, it runs `ingest_md.py`:

1. Reads all `.md` files from `backend/data/hr_policies/`.
2. **Skips** the special file `question_intents.md` (only used by the intent layer, not as a policy).
3. Parses optional front matter (e.g. `title`, `description`).
4. Splits the documents into text chunks (section-aware, based on headings and length).
5. Computes embeddings using `sentence-transformers`.
6. Stores chunks + embeddings + metadata (source path, `doc_id`, chunk index, section title)
   in a ChromaDB collection under `backend/data/chroma/`.

If you add or modify Markdown files, restart the backend container to re-ingest.
Optionally, you can set `INGEST_RESET=1` to drop and rebuild the collection from scratch.

### 2. Answering Questions (RAG Pipeline)

The frontend sends requests to:

```http
POST /chat
Content-Type: application/json

{
  "question": "How many vacation days do I have per year?"
}
```

The backend:

1. **Intent step:** Tries to map the question to a known intent (see below).
   If an intent is detected, a canonical question and recommended policy set are used.
2. Embeds the (canonical) question with the same sentence-transformer model used for ingestion.
3. Queries ChromaDB for the most relevant chunks (optionally restricted to selected policies or intent-specific policies).
4. **Uses Ollama LLM** to generate a natural, structured answer from the retrieved chunks (if Ollama is enabled).
5. Falls back to a simple message if Ollama is unavailable.
6. Returns JSON:

```json
{
  "answer": "Employees have 30 vacation days per calendar year. Unused days can generally be carried over until March 31 of the following year, after which they expire unless there is an approved exception.",
  "sources": [
    {
      "doc_id": "gitlab_vacation_policy.md",
      "section_title": "Annual Vacation Entitlement",
      "chunk_index": 1,
      "distance": 0.12
    }
  ],
  "ask_feedback": true
}
```

The frontend displays:

* the user question (`role: 'user'`)
* the bot answer (`role: 'bot'`) with a timestamp
* **source badges** showing which documents were used
* **loading indicators** during processing
* feedback buttons (👍 / 👎)

### 3. Feedback & Conversation State

The backend keeps a small in-memory `ConversationState`:

* current mode (`idle`, `choose_policies`, `await_policy_numbers`, `confirm_answer`)
* which policies (if any) the user has selected
* last question & last answer
* whether the last answer used all policies or only a subset

After each answer, the backend enters `confirm_answer` mode and expects feedback:

* **`yes` / `1` / 👍**
  → marks the answer as helpful, returns to `idle`.

* **`no` / `0` / 👎**
  → if the answer previously used only selected policies, it re-answers the *same question* using **all** policies. Otherwise, it explains that no clearer answer exists in the current documents.

If the user types something **else** in `confirm_answer` mode (e.g. a totally new question), the backend now interprets it as a **new question** and returns to the normal RAG pipeline instead of repeatedly printing “Answer not recognized”.

---

## Intent-Based Question Matching

A key feature is the **intent layer** that sits between the raw user question and the RAG engine.

> Goal: allow users to ask the **same logical question** in 4–6 different ways
> (with or without keywords) and still get **exactly the same answer text and sources**.

### 1. Intent Definitions (`question_intents.md`)

Intents and examples are defined in:

```text
backend/data/question_intents.md
```

This file is written in Markdown and groups questions by intent, e.g.:

```markdown
## Intent: vacation.days_per_year

Number of vacation days per year & carry-over rules.

- How many vacation days per year am I entitled to as an employee?
- What is my annual paid leave entitlement in days?
- How many days of annual leave do we get in this company?
- Can I carry over unused vacation days into the next year, and if so, until when?
- When do my remaining vacation days expire if I don’t use them?
- What happens to my unused vacation if I haven’t taken it by the end of the year?
```

All questions under one intent are considered **logically equivalent**.
This file is **not** ingested into ChromaDB.

### 2. IntentMatcher (`intents.py`)

The `IntentMatcher` class:

* loads `question_intents.md`
* reuses the same embedding model as the RAG engine
* embeds all example questions
* for each user question:

  1. finds the most similar example question via cosine similarity
  2. if similarity is high → accepts that intent
  3. if similarity is only moderate:

     * collects the top-k candidate intents
     * optionally asks Ollama:
       “Given these candidate intents and the user question, which intent ID is best?”
       (or `NONE` if nothing fits)

Each intent has:

* an `intent_id` (e.g. `vacation.days_per_year`)
* a short description
* a `canonical_question` (the version we always send into RAG)
* a list of recommended policy documents (e.g. `["gitlab_vacation_policy.md"]`)

### 3. Policy Mapping by Intent

Intent IDs use prefixes that map to policies, e.g.:

* `vacation.*` → `gitlab_vacation_policy.md`
* `working_hours.*` → `working_hours_policy.md`
* `remote_work.*` → `remote_work_policy.md`
* `data_protection.*` → `data_protection_and_it_security.md`
* `employee.rights_*` → `employee_rights_and_obligations.md`
* …

If the user didn’t manually select policies, the backend uses this mapping to choose a **sensible default** set of documents for the question.

### 4. Intent-Aware Answer Caching

To guarantee stable answers for paraphrases, the backend maintains a cache keyed by:

```text
(intent_id, policy_key)
```

where `policy_key` is:

* `"ALL"` if all policies are used, or
* a comma-separated list of selected policy IDs.

Workflow:

1. The **first** time an intent is used with a given policy selection:

   * RAG engine runs normally (retrieve → Ollama)
   * result (`answer` + `sources`) is stored in `intent_answer_cache`.

2. On all **later** questions that map to the same `(intent_id, policy_key)`:

   * the answer and sources are taken directly from the cache
   * the LLM is not called again
   * the user sees **identical text** and identical sources, even if their wording is different.

This makes the chatbot deterministic and consistent for policy questions.

### 5. Example: Vacation Entitlement

All of these questions:

* “How many vacation days per year am I entitled to as an employee?”
* “What is my annual paid leave entitlement in days?”
* “How many days of annual leave do we get in this company?”
* “Can I carry over unused vacation days into the next year, and if so, until when?”
* “When do my remaining vacation days expire if I don’t use them?”
* “What happens to my unused vacation if I haven’t taken it by the end of the year?”

map to the same intent: `vacation.days_per_year`.

Therefore, they all trigger:

* the same canonical question internally,
* the same set of policies (e.g. `gitlab_vacation_policy.md`),
* and, thanks to the cache, **exactly the same final answer + sources**.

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

To use the simple fallback method instead:

```yaml
OLLAMA_ENABLED: "false"
```

### How it Works

1. **Retrieval**: ChromaDB finds relevant document chunks.
2. **Intent layer** (if active): canonical question & cache selection.
3. **Generation**: Ollama generates a natural answer from question + context.
4. **Fallback**: If Ollama is unavailable, a generic message is returned.
5. **Post-processing**: Answer is cleaned (e.g. removing Markdown headers) and sent to the UI.

---

## UI Features

### 🌙 Dark Mode

The chat interface supports **Dark Mode** for comfortable viewing in low-light conditions:

* **Toggle button** in the header (🌙/☀️)
* **Automatic detection** of system preference
* **Persistent setting** saved in localStorage
* **Smooth transitions** between light and dark themes
* **Full theme support** for all UI elements (messages, inputs, badges, etc.)

### 📱 Fullscreen Layout

The chatbot uses the **full screen space** for optimal user experience:

* **100vh/100vw** layout (no wasted space)
* **No padding/margins** around the chat interface
* **Responsive design** that adapts to screen size
* **Professional appearance** suitable for production use

### Source Badges

Each bot response displays **source badges** showing which documents were used:

* Clean file names (no paths, no `.md` extension)
* Hover effects for better interactivity
* Visual indication of information sources
* Positioned below the answer text

### Loading Indicators

* **Typing indicator**: "Bot is typing..." animation during processing.
* **Spinner**: Animated spinner in the Send button.
* **Input disabled**: Prevents multiple simultaneous requests.
* **Smooth animations** for better visual feedback.

### Quick Feedback (👍/👎)

After each bot response, users can quickly provide feedback:

* **👍 Yes** button: Indicates the answer was helpful.
* **👎 No** button: Indicates the answer was not helpful.
* No typing required – just click a button instead of entering `yes` / `no`.
* The frontend sends these as short “yes/no” messages to `/chat`.

### Auto-Focus Input

The message input field is **automatically focused** for seamless typing:

* Focus on page load.
* Focus after sending.
* Focus after a bot response.

### Professional Header

* Title: "HR-Chat".
* Subtitle: "Questions about company policies".
* Connection status (only when offline).
* Dark Mode toggle (sun/moon icon).

---

## Interactive Policy Selection

The `/chat` endpoint implements a simple **conversational state machine** to make the bot more user-friendly and controllable.

### List available policies

If the user types:

* `list`
* `policy list`
* `policylist`
* `policies`

the backend responds with a numbered list of all policy files (`hr_policies/*.md`), including their titles (from front matter or first heading), for example:

```text
Here is the list of all available policies:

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

  → bot stores the selected document IDs and confirms:
  “I will now use only these policies … ask your question.”

* reply with `no` / `0`
  → bot will use **all** policies for subsequent questions.

If the input cannot be understood in this context, the bot replies with an **“unrecognized answer”** hint and repeats what is expected.

### Answer confirmation & fallback to all policies

After answering a question, the backend enters `confirm_answer` mode and expects feedback:

* `yes` / `1` / 👍
  → bot acknowledges and goes back to `idle`.

* `no` / `0` / 👎

  * if the initial answer used only a **subset of policies**, the bot automatically:

    1. re-answers the *same question* using **all** policies,
    2. shows the new answer,
    3. asks again if this was more helpful.

  * if the initial answer already used all policies, the bot explains that there is no clearer answer in the current documents and suggests rephrasing the question.

If the user types something else (e.g. a brand-new question), the bot now exits `confirm_answer` mode and treats the input as a **new question**.

### Starting a new conversation

At any time, the user can type:

* `new`
* `stop`
* `end`

This resets the conversation state (selected policies, last question/answer, mode).
The bot confirms that a new conversation has started.

---

#  Chatbot Analytics & Visualization Extension
 
**Tech Stack:** Python, Pandas, Matplotlib, Seaborn, FastAPI, Next.js



##  Überblick

This module is the **Business Intelligence Engine** of the chatbot. It extends the pure text assistant with the ability to analyze company data (Sales & HR) live and generate visual reports (charts) in real-time.

The system works as a **Self-Contained Service** and is completely decoupled from the RAG retrieval process to ensure maximum stability and performance.

---

##  Implemented Features & Integration

Integration into the main system occurs on two levels (Dual-Access-Strategy):

### 1. Conversational Analytics (Chat-Integration) 
The chatbot recognizes analytical intents in conversation.
* **Process:** If the user asks *"How were the Sales?"* or *"Show me the HR problems"*, a **Backend-Interceptor** (in FastAPI) intercepts this request.
* **Result:** The engine quickly generates the appropriate chart and sends it as a Markdown image directly into the chat history.
* **Tech:** The frontend (Next.js) uses `react-markdown` with a special configuration to safely render the generated Base64 streams as images.

### 2. Dashboard Access (Web-UI) 
For a quick overall overview without dialog.
* **Feature:** An **"Analytics"-Button** has been integrated into the chat interface.
* **Function:** A click opens a server-generated HTML dashboard (`/dashboard`) that visualizes all important KPIs (sales curves, ticket distributions) on one page.

---

##  Architecture & Design Decisions

All logic is encapsulated in the `ChatbotAnalytics` class. The design follows strict software engineering principles:

### 1. Independence (Mocking & Self-Healing)
The system uses a **Dummy Data Layer**. On startup, the engine automatically checks data integrity.
* *Self-Healing:* If CSV files are missing, the algorithm independently generates realistic test data (`mock_sales.csv`, `mock_hr_issues.csv`).
* *Advantage:* The visualization works guaranteed, even if the main database (ChromaDB) were offline.

### 2. High-Performance "In-Memory" Processing 
Charts are **not** stored as files on the server, but sent directly as **Base64-stream** to the frontend.

#### Why this approach?
* **Classic approach (Bad Practice):** Store temporary files (`temp.png`) on disk.
    * *Consequence:* I/O latency (slow) and "file corpses" that clutter the server.
* **Our approach (Best Practice):**
    1.  `Matplotlib` writes the chart to a byte buffer in RAM (`io.BytesIO`).
    2.  This buffer is directly encoded into a Base64 string.
    3.  The string is sent as payload via API.
* **Advantages:**
    * **Stateless:** Perfect for container environments (Docker/Kubernetes).
    * **Performance:** RAM accesses are significantly faster than disk I/O.
    * **Rendering:** Natively compatible with HTML/Markdown (`<img src="data:image/png;base64...">`).

---

##  Project Structure & Files

The Analytics component integrates seamlessly into the existing architecture:

```text
backend/
├── src/
│   ├── analytics_engine.py   # CORE: Logic, Data-Gen & Chart-Rendering
│   ├── app.py                # API: Integrates Engine & Dashboard-Route
│   └── data/                 # AUTO: CSV-Data (Sales & HR)
frontend/
├── app/
│   ├── components/
│   │   └── MessageBubble.tsx # UI: Markdown-Renderer for Base64-Images
│   └── ChatPage.tsx          # UI: Integration of Analytics-Button
```

## Installation & Demo

  #### Integration (Docker)
      
The module is part of the backend container.

1- Build containers: docker-compose up --build

2- Open chatbot: http://localhost:3000

3- Test: Click button or type "Show me Sales".

---

## Security-Testing Toolkit

This project contains a standalone Security-Testing module in the `/security/` folder.
The module is completely independent of the main RAG system and serves security testing as well as code quality.

### Functions

* **Dependency Vulnerability Scan (pip-audit)**
  Checks Python dependencies for known security vulnerabilities and generates a detailed JSON report.

* **Static Code Security Analysis (bandit)**
  Static analysis of Python code – detection of unsafe functions, potential injection vectors, missing validation, etc.

* **Endpoint Smoke Tests**
  Tests basic API endpoints (`/ping`, `/chat`) for availability, timeout behavior and correct error handling.

### Folder Structure

```text
security/
├── dependency_check.py       # pip-audit wrapper + JSON report
├── run_bandit.py             # Bandit static analysis + JSON report
├── endpoint_smoketests.py    # HTTP smoke tests for backend endpoints
└── README.md                 # Documentation of the security toolkit
```

### Execution

```bash
cd security
python dependency_check.py
python run_bandit.py
python endpoint_smoketests.py
```

### Reports

* `dependency_report.json`
* `bandit_report.json`

Goal: The Security module is an **independent extension module**, as required in the practical course.
It improves software quality and can optionally be integrated into CI pipelines.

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
* `data_protection_and_it_security.md`
* `company_overview.md`
* `employee_rights_and_obligations.md`
* `roles_and_career_levels.md`
* `leadership_and_feedback_policy.md`
* `misconduct_and_disciplinary_process.md`
* `internal_mobility_and_training.md`

Add intents in:

```text
backend/data/question_intents.md
```

(Only used by the intent layer, **not** ingested into Chroma.)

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
  * runs `ingest_md.py` (one-time ingestion of policies)
  * starts FastAPI on port **8000**
  * loads `question_intents.md` into the `IntentMatcher`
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

  * Professional "HR-Chat" interface
  * Source badges and loading indicators
  * Clean, user-friendly design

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
  * carry-over rules and expiry
  * vacation vs. remote-work interactions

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

* `employee_rights_and_obligations.md`, `company_overview.md`,
  `roles_and_career_levels.md`, `leadership_and_feedback_policy.md`,
  `misconduct_and_disciplinary_process.md`, `internal_mobility_and_training.md`,
  `data_protection_and_it_security.md`
  → questions about:

  * company structure and business units
  * employee rights and obligations
  * junior / senior / manager roles
  * leadership, feedback, misconduct and disciplinary process
  * internal mobility, training and mentoring
  * data protection and IT security rules

To extend the knowledge:

1. Add new `.md` policy files under `backend/data/hr_policies/`.
2. (Optional) Add corresponding intents and example questions under `backend/data/question_intents.md`.
3. Restart the backend container (or re-run `ingest_md.py` locally), which will re-ingest the policies and reload intents.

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

If you see a Next.js hydration warning about timestamps, note that the app formats timestamps in UTC in `lib/time.ts` to keep server+client consistent. Do not switch back to `toLocaleTimeString` without handling time zones.

### Chroma telemetry warnings

Messages like:

```text
Failed to send telemetry event ClientStartEvent: capture() takes 1 positional argument but 3 were given
```

are harmless. Telemetry is disabled via:

### python
    os.environ["ANONYMIZED_TELEMETRY"] = "false"
    os.environ["CHROMA_DISABLE_TELEMETRY"] = "1"


in `ingest_md.py` and `rag.py`.

### Ollama not responding

If answers are not using Ollama (fallback text appears):

* Check Ollama is running: `docker ps | grep ollama`
* Check model is downloaded: `docker exec -it ollama ollama list`
* Download model: `docker exec -it ollama ollama pull llama3.2:3b`
* Check logs: `docker logs backend | grep -i ollama`

### TypeScript build errors

If you see TypeScript errors during build:

* Ensure all null checks are in place (e.g., `message.sources && …`)
* Check that all types are properly defined in `frontend/lib/types.ts`
* Run `npm run build` locally to catch errors early.

### Dark Mode not persisting

If Dark Mode preference is not saved:

* Check browser localStorage is enabled.
* Clear browser cache and try again.
* The preference is saved with key `darkMode` in localStorage.

### Feedback buttons not appearing

If the 👍/👎 buttons don't appear after bot responses:

* Ensure the backend is returning `ask_feedback: true` in the response.
* Check browser console for any JavaScript errors.
* Verify that `onReaction` is passed correctly in `ChatWindow`.

---

## Authors / Course

* **Team:** ws25_26_apip_do1_grp02
* **Course:** Python – Praktikum (WS25/26), Hochschule Darmstadt
* **Supervisor:** Prof. Dr. Frank Bühler

---

## License

This project is provided as part of a university course.
For reuse or publication outside the course context, please clarify licensing with the course supervisor.

```

