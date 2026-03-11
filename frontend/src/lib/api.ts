const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

async function fetchAPI<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: { "Content-Type": "application/json", ...options?.headers },
    ...options,
  });
  if (!res.ok) {
    throw new Error(`API error: ${res.status} ${res.statusText}`);
  }
  return res.json();
}

// Documents
export const api = {
  documents: {
    list: (params?: Record<string, string>) => {
      const qs = params ? "?" + new URLSearchParams(params).toString() : "";
      return fetchAPI<DocumentListResponse>(`/api/documents/${qs}`);
    },
    get: (id: number) => fetchAPI<DocumentDetail>(`/api/documents/${id}`),
    annotations: (id: number) => fetchAPI<DocumentAnnotations>(`/api/documents/${id}/annotations`),
    create: (data: DocumentCreate) =>
      fetchAPI<DocumentResponse>("/api/documents/", { method: "POST", body: JSON.stringify(data) }),
  },

  market: {
    overview: () => fetchAPI<MarketOverview>("/api/market/overview"),
    sentiment: (params?: Record<string, string>) => {
      const qs = params ? "?" + new URLSearchParams(params).toString() : "";
      return fetchAPI<SentimentResponse[]>(`/api/market/sentiment${qs}`);
    },
    entities: (params?: Record<string, string>) => {
      const qs = params ? "?" + new URLSearchParams(params).toString() : "";
      return fetchAPI<EntitySummary[]>(`/api/market/entities${qs}`);
    },
    risks: (params?: Record<string, string>) => {
      const qs = params ? "?" + new URLSearchParams(params).toString() : "";
      return fetchAPI<RiskSignalResponse[]>(`/api/market/risks${qs}`);
    },
    entityMentions: (entityId: number) =>
      fetchAPI<EntityMentionResponse[]>(`/api/market/entities/${entityId}/mentions`),
  },

  regulatory: {
    overview: () => fetchAPI<RegulatoryOverview>("/api/regulatory/overview"),
    obligations: (params?: Record<string, string>) => {
      const qs = params ? "?" + new URLSearchParams(params).toString() : "";
      return fetchAPI<ObligationListResponse>(`/api/regulatory/obligations${qs}`);
    },
    changes: () => fetchAPI<RegulatoryChangeResponse[]>("/api/regulatory/changes"),
    deadlines: () => fetchAPI<DeadlineEntry[]>("/api/regulatory/deadlines"),
  },

  search: {
    semantic: (query: string, module?: string) =>
      fetchAPI<SearchResponse>("/api/search/semantic", {
        method: "POST",
        body: JSON.stringify({ query, module }),
      }),
    ask: (question: string, module?: string) =>
      fetchAPI<RAGResponse>("/api/search/ask", {
        method: "POST",
        body: JSON.stringify({ question, module }),
      }),
  },

  health: () => fetchAPI<{ status: string; app: string }>("/api/health"),
};

// Types
export interface DocumentListResponse {
  items: DocumentResponse[];
  total: number;
  page: number;
  page_size: number;
}

export interface DocumentResponse {
  id: number;
  source: string;
  module: string;
  doc_type: string;
  title: string;
  summary: string | null;
  url: string | null;
  publication_date: string | null;
  processing_status: string;
  created_at: string;
}

export interface DocumentDetail extends DocumentResponse {
  raw_text: string;
  sentiment_count: number;
  risk_signal_count: number;
  obligation_count: number;
  entity_mention_count: number;
}

export interface DocumentCreate {
  source: string;
  module: string;
  doc_type: string;
  title: string;
  raw_text: string;
  url?: string;
  publication_date?: string;
}

export interface MarketOverview {
  total_documents: number;
  avg_sentiment: number | null;
  risk_signal_count: number;
  top_entities: EntitySummary[];
  sector_heatmap: SectorHeatmapEntry[];
  sentiment_timeline: SentimentTimeline[];
  recent_risk_signals: RiskSignalResponse[];
}

export interface SentimentResponse {
  id: number;
  document_id: number;
  document_title: string | null;
  entity_name: string | null;
  sector: string | null;
  score: number;
  confidence: number;
  model_used: string;
  key_phrases: Record<string, unknown> | null;
  created_at: string;
}

export interface SentimentTimeline {
  date: string;
  avg_score: number;
  count: number;
}

export interface SectorHeatmapEntry {
  sector: string;
  avg_sentiment: number;
  doc_count: number;
  trend: number;
}

export interface EntitySummary {
  entity_id: number;
  name: string;
  entity_type: string;
  sector: string | null;
  mention_count: number;
  avg_sentiment: number | null;
}

export interface EntityMentionResponse {
  id: number;
  document_id: number;
  entity_name: string;
  entity_type: string;
  document_title: string;
  context_snippet: string;
  sentiment_score: number | null;
  created_at: string;
}

export interface RiskSignalResponse {
  id: number;
  document_id: number;
  document_title: string | null;
  entity_name: string | null;
  text: string;
  category: string;
  severity: string;
  created_at: string;
}

export interface RegulatoryOverview {
  total_obligations: number;
  active_obligations: number;
  recent_changes: RegulatoryChangeResponse[];
  upcoming_deadlines: DeadlineEntry[];
  obligations_by_type: Record<string, number>;
  obligations_by_entity: Record<string, number>;
}

export interface ObligationListResponse {
  items: ObligationResponse[];
  total: number;
  page: number;
  page_size: number;
}

export interface ObligationResponse {
  id: number;
  document_id: number;
  document_title: string | null;
  text: string;
  obligation_type: string;
  affected_entity_type: string;
  deadline: string | null;
  frequency: string | null;
  severity: string;
  status: string;
  created_at: string;
}

export interface RegulatoryChangeResponse {
  id: number;
  document_id: number;
  document_title: string | null;
  previous_document_id: number | null;
  change_summary: string;
  new_obligations: Record<string, unknown> | null;
  removed_obligations: Record<string, unknown> | null;
  modified_obligations: Record<string, unknown> | null;
  created_at: string;
}

export interface DeadlineEntry {
  obligation_id: number;
  document_id: number;
  document_title: string;
  obligation_text: string;
  deadline: string;
  affected_entity_type: string;
  severity: string;
}

export interface SearchResponse {
  query: string;
  results: SearchResult[];
  total: number;
}

export interface SearchResult {
  document_id: number;
  document_title: string;
  chunk_text: string;
  similarity: number;
  source: string;
  module: string;
}

export interface RAGResponse {
  question: string;
  answer: string;
  sources: SearchResult[];
}

// --- Annotation types for document viewer ---

export interface AnnotationSentiment {
  id: number;
  score: number;
  confidence: number;
  sector: string | null;
  key_phrases: string[];
  model_used: string;
}

export interface AnnotationEntity {
  id: number;
  entity_name: string;
  entity_type: string;
  sector: string | null;
  context_snippet: string;
  sentiment_score: number | null;
}

export interface AnnotationRiskSignal {
  id: number;
  text: string;
  category: string;
  severity: string;
}

export interface AnnotationObligation {
  id: number;
  text: string;
  obligation_type: string;
  affected_entity_type: string;
  deadline: string | null;
  frequency: string | null;
  severity: string;
}

export interface DocumentAnnotations {
  sentiments: AnnotationSentiment[];
  entities: AnnotationEntity[];
  risk_signals: AnnotationRiskSignal[];
  obligations: AnnotationObligation[];
}
