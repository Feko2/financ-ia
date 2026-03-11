# Technical Decisions & Lessons Learned

## Why These Technologies

### OpenAI gpt-4o-mini over Local Ollama

**Original plan**: Run llama3.1:8b locally via Ollama to avoid API costs and demonstrate self-contained infrastructure.

**Reality**: On an Apple Silicon Mac running Docker (no GPU passthrough to containers), the 8B model operates entirely on CPU. Structured JSON extraction with schema enforcement took 3-10+ minutes per document. The model loaded with `size_vram: 0`, confirming zero GPU acceleration.

**Decision**: Switched to OpenAI gpt-4o-mini as the primary provider. At ~$0.15/1M input tokens and ~$0.60/1M output tokens, processing all 10 demo documents costs less than $0.01. The architecture retains Ollama support via the `LLM_PROVIDER` config flag for environments with GPU access.

**Lesson**: Local LLM inference in Docker without GPU passthrough is not viable for interactive workloads. Ollama shines on bare metal with Apple Silicon's unified memory, but Docker's virtualization layer blocks Metal/GPU access.

### PostgreSQL + pgvector over Dedicated Vector DB

**Alternatives considered**: Pinecone, Weaviate, Qdrant, ChromaDB.

**Decision**: pgvector keeps everything in one database. The financial data model has tight relationships (documents → sentiments, entities, risks, obligations) that benefit from SQL joins. A separate vector DB would require cross-database joins or data duplication.

**Trade-off**: pgvector's ANN search (HNSW indexes) is slower than purpose-built vector databases at scale (millions of vectors). For this use case (thousands of document chunks), it's more than sufficient and eliminates operational complexity.

### FastAPI + Celery over Pure Async

**Alternatives considered**: FastAPI with `BackgroundTasks`, ARQ (async Redis queue), Dramatiq.

**Decision**: Celery is the most battle-tested Python task queue. It handles retries, dead-letter queues, rate limiting, and monitoring out of the box. The `prefork` worker model isolates each task in its own process, preventing memory leaks from the embedding model (1.3GB) from affecting other tasks.

**Trade-off**: Celery requires synchronous code in workers, forcing the dual-driver approach (asyncpg for API, psycopg2 for workers). This adds complexity but keeps each layer using the appropriate concurrency model.

### Next.js App Router over SPA (Vite/CRA)

**Decision**: Next.js provides SSR for the initial page load, API route capability (unused but available for BFF patterns), and file-system routing that maps cleanly to the two-module navigation structure.

**Trade-off**: The dashboard is client-heavy (TanStack Query handles all data fetching), so SSR benefits are minimal. The main advantage is the structured App Router and production build optimization (`output: "standalone"` for Docker).

### sentence-transformers over OpenAI Embeddings

**Decision**: `intfloat/multilingual-e5-large` runs locally, avoiding per-request API costs for embeddings. Embeddings are generated for every document chunk (potentially hundreds per document), so API costs would add up quickly.

**Trade-off**: The model is 1.3GB and takes ~10 seconds to load on first use. It's cached via `@lru_cache` after that. For a production deployment, the model should be pre-downloaded in the Docker image.

### Pydantic Structured Outputs over Free-Form JSON Parsing

**Decision**: Both OpenAI and Ollama support JSON schema enforcement. By passing a Pydantic model's `model_json_schema()`, the LLM is forced to return valid JSON matching the exact structure. This eliminates the fragile regex/parsing step that plagues many LLM integrations.

**Nuance**: OpenAI's `strict: true` mode has schema restrictions that Pydantic doesn't know about. The `_clean_schema()` function bridges this gap by stripping unsupported features (`minimum`, `maximum`, `default`, `title`) and adding required ones (`additionalProperties: false`, all-properties-required).

## Architecture Decisions

### Unified Platform vs Two Separate Projects

The original plan proposed two separate projects (Financial Document Intelligence + Regulatory Compliance Assistant). These were merged into a single platform with two modules sharing:
- Same database and document pipeline
- Same LLM client and embedding service
- Same frontend shell and navigation
- Cross-module semantic search

This reduces infrastructure duplication and creates a more impressive portfolio piece — a single coherent system rather than two thin demos.

### Document-Centric Data Model

Every piece of data traces back to a `Document`. Sentiments, entities, risk signals, and obligations all have `document_id` foreign keys. This design:
- Makes provenance tracking trivial (every insight cites its source)
- Enables re-processing: update the prompt, reprocess the document, get new extractions
- Supports the RAG pipeline: search returns document chunks with full context

### Prompt Templates as Files

LLM prompts live in `ml/prompts/*.txt` rather than being hardcoded in Python. This:
- Makes prompts version-controllable with meaningful diffs
- Allows prompt editing without code changes (volume-mounted in Docker)
- Separates the "what to extract" (prompt) from the "how to extract" (pipeline code)
- Enables A/B testing by swapping prompt files

### Seed Script for Development

The `scripts/seed_demo_data.py` script inserts realistic demo data directly via SQL, bypassing the LLM pipeline. This is essential because:
- OpenAI may not be configured (no API key)
- Local Ollama is too slow for a quick demo
- The seed data is curated to exercise all dashboard features (multiple sectors, entity types, severity levels, obligation types)

The seed script cleans all existing data and resets sequences, making it idempotent.

## What We'd Do Differently

### 1. Pre-download Embedding Model in Docker Build

Currently, the `intfloat/multilingual-e5-large` model downloads from HuggingFace on first use inside the container. This adds ~60 seconds to the first document processing. The production Dockerfile should include:

```dockerfile
RUN python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('intfloat/multilingual-e5-large')"
```

### 2. Add WebSocket for Processing Status

The frontend currently polls for document status changes via TanStack Query's refetch interval. A WebSocket or SSE endpoint would provide real-time status updates during document processing.

### 3. Implement Proper Celery Beat for Scheduled Ingestion

Currently, ingestion is triggered manually via API. Adding Celery Beat with a periodic schedule (e.g., scrape news every 6 hours, check CNBV weekly) would make the system truly autonomous.

### 4. Add Authentication

The current system has no auth. For production, add JWT-based authentication with role-based access (viewer, analyst, admin).

### 5. HNSW Index for pgvector

The current setup uses pgvector's default exact search. For larger document volumes, adding an HNSW index would dramatically improve semantic search performance:

```sql
CREATE INDEX ON embeddings USING hnsw (embedding vector_cosine_ops);
```

### 6. Structured Logging

The backend uses Python's standard `logging` module. Switching to structured JSON logging (via `structlog`) would improve log parsing in production monitoring tools.

## Project Statistics

| Metric | Count |
|--------|-------|
| Python source files | ~35 |
| TypeScript/TSX source files | ~20 |
| SQLAlchemy models | 8 |
| API endpoints | 18 |
| Pydantic schemas | ~15 |
| Prompt templates | 4 |
| Docker services | 6 |
| Data source scrapers | 5 |
| Document parsers | 4 |
