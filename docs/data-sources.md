# Data Sources & Ingestion

## Source Overview

Financ.ia ingests documents from five Mexican financial data sources. Each has a dedicated scraper class that extends `BaseScraper`, which provides session management and deduplication (checking if a URL already exists before re-ingesting).

| Source | Module | Scraper Class | Content Types |
|--------|--------|---------------|---------------|
| **Banxico** | Market + Regulatory | `BanxicoScraper` | Press releases, economic indicators (SIE API) |
| **CNBV** | Regulatory | `CNBVScraper` | Fintech disposiciones, regulatory reports |
| **BMV** | Market | `BMVScraper` | XBRL quarterly filings from listed issuers |
| **News** | Market | `NewsScraper` | El Economista RSS (finance, markets, economy) |
| **DOF** | Regulatory | `DOFScraper` | Diario Oficial financial regulation |

## Banxico (`services/ingestion/banxico.py`)

### Press Releases

Scrapes Banxico's public press page for monetary policy communications:

- **URL**: `https://www.banxico.org.mx/publicaciones-y-prensa/`
- **Method**: Fetches the page, finds links containing `comunicados` in the href
- **Parsing**: Checks `Content-Type` of each linked document — if PDF, uses `PDFParser`; if HTML, uses `HTMLParser`
- **Limit**: Up to 10 press releases per scrape

### Economic Indicators (SIE API)

Uses Banxico's SIE (Sistema de Información Económica) REST API:

- **Endpoint**: `https://www.banxico.org.mx/SieAPIRest/service/v1/series/{series_id}/datos/oportuno`
- **Authentication**: Requires `Bmx-Token` header (from `BANXICO_API_TOKEN` env var)
- **Tracked series**:
  - `SF43718` — Target interest rate (tasa objetivo)
  - `SF61745` — Headline inflation (INPC)
  - `SF17908` — USD/MXN exchange rate
  - `SF46410` — International reserves

Each indicator becomes a market-module document with the latest data point as content.

## CNBV (`services/ingestion/cnbv.py`)

Scrapes multiple CNBV portal sections:

- **Fintech Normatividad**: `https://www.cnbv.gob.mx/Normatividad/Disposiciones/Paginas/ITF.aspx`
- **Reportes de Análisis**: `https://www.cnbv.gob.mx/Publicaciones/Paginas/default.aspx`
- **Información Relevante**: `https://www.cnbv.gob.mx/SECTORES-SUPERVISADOS/FINTECH/Paginas/default.aspx`

For each source:
- Selects links matching `a[href$='.pdf']`, `a[href*='documento']`, or `a[href*='circular']`
- Fetches up to 10 documents per source
- Uses PDF or HTML parser based on content-type
- All documents are tagged as `module=regulatory`

## BMV (`services/ingestion/bmv.py`)

Ingests XBRL quarterly filings from the Mexican Stock Exchange:

- **Base URL**: `https://www.bmv.com.mx`
- **Tracked issuers**: BIMBO, FEMSA, AMX (América Móvil), GFNORTE (Banorte), CEMEX, WALMEX, TLEVISA, GMEXICO, AC, GFBANORTE
- **Method**: Fetches `docs-pub/informeAnual/{issuer}` for each issuer
- **Parsing**: If the response is XML/XBRL, uses `XBRLParser` to extract financial concepts (Assets, Liabilities, Revenue, NetIncome, etc.) and converts them to a text summary for LLM analysis

## Financial News (`services/ingestion/news.py`)

Ingests articles via RSS from El Economista, one of Mexico's leading financial newspapers:

- **Feeds**:
  - `https://www.eleconomista.com.mx/rss/sectorfinanciero` — Financial sector
  - `https://www.eleconomista.com.mx/rss/mercados` — Markets
  - `https://www.eleconomista.com.mx/rss/economia` — Economy

- **Process**:
  1. Parse RSS feed with `feedparser`
  2. Extract title, URL, published date (with `parsedate_to_datetime`)
  3. Fetch full article HTML and extract text with `HTMLParser`
  4. Fall back to RSS `summary`/`description` if full article fetch fails
  5. Up to 15 entries per feed

## DOF (`services/ingestion/dof.py`)

Ingests financial regulatory publications from the Diario Oficial de la Federación (Mexico's official gazette):

- **Base URL**: `https://www.dof.gob.mx`
- **Search terms**: Pre-defined phrases targeting financial regulation:
  - "instituciones de tecnología financiera"
  - "sistema financiero"
  - "comisión nacional bancaria"
  - "activos virtuales"
  - "prevención de lavado de dinero"

- **Method**: Uses DOF's search page with `q` parameter and `type=nota`
- **Parsing**: Selects links containing `nota_detalle` in the URL, up to 5 per search term
- **All documents tagged as** `module=regulatory`

## Ingestion Architecture

### BaseScraper Pattern

All scrapers extend `BaseScraper`:

```python
class BaseScraper(ABC):
    def __init__(self, session: Session):
        self.session = session

    @abstractmethod
    def scrape(self) -> list[Document]: ...

    def _document_exists(self, url: str) -> bool:
        # Checks if a document with this URL is already in the DB
```

The `_document_exists` check prevents duplicate ingestion — if a document with the same URL already exists, it's skipped. This makes scraping idempotent.

### Trigger Flow

1. `POST /api/ingest/trigger/{source}` enqueues an `ingest_source` Celery task
2. The task instantiates the appropriate scraper class with a sync DB session
3. `scraper.scrape()` fetches, parses, and inserts new `Document` rows
4. For each new document, a `process_document` task is enqueued
5. The processing pipeline runs the LLM extraction asynchronously

### Error Handling

Scrapers wrap each individual document fetch in a try/except — if one document fails to download or parse, the rest continue. Failed fetches are logged but don't prevent other documents from being ingested.

## Document Parsing Pipeline

The parsers handle three content types encountered from the Mexican financial ecosystem:

### PDF Parser

The most common format for official Mexican financial documents (Banxico communications, CNBV disposiciones, DOF publications). Uses PyMuPDF (`fitz`):
- Handles both file paths and raw bytes
- Extracts text page-by-page
- Cleans whitespace and empty lines
- Does not attempt OCR (assumes text-based PDFs)

### HTML Parser

For web pages and online publications. Uses BeautifulSoup with aggressive noise removal:
- Strips `<script>`, `<style>`, `<nav>`, `<footer>`, `<header>`, `<aside>`, `<form>` tags
- Attempts to find the main article content via `<article>`, `<main>`, or content-class `<div>` elements
- Drops lines ≤ 2 characters (removes navigation remnants, icon text)

### XBRL Parser

For BMV quarterly filings in XML/XBRL format:
- Searches for elements matching ~20 financial concepts in English and Spanish (Assets, Liabilities, Revenue, Activos, Pasivos, Ingresos, etc.)
- Extracts numerical values with their context and unit references
- Converts to a natural-language text summary that the LLM can analyze

### Text Chunker

After parsing, the full text is split into overlapping chunks for embedding generation:
- **Chunk size**: 1000 characters (configurable)
- **Overlap**: 200 characters
- **Sentence-aware**: Splits on sentence boundaries (`.`, `!`, `?`) but respects common abbreviations (`art.`, `inc.`, `no.`, `etc.`, `vol.`) to avoid false splits
- Each chunk becomes one row in the `embeddings` table with a 1024-dim vector

## Prompt Templates

Stored in `ml/prompts/` as plain text files with `{placeholder}` syntax. This keeps prompts version-controlled and editable without code changes.

### `market_analysis.txt`

Instructs the LLM to act as a senior financial analyst specializing in the Mexican market. Requests:
- 2-3 sentence summary
- Overall sentiment score (-1 to 1) with confidence, key phrases, and reasoning
- Entity list with canonical names, types, sectors, context, and per-entity sentiment
- Risk signals with category and severity classification
- Topic tags (inflation, interest_rates, nearshoring, fx, credit_risk, etc.)

Emphasizes Mexican market context: Banxico, peso, nearshoring, CNBV, BMV issuers.

### `regulatory_analysis.txt`

Instructs the LLM to act as a regulatory compliance specialist for Mexican financial regulation. Requests:
- Plain-language summary
- Extracted obligations with type, affected entity type, deadline, frequency, and severity
- List of affected entity types
- Key changes from previous versions

Focuses on Spanish regulatory modal verbs: deberá, deberán, está obligado a, queda prohibido, se requiere.

### `rag_answer.txt`

System prompt for RAG Q&A. Defines the AI as "Financ.ia" specializing in Mexican financial markets and regulation. Rules:
- Answer only from provided context
- Acknowledge when context is insufficient
- Cite source documents
- Match the language of the question (Spanish or English)

### `summarization.txt`

Generic document summarization prompt. Outputs 2-4 sentences covering: what the document is, main findings/requirements, who it affects, and implications.
