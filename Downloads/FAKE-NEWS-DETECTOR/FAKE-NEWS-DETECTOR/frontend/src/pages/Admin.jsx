import { useEffect, useState } from 'react'
import { FiActivity, FiCheckCircle, FiHelpCircle, FiSearch, FiTrash2, FiUsers, FiXCircle } from 'react-icons/fi'
import { DailyArea, DistributionDonut } from '../components/Charts'
import ModelPerformance from '../components/ModelPerformance'
import { EmptyState, ErrorState, Skeleton, StatCard, fmtDate } from '../components/ui'
import { useAuth } from '../context/AuthContext'
import { useToast } from '../context/ToastContext'
import useFetch from '../hooks/useFetch'
import { adminApi, errorMessage } from '../services/api'

export default function Admin() {
  const { user: me } = useAuth()
  const toast = useToast()
  const stats = useFetch(() => adminApi.stats(), [])
  const [q, setQ] = useState('')
  const [applied, setApplied] = useState('')
  const [page, setPage] = useState(1)
  const [confirmId, setConfirmId] = useState(null)
  const users = useFetch(() => adminApi.users({ page, page_size: 8, q: applied || undefined }), [page, applied])
  const s = stats.data

  useEffect(() => { const t = setTimeout(() => { setApplied(q); setPage(1) }, 350); return () => clearTimeout(t) }, [q])

  const refresh = () => { users.reload(); stats.reload() }
  const toggleRole = async (u) => {
    try { await adminApi.setRole(u.id, u.role === 'admin' ? 'user' : 'admin'); toast.success('Role updated'); refresh() } catch (err) { toast.error(errorMessage(err)) }
  }
  const remove = async (u) => {
    try { await adminApi.remove(u.id); toast.success('User deleted'); setConfirmId(null); refresh() } catch (err) { toast.error(errorMessage(err)) }
  }

  if (stats.error) return <ErrorState message={stats.error} onRetry={stats.reload} />
  return (
    <div className="space-y-5">
      <div><h1 className="text-3xl font-extrabold">Admin Dashboard</h1><p className="text-muted text-sm">Platform-wide statistics and user management.</p></div>
      <div className="grid grid-cols-2 gap-4 xl:grid-cols-5">
        <StatCard label="Registered users" value={s?.total_users} icon={FiUsers} loading={stats.loading} />
        <StatCard label="Analysis requests" value={s?.total_analyses} icon={FiActivity} loading={stats.loading} />
        <StatCard label="Likely Real" value={s?.likely_real} icon={FiCheckCircle} tone="text-real" loading={stats.loading} />
        <StatCard label="Likely Fake" value={s?.likely_fake} icon={FiXCircle} tone="text-fake" loading={stats.loading} />
        <StatCard label="Inconclusive" value={s?.inconclusive} icon={FiHelpCircle} tone="text-warn" loading={stats.loading} />
      </div>

      <div className="grid gap-5 lg:grid-cols-3">
        <section className="glass-card p-5 lg:col-span-2"><h2 className="mb-2 font-bold">Platform activity (14 days)</h2>{stats.loading ? <Skeleton className="h-64" /> : <DailyArea data={s.charts.daily} />}</section>
        <section className="glass-card p-5"><h2 className="mb-2 font-bold">Prediction statistics</h2>{stats.loading ? <Skeleton className="h-64" /> : <DistributionDonut data={s.charts.distribution} />}</section>
      </div>

      <section className="glass-card p-5">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <h2 className="font-bold">User management</h2>
          <label className="relative w-full sm:w-64"><span className="sr-only">Search users</span><FiSearch className="text-muted absolute left-3 top-1/2 -translate-y-1/2" />
            <input className="field !py-2 !pl-9" placeholder="Search name or email" value={q} onChange={(e) => setQ(e.target.value)} /></label>
        </div>
        {users.error ? <div className="mt-4"><ErrorState message={users.error} onRetry={users.reload} /></div> : users.loading ? <Skeleton className="mt-4 h-40" /> :
          users.data.items.length === 0 ? <div className="mt-4"><EmptyState icon={FiUsers} title="No users found" /></div> : (
            <div className="mt-4 overflow-x-auto">
              <table className="w-full min-w-[40rem] text-left text-sm">
                <thead className="text-muted text-xs uppercase"><tr><th className="py-2">Name</th><th>Email</th><th>Role</th><th>Analyses</th><th>Joined</th><th /></tr></thead>
                <tbody className="divide-y divider">
                  {users.data.items.map((u) => (
                    <tr key={u.id}>
                      <td className="py-3 font-semibold">{u.name}</td><td className="text-muted">{u.email}</td>
                      <td><span className={`rounded-full border px-2 py-0.5 text-xs font-bold ${u.role === 'admin' ? 'text-accent border-brand-cyan' : 'text-muted divider'}`}>{u.role}</span></td>
                      <td>{u.analysis_count}</td><td className="text-muted">{fmtDate(u.created_at)}</td>
                      <td className="text-right">{u.id !== me.id && (confirmId === u.id ? (
                        <span className="inline-flex gap-2"><button className="btn-danger" onClick={() => remove(u)}>Confirm delete</button><button className="btn-ghost !px-3 !py-1 text-sm" onClick={() => setConfirmId(null)}>Cancel</button></span>
                      ) : (
                        <span className="inline-flex gap-2"><button className="btn-ghost !px-3 !py-1 text-sm" onClick={() => toggleRole(u)}>{u.role === 'admin' ? 'Make user' : 'Make admin'}</button>
                          <button className="btn-danger" onClick={() => setConfirmId(u.id)} aria-label={`Delete ${u.name}`}><FiTrash2 /></button></span>
                      ))}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
              <div className="mt-3 flex items-center justify-between text-sm"><span className="text-muted">{users.data.total} users</span>
                <span className="flex items-center gap-2"><button className="btn-ghost !px-3 !py-1" disabled={page <= 1} onClick={() => setPage(page - 1)}>Prev</button>
                  <span>{users.data.page} / {users.data.pages}</span><button className="btn-ghost !px-3 !py-1" disabled={page >= users.data.pages} onClick={() => setPage(page + 1)}>Next</button></span></div>
            </div>
          )}
      </section>

      {stats.loading ? <Skeleton className="h-64" /> : (
        <>
          <ModelPerformance model={s.model} />
          {s.model && (
            <section className="glass-card p-5 text-sm"><h2 className="mb-3 font-bold">Dataset and model version</h2>
              <dl className="grid gap-3 sm:grid-cols-4">{[['Model version', s.model.model_version], ['Dataset', s.model.dataset], ['Training articles', s.model.n_samples?.toLocaleString()], ['Cached fact-checks', s.fact_checks_cached]].map(([k, v]) => (
                <div key={k}><dt className="text-muted text-xs">{k}</dt><dd className="font-semibold">{v}</dd></div>))}</dl></section>
          )}
        </>
      )}
    </div>
  )
}
