# Architecture & System Design

## High-Level Overview

Financ.ia is a two-module AI platform (Market Intelligence + Regulatory Intelligence) built as a classic producer-consumer architecture. Documents enter the system through scrapers or direct API upload, get queued for asynchronous processing by Celery workers that call an LLM for structured extraction, and the results are stored in PostgreSQL with pgvector embeddings for semantic search. A Next.js dashboard consumes the FastAPI REST layer to visualize everything.

```
                          ┌──────────────┐
                          │  Data Sources │
                          │  (Banxico,    │
                          │   CNBV, BMV,  │
                          │   News, DOF)  │
                          └──────┬───────┘
                                 │
                    ┌────────────▼────────────┐
                    │     FastAPI Backend      │
                    │   /api/ingest/trigger/*  │
                    │   /api/documents/ POST   │
                    └────────────┬────────────┘
                                 │
                    ┌────────────▼────────────┐
                    │     Redis (Broker)       │
                    │   Celery task queue      │
                    └────────────┬────────────┘
                                 │
                    ┌────────────▼────────────┐
                    │     Celery Workers       │
                    │  ┌─────────────────────┐ │
                    │  │ 1. Parse document   │ │
                    │  │ 2. Call LLM (OpenAI │ │
                    │  │    or Ollama)       │ │
                    │  │ 3. Store structured │ │
                    │  │    results          │ │
                    │  │ 4. Generate vector  │ │
                    │  │    embeddings       │ │
                    │  └─────────────────────┘ │
                    └────────────┬────────────┘
                                 │
          ┌──────────────────────▼──────────────────────┐
          │            PostgreSQL 16 + pgvector          │
          │  documents, entities, sentiment_scores,      │
          │  risk_signals, obligations, embeddings,      │
          │  regulatory_changes                          │
          └──────────────────────┬──────────────────────┘
                                 │
                    ┌────────────▼────────────┐
                    │     FastAPI Backend      │
                    │   /api/market/*          │
                    │   /api/regulatory/*      │
                    │   /api/search/*          │
                    └────────────┬────────────┘
                                 │
                    ┌────────────▼────────────┐
                    │   Next.js 15 Dashboard   │
                    │   (SSR + Client-side)    │
                    └─────────────────────────┘
```

## Request Lifecycle

### Document Ingestion Flow

1. **Trigger**: Either `POST /api/ingest/trigger/{source}` or `POST /api/documents/` (direct upload)
2. **Queue**: A `process_document` Celery task is dispatched with the document ID
3. **Worker picks up task**:
   - Sets `processing_status` to `processing`
   - Routes to `MarketIntelligencePipeline` or `RegulatoryIntelligencePipeline` based on `document.module`
4. **Pipeline executes**:
   - Truncates raw text to 12,000 chars (LLM context budget)
   - Loads the prompt template from `ml/prompts/`
   - Calls `LLMClient.extract_structured()` with a Pydantic schema
   - The LLM returns JSON conforming to `MarketAnalysisResult` or `RegulatoryAnalysisResult`
   - Stores extracted entities, sentiments, risk signals, or obligations in PostgreSQL
   - Chunks the document text and generates 1024-dim vector embeddings via `sentence-transformers`
5. **Completion**: Sets `processing_status` to `completed` (or `failed` with retry)

### Query Flow (Dashboard)

1. Frontend calls `GET /api/market/overview` via TanStack Query
2. FastAPI handler runs async SQLAlchemy queries with aggregations (`func.avg`, `func.count`, GROUP BY)
3. Returns typed Pydantic response with nested data (top entities, sector heatmap, risk signals)
4. Frontend renders with Recharts (sentiment chart), custom heatmap grid, and card components

## Database Schema

Seven core tables plus one for vector embeddings:

```
documents (1) ──< sentiment_scores (N)
documents (1) ──< entity_mentions (N) >── entities (1)
documents (1) ──< risk_signals (N)
documents (1) ──< obligations (N)
documents (1) ──< regulatory_changes (N)
documents (1) ──< embeddings (N)        ← pgvector 1024-dim
```

### Key Design Decisions

- **Flat enum columns** (not join tables) for `source`, `module`, `processing_status`, `entity_type`, `risk_category`, `severity`, `obligation_type`, `obligation_status`. This keeps queries simple and avoids unnecessary joins for what are fixed taxonomies.

- **JSONB for flexible fields**: `sentiment_scores.key_phrases` and `regulatory_changes.new_obligations/removed_obligations/modified_obligations` use JSONB because their structure varies per document.

- **`raw_text` stored directly**: Every document keeps its full raw text in the `documents` table. This is intentional — it enables re-processing with updated prompts without re-scraping, and the text is needed for the chunking/embedding pipeline.

- **Separate `entities` table with deduplication**: Entities (companies, institutions) are normalized into their own table with `unique=True` on `name`. The pipeline checks for existing entities before inserting, and `entity_mentions` creates the many-to-many relationship with context snippets.

## Service Layer Organization

```
services/
├── llm/client.py           ← Unified LLM client (OpenAI / Ollama)
├── parsers/
│   ├── pdf_parser.py       ← PyMuPDF-based
│   ├── html_parser.py      ← BeautifulSoup, noise removal
│   ├── xbrl_parser.py      ← XML financial concept extraction
│   └── chunker.py          ← Sentence-aware text splitting
├── ingestion/
│   ├── base.py             ← Abstract BaseScraper
│   ├── banxico.py          ← Press releases + SIE economic indicators
│   ├── cnbv.py             ← Regulatory disposiciones
│   ├── bmv.py              ← XBRL quarterly filings
│   ├── news.py             ← RSS feed articles
│   └── dof.py              ← Diario Oficial regulations
├── market/
│   ├── pipeline.py         ← Full market analysis orchestrator
│   ├── sentiment.py        ← Loughran-McDonald lexicon validator
│   ├── entity_extractor.py ← spaCy NER + canonical resolution
│   └── embeddings.py       ← sentence-transformers + pgvector storage
└── regulatory/
    ├── pipeline.py         ← Full regulatory analysis orchestrator
    ├── deadline_extractor.py ← Regex-based Spanish deadline/frequency extraction
    └── change_detector.py  ← difflib-based version comparison + LLM summary
```

## Async vs Sync Boundary

The system has a deliberate split:

- **FastAPI routes**: Fully async. Uses `AsyncSession` from SQLAlchemy with `asyncpg` driver. This keeps the API responsive under load.
- **Celery workers**: Fully sync. Uses `Session` with `psycopg2` driver. Celery's `prefork` pool doesn't support asyncio well, so all worker code (LLM calls, DB writes, embedding generation) uses synchronous APIs.
- **The bridge**: `tasks.py` builds a sync engine by stripping `+asyncpg` from `DATABASE_URL`. Both engines point to the same PostgreSQL instance.

This dual-driver approach means `psycopg2-binary` and `asyncpg` are both required dependencies.
