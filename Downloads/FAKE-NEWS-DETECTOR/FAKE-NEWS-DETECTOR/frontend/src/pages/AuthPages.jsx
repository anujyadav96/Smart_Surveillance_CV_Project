import { useState } from 'react'
import { Link, useLocation, useNavigate, useSearchParams } from 'react-router-dom'
import { Spinner } from '../components/ui'
import { useAuth } from '../context/AuthContext'
import { useToast } from '../context/ToastContext'
import { authApi, errorMessage } from '../services/api'

const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/
const PASS_RE = /^(?=.*[A-Za-z])(?=.*\d).{8,72}$/

function Shell({ title, subtitle, children, footer }) {
  return (
    <section className="mx-auto grid max-w-md px-4 py-16">
      <div className="glass-card p-8">
        <h1 className="text-2xl font-extrabold">{title}</h1>
        <p className="text-muted mt-1 text-sm">{subtitle}</p>
        <div className="mt-6">{children}</div>
      </div>
      <p className="text-muted mt-5 text-center text-sm">{footer}</p>
    </section>
  )
}

function Field({ label, error, ...props }) {
  return (
    <label className="block text-sm font-semibold">
      {label}
      <input className="field mt-1.5 font-normal" aria-invalid={!!error} {...props} />
      {error && <span className="text-fake mt-1 block text-xs font-medium" role="alert">{error}</span>}
    </label>
  )
}

export function Login() {
  const { login } = useAuth()
  const toast = useToast()
  const navigate = useNavigate()
  const location = useLocation()
  const [form, setForm] = useState({ email: '', password: '' })
  const [errors, setErrors] = useState({})
  const [busy, setBusy] = useState(false)
  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value })

  const submit = async (e) => {
    e.preventDefault()
    const errs = {}
    if (!EMAIL_RE.test(form.email)) errs.email = 'Enter a valid email address'
    if (!form.password) errs.password = 'Enter your password'
    setErrors(errs)
    if (Object.keys(errs).length) return
    setBusy(true)
    try {
      await login(form.email, form.password)
      toast.success('Welcome back!')
      navigate(location.state?.from || '/dashboard', { replace: true })
    } catch (err) { toast.error(errorMessage(err)) } finally { setBusy(false) }
  }

  return (
    <Shell title="Welcome back" subtitle="Log in to analyse news and see your history."
      footer={<>No account? <Link to="/signup" className="text-accent font-semibold">Sign up</Link></>}>
      <form onSubmit={submit} className="space-y-4" noValidate>
        <Field label="Email" type="email" autoComplete="email" value={form.email} onChange={set('email')} error={errors.email} />
        <Field label="Password" type="password" autoComplete="current-password" value={form.password} onChange={set('password')} error={errors.password} />
        <div className="text-right text-sm"><Link to="/forgot-password" className="text-accent">Forgot password?</Link></div>
        <button className="btn-primary w-full" disabled={busy}>{busy ? <Spinner /> : 'Log In'}</button>
      </form>
    </Shell>
  )
}

export function Signup() {
  const { register } = useAuth()
  const toast = useToast()
  const navigate = useNavigate()
  const [form, setForm] = useState({ name: '', email: '', password: '' })
  const [errors, setErrors] = useState({})
  const [busy, setBusy] = useState(false)
  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value })

  const submit = async (e) => {
    e.preventDefault()
    const errs = {}
    if (form.name.trim().length < 2) errs.name = 'Name must be at least 2 characters'
    if (!EMAIL_RE.test(form.email)) errs.email = 'Enter a valid email address'
    if (!PASS_RE.test(form.password)) errs.password = 'Use 8-72 characters with at least one letter and one number'
    setErrors(errs)
    if (Object.keys(errs).length) return
    setBusy(true)
    try {
      await register(form.name.trim(), form.email, form.password)
      toast.success('Account created. Welcome!')
      navigate('/dashboard', { replace: true })
    } catch (err) { toast.error(errorMessage(err)) } finally { setBusy(false) }
  }

  return (
    <Shell title="Create your account" subtitle="Your analysis history stays private to you."
      footer={<>Already registered? <Link to="/login" className="text-accent font-semibold">Log in</Link></>}>
      <form onSubmit={submit} className="space-y-4" noValidate>
        <Field label="Name" autoComplete="name" value={form.name} onChange={set('name')} error={errors.name} />
        <Field label="Email" type="email" autoComplete="email" value={form.email} onChange={set('email')} error={errors.email} />
        <Field label="Password" type="password" autoComplete="new-password" value={form.password} onChange={set('password')} error={errors.password} />
        <button className="btn-primary w-full" disabled={busy}>{busy ? <Spinner /> : 'Sign Up'}</button>
      </form>
    </Shell>
  )
}

export function ForgotPassword() {
  const toast = useToast()
  const [email, setEmail] = useState('')
  const [busy, setBusy] = useState(false)
  const [result, setResult] = useState(null)

  const submit = async (e) => {
    e.preventDefault()
    if (!EMAIL_RE.test(email)) return toast.error('Enter a valid email address')
    setBusy(true)
    try { setResult(await authApi.forgot({ email })) } catch (err) { toast.error(errorMessage(err)) } finally { setBusy(false) }
  }

  return (
    <Shell title="Forgot password" subtitle="We will prepare a single-use reset link valid for 30 minutes."
      footer={<Link to="/login" className="text-accent font-semibold">Back to login</Link>}>
      {result ? (
        <div className="space-y-3 text-sm">
          <p>{result.message}</p>
          {result.dev_reset_link && (
            <p className="rounded-lg border p-3 divider">
              <span className="text-warn font-semibold">Development mode:</span> no email service is configured, so use this link directly:{' '}
              <a className="text-accent break-all underline" href={result.dev_reset_link}>{result.dev_reset_link}</a>
            </p>
          )}
        </div>
      ) : (
        <form onSubmit={submit} className="space-y-4" noValidate>
          <Field label="Email" type="email" value={email} onChange={(e) => setEmail(e.target.value)} />
          <button className="btn-primary w-full" disabled={busy}>{busy ? <Spinner /> : 'Send reset link'}</button>
        </form>
      )}
    </Shell>
  )
}

export function ResetPassword() {
  const [params] = useSearchParams()
  const token = params.get('token')
  const toast = useToast()
  const navigate = useNavigate()
  const [password, setPassword] = useState('')
  const [busy, setBusy] = useState(false)

  const submit = async (e) => {
    e.preventDefault()
    if (!PASS_RE.test(password)) return toast.error('Use 8-72 characters with at least one letter and one number')
    setBusy(true)
    try {
      await authApi.reset({ token, new_password: password })
      toast.success('Password updated. Please log in.')
      navigate('/login')
    } catch (err) { toast.error(errorMessage(err)) } finally { setBusy(false) }
  }

  return (
    <Shell title="Choose a new password" subtitle="Reset links work once." footer={<Link to="/login" className="text-accent font-semibold">Back to login</Link>}>
      {!token ? <p className="text-fake text-sm">This reset link is missing its token. Request a new one.</p> : (
        <form onSubmit={submit} className="space-y-4" noValidate>
          <Field label="New password" type="password" autoComplete="new-password" value={password} onChange={(e) => setPassword(e.target.value)} />
          <button className="btn-primary w-full" disabled={busy}>{busy ? <Spinner /> : 'Reset password'}</button>
        </form>
      )}
    </Shell>
  )
}
