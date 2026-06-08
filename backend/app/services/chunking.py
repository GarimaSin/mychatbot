from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass(slots=True)
class TextChunk:
    index: int
    content: str
    token_count: int


def estimate_tokens(text: str) -> int:
    # Approximation that works well enough for chunk sizing without adding a tokenizer dependency.
    return max(1, int(len(text.split()) * 1.33))


def normalize_text(text: str) -> str:
    text = text.replace("\x00", " ")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def split_sentences(text: str) -> list[str]:
    text = normalize_text(text)
    if not text:
        return []
    # Keep paragraphs somewhat intact, then split by sentence boundaries.
    parts = re.split(r"(?<=[.!?])\s+|\n{2,}", text)
    return [part.strip() for part in parts if part.strip()]


def chunk_text(text: str, chunk_size: int = 900, overlap: int = 150) -> list[TextChunk]:
    if overlap >= chunk_size:
        raise ValueError("chunk_overlap must be smaller than chunk_size")

    sentences = split_sentences(text)
    chunks: list[TextChunk] = []
    current: list[str] = []
    current_tokens = 0

    for sentence in sentences:
        sentence_tokens = estimate_tokens(sentence)

        if sentence_tokens > chunk_size:
            words = sentence.split()
            step = max(1, int(chunk_size / 1.33))
            for start in range(0, len(words), step):
                segment = " ".join(words[start : start + step])
                if segment:
                    chunks.append(TextChunk(len(chunks), segment, estimate_tokens(segment)))
            continue

        if current and current_tokens + sentence_tokens > chunk_size:
            content = " ".join(current).strip()
            chunks.append(TextChunk(len(chunks), content, estimate_tokens(content)))

            # Build overlap from the end of the previous chunk.
            overlap_sentences: list[str] = []
            overlap_tokens = 0
            for previous in reversed(current):
                previous_tokens = estimate_tokens(previous)
                if overlap_tokens + previous_tokens > overlap:
                    break
                overlap_sentences.insert(0, previous)
                overlap_tokens += previous_tokens
            current = overlap_sentences
            current_tokens = overlap_tokens

        current.append(sentence)
        current_tokens += sentence_tokens

    if current:
        content = " ".join(current).strip()
        chunks.append(TextChunk(len(chunks), content, estimate_tokens(content)))

    return chunks
