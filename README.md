<div align="center">

# Oppora AI — RAG Email Generation Engine

**Production-grade Retrieval-Augmented Generation pipeline for sales outreach emails**

[![Python](https://img.shields.io/badge/Python-3.10%2B-blue?logo=python)](https://python.org)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.40-FF4B4B?logo=streamlit)](https://streamlit.io)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.111-009688?logo=fastapi)](https://fastapi.tiangolo.com)
[![Anthropic](https://img.shields.io/badge/Claude-Sonnet-orange?logo=anthropic)](https://anthropic.com)
[![Qdrant](https://img.shields.io/badge/Qdrant-Vector%20DB-red)](https://qdrant.tech)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

</div>

---

## Overview

**Oppora AI** is a production-ready Retrieval-Augmented Generation (RAG) system that generates high-converting sales outreach emails. It combines a curated knowledge base of expert-written emails with Anthropic's Claude to produce personalised, on-brand outreach — cold emails, follow-ups, and LinkedIn messages — across any industry, tone, and seniority level.

The system is accessible via a **Streamlit web app** for end users and a **FastAPI REST API** for programmatic access, with PostgreSQL handling user authentication and generation history.

---

## Architecture

```
┌──────────────────────────────────────────────────────────────────┐
│                          DATA LAYER                              │
│                                                                  │
│   oppora_email_dataset_560.jsonl  ──→  ingest.py  ──→  Qdrant   │
│         (560 expert-written emails)      (one-time)   (qdrant_db/) │
└──────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌──────────────────────────────────────────────────────────────────┐
│                        RAG CORE (main.py)                        │
│                                                                  │
│   User Query → retrieve.py → Top-3 similar emails from Qdrant   │
│                                   ↓                              │
│                  prompt.py → Builds full prompt with context     │
│                                   ↓                              │
│                  Anthropic Claude → Generates new email          │
└──────────────────────────────────────────────────────────────────┘
           │                                        │
           ▼                                        ▼
┌───────────────────────┐              ┌────────────────────────┐
│   Streamlit UI         │              │   FastAPI REST API      │
│   (app.py :8501)      │              │   (main.py :8000)      │
│                       │              │                        │
│  Login / Register     │              │  POST /generate        │
│  Generate email       │              │  POST /retrieve        │
│  Copy / Download      │              │  GET  /health          │
│  Generation history   │              │  Optional API key auth  │
└──────────┬────────────┘              └────────────────────────┘
           │
           ▼
┌───────────────────────┐
│  PostgreSQL (Auth +   │
│  Generation Logs)     │
│  (database.py)        │
│                       │
│  users table          │
│  email_logs table     │
└───────────────────────┘
```

---

## Features

- **RAG-powered generation** — retrieves the 3 most semantically similar expert emails before generating, ensuring style consistency
- **10 industries** — SaaS, Fintech, Healthcare, E-commerce, Logistics, Consulting, Manufacturing, Cybersecurity, HR, Marketing
- **5 email types** — cold email, follow-up 1, follow-up 2, breakup email, LinkedIn message
- **8 tones** — consultative, direct, technical, startup, professional, friendly, executive, founder-to-founder
- **Metadata filtering** — Qdrant filters by `email_type` and `industry` before vector search for precision retrieval
- **Post-processing pipeline** — subject capitalisation, em dash removal, HTML stripping, label normalisation
- **User authentication** — register/login via PostgreSQL
- **Generation logging** — every email generated is logged with full metadata
- **Dual interface** — Streamlit UI for users, FastAPI for API consumers
- **Lazy singleton pattern** — embedding model and Qdrant client loaded once per process for performance

---

## Tech Stack

| Component | Technology |
|---|---|
| LLM | Anthropic Claude (`claude-sonnet-4-6`) |
| Embedding Model | `intfloat/e5-large-v2` (1024-dim, cosine similarity) |
| Vector Database | Qdrant (local, on-disk) |
| Web UI | Streamlit |
| REST API | FastAPI + Uvicorn |
| User Auth & Logs | PostgreSQL via psycopg2 |
| Environment | Python 3.10+, python-dotenv |

---

## Project Structure

```
Oppora-RAG/
│
├── app.py                  # Streamlit web application (UI)
├── main.py                 # FastAPI app + generate_email() core function
├── retrieve.py             # Qdrant vector search (embedding + retrieval)
├── prompt.py               # System prompt + dynamic user prompt builder
├── ingest.py               # One-time data ingestion into Qdrant
├── database.py             # PostgreSQL auth & generation logging
├── config.py               # Centralised config from .env
│
├── data/
│   └── oppora_email_dataset_560.jsonl   # Knowledge base (560 expert emails)
│
├── qdrant_db/              # Qdrant vector index (auto-created by ingest.py)
│
├── .env.example            # Environment variable template (copy to .env)
├── requirements.txt        # Python dependencies
└── README.md
```

---

## Quickstart

### 1. Clone the Repository

```bash
git clone https://github.com/ranjithjunnu09/Oppora-RAG.git
cd Oppora-RAG
```

### 2. Create & Activate Virtual Environment

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# macOS / Linux
source venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables

```bash
cp .env.example .env
```

Edit `.env` and fill in your values:

```env
ANTHROPIC_API_KEY=your-anthropic-api-key-here
ANTHROPIC_MODEL=claude-sonnet-4-6

PG_HOST=localhost
PG_PORT=5432
PG_DATABASE=Oppora_db
PG_USER=postgres
PG_PASSWORD=your-postgres-password-here
```

### 5. Set Up PostgreSQL

Create the required tables in your PostgreSQL database:

```sql
CREATE TABLE users (
    id       SERIAL PRIMARY KEY,
    username VARCHAR(100) UNIQUE NOT NULL,
    password TEXT NOT NULL
);

CREATE TABLE email_logs (
    id              SERIAL PRIMARY KEY,
    username        VARCHAR(100),
    query           TEXT,
    generated_email TEXT,
    email_type      VARCHAR(50),
    industry        VARCHAR(100),
    tone            VARCHAR(50),
    created_at      TIMESTAMP DEFAULT NOW()
);
```

### 6. Ingest the Knowledge Base

This step embeds all 560 emails and loads them into Qdrant. Run it **once**:

```bash
python ingest.py
```

Expected output:
```
Loading Embedding Model: intfloat/e5-large-v2
Embedding Dimension: 1024
Using Existing Collection: oppora_email_knowledge
Indexed Records: 560
```

### 7. Run the Application

**Option A — Streamlit UI (recommended for users)**
```bash
streamlit run app.py
```
Opens at `http://localhost:8501`

**Option B — FastAPI REST API (for developers)**
```bash
python main.py
```
Opens at `http://localhost:8000`
Swagger docs at `http://localhost:8000/docs`

---

## API Reference

### `POST /generate`

Generate a sales outreach email using RAG + Claude.

**Request:**
```json
{
  "query": "A consultative cold email for a VP of Customer Success at a 150-person SaaS company...",
  "top_k": 3,
  "email_type": "cold_email",
  "industry": "SaaS / Tech",
  "tone": "consultative"
}
```

**Response:**
```json
{
  "email": "Subject: Your onboarding drop-off...\n\nEmail:\n...",
  "sources": [...],
  "sources_count": 3,
  "model_used": "claude-sonnet-4-6"
}
```

### `POST /retrieve`

Search the Qdrant vector database directly without generating.

**Request:**
```json
{
  "query": "follow-up email for fintech VP",
  "top_k": 5,
  "email_type": "followup_1",
  "industry": "Fintech / Payments / Banking"
}
```

### `GET /health`

Returns `{ "status": "ok" }` when the API is running.

---

## How RAG Works Here

```
1. User submits a query describing the email they need

2. retrieve.py embeds the query using e5-large-v2
   → cosine similarity search against 560 emails in Qdrant
   → optional metadata filters: email_type, industry
   → returns top-3 most relevant expert emails

3. prompt.py builds the full prompt:
   → SYSTEM_PROMPT (Oppora persona + 13 formatting rules)
   → USER_PROMPT (query + 3 retrieved examples as context)

4. Claude generates a brand-new email:
   → learns patterns from the 3 retrieved examples
   → never copies verbatim
   → follows tone, length, CTA, and variable rules

5. Post-processing:
   → fix subject line newline
   → capitalise subject
   → remove em dashes
   → strip HTML tags
   → normalise Email: label

6. Result returned to UI / API
```

---

## Configuration Reference

All settings are in [`config.py`](config.py) and read from `.env`:

| Variable | Default | Description |
|---|---|---|
| `ANTHROPIC_API_KEY` | — | **Required.** Your Anthropic API key |
| `ANTHROPIC_MODEL` | `claude-sonnet-4-6` | Claude model version |
| `QDRANT_PATH` | `./qdrant_db` | Local path for Qdrant vector index |
| `COLLECTION_NAME` | `oppora_email_knowledge` | Qdrant collection name |
| `EMBEDDING_MODEL` | `intfloat/e5-large-v2` | SentenceTransformer model |
| `DATASET_PATH` | `./data/oppora_email_dataset_560.jsonl` | Knowledge base path |
| `PG_HOST` | `localhost` | PostgreSQL host |
| `PG_PORT` | `5432` | PostgreSQL port |
| `PG_DATABASE` | `Oppora_db` | Database name |
| `PG_USER` | `postgres` | Database user |
| `PG_PASSWORD` | — | **Required.** Database password |
| `API_KEY` | _(empty)_ | Optional API key for FastAPI endpoints |

---

## Knowledge Base

The knowledge base (`data/oppora_email_dataset_560.jsonl`) contains **560 expert-written outreach emails**, each with rich structured metadata:

| Field | Description |
|---|---|
| `industry` | Target industry vertical |
| `seniority` | Target prospect seniority (C-suite, VP, Director, etc.) |
| `email_type` | cold_email / followup_1 / followup_2 / followup_3_breakup / linkedin |
| `tone` | consultative / direct / technical / startup / professional / friendly / executive / founder_to_founder |
| `angle` | The core insight or reframe used in the email |
| `trigger` | The buying signal or event that prompted outreach |
| `offer_summary` | What is being offered |
| `proof` | Social proof or case study reference |
| `metric` | Quantified result (e.g. "reduced churn by 35%") |
| `subject` | Email subject line |
| `body` | Full email body |

---

## Supported Email Types & Tones

**Email Types:**
- `cold_email` — Initial outreach with subject line + body (under 80 words)
- `followup_1` — First follow-up, threaded reply (under 50 words)
- `followup_2` — Second follow-up with a data point or case study (under 70 words)
- `followup_3_breakup` — Final breakup email, door left open (under 38 words)
- `linkedin` — LinkedIn connection request or InMail (under 300 characters)

**Tones:**
`consultative` · `direct` · `technical` · `startup` · `professional` · `friendly` · `executive` · `founder_to_founder`

---

## Contributing

Pull requests are welcome. For major changes, please open an issue first to discuss what you'd like to change.

1. Fork the repo
2. Create your feature branch: `git checkout -b feature/your-feature`
3. Commit your changes: `git commit -m 'Add your feature'`
4. Push to the branch: `git push origin feature/your-feature`
5. Open a Pull Request

---

## License

This project is licensed under the MIT License. See [LICENSE](LICENSE) for details.

---

<div align="center">
Built with ❤️ by <a href="https://github.com/ranjithjunnu09">Ranjith Junnu</a>
</div>
