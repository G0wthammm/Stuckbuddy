import { useState } from 'react'

export default function Header({ handle, onSubmit, loading, health }) {
  const [value, setValue] = useState(handle)
  const [shown, setShown] = useState(handle)
  // Keep the input in sync when the handle changes elsewhere (the demo button).
  if (handle !== shown) {
    setShown(handle)
    setValue(handle)
  }

  return (
    <header className="header">
      <div className="brand">
        <span className="logo">▲</span>
        <div>
          <h1>StuckBuddy</h1>
          <span className="tagline">hints, not solutions</span>
        </div>
      </div>

      <form
        className="handle-form"
        onSubmit={(e) => {
          e.preventDefault()
          if (value.trim()) onSubmit(value.trim())
        }}
      >
        <span className="prompt">$ handle</span>
        <input
          value={value}
          onChange={(e) => setValue(e.target.value)}
          placeholder="your Codeforces handle"
          spellCheck={false}
          aria-label="Codeforces handle"
        />
        <button disabled={loading || !value.trim()}>{loading ? '…' : 'Analyze'}</button>
      </form>

      <div className="status">
        {health == null ? null : health.ok ? (
          <>
            <span className="chip">{health.offline ? 'demo data' : 'live API'}</span>
            <span className="chip">llm: {health.llm}</span>
            <span className="chip">{health.retrieval} · {health.embedder}</span>
          </>
        ) : (
          <span className="chip bad">backend offline</span>
        )}
      </div>
    </header>
  )
}
