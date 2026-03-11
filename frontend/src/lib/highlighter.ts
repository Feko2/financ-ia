import type {
  DocumentAnnotations,
  AnnotationSentiment,
  AnnotationEntity,
  AnnotationRiskSignal,
  AnnotationObligation,
} from "./api";

export type AnnotationType = "sentiment" | "entity" | "risk" | "obligation";

export interface HighlightRange {
  start: number;
  end: number;
  type: AnnotationType;
  annotationId: number;
}

export interface TextSegment {
  text: string;
  highlights: { type: AnnotationType; annotationId: number }[];
}

const TYPE_CONFIG: Record<
  AnnotationType,
  { bg: string; border: string; label: string }
> = {
  sentiment: {
    bg: "bg-blue-500/20",
    border: "border-b-2 border-blue-500",
    label: "Sentiment",
  },
  entity: {
    bg: "bg-purple-500/20",
    border: "border-b-2 border-purple-500",
    label: "Entity",
  },
  risk: {
    bg: "bg-amber-500/20",
    border: "border-b-2 border-amber-500",
    label: "Risk Signal",
  },
  obligation: {
    bg: "bg-emerald-500/20",
    border: "border-b-2 border-emerald-500",
    label: "Obligation",
  },
};

export function getTypeConfig(type: AnnotationType) {
  return TYPE_CONFIG[type];
}

/**
 * Given raw text and all annotations, produce an ordered list of TextSegments
 * where each segment either has zero highlights (plain text) or one-or-more
 * overlapping highlights.
 */
export function buildSegments(
  rawText: string,
  annotations: DocumentAnnotations,
  activeTypes: Set<AnnotationType>
): TextSegment[] {
  const ranges: HighlightRange[] = [];

  if (activeTypes.has("sentiment")) {
    for (const s of annotations.sentiments) {
      for (const phrase of s.key_phrases) {
        findAllOccurrences(rawText, phrase).forEach(([start, end]) => {
          ranges.push({ start, end, type: "sentiment", annotationId: s.id });
        });
      }
    }
  }

  if (activeTypes.has("entity")) {
    for (const e of annotations.entities) {
      findAllOccurrences(rawText, e.context_snippet).forEach(([start, end]) => {
        ranges.push({ start, end, type: "entity", annotationId: e.id });
      });
    }
  }

  if (activeTypes.has("risk")) {
    for (const r of annotations.risk_signals) {
      findAllOccurrences(rawText, r.text).forEach(([start, end]) => {
        ranges.push({ start, end, type: "risk", annotationId: r.id });
      });
    }
  }

  if (activeTypes.has("obligation")) {
    for (const o of annotations.obligations) {
      findAllOccurrences(rawText, o.text).forEach(([start, end]) => {
        ranges.push({ start, end, type: "obligation", annotationId: o.id });
      });
    }
  }

  if (ranges.length === 0) {
    return [{ text: rawText, highlights: [] }];
  }

  return splitIntoSegments(rawText, ranges);
}

/**
 * Case-insensitive search that returns all [start, end) positions of `needle`
 * within `haystack`. Skips very short needles to avoid false positives.
 */
function findAllOccurrences(
  haystack: string,
  needle: string
): [number, number][] {
  if (!needle || needle.length < 4) return [];

  const results: [number, number][] = [];
  const lowerHay = haystack.toLowerCase();
  const lowerNeedle = needle.toLowerCase().trim();
  if (!lowerNeedle) return [];

  let pos = 0;
  while (pos < lowerHay.length) {
    const idx = lowerHay.indexOf(lowerNeedle, pos);
    if (idx === -1) break;
    results.push([idx, idx + lowerNeedle.length]);
    pos = idx + 1;
  }
  return results;
}

/**
 * Converts an unsorted list of potentially-overlapping ranges into a flat list
 * of non-overlapping TextSegments, each tagged with all annotations that cover it.
 */
function splitIntoSegments(
  rawText: string,
  ranges: HighlightRange[]
): TextSegment[] {
  // Collect all boundary points
  const points = new Set<number>();
  points.add(0);
  points.add(rawText.length);
  for (const r of ranges) {
    points.add(r.start);
    points.add(r.end);
  }
  const sorted = Array.from(points).sort((a, b) => a - b);

  const segments: TextSegment[] = [];
  for (let i = 0; i < sorted.length - 1; i++) {
    const start = sorted[i];
    const end = sorted[i + 1];
    if (start === end) continue;

    const text = rawText.slice(start, end);
    const highlights: { type: AnnotationType; annotationId: number }[] = [];

    for (const r of ranges) {
      if (r.start <= start && r.end >= end) {
        if (!highlights.some((h) => h.type === r.type && h.annotationId === r.annotationId)) {
          highlights.push({ type: r.type, annotationId: r.annotationId });
        }
      }
    }

    segments.push({ text, highlights });
  }

  return segments;
}
