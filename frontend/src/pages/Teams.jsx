import { useEffect, useState } from 'react'
import { teamsApi } from '../services/api'

export default function Teams() {
  const [teams, setTeams] = useState([])
  const [conf, setConf] = useState('all')
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    setLoading(true)
    teamsApi.getStandings(conf)
      .then(data => { setTeams(data); setLoading(false) })
      .catch(() => setLoading(false))
  }, [conf])

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 24 }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <h1 style={{ fontSize: 28, fontWeight: 700 }}>Teams & Standings</h1>
        <div style={{ display: 'flex', gap: 8 }}>
          {['all', 'East', 'West'].map(c => (
            <button
              key={c}
              onClick={() => setConf(c)}
              style={{
                background: conf === c ? '#c9a84c' : '#161b2e',
                color: conf === c ? '#0f1117' : '#94a3b8',
                border: '1px solid #2d3561',
                borderRadius: 6,
                padding: '6px 16px',
                cursor: 'pointer',
                fontWeight: 500,
                fontSize: 13,
              }}
            >
              {c === 'all' ? 'All' : c}
            </button>
          ))}
        </div>
      </div>

      {loading ? (
        <div style={{ color: '#64748b' }}>Loading...</div>
      ) : (
        <table style={{ width: '100%', borderCollapse: 'collapse' }}>
          <thead>
            <tr style={{ borderBottom: '1px solid #2d3561' }}>
              {['#', 'Team', 'Conf', 'W', 'L', 'Win%', 'PPG', 'Opp PPG', 'OFF RTG', 'DEF RTG'].map(h => (
                <th key={h} style={{ padding: '10px 12px', textAlign: 'left', fontSize: 12, color: '#64748b', fontWeight: 500 }}>{h}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {teams.map((t, i) => (
              <tr key={t.abbreviation} style={{
                borderBottom: '1px solid #1a1d27',
                background: i % 2 === 0 ? 'transparent' : '#0d1020',
              }}>
                <td style={td}>{i + 1}</td>
                <td style={{ ...td, fontWeight: 600 }}>
                  <span style={{ color: '#94a3b8', marginRight: 8, fontSize: 12 }}>{t.abbreviation}</span>
                  {t.name}
                </td>
                <td style={td}>{t.conference}</td>
                <td style={td}>{t.wins}</td>
                <td style={td}>{t.losses}</td>
                <td style={{ ...td, color: '#c9a84c', fontWeight: 700 }}>{(t.winRate * 100).toFixed(1)}%</td>
                <td style={td}>{t.pointsPerGame.toFixed(1)}</td>
                <td style={td}>{t.pointsAllowedPerGame.toFixed(1)}</td>
                <td style={{ ...td, color: '#4ade80' }}>{t.offensiveRating.toFixed(1)}</td>
                <td style={{ ...td, color: '#f87171' }}>{t.defensiveRating.toFixed(1)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  )
}

const td = { padding: '12px 12px', fontSize: 14, color: '#e2e8f0' }
