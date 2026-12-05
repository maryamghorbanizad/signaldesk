import { api, setTokens } from '../api'
import { Badge, Field, Loadable, Notice, formValues, go, money, useAction, useApi, useAuth, when } from '../ui'
import { EventCard } from './public'

export function Tickets() {
  const state = useApi('/my-tickets/?page_size=100')
  return (
    <main className="wrap">
      <h1>بلیت‌های من</h1>
      <Loadable state={state} empty="هنوز بلیتی ندارید.">
        {(list) => (
          <div className="grid">
            {list.map((t) => (
              <a className="card" key={t.id} href={`#/tickets/${t.id}`}>
                <Badge value={t.status} /><h3>{t.event_title}</h3>
                <p>{t.type_name} · {when(t.event_start)}</p><small dir="ltr">{t.unique_code}</small>
              </a>
            ))}
          </div>
        )}
      </Loadable>
    </main>
  )
}

export function TicketDetail({ id }) {
  const { data: t, error } = useApi(`/tickets/${id}/`)
  return (
    <main className="wrap narrow">
      <Notice error={error} />
      {t && (
        <div className="card pass">
          <Badge value={t.status} />
          <h1>{t.event_title}</h1>
          <p>{t.type_name} · {when(t.event_start)} · {t.venue}</p>
          <img src={t.qr_image} alt="کد QR بلیت" />
          <b dir="ltr">{t.unique_code}</b>
          <a className="btn" href={t.qr_image} download={`${t.unique_code}.png`}>دریافت تصویر QR</a>
          <details><summary>توکن متنی (برای اسکن دستی در دمو)</summary><code dir="ltr">{t.qr_token}</code></details>
        </div>
      )}
    </main>
  )
}

export function Orders() {
  const state = useApi('/orders/?page_size=100')
  const [action, run] = useAction()
  const cancel = (o) => window.confirm('سفارش لغو شود؟') && run(async () => {
    await api(`/orders/${o.id}/cancel/`, { method: 'POST' }); state.reload()
  }, 'سفارش لغو شد')
  return (
    <main className="wrap">
      <h1>سفارش‌های من</h1>
      <Notice {...action} />
      <Loadable state={state} empty="سفارشی ندارید.">
        {(list) => list.map((o) => (
          <div className="card line" key={o.id}>
            <div><b>{o.event_title}</b><small dir="ltr">{o.order_number}</small><small>{when(o.created_at)}</small></div>
            <b>{money(o.total_amount)}</b>
            <Badge value={o.status} />
            {o.status === 'pending' && <a className="btn small" href={`#/pay/${o.id}`}>پرداخت</a>}
            {['pending', 'paid'].includes(o.status) && <button className="btn ghost small" onClick={() => cancel(o)}>لغو</button>}
          </div>
        ))}
      </Loadable>
    </main>
  )
}

export function Checkout({ id }) {
  const { data: order, error } = useApi(`/orders/${id}/`)
  const [state, run] = useAction()
  const pay = (success) => run(async () => {
    const p = await api('/payments/initiate/', { method: 'POST', body: { order: Number(id) } })
    const result = await api('/payments/verify/', { method: 'POST', body: { authority: p.authority, success } })
    if (result.order_status !== 'paid') throw new Error('پرداخت ناموفق بود.')
    go('/tickets')
  })
  return (
    <main className="wrap narrow">
      <h1>درگاه آزمایشی</h1>
      <Notice error={error} />
      {order && (
        <div className="card">
          <h3>{order.event_title}</h3>
          {order.items.map((i) => <p key={i.ticket_type}>{i.name} × {i.quantity} — {money(i.total_price)}</p>)}
          {order.discount_amount > 0 && <p>تخفیف: {money(order.discount_amount)}</p>}
          <p className="total">مبلغ نهایی: <b>{money(order.total_amount)}</b></p>
          <p className="muted">ظرفیت تا {when(order.expires_at)} رزرو است. هیچ پول واقعی جابه‌جا نمی‌شود.</p>
          <div className="row">
            <button className="btn" disabled={state.busy || order.status !== 'pending'} onClick={() => pay(true)}>پرداخت موفق</button>
            <button className="btn ghost" disabled={state.busy || order.status !== 'pending'} onClick={() => pay(false)}>شبیه‌سازی خطا</button>
          </div>
          <Notice {...state} />
        </div>
      )}
    </main>
  )
}

export function Favorites() {
  const state = useApi('/favorites/')
  const remove = async (id) => { await api(`/favorites/${id}/`, { method: 'DELETE' }); state.reload() }
  return (
    <main className="wrap">
      <h1>علاقه‌مندی‌ها</h1>
      <Loadable state={state} empty="رویدادی ذخیره نکرده‌اید.">
        {(list) => (
          <div className="grid">
            {list.map((f) => (
              <div key={f.id}><EventCard event={f.event} />
                <button className="btn ghost small" onClick={() => remove(f.id)}>حذف</button></div>
            ))}
          </div>
        )}
      </Loadable>
    </main>
  )
}

export function Notifications() {
  const state = useApi('/notifications/?page_size=100')
  const read = async (path, method) => { await api(path, { method }); state.reload() }
  return (
    <main className="wrap">
      <h1>اعلان‌ها</h1>
      <button className="btn ghost small" onClick={() => read('/notifications/read-all/', 'POST')}>خواندن همه</button>
      <Loadable state={state} empty="اعلانی ندارید.">
        {(list) => list.map((n) => (
          <div className={`card ${n.is_read ? 'read' : ''}`} key={n.id}>
            <h3>{n.title}</h3><p className="pre">{n.message}</p><small>{when(n.created_at)}</small>
            {!n.is_read && <button className="link" onClick={() => read(`/notifications/${n.id}/read/`, 'PATCH')}>خواندم</button>}
          </div>
        ))}
      </Loadable>
    </main>
  )
}

export function Profile() {
  const { user, loadUser, logout } = useAuth()
  const [state, run] = useAction()
  const [pw, runPw] = useAction()
  const save = (e) => {
    e.preventDefault()
    const body = new FormData(e.target)
    if (!body.get('profile_image')?.size) body.delete('profile_image')
    run(async () => { await api('/auth/me/', { method: 'PATCH', body }); await loadUser() }, 'ذخیره شد')
  }
  const change = (e) => {
    const body = formValues(e)
    runPw(async () => {
      await api('/auth/password/change/', { method: 'POST', body })
      setTokens(null, null); await logout()
    })
  }
  const d = (name, label) => <Field label={label} name={name} defaultValue={user[name]} />
  return (
    <main className="wrap narrow">
      <h1>پروفایل</h1>
      <p dir="ltr" className="muted">{user.email} {user.email_verified ? '✓' : ''}</p>
      {user.profile_image && <img className="avatar" src={user.profile_image} alt="" />}
      <form className="card" onSubmit={save}>
        {d('first_name', 'نام')}{d('last_name', 'نام خانوادگی')}{d('phone_number', 'تلفن')}
        {d('company', 'شرکت / دانشگاه')}{d('job_title', 'سمت')}{d('city', 'شهر')}{d('website', 'وب‌سایت')}
        <Field label="درباره من" name="bio" as="textarea" defaultValue={user.bio} />
        <Field label="تصویر پروفایل" name="profile_image" type="file" accept="image/*" />
        <button className="btn">ذخیره</button><Notice {...state} />
      </form>
      <form className="card" onSubmit={change}>
        <h3>تغییر رمز</h3>
        <Field label="رمز فعلی" name="old_password" type="password" required />
        <Field label="رمز جدید" name="password" type="password" required minLength={8} />
        <button className="btn ghost">تغییر رمز</button><Notice {...pw} />
      </form>
    </main>
  )
}
