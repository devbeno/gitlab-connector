import { BrowserRouter as Router, Routes, Route, Link, Navigate } from 'react-router-dom'
import { AuthProvider, useAuth } from './context/AuthContext'
import ProtectedRoute from './components/ProtectedRoute'
import Register from './pages/Register'
import Login from './pages/Login'
import Config from './pages/Config'
import Dashboard from './pages/Dashboard'

function Navigation() {
  const { isAuthenticated, user, logout } = useAuth()

  const handleLogout = async () => {
    await logout()
    window.location.href = '/login'
  }

  // Don't show navigation on login/register pages
  if (!isAuthenticated()) {
    return null
  }

  return (
    <nav className="border-b border-dark-border bg-dark-card">
      <div className="container mx-auto px-4">
        <div className="flex items-center justify-between h-16">
          <Link to="/" className="text-xl font-bold">
            GitLab Connector
          </Link>
          <div className="flex items-center space-x-4">
            <Link
              to="/"
              className="px-4 py-2 hover:bg-dark-hover rounded transition-colors"
            >
              Dashboard
            </Link>
            <Link
              to="/config"
              className="px-4 py-2 hover:bg-dark-hover rounded transition-colors"
            >
              Configuration
            </Link>
            <div className="flex items-center space-x-3 pl-4 border-l border-dark-border">
              <span className="text-gray-400 text-sm">
                {user?.username}
              </span>
              <button
                onClick={handleLogout}
                className="px-4 py-2 hover:bg-dark-hover rounded transition-colors text-sm"
              >
                Logout
              </button>
            </div>
          </div>
        </div>
      </div>
    </nav>
  )
}

function AppContent() {
  return (
    <div className="min-h-screen">
      <Navigation />

      {/* Main Content */}
      <main className="container mx-auto px-4 py-8">
        <Routes>
          <Route path="/register" element={<Register />} />
          <Route path="/login" element={<Login />} />
          <Route
            path="/"
            element={
              <ProtectedRoute>
                <Dashboard />
              </ProtectedRoute>
            }
          />
          <Route
            path="/config"
            element={
              <ProtectedRoute>
                <Config />
              </ProtectedRoute>
            }
          />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </main>

      {/* Footer */}
      <footer className="border-t border-dark-border mt-16">
        <div className="container mx-auto px-4 py-6 text-center text-gray-500">
          <p>GitLab Connector - Enterprise Data Snapshot Tool</p>
        </div>
      </footer>
    </div>
  )
}

function App() {
  return (
    <Router>
      <AuthProvider>
        <AppContent />
      </AuthProvider>
    </Router>
  )
}

export default App
