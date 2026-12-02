import { Link } from 'react-router-dom'
import { FiActivity, FiAlertTriangle, FiCheckCircle, FiHelpCircle, FiSearch, FiXCircle } from 'react-icons/fi'
import { DailyArea, DistributionDonut, MonthlyBars } from '../components/Charts'
import ModelPerformance from '../components/ModelPerformance'
import { EmptyState, ErrorState, Skeleton, StatCard, VerdictBadge, fmtDate } from '../components/ui'
import useFetch from '../hooks/useFetch'
import { dashApi } from '../services/api'

export default function Dashboard() {
  const stats = useFetch(() => dashApi.stats(), [])
  const charts = useFetch(() => dashApi.charts(), [])
  const s = stats.data

  if (stats.error) return <ErrorState message={stats.error} onRetry={stats.reload} />
  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div><h1 className="text-3xl font-extrabold">Dashboard</h1><p className="text-muted text-sm">Your analysis activity, calculated from your saved records.</p></div>
        <Link to="/check" className="btn-primary"><FiSearch /> New analysis</Link>
      </div>

      <div className="grid grid-cols-2 gap-4 xl:grid-cols-4">
        <StatCard label="Total analysed" value={s?.total} icon={FiActivity} loading={stats.loading} />
        <StatCard label="Likely Real" value={s?.likely_real} icon={FiCheckCircle} tone="text-real" loading={stats.loading} />
        <StatCard label="Likely Fake" value={s?.likely_fake} icon={FiXCircle} tone="text-fake" loading={stats.loading} />
        <StatCard label="Inconclusive" value={s?.inconclusive} icon={FiHelpCircle} tone="text-warn" loading={stats.loading} />
      </div>

      {charts.error ? <ErrorState message={charts.error} onRetry={charts.reload} /> : (
        <div className="grid gap-5 lg:grid-cols-3">
          <section className="glass-card p-5 lg:col-span-2"><h2 className="mb-2 font-bold">Daily detection activity (14 days)</h2>
            {charts.loading ? <Skeleton className="h-64" /> : <DailyArea data={charts.data.daily} />}</section>
          <section className="glass-card p-5"><h2 className="mb-2 font-bold">Real vs Fake distribution</h2>
            {charts.loading ? <Skeleton className="h-64" /> : <DistributionDonut data={charts.data.distribution} />}</section>
          <section className="glass-card p-5 lg:col-span-3"><h2 className="mb-2 font-bold">Monthly analyses</h2>
            {charts.loading ? <Skeleton className="h-64" /> : <MonthlyBars data={charts.data.monthly} />}</section>
        </div>
      )}

      <section>
        <div className="mb-3 flex items-center justify-between"><h2 className="font-bold">Recent analyses</h2><Link to="/history" className="text-accent text-sm font-semibold">View all</Link></div>
        {stats.loading ? <Skeleton className="h-40" /> : s.recent.length === 0 ? (
          <EmptyState icon={FiAlertTriangle} title="Nothing analysed yet" text="Run your first analysis and it will show up here." action={<Link to="/check" className="btn-primary">Check News</Link>} />
        ) : (
          <div className="glass-card divide-y divider">
            {s.recent.map((r) => (
              <Link key={r.id} to={`/result/${r.id}`} className="flex flex-wrap items-center justify-between gap-3 p-4 transition hover:bg-white/5">
                <div className="min-w-0 flex-1"><p className="truncate font-semibold">{r.headline || r.input_text}</p><p className="text-muted text-xs">{fmtDate(r.created_at)} · {r.source_type}</p></div>
                <div className="flex items-center gap-3"><span className="text-muted text-sm">{r.confidence}%</span><VerdictBadge prediction={r.prediction} /></div>
              </Link>
            ))}
          </div>
        )}
      </section>

      {stats.loading ? <Skeleton className="h-64" /> : <ModelPerformance model={s.model} />}
    </div>
  )
}
