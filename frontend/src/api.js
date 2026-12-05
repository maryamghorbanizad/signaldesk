const BASE = '/api/v1'
const store = {
  get: (k) => { try { return localStorage.getItem(k) } catch { return null } },
  set: (k, v) => { try { v ? localStorage.setItem(k, v) : localStorage.removeItem(k) } catch { /* private mode */ } },
}

export const hasSession = () => Boolean(store.get('refresh'))
export function setTokens(access, refresh) { store.set('access', access); store.set('refresh', refresh) }
export const getRefresh = () => store.get('refresh')

let refreshing = null // one shared refresh: tokens rotate, so parallel refreshes would log out
async function refresh() {
  refreshing ??= fetch(`${BASE}/auth/token/refresh/`, {
    method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ refresh: getRefresh() }),
  }).then(async (r) => {
    if (!r.ok) { setTokens(null, null); return false }
    const d = await r.json(); setTokens(d.access, d.refresh); return true
  }).finally(() => { refreshing = null })
  return refreshing
}

function message(data) {
  if (!data) return 'خطا در ارتباط با سرور'
  if (typeof data === 'string') return data
  if (Array.isArray(data)) return data.map(message).join('، ')
  return Object.values(data).map(message).join('، ')
}

export async function api(path, { method = 'GET', body, raw, retry = true } = {}) {
  const headers = {}
  const token = store.get('access')
  if (token) headers.Authorization = `Bearer ${token}`
  const isForm = body instanceof FormData
  if (body && !isForm) headers['Content-Type'] = 'application/json'
  const res = await fetch(BASE + path, { method, headers, body: isForm ? body : body && JSON.stringify(body) })
  if (res.status === 401 && retry && !path.startsWith('/auth/login')) {
    if (getRefresh() && await refresh()) return api(path, { method, body, raw, retry: false })
    setTokens(null, null)
    return api(path, { method, body, raw, retry: false })
  }
  if (raw && res.ok) return res.blob()
  const data = res.status === 204 ? null : await res.json().catch(() => null)
  if (!res.ok) throw new Error(message(data))
  return data
}

export const rows = (data) => data?.results ?? data ?? []
