import React from 'react';

export function Badge({ children, variant = 'default' }) {
  const getStyle = () => {
    switch (variant.toLowerCase()) {
      case 'hot':
      case 'high':
        return { background: '#ef4444', color: '#ffffff' };
      case 'warm':
      case 'medium':
        return { background: '#f59e0b', color: '#ffffff' };
      case 'cold':
      case 'low':
        return { background: '#3b82f6', color: '#ffffff' };
      case 'success':
        return { background: '#10b981', color: '#ffffff' };
      case 'warning':
        return { background: '#d97706', color: '#ffffff' };
      case 'demo':
        return { background: '#8b5cf6', color: '#ffffff' };
      default:
        return { background: '#475569', color: '#e2e8f0' };
    }
  };

  return (
    <span
      style={{
        display: 'inline-flex',
        alignItems: 'center',
        padding: '3px 10px',
        borderRadius: '9999px',
        fontSize: '0.75rem',
        fontWeight: '600',
        textTransform: 'uppercase',
        letterSpacing: '0.05em',
        ...getStyle(),
      }}
    >
      {children}
    </span>
  );
}

export function LoadingSpinner({ text = 'Processing request...' }) {
  return (
    <div style={{ display: 'flex', alignItems: 'center', gap: '10px', padding: '16px 0', color: '#94a3b8' }}>
      <div
        style={{
          width: '18px',
          height: '18px',
          border: '2px solid rgba(255,255,255,0.2)',
          borderTopColor: '#3b82f6',
          borderRadius: '50%',
          animation: 'spin 0.8s linear infinite',
        }}
      />
      <span>{text}</span>
    </div>
  );
}

export function ErrorBanner({ message, onDismiss }) {
  if (!message) return null;
  return (
    <div
      style={{
        background: '#991b1b',
        color: '#fef2f2',
        padding: '12px 16px',
        borderRadius: '8px',
        margin: '12px 0',
        display: 'flex',
        justifyContent: 'space-between',
        alignItems: 'center',
        fontSize: '0.9rem',
      }}
    >
      <span>{message}</span>
      {onDismiss && (
        <button
          onClick={onDismiss}
          style={{ background: 'transparent', border: 0, color: '#fef2f2', cursor: 'pointer', fontSize: '1.1rem' }}
        >
          ×
        </button>
      )}
    </div>
  );
}

export function EmptyState({ title, description, action }) {
  return (
    <div
      style={{
        padding: '40px 20px',
        textAlign: 'center',
        background: 'rgba(255,255,255,0.03)',
        border: '1px dashed #475569',
        borderRadius: '10px',
        margin: '20px 0',
      }}
    >
      <h3 style={{ margin: '0 0 8px 0', fontSize: '1.1rem' }}>{title}</h3>
      <p style={{ margin: '0 0 16px 0', color: '#94a3b8', fontSize: '0.9rem' }}>{description}</p>
      {action}
    </div>
  );
}
