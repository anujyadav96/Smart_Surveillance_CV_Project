import { useState } from 'react'
import { Spinner, fmtDate } from '../components/ui'
import { useAuth } from '../context/AuthContext'
import { useToast } from '../context/ToastContext'
import useFetch from '../hooks/useFetch'
import { authApi, errorMessage } from '../services/api'

export default function Profile() {
  const { user, setUser } = useAuth()
  const toast = useToast()
  const { data } = useFetch(() => authApi.profile(), [])
  const [name, setName] = useState(user.name)
  const [pw, setPw] = useState({ current_password: '', new_password: '' })
  const [busy, setBusy] = useState('')

  const saveName = async (e) => {
    e.preventDefault()
    if (name.trim().length < 2) return toast.error('Name must be at least 2 characters')
    setBusy('name')
    try { const u = await authApi.updateProfile({ name: name.trim() }); setUser({ ...user, name: u.name }); toast.success('Profile updated') }
    catch (err) { toast.error(errorMessage(err)) } finally { setBusy('') }
  }
  const savePw = async (e) => {
    e.preventDefault()
    setBusy('pw')
    try { await authApi.changePassword(pw); setPw({ current_password: '', new_password: '' }); toast.success('Password changed') }
    catch (err) { toast.error(errorMessage(err)) } finally { setBusy('') }
  }

  return (
    <div className="space-y-5">
      <h1 className="text-3xl font-extrabold">Profile</h1>
      <section className="glass-card grid gap-4 p-5 sm:grid-cols-4">
        {[['Email', user.email], ['Role', user.role], ['Member since', fmtDate(user.created_at)], ['Analyses run', data?.analysis_count ?? '...']].map(([k, v]) => (
          <div key={k}><div className="text-muted text-xs">{k}</div><div className="mt-1 break-all font-semibold capitalize">{v}</div></div>
        ))}
      </section>
      <div className="grid gap-5 lg:grid-cols-2">
        <form onSubmit={saveName} className="glass-card space-y-4 p-5">
          <h2 className="font-bold">Display name</h2>
          <input className="field" value={name} onChange={(e) => setName(e.target.value)} maxLength={60} aria-label="Display name" />
          <button className="btn-primary" disabled={busy === 'name'}>{busy === 'name' ? <Spinner /> : 'Save name'}</button>
        </form>
        <form onSubmit={savePw} className="glass-card space-y-4 p-5">
          <h2 className="font-bold">Change password</h2>
          <input className="field" type="password" placeholder="Current password" autoComplete="current-password" value={pw.current_password} onChange={(e) => setPw({ ...pw, current_password: e.target.value })} />
          <input className="field" type="password" placeholder="New password (8+ chars, letter and number)" autoComplete="new-password" value={pw.new_password} onChange={(e) => setPw({ ...pw, new_password: e.target.value })} />
          <button className="btn-primary" disabled={busy === 'pw'}>{busy === 'pw' ? <Spinner /> : 'Update password'}</button>
        </form>
      </div>
    </div>
  )
}
