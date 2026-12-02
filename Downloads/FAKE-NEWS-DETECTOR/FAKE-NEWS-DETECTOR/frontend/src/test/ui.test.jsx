import { render, screen } from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { vi } from 'vitest'
import ProtectedRoute from '../components/ProtectedRoute'
import { ConfidenceBar, EmptyState, ErrorState, VerdictBadge } from '../components/ui'
import { errorMessage } from '../services/api'

vi.mock('../context/AuthContext', () => ({ useAuth: vi.fn() }))
import { useAuth } from '../context/AuthContext'

describe('verdict components', () => {
  it('renders the prediction label', () => {
    render(<VerdictBadge prediction="Likely Fake" />)
    expect(screen.getByText('Likely Fake')).toBeInTheDocument()
  })

  it('clamps confidence between 0 and 100', () => {
    const { rerender } = render(<ConfidenceBar value={150} prediction="Likely Real" />)
    expect(screen.getByTestId('confidence-fill')).toHaveStyle({ width: '100%' })
    rerender(<ConfidenceBar value={-5} prediction="Likely Real" />)
    expect(screen.getByTestId('confidence-fill')).toHaveStyle({ width: '0%' })
  })

  it('shows empty and error states', () => {
    render(<><EmptyState title="Nothing here" /><ErrorState message="Boom" onRetry={() => {}} /></>)
    expect(screen.getByText('Nothing here')).toBeInTheDocument()
    expect(screen.getByRole('alert')).toHaveTextContent('Boom')
    expect(screen.getByRole('button', { name: /try again/i })).toBeInTheDocument()
  })
})

describe('ProtectedRoute', () => {
  const app = (path) => (
    <MemoryRouter initialEntries={[path]}>
      <Routes>
        <Route path="/login" element={<div>login page</div>} />
        <Route path="/dashboard" element={<div>dashboard page</div>} />
        <Route element={<ProtectedRoute />}><Route path="/secret" element={<div>secret</div>} /></Route>
        <Route element={<ProtectedRoute adminOnly />}><Route path="/admin" element={<div>admin area</div>} /></Route>
      </Routes>
    </MemoryRouter>
  )

  it('redirects guests to login', () => {
    useAuth.mockReturnValue({ user: null, loading: false })
    render(app('/secret'))
    expect(screen.getByText('login page')).toBeInTheDocument()
  })

  it('lets logged-in users through', () => {
    useAuth.mockReturnValue({ user: { role: 'user' }, loading: false })
    render(app('/secret'))
    expect(screen.getByText('secret')).toBeInTheDocument()
  })

  it('blocks non-admins from admin routes', () => {
    useAuth.mockReturnValue({ user: { role: 'user' }, loading: false })
    render(app('/admin'))
    expect(screen.getByText('dashboard page')).toBeInTheDocument()
  })

  it('allows admins', () => {
    useAuth.mockReturnValue({ user: { role: 'admin' }, loading: false })
    render(app('/admin'))
    expect(screen.getByText('admin area')).toBeInTheDocument()
  })
})

describe('errorMessage', () => {
  it('reads API detail strings and validation arrays', () => {
    expect(errorMessage({ response: { data: { detail: 'Nope' } } })).toBe('Nope')
    expect(errorMessage({ response: { data: { detail: [{ msg: 'Value error, bad password' }] } } })).toBe('bad password')
  })
  it('handles network errors and rate limits', () => {
    expect(errorMessage({ code: 'ERR_NETWORK' })).toMatch(/backend is running/)
    expect(errorMessage({ response: { status: 429, data: {} } })).toMatch(/Too many/)
  })
})
