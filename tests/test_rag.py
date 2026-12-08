import io
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from backend import main
from backend.rag.chunker import split_text_into_chunks
from backend.rag.extractor import clean_text


@pytest.fixture()
def client(tmp_path, monkeypatch):
    from backend import config
    from backend.rag import vector_store

    monkeypatch.setattr(config, "RAG_EMBEDDING_BACKEND", "local")
    monkeypatch.setattr(config, "CHROMA_DB_PATH", str(tmp_path / "vectors"), raising=False)
    monkeypatch.setattr(vector_store, "_CHROMA_CLIENT", None)
    monkeypatch.setattr(main, "DB_FILE", str(tmp_path / "test.db"))
    monkeypatch.setattr(main, "SECRET_KEY", "test-secret")
    main.init_db()
    fake = SimpleNamespace(
        models=SimpleNamespace(
            generate_content=lambda **kwargs: SimpleNamespace(
                text="Grounded recommendation citing uploaded brand guidelines.",
                parsed=None,
            )
        )
    )
    monkeypatch.setattr(main, "gemini_client", fake)
    return TestClient(main.app)


def auth_header(client, username="rag_tester"):
    res = client.post("/api/signup", json={"username": username, "password": "secure-pass-123"})
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_chunker_and_text_cleaning():
    raw = "Hello   world!\x00 This is a test.\n\n\nAnother line."
    cleaned = clean_text(raw)
    assert "\x00" not in cleaned
    assert "Hello world!" in cleaned

    chunks = split_text_into_chunks("A" * 1200, chunk_size=500, chunk_overlap=50)
    assert len(chunks) >= 3
    assert all("chunk_index" in c and "text" in c for c in chunks)


def test_document_upload_txt_and_listing(client):
    headers = auth_header(client, "alice_txt")
    txt_content = b"NeuroMarket Brand Guidelines: Always use authoritative yet helpful tone. Target college students with affordable starter plans."

    upload_res = client.post(
        "/api/documents/upload",
        headers=headers,
        files={"file": ("brand_guide.txt", io.BytesIO(txt_content), "text/plain")},
    )
    assert upload_res.status_code == 200
    data = upload_res.json()
    assert data["filename"] == "brand_guide.txt"
    assert data["chunk_count"] >= 1
    doc_id = data["id"]

    # List documents
    list_res = client.get("/api/documents", headers=headers)
    assert list_res.status_code == 200
    docs = list_res.json()
    assert len(docs) == 1
    assert docs[0]["id"] == doc_id
    assert docs[0]["filename"] == "brand_guide.txt"


def test_duplicate_document_upload_rejected(client):
    headers = auth_header(client, "alice_dup")
    txt_content = b"Unique document content for marketing strategy."
    client.post(
        "/api/documents/upload",
        headers=headers,
        files={"file": ("strategy.txt", io.BytesIO(txt_content), "text/plain")},
    )
    # Duplicate upload with same name
    dup_res = client.post(
        "/api/documents/upload",
        headers=headers,
        files={"file": ("strategy.txt", io.BytesIO(txt_content), "text/plain")},
    )
    assert dup_res.status_code == 409
    assert "already exists" in dup_res.json()["detail"].lower()


def test_unsupported_file_extension_and_empty_file_rejected(client):
    headers = auth_header(client, "alice_err")
    # Unsupported extension
    res1 = client.post(
        "/api/documents/upload",
        headers=headers,
        files={"file": ("malicious.exe", io.BytesIO(b"binary content"), "application/octet-stream")},
    )
    assert res1.status_code == 422
    assert "unsupported" in res1.json()["detail"].lower()

    # Empty file
    res2 = client.post(
        "/api/documents/upload",
        headers=headers,
        files={"file": ("empty.txt", io.BytesIO(b""), "text/plain")},
    )
    assert res2.status_code == 422


def test_rag_query_with_citations_and_user_isolation(client):
    alice_headers = auth_header(client, "alice_isolated")
    bob_headers = auth_header(client, "bob_isolated")

    # Alice uploads product info
    alice_doc = b"Product Alpha: Enterprise neuro-marketing suite pricing is $499/mo for up to 50 campaigns."
    client.post(
        "/api/documents/upload",
        headers=alice_headers,
        files={"file": ("alpha_pricing.txt", io.BytesIO(alice_doc), "text/plain")},
    )

    # Bob should have 0 documents
    bob_docs = client.get("/api/documents", headers=bob_headers).json()
    assert len(bob_docs) == 0

    # Alice queries RAG
    alice_query = client.post(
        "/api/rag/query",
        headers=alice_headers,
        json={"query": "What is the enterprise pricing for Product Alpha?"},
    )
    assert alice_query.status_code == 200
    res = alice_query.json()
    assert res["grounded"] is True
    assert len(res["citations"]) > 0
    assert res["citations"][0]["document_name"] == "alpha_pricing.txt"

    # Bob queries RAG - should NOT see Alice's citations!
    bob_query = client.post(
        "/api/rag/query",
        headers=bob_headers,
        json={"query": "What is the enterprise pricing for Product Alpha?"},
    )
    assert bob_query.status_code == 200
    bob_res = bob_query.json()
    assert bob_res["grounded"] is False
    assert len(bob_res["citations"]) == 0


def test_document_deletion_cleans_up_sqlite_and_vectors(client):
    headers = auth_header(client, "alice_delete")
    txt_content = b"Temporary promotional guidelines for Q4 holiday sale."
    up = client.post(
        "/api/documents/upload",
        headers=headers,
        files={"file": ("q4_promo.txt", io.BytesIO(txt_content), "text/plain")},
    )
    doc_id = up.json()["id"]

    # Delete
    del_res = client.delete(f"/api/documents/{doc_id}", headers=headers)
    assert del_res.status_code == 200

    # Verify not in list
    docs = client.get("/api/documents", headers=headers).json()
    assert len(docs) == 0

    # Delete again returns 404
    del_res2 = client.delete(f"/api/documents/{doc_id}", headers=headers)
    assert del_res2.status_code == 404

def upload_text(client, headers, filename, text):
    return client.post(
        "/api/documents/upload", headers=headers, files={"file": (filename, text, "text/plain")},
    )


def query_docs(client, headers):
    return client.post("/api/rag/query", headers=headers, json={"query": "alpha pricing"})


def test_keyless_retrieval_uses_local_chroma_and_isolates_users(client, monkeypatch):
    monkeypatch.setattr(main, "gemini_client", None)
    alice = auth_header(client, "offline-alice")
    bob = auth_header(client, "offline-bob")
    assert upload_text(client, alice, "alpha.txt", b"Alpha pricing is fifty dollars per month.").status_code == 200
    assert upload_text(client, bob, "other.txt", b"Alpha pricing is a hundred dollars per month.").status_code == 200
    result = query_docs(client, alice).json()
    assert result["answer_source"] == "retrieval"
    assert [citation["document_name"] for citation in result["citations"]] == ["alpha.txt"]
    assert "fifty dollars" in result["citations"][0]["snippet"]
    assert [c["document_name"] for c in query_docs(client, bob).json()["citations"]] == ["other.txt"]
    docs = client.get("/api/documents", headers=alice).json()
    assert docs[0]["embedding_backend"] == "local"


def test_gemini_index_stays_bound_through_outage_and_explicit_local_rebuild(client, monkeypatch):
    from backend import config, db
    from backend.rag import vector_store

    monkeypatch.setattr(config, "RAG_EMBEDDING_BACKEND", "gemini")
    calls = []

    def embed(**kwargs):
        calls.append(kwargs)
        return SimpleNamespace(embeddings=[SimpleNamespace(values=[1.0] * 768)])

    provider = main.gemini_client
    provider.models.embed_content = embed
    alice = auth_header(client, "provider-alice")
    assert upload_text(client, alice, "alpha.txt", b"Alpha pricing is fifty dollars.").status_code == 200
    assert query_docs(client, alice).status_code == 200
    assert [call["model"] for call in calls] == ["gemini-embedding-001"] * 2
    assert all(call["config"] == {"output_dimensionality": 768} for call in calls)

    monkeypatch.setattr(config, "RAG_EMBEDDING_BACKEND", "local")
    bob = auth_header(client, "provider-bob")
    assert upload_text(client, bob, "bob.txt", b"Alpha pricing for Bob.").status_code == 200
    assert vector_store.get_collection(vector_store.GEMINI).metadata["dimension"] == 768
    assert vector_store.get_collection(vector_store.LOCAL).metadata["dimension"] == 128

    provider.models.embed_content = lambda **kwargs: SimpleNamespace(embeddings=[SimpleNamespace(values=[1.0] * 128)])
    assert query_docs(client, alice).status_code == 503
    monkeypatch.setattr(main, "gemini_client", None)
    unavailable = query_docs(client, alice)
    assert unavailable.status_code == 503
    assert "requires Gemini embeddings" in unavailable.json()["detail"]
    assert query_docs(client, bob).status_code == 200
    assert upload_text(client, alice, "retry.txt", b"Retry on unavailable profile.").status_code == 503
    assert len(client.get("/api/documents", headers=alice).json()) == 1

    before = client.get("/api/documents", headers=alice).json()[0]
    assert client.post("/api/documents/reindex-local", headers=alice).json() == {"documents_reindexed": 1}
    after = client.get("/api/documents", headers=alice).json()[0]
    assert after == {**before, "embedding_backend": "local"}
    assert [c["document_name"] for c in query_docs(client, alice).json()["citations"]] == ["alpha.txt"]
    with db.get_connection() as connection:
        assert connection.execute("SELECT COUNT(*) FROM documents").fetchone()[0] == 2


def test_legacy_vectors_are_preserved_and_reindexed_from_sqlite(client, monkeypatch):
    from backend import db
    from backend.rag import vector_store

    monkeypatch.setattr(main, "gemini_client", None)
    alice = auth_header(client, "legacy-alice")
    uploaded = upload_text(client, alice, "legacy.txt", b"Alpha pricing was stored in SQLite.").json()
    with db.get_connection() as connection:
        user_id = connection.execute("SELECT id FROM users WHERE username = 'legacy-alice'").fetchone()[0]
        connection.execute("DELETE FROM document_indexes WHERE user_id = ?", (user_id,))
    legacy = vector_store.get_chroma_client().get_or_create_collection("neuromarket_knowledge_base")
    legacy.upsert(ids=["legacy"], embeddings=[[1.0, 0.0]], metadatas=[{"user_id": user_id, "document_id": uploaded["id"]}])
    result = query_docs(client, alice)
    assert result.status_code == 409
    assert "legacy library" in result.json()["detail"]
    assert client.get("/api/documents", headers=alice).json()[0]["embedding_backend"] == "legacy"
    assert client.post("/api/documents/reindex-local", headers=alice).status_code == 200
    assert legacy.get(ids=["legacy"])["ids"] == ["legacy"]
    citation, = query_docs(client, alice).json()["citations"]
    assert citation["document_name"] == "legacy.txt"
