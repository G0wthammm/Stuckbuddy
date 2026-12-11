export default function StuckList({ problems, selected, onSelect }) {
  return (
    <section className="card">
      <h3>Problems you're stuck on</h3>
      {!problems.length && <p className="muted">Nothing unsolved. Nice.</p>}
      <ul className="stuck">
        {problems.slice(0, 8).map((p) => (
          <li key={p.key}>
            <button
              className={`stuck-item ${selected?.key === p.key ? 'active' : ''}`}
              onClick={() => onSelect(p)}
            >
              <span className="mono key">{p.key}</span>
              <span className="pname">{p.name}</span>
              <span className="mono muted small">{p.rating ?? '?'}</span>
              <span className="mono small wa">{p.tries}✗</span>
            </button>
          </li>
        ))}
      </ul>
    </section>
  )
}
