import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { vi } from 'vitest'
import { Login, Signup } from '../pages/AuthPages'

const login = vi.fn()
const register = vi.fn()
vi.mock('../context/AuthContext', () => ({ useAuth: () => ({ login, register }) }))
vi.mock('../context/ToastContext', () => ({ useToast: () => ({ success: vi.fn(), error: vi.fn(), info: vi.fn() }) }))

const wrap = (ui) => render(<MemoryRouter>{ui}</MemoryRouter>)

describe('Login form validation', () => {
  it('shows errors and does not call the API for invalid input', async () => {
    wrap(<Login />)
    await userEvent.click(screen.getByRole('button', { name: /log in/i }))
    expect(await screen.findByText(/valid email/i)).toBeInTheDocument()
    expect(login).not.toHaveBeenCalled()
  })

  it('submits valid credentials', async () => {
    login.mockResolvedValue({})
    wrap(<Login />)
    await userEvent.type(screen.getByLabelText('Email'), 'a@b.com')
    await userEvent.type(screen.getByLabelText('Password'), 'Passw0rdX')
    await userEvent.click(screen.getByRole('button', { name: /log in/i }))
    await waitFor(() => expect(login).toHaveBeenCalledWith('a@b.com', 'Passw0rdX'))
  })
})

describe('Signup form validation', () => {
  it('rejects weak passwords', async () => {
    wrap(<Signup />)
    await userEvent.type(screen.getByLabelText('Name'), 'Anuj')
    await userEvent.type(screen.getByLabelText('Email'), 'a@b.com')
    await userEvent.type(screen.getByLabelText('Password'), 'weak')
    await userEvent.click(screen.getByRole('button', { name: /sign up/i }))
    expect(await screen.findByText(/at least one letter and one number/i)).toBeInTheDocument()
    expect(register).not.toHaveBeenCalled()
  })
})
