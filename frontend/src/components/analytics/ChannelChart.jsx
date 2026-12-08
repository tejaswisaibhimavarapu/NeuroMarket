import React from 'react';
import { count, money, ratios, ratioValue } from './kpiFormat';
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  Legend,
  CartesianGrid,
} from 'recharts';

export function ChannelChart({ channelPerformance }) {
  if (!channelPerformance || Object.keys(channelPerformance).length === 0) {
    return (
      <div style={{ padding: '30px', textAlign: 'center', color: '#94a3b8' }}>
        No channel performance records available to display.
      </div>
    );
  }

  const data = Object.entries(channelPerformance).map(([channel, metrics]) => ({
    channel,
    Spend: metrics.spend,
    Revenue: metrics.revenue,
    Conversions: metrics.conversions,
  }));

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
          <strong style={{ display: 'block', marginBottom: '6px', fontSize: '0.95rem' }}>{label} Channel</strong>
          <div style={{ color: '#93c5fd' }}>Spend: ${p.Spend?.toLocaleString()}</div>
          <div style={{ color: '#86efac' }}>Revenue: ${p.Revenue?.toLocaleString()}</div>
          <div style={{ color: '#cbd5e1' }}>Conversions: {p.Conversions}</div>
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
      <h2 id="channel-comparison">Channel comparison</h2>
      <div className="channel-table-wrap">
        <table className="channel-table" aria-labelledby="channel-comparison">
          <thead>
            <tr>
              {['Channel', 'Spend', 'Revenue', 'Conversions', ...ratios.map(({ label }) => label)].map((label) => (
                <th key={label} scope="col">{label}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {Object.entries(channelPerformance).map(([channel, row]) => (
              <tr key={channel}>
                <th scope="row">{channel}</th>
                <td>{money(row.spend)}</td>
                <td>{money(row.revenue)}</td>
                <td>{count(row.conversions)}</td>
                {ratios.map((metric) => (
                  <td key={metric.key}>
                    <strong>{ratioValue(metric, row[metric.key])}</strong>
                    {row[metric.key] == null && <small>{metric.reason}</small>}
                    <small>{metric.basis(row)}</small>
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <div style={{ width: '100%', height: 300 }}>
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={data} margin={{ top: 10, right: 20, left: 0, bottom: 5 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#334155" opacity={0.6} />
            <XAxis dataKey="channel" stroke="#94a3b8" tick={{ fill: '#94a3b8', fontSize: 12 }} />
            <YAxis stroke="#94a3b8" tick={{ fill: '#94a3b8', fontSize: 12 }} />
            <Tooltip content={customTooltip} />
            <Legend wrapperStyle={{ fontSize: '0.85rem', color: '#cbd5e1' }} />
            <Bar dataKey="Spend" fill="#3b82f6" radius={[4, 4, 0, 0]} />
            <Bar dataKey="Revenue" fill="#10b981" radius={[4, 4, 0, 0]} />
          </BarChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}
export default ChannelChart;
