import { useState, useEffect } from 'react'
import axios from 'axios'

function Config() {
  const [config, setConfig] = useState({
    gitlab_token: '',
    gitlab_url: 'https://gitlab.com',
    gitlab_groups: ''
  })
  const [status, setStatus] = useState({ type: '', message: '' })
  const [isSaving, setIsSaving] = useState(false)
  const [isTesting, setIsTesting] = useState(false)
  const [isLoading, setIsLoading] = useState(true)

  useEffect(() => {
    loadConfig()
  }, [])

  const loadConfig = async () => {
    setIsLoading(true)
    try {
      const response = await axios.get('/api/credentials')
      if (response.data.success) {
        const creds = response.data.credentials
        setConfig({
          gitlab_token: creds.gitlab_token,
          gitlab_url: creds.gitlab_url,
          gitlab_groups: creds.gitlab_groups || ''
        })
      }
    } catch (error) {
      // If no credentials found (404), that's okay - user hasn't configured yet
      if (error.response?.status !== 404) {
        console.error('Error loading credentials:', error)
      }
    } finally {
      setIsLoading(false)
    }
  }

  const handleChange = (e) => {
    setConfig({
      ...config,
      [e.target.name]: e.target.value
    })
  }

  const handleSave = async (e) => {
    e.preventDefault()
    setIsSaving(true)
    setStatus({ type: '', message: '' })

    try {
      const response = await axios.post('/api/credentials', {
        gitlab_url: config.gitlab_url,
        gitlab_token: config.gitlab_token,
        gitlab_groups: config.gitlab_groups || null
      })

      if (response.data.success) {
        setStatus({
          type: 'success',
          message: 'Configuration saved successfully!'
        })
      }
    } catch (error) {
      setStatus({
        type: 'error',
        message: error.response?.data?.detail || 'Failed to save configuration'
      })
    } finally {
      setIsSaving(false)
    }
  }

  const handleTest = async () => {
    setIsTesting(true)
    setStatus({ type: '', message: '' })

    try {
      const response = await axios.get('/api/health')

      setStatus({
        type: 'success',
        message: `API connection successful! Database: ${response.data.database_exists ? 'Found' : 'Not found'}`
      })
    } catch (error) {
      setStatus({
        type: 'error',
        message: `Connection failed: ${error.response?.data?.detail || error.message}`
      })
    } finally {
      setIsTesting(false)
    }
  }

  if (isLoading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="text-center">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-white mx-auto mb-4"></div>
          <p className="text-gray-400">Loading configuration...</p>
        </div>
      </div>
    )
  }

  return (
    <div className="max-w-2xl mx-auto">
      <h1 className="text-3xl font-bold mb-8">Configuration</h1>

      <form onSubmit={handleSave} className="card space-y-6">
        <div>
          <label className="block text-sm font-medium mb-2">
            GitLab URL
          </label>
          <input
            type="url"
            name="gitlab_url"
            value={config.gitlab_url}
            onChange={handleChange}
            className="input"
            placeholder="https://gitlab.com"
            required
          />
          <p className="mt-1 text-sm text-gray-500">
            Use https://gitlab.com for GitLab.com or your self-hosted URL
          </p>
        </div>

        <div>
          <label className="block text-sm font-medium mb-2">
            Personal Access Token
          </label>
          <input
            type="password"
            name="gitlab_token"
            value={config.gitlab_token}
            onChange={handleChange}
            className="input"
            placeholder="glpat-xxxxxxxxxxxxx"
            required
          />
          <p className="mt-1 text-sm text-gray-500">
            Token must have read_api, read_user, and read_repository scopes
          </p>
        </div>

        <div>
          <label className="block text-sm font-medium mb-2">
            GitLab Groups (Optional)
          </label>
          <input
            type="text"
            name="gitlab_groups"
            value={config.gitlab_groups}
            onChange={handleChange}
            className="input"
            placeholder="my-group,another-group"
          />
          <p className="mt-1 text-sm text-gray-500">
            Comma-separated group paths. Leave empty to fetch all accessible groups.
          </p>
        </div>

        {status.message && (
          <div className={`p-4 rounded ${
            status.type === 'success' ? 'bg-green-900/20 text-green-400 border border-green-900' :
            status.type === 'error' ? 'bg-red-900/20 text-red-400 border border-red-900' :
            'bg-blue-900/20 text-blue-400 border border-blue-900'
          }`}>
            {status.message}
          </div>
        )}

        <div className="flex gap-4">
          <button
            type="submit"
            className="btn btn-primary flex-1"
            disabled={isSaving}
          >
            {isSaving ? 'Saving...' : 'Save Configuration'}
          </button>

          <button
            type="button"
            onClick={handleTest}
            className="btn btn-secondary"
            disabled={isTesting}
          >
            {isTesting ? 'Testing...' : 'Test Connection'}
          </button>
        </div>
      </form>

      <div className="mt-8 card">
        <h2 className="text-xl font-semibold mb-4">Setup Instructions</h2>
        <ol className="list-decimal list-inside space-y-2 text-gray-400">
          <li>Go to GitLab → Settings → Access Tokens</li>
          <li>Create a token with read_api, read_user, read_repository scopes</li>
          <li>Copy the token (starts with glpat-)</li>
          <li>Paste it above and save</li>
          <li>Your credentials are securely stored and associated with your account</li>
        </ol>
      </div>
    </div>
  )
}

export default Config
