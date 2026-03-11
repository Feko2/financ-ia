# Financ.ia — Mexican Fintech AI Platform

A full-stack AI platform that provides **market intelligence** and **regulatory intelligence** for the Mexican financial ecosystem. Ingests documents from Banxico, CNBV, BMV, financial news, and the DOF, then extracts structured signals using LLM-powered analysis with OpenAI (or local Ollama).

## What It Does

### Market Intelligence Module
- **Sentiment analysis** of financial documents with per-entity and per-sector scoring
- **Entity tracking** across companies, institutions, and sectors (Banxico, CEMEX, Banorte, etc.)
- **Risk signal extraction** classified by category (credit, market, regulatory, operational, liquidity, FX) and severity
- **Sector heatmap** — aggregate sentiment by sector with visual dashboard

### Regulatory Intelligence Module
- **Obligation extraction** — every "must", "shall", "is required to" from CNBV disposiciones and Banxico circulares
- **Deadline calendar** — reporting frequencies and due dates extracted automatically
- **Change detection** — what's new or different between regulation versions
- **Impact classification** — which entity types each regulation affects

### Cross-Module Features
- **Semantic search** across all documents using pgvector embeddings
- **RAG-powered Q&A** — ask natural language questions and get sourced answers
- **CSV/JSON export** of obligations, risk signals, and sentiment data
- **Unified dashboard** with overview statistics across both modules

## Tech Stack

| Layer | Technology |
|-------|-----------|
| **Backend** | Python 3.12, FastAPI, Celery, SQLAlchemy 2.0 (async), Alembic |
| **AI/NLP** | OpenAI gpt-4o-mini (primary), Ollama (local fallback), spaCy, sentence-transformers |
| **Database** | PostgreSQL 16 + pgvector for vector similarity search |
| **Frontend** | Next.js 15 (App Router), TypeScript, Tailwind CSS, Recharts, TanStack Query |
| **Queue** | Redis + Celery |
| **Infra** | Docker Compose (6 services) |

## Quick Start

### Prerequisites
- Docker and Docker Compose
- An OpenAI API key (or 8GB+ RAM for local Ollama inference)

### Setup
```bash
# 1. Clone and enter the project
cd financial_aidvisor

# 2. Create .env from example and add your OpenAI API key
cp .env.example .env
# Edit .env → set OPENAI_API_KEY=sk-...

# 3. Start everything
docker compose up -d

# 4. (Optional) Seed demo data for instant dashboard
python3 scripts/seed_demo_data.py

# 5. (Optional) Process documents through the LLM
for id in 1 2 3 4 5 6 7 8 9 10; do
  curl -s -X POST http://localhost:8000/api/documents/$id/reprocess
  sleep 2
done
```

### Access
- **Dashboard**: http://localhost:3000
- **API Docs (Swagger)**: http://localhost:8000/docs
- **API Health**: http://localhost:8000/api/health

### Using Local Ollama Instead of OpenAI
```bash
# In .env, set:
LLM_PROVIDER=ollama

# Pull the model:
docker compose exec ollama ollama pull llama3.1:8b
```

Note: Local inference on CPU is very slow (3-10+ minutes per document). GPU access or bare-metal Ollama is recommended.

## Documentation

Detailed documentation lives in the [`docs/`](docs/) directory:

| Document | Contents |
|----------|----------|
| [Architecture](docs/architecture.md) | System design, request lifecycle, database schema, service organization, async/sync boundary |
| [Backend Deep-Dive](docs/backend.md) | Configuration, ORM models, LLM client, analysis pipelines, parsers, Celery workers, API routes |
| [Frontend Deep-Dive](docs/frontend.md) | Next.js app structure, pages, chart components, API client, styling patterns |
| [Deployment & DevOps](docs/deployment.md) | Docker Compose stack, production Dockerfiles, migrations, **10 discovered deployment nuances** with fixes |
| [Data Sources & Ingestion](docs/data-sources.md) | All 5 scrapers, parsers, prompt templates, chunking strategy |
| [API Reference](docs/api-reference.md) | Every endpoint with request/response examples |
| [Technical Decisions](docs/technical-decisions.md) | Why OpenAI over Ollama, pgvector over dedicated vector DB, architecture trade-offs, lessons learned |

## Project Structure

```
financial_aidvisor/
├── backend/                  # FastAPI + Celery backend
│   ├── app/
│   │   ├── api/routes/       # 6 route modules (documents, market, regulatory, search, ingest, export)
│   │   ├── core/             # Config (pydantic-settings), database (async SQLAlchemy)
│   │   ├── models/           # 8 ORM models (document, entity, sentiment, risk, obligation, etc.)
│   │   ├── schemas/          # Pydantic schemas for API responses and LLM structured output
│   │   ├── services/
│   │   │   ├── ingestion/    # 5 scrapers (Banxico, CNBV, BMV, News RSS, DOF)
│   │   │   ├── parsers/      # PDF (PyMuPDF), HTML (BeautifulSoup), XBRL (xml.etree), chunker
│   │   │   ├── llm/          # Unified LLM client (OpenAI + Ollama) with structured outputs
│   │   │   ├── market/       # Sentiment pipeline, entity extraction (spaCy), risk classification, embeddings
│   │   │   └── regulatory/   # Obligation extraction, deadline regex, change detection (difflib)
│   │   └── workers/          # Celery app config + process_document / ingest_source tasks
│   ├── alembic/              # Database migrations
│   └── pyproject.toml        # Python dependencies
├── frontend/                 # Next.js 15 dashboard
│   └── src/
│       ├── app/              # 9 pages (overview, market/*, regulatory/*, search, documents)
│       ├── components/       # Charts (Recharts), layout (sidebar), UI primitives (card, badge)
│       └── lib/              # Typed API client, utility functions
├── ml/prompts/               # 4 LLM prompt templates (market, regulatory, RAG, summarization)
├── data/seeds/               # Sample documents for development
├── scripts/                  # seed_demo_data.py, setup.sh
├── docs/                     # Detailed technical documentation
└── docker-compose.yml        # Full 6-service local stack
```

## API Endpoints (Summary)

| Method | Endpoint | Purpose |
|--------|----------|---------|
| `GET` | `/api/documents/` | List documents (paginated, filterable) |
| `POST` | `/api/documents/` | Create document (triggers LLM processing) |
| `GET` | `/api/market/overview` | Dashboard stats, entities, heatmap, risks |
| `GET` | `/api/market/sentiment` | Sentiment scores list |
| `GET` | `/api/market/entities` | Entity rankings |
| `GET` | `/api/market/risks` | Risk signal feed |
| `GET` | `/api/regulatory/overview` | Obligations summary, deadlines, changes |
| `GET` | `/api/regulatory/obligations` | Obligation register (paginated) |
| `GET` | `/api/regulatory/deadlines` | Deadline calendar |
| `GET` | `/api/regulatory/changes` | Regulatory change feed |
| `POST` | `/api/search/semantic` | Vector similarity search |
| `POST` | `/api/search/ask` | RAG-powered Q&A |
| `GET` | `/api/export/obligations/csv` | CSV export |
| `POST` | `/api/ingest/trigger/{source}` | Trigger data scraping |

See [full API reference](docs/api-reference.md) for request/response details.

## Data Sources

| Source | Type | Content |
|--------|------|---------|
| **Banxico** | Market + Regulatory | Monetary policy, press releases, circulares, economic indicators (SIE API) |
| **CNBV** | Regulatory | Fintech disposiciones, regulatory reports, compliance notices |
| **BMV** | Market | XBRL quarterly filings from major Mexican issuers |
| **Financial News** | Market | El Economista RSS feeds (finance, markets, economy) |
| **DOF** | Regulatory | Diario Oficial financial regulatory publications |

## License

MIT
