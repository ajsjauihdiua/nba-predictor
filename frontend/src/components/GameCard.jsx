export default function GameCard({ prediction }) {
  const { homeTeam, awayTeam, homeWinProbability, awayWinProbability, predictedWinner, gameDate } = prediction

  const homePct = Math.round(homeWinProbability * 100)
  const awayPct = Math.round(awayWinProbability * 100)
  const homeWins = predictedWinner === homeTeam

  return (
    <div style={{
      background: '#161b2e',
      border: '1px solid #2d3561',
      borderRadius: 12,
      padding: 20,
      display: 'flex',
      flexDirection: 'column',
      gap: 16,
    }}>
      {gameDate && (
        <div style={{ fontSize: 12, color: '#64748b' }}>{gameDate}</div>
      )}

      {/* Teams row */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <TeamBlock name={awayTeam} pct={awayPct} winner={!homeWins} side="left" />
        <div style={{ color: '#64748b', fontWeight: 700, fontSize: 13 }}>@</div>
        <TeamBlock name={homeTeam} pct={homePct} winner={homeWins} side="right" />
      </div>

      {/* Probability bar */}
      <div style={{ height: 8, borderRadius: 4, background: '#1e2540', overflow: 'hidden', display: 'flex' }}>
        <div style={{ width: `${awayPct}%`, background: '#3b82f6', transition: 'width 0.6s' }} />
        <div style={{ width: `${homePct}%`, background: '#c9a84c', transition: 'width 0.6s' }} />
      </div>

      <div style={{ fontSize: 12, color: '#64748b', textAlign: 'center' }}>
        Predicted winner: <span style={{ color: '#c9a84c', fontWeight: 600 }}>{predictedWinner}</span>
      </div>
    </div>
  )
}

function TeamBlock({ name, pct, winner, side }) {
  return (
    <div style={{ textAlign: side === 'right' ? 'right' : 'left', flex: 1 }}>
      <div style={{
        fontWeight: 700,
        fontSize: 20,
        color: winner ? '#c9a84c' : '#e2e8f0',
      }}>{name}</div>
      <div style={{ fontSize: 14, color: '#94a3b8', marginTop: 2 }}>{pct}%</div>
    </div>
  )
}
