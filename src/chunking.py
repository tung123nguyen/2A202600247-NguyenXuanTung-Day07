from __future__ import annotations

import math
import re


class FixedSizeChunker:
    """
    Split text into fixed-size chunks with optional overlap.

    Rules:
        - Each chunk is at most chunk_size characters long.
        - Consecutive chunks share overlap characters.
        - The last chunk contains whatever remains.
        - If text is shorter than chunk_size, return [text].
    """

    def __init__(self, chunk_size: int = 500, overlap: int = 50) -> None:
        self.chunk_size = chunk_size
        self.overlap = overlap

    def chunk(self, text: str) -> list[str]:
        if not text:
            return []
        if len(text) <= self.chunk_size:
            return [text]

        step = self.chunk_size - self.overlap
        chunks: list[str] = []
        for start in range(0, len(text), step):
            chunk = text[start : start + self.chunk_size]
            chunks.append(chunk)
            if start + self.chunk_size >= len(text):
                break
        return chunks


class SentenceChunker:
    """
    Split text into chunks of at most max_sentences_per_chunk sentences.

    Sentence detection: split on ". ", "! ", "? " or ".\n".
    Strip extra whitespace from each chunk.
    """

    def __init__(self, max_sentences_per_chunk: int = 3) -> None:
        self.max_sentences_per_chunk = max(1, max_sentences_per_chunk)

    def chunk(self, text: str) -> list[str]:
        if not text:
            return []

        text = text.strip()
        sentences = [sentence.strip() for sentence in re.split(r'(?<=[.!?])\s+|(?<=\.)\n+', text) if sentence.strip()]
        if not sentences:
            return [text]

        chunks: list[str] = []
        current_chunk: list[str] = []
        for sentence in sentences:
            current_chunk.append(sentence)
            if len(current_chunk) >= self.max_sentences_per_chunk:
                chunks.append(" ".join(current_chunk))
                current_chunk = []

        if current_chunk:
            chunks.append(" ".join(current_chunk))

        return chunks


class RecursiveChunker:
    """
    Recursively split text using separators in priority order.

    Default separator priority:
        ["\n\n", "\n", ". ", " ", ""]
    """

    DEFAULT_SEPARATORS = ["\n\n", "\n", ". ", " ", ""]

    def __init__(self, separators: list[str] | None = None, chunk_size: int = 500) -> None:
        self.separators = self.DEFAULT_SEPARATORS if separators is None else list(separators)
        self.chunk_size = chunk_size

    def chunk(self, text: str) -> list[str]:
        if not text:
            return []
        return self._split(text, self.separators)

    def _split(self, current_text: str, remaining_separators: list[str]) -> list[str]:
        if not current_text:
            return []
        if len(current_text) <= self.chunk_size:
            return [current_text]
        if not remaining_separators:
            return [current_text[i : i + self.chunk_size] for i in range(0, len(current_text), self.chunk_size)]

        separator = remaining_separators[0]
        if separator == "":
            return [current_text[i : i + self.chunk_size] for i in range(0, len(current_text), self.chunk_size)]

        parts = current_text.split(separator)
        if len(parts) == 1:
            return self._split(current_text, remaining_separators[1:])

        chunks: list[str] = []
        buffer = ""
        for part in parts:
            if buffer:
                candidate = separator.join([buffer, part])
            else:
                candidate = part

            if len(candidate) <= self.chunk_size:
                buffer = candidate
            else:
                if buffer:
                    chunks.append(buffer)
                if len(part) <= self.chunk_size:
                    buffer = part
                else:
                    chunks.extend(self._split(part, remaining_separators[1:]))
                    buffer = ""

        if buffer:
            chunks.append(buffer)

        return chunks


def _dot(a: list[float], b: list[float]) -> float:
    return sum(x * y for x, y in zip(a, b))


def compute_similarity(vec_a: list[float], vec_b: list[float]) -> float:
    """
    Compute cosine similarity between two vectors.

    cosine_similarity = dot(a, b) / (||a|| * ||b||)

    Returns 0.0 if either vector has zero magnitude.
    """
    dot_product = sum(a * b for a, b in zip(vec_a, vec_b))
    magnitude_a = math.sqrt(sum(a * a for a in vec_a))
    magnitude_b = math.sqrt(sum(b * b for b in vec_b))
    if magnitude_a == 0.0 or magnitude_b == 0.0:
        return 0.0
    return dot_product / (magnitude_a * magnitude_b)


class ChunkingStrategyComparator:
    """Run all built-in chunking strategies and compare their results."""

    def compare(self, text: str, chunk_size: int = 200) -> dict:
        fixed_chunks = FixedSizeChunker(chunk_size=chunk_size).chunk(text)
        sentence_chunks = SentenceChunker(max_sentences_per_chunk=max(1, chunk_size // 100)).chunk(text)
        recursive_chunks = RecursiveChunker(chunk_size=chunk_size).chunk(text)

        def stats(chunks: list[str]) -> dict:
            count = len(chunks)
            avg_length = sum(len(chunk) for chunk in chunks) / count if count else 0.0
            return {
                "count": count,
                "avg_length": avg_length,
                "chunks": chunks,
            }

        return {
            "fixed_size": stats(fixed_chunks),
            "by_sentences": stats(sentence_chunks),
            "recursive": stats(recursive_chunks),
        }


class CustomChunker:
    """A custom chunking strategy for documentation-style content.

    Design rationale: many lab documents are Markdown or structured text.
    Chunking by headers and paragraphs keeps sections coherent and makes
    retrieved chunks easier to ground against query intent.
    """

    HEADER_PATTERN = re.compile(r"^(#{1,6}\s+.+)$", re.MULTILINE)

    def __init__(self, max_chunk_size: int = 400) -> None:
        self.max_chunk_size = max_chunk_size

    def chunk(self, text: str) -> list[str]:
        if not text:
            return []

        text = text.strip()
        if len(text) <= self.max_chunk_size:
            return [text]

        sections = self._split_by_header(text)
        chunks: list[str] = []

        for section in sections:
            if len(section) <= self.max_chunk_size:
                chunks.append(section.strip())
                continue

            paragraphs = [paragraph.strip() for paragraph in section.split("\n\n") if paragraph.strip()]
            buffer = ""
            for paragraph in paragraphs:
                if not buffer:
                    candidate = paragraph
                else:
                    candidate = f"{buffer}\n\n{paragraph}"

                if len(candidate) <= self.max_chunk_size:
                    buffer = candidate
                else:
                    if buffer:
                        chunks.append(buffer.strip())
                    if len(paragraph) <= self.max_chunk_size:
                        buffer = paragraph
                    else:
                        chunks.extend(self._split_long_paragraph(paragraph))
                        buffer = ""

            if buffer:
                chunks.append(buffer.strip())

        return [chunk for chunk in chunks if chunk]

    def _split_by_header(self, text: str) -> list[str]:
        matches = list(self.HEADER_PATTERN.finditer(text))
        if not matches:
            return [text]

        sections: list[str] = []
        for index, match in enumerate(matches):
            start = match.start()
            end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
            sections.append(text[start:end].strip())

        return sections

    def _split_long_paragraph(self, paragraph: str) -> list[str]:
        if len(paragraph) <= self.max_chunk_size:
            return [paragraph]

        sentences = [sentence.strip() for sentence in re.split(r'(?<=[.!?])\s+|(?<=\.)\n+', paragraph) if sentence.strip()]
        if not sentences:
            return [paragraph[: self.max_chunk_size], paragraph[self.max_chunk_size :]]

        chunks: list[str] = []
        buffer = ""
        for sentence in sentences:
            if not buffer:
                candidate = sentence
            else:
                candidate = f"{buffer} {sentence}"

            if len(candidate) <= self.max_chunk_size:
                buffer = candidate
            else:
                if buffer:
                    chunks.append(buffer.strip())
                buffer = sentence

        if buffer:
            chunks.append(buffer.strip())

        return chunks


class CustomChunker2:
    """Alternative documentation chunker preserving headers and lists."""

    HEADER_PATTERN = re.compile(r"^(#{1,6}\s+.+)$", re.MULTILINE)
    LIST_PATTERN = re.compile(r"^(\s*[-*+]\s+|\s*\d+\.\s+)", re.MULTILINE)

    def __init__(self, max_chunk_size: int = 400) -> None:
        self.max_chunk_size = max_chunk_size

    def chunk(self, text: str) -> list[str]:
        if not text:
            return []

        text = text.strip()
        if len(text) <= self.max_chunk_size:
            return [text]

        sections = self._split_by_header(text)
        chunks: list[str] = []

        for section in sections:
            if len(section) <= self.max_chunk_size:
                chunks.append(section)
                continue

            blocks = [block.strip() for block in section.split("\n\n") if block.strip()]
            buffer = ""
            for block in blocks:
                candidate = block if not buffer else f"{buffer}\n\n{block}"
                if len(candidate) <= self.max_chunk_size:
                    buffer = candidate
                    continue

                if buffer:
                    chunks.append(buffer)
                buffer = ""

                if len(block) <= self.max_chunk_size:
                    buffer = block
                elif self.LIST_PATTERN.search(block):
                    chunks.extend(self._split_list_block(block))
                else:
                    chunks.extend(self._split_long_paragraph(block))

            if buffer:
                chunks.append(buffer)

        return [chunk.strip() for chunk in chunks if chunk.strip()]

    def _split_by_header(self, text: str) -> list[str]:
        matches = list(self.HEADER_PATTERN.finditer(text))
        if not matches:
            return [text]

        sections: list[str] = []
        for index, match in enumerate(matches):
            start = match.start()
            end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
            sections.append(text[start:end].strip())

        return sections

    def _split_list_block(self, block: str) -> list[str]:
        lines = [line for line in block.splitlines() if line.strip()]
        chunks: list[str] = []
        buffer = ""
        for line in lines:
            candidate = line if not buffer else f"{buffer}\n{line}"
            if len(candidate) <= self.max_chunk_size:
                buffer = candidate
            else:
                if buffer:
                    chunks.append(buffer)
                buffer = line if len(line) <= self.max_chunk_size else line[: self.max_chunk_size]

        if buffer:
            chunks.append(buffer)
        return chunks

    def _split_long_paragraph(self, paragraph: str) -> list[str]:
        if len(paragraph) <= self.max_chunk_size:
            return [paragraph]

        sentences = [sentence.strip() for sentence in re.split(r'(?<=[.!?])\s+|(?<=\.)\n+', paragraph) if sentence.strip()]
        if not sentences:
            return [paragraph[i : i + self.max_chunk_size] for i in range(0, len(paragraph), self.max_chunk_size)]

        chunks: list[str] = []
        buffer = ""
        for sentence in sentences:
            candidate = sentence if not buffer else f"{buffer} {sentence}"
            if len(candidate) <= self.max_chunk_size:
                buffer = candidate
            else:
                if buffer:
                    chunks.append(buffer)
                buffer = sentence

        if buffer:
            chunks.append(buffer)
        return chunks
