import React from 'react';

export function CampaignForm({ form, setForm, onSubmit, loading }) {
  const update = (key, val) => setForm((prev) => ({ ...prev, [key]: val }));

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
      <h3 style={{ margin: '0 0 16px 0', fontSize: '1.1rem', fontWeight: '600' }}>Add Real Campaign</h3>
      <form
        onSubmit={onSubmit}
        style={{
          display: 'grid',
          gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))',
          gap: '14px',
        }}
      >
        <label style={{ display: 'flex', flexDirection: 'column', gap: '6px', fontSize: '0.85rem', color: '#cbd5e1' }}>
          Campaign Name *
          <input
            required
            type="text"
            placeholder="e.g. Q4 Google Search"
            value={form.name}
            onChange={(e) => update('name', e.target.value)}
            style={{
              background: '#1e293b',
              color: '#f8fafc',
              border: '1px solid #475569',
              borderRadius: '6px',
              padding: '8px 10px',
            }}
          />
        </label>

        <label style={{ display: 'flex', flexDirection: 'column', gap: '6px', fontSize: '0.85rem', color: '#cbd5e1' }}>
          Channel *
          <select
            value={form.channel}
            onChange={(e) => update('channel', e.target.value)}
            style={{
              background: '#1e293b',
              color: '#f8fafc',
              border: '1px solid #475569',
              borderRadius: '6px',
              padding: '8px 10px',
            }}
          >
            <option value="Search">Search</option>
            <option value="Email">Email</option>
            <option value="Social">Social</option>
            <option value="Display">Display</option>
            <option value="Direct">Direct</option>
            <option value="Affiliate">Affiliate</option>
          </select>
        </label>

        <label style={{ display: 'flex', flexDirection: 'column', gap: '6px', fontSize: '0.85rem', color: '#cbd5e1' }}>
          Spend ($)
          <input
            type="number"
            min="0"
            step="0.01"
            value={form.spend}
            onChange={(e) => update('spend', Number(e.target.value))}
            style={{
              background: '#1e293b',
              color: '#f8fafc',
              border: '1px solid #475569',
              borderRadius: '6px',
              padding: '8px 10px',
            }}
          />
        </label>

        <label style={{ display: 'flex', flexDirection: 'column', gap: '6px', fontSize: '0.85rem', color: '#cbd5e1' }}>
          Revenue ($)
          <input
            type="number"
            min="0"
            step="0.01"
            value={form.revenue}
            onChange={(e) => update('revenue', Number(e.target.value))}
            style={{
              background: '#1e293b',
              color: '#f8fafc',
              border: '1px solid #475569',
              borderRadius: '6px',
              padding: '8px 10px',
            }}
          />
        </label>

        <label style={{ display: 'flex', flexDirection: 'column', gap: '6px', fontSize: '0.85rem', color: '#cbd5e1' }}>
          Impressions
          <input
            type="number"
            min="0"
            value={form.impressions}
            onChange={(e) => update('impressions', Number(e.target.value))}
            style={{
              background: '#1e293b',
              color: '#f8fafc',
              border: '1px solid #475569',
              borderRadius: '6px',
              padding: '8px 10px',
            }}
          />
        </label>

        <label style={{ display: 'flex', flexDirection: 'column', gap: '6px', fontSize: '0.85rem', color: '#cbd5e1' }}>
          Clicks
          <input
            type="number"
            min="0"
            value={form.clicks}
            onChange={(e) => update('clicks', Number(e.target.value))}
            style={{
              background: '#1e293b',
              color: '#f8fafc',
              border: '1px solid #475569',
              borderRadius: '6px',
              padding: '8px 10px',
            }}
          />
        </label>

        <label style={{ display: 'flex', flexDirection: 'column', gap: '6px', fontSize: '0.85rem', color: '#cbd5e1' }}>
          Leads
          <input
            type="number"
            min="0"
            value={form.leads}
            onChange={(e) => update('leads', Number(e.target.value))}
            style={{
              background: '#1e293b',
              color: '#f8fafc',
              border: '1px solid #475569',
              borderRadius: '6px',
              padding: '8px 10px',
            }}
          />
        </label>

        <label style={{ display: 'flex', flexDirection: 'column', gap: '6px', fontSize: '0.85rem', color: '#cbd5e1' }}>
          Conversions
          <input
            type="number"
            min="0"
            value={form.conversions}
            onChange={(e) => update('conversions', Number(e.target.value))}
            style={{
              background: '#1e293b',
              color: '#f8fafc',
              border: '1px solid #475569',
              borderRadius: '6px',
              padding: '8px 10px',
            }}
          />
        </label>

        <label style={{ display: 'flex', flexDirection: 'column', gap: '6px', fontSize: '0.85rem' }}>
          Reporting date (optional)
          <input
            type="date"
            value={form.reporting_date ?? ''}
            onChange={(e) => update('reporting_date', e.target.value || null)}
          />
        </label>

        <div style={{ gridColumn: '1 / -1', marginTop: '8px' }}>
          <button
            type="submit"
            disabled={loading}
            style={{
              background: '#2563eb',
              color: '#ffffff',
              border: 0,
              padding: '10px 20px',
              borderRadius: '6px',
              fontWeight: '600',
              cursor: loading ? 'not-allowed' : 'pointer',
              opacity: loading ? 0.6 : 1,
            }}
          >
            {loading ? 'Saving Campaign...' : 'Save Campaign to Portfolio'}
          </button>
        </div>
      </form>
    </div>
  );
}
export default CampaignForm;
