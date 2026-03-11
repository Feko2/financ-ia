# Financ.ia — Mexican Fintech AI Platform

A full-stack AI platform that provides **market intelligence** and **regulatory intelligence** for the Mexican financial ecosystem. Ingests real documents from Banxico, CNBV, BMV, and financial news, then extracts structured signals using local LLMs and NLP.

## What It Does

### Market Intelligence Module
- **Sentiment analysis** of financial documents with per-entity and per-sector scoring
- **Entity tracking** across companies, institutions, and sectors (Grupo Bimbo, Banorte, CEMEX, etc.)
- **Risk signal extraction** classified by category (credit, market, regulatory, operational, liquidity, FX) and severity
- **Macro narrative tracking** — how tone around inflation, peso, nearshoring, interest rates is shifting
- **Sector heatmap** — aggregate sentiment by sector with visual dashboard

### Regulatory Intelligence Module
- **Obligation extraction** — every "must", "shall", "is required to" from CNBV disposiciones and Banxico circulares
- **Deadline calendar** — reporting frequencies and due dates extracted automatically
- **Change detection** — what's new or different between regulation versions
- **Impact classification** — which entity types each regulation affects
- **Document summaries** — plain-language summaries of dense regulatory text

### Cross-Module Features
- **Semantic search** across all documents using pgvector embeddings
- **RAG-powered Q&A** — ask natural language questions and get sourced answers
- **CSV/JSON export** of obligations, risk signals, and sentiment data
- **Unified dashboard** with overview statistics across both modules

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        Data Sources                             │
│  Banxico API  │  CNBV Portal  │  BMV XBRL  │  News RSS  │ DOF  │
└──────┬────────┴───────┬───────┴─────┬──────┴─────┬──────┴──┬───┘
       │                │             │            │         │
       ▼                ▼             ▼            ▼         ▼
┌─────────────────────────────────────────────────────────────────┐
│                    Celery Workers (Async)                        │
│  ┌──────────┐  ┌──────────┐  ┌───────────┐  ┌───────────────┐  │
│  │ Scrapers │→ │ Parsers  │→ │ LLM (     │→ │ Store Results │  │
│  │          │  │ PDF/HTML │  │  Ollama)  │  │ in PostgreSQL │  │
│  │          │  │ XBRL     │  │ + spaCy   │  │ + pgvector    │  │
│  └──────────┘  └──────────┘  └───────────┘  └───────────────┘  │
└─────────────────────────────────────────────────────────────────┘
       │                                              │
       ▼                                              ▼
┌──────────────┐                           ┌──────────────────┐
│  FastAPI     │◄─────────────────────────►│  PostgreSQL 16   │
│  REST API    │                           │  + pgvector      │
└──────┬───────┘                           └──────────────────┘
       │
       ▼
┌─────────────────────────────────────────────────────────────────┐
│                    Next.js Dashboard                             │
│  Overview │ Sentiment │ Entities │ Risks │ Obligations │ Search │
└─────────────────────────────────────────────────────────────────┘
```

## Tech Stack

| Layer | Technology |
|-------|-----------|
| **Backend** | Python 3.12, FastAPI, Celery, SQLAlchemy 2.0, Alembic |
| **AI/NLP** | Ollama (Llama 3.1 8B), spaCy (es_core_news_lg), sentence-transformers |
| **Database** | PostgreSQL 16 + pgvector |
| **Frontend** | Next.js 15, TypeScript, Tailwind CSS, Recharts, TanStack Query |
| **Queue** | Redis + Celery |
| **Infra** | Docker Compose |

## Quick Start

### Prerequisites
- Docker and Docker Compose
- 8GB+ RAM (for Ollama LLM inference)

### Setup
```bash
# Clone and enter the project
cd financial_aidvisor

# Start everything
./scripts/setup.sh

# Or manually:
docker compose up -d

# Pull the LLM model (first time only)
docker compose exec ollama ollama pull llama3.1:8b
```

### Access
- **Dashboard**: http://localhost:3000
- **API Docs**: http://localhost:8000/docs
- **API Health**: http://localhost:8000/api/health

### Seed Sample Data
```bash
# Trigger ingestion from all sources
curl -X POST http://localhost:8000/api/ingest/trigger-all

# Or from a specific source
curl -X POST http://localhost:8000/api/ingest/trigger/banxico
curl -X POST http://localhost:8000/api/ingest/trigger/cnbv
curl -X POST http://localhost:8000/api/ingest/trigger/news
```

## Local Development (Without Docker)

### Backend
```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
python -m spacy download es_core_news_lg

# Start PostgreSQL and Redis locally, then:
alembic upgrade head
uvicorn app.main:app --reload
```

### Frontend
```bash
cd frontend
npm install
npm run dev
```

### Ollama
```bash
# Install Ollama: https://ollama.com
ollama pull llama3.1:8b
ollama serve
```

## API Endpoints

### Documents
- `GET /api/documents/` — List documents (paginated, filterable)
- `POST /api/documents/` — Create document (triggers processing)
- `GET /api/documents/{id}` — Document detail

### Market Intelligence
- `GET /api/market/overview` — Dashboard overview (stats, heatmap, top entities)
- `GET /api/market/sentiment` — Sentiment scores list
- `GET /api/market/entities` — Entity rankings
- `GET /api/market/risks` — Risk signal feed

### Regulatory Intelligence
- `GET /api/regulatory/overview` — Obligations summary
- `GET /api/regulatory/obligations` — Obligation register (paginated)
- `GET /api/regulatory/deadlines` — Deadline calendar data
- `GET /api/regulatory/changes` — Regulatory change feed

### Search & Q&A
- `POST /api/search/semantic` — Semantic search across all documents
- `POST /api/search/ask` — RAG-powered question answering

### Export
- `GET /api/export/obligations/csv` — Export obligations as CSV
- `GET /api/export/risk-signals/csv` — Export risk signals as CSV
- `GET /api/export/sentiment/json` — Export sentiment data as JSON

### Ingestion
- `POST /api/ingest/trigger/{source}` — Trigger scraping for a source
- `POST /api/ingest/trigger-all` — Trigger all scrapers

## Data Sources

| Source | Type | Content |
|--------|------|---------|
| **Banxico** | Market + Regulatory | Monetary policy, press releases, circulares, economic indicators |
| **CNBV** | Regulatory | Fintech disposiciones, regulatory reports, compliance notices |
| **BMV** | Market | XBRL quarterly filings from major Mexican issuers |
| **Financial News** | Market | El Economista RSS feeds (finance, markets, economy) |
| **DOF** | Regulatory | Diario Oficial financial regulatory publications |

## Project Structure

```
financial_aidvisor/
├── backend/              # FastAPI + Celery backend
│   ├── app/
│   │   ├── api/routes/   # REST API endpoints
│   │   ├── core/         # Config, database
│   │   ├── models/       # SQLAlchemy models
│   │   ├── schemas/      # Pydantic schemas (API + LLM output)
│   │   ├── services/
│   │   │   ├── ingestion/  # Data source scrapers
│   │   │   ├── parsers/    # PDF, HTML, XBRL parsers
│   │   │   ├── llm/        # Ollama client + structured extraction
│   │   │   ├── market/     # Sentiment, NER, risk pipelines
│   │   │   └── regulatory/ # Obligation, deadline, change detection
│   │   └── workers/      # Celery async tasks
│   └── alembic/          # Database migrations
├── frontend/             # Next.js dashboard
│   └── src/
│       ├── app/          # Pages (market, regulatory, search, docs)
│       ├── components/   # UI components, charts, layout
│       └── lib/          # API client, types, utils
├── ml/
│   ├── prompts/          # LLM prompt templates (versioned)
│   └── evaluation/       # Benchmark test sets
├── data/
│   ├── seeds/            # Sample documents for development
│   └── lexicons/         # Financial sentiment lexicons
├── scripts/              # Setup and utility scripts
└── docker-compose.yml    # Full local stack
```

## License

MIT
