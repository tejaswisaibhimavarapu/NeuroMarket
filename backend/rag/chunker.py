from typing import TypedDict


class Chunk(TypedDict):
    chunk_index: int
    text: str


def split_text_into_chunks(
    text: str,
    chunk_size: int = 500,
    chunk_overlap: int = 60,
) -> list[Chunk]:
    if not text:
        return []

    # If document is smaller than chunk size, return single chunk
    if len(text) <= chunk_size:
        return [{"chunk_index": 0, "text": text.strip()}]

    chunks: list[Chunk] = []
    start = 0
    chunk_index = 0
    text_length = len(text)

    while start < text_length:
        end = min(start + chunk_size, text_length)

        # Try to break at paragraph or sentence boundary if not at the very end
        if end < text_length:
            paragraph_break = text.rfind("\n\n", start, end)
            if paragraph_break != -1 and paragraph_break > start + (chunk_size // 2):
                end = paragraph_break + 2
            else:
                sentence_break = text.rfind(". ", start, end)
                if sentence_break != -1 and sentence_break > start + (chunk_size // 2):
                    end = sentence_break + 2

        chunk_content = text[start:end].strip()
        if chunk_content:
            chunks.append({"chunk_index": chunk_index, "text": chunk_content})
            chunk_index += 1

        if end >= text_length:
            break

        start = max(start + 1, end - chunk_overlap)

    return chunks
