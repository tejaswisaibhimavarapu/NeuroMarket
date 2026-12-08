import React from 'react';

export function AnalyticsFilters({ filters, setFilters, channels = [], invalidRange, onReset }) {
  const update = (key, val) => setFilters((prev) => ({ ...prev, [key]: val }));

  return (
    <div
      style={{
        background: 'rgba(255, 255, 255, 0.03)',
        border: '1px solid rgba(255, 255, 255, 0.07)',
        borderRadius: '10px',
        padding: '14px 18px',
        margin: '16px 0',
        display: 'flex',
        flexWrap: 'wrap',
        alignItems: 'center',
        gap: '14px',
      }}
    >
      <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
        <label style={{ fontSize: '0.85rem', color: '#94a3b8', fontWeight: '500' }} htmlFor="filter-channel">Channel</label>
        <select
          id="filter-channel"
          value={filters.channel || 'All'}
          onChange={(e) => update('channel', e.target.value)}
          style={{
            background: '#1e293b',
            color: '#f8fafc',
            border: '1px solid #475569',
            borderRadius: '6px',
            padding: '6px 10px',
            fontSize: '0.85rem',
          }}
        >
          <option value="All">All Channels</option>
          {channels.map((ch) => (
            <option key={ch} value={ch}>
              {ch}
            </option>
          ))}
        </select>
      </div>

      <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
        <label style={{ fontSize: '0.85rem', color: '#94a3b8', fontWeight: '500' }} htmlFor="filter-category">Performance</label>
        <select
          id="filter-category"
          value={filters.category || 'All'}
          onChange={(e) => update('category', e.target.value)}
          style={{
            background: '#1e293b',
            color: '#f8fafc',
            border: '1px solid #475569',
            borderRadius: '6px',
            padding: '6px 10px',
            fontSize: '0.85rem',
          }}
        >
          <option value="All">All Tiers</option>
          <option value="profitable">Profitable (ROI &gt; 0%)</option>
          <option value="break_even">Break-even (ROI = 0%)</option>
          <option value="loss">Unprofitable (ROI &lt; 0%)</option>
        </select>
      </div>

      <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
        <label style={{ fontSize: '0.85rem', color: '#94a3b8', fontWeight: '500' }} htmlFor="reporting-from">Reporting date from</label>
        <input
          type="date"
          id="reporting-from"
          aria-invalid={invalidRange}
          value={filters.startDate || ''}
          onChange={(e) => update('startDate', e.target.value)}
          style={{
            background: '#1e293b',
            color: '#f8fafc',
            border: '1px solid #475569',
            borderRadius: '6px',
            padding: '5px 8px',
            fontSize: '0.85rem',
          }}
        />
      </div>

      <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
        <label style={{ fontSize: '0.85rem', color: '#94a3b8', fontWeight: '500' }} htmlFor="reporting-to">Reporting date to</label>
        <input
          type="date"
          id="reporting-to"
          aria-invalid={invalidRange}
          value={filters.endDate || ''}
          onChange={(e) => update('endDate', e.target.value)}
          style={{
            background: '#1e293b',
            color: '#f8fafc',
            border: '1px solid #475569',
            borderRadius: '6px',
            padding: '5px 8px',
            fontSize: '0.85rem',
          }}
        />
      </div>

      <small style={{ flexBasis: '100%' }}>
        Undated rows count toward totals without a date filter. Date filters and trends use reporting dates only.
      </small>
      {invalidRange && <p role="alert">Reporting date start must be on or before the end date.</p>}
      {(filters.channel !== 'All' || filters.category !== 'All' || filters.startDate || filters.endDate) && (
        <button
          onClick={onReset}
          style={{
            background: 'transparent',
            border: '1px solid #64748b',
            color: '#cbd5e1',
            borderRadius: '6px',
            padding: '5px 10px',
            fontSize: '0.8rem',
            cursor: 'pointer',
            marginLeft: 'auto',
          }}
        >
          Reset Filters
        </button>
      )}
    </div>
  );
}
export default AnalyticsFilters;
