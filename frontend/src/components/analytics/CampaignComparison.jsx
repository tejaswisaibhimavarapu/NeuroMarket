import React, { useState } from 'react';
import { ratios, ratioText } from './kpiFormat';

export function CampaignComparison({ campaigns }) {
  const [selectedIds, setSelectedIds] = useState(() =>
    campaigns.slice(0, 3).map((c) => c.id)
  );

  if (!campaigns || campaigns.length === 0) {
    return null;
  }

  const toggleCampaign = (id) => {
    setSelectedIds(() => {
      const prev = selectedCampaigns.map((campaign) => campaign.id);
      if (prev.includes(id)) {
        if (prev.length <= 1) return prev;
        return prev.filter((item) => item !== id);
      }
      if (prev.length >= 4) return prev;
      return [...prev, id];
    });
  };

  const remaining = campaigns.filter((c) => selectedIds.includes(c.id));
  const selectedCampaigns = remaining.length ? remaining : campaigns.slice(0, 3);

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
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '14px' }}>
        <h3 style={{ margin: 0, fontSize: '1.1rem', fontWeight: '600' }}>Multi-Campaign Side-by-Side Comparison</h3>
        <span style={{ fontSize: '0.8rem', color: '#94a3b8' }}>Select up to 4 campaigns</span>
      </div>

      <div style={{ display: 'flex', flexWrap: 'wrap', gap: '8px', marginBottom: '16px' }}>
        {campaigns.map((c) => {
          const isSelected = selectedCampaigns.some((campaign) => campaign.id === c.id);
          return (
            <button
              key={c.id}
              onClick={() => toggleCampaign(c.id)}
              style={{
                background: isSelected ? '#2563eb' : 'rgba(255, 255, 255, 0.05)',
                color: isSelected ? '#ffffff' : '#94a3b8',
                border: isSelected ? '1px solid #3b82f6' : '1px solid #475569',
                borderRadius: '6px',
                padding: '6px 12px',
                fontSize: '0.8rem',
                cursor: 'pointer',
              }}
            >
              {c.name} ({c.channel})
            </button>
          );
        })}
      </div>

      <div
        style={{
          display: 'grid',
          gridTemplateColumns: `repeat(${selectedCampaigns.length}, 1fr)`,
          gap: '14px',
          overflowX: 'auto',
        }}
      >
        {selectedCampaigns.map((c) => {
          const values = [
            c.spend ? (c.revenue - c.spend) / c.spend * 100 : null,
            c.conversions ? c.spend / c.conversions : null,
            c.impressions ? c.clicks / c.impressions * 100 : null,
            c.leads ? c.conversions / c.leads * 100 : null,
          ];

          return (
            <div
              key={c.id}
              style={{
                background: 'rgba(255, 255, 255, 0.03)',
                border: '1px solid rgba(255, 255, 255, 0.08)',
                borderRadius: '10px',
                padding: '16px',
              }}
            >
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'baseline', marginBottom: '8px' }}>
                <strong style={{ fontSize: '1rem', color: '#f8fafc' }}>{c.name}</strong>
                <span style={{ fontSize: '0.75rem', color: '#93c5fd', background: '#1e3a8a', padding: '2px 6px', borderRadius: '4px' }}>
                  {c.channel}
                </span>
              </div>
              <div style={{ fontSize: '0.75rem', color: '#94a3b8', marginBottom: '12px' }}>
                {c.is_synthetic ? 'Synthetic Demo' : 'My campaigns'}
              </div>

              <div style={{ display: 'flex', flexDirection: 'column', gap: '8px', fontSize: '0.85rem' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                  <span style={{ color: '#94a3b8' }}>Spend:</span>
                  <strong>${c.spend.toLocaleString()}</strong>
                </div>
                <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                  <span style={{ color: '#94a3b8' }}>Revenue:</span>
                  <strong style={{ color: '#86efac' }}>${c.revenue.toLocaleString()}</strong>
                </div>
                {ratios.map((metric, index) => (
                  <div key={metric.key} style={{ display: 'flex', justifyContent: 'space-between' }}>
                    <span>{metric.label}</span>
                    <strong>{ratioText(metric, values[index] == null ? null : Number(values[index].toFixed(2)))}</strong>
                  </div>
                ))}
                <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                  <span style={{ color: '#94a3b8' }}>Leads / Conv:</span>
                  <strong>{c.leads} / {c.conversions}</strong>
                </div>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
export default CampaignComparison;
