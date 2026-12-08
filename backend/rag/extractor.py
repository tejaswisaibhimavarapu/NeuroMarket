import io
import re
from typing import BinaryIO

from fastapi import HTTPException
import pypdf
import docx

MAX_FILE_BYTES = 5 * 1024 * 1024  # 5 MB
SUPPORTED_EXTENSIONS = {".pdf", ".docx", ".txt"}


def clean_text(raw_text: str) -> str:
    # Remove null bytes and non-printable control characters (keep \n, \t, \r)
    text = re.sub(r"[\x00-\x08\x0B\x0C\x0E-\x1F\x7F]", "", raw_text)
    # Collapse multiple inline spaces and tabs
    text = re.sub(r"[ \t]+", " ", text)
    # Collapse multiple blank lines
    text = re.sub(r"\n\s*\n", "\n\n", text)
    return text.strip()


def extract_text_from_pdf(stream: BinaryIO) -> str:
    try:
        reader = pypdf.PdfReader(stream)
        pages_text = []
        for i, page in enumerate(reader.pages):
            page_text = page.extract_text() or ""
            if page_text.strip():
                pages_text.append(f"[Page {i + 1}]\n{page_text}")
        return clean_text("\n\n".join(pages_text))
    except Exception as exc:
        raise HTTPException(
            status_code=422, detail=f"Failed to extract text from PDF document: {exc}"
        ) from exc


def extract_text_from_docx(stream: BinaryIO) -> str:
    try:
        doc = docx.Document(stream)
        paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
        return clean_text("\n\n".join(paragraphs))
    except Exception as exc:
        raise HTTPException(
            status_code=422, detail=f"Failed to extract text from DOCX document: {exc}"
        ) from exc


def extract_text_from_txt(stream: BinaryIO) -> str:
    try:
        content = stream.read()
        try:
            raw_text = content.decode("utf-8")
        except UnicodeDecodeError:
            raw_text = content.decode("latin-1")
        return clean_text(raw_text)
    except Exception as exc:
        raise HTTPException(
            status_code=422, detail=f"Failed to extract text from TXT document: {exc}"
        ) from exc


def extract_document_text(filename: str, content_bytes: bytes) -> str:
    if len(content_bytes) > MAX_FILE_BYTES:
        raise HTTPException(
            status_code=413,
            detail=f"File exceeds maximum allowed size of {MAX_FILE_BYTES // (1024 * 1024)} MB",
        )
    if not content_bytes:
        raise HTTPException(status_code=422, detail="Uploaded file is empty")

    lower_name = filename.lower()
    stream = io.BytesIO(content_bytes)

    if lower_name.endswith(".pdf"):
        text = extract_text_from_pdf(stream)
    elif lower_name.endswith(".docx"):
        text = extract_text_from_docx(stream)
    elif lower_name.endswith(".txt"):
        text = extract_text_from_txt(stream)
    else:
        raise HTTPException(
            status_code=422,
            detail=f"Unsupported file format '{filename}'. Supported formats are: PDF, DOCX, TXT.",
        )

    if not text or len(text.strip()) < 10:
        raise HTTPException(
            status_code=422,
            detail="Document contained no readable text or insufficient content (minimum 10 characters required)",
        )

    return text
