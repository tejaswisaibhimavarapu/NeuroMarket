const currency = new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD' });

export const money = (value) => currency.format(value);
export const count = (value) => value.toLocaleString('en-US');
export const percent = (value) => value + '%';

export const ratios = [
  { key: 'roi_percentage', label: 'ROI', format: percent, reason: 'No spend yet',
    basis: (row) => money(row.revenue - row.spend) + ' net return / ' + money(row.spend) + ' spend' },
  { key: 'cac', label: 'CAC', format: money, reason: 'No conversions yet',
    basis: (row) => money(row.spend) + ' spend / ' + count(row.conversions) + ' conversions' },
  { key: 'ctr', label: 'CTR', format: percent, reason: 'No impressions yet',
    basis: (row) => count(row.clicks) + ' clicks / ' + count(row.impressions) + ' impressions' },
  { key: 'conversion_rate', label: 'Lead-to-conversion rate', format: percent, reason: 'No leads yet',
    basis: (row) => count(row.conversions) + ' conversions / ' + count(row.leads) + ' leads' },
];

export function ratioValue(metric, value) {
  return value == null ? 'Unavailable' : metric.format(value);
}

export function ratioText(metric, value) {
  return value == null ? 'Unavailable (' + metric.reason + ')' : metric.format(value);
}
