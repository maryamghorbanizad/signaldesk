/* Original decorative artwork: layered paper-cut waves with leaves. */
const Leaf = ({ x, y, r, s = 1, fill }) => (
  <g transform={`translate(${x} ${y}) rotate(${r}) scale(${s})`} fill={fill}>
    <path d="M0 0C40-34 120-34 190 0C120 34 40 34 0 0Z" />
    <path d="M6 0H180" stroke="#0B211D" strokeWidth="2" opacity=".45" />
  </g>
)

export function PaperLeaves() {
  return (
    <svg className="paper" viewBox="0 0 400 600" preserveAspectRatio="xMidYMid slice" aria-hidden="true">
      <rect width="400" height="600" fill="#F8F7F2" />
      <path d="M400 0H70C150 120 10 190 80 300S60 480 20 600H400Z" fill="#E8E4D9" />
      <path d="M400 0H100C180 120 40 190 110 300S100 480 60 600H400Z" fill="#D3BD91" />
      <path d="M400 0H130C210 120 70 190 140 300S140 480 100 600H400Z" fill="#102B27" />
      <Leaf x={420} y={80} r={155} s={1.3} fill="#1B443B" />
      <Leaf x={430} y={170} r={190} s={1.5} fill="#527568" />
      <Leaf x={410} y={330} r={160} s={1.4} fill="#1B443B" />
      <Leaf x={440} y={430} r={200} s={1.2} fill="#527568" />
      <Leaf x={380} y={620} r={235} s={1.5} fill="#1B443B" />
      <Leaf x={260} y={640} r={260} s={1} fill="#B69B65" />
    </svg>
  )
}

export function TicketArt({ title = 'SignalDesk', sub = 'ADMIT ONE' }) {
  return (
    <div className="ticket-art" dir="ltr" aria-hidden="true">
      <svg viewBox="0 0 200 200">
        {[90, 68, 46, 24].map((r, i) => (
          <circle key={r} cx="100" cy="100" r={r} fill="none" stroke="#D3BD91" strokeOpacity={0.25 + i * 0.2} />
        ))}
        <circle cx="100" cy="100" r="7" fill="#D3BD91" />
      </svg>
      <strong>{title}</strong><span>{sub}</span>
    </div>
  )
}
