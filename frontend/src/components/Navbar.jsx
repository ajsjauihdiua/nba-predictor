import { NavLink } from 'react-router-dom'

const links = [
  { to: '/', label: 'Dashboard' },
  { to: '/schedule', label: "Tomorrow's Games" },
  { to: '/accuracy', label: '預測準確率' },
  { to: '/teams', label: 'Teams' },
  { to: '/model', label: 'Model Stats' },
]

export default function Navbar() {
  return (
    <nav style={{
      background: '#161b2e',
      borderBottom: '1px solid #2d3561',
      padding: '0 24px',
      display: 'flex',
      alignItems: 'center',
      gap: 32,
      height: 60,
    }}>
      <span style={{ fontWeight: 700, fontSize: 18, color: '#c9a84c', letterSpacing: 1 }}>
        🏀 NBA Predictor
      </span>
      {links.map(link => (
        <NavLink
          key={link.to}
          to={link.to}
          end={link.to === '/'}
          style={({ isActive }) => ({
            color: isActive ? '#c9a84c' : '#94a3b8',
            textDecoration: 'none',
            fontWeight: 500,
            fontSize: 14,
            borderBottom: isActive ? '2px solid #c9a84c' : '2px solid transparent',
            paddingBottom: 4,
          })}
        >
          {link.label}
        </NavLink>
      ))}
    </nav>
  )
}
