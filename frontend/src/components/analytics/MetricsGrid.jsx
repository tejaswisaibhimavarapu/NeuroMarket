import React from 'react';
import { count, money, ratios, ratioValue } from './kpiFormat';

export function MetricsGrid({ summary }) {
  const totals = Object.fromEntries(
    ['spend', 'revenue', 'conversions', 'impressions', 'clicks', 'leads']
      .map((field) => [field, summary['total_' + field]])
  );
  const cards = [
    { label: 'Spend', value: money(totals.spend) },
    { label: 'Revenue', value: money(totals.revenue) },
    { label: 'Conversions', value: count(totals.conversions) },
    ...ratios.map((metric) => ({
      label: metric.label,
      value: ratioValue(metric, summary[metric.key]),
      detail: summary[metric.key] == null ? metric.reason : metric.basis(totals),
    })),
  ];

  return (
    <dl className="campaign-kpis">
      {cards.map(({ label, value, detail }) => (
        <div key={label}>
          <dt>{label}</dt>
          <dd>{value}</dd>
          {detail && <dd className="kpi-detail">{detail}</dd>}
        </div>
      ))}
    </dl>
  );
}

export default MetricsGrid;
