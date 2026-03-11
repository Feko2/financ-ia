# Backend Deep-Dive

## Configuration (`app/core/config.py`)

All configuration is managed through `pydantic-settings`, which reads from environment variables with `.env` file fallback. Key settings:

| Variable | Default | Purpose |
|----------|---------|---------|
| `DATABASE_URL` | `postgresql+asyncpg://...` | Async DB connection (FastAPI) |
| `REDIS_URL` | `redis://localhost:6379/0` | Celery broker and result backend |
| `LLM_PROVIDER` | `openai` | Which LLM backend to use (`openai` or `ollama`) |
| `OPENAI_API_KEY` | (empty) | OpenAI API key for gpt-4o-mini |
| `OPENAI_MODEL` | `gpt-4o-mini` | Model for structured extraction |
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Local Ollama server URL |
| `OLLAMA_MODEL` | `llama3.1:8b` | Primary local model |
| `EMBEDDING_MODEL` | `intfloat/multilingual-e5-large` | Sentence-transformers model for embeddings |
| `EMBEDDING_DIMENSION` | `1024` | Vector dimension for pgvector |

The `model_config = {"env_file": ".env", "extra": "ignore"}` setting means unknown env vars won't cause validation errors — important when Docker Compose injects extra variables.

## Database Layer (`app/core/database.py`)

- **Engine**: `create_async_engine` with `pool_pre_ping=True` (auto-reconnects stale connections)
- **Sessions**: `async_sessionmaker` with `expire_on_commit=False` — prevents lazy-load issues when returning ORM objects from endpoints
- **Dependency**: `get_db()` is an async generator that yields a session, commits on success, and rolls back on exception

## ORM Models

### `Document` (`app/models/document.py`)

The central entity. Every ingested piece of content becomes a Document.

- **Enums**: `DocumentSource` (banxico, cnbv, bmv, news, dof), `DocumentModule` (market, regulatory), `ProcessingStatus` (pending, processing, completed, failed)
- **Key fields**: `raw_text` (full content), `summary` (LLM-generated), `processing_status` (state machine)
- **Relationships**: One-to-many with `embeddings`, `sentiment_scores`, `entity_mentions`, `risk_signals`, `obligations`

**Enum nuance**: SQLAlchemy enums use `values_callable=lambda e: [x.value for x in e]` to ensure lowercase values (`banxico`) are sent to PostgreSQL instead of Python enum names (`BANXICO`). Without this, `asyncpg` sends the uppercase name and PostgreSQL rejects it because the DB-level enum was created with lowercase values in the Alembic migration.

### `Entity` + `EntityMention`

Entities are **normalized** — the same company (e.g., "Banco de México") appears once in `entities` with a unique name. Each occurrence in a document creates an `EntityMention` with:
- `context_snippet`: The surrounding text (up to 500 chars)
- `sentiment_score`: Per-mention sentiment toward that entity

This design enables tracking sentiment toward a specific entity across documents over time.

### `SentimentScore`

One per document (overall sentiment). Stores:
- `score`: Float from -1.0 to 1.0
- `confidence`: Model's self-reported confidence
- `sector`: Which financial sector the document relates to
- `key_phrases`: JSONB with the phrases that drove the sentiment
- `model_used`: Tracks which LLM produced the score (useful for A/B comparisons)

### `RiskSignal`

Risk flags extracted from market documents:
- `category`: credit, market, regulatory, operational, liquidity, fx
- `severity`: low, medium, high, critical
- Optional `entity_id` foreign key linking to the affected entity

### `Obligation`

Regulatory requirements extracted from compliance documents:
- `obligation_type`: reporting, prohibition, requirement, disclosure, governance
- `affected_entity_type`: Free-text (e.g., "Instituciones de Tecnología Financiera")
- `deadline`: Extracted deadline string (e.g., "2026-07-15" or "Día 10 de cada mes")
- `frequency`: How often (mensual, trimestral, permanente, por evento)
- `status`: active, superseded, revoked (defaults to active)

### `RegulatoryChange`

Tracks diffs between regulation versions:
- `previous_document_id`: Foreign key to the earlier version
- `change_summary`: LLM-generated natural-language summary
- `new_obligations`, `removed_obligations`, `modified_obligations`: JSONB arrays

### `DocumentEmbedding`

Vector representations for semantic search:
- `chunk_text`: The text chunk this embedding represents
- `chunk_index`: Position in the document
- `embedding`: `Vector(1024)` column (pgvector type)

## LLM Client (`app/services/llm/client.py`)

### Provider Abstraction

`LLMClient` is a facade that dispatches to `OpenAIClient` or `OllamaClient` based on `settings.llm_provider`. Both implement the same interface:

- `generate(prompt)` → plain text response
- `extract_structured(prompt, schema)` → validated Pydantic model instance
- `agenerate(prompt)` → async version
- `aextract_structured(prompt, schema)` → async structured extraction

### OpenAI Structured Outputs

The OpenAI client uses the `response_format.json_schema` parameter with `strict: true`. This guarantees the response is valid JSON matching the schema — no parsing failures.

**Schema cleaning**: Pydantic's `model_json_schema()` generates features OpenAI doesn't support in strict mode:
- `title`, `default`, `examples` → stripped
- `minimum`, `maximum` (from `Field(ge=..., le=...)`) → stripped
- Missing `additionalProperties: false` → added to all objects
- Missing `required` → all properties added to required array
- Nested `$defs`, `anyOf`, `items` → recursively cleaned

The `_clean_schema()` function handles all of this.

### Rate Limit Handling

OpenAI returns 429 when rate limited. The client retries with exponential backoff:
- Attempt 1: wait 5s
- Attempt 2: wait 10s
- Attempt 3: wait 20s
- Attempt 4: wait 40s
- Attempt 5: wait 60s (cap)

Both sync (`time.sleep`) and async (`asyncio.sleep`) versions exist.

### Ollama Fallback

When `LLM_PROVIDER=ollama`, the client calls Ollama's `/api/generate` endpoint with the `format` parameter for JSON schema enforcement. Timeouts are set to 600s because local CPU inference on an ARM Mac inside Docker is extremely slow (10+ minutes per document with llama3.1:8b).

## Analysis Pipelines

### Market Intelligence Pipeline (`app/services/market/pipeline.py`)

Orchestrates the full market analysis for a single document:

1. **Text preparation**: Truncates `raw_text` to 12,000 characters (fits comfortably in most LLM context windows while leaving room for the prompt template)
2. **Prompt construction**: Loads `ml/prompts/market_analysis.txt` and injects the document text
3. **LLM extraction**: Calls `extract_structured()` with `MarketAnalysisResult` schema, which enforces:
   - `summary` (plain-language)
   - `overall_sentiment` with score, confidence, key phrases, reasoning
   - `entities[]` with name, canonical name, type, sector, context, per-entity sentiment
   - `risk_signals[]` with text, category, severity
   - `topics[]` (inflation, nearshoring, etc.)
4. **Storage**:
   - Sets `document.summary` from LLM output
   - Creates `SentimentScore` with sector from first entity's sector
   - For each entity: checks if already exists (dedup by canonical name), creates `Entity` if new, creates `EntityMention` with context and sentiment
   - For each risk signal: creates `RiskSignal` with mapped category and severity enums
5. **Embedding generation**: Chunks the full text and stores vector embeddings

### Regulatory Intelligence Pipeline (`app/services/regulatory/pipeline.py`)

Same structure, different extraction:

1. **Text preparation**: Same 12,000 char limit
2. **Prompt**: Uses `ml/prompts/regulatory_analysis.txt` focusing on obligations, modal verbs (deberá, deberán, queda prohibido)
3. **LLM extraction**: Returns `RegulatoryAnalysisResult` with:
   - `summary`
   - `obligations[]` with text, type, affected entity, deadline, frequency, severity
   - `affected_entity_types[]`
   - `key_changes[]`
4. **Storage**: Creates `Obligation` rows with type mapping and deadline validation via `extract_deadlines_from_text()`
5. **Embedding generation**: Same as market pipeline

### Supporting Services

#### Loughran-McDonald Sentiment Validator (`app/services/market/sentiment.py`)

A rule-based cross-check for LLM sentiment scores using financial lexicons. Contains ~150 Spanish and English financial terms:

- **Negative**: inflación, riesgo, incumplimiento, morosidad, volatilidad, deterioro...
- **Positive**: crecimiento, utilidad, expansión, estabilidad, rentabilidad, superávit...

`validate_llm_sentiment()` compares the LLM score against the lexicon score. If divergence exceeds 0.5, it applies a -0.2 confidence adjustment. This catches cases where the LLM misreads tone in financial Spanish.

#### spaCy Entity Extractor (`app/services/market/entity_extractor.py`)

Uses `es_core_news_lg` (Spanish large model) for Named Entity Recognition:

- Filters for `ORG`, `PER`, `LOC`, `MISC` entity labels
- Resolves against `KNOWN_MEXICAN_ENTITIES` dictionary containing ~20 major institutions (Banxico, CNBV, BMV, Banorte, CEMEX, etc.) with their aliases and sectors
- Falls back to spaCy label-to-type mapping: `ORG → company`, `PER → person`, `LOC → institution`
- Caches the spaCy model via `@lru_cache(maxsize=1)` to avoid reloading the 500MB model per document

#### Deadline Extractor (`app/services/regulatory/deadline_extractor.py`)

Pure regex extraction for Spanish regulatory deadlines. Seven patterns for deadlines:

- "dentro de {N} días hábiles/naturales"
- "a más tardar el {N} de {Mes} de {Año}"
- "plazo máximo de {N} días/meses"
- "fecha límite {DD/MM/AAAA}"
- "antes del {N} de {Mes}"
- "{N} de {Mes} de {Año}"
- "plazo de {N} días"

And nine patterns for frequencies: mensual, trimestral, semestral, anual, diario, semanal, bimestral, "cada {N} días", "por evento/operación".

#### Change Detector (`app/services/regulatory/change_detector.py`)

Compares two versions of a regulation using `difflib.unified_diff`:

1. Splits both documents into lines
2. Identifies added (`+`) and removed (`-`) lines, filtering out trivial ones (< 20 chars)
3. Caps at 20 changes per side to avoid overwhelming the LLM
4. Computes `SequenceMatcher` similarity ratio
5. Sends the diff to the LLM with a prompt asking for a structured change summary
6. Stores the result as a `RegulatoryChange` row

## Document Parsers

### PDF Parser (`app/services/parsers/pdf_parser.py`)

Uses PyMuPDF (`fitz`) for text extraction:
- Accepts file paths or raw bytes
- Extracts text page-by-page with `page.get_text()`
- Cleans output (strips whitespace, removes empty lines)
- `extract_text_by_page()` variant returns a list for page-level processing

### HTML Parser (`app/services/parsers/html_parser.py`)

Uses BeautifulSoup with noise removal:
- **Noise tags removed**: script, style, nav, footer, header, aside, form
- `extract_article()` tries to find the main content via: `<article>` → `<main>` → `div.content/post/entry` → largest `<div>` by text length
- Drops lines ≤ 2 characters (removes menu items, icons)
- Collapses runs of 3+ newlines to 2

### XBRL Parser (`app/services/parsers/xbrl_parser.py`)

Parses XML/XBRL filings for financial data:
- Searches for elements matching ~20 financial concepts (Assets, Liabilities, Revenue, NetIncome, etc.) in both English and Spanish
- Extracts `value`, `contextRef`, and `unitRef` attributes
- `to_text_summary()` converts parsed data into a natural-language text that the LLM can analyze

### Text Chunker (`app/services/parsers/chunker.py`)

Sentence-aware chunking for embedding generation:
- Default chunk size: 1000 chars with 200-char overlap
- Splits on sentence boundaries (`.`, `!`, `?`) but avoids splitting after common abbreviations (`art.`, `inc.`, `no.`, `etc.`)
- Overlap ensures that context spanning chunk boundaries isn't lost during semantic search

## Celery Workers (`app/workers/`)

### Configuration (`celery_app.py`)

- Broker and backend: Redis
- Serialization: JSON only (no pickle for security)
- Timezone: `America/Mexico_City`
- `task_acks_late=True`: Tasks aren't acknowledged until complete (prevents loss on worker crash)
- `worker_prefetch_multiplier=1`: Worker only fetches one task at a time (important for long-running LLM tasks)
- Autodiscovers tasks in `app.workers`

### Tasks (`tasks.py`)

Two registered tasks:

**`process_document(document_id)`**: The main pipeline task.
- `bind=True, max_retries=3`: Enables `self.retry()` with 60s countdown
- Creates a **sync** SQLAlchemy session (psycopg2)
- Sets status to `processing`, runs the appropriate pipeline, sets status to `completed`
- On failure: sets status to `failed`, logs the error, retries

**`ingest_source(source)`**: Triggers a scraper.
- Instantiates the appropriate scraper class
- Runs `scraper.scrape()` which returns new `Document` objects
- Enqueues `process_document` for each new document

## API Routes

### Documents (`/api/documents/`)

- `GET /` — Paginated list with optional filters: `source`, `module`, `status`. Returns item count for planning pagination.
- `GET /{id}` — Document detail including counts of related records (sentiments, risks, obligations, entities)
- `POST /` — Create a document. Immediately enqueues `process_document` via Celery.
- `POST /{id}/reprocess` — Resets status to `pending` and re-queues. Useful after updating prompts.
- `DELETE /{id}` — Cascade-deletes all related records (via FK `ondelete="CASCADE"`)

### Market Intelligence (`/api/market/`)

- `GET /overview` — Aggregate stats: total market docs, average sentiment, risk count, top 10 entities by mention count, sector heatmap (avg sentiment per sector), recent risk signals
- `GET /sentiment` — Flat list of sentiment scores with document titles, filterable by sector
- `GET /entities` — Entity rankings by mention count with average sentiment, filterable by type
- `GET /risks` — Risk signal feed, filterable by category and severity

### Regulatory Intelligence (`/api/regulatory/`)

- `GET /overview` — Total/active obligations, obligation breakdown by type and entity, recent changes, upcoming deadlines
- `GET /obligations` — Paginated obligation register with filters: type, affected entity, severity, status
- `GET /deadlines` — Active obligations with deadlines, filterable by affected entity
- `GET /changes` — Regulatory change feed with new/removed/modified obligation summaries

### Search & RAG (`/api/search/`)

- `POST /semantic` — Takes a query string, generates embedding, runs pgvector cosine similarity search across all document chunks. Returns top matches with similarity scores.
- `POST /ask` — RAG pipeline: semantic search for top 5 chunks, injects them as context into the RAG prompt template, calls `LLMClient.agenerate()`, returns answer with source citations.

### Export (`/api/export/`)

- `GET /obligations/csv` — Streams all obligations as CSV with `StreamingResponse`
- `GET /risk-signals/csv` — Streams risk signals as CSV
- `GET /sentiment/json` — Returns sentiment data as downloadable JSON

All exports include document titles and truncate long text fields to 500 chars for CSV readability.

### Ingestion (`/api/ingest/`)

- `POST /trigger/{source}` — Validates source against `VALID_SOURCES` list, enqueues `ingest_source` task
- `POST /trigger-all` — Enqueues one `ingest_source` task per source
- `POST /reprocess/{document_id}` — Shorthand for re-triggering processing
