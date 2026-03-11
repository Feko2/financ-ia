"""Text chunking utilities for embedding generation and LLM context windows."""


def chunk_text(text: str, chunk_size: int = 1000, overlap: int = 200) -> list[str]:
    """Split text into overlapping chunks for embedding generation.

    Uses sentence-aware splitting to avoid cutting mid-sentence.
    """
    if len(text) <= chunk_size:
        return [text]

    sentences = _split_sentences(text)
    chunks = []
    current_chunk: list[str] = []
    current_length = 0

    for sentence in sentences:
        sentence_len = len(sentence)

        if current_length + sentence_len > chunk_size and current_chunk:
            chunks.append(" ".join(current_chunk))

            overlap_text = " ".join(current_chunk)
            overlap_sentences = []
            overlap_len = 0
            for s in reversed(current_chunk):
                if overlap_len + len(s) > overlap:
                    break
                overlap_sentences.insert(0, s)
                overlap_len += len(s)

            current_chunk = overlap_sentences
            current_length = overlap_len

        current_chunk.append(sentence)
        current_length += sentence_len

    if current_chunk:
        chunks.append(" ".join(current_chunk))

    return chunks


def _split_sentences(text: str) -> list[str]:
    """Basic sentence splitting that handles Spanish abbreviations."""
    import re

    abbreviations = {"art", "inc", "etc", "dr", "dra", "sr", "sra", "no", "núm", "vol", "cap", "pág"}
    text = re.sub(r"\n+", " ", text)

    raw_sentences = re.split(r"(?<=[.!?])\s+", text)

    sentences = []
    buffer = ""
    for s in raw_sentences:
        buffer = f"{buffer} {s}".strip() if buffer else s
        last_word = buffer.rstrip(".!?").split()[-1].lower() if buffer.rstrip(".!?").split() else ""
        if last_word not in abbreviations:
            sentences.append(buffer)
            buffer = ""

    if buffer:
        sentences.append(buffer)

    return [s.strip() for s in sentences if s.strip()]
