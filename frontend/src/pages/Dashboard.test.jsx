import { render, screen, fireEvent, waitFor } from '@testing-library/react'
import { describe, it, expect, beforeEach, vi } from 'vitest'
import { BrowserRouter } from 'react-router-dom'
import axios from 'axios'
import Dashboard from './Dashboard'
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

const mockSnapshotData = {
  snapshot_time: '2023-12-04T10:30:00',
  statistics: {
    total_groups: 5,
    total_projects: 23,
    total_users: 15,
    users_with_2fa: 10
  },
  groups: [
    {
      id: 1,
      name: 'Test Group',
      full_path: 'test-group',
      visibility: 'private',
      description: 'Test group description'
    },
    {
      id: 2,
      name: 'Public Group',
      full_path: 'public-group',
      visibility: 'public'
    }
  ],
  projects: [
    {
      id: 100,
      name: 'Test Project',
      full_path: 'test-group/test-project',
      visibility: 'private',
      description: 'Test project description',
      star_count: 5,
      forks_count: 2,
      default_branch: 'main'
    }
  ],
  users: [
    {
      id: 1,
      username: 'john.doe',
      name: 'John Doe',
      email: 'john@example.com',
      two_factor_enabled: true,
      is_admin: false
    },
    {
      id: 2,
      username: 'jane.admin',
      name: 'Jane Admin',
      email: 'jane@example.com',
      two_factor_enabled: false,
      is_admin: true
    }
  ]
}

describe('Dashboard', () => {
  beforeEach(() => {
    localStorage.clear()
    vi.clearAllMocks()
  })

  it('shows loading state initially', () => {
    axios.get.mockImplementation(() => new Promise(() => {})) // Never resolves

    renderWithProviders(<Dashboard />)

    expect(screen.getByText('Loading dashboard...')).toBeInTheDocument()
  })

  it('displays snapshot data successfully', async () => {
    axios.get.mockResolvedValueOnce({ data: mockSnapshotData })

    renderWithProviders(<Dashboard />)

    await waitFor(() => {
      expect(screen.getByText('Dashboard')).toBeInTheDocument()
    })

    // Check statistics
    expect(screen.getByText('Groups')).toBeInTheDocument()
    expect(screen.getByText('5')).toBeInTheDocument()
    expect(screen.getByText('Projects')).toBeInTheDocument()
    expect(screen.getByText('23')).toBeInTheDocument()
    expect(screen.getByText('Users')).toBeInTheDocument()
    expect(screen.getByText('15')).toBeInTheDocument()
  })

  it('displays 2FA coverage percentage', async () => {
    axios.get.mockResolvedValueOnce({ data: mockSnapshotData })

    renderWithProviders(<Dashboard />)

    await waitFor(() => {
      expect(screen.getByText('10 / 15')).toBeInTheDocument()
      expect(screen.getByText('67% coverage')).toBeInTheDocument()
    })
  })

  it('displays groups list', async () => {
    axios.get.mockResolvedValueOnce({ data: mockSnapshotData })

    renderWithProviders(<Dashboard />)

    await waitFor(() => {
      expect(screen.getByText('test-group')).toBeInTheDocument()
      expect(screen.getByText('public-group')).toBeInTheDocument()
      expect(screen.getByText('Test group description')).toBeInTheDocument()
    })
  })

  it('displays projects grid', async () => {
    axios.get.mockResolvedValueOnce({ data: mockSnapshotData })

    renderWithProviders(<Dashboard />)

    await waitFor(() => {
      expect(screen.getByText('Test Project')).toBeInTheDocument()
      expect(screen.getByText('test-group/test-project')).toBeInTheDocument()
      expect(screen.getByText('Test project description')).toBeInTheDocument()
    })
  })

  it('displays users grid with 2FA status', async () => {
    axios.get.mockResolvedValueOnce({ data: mockSnapshotData })

    renderWithProviders(<Dashboard />)

    await waitFor(() => {
      expect(screen.getByText('John Doe')).toBeInTheDocument()
      expect(screen.getByText('@john.doe')).toBeInTheDocument()
      expect(screen.getByText('2FA ✓')).toBeInTheDocument()

      expect(screen.getByText('Jane Admin')).toBeInTheDocument()
      expect(screen.getByText('No 2FA')).toBeInTheDocument()
      expect(screen.getByText('Admin')).toBeInTheDocument()
    })
  })

  it('displays snapshot timestamp', async () => {
    axios.get.mockResolvedValueOnce({ data: mockSnapshotData })

    renderWithProviders(<Dashboard />)

    await waitFor(() => {
      expect(screen.getByText(/Last updated:/i)).toBeInTheDocument()
    })
  })

  it('handles 404 error (no data)', async () => {
    axios.get.mockRejectedValueOnce({
      response: { status: 404 }
    })

    renderWithProviders(<Dashboard />)

    await waitFor(() => {
      expect(screen.getByText('Error')).toBeInTheDocument()
      expect(screen.getByText(/No data found/i)).toBeInTheDocument()
    })
  })

  it('handles 401 authentication error', async () => {
    axios.get.mockRejectedValueOnce({
      response: { status: 401 }
    })

    renderWithProviders(<Dashboard />)

    await waitFor(() => {
      expect(screen.getByText(/Authentication failed/i)).toBeInTheDocument()
    })
  })

  it('handles 403 forbidden error', async () => {
    axios.get.mockRejectedValueOnce({
      response: { status: 403 }
    })

    renderWithProviders(<Dashboard />)

    await waitFor(() => {
      expect(screen.getByText(/Authentication failed/i)).toBeInTheDocument()
    })
  })

  it('handles generic API error', async () => {
    axios.get.mockRejectedValueOnce({
      response: {
        data: { detail: 'Internal server error' }
      }
    })

    renderWithProviders(<Dashboard />)

    await waitFor(() => {
      expect(screen.getByText('Internal server error')).toBeInTheDocument()
    })
  })

  it('shows retry button on error', async () => {
    axios.get.mockRejectedValueOnce({
      response: { status: 404 }
    })

    renderWithProviders(<Dashboard />)

    await waitFor(() => {
      const retryButton = screen.getByText('Retry')
      expect(retryButton).toBeInTheDocument()
    })
  })

  it('refetches data when retry button is clicked', async () => {
    axios.get
      .mockRejectedValueOnce({ response: { status: 404 } })
      .mockResolvedValueOnce({ data: mockSnapshotData })

    renderWithProviders(<Dashboard />)

    await waitFor(() => {
      expect(screen.getByText(/No data found/i)).toBeInTheDocument()
    })

    const retryButton = screen.getByText('Retry')
    fireEvent.click(retryButton)

    await waitFor(() => {
      expect(screen.getByText('Dashboard')).toBeInTheDocument()
      expect(screen.getByText('5')).toBeInTheDocument() // Groups count
    })

    expect(axios.get).toHaveBeenCalledTimes(2)
  })

  it('refetches data when refresh button is clicked', async () => {
    axios.get.mockResolvedValue({ data: mockSnapshotData })

    renderWithProviders(<Dashboard />)

    await waitFor(() => {
      expect(screen.getByText('Dashboard')).toBeInTheDocument()
    })

    const refreshButton = screen.getByText('Refresh')
    fireEvent.click(refreshButton)

    await waitFor(() => {
      expect(axios.get).toHaveBeenCalledTimes(2)
    })
  })

  it('applies correct visibility badges for groups', async () => {
    axios.get.mockResolvedValueOnce({ data: mockSnapshotData })

    renderWithProviders(<Dashboard />)

    await waitFor(() => {
      const visibilityBadges = screen.getAllByText(/private|public/i)
      expect(visibilityBadges.length).toBeGreaterThan(0)
    })
  })

  it('limits displayed projects to 20', async () => {
    const manyProjects = Array.from({ length: 25 }, (_, i) => ({
      id: i,
      name: `Project ${i}`,
      full_path: `group/project-${i}`,
      visibility: 'private'
    }))

    axios.get.mockResolvedValueOnce({
      data: {
        ...mockSnapshotData,
        projects: manyProjects
      }
    })

    renderWithProviders(<Dashboard />)

    await waitFor(() => {
      expect(screen.getByText('Showing 20 of 25 projects')).toBeInTheDocument()
    })
  })

  it('limits displayed users to 20', async () => {
    const manyUsers = Array.from({ length: 25 }, (_, i) => ({
      id: i,
      username: `user${i}`,
      name: `User ${i}`,
      two_factor_enabled: i % 2 === 0
    }))

    axios.get.mockResolvedValueOnce({
      data: {
        ...mockSnapshotData,
        users: manyUsers
      }
    })

    renderWithProviders(<Dashboard />)

    await waitFor(() => {
      expect(screen.getByText('Showing 20 of 25 users')).toBeInTheDocument()
    })
  })
})
