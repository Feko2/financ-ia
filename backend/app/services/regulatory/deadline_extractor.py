"""Rule-based deadline and frequency extraction from regulatory text.

Complements LLM extraction by catching patterns the model might miss.
"""

import re

DEADLINE_PATTERNS = [
    (r"dentro de (\d+)\s*(días?|horas?|meses?)", "within {0} {1}"),
    (r"en un plazo de (\d+)\s*(días?|horas?|meses?)", "within {0} {1}"),
    (r"a más tardar el (\d{1,2}) de (\w+)", "by {0} de {1}"),
    (r"antes del (\d{1,2}) de (\w+)", "before {0} de {1}"),
    (r"(\d{1,2}) de (\w+) de cada año", "{0} de {1} annually"),
    (r"dentro de los (\d+) días (hábiles|naturales)", "within {0} {1} days"),
    (r"plazo máximo de (\d+)\s*(días?|horas?|meses?)", "max {0} {1}"),
]

FREQUENCY_PATTERNS = [
    (r"\b(mensual(?:mente)?)\b", "monthly"),
    (r"\b(trimestral(?:mente)?)\b", "quarterly"),
    (r"\b(semestral(?:mente)?)\b", "semi-annually"),
    (r"\b(anual(?:mente)?)\b", "annually"),
    (r"\b(diaria(?:mente)?)\b", "daily"),
    (r"\b(semanal(?:mente)?)\b", "weekly"),
    (r"\bcada (\d+) (días?|meses?|semanas?)\b", "every {0} {1}"),
    (r"\bpor evento\b", "event-based"),
    (r"\bcuando ocurra\b", "event-based"),
]


def extract_deadlines_from_text(text: str) -> list[str]:
    """Extract deadline mentions from regulatory text using regex patterns."""
    deadlines = []
    text_lower = text.lower()

    for pattern, template in DEADLINE_PATTERNS:
        for match in re.finditer(pattern, text_lower):
            groups = match.groups()
            try:
                deadline = template.format(*groups)
                deadlines.append(deadline)
            except (IndexError, KeyError):
                deadlines.append(match.group(0))

    return deadlines


def extract_frequencies_from_text(text: str) -> list[str]:
    """Extract reporting frequency mentions from regulatory text."""
    frequencies = []
    text_lower = text.lower()

    for pattern, result in FREQUENCY_PATTERNS:
        for match in re.finditer(pattern, text_lower):
            if "{" in result:
                groups = match.groups()
                try:
                    frequencies.append(result.format(*groups))
                except (IndexError, KeyError):
                    frequencies.append(match.group(0))
            else:
                frequencies.append(result)

    return list(set(frequencies))
