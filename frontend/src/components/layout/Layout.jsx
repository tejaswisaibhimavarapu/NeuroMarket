import React from 'react';
import { useAuth } from '../../context/AuthContext';

export function Sidebar({ currentTab, setCurrentTab, historyCount, onToggleHistory }) {
  const { theme, toggleTheme, logout } = useAuth();

  const navItems = [
    { id: 'Analytics', label: '📊 Campaign performance', desc: 'KPIs, charts & funnel' },
    { id: 'Leads', label: '🎯 Lead prioritization', desc: 'Score and next step' },
    { id: 'Knowledge', label: '📚 Knowledge Base', desc: 'Document-grounded RAG' },
    { id: 'Campaign', label: '🚀 Campaign Copilot', desc: 'Creative concepts & copy' },
    { id: 'Sales', label: '💼 Sales Pitch', desc: 'Objection handling & hook' },
    { id: 'Market', label: '🧭 Market SWOT', desc: 'Data-grounded strategy' },
  ];

  return (
    <aside
      style={{
        width: '260px',
        background: theme === 'dark' ? '#0f172a' : '#ffffff',
        borderRight: theme === 'dark' ? '1px solid #1e293b' : '1px solid #e2e8f0',
        display: 'flex',
        flexDirection: 'column',
        padding: '24px 16px',
        height: '100vh',
        boxSizing: 'border-box',
        position: 'sticky',
        top: 0,
      }}
    >
      <div style={{ display: 'flex', alignItems: 'center', gap: '10px', marginBottom: '28px', padding: '0 8px' }}>
        <div
          style={{
            width: '32px',
            height: '32px',
            borderRadius: '8px',
            background: 'linear-gradient(135deg, #2563eb, #7c3aed)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            color: '#fff',
            fontWeight: 'bold',
            fontSize: '1.1rem',
          }}
        >
          N
        </div>
        <div>
          <div style={{ fontWeight: '700', fontSize: '1.05rem', letterSpacing: '-0.02em', color: theme === 'dark' ? '#f8fafc' : '#0f172a' }}>
            NeuroMarket
          </div>
          <div style={{ fontSize: '0.7rem', color: '#94a3b8', textTransform: 'uppercase', letterSpacing: '0.05em' }}>
            Intelligence Suite
          </div>
        </div>
      </div>

      <nav style={{ display: 'flex', flexDirection: 'column', gap: '4px', flex: 1 }}>
        {navItems.map((item) => {
          const isActive = currentTab === item.id;
          return (
            <button
              key={item.id}
              onClick={() => setCurrentTab(item.id)}
              style={{
                display: 'flex',
                flexDirection: 'column',
                alignItems: 'flex-start',
                textAlign: 'left',
                padding: '10px 14px',
                borderRadius: '8px',
                border: 0,
                background: isActive ? '#2563eb' : 'transparent',
                color: isActive ? '#ffffff' : theme === 'dark' ? '#94a3b8' : '#475569',
                cursor: 'pointer',
                transition: 'all 0.15s ease',
              }}
            >
              <span style={{ fontSize: '0.9rem', fontWeight: isActive ? '600' : '500' }}>{item.label}</span>
              <span style={{ fontSize: '0.7rem', color: isActive ? '#bfdbfe' : '#64748b', marginTop: '2px' }}>
                {item.desc}
              </span>
            </button>
          );
        })}
      </nav>

      <div style={{ display: 'flex', flexDirection: 'column', gap: '8px', borderTop: '1px solid rgba(255,255,255,0.08)', paddingTop: '16px' }}>
        <button
          onClick={onToggleHistory}
          style={{
            background: 'rgba(255,255,255,0.04)',
            border: '1px solid rgba(255,255,255,0.08)',
            color: theme === 'dark' ? '#cbd5e1' : '#334155',
            padding: '8px 12px',
            borderRadius: '6px',
            fontSize: '0.85rem',
            cursor: 'pointer',
            display: 'flex',
            justifyContent: 'space-between',
            alignItems: 'center',
          }}
        >
          <span>📜 Generation History</span>
          <span style={{ background: '#3b82f6', color: '#fff', padding: '1px 6px', borderRadius: '999px', fontSize: '0.75rem' }}>
            {historyCount}
          </span>
        </button>

        <button
          onClick={toggleTheme}
          style={{
            background: 'transparent',
            border: '1px solid rgba(255,255,255,0.08)',
            color: theme === 'dark' ? '#94a3b8' : '#475569',
            padding: '8px 12px',
            borderRadius: '6px',
            fontSize: '0.85rem',
            cursor: 'pointer',
          }}
        >
          {theme === 'dark' ? '☀️ Light Mode' : '🌙 Dark Mode'}
        </button>

        <button
          onClick={logout}
          style={{
            background: 'transparent',
            border: '1px solid #7f1d1d',
            color: '#f87171',
            padding: '8px 12px',
            borderRadius: '6px',
            fontSize: '0.85rem',
            cursor: 'pointer',
            fontWeight: '500',
          }}
        >
          Sign Out
        </button>
      </div>
    </aside>
  );
}

export function Header({ title, user }) {
  return (
    <header
      style={{
        display: 'flex',
        justifyContent: 'space-between',
        alignItems: 'center',
        marginBottom: '24px',
        paddingBottom: '16px',
        borderBottom: '1px solid rgba(255,255,255,0.06)',
      }}
    >
      <div>
        <h1 style={{ margin: 0, fontSize: '1.6rem', fontWeight: '700', letterSpacing: '-0.02em' }}>
          {title}
        </h1>
      </div>
      <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '6px', fontSize: '0.85rem', color: '#94a3b8' }}>
          <span style={{ width: '8px', height: '8px', borderRadius: '50%', background: '#10b981' }} />
          <span>Authenticated as <strong style={{ color: '#f8fafc' }}>{user}</strong></span>
        </div>
      </div>
    </header>
  );
}
