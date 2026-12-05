import { useState } from 'react'
import { money, num, when } from '../ui'

export function AreaChart({ data }) {
  const [hover, setHover] = useState(null)
  const W = 800; const H = 220; const pad = 10
  const max = Math.max(...data.map((d) => d.revenue), 1)
  const x = (i) => pad + (i * (W - pad * 2)) / Math.max(data.length - 1, 1)
  const y = (v) => H - pad - (v / max) * (H - pad * 3)
  const line = data.map((d, i) => `${i ? 'L' : 'M'}${x(i)} ${y(d.revenue)}`).join('')
  const move = (e) => {
    const box = e.currentTarget.getBoundingClientRect()
    const i = Math.round((((e.clientX - box.left) / box.width) * W - pad) / ((W - pad * 2) / (data.length - 1)))
    setHover(Math.min(Math.max(i, 0), data.length - 1))
  }
  const point = hover == null ? null : data[hover]
  return (
    <div dir="ltr" className="chart">
      <p dir="rtl" className="muted">{point ? `${when(point.date, false)}: ${money(point.revenue)}` : `بیشینه روزانه: ${money(max === 1 ? 0 : max)}`}</p>
      <svg viewBox={`0 0 ${W} ${H}`} onPointerMove={move} onPointerLeave={() => setHover(null)} role="img" aria-label="نمودار فروش روزانه">
        <defs><linearGradient id="fill" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor="#D3BD91" stopOpacity=".4" /><stop offset="1" stopColor="#D3BD91" stopOpacity="0" />
        </linearGradient></defs>
        {[0, 0.5, 1].map((f) => <line key={f} x1={pad} x2={W - pad} y1={y(max * f)} y2={y(max * f)} stroke="#527568" strokeOpacity=".4" />)}
        <path d={`${line}L${x(data.length - 1)} ${H - pad}L${x(0)} ${H - pad}Z`} fill="url(#fill)" />
        <path d={line} fill="none" stroke="#D3BD91" strokeWidth="2" />
        {point && <><line x1={x(hover)} x2={x(hover)} y1={pad} y2={H - pad} stroke="#B8C8BF" strokeDasharray="4" />
          <circle cx={x(hover)} cy={y(point.revenue)} r="5" fill="#F8F7F2" /></>}
      </svg>
    </div>
  )
}

export function Bars({ data }) {
  const max = Math.max(...data.map((d) => d.value), 1)
  if (!data.length) return <p className="muted">هنوز فروشی ثبت نشده.</p>
  return data.map((d) => (
    <div className="bar" key={d.label}>
      <span>{d.label}</span><div><i style={{ width: `${(d.value * 100) / max}%` }} /></div><b>{num(d.value)}</b>
    </div>
  ))
}
