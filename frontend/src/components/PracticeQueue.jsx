import { useState } from 'react'

const OUTCOMES = [
  ['first_try', 'First try'],
  ['few_wrong', '1–2 wrong'],
  ['many_wrong', '3+ wrong'],
  ['needed_hint', 'Needed L3 hint'],
  ['gave_up', 'Gave up'],
]

export default function PracticeQueue({ practice, onReview }) {
  const [busy, setBusy] = useState('')
  if (!practice) return null
  const { recommendations, topics } = practice

  return (
    <section className="card">
      <h3>Practice next</h3>
      <p className="muted small">
        Picked from your weakest topics that are due for review, a little above your comfort zone.
        Log how each one went to schedule the next review.
      </p>
      {!recommendations.length && <p className="muted">No weak topics due. Come back later.</p>}
      <ul className="recs">
        {recommendations.map((r) => (
          <li key={r.problem.key}>
            <div className="rec-head">
              <a href={r.problem.url} target="_blank" rel="noreferrer">
                <span className="mono key">{r.problem.key}</span> {r.problem.name}
              </a>
              <span className="chip">{r.tag}</span>
            </div>
            <div className="muted small">{r.reason}</div>
            <div className="outcomes">
              {OUTCOMES.map(([k, label]) => (
                <button
                  key={k}
                  className="ghost"
                  disabled={busy === r.problem.key}
                  onClick={async () => {
                    setBusy(r.problem.key)
                    try {
                      await onReview(r.tag, k)
                    } finally {
                      setBusy('')
                    }
                  }}
                >
                  {label}
                </button>
              ))}
            </div>
          </li>
        ))}
      </ul>
      {topics.length > 0 && (
        <div className="schedule">
          <h4>Review schedule</h4>
          {topics
            .slice()
            .sort((a, b) => a.due_in_days - b.due_in_days)
            .map((t) => (
              <div key={t.tag} className="sched-row small">
                <span>{t.tag}</span>
                <span className={`mono ${t.due ? 'wa' : 'muted'}`}>
                  {t.due ? 'due now' : `in ${t.due_in_days}d`}
                </span>
              </div>
            ))}
        </div>
      )}
    </section>
  )
}
