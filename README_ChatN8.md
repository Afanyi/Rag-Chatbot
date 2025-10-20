#  ChatN8 – KI-gestützter Business-Chatbot
**„Der smarte Gesprächspartner für Unternehmensdaten“**  
_Analysiert, versteht und erklärt Business-Daten in natürlicher Sprache._

---

##  Projektbeteiligte
Team: ChatN8 Development Group  
Rollen:
| Bereich | Aufgaben | Verantwortliche |
|----------|-----------|----------------|
| **NLU / Intent & Entity** | Intent-ML, spaCy-Modelle, Tests | 1–2 Personen |
| **Data & Analytics** | ETL, KPI-Logik, Pandas-Abfragen | 1–2 Personen |
| **Forecast / ML** | Prophet / ARIMA, Anomalien, Modellbewertung | 1 Person |
| **Chat Engine / Logik** | Kontextmanagement, Empfehlungssystem | 1 Person |
| **UI / Visualisierung** | Streamlit-Chat, Diagramme (Plotly) | 1–2 Personen |
| **Testing & Doku** | pytest, README, UML, Präsentation | 1 Person |

---

##  Projektidee & Zielsetzung

**ChatN8** ist ein KI-gestützter Business-Chatbot, der Unternehmensdaten analysiert, interpretiert und visualisiert.  
Er liefert **Geschäftskennzahlen (KPIs)** auf natürliche Fragen und erklärt sie in verständlicher Sprache.  

Beispielhafte Nutzereingaben:
- „Wie war der Umsatz im letzten Quartal?“  
- „Gibt es Auffälligkeiten im Juli?“  
- „Zeig mir eine Prognose für den nächsten Monat.“

ChatN8 agiert **ruhig, professionell und kontextbewusst** – nach der Antwort schlägt er optional **folgende sinnvolle Fragen** vor.

###  Hauptziele
- Entwicklung eines intelligenten, modularen Chatbots für Business Analytics  
- Kombination aus **Datenanalyse, Machine Learning und NLP**  
- Integration von **Forecasting- und Anomalieerkennung**  
- Benutzerfreundliche **Chatoberfläche mit Visualisierung**  
- Demonstration eines **vollständigen, teamfähigen Python-Prototyps**  

---

## Systemarchitektur

```mermaid
flowchart TD
    A[ Nutzer] --> B[ Chat-Interface (React + Next.js)]
    B --> C[ NLU-Modul (Intent & Entity)]
    C --> D[Analytics Engine (KPIs / Forecasts / Anomalien)]
    D --> E[ Recommendation-Modul (Kontext & Folgefragen)]
    E --> F[ Antwortgenerator (Text + Diagramm)]
    F --> B
```

### Technologische Basis
| Ebene | Technologien |
|--------|--------------|
| **Frontend (Chat-UI)** | React, Next.js, Plotly / Matplotlib |
| **KI & Datenanalyse** | Python, pandas, numpy, prophet, spaCy, scikit-learn |
| **Orchestrierung** | n8n (Workflows, Automatisierung, Integrationen) |
| **Backend / API** | FastAPI, uvicorn |
| **Datenmanagement** | SQLite / PostgreSQL, SQLAlchemy |
| **Testing & Qualität** | pytest, mypy, black, ruff |

---

##  Architekturbild (vereinfachtes UML-Klassendiagramm)

```mermaid
classDiagram
    class ChatInterface {
      +display_message()
      +send_query()
    }

    class NLU {
      +classify_intent(text)
      +extract_entities(text)
    }

    class AnalyticsEngine {
      +load_data()
      +calculate_KPIs()
      +detect_anomalies()
      +forecast_trends()
    }

    class RecommendationEngine {
      +analyze_context()
      +suggest_next_questions()
    }

    class DataManager {
      +fetch_data()
      +update_data()
      +clean_transform()
    }

    ChatInterface --> NLU
    NLU --> AnalyticsEngine
    AnalyticsEngine --> RecommendationEngine
    RecommendationEngine --> ChatInterface
    DataManager --> AnalyticsEngine
```

---

##  Vorgehensweise & Meilensteine

| Phase | Zeitraum | Aufgaben |
|--------|-----------|-----------|
| **1. Planung & Setup** | Woche 1–2 | Thema fixieren, Datenquellen wählen, GitLab-Struktur, MVP definieren |
| **2. Basisfunktionalität** | Woche 3–4 | Intent-Erkennung, Entity-Parsing, Chat-Flow |
| **3. Datenanalyse** | Woche 5–6 | KPI-Berechnung, Forecasting, Anomalien |
| **4. Kontext & Empfehlungen** | Woche 7 | Empfehlungssystem und Dialoglogik |
| **5. Testing & Dokumentation** | Woche 8 | Unit-Tests, UML, README, Demo-Vorbereitung |

---

##  Funktionsumfang (Implementierte Features)

| Kategorie | Beschreibung |
|------------|---------------|
| **Intent Recognition** | ML-Modell klassifiziert Nutzerabsichten (scikit-learn, TfidfVectorizer) |
| **Entity Extraction** | Extrahiert Zeiträume, Produkte, Regionen (spaCy, regex) |
| **Analytics Engine** | Berechnet KPIs, Trends und Reports (pandas, numpy) |
| **Forecasting** | Zeitreihen-Prognosen mit Prophet / statsmodels |
| **Anomaly Detection** | Isolationsbasiertes Erkennen von Ausreißern |
| **Kontextmanagement** | Beobachtet Gesprächsverlauf, steuert Antworten |
| **Empfehlungssystem** | Schlägt Folgefragen kontextsensitiv vor |
| **Visualisierung** | Dynamische Charts im Chat (Plotly / Matplotlib) |
| **Workflow-Orchestrierung** | n8n automatisiert Datenupdates, Report-Trigger, Slack/E-Mail-Integrationen |

---

##  Datenquellen & Pipeline

**Datenherkunft:**  
→ Öffentliche Quellen (Kaggle, Google Dataset Search, Open Data Portale)  
→ Themen: Umsätze, Markttrends, HR-Daten  

**Verarbeitung über n8n:**
```
Kaggle CSV → n8n Workflow → Datenvalidierung & Formatierung → JSON/CSV
  ↓
Zentrale Datenbank (SQLite/PostgreSQL)
  ↓
Python-Module (pandas, SQLAlchemy)
  ↓
ChatN8 (Analyse & Visualisierung)
```

**Kriterien:**  
- Offene Lizenzen (CC, Open Data)  
- Gute Datenqualität und Aktualisierbarkeit  
- Formate: CSV, Excel oder JSON  

---

##  Beispiel-Dialog

```
 Nutzer: Wie war der Umsatz im Juli 2024?
 ChatN8: Der Umsatz im Juli 2024 beträgt 86.000 € (+3 % gegenüber Juni).
 (zeigt Diagramm)

 Nutzer: Hast du Vorschläge?
 ChatN8: Du könntest fragen:
   – „Zeig mir eine Prognose für August.“
   – „Vergleiche mit Q2 vom Vorjahr.“
```

---

## Projektstruktur

```
/chatn8
├── data/
│   ├── raw/
│   └── processed/
├── src/
│   ├── nlu/
│   │   ├── intent_clf.py
│   │   └── entities.py
│   ├── analytics/
│   │   ├── metrics.py
│   │   └── models.py
│   ├── bot/
│   │   ├── context.py
│   │   └── recommendations.py
│   └── ui/
│       └── app.py
└── tests/
    ├── test_intent.py
    ├── test_entities.py
    └── test_metrics.py
```

---

##  Offene Punkte
- Wahl der finalen Datenbank (SQLite vs. PostgreSQL)  
- Datenschutzrichtlinien bei realen Unternehmensdaten  
- Evaluation zusätzlicher LLM-Integration (z. B. GPT-5)  
- Authentifizierungs- und Zugriffskontrollkonzept  
- Entscheidung: Self-Hosting oder Cloud-Deployment  
- CI/CD-Integration (GitLab-Pipeline, automatisierte Tests)

---

##  Lernziele & Nutzen
- Anwendung von **Python, KI und Datenanalyse** in einem realistischen Business-Szenario  
- Verständnis von **NLP, ML und Forecasting**  
- Aufbau eines **modularen, teamfähigen Softwareprojekts**  
- Entwicklung einer **UX-optimierten Chat-Oberfläche**  
- Verbindung von **Business Intelligence und künstlicher Intelligenz**

---

##  Erweiterungsmöglichkeiten
- Automatische Report-Generierung (Text-Zusammenfassungen via LLMs)  
- Integration in **Slack, Teams oder E-Mail-Workflows**  
- Semantische Suche für ähnliche Anfragen  
- Dashboard-Export (PDF, Excel, HTML)

---

###  Erwartetes Ergebnis
Ein **funktionsfähiger, kontextbewusster KI-Chatbot**,  
der Unternehmensdaten **analysiert, visualisiert und erklärt**,  
sowie **intelligente Folgefragen und Reports** generiert –  
ein Paradebeispiel für **AI-driven Business Analytics mit Python und n8n**.
