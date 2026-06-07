# AgriAgent — Complete Project Deep Dive & Interview Preparation

---

## PART 1 — PROJECT OVERVIEW

### What is AgriAgent?

AgriAgent is a production-grade **Agentic AI system** built for Indian farmers. It combines multiple AI capabilities — RAG, tool calling, multimodal vision, and persistent memory — into a single conversational assistant that can answer farming questions, detect crop diseases from images, check live weather, and fetch real mandi prices.

### The Problem It Solves

Indian farmers face three core problems:
1. **Knowledge gap** — Pest/disease identification requires expertise most farmers don't have access to
2. **Fragmented information** — Weather, market prices, and agri-advice are on separate platforms
3. **Language/access barrier** — Government agricultural resources (ICAR/KVK) are not easily queryable

AgriAgent solves all three in a single chat interface.

---

## PART 2 — ARCHITECTURE

### High-Level Architecture

```
User (Browser)
     │
     ▼
Next.js 14 Frontend (Port 3000)
     │  REST API calls
     ▼
FastAPI Backend (Port 8000)
     │
     ├── Memory Layer ──────────────────── SQLite / PostgreSQL
     │     └── Farmer profile extraction        (persistent)
     │         Conversation history
     │
     └── LangGraph ReAct Agent
               │
         ┌─────┼──────┬─────────────┐
         ▼     ▼      ▼             ▼
      RAG    Weather  Market     Vision
      Tool    Tool     Tool       Tool
         │     │        │           │
    ChromaDB  OpenWeather  data.gov.in  Gemini
    (local)   API (free)   Agmarknet   Vision
         │
    BGE-large embeddings (local)
    BM25 sparse retrieval
    FlashRank cross-encoder reranker
```

### Request Flow (step by step)

1. User types a message in the chat UI
2. Frontend POSTs to `/api/v1/chat/`
3. FastAPI extracts crop/location info from message → saves to SQLite
4. Farmer context (crops, location) is loaded from database
5. LangGraph agent receives: message + farmer context + conversation history
6. Agent (Gemini 2.0 Flash) decides which tool(s) to call
7. Tool results flow back to the agent
8. Agent synthesizes final answer
9. Answer saved to conversation history → returned to frontend
10. Frontend renders markdown response with tool-call badges

---

## PART 3 — TECH STACK (with why each was chosen)

| Layer | Technology | Why |
|---|---|---|
| LLM | Google Gemini 2.0 Flash | Free tier (15 RPM), excellent tool calling support |
| Vision | Google Gemini 2.0 Flash | Same API, handles image + text in one call |
| Agent Framework | LangGraph | Stateful graph-based agent; handles multi-step tool loops better than simple chains |
| RAG Embeddings | BGE-large-en-v1.5 | Best open-source retrieval model; runs locally, no API cost |
| Vector DB | ChromaDB (local persistent) | No server needed for dev; cosine similarity search |
| Sparse Retrieval | BM25 (rank-bm25) | Keyword-based; catches exact term matches that dense retrieval misses |
| Reranker | FlashRank (ms-marco-MiniLM) | Cross-encoder; re-scores top candidates by relevance; no GPU needed |
| Backend | FastAPI + async SQLAlchemy | Async Python; auto-generates API docs; type-safe |
| Database | SQLite (dev) / PostgreSQL (prod) | Persistent farmer memory; zero-config for local dev |
| Frontend | Next.js 14 + TailwindCSS | App Router; fast builds; Tailwind for rapid UI |
| Deployment | Docker Compose | One-command production spin-up |

---

## PART 4 — FEATURE DEEP DIVE

### Feature 1: RAG (Retrieval Augmented Generation)

**What it does:** When a farmer asks "How do I control aphids on tomatoes?", the agent searches an agricultural knowledge base built from ICAR/KVK documents and uses retrieved text as context for the LLM.

**How the pipeline works:**

```
Query: "How to control aphids on tomatoes?"
    │
    ├── Dense Retrieval (ChromaDB)
    │     Query → BGE-large embedding → cosine similarity → top 20 chunks
    │
    ├── Sparse Retrieval (BM25)
    │     Query → BM25 keyword scoring → top 20 chunks
    │
    ├── Union + Deduplicate
    │     Combined candidate set
    │
    └── Cross-Encoder Reranking (FlashRank)
          Score each candidate against query → top 5 final chunks
```

**Why hybrid retrieval?**
- Dense (embeddings) captures semantic similarity: "aphid" ↔ "sucking pest"
- Sparse (BM25) captures exact matches: "Imidacloprid 17.8 SL @ 0.3ml/L"
- Together they are more robust than either alone

**Why reranking?**
- Embedding similarity is a proxy for relevance, not perfect
- Cross-encoder reads query + document together → more accurate relevance score
- Reduces top-20 to top-5 with higher precision

**Chunking strategy:**
- `RecursiveCharacterTextSplitter` with 512 token chunks, 64 token overlap
- Overlap ensures context isn't lost at chunk boundaries
- Separators in order: `\n\n`, `\n`, `. `, ` ` — respects document structure

---

### Feature 2: LangGraph ReAct Agent

**What is ReAct?**
ReAct = Reasoning + Acting. The agent loop:
```
Thought → Action (tool call) → Observation (tool result) → Thought → ...→ Final Answer
```

**LangGraph graph structure:**
```python
agent_node → [if tool_calls] → tool_executor_node → agent_node
           → [if no tool_calls] → END
```

**Why LangGraph over plain LangChain?**
- LangGraph is stateful — it maintains full message history as a graph state
- Supports cycles (agent can call multiple tools in sequence)
- Conditional edges allow dynamic routing
- Better for production: checkpointing, streaming, human-in-the-loop

**Tool calling:**
- Tools are decorated Python async functions with type hints
- LLM sees tool name + docstring + parameter types
- LLM returns structured JSON with tool name + args
- Executor runs the tool, returns result as ToolMessage
- LLM reads tool results and decides next step

---

### Feature 3: Weather Tool + Spray Advisory

**What it does:** Calls OpenWeather API and returns current conditions + 24-hour forecast. Adds an intelligent spray advisory based on:
- Rain > 0.5mm in next 24h → "NOT_SAFE: Do not spray"
- Wind > 15 km/h → "NOT_SAFE: High winds"
- Humidity > 90% → "CAUTION: Spray early morning"
- Otherwise → "SAFE: Conditions suitable"

**Why this matters:** Spraying pesticides before rain wastes money and causes runoff pollution. This is real agricultural advice from IPM guidelines.

---

### Feature 4: Market Price Tool

**Data source:** Agmarknet dataset on data.gov.in
- Dataset: "Current Daily Price of Various Commodities from Various Markets (Mandi)"
- Government of India open data, updated daily
- Contains: commodity, market, district, state, min/max/modal price, date

**What the tool returns:**
- Average modal price across all reported mandis
- Min and max observed prices (price spread)
- Top 10 markets with prices
- Filter by state if provided

**Why modal price?** Modal price = most frequently occurring price = best indicator of actual market price, less skewed by outliers than mean.

---

### Feature 5: Crop Disease Detection (Vision)

**How it works:**
1. User uploads a leaf/plant image (JPEG/PNG/WebP, max 10MB)
2. Image sent to Gemini 2.0 Flash vision API as base64
3. Structured prompt asks for JSON diagnosis
4. Returns: crop, disease, confidence, treatment, prevention, urgency level

**Why Gemini Vision instead of a trained classifier?**
- A classifier trained on PlantVillage can only detect diseases it was trained on
- Gemini Vision has broad plant pathology knowledge
- Returns treatment + prevention advice, not just a label
- No training data or GPU required
- Works on any crop, not just the 14 in PlantVillage

**Urgency levels:** CRITICAL / HIGH / MEDIUM / LOW — each color-coded in the UI

---

### Feature 6: Farmer Memory

**What is stored:**
- `farmers` table: session_id, name, location, state, district
- `farm_profiles` table: crop, area_acres, soil_type, irrigation_type per farmer
- `conversations` table: full message history with tool calls

**NLP extraction (no LLM needed):**
```python
# Regex patterns extract info from natural language
"I grow tomatoes on 2 acres in Hyderabad"
    → crop: tomato
    → area: 2 acres
    → location: Hyderabad
```

**How it affects agent behavior:**
- Farmer context is injected into system prompt: "Farmer grows: tomato (2 acres), Location: Hyderabad"
- When farmer asks "what fertilizer?", agent already knows the crop
- Tool calls use farmer's location automatically

---

## PART 5 — KEY DESIGN DECISIONS

### Why async everywhere?
FastAPI + async SQLAlchemy + async httpx = no blocking I/O. When one request waits for Gemini API, the server handles other requests. Critical for production where multiple farmers use the app simultaneously.

### Why local ChromaDB instead of Pinecone/Weaviate?
- Zero cost — no cloud vector DB fees
- No API rate limits on embedding queries
- Data stays local — important for farmer data privacy
- Sufficient for a knowledge base of a few thousand chunks
- For production scale (millions of chunks), would migrate to managed vector DB

### Why SQLite for dev, PostgreSQL for prod?
- SQLite: zero setup, file-based, perfect for development
- PostgreSQL: ACID compliance, concurrent writes, production-grade
- Same SQLAlchemy ORM code works for both — swap connection string only

### Why not LangChain LCEL instead of LangGraph?
- LCEL chains are linear: A → B → C
- LangGraph supports cycles: A → B → A → C
- Agent needs to call multiple tools in sequence → cycles required
- LangGraph also provides better observability and state management

---

## PART 6 — INTERVIEW QUESTIONS & ANSWERS

---

### SECTION A — ABOUT THE PROJECT

**Q1: Walk me through your AgriAgent project.**

> AgriAgent is a full-stack agentic AI system for Indian farmers. The core is a LangGraph ReAct agent powered by Gemini 2.0 Flash that autonomously decides which tools to call based on the user's question. It has four tools: a RAG tool that searches ICAR/KVK agricultural PDFs, a weather tool that fetches live data and gives spray advisories, a market tool that fetches Agmarknet mandi prices, and a vision tool that detects crop diseases from uploaded images. The backend is FastAPI with async SQLAlchemy for persistent farmer memory, and the frontend is Next.js with TailwindCSS. Everything runs free — Gemini free tier, OpenWeather free tier, local ChromaDB, and SQLite for development.

---

**Q2: What problem does this project solve?**

> Indian farmers face fragmented information — pest advice is in ICAR PDFs they can't access, weather is on a separate app, mandi prices are on another website, and disease identification requires an expert. AgriAgent consolidates all of this into a single conversational interface that remembers the farmer's crop and location, so advice is always personalized.

---

**Q3: What was the hardest technical challenge?**

> The hardest part was getting the hybrid RAG retrieval right. Pure dense retrieval (embeddings) was missing exact pesticide dosages because embedding similarity is semantic, not lexical. BM25 alone missed related concepts. The solution was combining both — dense for semantic similarity, BM25 for keyword matching — then using a cross-encoder reranker (FlashRank) to reorder the combined candidate set. This hybrid approach gave noticeably better retrieval quality for agricultural queries which mix technical terminology with general language.

---

**Q4: How does the agent decide which tool to call?**

> The LLM (Gemini) decides. Each tool is defined with a name, description, and typed parameters. The LLM reads the tool descriptions in its context and outputs a structured tool call JSON when it determines a tool is needed. For example, if the user asks "can I spray tomorrow?", the LLM recognizes this requires current weather data and outputs `{"name": "weather_tool", "args": {"location": "Hyderabad"}}`. LangGraph's tool executor node runs the tool and returns the result as a ToolMessage. The LLM then reads the result and decides to either answer or call another tool.

---

**Q5: How is the farmer memory used in practice?**

> When a farmer says "I grow tomatoes on 2 acres", regex patterns extract the crop and area and store them in SQLite. On every subsequent message, we load the farmer's profile and inject it into the agent's system prompt: "Farmer grows: tomato (2 acres), Location: Hyderabad." So when they later ask "what fertilizer should I use?", the agent already knows the crop and calls the RAG tool with the appropriate context — without the farmer needing to repeat themselves.

---

### SECTION B — RAG & VECTOR DATABASES

**Q6: What is RAG and why did you use it?**

> RAG (Retrieval Augmented Generation) is a pattern where you retrieve relevant documents from a knowledge base and include them in the LLM's context. I used it because LLMs hallucinate specific agricultural recommendations — exact pesticide dosages, spray schedules, resistant varieties. By grounding answers in actual ICAR/KVK documents, the agent gives accurate, source-backed advice rather than making things up. RAG is also cheaper than fine-tuning and the knowledge base can be updated without retraining.

---

**Q7: What is the difference between dense and sparse retrieval?**

> Dense retrieval converts query and documents into vectors (embeddings) and finds nearest neighbors by cosine similarity. It captures semantic relationships — "aphid" can match "sucking pest" even without the exact word. Sparse retrieval (BM25) uses term frequency — it matches exact words and phrases. For agricultural queries, both are needed: dense retrieval finds conceptually related content, sparse retrieval finds exact dosages and product names that embeddings might miss.

---

**Q8: Why did you use BGE-large for embeddings?**

> BGE-large-en-v1.5 from Beijing Academy of AI (BAAI) consistently tops the MTEB (Massive Text Embedding Benchmark) leaderboard for retrieval tasks. It uses a special query prefix ("Represent this question for searching relevant passages:") that improves retrieval quality. Crucially, it runs locally via sentence-transformers — no API calls, no cost, no rate limits. For a 65-chunk knowledge base it loads in ~15 seconds on CPU.

---

**Q9: What is cross-encoder reranking and why is it better than just using embedding similarity?**

> An embedding model encodes query and document separately, then compares their vectors. A cross-encoder reads the query and document together in one forward pass, allowing full attention between them — it's fundamentally more accurate but slower. I use bi-encoder (BGE) for fast candidate retrieval from the full corpus, then cross-encoder (FlashRank/ms-marco-MiniLM) only on the top-20 candidates. This two-stage approach gets near cross-encoder accuracy at near bi-encoder speed.

---

**Q10: What chunking strategy did you use and why?**

> I used `RecursiveCharacterTextSplitter` with 512-token chunks and 64-token overlap. Recursive means it tries to split on `\n\n` first (paragraph boundaries), then `\n`, then `. `, preserving document structure. 512 tokens balances context richness (enough to answer a question) with precision (not so large that unrelated content dilutes the chunk). 64-token overlap ensures information at chunk boundaries isn't lost — a sentence split across two chunks still gets context from both.

---

### SECTION C — AGENTIC AI & LANGGRAPH

**Q11: What is the difference between a chain and an agent?**

> A chain is a fixed sequence of steps: A → B → C → output. It always takes the same path. An agent is dynamic — it reasons about what action to take next based on the current state. AgriAgent might call just the RAG tool for a farming question, just the weather tool for a spray question, or both tools in sequence for a complex query. The path is determined at runtime by the LLM, not hardcoded.

---

**Q12: What is the ReAct pattern?**

> ReAct (Reason + Act) is an agent pattern where the LLM alternates between reasoning about what to do and taking actions (tool calls). The loop is: 1) LLM reasons and outputs a tool call, 2) tool runs and returns result, 3) LLM reads result and reasons again, 4) repeat until LLM decides to give a final answer. It's more reliable than single-shot prompting because the LLM can course-correct based on tool results.

---

**Q13: Why LangGraph specifically? Why not LangChain AgentExecutor?**

> LangChain's AgentExecutor is a black box — hard to customize, debug, or extend. LangGraph is explicit: you define nodes (Python functions) and edges (transitions) as a graph. I can see exactly what state is passed between nodes, add custom logic at any edge, and the conditional edge (`should_continue`) makes the tool loop clear. LangGraph also supports streaming, checkpointing for long-running tasks, and human-in-the-loop — features AgentExecutor doesn't have.

---

**Q14: How do you prevent the agent from calling tools infinitely?**

> In this implementation, LangGraph's conditional edge checks if the last message has `tool_calls`. If yes → run tools → return to agent. If no → end. The LLM naturally terminates because after reading tool results it synthesizes an answer without requesting more tool calls. For production, you'd add a `recursion_limit` in LangGraph config (e.g., max 10 iterations) to prevent runaway loops.

---

**Q15: What is tool use / function calling?**

> Tool use (also called function calling) is a feature where LLMs can output structured JSON requesting a specific function to be called with specific arguments, instead of just generating text. The model is shown tool definitions (name, description, parameters with types). When the user query requires real-time data, the model outputs `{"tool": "weather_tool", "args": {"location": "Hyderabad"}}` instead of hallucinating an answer. The application runs the actual function and feeds results back to the model.

---

### SECTION D — SYSTEM DESIGN

**Q16: How would you scale this to 10,000 farmers?**

> Several changes:
> 1. **Database**: Move from SQLite to PostgreSQL with connection pooling (pgBouncer)
> 2. **Vector DB**: Move from local ChromaDB to managed Pinecone or Weaviate for distributed queries
> 3. **LLM**: Add request queuing with Redis to respect Gemini rate limits; implement exponential backoff
> 4. **Backend**: Run multiple uvicorn workers behind nginx; or deploy on Kubernetes with horizontal pod autoscaling
> 5. **Caching**: Cache weather responses (valid for 30 min) and market prices (valid for 24h) in Redis to reduce API calls
> 6. **Embeddings**: Pre-compute embeddings once during ingest; only query at runtime

---

**Q17: What are the security concerns in this project?**

> Several:
> 1. **API key exposure**: Keys stored in `.env`, never committed to git, never sent to frontend
> 2. **Prompt injection**: A user could try to inject instructions in their message. Mitigated by separating system prompt (from code) and user input (from request)
> 3. **File upload**: Image uploads validated by content-type and size limit (10MB). In production, also validate magic bytes, not just Content-Type header
> 4. **SQL injection**: Prevented by SQLAlchemy ORM — never raw SQL with user input
> 5. **Rate limiting**: Should add per-session rate limiting to prevent abuse of Gemini quota
> 6. **CORS**: Configured to only allow the frontend origin

---

**Q18: How would you add caching to reduce API costs?**

> I'd add Redis with TTL-based caching:
> - Weather: Cache by location + hour, TTL 30 minutes (weather doesn't change minute-to-minute)
> - Market prices: Cache by crop + state, TTL 24 hours (Agmarknet updates daily)
> - RAG results: Cache by query hash, TTL 1 hour (knowledge base doesn't change frequently)
> The LLM call itself shouldn't be cached since every conversation is different.

---

**Q19: How do you handle failures in tool calls?**

> Each tool call is wrapped in try/except. If a tool fails, it returns a JSON error object: `{"error": "Weather service unavailable"}`. The LLM reads this error and either tries a different approach or tells the user the service is temporarily unavailable. This prevents the agent from crashing on a single tool failure and gives the LLM a chance to handle errors gracefully.

---

**Q20: How would you evaluate RAG quality?**

> I'd use a RAG evaluation framework like RAGAS or TruLens with these metrics:
> - **Faithfulness**: Is the answer supported by the retrieved documents? (Prevents hallucination)
> - **Answer Relevance**: Does the answer actually address the question?
> - **Context Precision**: Are the retrieved chunks relevant to the question?
> - **Context Recall**: Did retrieval find all the relevant chunks?
> Concretely, I'd build a test set of 50 farming Q&A pairs, run the RAG pipeline, and score against the ground truth.

---

### SECTION E — PYTHON / FASTAPI

**Q21: Why FastAPI over Flask or Django?**

> FastAPI is async-native — it uses Python's `async/await` throughout, which is essential when making I/O-bound calls to Gemini API, OpenWeather, and the database simultaneously. Flask is synchronous by default (though ASGI wrappers exist). Django is a full MVC framework — too heavy for a pure API service. FastAPI also auto-generates OpenAPI docs (Swagger UI at `/docs`) and uses Pydantic for request/response validation, catching schema errors at the boundary.

---

**Q22: What is `async/await` and why does it matter here?**

> `async/await` is Python's cooperative multitasking. When code hits `await`, it yields control back to the event loop so other coroutines can run. Without it, a request to Gemini API would block the entire server — no other requests could be handled. With async, while one request waits for Gemini (100-500ms), the server serves other requests. This gives much higher throughput without threads.

---

**Q23: What is Pydantic and how is it used?**

> Pydantic is a data validation library. In FastAPI, request bodies are Pydantic models — FastAPI automatically validates incoming JSON against the model and returns a 422 error if validation fails. For example, `ChatRequest` ensures `session_id` and `message` are present strings before the handler even runs. This moves validation to the boundary (HTTP layer) instead of defensive checks inside business logic.

---

### SECTION F — GENERAL AI/ML

**Q24: What is the difference between fine-tuning and RAG?**

> Fine-tuning trains the model's weights on domain-specific data — the knowledge is baked into the model parameters. RAG retrieves external documents at inference time and adds them to the context — the knowledge is stored in a separate database. For this project, RAG is better because: 1) agricultural recommendations change (new pesticides, new varieties), 2) we can update the knowledge base without retraining, 3) RAG is transparent (you can see which documents were used), 4) fine-tuning requires expensive GPU compute.

---

**Q25: What is embedding drift and how would you handle it?**

> Embedding drift happens when the embedding model is updated — old embeddings computed with version N are now semantically misaligned with queries encoded with version N+1. Fix: when updating the embedding model, re-embed and re-index the entire document corpus. For production, version your embeddings (store which model version created them) so you can detect and trigger re-indexing when the model changes.

---

**Q26: What is temperature in LLMs and what did you set it to?**

> Temperature controls randomness in LLM output. Temperature 0 = deterministic (always picks highest probability token). Temperature 1 = highly random. I set temperature to 0.3 — low enough for consistent, factual agricultural advice (you don't want creative variation in pesticide dosages), but not 0 because some variation improves answer quality for open-ended questions.

---

**Q27: What is a system prompt and why is it important?**

> A system prompt is instructions given to the LLM before the conversation starts, not visible to the user. In AgriAgent, the system prompt tells the LLM: its role (agricultural expert), what tools it has, what rules to follow (always use tools, check weather before spray advice), and the farmer's profile (crops, location). The system prompt shapes the LLM's persona and behavior for every message without the user needing to explain context every time.

---

**Q28: How does multimodal AI work in your disease detection feature?**

> Multimodal means the model processes multiple input types — in this case, image + text. The leaf image is base64-encoded and sent alongside the text prompt to Gemini. Internally, Gemini has a vision encoder (similar to CLIP) that converts the image into a vector representation. This image embedding is combined with the text embedding in the transformer's attention layers. The model "sees" the image by attending to image patch tokens alongside text tokens. The output is text — the disease diagnosis JSON.

---

### SECTION G — BEHAVIORAL / RESUME QUESTIONS

**Q29: What would you do differently if you built this again?**

> Three things:
> 1. **Streaming responses**: Currently the full response is returned at once. I'd implement Server-Sent Events (SSE) so the LLM streams tokens to the frontend progressively — much better UX for long responses
> 2. **Evaluation pipeline**: I'd build a test set from the start and track RAG quality metrics automatically on every code change
> 3. **Observability**: I'd add LangSmith tracing from day one to see exactly what the agent is thinking and which tools it calls in production

---

**Q30: How did you ensure the agricultural advice is accurate?**

> The advice comes from real ICAR/NIPHM knowledge base documents (government-verified agricultural guidance), not from the LLM's training data. The RAG pipeline retrieves verbatim chunks from these authoritative sources and passes them as context. The LLM synthesizes but doesn't invent facts beyond what the retrieved documents contain. I also included source attribution — the RAG tool returns which documents were used so the user can verify. For critical recommendations (pesticides, disease treatment), users are advised to consult their local KVK.

---

**Q31: What's the most impressive thing about this project technically?**

> The hybrid RAG pipeline with cross-encoder reranking. Most RAG demos use naive top-k embedding similarity. The three-stage retrieval (dense → sparse → cross-encoder rerank) is what production RAG systems at companies like Cohere and Elastic use. Combined with the LangGraph ReAct loop that autonomously calls weather + RAG tools in sequence for a "can I spray?" question, it demonstrates that I understand both the architecture and the nuances that separate demo-quality from production-quality AI systems.

---

## PART 7 — METRICS TO MEMORIZE FOR INTERVIEWS

| Metric | Value |
|---|---|
| Knowledge base chunks | 65 chunks across 5 knowledge files |
| Embedding model | BGE-large-en-v1.5 (335M parameters) |
| LLM | Gemini 2.0 Flash (free: 15 RPM, 1500 RPD) |
| Retrieval stages | 3 (dense → sparse → cross-encoder) |
| Top-K final chunks | 5 (from 20 dense + 20 sparse candidates) |
| Chunk size | 512 tokens, 64 token overlap |
| Database tables | 3 (farmers, farm_profiles, conversations) |
| API endpoints | 7 (chat, vision/analyze, weather, market/prices, farmer profile/crop, health) |
| Tools in agent | 3 (rag_tool, weather_tool, market_tool) |
| Vision response fields | 8 (crop, disease, healthy, confidence, description, treatment, prevention, urgency) |

---

## PART 8 — ONE-LINE EXPLANATIONS (for quick recall)

- **RAG**: Give the LLM relevant documents at query time so it answers from facts, not guesses
- **LangGraph**: A graph framework where nodes are Python functions and edges define flow; supports loops (agents)
- **ReAct**: Agent loop of Reason → Tool Call → Observe result → repeat → Answer
- **BGE embeddings**: Converts text to vectors; similar meaning = similar vectors = similar positions in vector space
- **ChromaDB**: A vector database that stores embeddings and finds nearest neighbors by cosine similarity
- **BM25**: Classical keyword search algorithm; scores documents by term frequency vs. document frequency
- **Cross-encoder reranker**: Reads query + document together to give a precise relevance score
- **Tool calling**: LLM outputs structured JSON requesting a function call; app runs it and feeds results back
- **Async FastAPI**: Handles thousands of requests without threads by yielding control during I/O waits
- **Farmer memory**: NLP-extracted profile (crop, area, location) stored in SQLite and injected into every agent call

---

*Document prepared for: paramesh502 | AgriAgent v1.0 | June 2026*
