export default function HintHistory({ hints }) {
  if (!hints.length) return null
  return (
    <section className="card">
      <h3>Recent hints</h3>
      <ul className="history">
        {hints.map((h) => (
          <li key={h.id} className="small">
            <span className="mono key">{h.problem_key}</span>
            <span>{h.problem_name}</span>
            <span className="mono muted">L{h.level}</span>
            <span className="muted">{new Date(h.created_at * 1000).toLocaleString()}</span>
          </li>
        ))}
      </ul>
    </section>
  )
}
