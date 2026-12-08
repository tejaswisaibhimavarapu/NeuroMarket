import React from 'react';

export function LeadForm({ form, setForm }) {
  const update = (key, val) => setForm((prev) => ({ ...prev, [key]: val }));

  const toggleIntent = (signal) => {
    setForm((prev) => {
      const exists = prev.intent_signals.includes(signal);
      return {
        ...prev,
        intent_signals: exists
          ? prev.intent_signals.filter((s) => s !== signal)
          : [...prev.intent_signals, signal],
      };
    });
  };

  const intentOptions = [
    { key: 'demo_requested', label: 'Requested Product Demo (+10.0 pts)', badge: '+10' },
    { key: 'pricing_viewed', label: 'Viewed Pricing Page (+6.0 pts)', badge: '+6' },
    { key: 'whitepaper_download', label: 'Downloaded Whitepaper / Case Study (+3.0 pts)', badge: '+3' },
  ];

  return (
    <div
      style={{
        background: 'rgba(255, 255, 255, 0.04)',
        border: '1px solid rgba(255, 255, 255, 0.08)',
        borderRadius: '12px',
        padding: '24px',
        margin: '16px 0',
      }}
    >
      <h3 style={{ margin: '0 0 16px 0', fontSize: '1.1rem', fontWeight: '600' }}>
        Deterministic Lead Qualification Form
      </h3>

      <div
        style={{
          display: 'grid',
          gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))',
          gap: '16px',
          marginBottom: '20px',
        }}
      >
        <label style={{ display: 'flex', flexDirection: 'column', gap: '6px', fontSize: '0.85rem', color: '#cbd5e1' }}>
          <span>Engagement Score (0–100) — <em>30% weight</em></span>
          <input
            type="number"
            min="0"
            max="100"
            value={form.engagement_score}
            onChange={(e) => update('engagement_score', Number(e.target.value))}
            style={{
              background: '#1e293b',
              color: '#f8fafc',
              border: '1px solid #475569',
              borderRadius: '6px',
              padding: '8px 10px',
            }}
          />
        </label>

        <label style={{ display: 'flex', flexDirection: 'column', gap: '6px', fontSize: '0.85rem', color: '#cbd5e1' }}>
          <span>Budget Fit (0–100) — <em>25% weight</em></span>
          <input
            type="number"
            min="0"
            max="100"
            value={form.budget_fit}
            onChange={(e) => update('budget_fit', Number(e.target.value))}
            style={{
              background: '#1e293b',
              color: '#f8fafc',
              border: '1px solid #475569',
              borderRadius: '6px',
              padding: '8px 10px',
            }}
          />
        </label>

        <label style={{ display: 'flex', flexDirection: 'column', gap: '6px', fontSize: '0.85rem', color: '#cbd5e1' }}>
          <span>Company Size Fit (0–100) — <em>20% weight</em></span>
          <input
            type="number"
            min="0"
            max="100"
            value={form.company_size_fit}
            onChange={(e) => update('company_size_fit', Number(e.target.value))}
            style={{
              background: '#1e293b',
              color: '#f8fafc',
              border: '1px solid #475569',
              borderRadius: '6px',
              padding: '8px 10px',
            }}
          />
        </label>

        <label style={{ display: 'flex', flexDirection: 'column', gap: '6px', fontSize: '0.85rem', color: '#cbd5e1' }}>
          <span>Days Since Last Touch — <em>Recency decay</em></span>
          <input
            type="number"
            min="0"
            value={form.days_since_last_touch}
            onChange={(e) => update('days_since_last_touch', Number(e.target.value))}
            style={{
              background: '#1e293b',
              color: '#f8fafc',
              border: '1px solid #475569',
              borderRadius: '6px',
              padding: '8px 10px',
            }}
          />
        </label>
      </div>

      <div style={{ marginBottom: '18px' }}>
        <span style={{ display: 'block', fontSize: '0.85rem', fontWeight: '600', color: '#cbd5e1', marginBottom: '8px' }}>
          Observed Intent Signals (Capped at 20.0 pts bonus):
        </span>
        <div style={{ display: 'flex', flexWrap: 'wrap', gap: '12px' }}>
          {intentOptions.map((opt) => {
            const isChecked = form.intent_signals.includes(opt.key);
            return (
              <label
                key={opt.key}
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  gap: '8px',
                  background: isChecked ? 'rgba(37, 99, 235, 0.15)' : 'rgba(255, 255, 255, 0.03)',
                  border: isChecked ? '1px solid #3b82f6' : '1px solid #475569',
                  borderRadius: '8px',
                  padding: '8px 14px',
                  cursor: 'pointer',
                  fontSize: '0.85rem',
                  color: isChecked ? '#93c5fd' : '#cbd5e1',
                }}
              >
                <input
                  type="checkbox"
                  checked={isChecked}
                  onChange={() => toggleIntent(opt.key)}
                  style={{ accentColor: '#2563eb' }}
                />
                <span>{opt.label}</span>
              </label>
            );
          })}
        </div>
      </div>

      <div>
        <label style={{ display: 'flex', flexDirection: 'column', gap: '6px', fontSize: '0.85rem', color: '#cbd5e1' }}>
          <span>Qualitative Lead Context & Notes:</span>
          <textarea
            rows={3}
            placeholder="e.g. Inbound inquiry from Series B VP of Marketing looking to reduce CAC across paid search..."
            value={form.notes}
            onChange={(e) => update('notes', e.target.value)}
            style={{
              background: '#1e293b',
              color: '#f8fafc',
              border: '1px solid #475569',
              borderRadius: '6px',
              padding: '10px',
              resize: 'vertical',
            }}
          />
        </label>
      </div>
    </div>
  );
}
export default LeadForm;
