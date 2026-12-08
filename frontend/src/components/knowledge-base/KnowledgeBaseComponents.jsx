import React, { useState } from 'react';
import { Badge, LoadingSpinner, EmptyState } from '../common/Components';

export function DocumentUpload({ onUploadSuccess, loading, setLoading, setError }) {
  const [selectedFile, setSelectedFile] = useState(null);

  const handleFileChange = (e) => {
    const file = e.target.files[0];
    if (!file) return;
    if (file.size > 5 * 1024 * 1024) {
      setError('File exceeds maximum size limit of 5 MB.');
      e.target.value = '';
      return;
    }
    const ext = file.name.split('.').pop().toLowerCase();
    if (!['pdf', 'docx', 'txt'].includes(ext)) {
      setError('Only PDF, DOCX, and TXT documents are supported in the Knowledge Base.');
      e.target.value = '';
      return;
    }
    setError('');
    setSelectedFile(file);
  };

  const handleUpload = async (e) => {
    e.preventDefault();
    if (!selectedFile) return;

    setLoading(true);
    setError('');
    const formData = new FormData();
    formData.append('file', selectedFile);

    try {
      const token = localStorage.getItem('access_token');
      const API_BASE = import.meta.env.VITE_API_URL || 'http://localhost:8000/api';
      const res = await fetch(`${API_BASE}/documents/upload`, {
        method: 'POST',
        headers: token ? { Authorization: `Bearer ${token}` } : {},
        body: formData,
      });
      const data = await res.json();
      if (!res.ok) {
        throw new Error(data.detail || 'Document upload failed.');
      }
      setSelectedFile(null);
      // Reset input element
      const fileInput = document.getElementById('kb-file-input');
      if (fileInput) fileInput.value = '';
      onUploadSuccess(data);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div
      style={{
        background: 'rgba(255, 255, 255, 0.04)',
        border: '1px dashed #64748b',
        borderRadius: '12px',
        padding: '24px',
        margin: '16px 0',
      }}
    >
      <h3 style={{ margin: '0 0 8px 0', fontSize: '1.1rem', fontWeight: '600' }}>
        Knowledge Base Ingestion (RAG Grounding)
      </h3>
      <p style={{ margin: '0 0 16px 0', fontSize: '0.85rem', color: '#94a3b8' }}>
        Upload business collateral (Product Specs, Brand Guidelines, Audience Profiles, Competitor Research).
        Supported formats: <strong>PDF, DOCX, TXT</strong> (Max 5 MB).
      </p>

      <form onSubmit={handleUpload} style={{ display: 'flex', alignItems: 'center', gap: '14px', flexWrap: 'wrap' }}>
        <input
          id="kb-file-input"
          type="file"
          accept=".pdf,.docx,.txt"
          onChange={handleFileChange}
          disabled={loading}
          style={{ fontSize: '0.85rem', color: '#cbd5e1' }}
        />
        <button
          type="submit"
          disabled={!selectedFile || loading}
          style={{
            background: selectedFile && !loading ? '#2563eb' : '#475569',
            color: '#ffffff',
            border: 0,
            padding: '8px 16px',
            borderRadius: '6px',
            fontWeight: '600',
            cursor: selectedFile && !loading ? 'pointer' : 'not-allowed',
            fontSize: '0.85rem',
          }}
        >
          {loading ? 'Chunking & Embedding...' : 'Ingest to Knowledge Base'}
        </button>
      </form>
    </div>
  );
}

export function DocumentList({ documents, onDelete, onReindex, loading }) {
  if (!documents || documents.length === 0) {
    return (
      <EmptyState
        title="Knowledge Base is Empty"
        description="Upload product guides, brand manuals, or marketing tear sheets to enable grounded RAG recommendations."
      />
    );
  }

  const formatBytes = (bytes) => {
    if (bytes < 1024) return `${bytes} B`;
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
    return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
  };

  return (
    <div
      style={{
        background: 'rgba(255, 255, 255, 0.04)',
        border: '1px solid rgba(255, 255, 255, 0.08)',
        borderRadius: '12px',
        padding: '20px',
        margin: '20px 0',
      }}
    >
      <h3 style={{ margin: '0 0 14px 0', fontSize: '1.1rem', fontWeight: '600' }}>
        Knowledge documents ({documents.length})
      </h3>
      <p>
        {documents[0].embedding_backend === 'legacy'
          ? 'Legacy library. Rebuild the index to enable retrieval.'
          : 'Embedding backend: ' + documents[0].embedding_backend}
      </p>
      <button type="button" onClick={onReindex} disabled={loading}>Rebuild index locally</button>
      <div style={{ overflowX: 'auto' }}>
        <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '0.88rem' }}>
          <thead>
            <tr style={{ borderBottom: '1px solid #475569', color: '#94a3b8', textAlign: 'left' }}>
              <th style={{ padding: '10px 8px' }}>Filename</th>
              <th style={{ padding: '10px 8px' }}>Type</th>
              <th style={{ padding: '10px 8px' }}>Size</th>
              <th style={{ padding: '10px 8px' }}>Chunks</th>
              <th style={{ padding: '10px 8px' }}>Uploaded</th>
              <th style={{ padding: '10px 8px', textAlign: 'right' }}>Action</th>
            </tr>
          </thead>
          <tbody>
            {documents.map((doc) => (
              <tr key={doc.id} style={{ borderBottom: '1px solid rgba(255, 255, 255, 0.05)' }}>
                <td style={{ padding: '10px 8px', fontWeight: '500', color: '#f8fafc' }}>{doc.filename}</td>
                <td style={{ padding: '10px 8px' }}>
                  <Badge variant="default">{doc.file_type.toUpperCase()}</Badge>
                </td>
                <td style={{ padding: '10px 8px', color: '#94a3b8' }}>{formatBytes(doc.file_size)}</td>
                <td style={{ padding: '10px 8px', color: '#93c5fd' }}>{doc.chunk_count} chunks</td>
                <td style={{ padding: '10px 8px', color: '#94a3b8' }}>{new Date(doc.created_at).toLocaleDateString()}</td>
                <td style={{ padding: '10px 8px', textAlign: 'right' }}>
                  <button
                    onClick={() => onDelete(doc.id)}
                    style={{
                      background: 'transparent',
                      color: '#f87171',
                      border: '1px solid #7f1d1d',
                      borderRadius: '4px',
                      padding: '4px 8px',
                      fontSize: '0.75rem',
                      cursor: 'pointer',
                    }}
                  >
                    Delete &amp; Purge Vectors
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

export function RagCopilot({ onQuery, loading, result }) {
  const [query, setQuery] = useState('');

  const handleSubmit = (e) => {
    e.preventDefault();
    if (!query.trim() || loading) return;
    onQuery(query.trim());
  };

  return (
    <div
      style={{
        background: 'rgba(255, 255, 255, 0.04)',
        border: '1px solid rgba(255, 255, 255, 0.08)',
        borderRadius: '12px',
        padding: '24px',
        margin: '20px 0',
      }}
    >
      <h3 style={{ margin: '0 0 8px 0', fontSize: '1.1rem', fontWeight: '600' }}>
        Knowledge Copilot (Document-Grounded RAG)
      </h3>
      <p style={{ margin: '0 0 16px 0', fontSize: '0.85rem', color: '#94a3b8' }}>
        Search uploaded documents for excerpts. Gemini can summarize the retrieved context when configured.
      </p>

      <form onSubmit={handleSubmit} style={{ marginBottom: '20px' }}>
        <textarea
          rows={3}
          placeholder="e.g. Create a campaign targeting college students while strictly following our uploaded brand guidelines..."
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          disabled={loading}
          style={{
            width: '100%',
            background: '#1e293b',
            color: '#f8fafc',
            border: '1px solid #475569',
            borderRadius: '8px',
            padding: '12px',
            fontSize: '0.9rem',
            boxSizing: 'border-box',
            marginBottom: '10px',
          }}
        />
        <button
          type="submit"
          disabled={!query.trim() || loading}
          style={{
            background: query.trim() && !loading ? '#2563eb' : '#475569',
            color: '#ffffff',
            border: 0,
            padding: '10px 20px',
            borderRadius: '6px',
            fontWeight: '600',
            cursor: query.trim() && !loading ? 'pointer' : 'not-allowed',
            fontSize: '0.9rem',
          }}
        >
          {loading ? 'Retrieving Chunks & Grounding...' : 'Ask Knowledge Copilot'}
        </button>
      </form>

      {loading && <LoadingSpinner text="Performing vector similarity search & synthesizing answer..." />}

      {result && (
        <div
          style={{
            background: 'rgba(255, 255, 255, 0.03)',
            border: '1px solid rgba(255, 255, 255, 0.07)',
            borderLeft: '4px solid #3b82f6',
            borderRadius: '10px',
            padding: '20px',
            marginTop: '20px',
          }}
        >
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '14px' }}>
            <h4 style={{ margin: 0, fontSize: '1rem', color: '#93c5fd' }}>Grounded AI Answer</h4>
            <Badge variant={result.grounded ? 'success' : 'warning'}>
              {result.grounded ? `${result.sources_count} excerpts retrieved` : 'No excerpts retrieved'}
            </Badge>
          </div>

          <div style={{ fontSize: '0.92rem', color: '#f1f5f9', lineHeight: '1.6', whiteSpace: 'pre-wrap', marginBottom: '18px' }}>
            {result.answer}
          </div>

          {result.citations && result.citations.length > 0 && (
            <div>
              <h5 style={{ margin: '0 0 10px 0', fontSize: '0.85rem', color: '#94a3b8', textTransform: 'uppercase' }}>
                Verified Source Citations:
              </h5>
              <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
                {result.citations.map((c, idx) => (
                  <div
                    key={idx}
                    style={{
                      background: '#1e293b',
                      border: '1px solid #334155',
                      borderRadius: '6px',
                      padding: '10px 14px',
                      fontSize: '0.82rem',
                    }}
                  >
                    <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '4px' }}>
                      <strong style={{ color: '#86efac' }}>
                        📄 {c.document_name} <span style={{ color: '#94a3b8', fontWeight: 'normal' }}>(Chunk #{c.chunk_index})</span>
                      </strong>
                      <span style={{ color: '#93c5fd' }}>Score: {(c.relevance_score * 100).toFixed(0)}%</span>
                    </div>
                    <div style={{ color: '#cbd5e1', fontStyle: 'italic' }}>"{c.snippet}"</div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
