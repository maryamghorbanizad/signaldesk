import { useEffect, useState } from 'react'
import { api } from '../api'
import { TicketArt } from '../art'
import { Badge, CATEGORIES, Field, Loadable, Notice, formValues, go, money, num, useAction, useApi, useAuth, when } from '../ui'

export const EventCard = ({ event }) => (
  <a className="card event" href={`#/events/${event.id}`}>
    {event.cover_image
      ? <img src={event.cover_image} alt="" />
      : <TicketArt title={CATEGORIES[event.category]} sub={event.city} />}
    <div>
      <small>{when(event.start_datetime, false)} · {event.city || 'آنلاین'}</small>
      <h3>{event.title}</h3>
      <footer><b>{money(event.min_price)}</b><span>{num(event.remaining)} جای خالی</span></footer>
    </div>
  </a>
)

function Shelf({ title, path }) {
  const state = useApi(path)
  const list = state.data?.results ?? state.data
  if (!list?.length) return null
  return (
    <section className="wrap">
      <h2>{title}</h2>
      <div className="grid">{list.slice(0, 6).map((e) => <EventCard key={e.id} event={e} />)}</div>
    </section>
  )
}

export function Home() {
  const search = (e) => { const v = formValues(e); go(`/explore?q=${encodeURIComponent(v.q)}`) }
  return (
    <main className="home">
      <section className="hero">
        <div className="hero-text" dir="ltr">
          <p className="eyebrow">EVENT MANAGEMENT PLATFORM</p>
          <h1>Events that<br />matter.</h1>
          <p>Discover. Organize. Experience.</p>
          <a className="btn" href="#/explore">Explore Events ↗</a>
          <form className="search" onSubmit={search} dir="rtl">
            <input name="q" placeholder="نام رویداد را جست‌وجو کنید" aria-label="جست‌وجوی رویداد" />
            <button className="btn small">جست‌وجو</button>
          </form>
        </div>
        <div className="blob"><TicketArt /></div>
      </section>
      <section className="wrap features">
        {[['ساخت رویداد', 'از پیش‌نویس تا انتشار، با چند نوع بلیت.'],
          ['فروش امن', 'ظرفیت رزرو می‌شود و بیش‌فروشی رخ نمی‌دهد.'],
          ['ورود با QR', 'هر بلیت فقط یک بار پذیرفته می‌شود.'],
          ['تحلیل زنده', 'فروش، حضور و نرخ تبدیل در یک نگاه.']].map(([t, d]) => (
            <div key={t}><i>◆</i><h3>{t}</h3><p>{d}</p></div>
        ))}
      </section>
      <section className="wrap band">
        <h2>دسته‌بندی‌ها</h2>
        <div className="pills">
          {Object.entries(CATEGORIES).map(([v, l]) => <a key={v} href={`#/explore?category=${v}`}>{l}</a>)}
        </div>
      </section>
      <Shelf title="رویدادهای ویژه" path="/events/featured/" />
      <Shelf title="محبوب‌ترین‌ها" path="/events/popular/" />
      <Shelf title="نزدیک‌ترین‌ها" path="/events/?ordering=soon" />
    </main>
  )
}

export function Explore({ query }) {
  const [filters, setFilters] = useState(() => Object.fromEntries(query))
  const [page, setPage] = useState(1)
  const params = new URLSearchParams(Object.entries({ ...filters, page }).filter(([, v]) => v))
  const state = useApi(`/events/?${params}`)
  const submit = (e) => { setFilters(formValues(e)); setPage(1) }
  const d = (name) => ({ name, defaultValue: filters[name] ?? '' })
  return (
    <main className="wrap">
      <h1>کشف رویدادها</h1>
      <form className="filters card" onSubmit={submit}>
        <Field label="نام" {...d('q')} />
        <Field label="شهر یا محل" {...d('city')} />
        <Field label="دسته" {...d('category')} options={{ '': 'همه', ...CATEGORIES }} />
        <Field label="نوع" {...d('event_type')} options={{ '': 'همه', in_person: 'حضوری', online: 'آنلاین' }} />
        <Field label="هزینه" {...d('price')} options={{ '': 'همه', free: 'رایگان', paid: 'پولی' }} />
        <Field label="از تاریخ (میلادی)" type="date" {...d('date_from')} />
        <Field label="تا تاریخ (میلادی)" type="date" {...d('date_to')} />
        <Field label="مرتب‌سازی" {...d('ordering')}
          options={{ soon: 'نزدیک‌ترین', newest: 'جدیدترین', popular: 'محبوب‌ترین', price: 'ارزان‌ترین', '-price': 'گران‌ترین' }} />
        <button className="btn">اعمال فیلتر</button>
      </form>
      <Loadable state={state} empty="رویدادی با این فیلترها پیدا نشد.">
        {(list) => <div className="grid">{list.map((e) => <EventCard key={e.id} event={e} />)}</div>}
      </Loadable>
      <div className="row">
        {state.data?.previous && <button className="btn ghost" onClick={() => setPage(page - 1)}>قبلی</button>}
        {state.data?.next && <button className="btn ghost" onClick={() => setPage(page + 1)}>بعدی</button>}
      </div>
    </main>
  )
}

function Buy({ event }) {
  const { user } = useAuth()
  const types = useApi(`/events/${event.id}/ticket-types/`)
  const [qty, setQty] = useState({})
  const [code, setCode] = useState('')
  const [state, run] = useAction()
  const list = (types.data ?? []).filter((t) => t.is_active)
  const items = list.filter((t) => qty[t.id] > 0).map((t) => ({ ticket_type: t.id, quantity: Number(qty[t.id]) }))
  const total = list.reduce((sum, t) => sum + t.price * (qty[t.id] || 0), 0)
  const buy = () => {
    if (!user) return go('/login')
    return run(async () => {
      const order = await api('/orders/', { method: 'POST', body: { event: event.id, items, discount_code: code } })
      go(order.status === 'paid' ? '/tickets' : `/pay/${order.id}`)
    })
  }
  return (
    <aside className="card buy">
      <h2>خرید بلیت</h2>
      {event.status !== 'published' && <p className="muted">فروش این رویداد فعال نیست.</p>}
      {list.map((t) => (
        <div className="line" key={t.id}>
          <div><b>{t.name}</b><small>{money(t.price)} · {num(t.remaining)} باقی‌مانده</small></div>
          <input type="number" min="0" max={Math.min(t.max_per_user, t.remaining)} value={qty[t.id] ?? 0}
            aria-label={`تعداد ${t.name}`} onChange={(e) => setQty({ ...qty, [t.id]: Number(e.target.value) })} />
        </div>
      ))}
      <Field label="کد تخفیف" value={code} onChange={(e) => setCode(e.target.value)} />
      <p className="total">جمع پیش از تخفیف: <b>{money(total)}</b></p>
      <button className="btn wide" disabled={!items.length || state.busy || event.status !== 'published'} onClick={buy}>
        {user ? 'ثبت سفارش' : 'برای خرید وارد شوید'}
      </button>
      <Notice {...state} />
    </aside>
  )
}

export function EventDetail({ id }) {
  const { user } = useAuth()
  const state = useApi(`/events/${id}/`)
  const weather = useApi(`/events/${id}/weather/`)
  const [fav, run] = useAction()
  useEffect(() => { api(`/events/${id}/view/`, { method: 'POST' }).catch(() => {}) }, [id])
  const event = state.data
  if (!event) return <main className="wrap"><Loadable state={state}>{() => null}</Loadable></main>
  const point = event.latitude && event.longitude ? `${event.latitude},${event.longitude}` : null
  return (
    <main className="wrap detail">
      <article>
        {event.cover_image ? <img className="cover" src={event.cover_image} alt="" /> : <TicketArt title={event.title} sub={event.city} />}
        <div className="row"><Badge value={event.status} /><span>{CATEGORIES[event.category]}</span></div>
        <h1>{event.title}</h1>
        <p className="muted">{when(event.start_datetime)} تا {when(event.end_datetime)}</p>
        <p className="pre">{event.description}</p>
        {event.event_type === 'in_person' && (
          <div className="card">
            <h3>محل برگزاری</h3>
            <p>{event.venue_name} — {event.city} {event.address}</p>
            {point && <a href={`https://www.openstreetmap.org/?mlat=${event.latitude}&mlon=${event.longitude}#map=16/${event.latitude}/${event.longitude}`} target="_blank" rel="noreferrer">نمایش روی نقشه ({point})</a>}
          </div>
        )}
        {event.online_url && <a className="btn ghost" href={event.online_url} target="_blank" rel="noreferrer">ورود به جلسه آنلاین</a>}
        {weather.data?.available && (
          <div className="card">
            <h3>آب‌وهوای روز رویداد</h3>
            <p>بیشینه {num(weather.data.max)}° · کمینه {num(weather.data.min)}° · احتمال بارش {num(weather.data.rain)}٪</p>
          </div>
        )}
        <div className="card">
          <h3>برگزارکننده</h3>
          <a href={`#/organizers/${event.organizer.id}`}>{event.organizer.name}</a>
          <p className="muted">{event.organizer.description}</p>
        </div>
        {user && <button className="btn ghost" onClick={() => run(() => api('/favorites/', { method: 'POST', body: { event: event.id } }), 'ذخیره شد')}>♡ ذخیره رویداد</button>}
        <Notice {...fav} />
      </article>
      <Buy event={event} />
    </main>
  )
}

export function Organizer({ id }) {
  const org = useApi(`/organizations/${id}/public/`)
  const events = useApi(`/events/?organization=${id}`)
  return (
    <main className="wrap">
      <h1>{org.data?.name}</h1>
      <p className="muted">{org.data?.description}</p>
      <Loadable state={events} empty="رویداد فعالی ندارد.">
        {(list) => <div className="grid">{list.map((e) => <EventCard key={e.id} event={e} />)}</div>}
      </Loadable>
    </main>
  )
}

export const About = () => (
  <main className="wrap">
    <h1>درباره SignalDesk</h1>
    <p>سامانه یکپارچه مدیریت رویداد، فروش بلیت دیجیتال و کنترل ورود با QR.</p>
    <h2>تماس با ما</h2>
    <p dir="ltr">hello@signaldesk.example</p>
  </main>
)
