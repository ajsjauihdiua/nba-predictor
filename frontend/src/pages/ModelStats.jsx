import { useEffect, useState } from 'react'
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, Cell } from 'recharts'
import { modelApi } from '../services/api'

export default function ModelStats() {
  const [meta, setMeta] = useState(null)
  const [health, setHealth] = useState(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    Promise.all([
      modelApi.getMetadata().catch(() => null),
      modelApi.getHealth().catch(() => null),
    ]).then(([m, h]) => {
      setMeta(m)
      setHealth(h)
      setLoading(false)
    })
  }, [])

  if (loading) return <div style={{ color: '#64748b' }}>Loading...</div>

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 32 }}>
      <h1 style={{ fontSize: 28, fontWeight: 700 }}>Model Statistics</h1>

      {/* Health */}
      <div style={{ display: 'flex', gap: 8, alignItems: 'center' }}>
        <div style={{
          width: 10, height: 10, borderRadius: '50%',
          background: health?.mlService === 'connected' ? '#4ade80' : '#f87171'
        }} />
        <span style={{ fontSize: 13, color: '#94a3b8' }}>
          ML Service: {health?.mlService ?? 'unknown'}
        </span>
      </div>

      {meta ? (
        <>
          {/* Score cards */}
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: 16 }}>
            <MetricCard label="CV Accuracy" value={`${(meta.cvAccuracyMean * 100).toFixed(2)}%`}
              sub={`± ${(meta.cvAccuracyStd * 100).toFixed(2)}%`} />
            <MetricCard label="Train Accuracy" value={`${(meta.trainAccuracy * 100).toFixed(2)}%`} sub="In-sample" />
            <MetricCard label="ROC AUC" value={meta.auc.toFixed(4)} sub="Higher = better" />
            <MetricCard label="Training Games" value={meta.nGames.toLocaleString()} sub={meta.season} />
          </div>

          {/* Feature importance chart */}
          {meta.topFeatures?.length > 0 && (
            <div style={{ background: '#161b2e', border: '1px solid #2d3561', borderRadius: 12, padding: 24 }}>
              <h2 style={{ fontSize: 16, fontWeight: 600, marginBottom: 20 }}>Top Feature Importances</h2>
              <ResponsiveContainer width="100%" height={300}>
                <BarChart data={meta.topFeatures} layout="vertical" margin={{ left: 20 }}>
                  <XAxis type="number" stroke="#64748b" fontSize={12} />
                  <YAxis type="category" dataKey="name" stroke="#64748b" fontSize={11} width={150} />
                  <Tooltip
                    contentStyle={{ background: '#1a1d27', border: '1px solid #2d3561', borderRadius: 8 }}
                    labelStyle={{ color: '#e2e8f0' }}
                  />
                  <Bar dataKey="importance" radius={[0, 4, 4, 0]}>
                    {meta.topFeatures.map((_, i) => (
                      <Cell key={i} fill={i === 0 ? '#c9a84c' : i < 3 ? '#3b82f6' : '#2d3561'} />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}

          {/* Model description */}
          <div style={{ background: '#161b2e', border: '1px solid #2d3561', borderRadius: 12, padding: 24 }}>
            <h2 style={{ fontSize: 16, fontWeight: 600, marginBottom: 12 }}>Model Information</h2>
            <ul style={{ color: '#94a3b8', fontSize: 14, lineHeight: 2, paddingLeft: 20 }}>
              <li>Algorithm: XGBoost Classifier</li>
              <li>Validation: Time-series cross-validation (5 folds, no data leakage)</li>
              <li>Features: 10-game rolling averages for PTS, FG%, 3P%, REB, AST, TOV, WIN rate</li>
              <li>Player features: 12-man roster stats (star player + starter 5 + bench depth)</li>
              <li>Additional: Rest day advantage between home and away teams</li>
              <li>Season: {meta.season}</li>
            </ul>
          </div>
        </>
      ) : (
        <div style={{ color: '#f87171' }}>
          Could not load model metadata. Make sure the backend and Python ML service are running.
        </div>
      )}
    </div>
  )
}

function MetricCard({ label, value, sub }) {
  return (
    <div style={{
      background: '#161b2e',
      border: '1px solid #2d3561',
      borderRadius: 12,
      padding: 20,
    }}>
      <div style={{ fontSize: 12, color: '#64748b' }}>{label}</div>
      <div style={{ fontSize: 28, fontWeight: 700, color: '#c9a84c', marginTop: 6 }}>{value}</div>
      <div style={{ fontSize: 12, color: '#64748b', marginTop: 4 }}>{sub}</div>
    </div>
  )
}
