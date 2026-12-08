import React from 'react';

export function CampaignView({ result }) {
  if (!result) return null;
  return (
    <div
      style={{
        background: 'rgba(255, 255, 255, 0.04)',
        border: '1px solid rgba(255, 255, 255, 0.08)',
        borderLeft: '4px solid #3b82f6',
        borderRadius: '12px',
        padding: '24px',
        margin: '20px 0',
      }}
    >
      <h3 style={{ margin: '0 0 16px 0', fontSize: '1.3rem', color: '#60a5fa' }}>{result.headline}</h3>

      <div style={{ marginBottom: '16px' }}>
        <strong style={{ display: 'block', color: '#94a3b8', fontSize: '0.8rem', textTransform: 'uppercase' }}>
          Target Audience:
        </strong>
        <p style={{ margin: '4px 0 0 0', fontSize: '0.95rem', color: '#e2e8f0' }}>{result.target_audience}</p>
      </div>

      <div style={{ marginBottom: '16px' }}>
        <strong style={{ display: 'block', color: '#94a3b8', fontSize: '0.8rem', textTransform: 'uppercase' }}>
          Recommended Channels:
        </strong>
        <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap', marginTop: '6px' }}>
          {result.channels?.map((ch) => (
            <span
              key={ch}
              style={{
                background: '#1e3a8a',
                color: '#bfdbfe',
                padding: '4px 10px',
                borderRadius: '6px',
                fontSize: '0.85rem',
                fontWeight: '500',
              }}
            >
              {ch}
            </span>
          ))}
        </div>
      </div>

      <div style={{ marginBottom: '16px' }}>
        <strong style={{ display: 'block', color: '#94a3b8', fontSize: '0.8rem', textTransform: 'uppercase' }}>
          Messaging Pillars:
        </strong>
        <ul style={{ margin: '6px 0 0 0', paddingLeft: '20px', color: '#e2e8f0', fontSize: '0.9rem', lineHeight: '1.6' }}>
          {result.messaging_pillars?.map((pillar, idx) => (
            <li key={idx}>{pillar}</li>
          ))}
        </ul>
      </div>

      <div>
        <strong style={{ display: 'block', color: '#94a3b8', fontSize: '0.8rem', textTransform: 'uppercase' }}>
          Call to Action (CTA):
        </strong>
        <p style={{ margin: '4px 0 0 0', fontSize: '1rem', fontWeight: '600', color: '#34d399' }}>
          "{result.call_to_action}"
        </p>
      </div>
    </div>
  );
}

export function SalesPitchView({ result }) {
  if (!result) return null;
  return (
    <div
      style={{
        background: 'rgba(255, 255, 255, 0.04)',
        border: '1px solid rgba(255, 255, 255, 0.08)',
        borderLeft: '4px solid #10b981',
        borderRadius: '12px',
        padding: '24px',
        margin: '20px 0',
      }}
    >
      <div style={{ marginBottom: '16px' }}>
        <strong style={{ display: 'block', color: '#94a3b8', fontSize: '0.8rem', textTransform: 'uppercase' }}>
          Opening Hook:
        </strong>
        <p style={{ margin: '4px 0 0 0', fontSize: '1.1rem', fontWeight: '600', color: '#86efac' }}>
          "{result.hook}"
        </p>
      </div>

      <div style={{ marginBottom: '16px' }}>
        <strong style={{ display: 'block', color: '#94a3b8', fontSize: '0.8rem', textTransform: 'uppercase' }}>
          Value Proposition:
        </strong>
        <p style={{ margin: '4px 0 0 0', fontSize: '0.95rem', color: '#e2e8f0', lineHeight: '1.5' }}>
          {result.value_proposition}
        </p>
      </div>

      <div style={{ marginBottom: '16px' }}>
        <strong style={{ display: 'block', color: '#94a3b8', fontSize: '0.8rem', textTransform: 'uppercase' }}>
          Objection Handlers:
        </strong>
        <ul style={{ margin: '6px 0 0 0', paddingLeft: '20px', color: '#e2e8f0', fontSize: '0.9rem', lineHeight: '1.6' }}>
          {result.objection_handlers?.map((obj, idx) => (
            <li key={idx}>{obj}</li>
          ))}
        </ul>
      </div>

      <div>
        <strong style={{ display: 'block', color: '#94a3b8', fontSize: '0.8rem', textTransform: 'uppercase' }}>
          Closing Line:
        </strong>
        <p style={{ margin: '4px 0 0 0', fontSize: '1rem', fontWeight: '600', color: '#93c5fd' }}>
          "{result.closing_line}"
        </p>
      </div>
    </div>
  );
}

export function MarketAnalysisView({ result }) {
  if (!result) return null;

  const quadrants = [
    { title: 'Strengths', items: result.strengths, color: '#10b981' },
    { title: 'Weaknesses', items: result.weaknesses, color: '#f59e0b' },
    { title: 'Opportunities', items: result.opportunities, color: '#3b82f6' },
    { title: 'Threats', items: result.threats, color: '#ef4444' },
  ];

  return (
    <div style={{ margin: '20px 0' }}>
      <div
        style={{
          display: 'grid',
          gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))',
          gap: '16px',
          marginBottom: '20px',
        }}
      >
        {quadrants.map((q) => (
          <div
            key={q.title}
            style={{
              background: 'rgba(255, 255, 255, 0.04)',
              border: '1px solid rgba(255, 255, 255, 0.08)',
              borderTop: `4px solid ${q.color}`,
              borderRadius: '10px',
              padding: '18px',
            }}
          >
            <h4 style={{ margin: '0 0 10px 0', fontSize: '1rem', color: q.color, fontWeight: '700' }}>
              {q.title}
            </h4>
            <ul style={{ margin: 0, paddingLeft: '18px', fontSize: '0.88rem', color: '#cbd5e1', lineHeight: '1.6' }}>
              {q.items?.map((item, idx) => (
                <li key={idx}>{item}</li>
              ))}
            </ul>
          </div>
        ))}
      </div>

      {result.strategic_summary && (
        <div
          style={{
            background: 'rgba(37, 99, 235, 0.08)',
            border: '1px solid rgba(37, 99, 235, 0.25)',
            borderRadius: '10px',
            padding: '18px',
          }}
        >
          <strong style={{ display: 'block', color: '#93c5fd', fontSize: '0.85rem', marginBottom: '6px' }}>
            STRATEGIC EXECUTIVE SUMMARY:
          </strong>
          <p style={{ margin: 0, fontSize: '0.95rem', color: '#e0e7ff', lineHeight: '1.6' }}>
            {result.strategic_summary}
          </p>
        </div>
      )}
    </div>
  );
}
