# API Reference

Base URL: `http://localhost:8000`

Interactive documentation: `http://localhost:8000/docs` (Swagger UI)

## Health Check

### `GET /api/health`

Returns application status.

**Response** `200`:
```json
{"status": "ok", "app": "Financ.ia"}
```

---

## Documents

### `GET /api/documents/`

List all documents with pagination and optional filters.

**Query Parameters**:
| Param | Type | Default | Description |
|-------|------|---------|-------------|
| `page` | int | 1 | Page number (1-indexed) |
| `page_size` | int | 20 | Items per page (1-100) |
| `source` | string | — | Filter by source: `banxico`, `cnbv`, `bmv`, `news`, `dof` |
| `module` | string | — | Filter by module: `market`, `regulatory` |
| `status` | string | — | Filter by status: `pending`, `processing`, `completed`, `failed` |

**Response** `200`:
```json
{
  "items": [
    {
      "id": 1,
      "source": "banxico",
      "module": "market",
      "doc_type": "press_release",
      "title": "Banco de México aumenta la tasa...",
      "summary": "Banxico incrementó...",
      "url": "https://...",
      "publication_date": "2026-02-15T10:00:00",
      "processing_status": "completed",
      "created_at": "2026-03-10T13:59:51.889346"
    }
  ],
  "total": 10,
  "page": 1,
  "page_size": 20
}
```

### `GET /api/documents/{document_id}`

Get document detail with related record counts.

**Response** `200`:
```json
{
  "id": 1,
  "source": "banxico",
  "module": "market",
  "doc_type": "press_release",
  "title": "...",
  "summary": "...",
  "raw_text": "...",
  "url": "...",
  "publication_date": "2026-02-15T10:00:00",
  "processing_status": "completed",
  "created_at": "...",
  "updated_at": "...",
  "sentiment_count": 1,
  "risk_signal_count": 3,
  "obligation_count": 0,
  "entity_mention_count": 2
}
```

### `POST /api/documents/`

Create a new document and automatically queue it for LLM processing.

**Request Body**:
```json
{
  "source": "banxico",
  "module": "market",
  "doc_type": "press_release",
  "title": "Document title",
  "raw_text": "Full document text content...",
  "url": "https://optional-source-url.com",
  "publication_date": "2026-03-01T00:00:00"
}
```

Required: `source`, `module`, `doc_type`, `title`, `raw_text`
Optional: `url`, `publication_date`

**Response** `201`: Created document object (same shape as list item)

**Side effect**: Enqueues a `process_document` Celery task.

### `POST /api/documents/{document_id}/reprocess`

Reset a document's status to `pending` and re-queue it for processing. Useful after updating prompt templates or switching LLM providers.

**Response** `200`: Updated document object

### `DELETE /api/documents/{document_id}`

Delete a document and all related records (cascade).

**Response** `200`:
```json
{"ok": true}
```

---

## Market Intelligence

### `GET /api/market/overview`

Aggregate market intelligence dashboard data.

**Response** `200`:
```json
{
  "total_documents": 6,
  "avg_sentiment": 0.223,
  "risk_signal_count": 19,
  "top_entities": [
    {
      "entity_id": 1,
      "name": "Banco de México",
      "entity_type": "institution",
      "sector": "Banca Central",
      "mention_count": 5,
      "avg_sentiment": -0.13
    }
  ],
  "sector_heatmap": [
    {
      "sector": "financial_services",
      "avg_sentiment": 0.27,
      "doc_count": 3,
      "trend": 0.0
    }
  ],
  "sentiment_timeline": [],
  "recent_risk_signals": [
    {
      "id": 1,
      "document_id": 5,
      "document_title": "...",
      "text": "...",
      "category": "credit",
      "severity": "high",
      "created_at": "..."
    }
  ]
}
```

### `GET /api/market/sentiment`

List individual sentiment scores.

**Query Parameters**:
| Param | Type | Default | Description |
|-------|------|---------|-------------|
| `sector` | string | — | Filter by sector |
| `limit` | int | 50 | Max results (1-200) |

**Response** `200`: Array of sentiment score objects with document title, sector, score, confidence, model used, and key phrases.

### `GET /api/market/entities`

Entity rankings by document mention frequency.

**Query Parameters**:
| Param | Type | Default | Description |
|-------|------|---------|-------------|
| `entity_type` | string | — | Filter: `company`, `institution`, `person`, `sector` |
| `limit` | int | 20 | Max results (1-100) |

**Response** `200`: Array of entity summaries with mention count and average sentiment.

### `GET /api/market/risks`

Risk signal feed.

**Query Parameters**:
| Param | Type | Default | Description |
|-------|------|---------|-------------|
| `category` | string | — | Filter: `credit`, `market`, `regulatory`, `operational`, `liquidity`, `fx` |
| `severity` | string | — | Filter: `low`, `medium`, `high`, `critical` |
| `limit` | int | 50 | Max results (1-200) |

**Response** `200`: Array of risk signal objects with document title, text, category, severity, and timestamp.

---

## Regulatory Intelligence

### `GET /api/regulatory/overview`

Aggregate regulatory intelligence dashboard data.

**Response** `200`:
```json
{
  "total_obligations": 26,
  "active_obligations": 26,
  "recent_changes": [
    {
      "id": 1,
      "document_id": 7,
      "document_title": "...",
      "previous_document_id": null,
      "change_summary": "...",
      "new_obligations": ["Pruebas de penetración semestrales", "..."],
      "removed_obligations": [],
      "modified_obligations": ["Capital mínimo: 300K → 500K UDIs"],
      "created_at": "..."
    }
  ],
  "upcoming_deadlines": [
    {
      "obligation_id": 12,
      "document_title": "...",
      "obligation_text": "...",
      "deadline": "24 horas",
      "affected_entity_type": "ITF / SOFOMES / Agregadores de pago",
      "severity": "critical"
    }
  ],
  "obligations_by_type": {
    "requirement": 14,
    "reporting": 5,
    "prohibition": 3,
    "disclosure": 3,
    "governance": 1
  },
  "obligations_by_entity": {
    "Instituciones de Tecnología Financiera (ITF)": 4,
    "Exchanges de activos virtuales": 2
  }
}
```

### `GET /api/regulatory/obligations`

Paginated obligation register with filters.

**Query Parameters**:
| Param | Type | Default | Description |
|-------|------|---------|-------------|
| `page` | int | 1 | Page number |
| `page_size` | int | 20 | Items per page (1-100) |
| `obligation_type` | string | — | Filter by type |
| `affected_entity` | string | — | Substring search on affected entity type |
| `severity` | string | — | Filter: `low`, `medium`, `high`, `critical` |
| `status` | string | — | Filter: `active`, `superseded`, `revoked` |

**Response** `200`:
```json
{
  "items": [
    {
      "id": 1,
      "document_id": 7,
      "document_title": "...",
      "text": "Las ITFs deberán mantener un capital mínimo...",
      "obligation_type": "requirement",
      "affected_entity_type": "Instituciones de Tecnología Financiera (ITF)",
      "deadline": "2026-07-15",
      "frequency": "permanente",
      "severity": "high",
      "status": "active",
      "created_at": "..."
    }
  ],
  "total": 26,
  "page": 1,
  "page_size": 20
}
```

### `GET /api/regulatory/deadlines`

Active obligations with deadlines.

**Query Parameters**:
| Param | Type | Default | Description |
|-------|------|---------|-------------|
| `affected_entity` | string | — | Substring search |
| `limit` | int | 20 | Max results (1-100) |

**Response** `200`: Array of deadline entries.

### `GET /api/regulatory/changes`

Regulatory change feed.

**Query Parameters**:
| Param | Type | Default | Description |
|-------|------|---------|-------------|
| `limit` | int | 20 | Max results (1-100) |

**Response** `200`: Array of regulatory change objects with document titles, change summary, and obligation diff arrays.

---

## Search & Q&A

### `POST /api/search/semantic`

Semantic search across all document embeddings using pgvector cosine similarity.

**Request Body**:
```json
{
  "query": "¿Cuál es el impacto del nearshoring en el sistema financiero?",
  "module": "market",
  "limit": 10
}
```

`module` is optional (null searches all documents).

**Response** `200`:
```json
{
  "query": "...",
  "results": [
    {
      "document_id": 3,
      "document_title": "Nearshoring impulsa récord en IED...",
      "chunk_text": "México recibió USD 39,400M en IED durante 2025...",
      "similarity": 0.847,
      "source": "news",
      "module": "market"
    }
  ],
  "total": 5
}
```

### `POST /api/search/ask`

RAG-powered question answering. Retrieves relevant document chunks, injects them as context, and generates a natural-language answer.

**Request Body**:
```json
{
  "question": "¿Qué requisitos de ciberseguridad aplican a las fintechs?",
  "module": "regulatory"
}
```

**Response** `200`:
```json
{
  "question": "...",
  "answer": "De acuerdo con las disposiciones de la CNBV, las ITFs deben implementar controles de ciberseguridad conforme al estándar ISO 27001 y realizar pruebas de penetración semestrales...",
  "sources": [
    {
      "document_id": 7,
      "document_title": "Disposiciones de carácter general...",
      "chunk_text": "...",
      "similarity": 0.891,
      "source": "cnbv",
      "module": "regulatory"
    }
  ]
}
```

---

## Export

### `GET /api/export/obligations/csv`

Download all obligations as CSV.

**Response** `200` (`text/csv`):
```csv
id,document_title,text,obligation_type,affected_entity_type,deadline,frequency,severity,status,created_at
1,"Disposiciones...","Las ITFs deberán...",requirement,"ITF","2026-07-15",permanente,high,active,2026-03-10T14:00:00
```

### `GET /api/export/risk-signals/csv`

Download all risk signals as CSV.

**Response** `200` (`text/csv`):
```csv
id,document_title,text,category,severity,created_at
1,"Banco de México...","Presiones inflacionarias...",market,high,2026-03-10T14:00:00
```

### `GET /api/export/sentiment/json`

Download sentiment data as JSON.

**Response** `200` (`application/json`):
```json
[
  {
    "document_id": 1,
    "document_title": "...",
    "sector": "Política Monetaria",
    "score": -0.3,
    "confidence": 0.88,
    "model_used": "gpt-4o-mini",
    "key_phrases": {"phrases": ["presiones inflacionarias", "..."]},
    "created_at": "..."
  }
]
```

---

## Ingestion

### `POST /api/ingest/trigger/{source}`

Trigger document scraping for a specific source.

**Path Parameter**: `source` — one of `banxico`, `cnbv`, `bmv`, `news`, `dof`

**Response** `200`:
```json
{"message": "Ingestion triggered for banxico", "task_id": "abc123..."}
```

**Response** `400`:
```json
{"detail": "Invalid source: xyz. Valid: banxico, cnbv, bmv, news, dof"}
```

### `POST /api/ingest/trigger-all`

Trigger scraping for all sources simultaneously.

**Response** `200`:
```json
{"message": "Ingestion triggered for all sources", "sources": ["banxico", "cnbv", "bmv", "news", "dof"]}
```

### `POST /api/ingest/reprocess/{document_id}`

Re-queue a document for LLM processing.

**Response** `200`:
```json
{"message": "Reprocessing triggered for document 5", "task_id": "def456..."}
```
