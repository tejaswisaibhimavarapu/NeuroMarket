const API_BASE = import.meta.env.VITE_API_URL || 'http://localhost:8000/api';

export function formatErrorDetail(detail) {
  if (!detail) return 'The server request failed.';
  if (typeof detail === 'string') return detail;
  if (Array.isArray(detail)) {
    return detail
      .map((item) => {
        const field = Array.isArray(item.loc) ? item.loc[item.loc.length - 1] : '';
        return field && field !== 'body' ? `${field}: ${item.msg}` : item.msg;
      })
      .join('; ');
  }
  if (Array.isArray(detail.errors)) {
    const shown = detail.errors
      .slice(0, 5)
      .map((item) => `row ${item.row}, ${item.field}: ${item.message}`)
      .join('; ');
    const extra = detail.errors.length > 5 ? ` (+${detail.errors.length - 5} more)` : '';
    return `${detail.message || 'Invalid request'} - ${shown}${extra}`;
  }
  return detail.message || 'The server request failed.';
}

export async function apiRequest(path, options = {}) {
  const token = localStorage.getItem('access_token');
  const headers = {
    ...(options.body instanceof FormData ? {} : { 'Content-Type': 'application/json' }),
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
    ...options.headers,
  };

  const response = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  });

  const data = await response.json().catch(() => ({}));
  const isAuthRequest = path === '/login' || path === '/signup';

  if (response.status === 401 && token && !isAuthRequest) {
    localStorage.removeItem('access_token');
    localStorage.removeItem('username');
    window.dispatchEvent(new Event('auth:expired'));
    throw new Error('Session expired. Please sign in again.');
  }

  if (!response.ok) {
    const error = new Error(formatErrorDetail(data.detail));
    error.detail = data.detail;
    throw error;
  }

  return data;
}

export default apiRequest;
