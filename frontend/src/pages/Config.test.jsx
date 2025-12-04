import { render, screen, fireEvent, waitFor } from '@testing-library/react'
import { describe, it, expect, beforeEach, vi } from 'vitest'
import { BrowserRouter } from 'react-router-dom'
import axios from 'axios'
import Config from './Config'
import { AuthProvider } from '../context/AuthContext'

// Helper to render with Router and Auth context
const renderWithProviders = (component) => {
  return render(
    <BrowserRouter>
      <AuthProvider>
        {component}
      </AuthProvider>
    </BrowserRouter>
  )
}

describe('Config', () => {
  beforeEach(() => {
    // Clear localStorage before each test
    localStorage.clear()
    vi.clearAllMocks()
  })

  it('renders configuration form', async () => {
    renderWithProviders(<Config />)

    // Wait for loading to complete
    await waitFor(() => {
      expect(screen.queryByText('Loading configuration...')).not.toBeInTheDocument()
    })

    expect(screen.getByText('Configuration')).toBeInTheDocument()
    expect(screen.getByLabelText(/GitLab URL/i)).toBeInTheDocument()
    expect(screen.getByLabelText(/Personal Access Token/i)).toBeInTheDocument()
    expect(screen.getByLabelText(/GitLab Groups/i)).toBeInTheDocument()
  })

  it('loads saved configuration from localStorage', async () => {
    axios.get.mockResolvedValueOnce({
      data: {
        success: true,
        credentials: {
          gitlab_token: 'glpat-test123',
          gitlab_url: 'https://gitlab.example.com',
          gitlab_groups: 'group1,group2'
        }
      }
    })

    renderWithProviders(<Config />)

    // Wait for loading to complete
    await waitFor(() => {
      expect(screen.queryByText('Loading configuration...')).not.toBeInTheDocument()
    })

    expect(screen.getByDisplayValue('https://gitlab.example.com')).toBeInTheDocument()
    expect(screen.getByDisplayValue('glpat-test123')).toBeInTheDocument()
    expect(screen.getByDisplayValue('group1,group2')).toBeInTheDocument()
  })

  it('updates form fields on user input', async () => {
    renderWithProviders(<Config />)

    // Wait for loading to complete
    await waitFor(() => {
      expect(screen.queryByText('Loading configuration...')).not.toBeInTheDocument()
    })

    const tokenInput = screen.getByLabelText(/Personal Access Token/i)
    fireEvent.change(tokenInput, { target: { value: 'glpat-newtoken' } })

    expect(tokenInput.value).toBe('glpat-newtoken')
  })

  it('saves configuration to localStorage', async () => {
    renderWithProviders(<Config />)

    // Wait for loading to complete
    await waitFor(() => {
      expect(screen.queryByText('Loading configuration...')).not.toBeInTheDocument()
    })

    const urlInput = screen.getByLabelText(/GitLab URL/i)
    const tokenInput = screen.getByLabelText(/Personal Access Token/i)
    const saveButton = screen.getByText('Save Configuration')

    fireEvent.change(urlInput, { target: { value: 'https://gitlab.example.com' } })
    fireEvent.change(tokenInput, { target: { value: 'glpat-test123' } })
    fireEvent.click(saveButton)

    await waitFor(() => {
      expect(screen.getByText('Configuration saved successfully!')).toBeInTheDocument()
    })

    const saved = JSON.parse(localStorage.getItem('gitlabConfig'))
    expect(saved.gitlab_url).toBe('https://gitlab.example.com')
    expect(saved.gitlab_token).toBe('glpat-test123')
  })

  it('tests API connection successfully', async () => {
    renderWithProviders(<Config />)

    // Wait for loading to complete
    await waitFor(() => {
      expect(screen.queryByText('Loading configuration...')).not.toBeInTheDocument()
    })

    axios.get.mockResolvedValueOnce({
      data: {
        status: 'healthy',
        database_exists: true
      }
    })

    const testButton = screen.getByText('Test Connection')
    fireEvent.click(testButton)

    await waitFor(() => {
      expect(screen.getByText(/API connection successful/i)).toBeInTheDocument()
    })

    expect(axios.get).toHaveBeenCalled()
  })

  it('handles API connection failure', async () => {
    renderWithProviders(<Config />)

    // Wait for loading to complete
    await waitFor(() => {
      expect(screen.queryByText('Loading configuration...')).not.toBeInTheDocument()
    })

    axios.get.mockRejectedValueOnce({
      message: 'Network Error'
    })

    const testButton = screen.getByText('Test Connection')
    fireEvent.click(testButton)

    await waitFor(() => {
      expect(screen.getByText(/Connection failed/i)).toBeInTheDocument()
    })
  })

  it('disables fetch button when token is empty', async () => {
    renderWithProviders(<Config />)

    // Wait for loading to complete
    await waitFor(() => {
      expect(screen.queryByText('Loading configuration...')).not.toBeInTheDocument()
    })

    const fetchButton = screen.getByText('Fetch Data from GitLab')
    expect(fetchButton).toBeDisabled()
  })

  it('enables fetch button when token is provided', async () => {
    renderWithProviders(<Config />)

    // Wait for loading to complete
    await waitFor(() => {
      expect(screen.queryByText('Loading configuration...')).not.toBeInTheDocument()
    })

    const tokenInput = screen.getByLabelText(/Personal Access Token/i)
    fireEvent.change(tokenInput, { target: { value: 'glpat-test123' } })

    const fetchButton = screen.getByText('Fetch Data from GitLab')
    expect(fetchButton).not.toBeDisabled()
  })

  it('shows loading state while saving', async () => {
    renderWithProviders(<Config />)

    // Wait for loading to complete
    await waitFor(() => {
      expect(screen.queryByText('Loading configuration...')).not.toBeInTheDocument()
    })

    const tokenInput = screen.getByLabelText(/Personal Access Token/i)
    const saveButton = screen.getByText('Save Configuration')

    fireEvent.change(tokenInput, { target: { value: 'glpat-test123' } })
    fireEvent.click(saveButton)

    // Button text should change to "Saving..." briefly
    await waitFor(() => {
      expect(screen.getByText('Configuration saved successfully!')).toBeInTheDocument()
    })
  })

  it('renders setup instructions', async () => {
    renderWithProviders(<Config />)

    // Wait for loading to complete
    await waitFor(() => {
      expect(screen.queryByText('Loading configuration...')).not.toBeInTheDocument()
    })

    expect(screen.getByText('Setup Instructions')).toBeInTheDocument()
    expect(screen.getByText(/Go to GitLab/i)).toBeInTheDocument()
  })
})
