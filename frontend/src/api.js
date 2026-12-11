// Thin wrapper around the backend API. In dev, Vite proxies /api to :8000.
const BASE = import.meta.env.VITE_API_URL || ''

async function request(path, options = {}) {
  const res = await fetch(`${BASE}${path}`, {
    headers: { 'content-type': 'application/json' },
    ...options,
  })
  const body = await res.json().catch(() => ({}))
  if (!res.ok) throw new Error(body.detail || `Request failed (${res.status})`)
  return body
}

export const api = {
  health: () => request('/api/health'),
  profile: (handle) => request(`/api/profile/${encodeURIComponent(handle)}`),
  weaknesses: (handle) => request(`/api/weaknesses/${encodeURIComponent(handle)}`),
  practice: (handle) => request(`/api/practice/${encodeURIComponent(handle)}`),
  hintHistory: (handle) => request(`/api/hints/${encodeURIComponent(handle)}?limit=12`),
  hint: (payload) => request('/api/hint', { method: 'POST', body: JSON.stringify(payload) }),
  review: (handle, tag, outcome) =>
    request(`/api/practice/${encodeURIComponent(handle)}/review`, {
      method: 'POST',
      body: JSON.stringify({ tag, outcome }),
    }),
}

// Codeforces rank colours, so ratings look the way CF users expect.
export function rankColor(rating) {
  if (rating == null) return 'var(--muted)'
  if (rating < 1200) return '#9aa3ad'
  if (rating < 1400) return '#4fd06b'
  if (rating < 1600) return '#3ccfcf'
  if (rating < 1900) return '#5b8cff'
  if (rating < 2100) return '#c06bff'
  if (rating < 2400) return '#ffb454'
  return '#ff5b5b'
}
