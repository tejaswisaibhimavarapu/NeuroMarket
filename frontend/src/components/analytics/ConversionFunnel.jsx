import React from 'react';

export function ConversionFunnel({ funnel }) {
  if (!funnel || funnel.length === 0) {
    return (
      <div style={{ padding: '30px', textAlign: 'center', color: '#94a3b8' }}>
        No conversion funnel data available.
      </div>
    );
  }

  const maxCount = Math.max(...funnel.map((f) => f.count), 1);
  const colors = ['#6366f1', '#3b82f6', '#06b6d4', '#10b981', '#22c55e'];

  return (
    <div
      style={{
        background: 'rgba(255, 255, 255, 0.04)',
        border: '1px solid rgba(255, 255, 255, 0.08)',
        borderRadius: '12px',
        padding: '20px',
        margin: '16px 0',
      }}
    >
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
        <h3 style={{ margin: 0, fontSize: '1.1rem', fontWeight: '600' }}>Marketing conversion funnel</h3>
        <span style={{ fontSize: '0.8rem', color: '#94a3b8' }}>Qualified leads are estimated</span>
      </div>

      <div style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
        {funnel.map((stage, idx) => {
          const widthPct = (stage.count / maxCount) * 100;
          const color = colors[idx % colors.length];
          const prevStage = idx > 0 ? funnel[idx - 1] : null;
          const dropoffPct =
            prevStage && prevStage.count > 0
              ? (((prevStage.count - stage.count) / prevStage.count) * 100).toFixed(1)
              : null;

          return (
            <div key={stage.stage}>
              <div
                style={{
                  display: 'flex',
                  justifyContent: 'space-between',
                  alignItems: 'baseline',
                  marginBottom: '4px',
                  fontSize: '0.85rem',
                }}
              >
                <span style={{ fontWeight: '600', color: '#e2e8f0' }}>{stage.stage}</span>
                <div style={{ display: 'flex', gap: '12px', alignItems: 'center' }}>
                  <strong style={{ fontSize: '0.95rem', color: '#f8fafc' }}>
                    {stage.count.toLocaleString()}
                  </strong>
                  {dropoffPct !== null && (
                    <span style={{ fontSize: '0.75rem', color: '#f87171' }}>
                      -{dropoffPct}% drop
                    </span>
                  )}
                  <span style={{ fontSize: '0.75rem', color: '#94a3b8' }}>
                    {stage.conversion_rate == null ? 'Unavailable (' + (prevStage ? prevStage.stage.toLowerCase() + ' count is zero' : 'No impressions yet') + ')' : stage.conversion_rate + '% rate'}
                  </span>
                </div>
              </div>

              <div
                style={{
                  height: '24px',
                  background: 'rgba(255, 255, 255, 0.05)',
                  borderRadius: '6px',
                  overflow: 'hidden',
                  display: 'flex',
                }}
              >
                <div
                  style={{
                    width: `${widthPct}%`,
                    background: `linear-gradient(90deg, ${color}dd, ${color})`,
                    transition: 'width 0.5s ease',
                    borderRadius: '6px',
                  }}
                />
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
export default ConversionFunnel;
