"""
Text chunking for RAG ingestion. The Phase 2 seed knowledge base used whole
documents as single chunks (each under 100 words, so it was fine). Real
production sources (full scholarship PDFs, full skill roadmap articles)
won't fit that assumption — this module splits longer content into
overlapping, sentence-boundary-respecting chunks before embedding, with
accurate character offsets back into the source document (needed for
"retrieved context visualization" — highlighting exactly what was matched).
"""
import re
from dataclasses import dataclass


@dataclass
class Sentence:
    text: str
    start: int
    end: int


@dataclass
class Chunk:
    text: str
    chunk_index: int
    char_start: int
    char_end: int


_SENTENCE_END = re.compile(r"[.!?](?=\s|$)")


def split_sentences_with_spans(text: str) -> list[Sentence]:
    """Splits on sentence-ending punctuation while tracking exact character
    offsets — unlike re.split (used in a naive implementation), this never
    loses position information, which accurate chunk offsets depend on."""
    sentences: list[Sentence] = []
    start = 0
    for match in _SENTENCE_END.finditer(text):
        end = match.end()
        raw = text[start:end]
        stripped_leading = len(raw) - len(raw.lstrip())
        sentence_start = start + stripped_leading
        sentence_text = text[sentence_start:end]
        if sentence_text.strip():
            sentences.append(Sentence(text=sentence_text, start=sentence_start, end=end))
        start = end
    # trailing fragment with no terminal punctuation
    if start < len(text) and text[start:].strip():
        tail = text[start:]
        stripped_leading = len(tail) - len(tail.lstrip())
        sentence_start = start + stripped_leading
        sentences.append(Sentence(text=text[sentence_start:], start=sentence_start, end=len(text)))
    return sentences


def split_sentences(text: str) -> list[str]:
    """Plain-string convenience wrapper, used where offsets aren't needed
    (e.g. the Phase 2 skill-gap heuristic's term extraction)."""
    return [s.text for s in split_sentences_with_spans(text)]


def chunk_text(text: str, max_chars: int = 600, overlap_sentences: int = 1) -> list[Chunk]:
    """Groups sentences into chunks up to `max_chars`, carrying the last
    `overlap_sentences` sentences into the next chunk so a fact split across
    a chunk boundary still has surrounding context in at least one chunk.
    Short documents (the common case in this seed knowledge base) produce
    exactly one chunk — a strict superset of Phase 2 behavior, not a change
    for existing content."""
    sentences = split_sentences_with_spans(text)
    if not sentences:
        return []

    chunks: list[Chunk] = []
    current: list[Sentence] = []
    current_len = 0

    def flush() -> None:
        if not current:
            return
        chunk_str = text[current[0].start:current[-1].end]
        chunks.append(
            Chunk(text=chunk_str, chunk_index=len(chunks), char_start=current[0].start, char_end=current[-1].end)
        )

    for i, sentence in enumerate(sentences):
        sentence_len = sentence.end - sentence.start
        if current_len + sentence_len > max_chars and current:
            flush()
            current = sentences[max(0, i - overlap_sentences):i] if overlap_sentences else []
            current_len = sum(s.end - s.start for s in current)
        current.append(sentence)
        current_len += sentence_len

    flush()
    return chunks
