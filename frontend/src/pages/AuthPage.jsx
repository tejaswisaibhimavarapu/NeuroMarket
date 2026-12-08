import React, { useState } from 'react';
import { useAuth } from '../context/AuthContext';
import { ErrorBanner } from '../components/common/Components';

export function AuthPage() {
  const { login, signup, error, setError, theme } = useAuth();
  const [isLogin, setIsLogin] = useState(true);
  const [creds, setCreds] = useState({ username: '', password: '' });
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!creds.username.trim() || !creds.password.trim()) {
      setError('Please provide both username and password.');
      return;
    }
    if (!isLogin && creds.password.length < 8) {
      setError('Password must be at least 8 characters long.');
      return;
    }
    setLoading(true);
    try {
      if (isLogin) {
        await login(creds);
      } else {
        await signup(creds);
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div
      style={{
        minHeight: '100vh',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        background: theme === 'dark' ? '#090d16' : '#f8fafc',
        color: theme === 'dark' ? '#f8fafc' : '#0f172a',
        padding: '20px',
      }}
    >
      <div
        style={{
          width: '100%',
          maxWidth: '400px',
          background: theme === 'dark' ? '#1e293b' : '#ffffff',
          border: theme === 'dark' ? '1px solid #334155' : '1px solid #e2e8f0',
          borderRadius: '16px',
          padding: '36px 32px',
          boxShadow: '0 10px 25px -5px rgba(0, 0, 0, 0.2)',
        }}
      >
        <div style={{ textAlign: 'center', marginBottom: '24px' }}>
          <div
            style={{
              width: '44px',
              height: '44px',
              borderRadius: '12px',
              background: 'linear-gradient(135deg, #2563eb, #7c3aed)',
              display: 'inline-flex',
              alignItems: 'center',
              justifyContent: 'center',
              color: '#fff',
              fontWeight: 'bold',
              fontSize: '1.4rem',
              marginBottom: '12px',
            }}
          >
            N
          </div>
          <h2 style={{ margin: '0 0 6px 0', fontSize: '1.4rem', fontWeight: '700' }}>
            {isLogin ? 'Welcome to NeuroMarket' : 'Create an Account'}
          </h2>
          <p style={{ margin: 0, fontSize: '0.85rem', color: '#94a3b8' }}>
            Campaign performance and lead prioritization
          </p>
        </div>

        <ErrorBanner message={error} onDismiss={() => setError('')} />

        <form onSubmit={handleSubmit} style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
          <label style={{ display: 'flex', flexDirection: 'column', gap: '6px', fontSize: '0.85rem', color: '#cbd5e1' }}>
            Username
            <input
              type="text"
              required
              placeholder="e.g. alex_growth"
              value={creds.username}
              onChange={(e) => setCreds({ ...creds, username: e.target.value })}
              style={{
                background: theme === 'dark' ? '#0f172a' : '#f1f5f9',
                color: theme === 'dark' ? '#f8fafc' : '#0f172a',
                border: '1px solid #475569',
                borderRadius: '8px',
                padding: '10px 12px',
                fontSize: '0.9rem',
              }}
            />
          </label>

          <label style={{ display: 'flex', flexDirection: 'column', gap: '6px', fontSize: '0.85rem', color: '#cbd5e1' }}>
            Password {isLogin ? '' : '(8+ characters)'}
            <input
              type="password"
              required
              placeholder="••••••••"
              value={creds.password}
              onChange={(e) => setCreds({ ...creds, password: e.target.value })}
              style={{
                background: theme === 'dark' ? '#0f172a' : '#f1f5f9',
                color: theme === 'dark' ? '#f8fafc' : '#0f172a',
                border: '1px solid #475569',
                borderRadius: '8px',
                padding: '10px 12px',
                fontSize: '0.9rem',
              }}
            />
          </label>

          <button
            type="submit"
            disabled={loading}
            style={{
              background: '#2563eb',
              color: '#ffffff',
              border: 0,
              padding: '12px',
              borderRadius: '8px',
              fontWeight: '600',
              fontSize: '0.95rem',
              cursor: loading ? 'not-allowed' : 'pointer',
              opacity: loading ? 0.7 : 1,
              marginTop: '6px',
            }}
          >
            {loading ? 'Authenticating...' : isLogin ? 'Sign In' : 'Register Account'}
          </button>
        </form>

        <div style={{ textAlign: 'center', marginTop: '20px', fontSize: '0.85rem', color: '#94a3b8' }}>
          {isLogin ? "Don't have an account? " : 'Already have an account? '}
          <button
            onClick={() => {
              setError('');
              setIsLogin(!isLogin);
            }}
            style={{
              background: 'transparent',
              border: 0,
              color: '#60a5fa',
              cursor: 'pointer',
              fontWeight: '600',
              padding: 0,
            }}
          >
            {isLogin ? 'Create one now' : 'Sign in'}
          </button>
        </div>
      </div>
    </div>
  );
}
export default AuthPage;
