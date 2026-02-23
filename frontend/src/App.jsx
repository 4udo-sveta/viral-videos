import { HashRouter as Router, Routes, Route, NavLink, useLocation, useNavigate } from 'react-router-dom'
import { useEffect } from 'react'
import { Search as SearchIcon, FileText, Briefcase, FileEdit, Video } from 'lucide-react'
import { AppProvider, useApp } from './AppContext'
import './App.css'
import Search from './pages/Search'
import Synthesis from './pages/Synthesis'
import Brief from './pages/Brief'
import Script from './pages/Script'
import Generation from './pages/Generation'

const STAGE_ICONS = {
  search: SearchIcon,
  synthesis: FileText,
  brief: Briefcase,
  script: FileEdit,
  generation: Video,
}

function Layout({ children }) {
  const { stage, setStage, STAGES } = useApp()
  const location = useLocation()
  const path = location.pathname.replace(/^\/+/, '') || 'search'

  useEffect(() => {
    setStage(path || 'search')
  }, [path, setStage])

  return (
    <div className="flex min-h-screen bg-gray-950 text-gray-100">
      <aside className="w-60 shrink-0 border-r border-gray-700 bg-gray-900 p-4">
        <h2 className="mb-3 text-xs font-semibold uppercase tracking-wider text-gray-400">Этапы</h2>
        <nav className="flex flex-col gap-0.5">
          {STAGES.map(({ id, label }) => {
            const Icon = STAGE_ICONS[id]
            return (
              <NavLink
                key={id}
                to={id === 'search' ? '/' : `/${id}`}
                className={({ isActive }) =>
                  `flex items-center gap-2 rounded-md px-3 py-2 text-sm no-underline transition-colors ${
                    isActive || stage === id
                      ? 'bg-blue-900/50 text-blue-200'
                      : 'text-gray-400 hover:bg-gray-800 hover:text-gray-200'
                  }`
                }
              >
                {Icon && <Icon className="h-4 w-4 shrink-0" />}
                {stage === id ? '→ ' : ''}{label}
              </NavLink>
            )
          })}
        </nav>
      </aside>
      <main className="min-w-0 flex-1 p-8">{children}</main>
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
