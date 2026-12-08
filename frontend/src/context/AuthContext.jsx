import React, { createContext, useContext, useState, useEffect } from 'react';
import { apiRequest } from '../api/client';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(() => localStorage.getItem('username'));
  const [token, setToken] = useState(() => localStorage.getItem('access_token'));
  const [error, setError] = useState('');
  const [theme, setTheme] = useState(() => localStorage.getItem('theme') || 'dark');

  useEffect(() => {
    localStorage.setItem('theme', theme);
  }, [theme]);

  useEffect(() => {
    const handleExpired = () => {
      setUser(null);
      setToken(null);
      setError('Session expired. Please sign in again.');
    };
    window.addEventListener('auth:expired', handleExpired);
    return () => window.removeEventListener('auth:expired', handleExpired);
  }, []);

  const login = async (creds) => {
    setError('');
    const data = await apiRequest('/login', {
      method: 'POST',
      body: JSON.stringify(creds),
    });
    localStorage.setItem('access_token', data.access_token);
    localStorage.setItem('username', data.username);
    setToken(data.access_token);
    setUser(data.username);
    return data;
  };

  const signup = async (creds) => {
    setError('');
    const data = await apiRequest('/signup', {
      method: 'POST',
      body: JSON.stringify(creds),
    });
    localStorage.setItem('access_token', data.access_token);
    localStorage.setItem('username', data.username);
    setToken(data.access_token);
    setUser(data.username);
    return data;
  };

  const logout = () => {
    localStorage.removeItem('access_token');
    localStorage.removeItem('username');
    setUser(null);
    setToken(null);
  };

  const toggleTheme = () => {
    setTheme((prev) => (prev === 'dark' ? 'light' : 'dark'));
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        token,
        error,
        setError,
        login,
        signup,
        logout,
        theme,
        toggleTheme,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
}
