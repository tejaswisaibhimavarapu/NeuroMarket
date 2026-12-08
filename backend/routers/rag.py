import json
from typing import Annotated, Any

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.responses import StreamingResponse

from .. import db
from ..llm import _client
from ..rag.chunker import split_text_into_chunks
from ..rag.extractor import extract_document_text
from ..rag.prompts import rag_query_prompt
from ..rag.vector_store import (
    LOCAL,
    configured_profile,
    delete_document_vectors,
    index_document_chunks,
    query_relevant_chunks,
    read_profile,
    require_compatible_profile,
    save_profile,
)
from ..rate_limit import rate_limit
from ..schemas import (
    DocumentRecord,
    DocumentUploadResponse,
    RagCitation,
    RagQueryRequest,
    RagQueryResponse,
)
from ..security import get_current_user

router = APIRouter()


@router.post(
    "/api/documents/upload",
    response_model=DocumentUploadResponse,
    dependencies=[Depends(rate_limit("write"))],
)
async def upload_document(
    file: UploadFile = File(...),
    user: Annotated[dict[str, Any], Depends(get_current_user)] = None,
) -> DocumentUploadResponse:
    if not file.filename:
        raise HTTPException(status_code=422, detail="Filename is required")

    content = await file.read()
    filename = file.filename

    # Extract & clean text
    cleaned_text = extract_document_text(filename, content)

    # Chunk text
    chunks = split_text_into_chunks(cleaned_text, chunk_size=500, chunk_overlap=60)
    if not chunks:
        raise HTTPException(status_code=422, detail="Document could not be chunked")

    file_type = filename.split(".")[-1].lower() if "." in filename else "unknown"

    with db._db_lock, db.get_connection() as connection:
        connection.execute("BEGIN IMMEDIATE")
        # Check for duplicate document for this user
        existing = connection.execute(
            "SELECT id FROM documents WHERE user_id = ? AND filename = ?",
            (user["id"], filename),
        ).fetchone()
        if existing:
            raise HTTPException(
                status_code=409,
                detail=f"A document named '{filename}' already exists in your knowledge base. Delete it first to re-upload.",
            )

        user_id = user["id"]
        profile = read_profile(connection, user_id)
        if profile is None:
            if connection.execute("SELECT 1 FROM documents WHERE user_id = ? LIMIT 1", (user_id,)).fetchone():
                require_compatible_profile(profile)
            profile = configured_profile()
        else:
            require_compatible_profile(profile)

        cursor = connection.execute(
            """
            INSERT INTO documents (user_id, filename, file_type, file_size, chunk_count, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (user["id"], filename, file_type, len(content), len(chunks), db.utc_now()),
        )
        document_id = int(cursor.lastrowid)

        # Store chunk texts in SQLite for audit and metadata
        for chunk in chunks:
            connection.execute(
                """
                INSERT INTO document_chunks (document_id, user_id, chunk_index, content, created_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (document_id, user["id"], chunk["chunk_index"], chunk["text"], db.utc_now()),
            )

        index_document_chunks(user_id, document_id, filename, chunks, profile)
        save_profile(connection, user_id, profile)

    return DocumentUploadResponse(
        id=document_id,
        filename=filename,
        file_size=len(content),
        chunk_count=len(chunks),
        message=f"Document '{filename}' successfully ingested and indexed into knowledge base ({len(chunks)} chunks).",
    )


@router.get("/api/documents", response_model=list[DocumentRecord])
def list_documents(
    user: Annotated[dict[str, Any], Depends(get_current_user)],
) -> list[DocumentRecord]:
    with db._db_lock, db.get_connection() as connection:
        rows = connection.execute(
            "SELECT id, filename, file_type, file_size, chunk_count, created_at FROM documents WHERE user_id = ? ORDER BY id DESC",
            (user["id"],),
        ).fetchall()
        profile = read_profile(connection, user["id"])
    return [
        DocumentRecord(
            id=r["id"],
            filename=r["filename"],
            file_type=r["file_type"],
            file_size=r["file_size"],
            chunk_count=r["chunk_count"],
            created_at=r["created_at"],
            embedding_backend=profile.backend if profile else "legacy",
        )
        for r in rows
    ]


@router.post("/api/documents/reindex-local", dependencies=[Depends(rate_limit("write"))])
def reindex_documents_locally(
    user: Annotated[dict[str, Any], Depends(get_current_user)],
) -> dict[str, int]:
    user_id = user["id"]
    with db._db_lock, db.get_connection() as connection:
        connection.execute("BEGIN IMMEDIATE")
        documents = connection.execute(
            "SELECT id, filename, chunk_count FROM documents WHERE user_id = ?", (user_id,)
        ).fetchall()
        if not documents:
            raise HTTPException(404, "No documents to reindex.")
        for document in documents:
            chunks = connection.execute(
                """SELECT chunk_index, content AS text FROM document_chunks
                   WHERE user_id = ? AND document_id = ? ORDER BY chunk_index""",
                (user_id, document["id"]),
            ).fetchall()
            if len(chunks) != document["chunk_count"] or not chunks:
                raise HTTPException(409, "Stored document chunks are incomplete. Re-upload the affected document.")
            index_document_chunks(user_id, document["id"], document["filename"], chunks, LOCAL)
        save_profile(connection, user_id, LOCAL)
    return {"documents_reindexed": len(documents)}


@router.delete("/api/documents/{document_id}", dependencies=[Depends(rate_limit("write"))])
def delete_document(
    document_id: int,
    user: Annotated[dict[str, Any], Depends(get_current_user)],
) -> dict[str, str]:
    with db._db_lock, db.get_connection() as connection:
        cursor = connection.execute(
            "DELETE FROM documents WHERE id = ? AND user_id = ?",
            (document_id, user["id"]),
        )
        deleted = cursor.rowcount > 0

    if not deleted:
        raise HTTPException(status_code=404, detail="Document not found")

    # Clean up vectors from ChromaDB
    delete_document_vectors(user["id"], document_id)
    return {"message": "Document and associated vector embeddings successfully deleted"}


@router.post(
    "/api/rag/query",
    response_model=RagQueryResponse,
    dependencies=[Depends(rate_limit("ai"))],
)
def rag_query(
    req: RagQueryRequest,
    user: Annotated[dict[str, Any], Depends(get_current_user)],
) -> RagQueryResponse:
    relevant_chunks = query_relevant_chunks(user["id"], req.query, top_k=req.top_k)
    client = _client()
    if client is None:
        answer_text = "See the retrieved excerpts below." if relevant_chunks else "No document excerpts found."
    else:
        try:
            answer_text = generate_document_answer(client, req.query, relevant_chunks)
        except Exception as exc:
            raise HTTPException(502, "Gemini could not generate a document answer.") from exc

    citations = [
        RagCitation(
            document_name=chunk["filename"],
            chunk_index=chunk["chunk_index"],
            snippet=chunk["text"][:160] + "..." if len(chunk["text"]) > 160 else chunk["text"],
            relevance_score=chunk.get("relevance_score", 1.0),
        )
        for chunk in relevant_chunks
    ]

    return RagQueryResponse(
        query=req.query,
        answer=answer_text,
        citations=citations,
        grounded=len(relevant_chunks) > 0,
        sources_count=len(relevant_chunks),
        answer_source="gemini" if client is not None else "retrieval",
    )


@router.post(
    "/api/rag/query/stream",
    dependencies=[Depends(rate_limit("ai"))],
)
def rag_query_stream(
    req: RagQueryRequest,
    user: Annotated[dict[str, Any], Depends(get_current_user)],
) -> StreamingResponse:
    relevant_chunks = query_relevant_chunks(user["id"], req.query, top_k=req.top_k)
    client = _client()

    def stream_rag():
        yield "event: status\ndata: {\"message\": \"Searching knowledge base for relevant document context...\"}\n\n"
        citations = [
            {
                "document_name": chunk["filename"],
                "chunk_index": chunk["chunk_index"],
                "snippet": chunk["text"][:160] + "...",
                "relevance_score": chunk.get("relevance_score", 1.0),
            }
            for chunk in relevant_chunks
        ]
        yield f"event: citations\ndata: {json.dumps(citations)}\n\n"

        if client is None:
            answer = "See the retrieved excerpts below." if relevant_chunks else "No document excerpts found."
            yield f"event: answer\ndata: {json.dumps({'answer': answer, 'source': 'retrieval'})}\n\n"
            yield "event: complete\ndata: {\"done\": true}\n\n"
            return
        try:
            answer = generate_document_answer(client, req.query, relevant_chunks)
            yield f"event: answer\ndata: {json.dumps({'answer': answer, 'source': 'gemini'})}\n\n"
            yield "event: complete\ndata: {\"done\": true}\n\n"
        except Exception:
            yield "event: error\ndata: {\"error\": \"Gemini could not generate a document answer.\"}\n\n"


def generate_document_answer(client, query: str, relevant_chunks: list[dict[str, Any]]) -> str:
    prompt = rag_query_prompt(query, relevant_chunks)
    if callable(getattr(getattr(client, "models", None), "generate_content", None)):
        response = client.models.generate_content(
            model=getattr(client, "model_name", "gemini-2.5-flash"), contents=prompt,
        )
    else:
        response = client.generate_content(prompt)
    return response.text or ""
