import { useState } from 'react'
import { api } from '../api'

const LEVELS = [
  { n: 1, name: 'Nudge', desc: 'a question that points at the key observation' },
  { n: 2, name: 'Approach', desc: 'the technique and why it fits' },
  { n: 3, name: 'Pseudocode', desc: 'a high-level outline, no real code' },
]

export default function HintPanel({ problem, handle, onHint }) {
  const [hints, setHints] = useState([])
  const [statement, setStatement] = useState('')
  const [tried, setTried] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  if (!problem) {
    return (
      <section className="card hint-panel placeholder">
        <h3>Hint ladder</h3>
        <p className="muted">
          Pick a problem above. You get one level at a time, so try again after each hint before
          asking for the next.
        </p>
      </section>
    )
  }

  const next = hints.length + 1

  async function ask() {
    setBusy(true)
    setError('')
    try {
      const h = await api.hint({ problem_key: problem.key, level: next, handle, statement, tried })
      setHints((prev) => [...prev, h])
      onHint?.()
    } catch (e) {
      setError(e.message)
    } finally {
      setBusy(false)
    }
  }

  const last = hints[hints.length - 1]

  return (
    <section className="card hint-panel">
      <div className="hint-head">
        <div>
          <h3>
            <span className="mono key">{problem.key}</span> {problem.name}
          </h3>
          <a className="small" href={problem.url} target="_blank" rel="noreferrer">
            open on Codeforces ↗
          </a>
        </div>
        {/* Tags are a spoiler, so they only appear after the approach hint. */}
        {hints.length >= 2 && (
          <div className="tags">
            {problem.tags.map((t) => (
              <span key={t} className="chip">{t}</span>
            ))}
          </div>
        )}
      </div>

      {hints.length === 0 && (
        <div className="context">
          <label>
            Statement <span className="muted">(optional, improves retrieval)</span>
            <textarea rows={3} value={statement} onChange={(e) => setStatement(e.target.value)} />
          </label>
          <label>
            What you tried <span className="muted">(optional)</span>
            <textarea rows={2} value={tried} onChange={(e) => setTried(e.target.value)} />
          </label>
        </div>
      )}

      <ol className="ladder">
        {LEVELS.map((l) => {
          const h = hints[l.n - 1]
          const state = h ? 'done' : l.n === next ? 'next' : 'locked'
          return (
            <li key={l.n} className={state}>
              <div className="rung">
                <span className="mono">L{l.n}</span> {l.name}
                <span className="muted small"> · {l.desc}</span>
              </div>
              {h && (
                <div className="hint">
                  <p className="hint-text">{h.text}</p>
                  <div className="hint-meta">
                    <span className={`chip ${h.guardrail.passed ? 'ok' : 'bad'}`}>
                      {h.enforced ? 'cleaned up by guardrail' : h.attempts > 1 ? 'passed on retry' : 'guardrail ✓'}
                    </span>
                    {/* Source titles name the technique, so hide them at level 1. */}
                    {l.n >= 2 && h.sources.slice(0, 3).map((s) => (
                      <span key={s.id} className="chip source" title={`score ${s.score}`}>
                        {s.title} · {s.section}
                      </span>
                    ))}
                  </div>
                  {l.n === 1 && h.related_solved.length > 0 && (
                    <div className="related small">
                      You've solved similar problems:{' '}
                      {h.related_solved.map((p, i) => (
                        <span key={p.key}>
                          {i > 0 && ', '}
                          <a href={p.url} target="_blank" rel="noreferrer">
                            {p.key} {p.name}
                          </a>
                        </span>
                      ))}
                    </div>
                  )}
                </div>
              )}
            </li>
          )
        })}
      </ol>

      {error && <div className="banner error">⚠ {error}</div>}
      {next <= 3 ? (
        <button className="primary" onClick={ask} disabled={busy}>
          {busy ? 'Thinking…' : hints.length === 0 ? 'Give me a nudge' : `Still stuck: show level ${next}`}
        </button>
      ) : (
        <p className="muted small">
          That's every level. Write the code yourself, then log how it went in the practice queue.
        </p>
      )}
      {last?.errors?.length > 0 && <p className="muted small">Model error: {last.errors[0]}</p>}
    </section>
  )
}
