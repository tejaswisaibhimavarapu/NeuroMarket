import React from 'react';
import { money, ratioText, ratios } from './kpiFormat';
import {
  ResponsiveContainer,
  AreaChart,
  Area,
  XAxis,
  YAxis,
  Tooltip,
  Legend,
  CartesianGrid,
} from 'recharts';

export function CampaignTrends({ timeSeries }) {
  if (!timeSeries || timeSeries.length === 0) {
    return (
      <div style={{ padding: '30px', textAlign: 'center', color: '#94a3b8' }}>
        No dated campaigns in this view. Add a reporting date to show a trend point.
      </div>
    );
  }

  const customTooltip = ({ active, payload, label }) => {
    if (active && payload && payload.length) {
      const p = payload[0].payload;
      return (
        <div
          style={{
            background: '#1e293b',
            border: '1px solid #475569',
            padding: '12px',
            borderRadius: '8px',
            color: '#f8fafc',
            fontSize: '0.85rem',
            boxShadow: '0 4px 12px rgba(0,0,0,0.3)',
          }}
        >
          <strong>{label}</strong>
          <div>Spend {money(p.spend)}</div>
          <div>Revenue {money(p.revenue)}</div>
          <div>{p.conversions} conversions from {p.leads} leads</div>
          {ratios.map((metric) => (
            <div key={metric.key}>{metric.label} {ratioText(metric, p[metric.key])}</div>
          ))}
        </div>
      );
    }
    return null;
  };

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
        <h3 style={{ margin: 0, fontSize: '1.1rem', fontWeight: '600' }}>Campaign performance by reporting date</h3>
        <span style={{ fontSize: '0.8rem', color: '#94a3b8' }}>One point per date</span>
      </div>
      <div style={{ width: '100%', height: 300 }}>
        <ResponsiveContainer width="100%" height="100%">
          <AreaChart data={timeSeries} margin={{ top: 10, right: 20, left: 0, bottom: 5 }}>
            <defs>
              <linearGradient id="spendGrad" x1="0" y1="0" x2="0" y2="1">
                <stop offset="5%" stopColor="#3b82f6" stopOpacity={0.6} />
                <stop offset="95%" stopColor="#3b82f6" stopOpacity={0.0} />
              </linearGradient>
              <linearGradient id="revGrad" x1="0" y1="0" x2="0" y2="1">
                <stop offset="5%" stopColor="#10b981" stopOpacity={0.6} />
                <stop offset="95%" stopColor="#10b981" stopOpacity={0.0} />
              </linearGradient>
            </defs>
            <CartesianGrid strokeDasharray="3 3" stroke="#334155" opacity={0.6} />
            <XAxis dataKey="date" stroke="#94a3b8" tick={{ fill: '#94a3b8', fontSize: 11 }} />
            <YAxis stroke="#94a3b8" tick={{ fill: '#94a3b8', fontSize: 12 }} />
            <Tooltip content={customTooltip} />
            <Legend wrapperStyle={{ fontSize: '0.85rem', color: '#cbd5e1' }} />
            <Area type="monotone" dataKey="spend" name="Spend ($)" stroke="#3b82f6" fillOpacity={1} fill="url(#spendGrad)" dot />
            <Area type="monotone" dataKey="revenue" name="Revenue ($)" stroke="#10b981" fillOpacity={1} fill="url(#revGrad)" dot />
          </AreaChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}
export default CampaignTrends;
