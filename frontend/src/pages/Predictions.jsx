import { useState } from 'react'
import { predictionsApi } from '../services/api'
import GameCard from '../components/GameCard'

const DEFAULT_STATS = {
  rollPts: 115, rollFgPct: 0.47, rollFg3Pct: 0.36,
  rollReb: 44, rollAst: 26, rollTov: 14, rollWin: 0.55
}

export default function Predictions() {
  const [home, setHome] = useState({ team: 'BOS', restDays: 2, ...DEFAULT_STATS })
  const [away, setAway] = useState({ team: 'LAL', restDays: 2, ...DEFAULT_STATS })
  const [result, setResult] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)

  const handlePredict = async () => {
    setLoading(true)
    setError(null)
    try {
      const payload = {
        homeTeam: home.team,
        awayTeam: away.team,
        restDaysHome: Number(home.restDays),
        restDaysAway: Number(away.restDays),
        homeTeamStats: {
          rollPts: Number(home.rollPts),
          rollFgPct: Number(home.rollFgPct),
          rollFg3Pct: Number(home.rollFg3Pct),
          rollReb: Number(home.rollReb),
          rollAst: Number(home.rollAst),
          rollTov: Number(home.rollTov),
          rollWin: Number(home.rollWin),
        },
        awayTeamStats: {
          rollPts: Number(away.rollPts),
          rollFgPct: Number(away.rollFgPct),
          rollFg3Pct: Number(away.rollFg3_pct),
          rollReb: Number(away.rollReb),
          rollAst: Number(away.rollAst),
          rollTov: Number(away.rollTov),
          rollWin: Number(away.rollWin),
        },
        gameDate: new Date().toISOString().split('T')[0],
      }
      const data = await predictionsApi.predict(payload)
      setResult(data)
    } catch {
      setError('Prediction failed. Make sure the backend and ML service are running.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 24, maxWidth: 900 }}>
      <h1 style={{ fontSize: 28, fontWeight: 700 }}>Predict a Game</h1>
      <p style={{ color: '#64748b', fontSize: 14 }}>
        Enter rolling 10-game averages for both teams to get a win probability prediction.
      </p>

      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 24 }}>
        <TeamInputPanel title="Home Team" values={home} onChange={setHome} />
        <TeamInputPanel title="Away Team" values={away} onChange={setAway} />
      </div>

      <button
        onClick={handlePredict}
        disabled={loading}
        style={{
          background: loading ? '#2d3561' : '#c9a84c',
          color: '#0f1117',
          border: 'none',
          borderRadius: 8,
          padding: '14px 32px',
          fontWeight: 700,
          fontSize: 16,
          cursor: loading ? 'not-allowed' : 'pointer',
          alignSelf: 'flex-start',
        }}
      >
        {loading ? 'Predicting...' : 'Predict Winner'}
      </button>

      {error && (
        <div style={{ background: '#1e1224', border: '1px solid #7f1d1d', borderRadius: 8, padding: 16, color: '#f87171' }}>
          {error}
        </div>
      )}

      {result && (
        <section>
          <h2 style={{ fontSize: 18, fontWeight: 600, marginBottom: 12, color: '#94a3b8' }}>Result</h2>
          <GameCard prediction={result} />
        </section>
      )}
    </div>
  )
}

function TeamInputPanel({ title, values, onChange }) {
  const set = (key) => (e) => onChange(prev => ({ ...prev, [key]: e.target.value }))

  const fields = [
    { key: 'team', label: 'Team Abbreviation' },
    { key: 'restDays', label: 'Rest Days' },
    { key: 'rollPts', label: 'Avg Points (last 10)' },
    { key: 'rollFgPct', label: 'FG% (last 10)' },
    { key: 'rollFg3Pct', label: '3PT% (last 10)' },
    { key: 'rollReb', label: 'Rebounds (last 10)' },
    { key: 'rollAst', label: 'Assists (last 10)' },
    { key: 'rollTov', label: 'Turnovers (last 10)' },
    { key: 'rollWin', label: 'Win Rate (last 10)' },
  ]

  return (
    <div style={{
      background: '#161b2e',
      border: '1px solid #2d3561',
      borderRadius: 12,
      padding: 20,
      display: 'flex',
      flexDirection: 'column',
      gap: 12,
    }}>
      <h3 style={{ color: '#c9a84c', fontWeight: 600 }}>{title}</h3>
      {fields.map(({ key, label }) => (
        <div key={key} style={{ display: 'flex', flexDirection: 'column', gap: 4 }}>
          <label style={{ fontSize: 12, color: '#64748b' }}>{label}</label>
          <input
            value={values[key]}
            onChange={set(key)}
            style={{
              background: '#0f1117',
              border: '1px solid #2d3561',
              borderRadius: 6,
              padding: '8px 12px',
              color: '#e2e8f0',
              fontSize: 14,
              outline: 'none',
            }}
          />
        </div>
      ))}
    </div>
  )
}
