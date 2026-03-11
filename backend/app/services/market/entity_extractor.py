"""Entity extraction using spaCy for Spanish NER with LLM disambiguation.

Combines spaCy's es_core_news_lg model for initial entity detection
with LLM-based disambiguation for financial entities.
"""

import logging
from functools import lru_cache

logger = logging.getLogger(__name__)

KNOWN_MEXICAN_ENTITIES = {
    "Banco de México": {"type": "institution", "aliases": ["Banxico", "BdeM"], "sector": "central_bank"},
    "CNBV": {"type": "institution", "aliases": ["Comisión Nacional Bancaria y de Valores"], "sector": "regulator"},
    "SHCP": {"type": "institution", "aliases": ["Secretaría de Hacienda"], "sector": "government"},
    "BMV": {"type": "institution", "aliases": ["Bolsa Mexicana de Valores"], "sector": "exchange"},
    "Grupo Bimbo": {"type": "company", "aliases": ["Bimbo", "BIMBO"], "sector": "consumer"},
    "FEMSA": {"type": "company", "aliases": ["Fomento Económico Mexicano"], "sector": "consumer"},
    "América Móvil": {"type": "company", "aliases": ["AMX", "America Movil"], "sector": "telecom"},
    "Grupo Financiero Banorte": {"type": "company", "aliases": ["Banorte", "GFNORTE"], "sector": "banking"},
    "CEMEX": {"type": "company", "aliases": ["Cemex"], "sector": "materials"},
    "Walmart de México": {"type": "company", "aliases": ["Walmex", "WALMEX"], "sector": "consumer"},
    "Grupo Televisa": {"type": "company", "aliases": ["Televisa", "TLEVISA"], "sector": "telecom"},
    "Arca Continental": {"type": "company", "aliases": ["ARCA", "AC"], "sector": "consumer"},
    "Grupo Alfa": {"type": "company", "aliases": ["Alfa", "ALFA"], "sector": "industrial"},
    "Gruma": {"type": "company", "aliases": ["GRUMA"], "sector": "consumer"},
    "Liverpool": {"type": "company", "aliases": ["LIVEPOL", "El Puerto de Liverpool"], "sector": "consumer"},
    "José Cuervo": {"type": "company", "aliases": ["Cuervo", "CUERVO"], "sector": "consumer"},
    "Alsea": {"type": "company", "aliases": ["ALSEA"], "sector": "consumer"},
    "Gentera": {"type": "company", "aliases": ["GENTERA"], "sector": "financial_services"},
    "BBVA México": {"type": "company", "aliases": ["BBVA", "Bancomer"], "sector": "banking"},
    "Citibanamex": {"type": "company", "aliases": ["Banamex", "Citi México"], "sector": "banking"},
    "HSBC México": {"type": "company", "aliases": ["HSBC"], "sector": "banking"},
    "Santander México": {"type": "company", "aliases": ["Santander"], "sector": "banking"},
    "Scotiabank México": {"type": "company", "aliases": ["Scotiabank"], "sector": "banking"},
    "Inbursa": {"type": "company", "aliases": ["Grupo Financiero Inbursa", "GFInbursa"], "sector": "banking"},
}


@lru_cache(maxsize=1)
def _load_spacy():
    import spacy
    return spacy.load("es_core_news_lg")


class SpaCyEntityExtractor:
    """Extract entities using spaCy NER and match against known Mexican financial entities."""

    def __init__(self):
        self.known_entities = KNOWN_MEXICAN_ENTITIES

    def extract(self, text: str) -> list[dict]:
        """Extract named entities from text using spaCy."""
        nlp = _load_spacy()
        doc = nlp(text[:100_000])

        entities = []
        seen = set()

        for ent in doc.ents:
            if ent.label_ in ("ORG", "PER", "LOC", "MISC") and ent.text not in seen:
                seen.add(ent.text)
                canonical = self._resolve_canonical(ent.text)
                known = self.known_entities.get(canonical)

                entities.append({
                    "name": ent.text,
                    "canonical_name": canonical,
                    "entity_type": known["type"] if known else self._spacy_label_to_type(ent.label_),
                    "sector": known["sector"] if known else None,
                    "start": ent.start_char,
                    "end": ent.end_char,
                    "context": text[max(0, ent.start_char - 100):ent.end_char + 100],
                })

        return entities

    def _resolve_canonical(self, name: str) -> str:
        """Try to match a name to a canonical known entity."""
        name_lower = name.lower().strip()

        for canonical, info in self.known_entities.items():
            if name_lower == canonical.lower():
                return canonical
            for alias in info.get("aliases", []):
                if name_lower == alias.lower():
                    return canonical

        return name

    def _spacy_label_to_type(self, label: str) -> str:
        return {
            "ORG": "company",
            "PER": "person",
            "LOC": "institution",
            "MISC": "company",
        }.get(label, "company")
