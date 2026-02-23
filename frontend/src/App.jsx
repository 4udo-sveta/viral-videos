import { HashRouter as Router, Routes, Route, NavLink, useLocation, useNavigate } from 'react-router-dom'
import { useEffect } from 'react'
import { AppProvider, useApp } from './AppContext'
import './App.css'
import Search from './pages/Search'
import Synthesis from './pages/Synthesis'
import Brief from './pages/Brief'
import Script from './pages/Script'
import Generation from './pages/Generation'

function Layout({ children }) {
  const { stage, setStage, STAGES } = useApp()
  const location = useLocation()
  const path = location.pathname.replace(/^\/+/, '') || 'search'

  useEffect(() => {
    setStage(path || 'search')
  }, [path, setStage])

  return (
    <div className="app-layout">
      <aside className="sidebar">
        <h2>Этапы</h2>
        <nav>
          {STAGES.map(({ id, label }) => (
            <NavLink
              key={id}
              to={id === 'search' ? '/' : `/${id}`}
              className={({ isActive }) => (isActive || stage === id ? 'active' : '')}
            >
              {stage === id ? '→ ' : ''}{label}
            </NavLink>
          ))}
        </nav>
      </aside>
      <main className="main">{children}</main>
    </div>
  )
}

function AppRoutes() {
  return (
    <Routes>
      <Route path="/" element={<Layout><Search /></Layout>} />
      <Route path="/synthesis" element={<Layout><Synthesis /></Layout>} />
      <Route path="/brief" element={<Layout><Brief /></Layout>} />
      <Route path="/script" element={<Layout><Script /></Layout>} />
      <Route path="/generation" element={<Layout><Generation /></Layout>} />
    </Routes>
  )
}

export default function App() {
  return (
    <AppProvider>
      <Router>
        <AppRoutes />
      </Router>
    </AppProvider>
  )
}
