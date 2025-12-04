import { render, screen } from '@testing-library/react'
import { describe, it, expect } from 'vitest'
import App from './App'

// Note: App component already includes Router and AuthProvider, so no wrapper needed

describe('App', () => {
  it('renders the application', () => {
    render(<App />)
    expect(screen.getByText('GitLab Connector')).toBeInTheDocument()
  })

  it('renders navigation links', () => {
    render(<App />)

    // Check for navigation links
    const dashboardLinks = screen.getAllByText('Dashboard')
    expect(dashboardLinks.length).toBeGreaterThan(0)

    const configLinks = screen.getAllByText('Configuration')
    expect(configLinks.length).toBeGreaterThan(0)
  })

  it('renders footer', () => {
    render(<App />)
    expect(screen.getByText(/GitLab Connector - Enterprise Data Snapshot Tool/i)).toBeInTheDocument()
  })

  it('renders main content area', () => {
    render(<App />)
    const main = document.querySelector('main')
    expect(main).toBeInTheDocument()
  })
})
