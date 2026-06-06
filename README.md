# AgriAgent — Agentic AI Copilot for Farmers

An end-to-end Agentic AI system that helps Indian farmers with crop advice, disease detection, weather-based spray decisions, and live market prices. **100% free to run.**

```
Frontend (Next.js 14)
        │
        ▼
FastAPI Backend  ──── PostgreSQL (farmer memory)
        │
        ▼
LangGraph ReAct Agent
        │
   ┌────┼────┬──────────┐
   ▼    ▼    ▼          ▼
  RAG  Weather  Market  Vision
  Tool   Tool    Tool   Tool
   │                      │
ChromaDB              Gemini Flash
(BGE embeddings)       (free vision)
```

## Free Stack

| Component | Service | Free Tier |
|---|---|---|
| LLM + Tool Calling | **Groq** — Llama 3.3 70B | 14,400 req/day |
| Vision / Disease Detection | **Google Gemini 1.5 Flash** | 1,500 req/day |
| RAG Embeddings | **BGE-large** (local, sentence-transformers) | Unlimited |
| Weather + Spray Advisory | **OpenWeather** free tier | 1,000 calls/day |
| Market Prices | **Agmarknet / data.gov.in** | Unlimited |
| Vector DB | **ChromaDB** (local Docker) | Unlimited |
| Database | **PostgreSQL** (local Docker) | Unlimited |

## Features

| Feature | Technology |
|---|---|
| Crop Q&A | RAG over ICAR/KVK PDFs · ChromaDB · BGE-large · BM25 hybrid · FlashRank reranker |
| Disease Detection | Gemini 1.5 Flash multimodal vision (free) |
| Weather + Spray Advisory | OpenWeather API · autonomous tool calling |
| Market Prices | Agmarknet / data.gov.in real-time API |
| Farmer Memory | PostgreSQL · NLP profile extraction · conversation history |
| Agent Orchestration | LangGraph ReAct (tool-calling loop) |
| Frontend | Next.js 14 · TailwindCSS · chat UI with disease cards |
| Deployment | Docker Compose · async FastAPI |

## Quickstart

### 1. Clone & configure

```bash
git clone <repo>
cd agri-agent
cp backend/.env.example backend/.env
# Edit backend/.env — add your 3 free API keys
```

Required keys in `backend/.env` — **all free**:
```
GROQ_API_KEY=gsk_...         # console.groq.com — sign up, get key instantly
GEMINI_API_KEY=AIza...       # aistudio.google.com → Get API Key
OPENWEATHER_API_KEY=...      # openweathermap.org → free tier
DATA_GOV_API_KEY=...         # data.gov.in → register free
```

### 2. Install dependencies

```bash
bash scripts/setup.sh
```

### 3. Download agricultural data

```bash
python scripts/download_data.py
```

### 4. Start infrastructure + ingest PDFs

```bash
docker-compose up -d postgres chromadb
cd backend
source .venv/bin/activate
python -m app.rag.ingest
```

### 5. Start dev servers

```bash
bash scripts/dev.sh
```

Open **http://localhost:3000**

---

## API Reference

### POST /api/v1/chat/
```json
{ "session_id": "uuid", "message": "How do I control aphids on tomatoes?" }
```
Returns agent response + tool calls used.

### POST /api/v1/vision/analyze
Upload a crop leaf image (JPEG/PNG/WebP). Returns disease diagnosis, treatment, and prevention.

### GET /api/v1/weather/{location}
Current conditions + 24-hour forecast + spray advisory.

### GET /api/v1/market/prices?crop=tomato&state=Karnataka
Live mandi prices from Agmarknet.

### GET /api/v1/farmer/profile/{session_id}
Farmer's stored crop profile and location.

---

## Project Structure

```
agri-agent/
├── backend/
│   ├── app/
│   │   ├── agents/          # LangGraph agent graph
│   │   ├── api/routes/      # FastAPI routes
│   │   ├── rag/             # Ingest · embeddings · retriever · reranker
│   │   ├── tools/           # Weather · Market · RAG tool wrappers
│   │   ├── vision/          # Claude multimodal disease detector
│   │   ├── memory/          # Farmer profile + conversation persistence
│   │   ├── models/          # SQLAlchemy ORM models
│   │   └── core/            # Config · logging
│   ├── migrations/          # Alembic schema migrations
│   ├── tests/               # Pytest unit + integration tests
│   └── data/pdfs/           # ICAR/KVK knowledge base PDFs
├── frontend/
│   └── src/
│       ├── app/             # Next.js app router pages
│       ├── components/      # Chat UI · Disease card · Farmer profile
│       ├── lib/             # API client · session management
│       └── types/           # TypeScript interfaces
├── scripts/                 # setup · dev · data download
└── docker-compose.yml
```

## Running Tests

```bash
cd backend
source .venv/bin/activate
pip install pytest pytest-asyncio httpx
pytest tests/ -v
```

## Deployment (Production)

```bash
docker-compose up --build -d
```

All four services start: `postgres`, `chromadb`, `backend`, `frontend`.

---

## Resume Bullet Points

> **AgriAgent — Agentic AI Copilot for Farmers**
> - Built multi-agent agricultural assistant using LangGraph (ReAct), FastAPI, and Groq-hosted Llama 3.3 70B.
> - Implemented hybrid RAG (dense BGE-large + BM25 + FlashRank cross-encoder reranking) over ICAR/KVK PDFs with ChromaDB.
> - Integrated weather (OpenWeather) and market-price (Agmarknet) tools for autonomous decision support via tool calling.
> - Added multimodal crop disease diagnosis using Google Gemini 1.5 Flash vision API.
> - Developed persistent farmer memory with NLP-based profile extraction and conversation history in PostgreSQL.
> - Deployed full stack with Docker Compose: async FastAPI backend + Next.js 14 + TailwindCSS frontend.
