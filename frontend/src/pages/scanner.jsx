import { useCallback, useEffect, useRef, useState } from 'react'
import jsQR from 'jsqr'
import { api } from '../api'
import { Field, Notice, formValues, num, useAction, useApi, when } from '../ui'

function Camera({ onToken }) {
  const video = useRef(null)
  const [error, setError] = useState('')
  useEffect(() => {
    let stream; let timer; let stopped = false
    const canvas = document.createElement('canvas')
    const read = () => {
      const v = video.current
      if (stopped || !v) return
      if (v.videoWidth) {
        canvas.width = v.videoWidth; canvas.height = v.videoHeight
        const ctx = canvas.getContext('2d', { willReadFrequently: true })
        ctx.drawImage(v, 0, 0)
        const found = jsQR(ctx.getImageData(0, 0, canvas.width, canvas.height).data, canvas.width, canvas.height)
        if (found?.data) { onToken(found.data); return }
      }
      timer = setTimeout(read, 200)
    }
    navigator.mediaDevices?.getUserMedia({ video: { facingMode: 'environment' } })
      .then((s) => {
        if (stopped) { s.getTracks().forEach((t) => t.stop()); return }
        stream = s; video.current.srcObject = s; read()
      })
      .catch(() => setError('دسترسی به دوربین ممکن نشد.'))
    if (!navigator.mediaDevices) setError('دوربین فقط روی localhost یا HTTPS کار می‌کند.')
    return () => { stopped = true; clearTimeout(timer); stream?.getTracks().forEach((t) => t.stop()) }
  }, [onToken])
  return <><video ref={video} autoPlay playsInline muted /><Notice error={error} /></>
}

function Live({ event, version }) {
  const state = useApi(`/checkin/event/${event}/live/`)
  const { reload } = state
  useEffect(() => { const t = setInterval(reload, 4000); return () => clearInterval(t) }, [reload])
  useEffect(() => { if (version) reload() }, [version, reload])
  const d = state.data
  if (!d) return null
  return (
    <div className="card live">
      <h3><i /> مانیتور زنده</h3>
      <div className="stats">
        <div className="stat"><b>{num(d.checked_in)}</b><small>وارد شده</small></div>
        <div className="stat"><b>{num(d.total)}</b><small>کل بلیت</small></div>
        <div className="stat"><b>{num(d.rate)}٪</b><small>نرخ حضور</small></div>
        <div className="stat"><b>{num(d.remaining)}</b><small>نیامده</small></div>
      </div>
      {d.recent.map((r) => <div className="line" key={r.at}><b>{r.attendee}</b><span>{r.type}</span><small>{when(r.at)}</small></div>)}
    </div>
  )
}

export default function Scanner() {
  const events = useApi('/checkin/events/')
  const [chosen, setChosen] = useState('')
  const [camera, setCamera] = useState(false)
  const [result, setResult] = useState(null)
  const [version, setVersion] = useState(0)
  const [state, run] = useAction()
  const event = chosen || events.data?.[0]?.id

  const send = useCallback((path, body) => run(async () => {
    setResult(await api(path, { method: 'POST', body })); setVersion((v) => v + 1)
  }), [event]) // eslint-disable-line react-hooks/exhaustive-deps
  const scanned = useCallback((token) => { setCamera(false); send('/checkin/scan/', { event, token }) }, [event, send])
  const manual = (e) => {
    const { value } = formValues(e)
    const isCode = value.trim().toUpperCase().startsWith('TK-')
    send(isCode ? '/checkin/manual/' : '/checkin/scan/',
      { event, [isCode ? 'code' : 'token']: value.trim() })
  }

  if (events.data && !events.data.length) return <p className="empty">رویداد منتشرشده‌ای برای پذیرش ندارید.</p>
  return (
    <div className="cols">
      <div className="card">
        <Field label="رویداد" value={event ?? ''} onChange={(e) => { setChosen(Number(e.target.value)); setResult(null) }}
          options={Object.fromEntries((events.data ?? []).map((e) => [e.id, e.title]))} />
        <button className="btn wide" disabled={!event} onClick={() => { setResult(null); setCamera(!camera) }}>
          {camera ? 'بستن دوربین' : result ? 'اسکن بعدی' : 'اسکن با دوربین'}
        </button>
        {camera && <Camera onToken={scanned} />}
        {result && (
          <div className={`result ${result.result}`} role="status">
            <b>{result.message}</b>
            {result.attendee && <p>{result.attendee} · {result.type}</p>}
            {result.checked_at && <small>ورود: {when(result.checked_at)}</small>}
          </div>
        )}
        <form onSubmit={manual}>
          <Field label="ورود دستی: کد بلیت (TK-…) یا توکن" name="value" required dir="ltr" />
          <button className="btn ghost" disabled={!event}>بررسی</button>
        </form>
        <Notice {...state} />
      </div>
      {event && <Live key={event} event={event} version={version} />}
    </div>
  )
}
