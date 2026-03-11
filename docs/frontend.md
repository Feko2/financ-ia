# Frontend Deep-Dive

## Stack

- **Next.js 15** with App Router (file-system routing under `src/app/`)
- **TypeScript** throughout
- **Tailwind CSS** for styling with CSS variable theming
- **Recharts** for charts (sentiment timeline, area charts)
- **TanStack Query** for data fetching, caching, and synchronization
- **Lucide React** for icons
- **Geist** font family (sans + mono)

## Application Shell

### Root Layout (`src/app/layout.tsx`)

The layout wraps every page with:
- **Dark theme** by default (`className="dark"` on `<html>`)
- **Geist fonts** loaded via `next/font/google` and applied as CSS variables
- **Fixed sidebar** on the left (256px / `w-64`)
- **Main content area** with `ml-64` offset and `max-w-7xl` max-width container
- **`Providers`** wrapper that initializes TanStack Query's `QueryClient`

### Sidebar (`src/components/layout/sidebar.tsx`)

Fixed-position navigation with four sections:

1. **Overview**: Dashboard home
2. **Market Intelligence**: Sentiment, Entity Tracker, Risk Signals
3. **Regulatory Intelligence**: Obligations, Deadline Calendar, Change Feed
4. **Tools**: Semantic Search, Documents

Active state detection uses `usePathname()` and exact matching (`pathname === href`), highlighted with `bg-white/10`.

### Providers (`src/components/layout/providers.tsx`)

Wraps the app in `QueryClientProvider` with these defaults:
- `staleTime: 30_000` (30 seconds before data is considered stale)
- `retry: 1` (one retry on failure)

The `QueryClient` is created inside `useState` to prevent recreating it on re-renders.

## Pages

### Overview Dashboard (`src/app/page.tsx`)

The landing page. Fetches both `market.overview` and `regulatory.overview` in parallel via two `useQuery` calls.

**Layout**:
- **Top row**: 4 stat cards (total documents, avg sentiment, risk signals, active obligations)
- **Middle row**: Two-column layout with SentimentChart (left) and SectorHeatmap (right)
- **Bottom row**: Two-column layout with Top Entities list (left) and Recent Risk Signals feed (right)

**Sentiment coloring logic**: Positive scores → emerald, negative → red, neutral → gray. Applied consistently across all pages.

### Market Intelligence Pages

**Sentiment (`/market`)**: Displays the sentiment chart and sector heatmap at the top, followed by a table of individual sentiment scores. Each row shows the document title, sector, score (color-coded), confidence, and key phrases.

**Entity Tracker (`/market/entities`)**: Responsive grid (1-3 columns) of entity cards. Each card shows:
- Entity name and type badge
- Sector
- Mention count across all documents
- Average sentiment toward that entity

**Risk Signals (`/market/risks`)**: Vertical feed of risk cards. Severity drives the badge variant:
- `critical` → danger (red)
- `high` → warning (amber)
- `medium` → secondary (gray)
- `low` → outline

Each card shows the risk text, category, severity badge, source document, and timestamp.

### Regulatory Intelligence Pages

**Obligations (`/regulatory`)**: Paginated obligation register. Each obligation card shows:
- Full obligation text
- Type badge, severity badge, status badge
- Affected entity type
- Deadline and frequency (when available)
- Source document

Pagination is client-side with `useState(page)` and query key `["obligations", page]`.

**Deadline Calendar (`/regulatory/calendar`)**: List of active obligations with deadlines. Each entry has a calendar icon, deadline string, obligation text, affected entity, and severity badge.

**Change Feed (`/regulatory/changes`)**: Shows regulatory change summaries from `regulatory_changes` table. Each card displays:
- Document title
- Change summary text
- New obligations count (emerald badge)
- Removed obligations count (red badge)

### Search (`/search`)

Two modes toggled via buttons:

1. **Semantic Search**: Uses `useMutation` to call `POST /api/search/semantic`. Returns document chunks ranked by cosine similarity. Each result shows document title, source/module badges, similarity percentage, and a text preview.

2. **Ask AI (RAG)**: Uses `useMutation` to call `POST /api/search/ask`. Returns a natural-language answer with source citations. Sources are rendered as `SourceCard` components below the answer.

The mode toggle uses `useState` and conditionally renders the appropriate results component.

### Documents (`/documents`)

Document library with paginated table view:
- Columns: title, source, module, processing status, publication date
- Status badges: `completed` → success, `processing` → warning, `failed` → danger, `pending` → secondary
- Simple prev/next pagination

## Component Library

### Chart Components

**`SentimentChart`**: Recharts `AreaChart` with:
- Y-axis domain [-1, 1]
- Gradient fill (blue tones via `oklch` color space)
- Custom tooltip styled as a card
- Empty state placeholder when no data

**`SectorHeatmap`**: Custom CSS grid (not Recharts) that maps sentiment scores to color:
- ≥ 0.3 → emerald (positive)
- ≥ -0.1 → gray (neutral)
- ≥ -0.3 → amber (slightly negative)
- < -0.3 → red (very negative)

Each cell shows sector name, average sentiment, and document count. Hover animation via `hover:scale-105`.

**`StatCard`**: Metric display with icon, value, title, subtitle, and optional trend indicator (up arrow emerald, down arrow red).

### UI Primitives

**`Card`** (and `CardHeader`, `CardTitle`, `CardDescription`, `CardContent`): Composable card layout built with `forwardRef` and Tailwind classes. Uses semantic theme tokens (`bg-card`, `text-card-foreground`, `border`) for dark mode support.

**`Badge`**: CVA (class-variance-authority) component with 7 variants: default, secondary, destructive, outline, success, warning, danger. Used everywhere for status labels, categories, and severity indicators.

## API Client (`src/lib/api.ts`)

Centralized API client with full TypeScript types.

### Configuration

- Base URL: `NEXT_PUBLIC_API_URL` env var (defaults to `http://localhost:8000`)
- `fetchAPI()` helper: adds `Content-Type: application/json`, throws on non-OK responses

### Namespaced Methods

```typescript
api.documents.list({ page })           // GET /api/documents/?page=N
api.documents.detail(id)               // GET /api/documents/{id}
api.documents.create(data)             // POST /api/documents/
api.market.overview()                  // GET /api/market/overview
api.market.sentiment()                 // GET /api/market/sentiment
api.market.entities()                  // GET /api/market/entities
api.market.risks()                     // GET /api/market/risks
api.regulatory.overview()              // GET /api/regulatory/overview
api.regulatory.obligations({ page })   // GET /api/regulatory/obligations?page=N
api.regulatory.changes()               // GET /api/regulatory/changes
api.regulatory.deadlines()             // GET /api/regulatory/deadlines
api.search.semantic(query)             // POST /api/search/semantic
api.search.ask(question)               // POST /api/search/ask
api.health()                           // GET /api/health
```

### TypeScript Interfaces

All API response shapes are typed: `DocumentListResponse`, `DocumentDetail`, `MarketOverview`, `RegulatoryOverview`, `SearchResult`, `RAGResponse`, etc. This provides compile-time safety and autocompletion in all page components.

## Styling Patterns

- **Dark-first**: The app is dark-themed by default via `className="dark"` on `<html>`
- **CSS variables for theming**: Colors like `--background`, `--card`, `--sidebar` are defined as CSS variables, making theme changes trivial
- **Semantic color names**: `bg-card`, `text-muted-foreground`, `border` rather than hardcoded colors
- **Responsive grids**: Most pages use `grid-cols-1 sm:grid-cols-2 lg:grid-cols-3` patterns
- **Consistent spacing**: `space-y-6` between sections, `gap-6` in grids, `p-6` inside cards
- **Hover states**: `hover:bg-muted/50` on interactive elements, `hover:scale-105` on heatmap cells
