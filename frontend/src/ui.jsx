import { createContext, useCallback, useContext, useEffect, useState } from 'react'
import { api } from './api'

export const Auth = createContext({ user: null })
export const useAuth = () => useContext(Auth)
export const go = (path) => { location.hash = path }

export const money = (v) => (v === 0 ? 'رایگان' : v == null ? '—' : `${Number(v).toLocaleString('fa-IR')} تومان`)
export const num = (v) => Number(v ?? 0).toLocaleString('fa-IR')
export const when = (v, time = true) => v
  ? new Intl.DateTimeFormat('fa-IR', { dateStyle: 'long', ...(time && { timeStyle: 'short' }) }).format(new Date(v))
  : '—'

export const CATEGORIES = {
  technology: 'فناوری', business: 'کسب‌وکار', education: 'آموزش', science: 'علمی',
  art: 'هنر و فرهنگ', music: 'موسیقی', startup: 'استارتاپ', workshop: 'کارگاه',
}
export const STATUS = {
  draft: 'پیش‌نویس', pending: 'در انتظار', published: 'منتشرشده', ongoing: 'در حال برگزاری',
  completed: 'پایان‌یافته', cancelled: 'لغوشده', archived: 'بایگانی', paid: 'پرداخت‌شده',
  refunded: 'بازپرداخت‌شده', expired: 'منقضی', failed: 'ناموفق', valid: 'معتبر', used: 'استفاده‌شده',
}

export function useApi(path) {
  const [state, setState] = useState({ data: null, error: '', loading: Boolean(path) })
  const [tick, setTick] = useState(0)
  useEffect(() => {
    if (!path) return undefined
    let live = true
    setState((s) => ({ ...s, loading: true, error: '' }))
    api(path)
      .then((data) => live && setState({ data, error: '', loading: false }))
      .catch((e) => live && setState({ data: null, error: e.message, loading: false }))
    return () => { live = false }
  }, [path, tick])
  const reload = useCallback(() => setTick((t) => t + 1), [])
  return { ...state, reload }
}

/** Runs an action and keeps its busy / error / success state. */
export function useAction() {
  const [state, setState] = useState({ busy: false, error: '', done: '' })
  const run = async (fn, done = '') => {
    setState({ busy: true, error: '', done: '' })
    try { await fn(); setState({ busy: false, error: '', done }) }
    catch (e) { setState({ busy: false, error: e.message, done: '' }) }
  }
  return [state, run]
}

export const Notice = ({ error, done }) => (
  <>
    {error && <p className="notice bad" role="alert">{error}</p>}
    {done && <p className="notice good" role="status">{done}</p>}
  </>
)

export function Loadable({ state, empty = 'موردی نیست.', children }) {
  if (state.error) return <Notice error={state.error} />
  if (!state.data) return <p className="muted">در حال بارگذاری…</p>
  const list = state.data.results ?? state.data
  if (Array.isArray(list) && !list.length) return <p className="empty">{empty}</p>
  return children(list)
}

export const Badge = ({ value }) => <span className={`badge ${value}`}>{STATUS[value] ?? value}</span>

export function Field({ label, name, type = 'text', as, options, ...rest }) {
  return (
    <label className="field">
      <span>{label}</span>
      {as === 'textarea' ? <textarea name={name} rows="4" {...rest} />
        : options ? (
          <select name={name} {...rest}>
            {Object.entries(options).map(([v, l]) => <option key={v} value={v}>{l}</option>)}
          </select>
        ) : <input name={name} type={type} {...rest} />}
    </label>
  )
}

export const formValues = (e) => { e.preventDefault(); return Object.fromEntries(new FormData(e.target)) }
