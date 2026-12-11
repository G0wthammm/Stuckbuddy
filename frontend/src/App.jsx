import { useCallback, useEffect, useState } from 'react'
import { api } from './api'
import Header from './components/Header'
import ProfileCard from './components/ProfileCard'
import RatingChart from './components/RatingChart'
import WeakTopics from './components/WeakTopics'
import StuckList from './components/StuckList'
import HintPanel from './components/HintPanel'
import PracticeQueue from './components/PracticeQueue'
import HintHistory from './components/HintHistory'

function loadHandle() {
  try {
    return localStorage.getItem('stuckbuddy.handle') || ''
  } catch {
    return ''
  }
}

function saveHandle(handle) {
  try {
    localStorage.setItem('stuckbuddy.handle', handle)
  } catch {
    /* storage can be unavailable; the app works without it */
  }
}

export default function App() {
  const [handle, setHandle] = useState(loadHandle)
  const [health, setHealth] = useState(null)
  const [data, setData] = useState(null)
  const [practice, setPractice] = useState(null)
  const [history, setHistory] = useState([])
  const [selected, setSelected] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    api.health().then(setHealth).catch(() => setHealth({ ok: false }))
  }, [])

  const refreshSide = useCallback(async (h) => {
    const [p, hist] = await Promise.all([api.practice(h), api.hintHistory(h)])
    setPractice(p)
    setHistory(hist.hints)
  }, [])

  const load = useCallback(
    async (h) => {
      if (!h) return
      setLoading(true)
      setError('')
      setSelected(null)
      let ok = false
      try {
        const [profile, weak] = await Promise.all([api.profile(h), api.weaknesses(h)])
        setData({ profile, weak })
        saveHandle(h)
        ok = true
      } catch (e) {
        setData(null)
        setError(e.message)
      } finally {
        setLoading(false)
      }
      // Practice picks need the full problemset; if that call fails, keep the
      // rest of the dashboard and show the error instead of a blank page.
      if (!ok) return
      try {
        await refreshSide(h)
      } catch (e) {
        setPractice(null)
        setError(`Practice picks unavailable: ${e.message}`)
      }
    },
    [refreshSide],
  )

  useEffect(() => {
    if (handle) load(handle)
    // Only on first render: later loads happen when the form is submitted.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  const submit = (h) => {
    setHandle(h)
    load(h)
  }

  return (
    <div className="app">
      <Header handle={handle} onSubmit={submit} loading={loading} health={health} />

      {error && <div className="banner error">⚠ {error}</div>}

      {!data && !loading && !error && (
        <section className="empty">
          <h2>Stuck on a problem? Get a nudge, not the answer.</h2>
          <p>
            Enter your Codeforces handle. StuckBuddy reads your submissions, finds the topics you
            struggle with, and gives graded hints that never spoil the full solution.
          </p>
          {health?.offline ? (
            <p className="muted">Demo mode is on: any handle loads the sample data.</p>
          ) : (
            health?.demo_handle && (
              <button className="try-demo" onClick={() => submit(health.demo_handle)}>
                No Codeforces account? Try the demo profile
              </button>
            )
          )}
        </section>
      )}

      {loading && <div className="loading">Reading submissions<span className="cursor">_</span></div>}

      {data && !loading && (
        <main className="grid">
          <div className="col">
            <ProfileCard profile={data.profile} />
            <RatingChart history={data.profile.rating_history} />
            <WeakTopics tags={data.weak.tags} />
          </div>
          <div className="col">
            <StuckList problems={data.weak.stuck} selected={selected} onSelect={setSelected} />
            <HintPanel
              key={selected?.key || 'none'}
              problem={selected}
              handle={handle}
              onHint={() => refreshSide(handle)}
            />
            <PracticeQueue
              practice={practice}
              onReview={async (tag, outcome) => {
                await api.review(handle, tag, outcome)
                await refreshSide(handle)
              }}
            />
            <HintHistory hints={history} />
          </div>
        </main>
      )}

      <footer>
        StuckBuddy · hints are checked by a guardrail before you see them · data from the
        Codeforces API
      </footer>
    </div>
  )
}
