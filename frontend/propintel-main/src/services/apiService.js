/**
 * apiService.js
 *
 * Central API layer for PropIntel.
 * ALL backend communication flows through this file — never call fetch()
 * directly from a component or hook.
 *
 * Every request follows the dispatcher envelope:
 *   POST /api/v1/process/  →  { module, action, params }
 *
 * Auth tokens are read from localStorage and refreshed automatically
 * when a 401 is received.
 */

// In dev, VITE_API_URL is unset → relative URLs go through Vite proxy → Django
// In prod, set VITE_API_URL to your backend domain (e.g. https://api.propintel.com)
function normalizeBaseUrl(value) {
  if (!value || typeof value !== 'string') {
    return '';
  }

  return value.trim().replace(/\/+$/, '');
}

const BASE_URL = import.meta.env.DEV ? '' : normalizeBaseUrl(import.meta.env.VITE_API_URL);
const PROCESS_ENDPOINT = `${BASE_URL}/api/v1/process/`;
const TOKEN_ENDPOINT   = `${BASE_URL}/api/v1/auth/token/`;
const REFRESH_ENDPOINT = `${BASE_URL}/api/v1/auth/token/refresh/`;

// ── Token storage ─────────────────────────────────────────────────────────────

export const TokenStore = {
  getAccess:  () => localStorage.getItem('propintel_access'),
  getRefresh: () => localStorage.getItem('propintel_refresh'),
  set: (access, refresh) => {
    localStorage.setItem('propintel_access', access);
    if (refresh) localStorage.setItem('propintel_refresh', refresh);
  },
  clear: () => {
    localStorage.removeItem('propintel_access');
    localStorage.removeItem('propintel_refresh');
  },
};

// ── Low-level fetch wrapper ───────────────────────────────────────────────────

let _isRefreshing = false;
let _refreshQueue = [];

async function _flushRefreshQueue(token) {
  _refreshQueue.forEach(resolve => resolve(token));
  _refreshQueue = [];
}

async function _refreshAccessToken() {
  const refresh = TokenStore.getRefresh();
  if (!refresh) throw new Error('No refresh token — please log in again.');

  const res = await fetch(REFRESH_ENDPOINT, {
    method:  'POST',
    headers: { 'Content-Type': 'application/json' },
    body:    JSON.stringify({ refresh }),
  });

  if (!res.ok) {
    TokenStore.clear();
    throw new Error('Session expired. Please log in again.');
  }

  const data = await res.json();
  TokenStore.set(data.access, data.refresh ?? undefined);
  return data.access;
}

async function _fetch(url, options = {}, retry = true) {
  const access = TokenStore.getAccess();

  const headers = {
    'Content-Type': 'application/json',
    ...(access ? { Authorization: `Bearer ${access}` } : {}),
    ...options.headers,
  };

  const res = await fetch(url, { ...options, headers });

  // Auto-refresh on 401
  if (res.status === 401 && retry) {
    if (_isRefreshing) {
      // Queue this request until the refresh completes
      const newToken = await new Promise(resolve => _refreshQueue.push(resolve));
      return _fetch(url, options, false);
    }

    _isRefreshing = true;
    try {
      const newToken = await _refreshAccessToken();
      _flushRefreshQueue(newToken);
      return _fetch(url, options, false);
    } finally {
      _isRefreshing = false;
    }
  }

  return res;
}

// ── Core dispatcher call ──────────────────────────────────────────────────────

/**
 * Call the PropIntel dispatcher.
 *
 * @param {string} module   - e.g. "property", "risk_engine", "scraper"
 * @param {string} action   - e.g. "lookup", "calculate", "get_districts"
 * @param {object} params   - arbitrary params passed to the handler
 * @returns {Promise<object>} - the `data` field from the standard envelope
 * @throws {ApiError}
 */
export async function dispatch(module, action, params = {}) {
  const body = JSON.stringify({ module, action, params });

  let res;
  try {
    res = await _fetch(PROCESS_ENDPOINT, { method: 'POST', body });
  } catch (err) {
    throw new ApiError('Network error — check your connection.', 0, null);
  }

  let json;
  try {
    json = await res.json();
  } catch {
    throw new ApiError(`Server returned non-JSON (${res.status})`, res.status, null);
  }

  if (!res.ok || json.status === 'error') {
    throw new ApiError(
      json.message ?? `Request failed (${res.status})`,
      res.status,
      json.errors ?? null,
    );
  }

  return json.data;
}

// ── Auth helpers ──────────────────────────────────────────────────────────────

export async function login(username, password) {
  const res = await fetch(TOKEN_ENDPOINT, {
    method:  'POST',
    headers: { 'Content-Type': 'application/json' },
    body:    JSON.stringify({ username, password }),
  });

  const json = await res.json();
  if (!res.ok) {
    throw new ApiError(
      json.detail ?? 'Login failed. Check your credentials.',
      res.status,
      null,
    );
  }

  TokenStore.set(json.access, json.refresh);
  return json;
}

export function logout() {
  TokenStore.clear();
}

export function isAuthenticated() {
  return Boolean(TokenStore.getAccess());
}

// ── Health check ──────────────────────────────────────────────────────────────

export async function healthCheck() {
  const res = await fetch(`${BASE_URL}/api/v1/health/`);
  return res.ok;
}

// ── ApiError class ────────────────────────────────────────────────────────────

export class ApiError extends Error {
  constructor(message, status, errors) {
    super(message);
    this.name    = 'ApiError';
    this.status  = status;
    this.errors  = errors;
  }
}
