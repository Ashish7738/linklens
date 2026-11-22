const API_BASE = '/api';
const TOKEN_KEY = 'linklens_token';

function getToken() {
  return localStorage.getItem(TOKEN_KEY);
}

function setToken(token) {
  localStorage.setItem(TOKEN_KEY, token);
}

function clearToken() {
  localStorage.removeItem(TOKEN_KEY);
}

function requireAuth() {
  if (!getToken()) {
    window.location.href = 'index.html';
  }
}

function logout() {
  clearToken();
  window.location.href = 'index.html';
}

function esc(value) {
  const div = document.createElement('div');
  div.textContent = value == null ? '' : String(value);
  return div.innerHTML;
}

async function api(path, options = {}) {
  const { method = 'GET', body, raw = false } = options;
  const headers = {};
  if (body !== undefined) headers['Content-Type'] = 'application/json';
  const token = getToken();
  if (token) headers['Authorization'] = 'Bearer ' + token;

  const response = await fetch(API_BASE + path, {
    method,
    headers,
    body: body !== undefined ? JSON.stringify(body) : undefined,
  });

  if (response.status === 401 && !path.startsWith('/auth/')) {
    clearToken();
    window.location.href = 'index.html';
    throw new Error('Session expired. Please log in again.');
  }

  if (raw) {
    if (!response.ok) throw new Error('Request failed (' + response.status + ')');
    return response;
  }

  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    throw new Error(data.message || data.error || 'Request failed (' + response.status + ')');
  }
  return data;
}
