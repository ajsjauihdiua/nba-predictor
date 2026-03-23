import { useEffect, useState } from 'react'
import { scheduleApi } from '../services/api'

const TEAM_COLORS = {
  ATL: '#E03A3E', BOS: '#007A33', BKN: '#AAAAAA', CHA: '#00788C',
  CHI: '#CE1141', CLE: '#860038', DAL: '#00538C', DEN: '#FEC524',
  DET: '#C8102E', GSW: '#FFC72C', HOU: '#CE1141', IND: '#FDBB30',
  LAC: '#C8102E', LAL: '#FDB927', MEM: '#5D76A9', MIA: '#F9A01B',
  MIL: '#00471B', MIN: '#78BE20', NOP: '#B4975A', NYK: '#F58426',
  OKC: '#EF3B24', ORL: '#0077C0', PHI: '#006BB6', PHX: '#E56020',
  POR: '#E03A3E', SAC: '#63727A', SAS: '#C4CED4', TOR: '#CE1141',
  UTA: '#F9A01B', WAS: '#E31837',
}

export default function Schedule() {
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  useEffect(() => {
    scheduleApi.getToday()
      .then(d => { setData(d); setLoading(false) })
      .catch(() => { setError('無法取得今日賽程'); setLoading(false) })
  }, [])

  const tomorrow = new Date(Date.now() + 86400000)
  const today = tomorrow.toLocaleDateString('zh-TW', {
    year: 'numeric', month: 'long', day: 'numeric', weekday: 'long'
  })

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 24 }}>
      <div>
        <h1 style={{ fontSize: 28, fontWeight: 700, color: '#e2e8f0' }}>Tomorrow's Games</h1>
        <p style={{ color: '#64748b', fontSize: 14, marginTop: 4 }}>{today} · 台灣時間</p>
      </div>

      {loading && <div style={{ color: '#64748b' }}>載入中...</div>}

      {error && (
        <div style={{ background: '#1e1224', border: '1px solid #7f1d1d', borderRadius: 12, padding: 20, color: '#f87171' }}>
          {error}
        </div>
      )}

      {data && data.games.length === 0 && (
        <div style={{ background: '#161b2e', border: '1px solid #2d3561', borderRadius: 12, padding: 40, textAlign: 'center', color: '#64748b' }}>
          今日沒有比賽
        </div>
      )}

      {data && data.games.length > 0 && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
          {data.games.map(game => (
            <GameCard key={game.game_id} game={game} />
          ))}
        </div>
      )}
    </div>
  )
}

function confidenceInfo(maxPct) {
  if (maxPct >= 65) return { label: '高信心', color: '#4ade80' }
  if (maxPct >= 55) return { label: '拮抗', color: '#f59e0b' }
  return { label: '難分勝負', color: '#f87171' }
}

function GameCard({ game }) {
  const { home_team: home, away_team: away, home_win_probability, away_win_probability, predicted_winner, game_time, game_status } = game

  const homePct = Math.round(home_win_probability * 100)
  const awayPct = Math.round(away_win_probability * 100)
  const maxPct = Math.max(homePct, awayPct)
  const isLive = game_status === 2
  const isFinal = game_status === 3
  const isUpset = maxPct < 55
  const homeColor = TEAM_COLORS[home.tricode] || '#3b82f6'
  const awayColor = TEAM_COLORS[away.tricode] || '#94a3b8'
  const conf = confidenceInfo(maxPct)

  return (
    <div style={{
      background: '#161b2e',
      border: `1px solid ${isUpset ? '#7f1d1d' : '#2d3561'}`,
      borderRadius: 16,
      padding: '20px 28px',
      display: 'grid',
      gridTemplateColumns: '1fr auto 1fr',
      alignItems: 'center',
      gap: 24,
      position: 'relative',
      overflow: 'hidden',
    }}>
      <div style={{
        position: 'absolute', inset: 0,
        background: `linear-gradient(135deg, ${awayColor}12 0%, transparent 50%, ${homeColor}12 100%)`,
        pointerEvents: 'none'
      }} />

      <TeamBlock team={away} pct={awayPct} wins={predicted_winner === 'away'} score={isFinal || isLive ? away.score : null} align="left" color={awayColor} />

      <div style={{ textAlign: 'center', display: 'flex', flexDirection: 'column', gap: 8, minWidth: 140 }}>
        {isLive ? (
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 6 }}>
            <div style={{ width: 8, height: 8, borderRadius: '50%', background: '#4ade80' }} />
            <span style={{ color: '#4ade80', fontWeight: 700, fontSize: 13 }}>LIVE</span>
          </div>
        ) : isFinal ? (
          <span style={{ color: '#94a3b8', fontSize: 13, fontWeight: 600 }}>FINAL</span>
        ) : (
          <span style={{ color: '#e2e8f0', fontSize: 18, fontWeight: 700 }}>{game_time}</span>
        )}

        {/* Upset alert */}
        {isUpset && !isFinal && (
          <div style={{
            background: '#7f1d1d44', border: '1px solid #f87171',
            borderRadius: 6, padding: '2px 8px',
            fontSize: 11, fontWeight: 700, color: '#f87171',
          }}>
            🔥 冷門警示
          </div>
        )}

        {!isFinal && (
          <div style={{ fontSize: 11, color: '#64748b' }}>
            {predicted_winner === 'home' ? home.tricode : away.tricode} 預測獲勝
          </div>
        )}

        {/* Probability bar */}
        <div style={{ height: 6, borderRadius: 3, background: '#0f1117', overflow: 'hidden', display: 'flex' }}>
          <div style={{ width: `${awayPct}%`, background: awayColor }} />
          <div style={{ width: `${homePct}%`, background: homeColor }} />
        </div>
        <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 11, fontWeight: 600 }}>
          <span style={{ color: awayColor }}>{awayPct}%</span>
          <span style={{ color: homeColor }}>{homePct}%</span>
        </div>

        {/* Confidence badge */}
        <div style={{
          fontSize: 10, fontWeight: 600, padding: '2px 6px', borderRadius: 4,
          background: `${conf.color}22`, color: conf.color, alignSelf: 'center',
        }}>
          {conf.label}
        </div>
      </div>

      <TeamBlock team={home} pct={homePct} wins={predicted_winner === 'home'} score={isFinal || isLive ? home.score : null} align="right" color={homeColor} />
    </div>
  )
}

function Sparkline({ form = [], align }) {
  if (!form.length) return null
  return (
    <div style={{ display: 'flex', gap: 3, justifyContent: align === 'right' ? 'flex-end' : 'flex-start' }}>
      {form.map((w, i) => (
        <div key={i} style={{
          width: 8, height: 8, borderRadius: '50%',
          background: w === 1 ? '#4ade80' : '#f87171',
        }} />
      ))}
    </div>
  )
}

function TeamBlock({ team, pct, wins, score, align, color }) {
  const isRight = align === 'right'
  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 4, alignItems: isRight ? 'flex-end' : 'flex-start' }}>
      <div style={{
        width: 52, height: 52, borderRadius: '50%',
        background: `${color}22`,
        border: `2px solid ${color}66`,
        display: 'flex', alignItems: 'center', justifyContent: 'center',
        alignSelf: isRight ? 'flex-end' : 'flex-start',
      }}>
        <img
          src={`https://cdn.nba.com/logos/nba/${team.id}/global/L/logo.svg`}
          alt={team.tricode}
          style={{ width: 40, height: 40, objectFit: 'contain' }}
          onError={e => { e.target.style.display = 'none'; e.target.nextSibling.style.display = 'block' }}
        />
        <span style={{ display: 'none', fontSize: 11, fontWeight: 700, color }}>{team.tricode}</span>
      </div>

      <div style={{ textAlign: align }}>
        <div style={{ fontSize: 12, color: '#64748b' }}>{team.city}</div>
        <div style={{ fontSize: 20, fontWeight: 700, color: wins ? color : '#e2e8f0' }}>{team.name}</div>
        <div style={{ fontSize: 12, color: '#64748b' }}>{team.wins}W – {team.losses}L</div>
      </div>

      <Sparkline form={team.recent_form || []} align={align} />

      {score !== null && (
        <div style={{ fontSize: 36, fontWeight: 800, color: wins ? color : '#94a3b8' }}>{score}</div>
      )}
    </div>
  )
}
