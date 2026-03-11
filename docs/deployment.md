# Deployment & DevOps

## Docker Compose Stack

The full development stack consists of 6 services:

| Service | Image | Port | Purpose |
|---------|-------|------|---------|
| `db` | `pgvector/pgvector:pg16` | 5432 | PostgreSQL with vector extension |
| `redis` | `redis:7-alpine` | 6379 | Celery broker + result backend |
| `ollama` | `ollama/ollama:latest` | 11434 | Local LLM server (optional) |
| `backend` | Custom (Python 3.12) | 8000 | FastAPI + Alembic migrations |
| `celery_worker` | Same as backend | — | Async document processing |
| `frontend` | Custom (Node 20) | 3000 | Next.js dashboard |

### Service Dependencies

```
db (healthy) ──┐
               ├──> backend ──> frontend
redis (healthy)┤
               ├──> celery_worker
ollama ────────┘
```

The `backend` waits for `db` and `redis` health checks to pass before starting. Its entrypoint runs `alembic upgrade head` (migrations) before starting uvicorn. The `celery_worker` has the same dependency chain.

### Volume Mounts

**Development mode** mounts source code for hot-reload:

- `./backend:/app` — Backend code (uvicorn `--reload` watches for changes)
- `./ml:/app/ml` — Prompt templates (edit prompts without rebuilding)
- `./data:/app/data` — Seed data and lexicons
- `./frontend/src:/app/src` and `./frontend/public:/app/public` — Frontend source (Next.js dev server hot-reloads)

**Persistent volumes**:
- `pgdata` — PostgreSQL data directory
- `ollama_data` — Downloaded LLM model weights (~5GB for llama3.1:8b)

### Environment Variables

The `.env` file is read by Docker Compose for variable substitution (`${OPENAI_API_KEY:-}`). The backend and celery_worker services receive these:

```yaml
DATABASE_URL: postgresql+asyncpg://financia:financia_dev@db:5432/financia
REDIS_URL: redis://redis:6379/0
OLLAMA_BASE_URL: http://ollama:11434
LLM_PROVIDER: ${LLM_PROVIDER:-openai}
OPENAI_API_KEY: ${OPENAI_API_KEY:-}
OPENAI_MODEL: ${OPENAI_MODEL:-gpt-4o-mini}
```

Note the hostname difference: inside Docker, services reach each other via service names (`db`, `redis`, `ollama`), not `localhost`. The `.env` file uses `localhost` for local development without Docker.

## Production Dockerfiles

### Backend (`backend/Dockerfile.prod`)

Multi-stage build:
1. **Builder stage**: Installs all dependencies + spaCy model into a virtual environment
2. **Final stage**: Copies only `site-packages` and the app code — no build tools, no dev dependencies
3. **CMD**: `uvicorn app.main:app --host 0.0.0.0 --port 8000` (no `--reload`)

The spaCy model (`es_core_news_lg`, ~500MB) is downloaded during the build to avoid runtime downloads.

### Frontend (`frontend/Dockerfile.prod`)

Multi-stage build using Next.js standalone output:
1. **Builder stage**: `npm ci` + `npm run build`
2. **Final stage**: Copies `.next/standalone`, `.next/static`, and `public`
3. **CMD**: `node server.js`

The `output: "standalone"` in `next.config.ts` enables this — Next.js generates a self-contained Node.js server without needing `node_modules`.

## Database Migrations

Alembic manages schema migrations. The single migration (`001_initial_schema.py`) creates all 8 tables and their indexes.

### Alembic Configuration Nuance

The `alembic/env.py` needs a **synchronous** database connection (Alembic doesn't support async). It resolves the connection URL in this priority:

1. `DATABASE_URL_SYNC` env var (if set explicitly)
2. `DATABASE_URL` env var (strips `+asyncpg` from the scheme)
3. `alembic.ini` fallback (uses `localhost`, only for local dev)

This was a deployment issue: the original code only checked `DATABASE_URL_SYNC` and fell back to `alembic.ini` which had `localhost` — but inside Docker, the database host is `db`. The fix was to also check `DATABASE_URL` and strip the async driver prefix.

## Discovered Deployment Nuances

### 1. PostgreSQL Enum Values (Uppercase vs Lowercase)

**Problem**: Python enums like `DocumentSource.BANXICO` have `.name = "BANXICO"` and `.value = "banxico"`. SQLAlchemy's `Enum` column type defaults to sending the `.name` (uppercase) to PostgreSQL, but the Alembic migration created the DB enum with lowercase values.

**Symptom**: `asyncpg.exceptions.InvalidTextRepresentationError: invalid input value for enum documentsource: "BANXICO"`

**Fix**: Added `values_callable=lambda e: [x.value for x in e]` to every `Enum()` column definition. This tells SQLAlchemy to map enum members to their `.value` strings. This affected the Document model (3 enum columns), Entity (1), RiskSignal (2), and Obligation (2).

This also manifested in the Celery worker when trying to update `processing_status` — the `psycopg2` driver has the same issue. Since the worker doesn't auto-reload, it required a container restart after the fix.

### 2. Dual Database Drivers (asyncpg + psycopg2)

**Problem**: FastAPI uses async SQLAlchemy (`asyncpg`), but Celery workers are synchronous and Alembic migrations require a sync connection.

**Symptom**: `ModuleNotFoundError: No module named 'psycopg2'` when running Alembic migrations or Celery tasks.

**Fix**: Added `psycopg2-binary` to `pyproject.toml` dependencies. The Celery worker builds its sync engine by doing `settings.database_url.replace("+asyncpg", "")` to convert the URL from `postgresql+asyncpg://...` to `postgresql://...` (which defaults to psycopg2).

### 3. Alembic Host Resolution Inside Docker

**Problem**: `alembic.ini` has `sqlalchemy.url = postgresql://...@localhost:5432/...` but inside Docker, the database hostname is `db`.

**Symptom**: `Connection refused` to `localhost:5432` when the backend container starts.

**Fix**: Modified `alembic/env.py` to check `DATABASE_URL` environment variable (which Docker Compose sets to `...@db:5432/...`) before falling back to `alembic.ini`.

### 4. LLM Timeout on Local Inference

**Problem**: Running llama3.1:8b on CPU inside Docker (ARM Mac, no GPU passthrough, `size_vram: 0`) is extremely slow — 3+ minutes per structured extraction.

**Symptom**: `httpx.ReadTimeout` after 180 seconds, then fallback to `mistral:7b` which returns 404 (not pulled).

**Fix**: Increased timeouts to 600s for Ollama client. Ultimately switched to OpenAI (`gpt-4o-mini`) which processes documents in 7-12 seconds. The architecture supports both providers via the `LLM_PROVIDER` config flag.

### 5. OpenAI Rate Limiting on Initial Load

**Problem**: When re-queuing all 10 documents at once, the Celery worker would fire multiple concurrent requests to OpenAI, triggering 429 rate limits.

**Symptom**: `Client error '429 Too Many Requests'` on all tasks simultaneously, causing cascading retries.

**Fix**: Three-pronged approach:
1. Reduced Celery concurrency from 2 to 1 (`--concurrency=1`)
2. Added exponential backoff retry in the OpenAI client (5s, 10s, 20s, 40s, 60s)
3. Purged stale tasks from Redis (`FLUSHALL`) before restarting to prevent retry storms

### 6. OpenAI Structured Output Schema Compatibility

**Problem**: Pydantic's `model_json_schema()` generates JSON Schema features that OpenAI's strict mode doesn't support: `title`, `default`, `minimum`/`maximum` constraints, and missing `additionalProperties: false`.

**Symptom**: `400 Bad Request` from OpenAI with schema validation errors.

**Fix**: Created `_clean_schema()` function that recursively strips unsupported keywords and adds required OpenAI fields. This runs on every schema before sending to the API.

### 7. Sentence-Transformers Model Download

**Problem**: The `intfloat/multilingual-e5-large` embedding model (~1.3GB) downloads from HuggingFace on first use inside the Docker container.

**Symptom**: First document processing takes ~60 seconds (model download) + processing time.

**Mitigation**: The model is cached in the container's filesystem after first download. For production, the Dockerfile.prod should pre-download the model during build. The model is loaded with `@lru_cache(maxsize=1)` to prevent reloading between documents.

### 8. Celery Worker Doesn't Hot-Reload

**Problem**: Unlike uvicorn (which has `--reload`), Celery workers don't watch for file changes.

**Symptom**: Code changes to models, pipelines, or the LLM client aren't reflected in the worker until it's restarted.

**Fix**: After making code changes that affect worker behavior, run `docker compose restart celery_worker`. For development, consider adding `watchdog` with `celery --autoreload` (not enabled by default because it can cause issues with long-running tasks).

### 9. Nested Git Repository from create-next-app

**Problem**: `create-next-app` initializes its own `.git` directory, creating a nested git repository.

**Symptom**: `git add` warns about embedded git repository and adds `frontend` as a submodule reference.

**Fix**: Removed `frontend/.git` and re-added `frontend/` to the main repository's index.

### 10. JSONB Schema Mismatch

**Problem**: The `regulatory_changes` table stores `new_obligations`, `removed_obligations`, and `modified_obligations` as JSONB. The seed data stored these as JSON arrays, but the Pydantic response schema declared them as `dict | None`.

**Symptom**: `pydantic_core.ValidationError: Input should be a valid dictionary` when the API tried to serialize array data into a dict field.

**Fix**: Changed the Pydantic schema fields from `dict | None` to `Any | None` since JSONB columns can contain any valid JSON type (arrays, objects, or scalars).

## Startup Sequence

For a clean first-time setup:

```bash
# 1. Create .env from example
cp .env.example .env
# Edit .env to add OPENAI_API_KEY

# 2. Start infrastructure
docker compose up -d db redis

# 3. Wait for health checks
docker compose ps  # both should show "healthy"

# 4. Start backend (runs migrations on startup)
docker compose up -d backend celery_worker

# 5. Start frontend
docker compose up -d frontend

# 6. Seed demo data
python3 scripts/seed_demo_data.py

# 7. (Optional) Process documents through the LLM
curl -X POST http://localhost:8000/api/documents/1/reprocess
```

Or simply: `docker compose up -d` (starts everything, migrations run automatically, but requires `db` and `redis` to be healthy first — which the health checks ensure).

## Monitoring

- **Backend health**: `GET http://localhost:8000/api/health`
- **API docs**: `http://localhost:8000/docs` (Swagger UI)
- **Celery worker logs**: `docker compose logs celery_worker -f`
- **PostgreSQL**: Connect via `psql -h localhost -U financia -d financia`
- **Redis**: `docker compose exec redis redis-cli MONITOR`
