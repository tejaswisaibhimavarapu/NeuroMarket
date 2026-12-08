import React, { useState, useEffect } from 'react';
import { useAuth } from '../context/AuthContext';
import { apiRequest } from '../api/client';
import { Sidebar, Header } from '../components/layout/Layout';
import { ErrorBanner, LoadingSpinner } from '../components/common/Components';

// Analytics components
import { MetricsGrid } from '../components/analytics/MetricsGrid';
import { ChannelChart } from '../components/analytics/ChannelChart';
import { ConversionFunnel } from '../components/analytics/ConversionFunnel';
import { CampaignTrends } from '../components/analytics/CampaignTrends';
import { CampaignComparison } from '../components/analytics/CampaignComparison';
import { AnalyticsFilters } from '../components/analytics/AnalyticsFilters';
import { CampaignTable } from '../components/analytics/CampaignTable';
import { CampaignForm } from '../components/analytics/CampaignForm';
import { ImportPanel } from '../components/analytics/ImportPanel';

// Leads components
import { LeadForm } from '../components/leads/LeadForm';
import { LeadScoreCard } from '../components/leads/LeadScoreCard';

// Knowledge Base & RAG components
import { DocumentUpload, DocumentList, RagCopilot } from '../components/knowledge-base/KnowledgeBaseComponents';

// AI Generator components
import { CampaignView, SalesPitchView, MarketAnalysisView } from '../components/ai/AIComponents';

const scopes = { demo: 'Demo', mine: 'My campaigns' };
const defaultFilters = { channel: 'All', category: 'All', startDate: '', endDate: '' };
const sampleUrl = import.meta.env.BASE_URL + 'neuromarket-sample-campaigns.csv';

async function loadCampaignRows(scope, signal) {
  const rows = [];
  const limit = 1000;
  for (let offset = 0; ; offset += limit) {
    const params = new URLSearchParams({ scope, limit, offset });
    const page = await apiRequest('/campaigns?' + params, { signal });
    rows.push(...page);
    if (page.length < limit) return rows;
  }
}

const emptyLead = {
  engagement_score: 75,
  budget_fit: 70,
  company_size_fit: 80,
  days_since_last_touch: 3,
  intent_signals: ['demo_requested', 'pricing_viewed'],
  notes: 'Series A FinTech startup looking to scale inbound search leads.',
};

const emptyCampaign = {
  name: '',
  reporting_date: null,
  channel: 'Search',
  spend: 500,
  impressions: 25000,
  clicks: 1200,
  leads: 80,
  conversions: 16,
  revenue: 2400,
};

export function DashboardPage() {
  const { user, theme } = useAuth();
  const [tab, setTab] = useState('Analytics');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  // Analytics state
  const [scope, setScope] = useState('demo');
  const [analytics, setAnalytics] = useState(null);
  const [revision, setRevision] = useState(0);
  const [importError, setImportError] = useState(null);
  const [campaignForm, setCampaignForm] = useState(emptyCampaign);
  const [importMessage, setImportMessage] = useState('');
  const [filters, setFilters] = useState(defaultFilters);

  // Leads state
  const [leadForm, setLeadForm] = useState(emptyLead);
  const [leadResult, setLeadResult] = useState(null);
  const [useAiRecommendation, setUseAiRecommendation] = useState(false);

  // Knowledge Base & RAG state
  const [documents, setDocuments] = useState([]);
  const [ragResult, setRagResult] = useState(null);
  const [ragLoading, setRagLoading] = useState(false);

  // AI Generator state
  const [inputContext, setInputContext] = useState('');
  const [aiResult, setAiResult] = useState(null);

  // History state
  const [history, setHistory] = useState([]);
  const [showHistory, setShowHistory] = useState(false);

  const params = new URLSearchParams({ scope });
  if (filters.channel !== 'All') params.set('channel', filters.channel);
  if (filters.category !== 'All') params.set('category', filters.category);
  if (filters.startDate) params.set('start_date', filters.startDate);
  if (filters.endDate) params.set('end_date', filters.endDate);
  const query = params.toString();
  const invalidRange = Boolean(filters.startDate && filters.endDate && filters.startDate > filters.endDate);
  const summary = !invalidRange && analytics?.query === query ? analytics.summary : null;
  const scopedRows = analytics?.scope === scope ? analytics.rows : [];
  const matchingIds = new Set(summary?.campaign_ids);
  const campaigns = scopedRows.filter((row) => matchingIds.has(row.id));

  useEffect(() => {
    if (invalidRange) return;
    const controller = new AbortController();
    const { signal } = controller;
    Promise.all([
      apiRequest('/analytics/summary?' + query, { signal }),
      loadCampaignRows(scope, signal),
    ]).then(([summary, rows]) => {
      if (!signal.aborted) setAnalytics({ query, scope, summary, rows });
    }).catch((err) => {
      if (!signal.aborted) setError(err.message);
    });
    return () => controller.abort();
  }, [query, scope, revision, invalidRange]);

  const selectScope = (value) => {
    setScope(value);
    setFilters(defaultFilters);
    setAiResult(null);
    setError('');
  };

  const refreshMyCampaigns = () => {
    selectScope('mine');
    setRevision((current) => current + 1);
  };

  // Load knowledge documents
  const loadDocuments = async () => {
    try {
      const docs = await apiRequest('/documents');
      setDocuments(docs);
    } catch (err) {
      setError(err.message);
    }
  };

  // Load generation history
  const loadHistory = async () => {
    try {
      const hist = await apiRequest('/history');
      setHistory(hist);
    } catch (err) {
      setError(err.message);
    }
  };

  useEffect(() => {
    loadDocuments();
    loadHistory();
  }, []);

  // Campaign create handler
  const handleCreateCampaign = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError('');
    try {
      await apiRequest('/campaigns', {
        method: 'POST',
        body: JSON.stringify(campaignForm),
      });
      setCampaignForm(emptyCampaign);
      refreshMyCampaigns();
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  // Campaign delete handler
  const handleDeleteCampaign = async (id) => {
    setError('');
    try {
      await apiRequest(`/campaigns/${id}`, { method: 'DELETE' });
      setRevision((current) => current + 1);
    } catch (err) {
      setError(err.message);
    }
  };

  const importCampaigns = async (getFile) => {
    setImportMessage('');
    setImportError(null);
    setError('');
    setLoading(true);
    try {
      const file = await getFile();
      if (file.size > 1_000_000) throw new Error('Import files must be 1 MB or smaller.');
      const formData = new FormData();
      formData.append('file', file);
      const res = await apiRequest('/campaigns/import', { method: 'POST', body: formData });
      setImportMessage('Imported ' + res.imported_count + ' campaigns into My campaigns.');
      refreshMyCampaigns();
    } catch (err) {
      setImportError({
        message: err.detail?.message || err.message,
        rows: err.detail?.errors || [],
      });
    } finally {
      setLoading(false);
    }
  };

  const handleImportCampaigns = (e) => {
    const file = e.target.files[0];
    e.target.value = '';
    if (file) importCampaigns(() => file);
  };

  const handleImportSample = () => importCampaigns(async () => {
    const response = await fetch(sampleUrl);
    if (!response.ok) throw new Error('The sample CSV could not be loaded.');
    return new File([await response.blob()], 'neuromarket-sample-campaigns.csv', { type: 'text/csv' });
  });

  // Lead score submit
  const handleScoreLead = async () => {
    setLoading(true);
    setError('');
    try {
      const data = await apiRequest('/lead-score', {
        method: 'POST',
        body: JSON.stringify({ ...leadForm, use_ai_recommendation: useAiRecommendation }),
      });
      setLeadResult(data);
      await loadHistory();
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  // Document deletion
  const handleDeleteDocument = async (id) => {
    setError('');
    try {
      await apiRequest(`/documents/${id}`, { method: 'DELETE' });
      await loadDocuments();
    } catch (err) {
      setError(err.message);
    }
  };

  // RAG Query
  const handleRagQuery = async (queryText) => {
    setRagLoading(true);
    setError('');
    try {
      const data = await apiRequest('/rag/query', {
        method: 'POST',
        body: JSON.stringify({ query: queryText, top_k: 4 }),
      });
      setRagResult(data);
    } catch (err) {
      setError(err.message);
    } finally {
      setRagLoading(false);
    }
  };

  const handleReindex = async () => {
    setLoading(true);
    setError('');
    try {
      await apiRequest('/documents/reindex-local', { method: 'POST' });
      setRagResult(null);
      await loadDocuments();
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  // AI Generation (Campaign, Pitch, SWOT)
  const handleRunAI = async () => {
    if (!inputContext.trim() || (tab !== 'Sales' && invalidRange)) return;
    setLoading(true);
    setError('');
    try {
      const endpoint =
        tab === 'Campaign'
          ? '/generate-campaign'
          : tab === 'Sales'
          ? '/sales-pitch'
          : '/market-analysis';
      const data = await apiRequest(endpoint, {
        method: 'POST',
        body: JSON.stringify({ context: inputContext, ...Object.fromEntries(params) }),
      });
      setAiResult({ tab, query, data });
      await loadHistory();
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const channelsList = Array.from(new Set(scopedRows.map((c) => c.channel)));
  const campaignFilters = (
    <AnalyticsFilters
      filters={filters}
      setFilters={setFilters}
      channels={channelsList}
      invalidRange={invalidRange}
      onReset={() => setFilters(defaultFilters)}
    />
  );
  const visibleAiResult = aiResult?.tab === tab && (
    tab === 'Sales' || aiResult.query === query || aiResult.fromHistory
  ) ? aiResult.data : null;

  return (
    <div
      style={{
        display: 'flex',
        minHeight: '100vh',
        background: theme === 'dark' ? '#090d16' : '#f8fafc',
        color: theme === 'dark' ? '#f8fafc' : '#0f172a',
      }}
    >
      <Sidebar
        currentTab={tab}
        setCurrentTab={(newTab) => {
          setTab(newTab);
          setError('');
        }}
        historyCount={history.length}
        onToggleHistory={() => setShowHistory(!showHistory)}
      />

      <main style={{ flex: 1, padding: '36px 40px', overflowY: 'auto' }}>
        <Header
          title={
            tab === 'Analytics'
              ? 'Campaign performance'
              : tab === 'Leads'
              ? 'Lead prioritization'
              : tab === 'Knowledge'
              ? 'Company Knowledge Base & RAG Copilot'
              : tab === 'Campaign'
              ? 'AI Campaign Copilot'
              : tab === 'Sales'
              ? 'AI Sales Pitch & Objection Handler'
              : 'Market SWOT Strategy'
          }
          user={user}
        />

        <ErrorBanner message={error} onDismiss={() => setError('')} />

        {['Analytics', 'Campaign', 'Market'].includes(tab) && (
          <fieldset className="campaign-scope">
            <legend>Campaign data</legend>
            {Object.entries(scopes).map(([value, label]) => (
              <button key={value} type="button" aria-pressed={scope === value} onClick={() => selectScope(value)}>
                {label}
              </button>
            ))}
            <span>{scope === 'demo' ? 'Built-in synthetic campaigns' : 'Imported and manually entered campaigns'}</span>
          </fieldset>
        )}
        {tab === 'Analytics' && (
          <div>
            <ImportPanel
              onImport={handleImportCampaigns}
              onImportSample={handleImportSample}
              sampleUrl={sampleUrl}
              importMessage={importMessage}
              importError={importError}
              loading={loading}
            />

            {campaignFilters}

            {summary ? (
              summary.campaign_count > 0 ? (
                <>
                  {summary.undated_count > 0 && (
                    <p>{summary.undated_count} undated campaign records are included in these totals.</p>
                  )}
                  <MetricsGrid summary={summary} />
                  <ChannelChart channelPerformance={summary.channel_performance} />
                  <CampaignTable campaigns={campaigns} onDelete={handleDeleteCampaign} />
                  <details className="campaign-details">
                    <summary>Funnel, trends, and campaign comparison</summary>
                    <ConversionFunnel funnel={summary.funnel} />
                    <CampaignTrends timeSeries={summary.time_series} />
                    <CampaignComparison key={query} campaigns={campaigns} />
                  </details>
                </>
              ) : (
                <p role="status" className="campaign-empty">
                  {params.size > 1
                    ? 'No campaigns match these filters. Reset filters to see more.'
                    : scope === 'mine'
                      ? 'No campaigns yet. Import the sample, upload a file, or add a campaign below.'
                      : 'No demo campaigns are available.'}
                </p>
              )
            ) : !error && !invalidRange && <LoadingSpinner text="Loading campaign data..." />}

            <div>
              <CampaignForm
                form={campaignForm}
                setForm={setCampaignForm}
                onSubmit={handleCreateCampaign}
                loading={loading}
              />

            </div>
          </div>
        )}

        {/* Tab 2: Explainable Lead Scoring */}
        {tab === 'Leads' && (
          <div>
            <LeadForm form={leadForm} setForm={setLeadForm} />
            <div style={{ margin: '16px 0' }}>
              <label className="recommendation-option">
                <input
                  type="checkbox"
                  checked={useAiRecommendation}
                  onChange={(event) => setUseAiRecommendation(event.target.checked)}
                />
                Request an AI-generated next step with Gemini
              </label>
              <button
                onClick={handleScoreLead}
                disabled={loading}
                style={{
                  background: '#2563eb',
                  color: '#ffffff',
                  border: 0,
                  padding: '12px 24px',
                  borderRadius: '8px',
                  fontWeight: '600',
                  fontSize: '0.95rem',
                  cursor: loading ? 'not-allowed' : 'pointer',
                  opacity: loading ? 0.7 : 1,
                }}
              >
                {loading ? 'Evaluating Lead...' : 'Score lead'}
              </button>
            </div>
            {loading && <LoadingSpinner text="Evaluating lead..." />}
            <LeadScoreCard result={leadResult} />
          </div>
        )}

        {/* Tab 3: Knowledge Base & RAG Copilot */}
        {tab === 'Knowledge' && (
          <div>
            <DocumentUpload
              onUploadSuccess={async (data) => {
                await loadDocuments();
              }}
              loading={loading}
              setLoading={setLoading}
              setError={setError}
            />
            <DocumentList documents={documents} onDelete={handleDeleteDocument} onReindex={handleReindex} loading={loading} />
            <RagCopilot onQuery={handleRagQuery} loading={ragLoading} result={ragResult} />
          </div>
        )}

        {/* Tabs 4, 5, 6: AI Modules */}
        {['Campaign', 'Sales', 'Market'].includes(tab) && (
          <div>
            {tab !== 'Sales' && campaignFilters}
            <div
              style={{
                background: 'rgba(255, 255, 255, 0.04)',
                border: '1px solid rgba(255, 255, 255, 0.08)',
                borderRadius: '12px',
                padding: '24px',
                marginBottom: '20px',
              }}
            >
              <h3 style={{ margin: '0 0 8px 0', fontSize: '1.1rem', fontWeight: '600' }}>
                {tab === 'Campaign'
                  ? 'Campaign Strategy & Copywriting Generator'
                  : tab === 'Sales'
                  ? 'Sales Pitch & Objection Handling Copilot'
                  : 'Market SWOT Analysis Engine'}
              </h3>
              <p style={{ margin: '0 0 16px 0', fontSize: '0.85rem', color: '#94a3b8' }}>
                {tab === 'Sales' ? 'Requires Gemini.' : 'Uses the selected ' + scopes[scope] + ' portfolio and its active filters. Requires Gemini.'}
              </p>
              <textarea
                rows={4}
                placeholder={`Provide context, target customer details, or constraints for ${tab}...`}
                value={inputContext}
                onChange={(e) => setInputContext(e.target.value)}
                style={{
                  width: '100%',
                  background: '#1e293b',
                  color: '#f8fafc',
                  border: '1px solid #475569',
                  borderRadius: '8px',
                  padding: '12px',
                  fontSize: '0.9rem',
                  boxSizing: 'border-box',
                  marginBottom: '12px',
                }}
              />
              <button
                onClick={handleRunAI}
                disabled={loading || !inputContext.trim() || (tab !== 'Sales' && invalidRange)}
                style={{
                  background: '#2563eb',
                  color: '#ffffff',
                  border: 0,
                  padding: '10px 22px',
                  borderRadius: '6px',
                  fontWeight: '600',
                  fontSize: '0.9rem',
                  cursor: loading || !inputContext.trim() ? 'not-allowed' : 'pointer',
                  opacity: loading || !inputContext.trim() ? 0.6 : 1,
                }}
              >
                {loading ? 'Synthesizing with Gemini...' : `Generate ${tab} Insights`}
              </button>
            </div>

            {loading && <LoadingSpinner text="Gemini is generating structured evidence-grounded insights..." />}

            {visibleAiResult && aiResult.fromHistory && <p>Saved result from history</p>}
            {visibleAiResult && tab === 'Campaign' && <CampaignView result={visibleAiResult} />}
            {visibleAiResult && tab === 'Sales' && <SalesPitchView result={visibleAiResult} />}
            {visibleAiResult && tab === 'Market' && <MarketAnalysisView result={visibleAiResult} />}
          </div>
        )}

        {/* Generation History Drawer */}
        {showHistory && (
          <aside
            style={{
              position: 'fixed',
              top: 0,
              right: 0,
              bottom: 0,
              width: 'min(400px, 90vw)',
              background: '#0f172a',
              borderLeft: '1px solid #1e293b',
              padding: '28px 24px',
              boxShadow: '-8px 0 24px rgba(0,0,0,0.5)',
              overflowY: 'auto',
              zIndex: 100,
            }}
          >
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '20px' }}>
              <h3 style={{ margin: 0, fontSize: '1.2rem', fontWeight: '700' }}>Generation History</h3>
              <button
                onClick={() => setShowHistory(false)}
                style={{ background: 'transparent', border: 0, color: '#94a3b8', fontSize: '1.4rem', cursor: 'pointer' }}
              >
                ×
              </button>
            </div>

            {history.length === 0 ? (
              <p style={{ color: '#64748b', fontSize: '0.9rem' }}>No lead scores or AI results recorded yet.</p>
            ) : (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
                {history.map((item, idx) => (
                  <button
                    key={`${item.created_at}-${idx}`}
                    onClick={() => {
                      if (item.endpoint === 'lead-score') {
                        setTab('Leads');
                        setLeadResult(item.result);
                      } else {
                        const resultTab = {
                          'generate-campaign': 'Campaign',
                          'sales-pitch': 'Sales',
                          'market-analysis': 'Market',
                        }[item.endpoint];
                        setTab(resultTab);
                        setAiResult({ tab: resultTab, data: item.result, fromHistory: true });
                      }
                      setShowHistory(false);
                    }}
                    style={{
                      background: 'rgba(255, 255, 255, 0.04)',
                      border: '1px solid rgba(255, 255, 255, 0.08)',
                      borderRadius: '8px',
                      padding: '12px',
                      textAlign: 'left',
                      color: 'inherit',
                      cursor: 'pointer',
                    }}
                  >
                    <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '4px' }}>
                      <strong style={{ fontSize: '0.85rem', color: '#93c5fd', textTransform: 'capitalize' }}>
                        {item.endpoint.replaceAll('-', ' ')}
                      </strong>
                      <span style={{ fontSize: '0.7rem', color: '#64748b' }}>
                        {new Date(item.created_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                      </span>
                    </div>
                    <div style={{ fontSize: '0.75rem', color: '#94a3b8' }}>
                      {new Date(item.created_at).toLocaleDateString()}
                    </div>
                  </button>
                ))}
              </div>
            )}
          </aside>
        )}
      </main>
    </div>
  );
}
export default DashboardPage;
