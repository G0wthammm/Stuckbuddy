import {
  CartesianGrid,
  Line,
  LineChart,
  ReferenceArea,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'

// Rank bands drawn behind the line, like the chart on a Codeforces profile.
const BANDS = [
  [0, 1200, '#9aa3ad'],
  [1200, 1400, '#4fd06b'],
  [1400, 1600, '#3ccfcf'],
  [1600, 1900, '#5b8cff'],
  [1900, 2100, '#c06bff'],
]

export default function RatingChart({ history }) {
  if (!history?.length) {
    return (
      <section className="card">
        <h3>Rating</h3>
        <p className="muted">No rated contests yet.</p>
      </section>
    )
  }
  const data = history.map((h, i) => ({ ...h, n: i + 1 }))
  const ratings = data.map((d) => d.rating)
  const lo = Math.floor((Math.min(...ratings) - 100) / 100) * 100
  const hi = Math.ceil((Math.max(...ratings, 1450) + 50) / 100) * 100

  return (
    <section className="card">
      <h3>Rating</h3>
      <div className="chart">
        <ResponsiveContainer width="100%" height={200}>
          <LineChart data={data} margin={{ top: 8, right: 8, left: -18, bottom: 0 }}>
            {BANDS.map(([a, b, c]) => (
              <ReferenceArea key={a} y1={Math.max(a, lo)} y2={Math.min(b, hi)} fill={c} fillOpacity={0.07} ifOverflow="hidden" />
            ))}
            <CartesianGrid stroke="var(--line)" vertical={false} />
            <XAxis dataKey="n" tick={{ fill: 'var(--muted)', fontSize: 11 }} tickLine={false} axisLine={false} />
            <YAxis domain={[lo, hi]} tick={{ fill: 'var(--muted)', fontSize: 11 }} tickLine={false} axisLine={false} />
            <Tooltip
              contentStyle={{ background: 'var(--panel-2)', border: '1px solid var(--line)', borderRadius: 8 }}
              labelFormatter={(n) => data[n - 1]?.contest}
              formatter={(v, _k, p) => [`${v} (${p.payload.delta >= 0 ? '+' : ''}${p.payload.delta})`, 'rating']}
            />
            <Line type="monotone" dataKey="rating" stroke="var(--ink)" strokeWidth={2} dot={{ r: 2.5 }} />
          </LineChart>
        </ResponsiveContainer>
      </div>
    </section>
  )
}
