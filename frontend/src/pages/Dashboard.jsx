import { useEffect, useState } from 'react'
import { predictionsApi, teamsApi, modelApi } from '../services/api'
import GameCard from '../components/GameCard'

export default function Dashboard() {
  const [sample, setSample] = useState(null)
  const [teams, setTeams] = useState([])
  const [meta, setMeta] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  useEffect(() => {
    Promise.all([
      predictionsApi.sample().catch(() => null),
      teamsApi.getStandings('all').catch(() => []),
      modelApi.getMetadata().catch(() => null),
    ]).then(([sampleData, teamsData, metaData]) => {
      setSample(sampleData)
      setTeams(teamsData.slice(0, 5))
      setMeta(metaData)
      setLoading(false)
    }).catch(() => {
      setError('Could not connect to API. Make sure the backend is running.')
      setLoading(false)
    })
  }, [])

  if (loading) return <LoadingState />
  if (error) return <ErrorState message={error} />

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 32 }}>
      <h1 style={{ fontSize: 28, fontWeight: 700 }}>Dashboard</h1>

      {/* Stats row */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: 16 }}>
        <StatCard label="Model Accuracy" value={meta ? `${(meta.cvAccuracyMean * 100).toFixed(1)}%` : 'N/A'} sub="Cross-validation" />
        <StatCard label="AUC Score" value={meta ? meta.auc.toFixed(3) : 'N/A'} sub="ROC AUC" />
        <StatCard label="Training Games" value={meta ? meta.nGames.toLocaleString() : 'N/A'} sub={meta?.season} />
      </div>

      {/* Sample prediction */}
      {sample && (
        <section>
          <h2 style={{ fontSize: 18, fontWeight: 600, marginBottom: 12, color: '#94a3b8' }}>
            Sample Prediction — BOS vs LAL
          </h2>
          <GameCard prediction={sample} />
        </section>
      )}

      {/* Top 5 teams */}
      {teams.length > 0 && (
        <section>
          <h2 style={{ fontSize: 18, fontWeight: 600, marginBottom: 12, color: '#94a3b8' }}>
            Top 5 Teams by Win Rate
          </h2>
          <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
            {teams.map((t, i) => (
              <div key={t.abbreviation} style={{
                background: '#161b2e',
                border: '1px solid #2d3561',
                borderRadius: 8,
                padding: '12px 16px',
                display: 'flex',
                alignItems: 'center',
                gap: 16,
              }}>
                <span style={{ color: '#64748b', fontSize: 13, width: 20 }}>#{i + 1}</span>
                <span style={{ fontWeight: 600, flex: 1 }}>{t.name}</span>
                <span style={{ color: '#94a3b8', fontSize: 13 }}>{t.wins}W - {t.losses}L</span>
                <span style={{ color: '#c9a84c', fontWeight: 700 }}>{(t.winRate * 100).toFixed(1)}%</span>
              </div>
            ))}
          </div>
        </section>
      )}
    </div>
  )
}

function StatCard({ label, value, sub }) {
  return (
    <div style={{
      background: '#161b2e',
      border: '1px solid #2d3561',
      borderRadius: 12,
      padding: 20,
    }}>
      <div style={{ fontSize: 13, color: '#64748b' }}>{label}</div>
      <div style={{ fontSize: 32, fontWeight: 700, color: '#c9a84c', marginTop: 4 }}>{value}</div>
      <div style={{ fontSize: 12, color: '#64748b', marginTop: 4 }}>{sub}</div>
    </div>
  )
}

function LoadingState() {
  return <div style={{ textAlign: 'center', marginTop: 80, color: '#64748b' }}>Loading...</div>
}

function ErrorState({ message }) {
  return (
    <div style={{
      background: '#1e1224', border: '1px solid #7f1d1d',
      borderRadius: 12, padding: 20, color: '#f87171'
    }}>
      {message}
    </div>
  )
}
