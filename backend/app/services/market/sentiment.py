"""Loughran-McDonald financial sentiment lexicon validation.

Provides a rule-based check against the industry-standard financial sentiment dictionary.
Used to validate and complement LLM-based sentiment extraction.
"""

import logging
import re
from pathlib import Path

logger = logging.getLogger(__name__)

NEGATIVE_WORDS_ES = {
    "pérdida", "pérdidas", "riesgo", "riesgos", "adverso", "adversa", "negativo", "negativa",
    "deterioro", "incumplimiento", "impago", "default", "morosidad", "ilícito", "fraude",
    "sanción", "sanciones", "multa", "multas", "litigio", "demanda", "quiebra", "insolvencia",
    "recesión", "contracción", "desaceleración", "volatilidad", "incertidumbre", "debilidad",
    "caída", "descenso", "baja", "reducción", "disminución", "déficit", "deuda", "endeudamiento",
    "inflación", "devaluación", "depreciación", "crisis", "emergencia", "amenaza",
    "vulnerabilidad", "exposición", "contingencia", "reestructura", "reestructuración",
    "problemática", "dificultad", "restricción", "prohibición", "cancelación",
}

POSITIVE_WORDS_ES = {
    "crecimiento", "ganancia", "ganancias", "utilidad", "utilidades", "rentabilidad",
    "recuperación", "mejora", "mejoría", "fortaleza", "estabilidad", "solidez",
    "inversión", "expansión", "incremento", "aumento", "alza", "superávit",
    "apreciación", "competitividad", "innovación", "eficiencia", "oportunidad",
    "beneficio", "favorable", "positivo", "positiva", "sólido", "robusto",
    "diversificación", "capitalización", "inclusión", "avance", "progreso",
}

NEGATIVE_WORDS_EN = {
    "loss", "losses", "risk", "risks", "adverse", "negative", "deterioration",
    "default", "delinquency", "fraud", "sanction", "penalty", "litigation",
    "bankruptcy", "insolvency", "recession", "contraction", "slowdown",
    "volatility", "uncertainty", "weakness", "decline", "decrease", "deficit",
    "debt", "inflation", "devaluation", "depreciation", "crisis", "threat",
    "vulnerability", "exposure", "contingency", "restructuring", "restriction",
}

POSITIVE_WORDS_EN = {
    "growth", "gain", "profit", "profitability", "recovery", "improvement",
    "strength", "stability", "investment", "expansion", "increase", "surplus",
    "appreciation", "competitiveness", "innovation", "efficiency", "opportunity",
    "benefit", "favorable", "positive", "solid", "robust", "diversification",
    "capitalization", "inclusion", "progress", "advance",
}


class LoughranMcDonaldValidator:
    """Validate LLM sentiment against Loughran-McDonald style lexicon counts."""

    def __init__(self):
        self.negative = NEGATIVE_WORDS_ES | NEGATIVE_WORDS_EN
        self.positive = POSITIVE_WORDS_ES | POSITIVE_WORDS_EN

    def compute_lexicon_score(self, text: str) -> dict:
        """Compute sentiment metrics from the financial lexicon."""
        words = re.findall(r"\b\w+\b", text.lower())
        total = len(words) if words else 1

        neg_count = sum(1 for w in words if w in self.negative)
        pos_count = sum(1 for w in words if w in self.positive)

        neg_matches = [w for w in words if w in self.negative]
        pos_matches = [w for w in words if w in self.positive]

        net_score = (pos_count - neg_count) / total
        normalized = max(-1.0, min(1.0, net_score * 50))

        return {
            "lexicon_score": normalized,
            "positive_count": pos_count,
            "negative_count": neg_count,
            "positive_ratio": pos_count / total,
            "negative_ratio": neg_count / total,
            "top_negative": list(set(neg_matches))[:10],
            "top_positive": list(set(pos_matches))[:10],
        }

    def validate_llm_sentiment(self, llm_score: float, text: str) -> dict:
        """Compare LLM sentiment with lexicon-based score and flag divergences."""
        lexicon = self.compute_lexicon_score(text)
        lexicon_score = lexicon["lexicon_score"]

        divergence = abs(llm_score - lexicon_score)
        direction_agrees = (llm_score >= 0) == (lexicon_score >= 0)

        return {
            "llm_score": llm_score,
            "lexicon_score": lexicon_score,
            "divergence": divergence,
            "direction_agrees": direction_agrees,
            "confidence_adjustment": -0.2 if divergence > 0.5 else 0.0,
            "lexicon_details": lexicon,
        }
