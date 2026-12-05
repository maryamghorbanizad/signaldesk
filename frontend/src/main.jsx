import { useCallback, useEffect, useState } from 'react'
import { createRoot } from 'react-dom/client'
import { api, getRefresh, hasSession, setTokens } from './api'
import { Auth, go, useAuth } from './ui'
import { About, EventDetail, Explore, Home, Organizer } from './pages/public'
import { Forgot, Login, Register, Reset, Verify } from './pages/auth'
import { Checkout, Favorites, Notifications, Orders, Profile, TicketDetail, Tickets } from './pages/account'
import Panel from './pages/panel'
import './styles.css'

const ROUTES = [
  ['/', Home], ['/explore', Explore], ['/events/:id', EventDetail], ['/organizers/:id', Organizer],
  ['/about', About], ['/login', Login], ['/register', Register], ['/forgot', Forgot],
  ['/reset', Reset], ['/verify', Verify],
  ['/tickets', Tickets, true], ['/tickets/:id', TicketDetail, true], ['/orders', Orders, true],
  ['/pay/:id', Checkout, true], ['/favorites', Favorites, true], ['/profile', Profile, true],
  ['/notifications', Notifications, true],
]

function match(pattern, path) {
  const a = pattern.split('/'); const b = path.split('/')
  if (a.length !== b.length) return null
  const params = {}
  for (let i = 0; i < a.length; i += 1) {
    if (a[i].startsWith(':')) params[a[i].slice(1)] = b[i]
    else if (a[i] !== b[i]) return null
  }
  return params
}

const useHash = () => {
  const [hash, setHash] = useState(location.hash)
  useEffect(() => {
    const on = () => { setHash(location.hash); window.scrollTo(0, 0) }
    addEventListener('hashchange', on)
    return () => removeEventListener('hashchange', on)
  }, [])
  return hash.slice(1) || '/'
}

function Header() {
  const { user, logout } = useAuth()
  return (
    <header className="top">
      <a className="brand" href="#/" dir="ltr">SignalDesk<i>.</i></a>
      <nav>
        <a href="#/explore">رویدادها</a>
        <a href="#/about">درباره و تماس</a>
        {user ? (
          <>
            <a href="#/tickets">بلیت‌های من</a>
            <a href="#/orders">سفارش‌ها</a>
            <a href="#/favorites">علاقه‌مندی‌ها</a>
            <a href="#/notifications">اعلان‌ها</a>
            <a href="#/profile">پروفایل</a>
            <button className="link" onClick={logout}>خروج</button>
            <a className="btn small" href="#/panel">پنل برگزارکننده</a>
          </>
        ) : (
          <>
            <a href="#/register">ثبت‌نام</a>
            <a className="btn small" href="#/login">ورود</a>
          </>
        )}
      </nav>
    </header>
  )
}

function App() {
  const full = useHash()
  const [path, search] = full.split('?')
  const query = new URLSearchParams(search)
  const [user, setUser] = useState(null)
  const [ready, setReady] = useState(!hasSession())

  const loadUser = useCallback(async () => {
    try { setUser(await api('/auth/me/')) } catch { setUser(null) } finally { setReady(true) }
  }, [])
  useEffect(() => { if (hasSession()) loadUser() }, [loadUser])

  const logout = async () => {
    try { await api('/auth/logout/', { method: 'POST', body: { refresh: getRefresh() } }) } catch { /* expired */ }
    setTokens(null, null); setUser(null); go('/')
  }

  if (!ready) return <p className="boot">SignalDesk…</p>

  let page
  if (path === '/panel' || path.startsWith('/panel/')) {
    page = user ? <Panel path={path} /> : <Login />
  } else {
    const found = ROUTES.map(([pattern, Page, guarded]) => ({ params: match(pattern, path), Page, guarded }))
      .find((r) => r.params)
    if (!found) page = <main className="wrap"><h1>صفحه پیدا نشد</h1><a href="#/">بازگشت</a></main>
    else if (found.guarded && !user) page = <Login />
    else page = <found.Page key={full} {...found.params} query={query} />
  }

  return (
    <Auth.Provider value={{ user, loadUser, logout }}>
      {!path.startsWith('/panel') && <Header />}
      {page}
    </Auth.Provider>
  )
}

createRoot(document.getElementById('root')).render(<App />)
