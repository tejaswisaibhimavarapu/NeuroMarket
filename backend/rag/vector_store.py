import hashlib
import logging
import math
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import chromadb
from fastapi import HTTPException

from .. import config, db
from ..llm import _client

logger = logging.getLogger("neuromarket.rag")

_CHROMA_CLIENT: Any = None
_COLLECTION_NAME = "neuromarket_knowledge_base"


def _deterministic_local_embedding(text: str, dim: int = 128) -> list[float]:
    """Versioned local embedding function for offline retrieval.

    Hashes word tokens and n-grams into a fixed-size normalized float vector.
    """
    vec = [0.0] * dim
    words = text.lower().split()
    if not words:
        return vec
    for word in words:
        h = int(hashlib.sha256(word.encode("utf-8")).hexdigest(), 16)
        idx = h % dim
        sign = 1.0 if ((h >> 8) & 1) else -1.0
        vec[idx] += sign

    # Also incorporate bigrams for contextual similarity
    for i in range(len(words) - 1):
        bigram = f"{words[i]}_{words[i+1]}"
        h = int(hashlib.sha256(bigram.encode("utf-8")).hexdigest(), 16)
        idx = h % dim
        sign = 1.0 if ((h >> 8) & 1) else -1.0
        vec[idx] += 0.5 * sign

    norm = math.sqrt(sum(x * x for x in vec))
    if norm > 0:
        vec = [round(x / norm, 6) for x in vec]
    return vec


def get_chroma_client() -> chromadb.ClientAPI:
    global _CHROMA_CLIENT
    if _CHROMA_CLIENT is None:
        db_path = getattr(config, "CHROMA_DB_PATH", None) or os.getenv(
            "CHROMA_DB_PATH", str(config.BASE_DIR / "data" / "chroma_db")
        )
        Path(db_path).mkdir(parents=True, exist_ok=True)
        _CHROMA_CLIENT = chromadb.PersistentClient(path=db_path)
    return _CHROMA_CLIENT


@dataclass(frozen=True)
class EmbeddingProfile:
    backend: str
    model: str
    dimension: int

    @property
    def collection_name(self) -> str:
        return f"neuromarket_{self.backend}_{self.model}_{self.dimension}"

    @property
    def metadata(self) -> dict[str, str | int]:
        return {"backend": self.backend, "model": self.model, "dimension": self.dimension}


LOCAL = EmbeddingProfile("local", "token-hash-v1", 128)
GEMINI = EmbeddingProfile("gemini", "gemini-embedding-001", 768)
PROFILES = {profile.backend: profile for profile in (LOCAL, GEMINI)}


def read_profile(connection, user_id: int) -> EmbeddingProfile | None:
    row = connection.execute(
        "SELECT backend, model, dimension FROM document_indexes WHERE user_id = ?", (user_id,)
    ).fetchone()
    return EmbeddingProfile(*row) if row else None


def save_profile(connection, user_id: int, profile: EmbeddingProfile) -> None:
    connection.execute(
        """INSERT INTO document_indexes (user_id, backend, model, dimension)
           VALUES (?, ?, ?, ?)
           ON CONFLICT(user_id) DO UPDATE SET
               backend = excluded.backend, model = excluded.model, dimension = excluded.dimension""",
        (user_id, profile.backend, profile.model, profile.dimension),
    )


def configured_profile() -> EmbeddingProfile:
    profile = PROFILES.get(config.RAG_EMBEDDING_BACKEND)
    if profile is None:
        raise HTTPException(503, "Set RAG_EMBEDDING_BACKEND to local or gemini.")
    return profile


def require_compatible_profile(profile: EmbeddingProfile | None) -> EmbeddingProfile:
    if profile is None:
        raise HTTPException(409, "This legacy library has no recorded embedding configuration. Rebuild its index locally.")
    if profile != PROFILES.get(profile.backend):
        raise HTTPException(409, "This library uses an unsupported embedding configuration. Rebuild its index locally.")
    return profile


def find_collection(name: str):
    client = get_chroma_client()
    names = [item if isinstance(item, str) else item.name for item in client.list_collections()]
    return client.get_collection(name, embedding_function=None) if name in names else None


def get_collection(profile: EmbeddingProfile, *, create: bool = False):
    collection = find_collection(profile.collection_name)
    if collection is None and create:
        collection = get_chroma_client().get_or_create_collection(
            name=profile.collection_name, embedding_function=None,
            metadata={"hnsw:space": "cosine", **profile.metadata},
        )
    if collection is None or any(
        (collection.metadata or {}).get(key) != value for key, value in profile.metadata.items()
    ):
        raise HTTPException(409, "The document index is missing or incompatible. Rebuild it locally.")
    return collection


def embed_texts(texts: list[str], profile: EmbeddingProfile) -> list[list[float]]:
    require_compatible_profile(profile)
    if profile == LOCAL:
        return [_deterministic_local_embedding(text, profile.dimension) for text in texts]

    client = _client()
    if not callable(getattr(getattr(client, "models", None), "embed_content", None)):
        raise HTTPException(503, "This library requires Gemini embeddings. Configure Gemini or rebuild its index locally.")
    try:
        vectors = []
        for text in texts:
            response = client.models.embed_content(
                model=profile.model, contents=text,
                config={"output_dimensionality": profile.dimension},
            )
            values = response.embeddings[0].values
            if len(values) != profile.dimension or not all(math.isfinite(value) for value in values):
                raise ValueError("Unexpected embedding dimension or values")
            vectors.append(values)
        return vectors
    except Exception as exc:
        raise HTTPException(
            503, "Gemini embeddings are unavailable. Retry when Gemini is available or rebuild the library locally."
        ) from exc


def index_document_chunks(
    user_id: int,
    document_id: int,
    filename: str,
    chunks: list[dict[str, Any]],
    profile: EmbeddingProfile,
) -> int:
    if not chunks:
        return 0

    ids = [f"u{user_id}_d{document_id}_c{chunk['chunk_index']}" for chunk in chunks]
    documents = [chunk["text"] for chunk in chunks]
    metadatas = [
        {
            "user_id": user_id,
            "document_id": document_id,
            "filename": filename,
            "chunk_index": chunk["chunk_index"],
        }
        for chunk in chunks
    ]
    embeddings = embed_texts(documents, profile)
    get_collection(profile, create=True).upsert(
        ids=ids,
        documents=documents,
        embeddings=embeddings,
        metadatas=metadatas,
    )
    return len(chunks)


def query_relevant_chunks(
    user_id: int,
    query_text: str,
    top_k: int = 4,
) -> list[dict[str, Any]]:
    with db._db_lock, db.get_connection() as connection:
        document_ids = [
            row["id"] for row in connection.execute(
                "SELECT id FROM documents WHERE user_id = ?", (user_id,)
            )
        ]
        if not document_ids:
            return []
        profile = require_compatible_profile(read_profile(connection, user_id))
        query_embedding = embed_texts([query_text], profile)[0]
        collection = get_collection(profile)
        results = collection.query(
            query_embeddings=[query_embedding],
            n_results=top_k,
            where={"$and": [
                {"user_id": {"$eq": user_id}},
                {"document_id": {"$in": document_ids}},
            ]},
        )


    matched_chunks: list[dict[str, Any]] = []
    if results and results["documents"] and results["documents"][0]:
        docs = results["documents"][0]
        metas = results["metadatas"][0] if results.get("metadatas") else []
        distances = results["distances"][0] if results.get("distances") else []

        for i, text in enumerate(docs):
            meta = metas[i] if i < len(metas) else {}
            dist = distances[i] if i < len(distances) else 0.5
            # Convert cosine distance to relevance score (1 - dist)
            relevance = round(max(0.0, 1.0 - float(dist)), 3)
            matched_chunks.append(
                {
                    "text": text,
                    "filename": meta.get("filename", "unknown"),
                    "document_id": meta.get("document_id"),
                    "chunk_index": meta.get("chunk_index", 0),
                    "relevance_score": relevance,
                }
            )

    return matched_chunks


def delete_document_vectors(user_id: int, document_id: int) -> None:
    names = [_COLLECTION_NAME, *(profile.collection_name for profile in PROFILES.values())]
    for name in names:
        try:
            collection = find_collection(name)
            if collection is not None:
                collection.delete(
                    where={"$and": [
                        {"user_id": {"$eq": user_id}},
                        {"document_id": {"$eq": document_id}},
                    ]},
                )
        except Exception:
            logger.exception("Vector deletion failed for document %s in %s", document_id, name)
