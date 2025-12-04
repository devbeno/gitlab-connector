import '@testing-library/jest-dom'
import { afterEach, vi } from 'vitest'
import { cleanup } from '@testing-library/react'

// Cleanup after each test
afterEach(() => {
  cleanup()
})

// Mock localStorage
const localStorageMock = {
  getItem: vi.fn(),
  setItem: vi.fn(),
  removeItem: vi.fn(),
  clear: vi.fn(),
}

global.localStorage = localStorageMock

// Mock axios - default to rejecting with 404 for GET (no credentials configured)
vi.mock('axios', () => ({
  default: {
    get: vi.fn(() => Promise.reject({ response: { status: 404 } })),
    post: vi.fn(() => Promise.resolve({ data: { success: true } })),
    put: vi.fn(() => Promise.resolve({ data: { success: true } })),
    delete: vi.fn(() => Promise.resolve({ data: { success: true } })),
    interceptors: {
      request: {
        use: vi.fn(() => 1),
        eject: vi.fn(),
      },
      response: {
        use: vi.fn(() => 1),
        eject: vi.fn(),
      },
    },
  }
}))
