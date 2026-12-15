# AgriAgent: an agentic AI copilot for Indian farmers

[![CI](https://github.com/paramesh502/agri-agent/actions/workflows/ci.yml/badge.svg)](https://github.com/paramesh502/agri-agent/actions/workflows/ci.yml)

A chat assistant that answers crop questions from a local knowledge base, diagnoses
leaf diseases from photos, gives weather-based spray advice and looks up mandi
prices. A LangGraph ReAct agent decides which of these tools to call for each
question. Every service it uses has a free tier.

## The problem

Advice on pests, fertiliser, weather and prices sits in separate places (extension
guides, weather sites, the Agmarknet portal), and none of it answers a direct
question like *"Can I spray on my tomatoes tomorrow?"*. That needs the weather
forecast **and** crop-protection guidance at once.

## How it works

```
Next.js chat UI ──▶ FastAPI ──▶ farmer memory (SQLite by default, PostgreSQL optional)
                       │
                       ▼
             LangGraph ReAct agent (Gemini 2.5 Flash-Lite, tool calling)
          ┌──────────────┼──────────────┐
          ▼              ▼              ▼
      rag_tool      weather_tool    market_tool          + /vision/analyze
   hybrid retrieval  OpenWeather    data.gov.in            (Gemini vision,
   over Chroma       forecast +     Agmarknet              leaf photo → diagnosis)
                     spray rules    prices
```

1. **Memory.** Each message is scanned with regular expressions for crops, farm
   area and location. These are saved to the farmer's profile and injected into
   the agent's system prompt, so later answers use them.
2. **Agent loop.** The agent node calls Gemini with three bound tools. Any tool
   calls run in a tool node, and the results go back to the model until it answers.
3. **Retrieval** (`app/rag/retriever.py`). Dense search (BGE-large embeddings in
   ChromaDB) and BM25 keyword search each return 20 candidates from the whole
   knowledge base. The union is reranked by a FlashRank cross-encoder down to 5
   chunks. The BM25 index is built once and rebuilt only when the collection changes.
4. **Spray advisory** (`app/tools/weather_tool.py`). Deterministic rules over the
   next 24 h forecast: rain, wind speed and humidity give SAFE / CAUTION / NOT_SAFE.
5. **Vision** (`app/vision/disease_detector.py`). An uploaded leaf photo (max 10 MB)
   is sent to Gemini with a structured prompt that asks for disease, confidence,
   treatment and prevention.

## Tech stack

| Layer | Used |
|---|---|
| Agent | LangGraph, LangChain, Gemini 2.5 Flash-Lite (`langchain-google-genai`) |
| Retrieval | ChromaDB (embedded), `BAAI/bge-large-en-v1.5`, `rank-bm25`, FlashRank |
| Backend | FastAPI, SQLAlchemy 2 (async), Alembic, structlog |
| Database | SQLite (default) or PostgreSQL via `asyncpg` |
| External APIs | OpenWeather, data.gov.in (Agmarknet), Google Gemini |
| Frontend | Next.js 15, React 19, Tailwind CSS |
| Tooling | Docker Compose, pytest, GitHub Actions |

## Knowledge base

`backend/data/pdfs/` holds five plain-text crop guides (rice, tomato,
cotton/wheat, fertiliser/soil, IPM/pesticides). They summarise recommendations
attributed to ICAR institutes. They are condensed guides, not verbatim official
publications. `scripts/download_data.py` can fetch public NIPHM PDFs to add more.

A prebuilt Chroma index is committed in `backend/data/chroma_db/` so the app
works without running ingestion. After changing the guides or the embedding code,
rebuild it:

```bash
cd backend && python -m app.rag.ingest
```

## Project structure

```
backend/
  app/
    agents/       LangGraph graph and system prompt
    api/routes/   chat, vision, farmer, weather, market
    rag/          ingest, embeddings, hybrid retriever, reranker
    tools/        weather, market and RAG tool wrappers
    vision/       Gemini leaf-disease detector
    memory/       profile extraction + conversation persistence
    models/, db/  SQLAlchemy models and engine
  migrations/     Alembic
  tests/
frontend/src/     Next.js app router UI
scripts/          setup, dev runner, data download
docker-compose.yml
```

## Setup

Prerequisites: Python 3.11+, Node.js 20+. Docker is optional.

```bash
cp backend/.env.example backend/.env    # add your API keys
bash scripts/setup.sh                   # backend venv + frontend npm install
```

| Key in `backend/.env` | Needed for | Get one |
|---|---|---|
| `GEMINI_API_KEY` | chat agent and vision (required) | aistudio.google.com |
| `OPENWEATHER_API_KEY` | weather tool | openweathermap.org |
| `DATA_GOV_API_KEY` | market prices | data.gov.in |

The first chat that uses retrieval downloads the BGE-large and FlashRank models
(about 1.4 GB) from Hugging Face.

### Run locally (SQLite, no Docker)

```bash
cd backend && source .venv/bin/activate && uvicorn app.main:app --reload --port 8000
cd frontend && npm run dev     # http://localhost:3000
```

API docs are served at `http://localhost:8000/docs`.

### Run with Docker Compose (PostgreSQL)

```bash
docker compose up --build
```

This starts PostgreSQL, the backend (with `DATABASE_URL` pointing at Postgres)
and the frontend. The compose file also starts a `chromadb` server, which the
backend does not use yet: retrieval reads the embedded index in
`backend/data/chroma_db/`.

## API

| Method | Path | Purpose |
|---|---|---|
| POST | `/api/v1/chat/` | `{session_id, message}` → agent answer, tool calls, farmer context |
| GET | `/api/v1/chat/history/{session_id}` | conversation history |
| POST | `/api/v1/vision/analyze` | leaf image upload → diagnosis |
| GET | `/api/v1/weather/{location}` | forecast + spray advisory |
| GET | `/api/v1/market/prices?crop=&state=` | Agmarknet prices |
| GET / PUT | `/api/v1/farmer/profile...` | read / update the stored profile |
| GET | `/health` | liveness |

There is no authentication. A session is identified by a client-generated UUID,
so don't deploy it publicly as-is.

## Tests

```bash
cd backend
pip install -r requirements-dev.txt
pytest
```

Covered: profile-extraction patterns, spray-advisory rules, BM25 search and its
cache, candidate merging, and the health endpoint. The agent loop, the external
APIs and the vision call aren't covered (they need live keys). CI runs the
backend tests plus a frontend type-check and production build on every push.

## Limitations and next steps

- Profile extraction uses regular expressions (English only, a fixed crop list).
- No retrieval evaluation set yet, so answer quality isn't measured.
- The vision diagnosis comes straight from Gemini. No local model is trained or evaluated.
- Next: an evaluation set for retrieval, authentication, and switching retrieval
  to the Chroma server when running under Compose.
