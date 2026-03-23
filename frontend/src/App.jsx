import { Routes, Route } from 'react-router-dom'
import Navbar from './components/Navbar'
import Dashboard from './pages/Dashboard'
import Teams from './pages/Teams'
import ModelStats from './pages/ModelStats'
import Schedule from './pages/Schedule'
import Accuracy from './pages/Accuracy'

export default function App() {
  return (
    <div style={{ display: 'flex', flexDirection: 'column', minHeight: '100vh' }}>
      <Navbar />
      <main style={{ flex: 1, padding: '24px', maxWidth: 1200, margin: '0 auto', width: '100%' }}>
        <Routes>
          <Route path="/" element={<Dashboard />} />
          <Route path="/schedule" element={<Schedule />} />
          <Route path="/teams" element={<Teams />} />
          <Route path="/model" element={<ModelStats />} />
          <Route path="/accuracy" element={<Accuracy />} />
        </Routes>
      </main>
    </div>
  )
}
