import React from 'react';
import { Badge } from '../common/Components';

export function LeadScoreCard({ result }) {
  if (!result) return null;

  const {
    score = 0,
    status = 'Warm',
    priority = 'Medium',
    contributions = {},
    weak_signals = [],
    improvement_recommendations = [],
    percentile_rank = 50.0,
    recommended_next_step = '',
    recommendation_source = 'ai',
    formula_version,
    explanation = '',
    methodology_note = '',
  } = result;

  const maxContributions = {
    engagement: 30.0,
    budget_fit: 25.0,
    company_size_fit: 20.0,
    intent: 20.0,
    recency: 5.0,
  };

  const getMeterColor = () => {
    if (score >= 75) return '#ef4444';
    if (score >= 45) return '#f59e0b';
    return '#3b82f6';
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
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
          <Badge variant={status}>{status} Lead</Badge>
          <Badge variant={priority}>{priority} Priority</Badge>
          <span style={{ fontSize: '0.8rem', color: '#94a3b8' }}>
            ~{percentile_rank}th Percentile
          </span>
        </div>
        <div style={{ fontSize: '1.8rem', fontWeight: '800', color: getMeterColor() }}>
          {score.toFixed(2)} <span style={{ fontSize: '1rem', color: '#94a3b8' }}>/ 100</span>
        </div>
      </div>

      {/* Progress Bar */}
      <div
        style={{
          height: '14px',
          background: '#334155',
          borderRadius: '999px',
          overflow: 'hidden',
          marginBottom: '20px',
        }}
      >
        <div
          style={{
            height: '100%',
            width: `${Math.min(100, Math.max(2, score))}%`,
            background: getMeterColor(),
            transition: 'width 0.6s cubic-bezier(0.16, 1, 0.3, 1)',
          }}
        />
      </div>

      {/* Factor Breakdown */}
      <div style={{ marginBottom: '24px' }}>
        <h4 style={{ margin: '0 0 12px 0', fontSize: '0.95rem', fontWeight: '600', color: '#e2e8f0' }}>
          Deterministic Factor Contributions:
        </h4>
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(180px, 1fr))', gap: '12px' }}>
          {Object.entries(contributions).map(([factor, pts]) => {
            const maxPts = maxContributions[factor] || 25.0;
            const pct = Math.round((pts / maxPts) * 100);
            return (
              <div
                key={factor}
                style={{
                  background: 'rgba(255, 255, 255, 0.03)',
                  border: '1px solid rgba(255, 255, 255, 0.06)',
                  borderRadius: '8px',
                  padding: '12px',
                }}
              >
                <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.8rem', color: '#94a3b8' }}>
                  <span style={{ textTransform: 'capitalize' }}>{factor.replaceAll('_', ' ')}</span>
                  <span>{pct}%</span>
                </div>
                <div style={{ fontSize: '1.2rem', fontWeight: '700', color: '#f8fafc', margin: '4px 0' }}>
                  {pts.toFixed(1)}{' '}
                  <span style={{ fontSize: '0.75rem', color: '#64748b' }}>/ {maxPts.toFixed(1)} max</span>
                </div>
                <div style={{ height: '4px', background: '#334155', borderRadius: '2px', overflow: 'hidden' }}>
                  <div style={{ height: '100%', width: `${pct}%`, background: '#3b82f6' }} />
                </div>
              </div>
            );
          })}
        </div>
      </div>

      {/* Weak / Missing Signals Diagnostic Checklist */}
      {weak_signals.length > 0 && (
        <div
          style={{
            background: 'rgba(239, 68, 68, 0.08)',
            border: '1px solid rgba(239, 68, 68, 0.2)',
            borderRadius: '10px',
            padding: '16px',
            marginBottom: '20px',
          }}
        >
          <h4 style={{ margin: '0 0 10px 0', fontSize: '0.9rem', color: '#fca5a5', fontWeight: '600' }}>
            ⚠️ Diagnostic: Missing or Suboptimal Signals
          </h4>
          <ul style={{ margin: 0, paddingLeft: '20px', fontSize: '0.85rem', color: '#fecaca', lineHeight: '1.6' }}>
            {weak_signals.map((sig, idx) => (
              <li key={idx}>{sig}</li>
            ))}
          </ul>
        </div>
      )}

      {/* Prescriptive Conversion Action Plan */}
      {improvement_recommendations.length > 0 && (
        <div
          style={{
            background: 'rgba(16, 185, 129, 0.08)',
            border: '1px solid rgba(16, 185, 129, 0.2)',
            borderRadius: '10px',
            padding: '16px',
            marginBottom: '20px',
          }}
        >
          <h4 style={{ margin: '0 0 10px 0', fontSize: '0.9rem', color: '#86efac', fontWeight: '600' }}>
            ⚡ Prescriptive Strategy to Improve Lead Conversion Probability
          </h4>
          <ul style={{ margin: 0, paddingLeft: '20px', fontSize: '0.85rem', color: '#d1fae5', lineHeight: '1.6' }}>
            {improvement_recommendations.map((rec, idx) => (
              <li key={idx}>{rec}</li>
            ))}
          </ul>
        </div>
      )}

      {recommended_next_step && (
        <div
          style={{
            background: 'rgba(37, 99, 235, 0.1)',
            border: '1px solid rgba(37, 99, 235, 0.3)',
            borderRadius: '10px',
            padding: '16px',
            marginBottom: '16px',
          }}
        >
          <strong style={{ display: 'block', color: '#93c5fd', fontSize: '0.85rem', marginBottom: '6px' }}>
            {recommendation_source === 'rules' ? 'Rules-based next step' : 'AI-generated next step (Gemini)'}
          </strong>
          <p style={{ margin: 0, fontSize: '0.9rem', color: '#e0e7ff', lineHeight: '1.5' }}>
            {recommended_next_step}
          </p>
        </div>
      )}

      {/* Transparent Methodology Disclaimer */}
      <div style={{ fontSize: '0.75rem', color: '#64748b', borderTop: '1px solid #334155', paddingTop: '12px' }}>
        {formula_version && <p>Scoring formula <code>{formula_version}</code></p>}
        {methodology_note || explanation}
      </div>
    </div>
  );
}
export default LeadScoreCard;
