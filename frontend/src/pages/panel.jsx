import { useState } from 'react'
import { api, rows } from '../api'
import { Badge, CATEGORIES, Field, Loadable, Notice, formValues, go, money, num, useAction, useApi, useAuth, when } from '../ui'
import { AreaChart, Bars } from './charts'
import Scanner from './scanner'

const ROLES = { manager: 'مدیر', sales: 'فروش', content: 'محتوا', checkin: 'پذیرش' }
const ALL_ROLES = { owner: 'مالک', ...ROLES }
/* Menu visibility only; the server enforces the same table on every request. */
const MENU = [
  ['', 'نمای کلی', ['owner', 'manager', 'sales']],
  ['events', 'رویدادهای من', ['owner', 'manager', 'sales', 'content']],
  ['attendees', 'شرکت‌کنندگان', ['owner', 'manager', 'sales']],
  ['discounts', 'کدهای تخفیف', ['owner', 'manager', 'sales']],
  ['team', 'اعضای تیم', ['owner']],
  ['checkin', 'کنترل ورود', ['owner', 'manager', 'checkin']],
]

function Stat({ label, value }) {
  return <div className="card stat"><small>{label}</small><b>{value}</b></div>
}

function Overview({ org }) {
  const state = useApi(`/analytics/overview/?organization=${org}`)
  const d = state.data
  if (!d) return <Loadable state={state}>{() => null}</Loadable>
  return (
    <>
      <div className="stats">
        <Stat label="درآمد کل" value={money(d.revenue)} />
        <Stat label="بلیت فروخته‌شده" value={num(d.tickets_sold)} />
        <Stat label="رویدادهای فعال / کل" value={`${num(d.active_events)} / ${num(d.events)}`} />
        <Stat label="ثبت‌نام‌کنندگان" value={num(d.registrants)} />
        <Stat label="حاضرشده‌ها" value={`${num(d.checked_in)} (${num(d.attendance_rate)}٪)`} />
        <Stat label="تکمیل ظرفیت" value={`${num(d.fill_rate)}٪`} />
        <Stat label="نرخ تبدیل" value={`${num(d.conversion_rate)}٪`} />
        <Stat label="سفارش موفق" value={num(d.orders)} />
      </div>
      <div className="card"><h3>فروش روزانه (۳۰ روز اخیر)</h3><AreaChart data={d.sales_by_day} /></div>
      <div className="cols">
        <div className="card"><h3>مقایسه انواع بلیت</h3>
          <Bars data={d.ticket_types.map((t) => ({ label: t.ticket_type__name, value: t.quantity }))} /></div>
        <div className="card"><h3>آخرین سفارش‌ها</h3>
          {d.latest_orders.map((o) => <div className="line" key={o.number}><div><b>{o.event}</b><small>{when(o.at, false)}</small></div><span>{money(o.total)}</span></div>)}
        </div>
        <div className="card"><h3>رویدادهای آینده</h3>
          {d.upcoming.map((e) => <div className="line" key={e.id}><b>{e.title}</b><small>{when(e.start_datetime, false)}</small></div>)}
        </div>
        <div className="card"><h3>کدهای تخفیف</h3>
          {d.discounts.map((c) => <div className="line" key={c.code}><b dir="ltr">{c.code}</b><span>{num(c.used_count)} استفاده</span></div>)}
        </div>
      </div>
    </>
  )
}

function Events({ org }) {
  const state = useApi(`/events/?mine=1&organization=${org}&ordering=newest&page_size=100`)
  const [action, run] = useAction()
  const act = (event, verb, label) => {
    if (verb !== 'publish' && !window.confirm(`${label}: ${event.title}؟`)) return
    run(async () => { await api(`/events/${event.id}/${verb}/`, { method: 'POST' }); state.reload() }, 'انجام شد')
  }
  return (
    <>
      <a className="btn" href="#/panel/events/new">+ ایجاد رویداد</a>
      <Notice {...action} />
      <Loadable state={state} empty="هنوز رویدادی نساخته‌اید.">
        {(list) => list.map((e) => (
          <div className="card line" key={e.id}>
            <div><b>{e.title}</b><small>{when(e.start_datetime)}</small></div>
            <Badge value={e.status} />
            <a href={`#/events/${e.id}`}>مشاهده</a>
            <a href={`#/panel/events/${e.id}`}>ویرایش و بلیت‌ها</a>
            {e.status === 'draft' && <button className="btn small" onClick={() => act(e, 'publish', 'انتشار')}>انتشار</button>}
            {['draft', 'pending', 'published', 'ongoing'].includes(e.status) && <button className="btn ghost small" onClick={() => act(e, 'cancel', 'لغو رویداد')}>لغو</button>}
            {['completed', 'cancelled'].includes(e.status) && <button className="btn ghost small" onClick={() => act(e, 'archive', 'بایگانی')}>بایگانی</button>}
          </div>
        ))}
      </Loadable>
    </>
  )
}

const local = (iso) => {
  if (!iso) return ''
  const d = new Date(iso)
  return new Date(d - d.getTimezoneOffset() * 60000).toISOString().slice(0, 16)
}

function EventForm({ org, event }) {
  const [state, run] = useAction()
  const save = (e) => {
    e.preventDefault()
    const body = new FormData(e.target)
    for (const name of ['start_datetime', 'end_datetime', 'registration_deadline']) {
      const v = body.get(name)
      if (v) body.set(name, new Date(v).toISOString())
    }
    if (!body.get('cover_image')?.size) body.delete('cover_image')
    if (!event) body.set('organization', org)
    run(async () => {
      const saved = await api(event ? `/events/${event.id}/` : '/events/', { method: event ? 'PATCH' : 'POST', body })
      if (!event) go(`/panel/events/${saved.id}`)
    }, 'ذخیره شد')
  }
  const d = (name) => ({ name, defaultValue: event?.[name] ?? '' })
  const dt = (name) => ({ name, type: 'datetime-local', defaultValue: local(event?.[name]) })
  return (
    <form className="card form-grid" onSubmit={save}>
      <Field label="عنوان" required {...d('title')} />
      <Field label="دسته" options={CATEGORIES} {...d('category')} />
      <Field label="نوع" options={{ in_person: 'حضوری', online: 'آنلاین' }} {...d('event_type')} />
      <Field label="ظرفیت" type="number" min="1" required {...d('capacity')} />
      <Field label="شروع" required {...dt('start_datetime')} />
      <Field label="پایان" required {...dt('end_datetime')} />
      <Field label="مهلت ثبت‌نام" {...dt('registration_deadline')} />
      <Field label="شهر" {...d('city')} />
      <Field label="نام محل" {...d('venue_name')} />
      <Field label="نشانی" {...d('address')} />
      <Field label="عرض جغرافیایی" type="number" step="0.000001" {...d('latitude')} />
      <Field label="طول جغرافیایی" type="number" step="0.000001" {...d('longitude')} />
      <Field label="لینک جلسه آنلاین" type="url" {...d('online_url')} />
      <Field label="پوستر" name="cover_image" type="file" accept="image/*" />
      <Field label="توضیحات" as="textarea" required {...d('description')} />
      <button className="btn" disabled={state.busy}>ذخیره</button>
      <Notice {...state} />
    </form>
  )
}

function TicketTypes({ eventId }) {
  const state = useApi(`/events/${eventId}/ticket-types/`)
  const [action, run] = useAction()
  const add = (e) => {
    const form = e.target
    const body = formValues(e)
    run(async () => {
      await api(`/events/${eventId}/ticket-types/`, { method: 'POST', body }); form.reset(); state.reload()
    }, 'اضافه شد')
  }
  const change = (t, body) => run(async () => {
    await api(`/ticket-types/${t.id}/`, { method: body ? 'PATCH' : 'DELETE', body }); state.reload()
  })
  return (
    <div className="card">
      <h3>انواع بلیت</h3>
      <Loadable state={state} empty="برای انتشار حداقل یک نوع بلیت لازم است.">
        {(list) => list.map((t) => (
          <div className="line" key={t.id}>
            <div><b>{t.name}</b><small>{money(t.price)} · {num(t.sold_count)} از {num(t.capacity)} فروخته‌شده</small></div>
            <button className="btn ghost small" onClick={() => change(t, { is_active: !t.is_active })}>{t.is_active ? 'توقف فروش' : 'فعال‌سازی'}</button>
            <button className="btn ghost small" onClick={() => change(t)}>حذف</button>
          </div>
        ))}
      </Loadable>
      <form className="form-grid" onSubmit={add}>
        <Field label="نام (مثلاً VIP)" name="name" required />
        <Field label="قیمت (تومان)" name="price" type="number" min="0" required />
        <Field label="ظرفیت" name="capacity" type="number" min="1" required />
        <Field label="سقف هر کاربر" name="max_per_user" type="number" min="1" defaultValue="5" />
        <button className="btn">افزودن بلیت</button>
      </form>
      <Notice {...action} />
    </div>
  )
}

function EditEvent({ org, id }) {
  const state = useApi(`/events/${id}/`)
  if (!state.data) return <Loadable state={state}>{() => null}</Loadable>
  return <><TicketTypes eventId={id} /><EventForm org={org} event={state.data} /></>
}

function Attendees({ org }) {
  const state = useApi(`/analytics/attendees/?organization=${org}`)
  const [action, run] = useAction()
  const download = () => run(async () => {
    const blob = await api(`/analytics/export/?organization=${org}`, { raw: true })
    const a = document.createElement('a')
    a.href = URL.createObjectURL(blob); a.download = 'attendees.csv'; a.click()
    URL.revokeObjectURL(a.href)
  })
  return (
    <>
      <button className="btn" onClick={download}>خروجی Excel (CSV)</button>
      <Notice {...action} />
      <Loadable state={state} empty="هنوز کسی ثبت‌نام نکرده.">
        {(list) => (
          <div className="card table"><table>
            <thead><tr><th>نام</th><th>ایمیل</th><th>رویداد</th><th>بلیت</th><th>کد</th><th>وضعیت</th></tr></thead>
            <tbody>{list.map((t) => (
              <tr key={t.code}><td>{t.name}</td><td dir="ltr">{t.email}</td><td>{t.event}</td><td>{t.type}</td><td dir="ltr">{t.code}</td><td><Badge value={t.status} /></td></tr>
            ))}</tbody>
          </table></div>
        )}
      </Loadable>
    </>
  )
}

function Discounts({ org }) {
  const state = useApi('/discounts/?page_size=100')
  const [action, run] = useAction()
  const add = (e) => {
    const form = e.target
    const v = formValues(e)
    const body = { ...v, organization: org, usage_limit: v.usage_limit || null }
    run(async () => { await api('/discounts/', { method: 'POST', body }); form.reset(); state.reload() }, 'ساخته شد')
  }
  return (
    <>
      <form className="card form-grid" onSubmit={add}>
        <Field label="کد" name="code" required dir="ltr" />
        <Field label="نوع" name="discount_type" options={{ percent: 'درصدی', fixed: 'مبلغ ثابت' }} />
        <Field label="مقدار" name="discount_value" type="number" min="1" required />
        <Field label="سقف استفاده" name="usage_limit" type="number" min="1" />
        <button className="btn">ساخت کد</button>
        <Notice {...action} />
      </form>
      <Loadable state={state}>
        {(list) => list.filter((c) => c.organization === org).map((c) => (
          <div className="card line" key={c.id}>
            <b dir="ltr">{c.code}</b>
            <span>{c.discount_type === 'percent' ? `${num(c.discount_value)}٪` : money(c.discount_value)}</span>
            <span>{num(c.used_count)} استفاده</span>
          </div>
        ))}
      </Loadable>
    </>
  )
}

function Team({ org }) {
  const state = useApi(`/organizations/${org}/members/`)
  const [action, run] = useAction()
  const add = (e) => {
    const body = formValues(e)
    run(async () => { await api(`/organizations/${org}/members/`, { method: 'POST', body }); state.reload() }, 'ذخیره شد')
  }
  const remove = (m) => window.confirm(`حذف ${m.email}؟`) && run(async () => {
    await api(`/organizations/${org}/members/${m.user_id}/`, { method: 'DELETE' }); state.reload()
  })
  return (
    <>
      <form className="card form-grid" onSubmit={add}>
        <Field label="ایمیل کاربر ثبت‌نام‌شده" name="email" type="email" required dir="ltr" />
        <Field label="نقش" name="role" options={ROLES} />
        <button className="btn">افزودن یا تغییر نقش</button>
        <Notice {...action} />
      </form>
      <Loadable state={state}>
        {(list) => list.map((m) => (
          <div className="card line" key={m.user_id}>
            <div><b>{m.name}</b><small dir="ltr">{m.email}</small></div>
            <span>{ALL_ROLES[m.role]}</span>
            {m.role !== 'owner' && <button className="btn ghost small" onClick={() => remove(m)}>حذف</button>}
          </div>
        ))}
      </Loadable>
    </>
  )
}

function NewOrganization() {
  const { loadUser } = useAuth()
  const [state, run] = useAction()
  const submit = (e) => {
    const body = formValues(e)
    run(async () => { await api('/organizations/', { method: 'POST', body }); await loadUser() })
  }
  return (
    <main className="wrap narrow">
      <a href="#/">← بازگشت</a>
      <h1>سازمان خود را بسازید</h1>
      <form className="card" onSubmit={submit}>
        <Field label="نام سازمان" name="name" required />
        <Field label="توضیح" name="description" as="textarea" />
        <button className="btn">ساخت سازمان</button><Notice {...state} />
      </form>
    </main>
  )
}

export default function Panel({ path }) {
  const { user, logout } = useAuth()
  const [chosen, setChosen] = useState(null)
  const memberships = rows(user.memberships)
  if (!memberships.length) return <NewOrganization />
  const current = memberships.find((m) => m.organization === chosen) ?? memberships[0]
  const org = current.organization
  const menu = MENU.filter(([, , roles]) => roles.includes(current.role))
  const [, , section = '', id] = path.split('/')
  const active = menu.find(([key]) => key === section) ?? menu[0]
  const key = active[0]

  let body
  if (key === '') body = <Overview key={org} org={org} />
  else if (key === 'events') {
    if (id === 'new') body = <EventForm org={org} />
    else if (id) body = <EditEvent key={id} org={org} id={id} />
    else body = <Events key={org} org={org} />
  } else if (key === 'attendees') body = <Attendees key={org} org={org} />
  else if (key === 'discounts') body = <Discounts key={org} org={org} />
  else if (key === 'team') body = <Team key={org} org={org} />
  else body = <Scanner />

  return (
    <div className="panel">
      <aside>
        <a className="brand" href="#/" dir="ltr">SignalDesk<i>.</i></a>
        {memberships.length > 1 && (
          <select value={org} onChange={(e) => { setChosen(Number(e.target.value)); go('/panel') }} aria-label="سازمان">
            {memberships.map((m) => <option key={m.organization} value={m.organization}>{m.name}</option>)}
          </select>
        )}
        <nav>
          {menu.map(([k, label]) => <a key={k} className={k === key ? 'on' : ''} href={`#/panel${k && `/${k}`}`}>{label}</a>)}
        </nav>
        <button className="link" onClick={logout}>خروج</button>
      </aside>
      <main>
        <header>
          <div><h1>خوش آمدی، <em>{user.first_name || user.email}</em></h1><p className="muted">{current.name} · {ALL_ROLES[current.role]}</p></div>
        </header>
        {body}
      </main>
    </div>
  )
}
