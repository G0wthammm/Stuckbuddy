import { rankColor } from '../api'

const SPECIALIST = 1400

export default function ProfileCard({ profile }) {
  const { user, summary } = profile
  const rating = user.rating ?? summary.estimated_level
  const toGo = SPECIALIST - rating

  return (
    <section className="card profile">
      <div>
        <div className="handle" style={{ color: rankColor(user.rating) }}>
          {user.handle}
        </div>
        <div className="muted">
          {user.rank} · max {user.max_rating ?? '—'} ({user.max_rank})
        </div>
      </div>
      <div className="rating" style={{ color: rankColor(user.rating) }}>
        {user.rating ?? '—'}
      </div>
      <div className="stats">
        <Stat label="solved" value={summary.solved} tone="ac" />
        <Stat label="attempted" value={summary.attempted} />
        <Stat label="stuck" value={summary.stuck} tone="wa" />
        <Stat
          label={toGo > 0 ? 'to Specialist' : 'Specialist+'}
          value={toGo > 0 ? toGo : '✓'}
          tone="cyan"
        />
      </div>
    </section>
  )
}

function Stat({ label, value, tone }) {
  return (
    <div className={`stat ${tone || ''}`}>
      <div className="value">{value}</div>
      <div className="label">{label}</div>
    </div>
  )
}
