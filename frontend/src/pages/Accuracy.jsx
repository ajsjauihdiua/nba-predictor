import { useEffect, useState } from 'react'
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ReferenceLine, ResponsiveContainer } from 'recharts'
import { accuracyApi } from '../services/api'

const CONF = {
  high:   { label: '高信心 (65%+)', color: '#4ade80' },
  medium: { label: '中信心 (55-65%)', color: '#f59e0b' },
  low:    { label: '低信心 (<55%)', color: '#f87171' },
}

export default function Accuracy() {
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    accuracyApi.getStats()
      .then(d => { setData(d); setLoading(false) })
      .catch(() => setLoading(false))
  }, [])

  if (loading) return <div style={{ color: '#64748b', padding: 40 }}>分析中（需要查詢 NBA API）...</div>

  const noData = !data || data.resolved === 0

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 28 }}>
      <div>
        <h1 style={{ fontSize: 28, fontWeight: 700, color: '#e2e8f0' }}>預測準確率</h1>
        <p style={{ color: '#64748b', fontSize: 14, marginTop: 4 }}>
          追蹤模型對已結束比賽的預測正確率
        </p>
      </div>

      {/* Overall stat cards */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: 16 }}>
        <StatCard label="總預測場數" value={data?.total_predictions ?? 0} />
        <StatCard label="已結算" value={data?.resolved ?? 0} />
        <StatCard label="預測正確" value={data?.correct ?? 0} color="#4ade80" />
        <StatCard
          label="整體準確率"
          value={data?.accuracy != null ? `${data.accuracy}%` : '—'}
          color={data?.accuracy >= 60 ? '#4ade80' : data?.accuracy >= 55 ? '#f59e0b' : '#f87171'}
          large
        />
      </div>

      {noData ? (
        <div style={{
          background: '#161b2e', border: '1px solid #2d3561',
          borderRadius: 16, padding: 48, textAlign: 'center',
        }}>
          <div style={{ fontSize: 48, marginBottom: 12 }}>📊</div>
          <div style={{ color: '#e2e8f0', fontWeight: 600, fontSize: 18 }}>尚無歷史資料</div>
          <div style={{ color: '#64748b', fontSize: 14, marginTop: 8 }}>
            每次開啟「明天賽程」頁面時，預測會自動儲存。<br />
            比賽結束後，準確率會自動更新。
          </div>
        </div>
      ) : (
        <>
          {/* By-confidence breakdown */}
          {data.by_confidence && Object.keys(data.by_confidence).length > 0 && (
            <div style={{ background: '#161b2e', border: '1px solid #2d3561', borderRadius: 16, padding: 24 }}>
              <h2 style={{ fontSize: 16, fontWeight: 700, color: '#e2e8f0', marginBottom: 20 }}>信心程度分析</h2>
              <div style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
                {['high', 'medium', 'low'].map(tier => {
                  const t = data.by_confidence[tier]
                  if (!t) return null
                  const pct = t.accuracy
                  return (
                    <div key={tier}>
                      <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 6 }}>
                        <span style={{ color: CONF[tier].color, fontSize: 13, fontWeight: 600 }}>{CONF[tier].label}</span>
                        <span style={{ color: '#94a3b8', fontSize: 13 }}>
                          {t.correct}/{t.total} 場 · <span style={{ color: CONF[tier].color, fontWeight: 700 }}>{pct}%</span>
                        </span>
                      </div>
                      <div style={{ height: 8, borderRadius: 4, background: '#0f1117', overflow: 'hidden' }}>
                        <div style={{ width: `${pct}%`, height: '100%', background: CONF[tier].color, transition: 'width 0.6s' }} />
                      </div>
                    </div>
                  )
                })}
              </div>
            </div>
          )}

          {/* Daily accuracy chart */}
          {data.daily_accuracy && data.daily_accuracy.length > 1 && (
            <div style={{ background: '#161b2e', border: '1px solid #2d3561', borderRadius: 16, padding: 24 }}>
              <h2 style={{ fontSize: 16, fontWeight: 700, color: '#e2e8f0', marginBottom: 20 }}>每日準確率趨勢</h2>
              <ResponsiveContainer width="100%" height={220}>
                <LineChart data={data.daily_accuracy} margin={{ top: 4, right: 16, left: 0, bottom: 4 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#2d3561" />
                  <XAxis dataKey="date" tick={{ fill: '#64748b', fontSize: 11 }} />
                  <YAxis domain={[40, 80]} tick={{ fill: '#64748b', fontSize: 11 }} unit="%" />
                  <Tooltip
                    contentStyle={{ background: '#1e2540', border: '1px solid #2d3561', borderRadius: 8 }}
                    labelStyle={{ color: '#94a3b8' }}
                    formatter={(v, n) => [`${v}%`, '準確率']}
                  />
                  <ReferenceLine y={58.4} stroke="#c9a84c" strokeDasharray="4 4" label={{ value: 'CV 基準', fill: '#c9a84c', fontSize: 11 }} />
                  <Line type="monotone" dataKey="accuracy" stroke="#3b82f6" strokeWidth={2} dot={{ fill: '#3b82f6', r: 4 }} activeDot={{ r: 6 }} />
                </LineChart>
              </ResponsiveContainer>
            </div>
          )}

          {/* Recent results table */}
          {data.recent_results && data.recent_results.length > 0 && (
            <div style={{ background: '#161b2e', border: '1px solid #2d3561', borderRadius: 16, padding: 24 }}>
              <h2 style={{ fontSize: 16, fontWeight: 700, color: '#e2e8f0', marginBottom: 16 }}>近期預測記錄</h2>
              <div style={{ overflowX: 'auto' }}>
                <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: 13 }}>
                  <thead>
                    <tr style={{ color: '#64748b', borderBottom: '1px solid #2d3561' }}>
                      {['日期', '客隊', '主隊', '預測', '預測勝率', '實際', '結果'].map(h => (
                        <th key={h} style={{ padding: '8px 12px', textAlign: 'left', fontWeight: 500 }}>{h}</th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {[...data.recent_results].reverse().map((r, i) => (
                      <tr key={i} style={{ borderBottom: '1px solid #1e2540' }}>
                        <td style={{ padding: '10px 12px', color: '#94a3b8' }}>{r.date}</td>
                        <td style={{ padding: '10px 12px', color: '#e2e8f0', fontWeight: 600 }}>{r.away}</td>
                        <td style={{ padding: '10px 12px', color: '#e2e8f0', fontWeight: 600 }}>{r.home}</td>
                        <td style={{ padding: '10px 12px', color: '#c9a84c', fontWeight: 700 }}>{r.predicted}</td>
                        <td style={{ padding: '10px 12px' }}>
                          <span style={{ fontWeight: 700, color: '#c9a84c' }}>
                            {r.predicted === r.home ? r.home_prob : r.away_prob}%
                          </span>
                        </td>
                        <td style={{ padding: '10px 12px', color: '#94a3b8' }}>{r.actual}</td>
                        <td style={{ padding: '10px 12px' }}>
                          <span style={{ fontSize: 18 }}>{r.correct ? '✅' : '❌'}</span>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}
        </>
      )}
    </div>
  )
}

function StatCard({ label, value, color = '#e2e8f0', large = false }) {
  return (
    <div style={{
      background: '#161b2e', border: '1px solid #2d3561',
      borderRadius: 12, padding: '16px 20px',
    }}>
      <div style={{ fontSize: 12, color: '#64748b', marginBottom: 6 }}>{label}</div>
      <div style={{ fontSize: large ? 32 : 24, fontWeight: 700, color }}>{value}</div>
    </div>
  )
}
