import React, { useState } from 'react';
import { Badge } from '../common/Components';

export function CampaignTable({ campaigns, onDelete }) {
  const [search, setSearch] = useState('');

  if (!campaigns || campaigns.length === 0) {
    return (
      <div style={{ padding: '24px', textAlign: 'center', color: '#94a3b8' }}>
        No campaign records found.
      </div>
    );
  }

  const filtered = campaigns.filter((c) =>
    c.name.toLowerCase().includes(search.toLowerCase()) ||
    c.channel.toLowerCase().includes(search.toLowerCase())
  );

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
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '14px' }}>
        <h3 style={{ margin: 0, fontSize: '1.1rem', fontWeight: '600' }}>
          Campaign Portfolio Records ({campaigns.length})
        </h3>
        <input
          type="text"
          placeholder="Search campaigns..."
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          style={{
            background: '#1e293b',
            color: '#f8fafc',
            border: '1px solid #475569',
            borderRadius: '6px',
            padding: '6px 12px',
            fontSize: '0.85rem',
            width: '200px',
          }}
        />
      </div>

      <div style={{ overflowX: 'auto' }}>
        <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '0.88rem' }}>
          <thead>
            <tr style={{ borderBottom: '1px solid #475569', color: '#94a3b8', textAlign: 'left' }}>
              <th style={{ padding: '10px 8px' }}>Campaign Name</th>
              <th style={{ padding: '10px 8px' }}>Channel</th>
              <th style={{ padding: '10px 8px' }}>Reporting date</th>
              <th style={{ padding: '10px 8px' }}>Spend</th>
              <th style={{ padding: '10px 8px' }}>Revenue</th>
              <th style={{ padding: '10px 8px' }}>ROI</th>
              <th style={{ padding: '10px 8px' }}>Leads</th>
              <th style={{ padding: '10px 8px' }}>Conv</th>
              <th style={{ padding: '10px 8px' }}>Type</th>
              <th style={{ padding: '10px 8px', textAlign: 'right' }}>Actions</th>
            </tr>
          </thead>
          <tbody>
            {filtered.length === 0 && <tr><td colSpan={10}>No campaigns match your search.</td></tr>}
            {filtered.map((c) => {
              const roi = c.spend > 0 ? (((c.revenue - c.spend) / c.spend) * 100).toFixed(1) : null;
              const isProfitable = Number(roi) > 0;
              return (
                <tr key={c.id} style={{ borderBottom: '1px solid rgba(255, 255, 255, 0.05)' }}>
                  <td style={{ padding: '10px 8px', fontWeight: '500', color: '#f8fafc' }}>{c.name}</td>
                  <td style={{ padding: '10px 8px', color: '#93c5fd' }}>{c.channel}</td>
                  <td style={{ padding: '10px 8px' }}>{c.reporting_date ?? 'Undated'}</td>
                  <td style={{ padding: '10px 8px' }}>${c.spend.toLocaleString()}</td>
                  <td style={{ padding: '10px 8px', color: '#86efac' }}>${c.revenue.toLocaleString()}</td>
                  <td style={{ padding: '10px 8px', color: isProfitable ? '#4ade80' : '#f87171', fontWeight: '600' }}>
                    {roi == null ? 'Unavailable (No spend yet)' : roi + '%'}
                  </td>
                  <td style={{ padding: '10px 8px' }}>{c.leads}</td>
                  <td style={{ padding: '10px 8px' }}>{c.conversions}</td>
                  <td style={{ padding: '10px 8px' }}>
                    <Badge variant={c.is_synthetic ? 'demo' : 'success'}>
                      {c.is_synthetic ? 'Demo' : 'My campaigns'}
                    </Badge>
                  </td>
                  <td style={{ padding: '10px 8px', textAlign: 'right' }}>
                    <button
                      onClick={() => onDelete(c.id)}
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
                      Delete
                    </button>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </div>
  );
}
export default CampaignTable;
