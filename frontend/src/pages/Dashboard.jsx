import { useState, useEffect } from 'react'
import { Link } from 'react-router-dom'
import axios from 'axios'

function Dashboard() {
  const [hasCredentials, setHasCredentials] = useState(false)
  const [snapshot, setSnapshot] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  useEffect(() => {
    checkCredentialsAndFetchData()
  }, [])

  const checkCredentialsAndFetchData = async () => {
    setLoading(true)
    setError(null)

    try {
      // First check if user has credentials configured
      try {
        await axios.get('/api/credentials')
        setHasCredentials(true)
      } catch (err) {
        if (err.response?.status === 404) {
          setHasCredentials(false)
          setLoading(false)
          return
        }
        throw err
      }

      // If credentials exist, try to fetch snapshot data
      // Note: /snapshot endpoint requires old API key, not session token
      // So this will fail if API_KEY is not set in backend .env
      // This is expected - user needs to run 'make fetch' via CLI first
      try {
        const response = await axios.get('/api/snapshot')
        setSnapshot(response.data)
      } catch (err) {
        // If 401, it means API_KEY is required (expected)
        // If 404, it means no data has been fetched yet
        if (err.response?.status === 401) {
          setError('No data available yet. Please run "make fetch" from the command line to fetch GitLab data.')
        } else if (err.response?.status === 404) {
          setError('No data found. Please run "make fetch" to retrieve GitLab data.')
        } else {
          setError('Failed to load data. Please try again later.')
        }
      }
    } catch (err) {
      setError('Failed to load dashboard. Please try again.')
    } finally {
      setLoading(false)
    }
  }

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="text-center">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-white mx-auto mb-4"></div>
          <p className="text-gray-400">Loading dashboard...</p>
        </div>
      </div>
    )
  }

  // No credentials configured yet
  if (!hasCredentials) {
    return (
      <div className="max-w-2xl mx-auto">
        <div className="card text-center">
          <div className="text-6xl mb-4">⚙️</div>
          <h2 className="text-2xl font-semibold mb-4">Configuration Required</h2>
          <p className="text-gray-400 mb-6">
            You haven't configured your GitLab credentials yet. Please add your GitLab Personal Access Token to get started.
          </p>
          <Link to="/config" className="btn btn-primary inline-block">
            Go to Configuration
          </Link>
        </div>

        <div className="mt-8 card">
          <h3 className="text-xl font-semibold mb-4">Quick Start</h3>
          <ol className="list-decimal list-inside space-y-2 text-gray-400">
            <li>Click "Go to Configuration" above</li>
            <li>Enter your GitLab URL and Personal Access Token</li>
            <li>Save your configuration</li>
            <li>Return to the dashboard to view your data</li>
          </ol>
        </div>
      </div>
    )
  }

  // Handler for fetching GitLab data
  const handleFetchData = async () => {
    setLoading(true)
    setError(null)

    try {
      const response = await axios.post('/api/fetch')

      if (response.data.success) {
        // Refresh data after successful fetch
        await checkCredentialsAndFetchData()
      }
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to fetch GitLab data. Please try again.')
    } finally {
      setLoading(false)
    }
  }

  // Credentials configured but error loading data
  if (error) {
    return (
      <div className="max-w-2xl mx-auto">
        <div className="card">
          <h2 className="text-xl font-semibold mb-4 text-yellow-400">Data Not Available</h2>
          <p className="text-gray-400 mb-4">{error}</p>

          <div className="bg-dark-bg p-4 rounded mb-4">
            <p className="text-sm text-gray-400 mb-2">Click the button below to fetch data from GitLab:</p>
          </div>

          <div className="flex gap-4">
            <button
              onClick={handleFetchData}
              className="btn btn-primary"
              disabled={loading}
            >
              {loading ? 'Fetching...' : 'Fetch GitLab Data'}
            </button>

            <button
              onClick={checkCredentialsAndFetchData}
              className="btn btn-secondary"
              disabled={loading}
            >
              Retry
            </button>
          </div>
        </div>
      </div>
    )
  }

  // Data loaded successfully
  if (!snapshot) {
    return null
  }

  const stats = snapshot.statistics || {}

  // Check if data is empty (nothing fetched yet)
  const isEmpty = (
    stats.total_groups === 0 &&
    stats.total_projects === 0 &&
    stats.total_users === 0
  )

  // If data is empty, show fetch prompt
  if (isEmpty) {
    return (
      <div className="min-h-screen flex items-center justify-center -mt-16">
        <div className="max-w-md w-full text-center">
          <div className="mb-8">
            <div className="text-8xl mb-4">🚀</div>
            <h1 className="text-3xl font-bold mb-3">Ready to Fetch Data</h1>
            <p className="text-gray-400 text-lg">
              Click below to import your GitLab data
            </p>
          </div>

          <button
            onClick={handleFetchData}
            className="btn btn-primary w-full text-xl py-4 mb-4 hover:scale-105 transition-transform"
            disabled={loading}
          >
            {loading ? (
              <span className="flex items-center justify-center gap-3">
                <span className="animate-spin">⏳</span>
                <span>Fetching Data...</span>
              </span>
            ) : (
              'Fetch GitLab Data'
            )}
          </button>

          {loading && (
            <p className="text-sm text-gray-500 animate-pulse">
              This may take a minute...
            </p>
          )}
        </div>
      </div>
    )
  }

  return (
    <div className="space-y-8">
      <div className="flex items-center justify-between">
        <h1 className="text-3xl font-bold">Dashboard</h1>
        <button
          onClick={checkCredentialsAndFetchData}
          className="btn btn-secondary"
        >
          Refresh
        </button>
      </div>

      {/* Statistics Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard
          title="Groups"
          value={stats.total_groups || 0}
          subtitle="GitLab groups"
        />
        <StatCard
          title="Projects"
          value={stats.total_projects || 0}
          subtitle="GitLab projects"
        />
        <StatCard
          title="Users"
          value={stats.total_users || 0}
          subtitle="Total users"
        />
        <StatCard
          title="2FA Enabled"
          value={`${stats.users_with_2fa || 0} / ${stats.total_users || 0}`}
          subtitle={`${stats.total_users ? Math.round((stats.users_with_2fa / stats.total_users) * 100) : 0}% coverage`}
          highlight={stats.users_with_2fa < stats.total_users}
        />
      </div>

      {/* Groups */}
      {snapshot.groups && snapshot.groups.length > 0 && (
        <div className="card">
          <h2 className="text-2xl font-semibold mb-4">Groups</h2>
          <div className="overflow-x-auto">
            <table className="w-full">
              <thead>
                <tr className="border-b border-dark-border">
                  <th className="text-left py-3 px-4">Name</th>
                  <th className="text-left py-3 px-4">Path</th>
                  <th className="text-left py-3 px-4">Visibility</th>
                </tr>
              </thead>
              <tbody>
                {snapshot.groups.map(group => (
                  <tr
                    key={group.id}
                    className="border-b border-dark-border hover:bg-dark-hover transition-colors"
                  >
                    <td className="py-3 px-4 font-medium">{group.name}</td>
                    <td className="py-3 px-4 text-gray-400">{group.full_path}</td>
                    <td className="py-3 px-4">
                      <span className={`px-2 py-1 text-xs rounded ${
                        group.visibility === 'private' ? 'bg-red-900/30 text-red-400' :
                        group.visibility === 'internal' ? 'bg-yellow-900/30 text-yellow-400' :
                        'bg-green-900/30 text-green-400'
                      }`}>
                        {group.visibility || 'unknown'}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Projects */}
      {snapshot.projects && snapshot.projects.length > 0 && (
        <div className="card">
          <h2 className="text-2xl font-semibold mb-4">Projects</h2>
          <div className="overflow-x-auto">
            <table className="w-full">
              <thead>
                <tr className="border-b border-dark-border">
                  <th className="text-left py-3 px-4">Name</th>
                  <th className="text-left py-3 px-4">Path</th>
                  <th className="text-left py-3 px-4">Visibility</th>
                  <th className="text-left py-3 px-4">Stars</th>
                </tr>
              </thead>
              <tbody>
                {snapshot.projects.slice(0, 20).map(project => (
                  <tr
                    key={project.id}
                    className="border-b border-dark-border hover:bg-dark-hover transition-colors"
                  >
                    <td className="py-3 px-4 font-medium">{project.name}</td>
                    <td className="py-3 px-4 text-gray-400 text-sm">{project.full_path}</td>
                    <td className="py-3 px-4">
                      <span className={`px-2 py-1 text-xs rounded ${
                        project.visibility === 'private' ? 'bg-red-900/30 text-red-400' :
                        project.visibility === 'internal' ? 'bg-yellow-900/30 text-yellow-400' :
                        'bg-green-900/30 text-green-400'
                      }`}>
                        {project.visibility}
                      </span>
                    </td>
                    <td className="py-3 px-4 text-gray-400">
                      {project.star_count > 0 ? `⭐ ${project.star_count}` : '-'}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          {snapshot.projects.length > 20 && (
            <p className="text-center text-gray-500 mt-4">
              Showing 20 of {snapshot.projects.length} projects
            </p>
          )}
        </div>
      )}

      {/* Users */}
      {snapshot.users && snapshot.users.length > 0 && (
        <div className="card">
          <h2 className="text-2xl font-semibold mb-4">Users</h2>
          <div className="overflow-x-auto">
            <table className="w-full">
              <thead>
                <tr className="border-b border-dark-border">
                  <th className="text-left py-3 px-4">Name</th>
                  <th className="text-left py-3 px-4">Username</th>
                  <th className="text-left py-3 px-4">Email</th>
                  <th className="text-left py-3 px-4">2FA</th>
                  <th className="text-left py-3 px-4">Admin</th>
                </tr>
              </thead>
              <tbody>
                {snapshot.users.slice(0, 20).map(user => (
                  <tr
                    key={user.id}
                    className="border-b border-dark-border hover:bg-dark-hover transition-colors"
                  >
                    <td className="py-3 px-4 font-medium">{user.name || user.username}</td>
                    <td className="py-3 px-4 text-gray-400">@{user.username}</td>
                    <td className="py-3 px-4 text-gray-400 text-sm">{user.email || '-'}</td>
                    <td className="py-3 px-4">
                      {user.two_factor_enabled ? (
                        <span className="text-xs px-2 py-1 bg-green-900/30 text-green-400 rounded">
                          ✓
                        </span>
                      ) : (
                        <span className="text-xs px-2 py-1 bg-red-900/30 text-red-400 rounded">
                          ✗
                        </span>
                      )}
                    </td>
                    <td className="py-3 px-4">
                      {user.is_admin && (
                        <span className="text-xs px-2 py-1 bg-blue-900/30 text-blue-400 rounded">
                          Admin
                        </span>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          {snapshot.users.length > 20 && (
            <p className="text-center text-gray-500 mt-4">
              Showing 20 of {snapshot.users.length} users
            </p>
          )}
        </div>
      )}

      {/* Snapshot Info */}
      {snapshot.snapshot_time && (
        <div className="text-center text-gray-500 text-sm">
          Last updated: {new Date(snapshot.snapshot_time).toLocaleString()}
        </div>
      )}
    </div>
  )
}

function StatCard({ title, value, subtitle, highlight }) {
  return (
    <div className={`card ${highlight ? 'border-yellow-900/50' : ''}`}>
      <h3 className="text-sm font-medium text-gray-400 mb-2">{title}</h3>
      <p className="text-3xl font-bold mb-1">{value}</p>
      <p className="text-sm text-gray-500">{subtitle}</p>
    </div>
  )
}

export default Dashboard
