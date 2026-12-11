const VERDICT_LABEL = {
  WRONG_ANSWER: 'WA',
  TIME_LIMIT_EXCEEDED: 'TLE',
  MEMORY_LIMIT_EXCEEDED: 'MLE',
  RUNTIME_ERROR: 'RE',
  IDLENESS_LIMIT_EXCEEDED: 'ILE',
}

export default function WeakTopics({ tags }) {
  const shown = tags.filter((t) => t.attempted >= 2).slice(0, 8)
  return (
    <section className="card">
      <h3>Weak topics</h3>
      <p className="muted small">
        Weakness blends failure rate, wrong tries before AC, and how far your best solve on the
        topic is below your rating.
      </p>
      <ul className="topics">
        {shown.map((t) => (
          <li key={t.tag}>
            <div className="topic-row">
              <span className="topic-name">{t.tag}</span>
              <span className="muted small mono">
                {t.solved}/{t.attempted} AC
              </span>
            </div>
            <div className="bar">
              <div className="fill" style={{ width: `${Math.round(t.weakness * 100)}%`, opacity: 0.45 + t.confidence * 0.55 }} />
            </div>
            <div className="verdicts">
              {Object.entries(t.verdicts)
                .sort((a, b) => b[1] - a[1])
                .map(([v, c]) => (
                  <span key={v} className={`verdict ${VERDICT_LABEL[v] || ''}`}>
                    {VERDICT_LABEL[v] || v} ×{c}
                  </span>
                ))}
            </div>
            {t.insight && <div className="insight">{t.insight}</div>}
          </li>
        ))}
      </ul>
    </section>
  )
}
