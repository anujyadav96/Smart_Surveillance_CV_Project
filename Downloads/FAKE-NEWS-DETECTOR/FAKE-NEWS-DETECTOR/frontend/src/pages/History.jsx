import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { FiChevronLeft, FiChevronRight, FiClock, FiEye, FiSearch, FiTrash2 } from 'react-icons/fi'
import { EmptyState, ErrorState, Skeleton, VerdictBadge, fmtDate } from '../components/ui'
import { useToast } from '../context/ToastContext'
import useFetch from '../hooks/useFetch'
import { errorMessage, newsApi } from '../services/api'

export default function History() {
  const toast = useToast()
  const [filters, setFilters] = useState({ q: '', classification: '', date_from: '', date_to: '' })
  const [applied, setApplied] = useState(filters)
  const [page, setPage] = useState(1)
  const [confirmId, setConfirmId] = useState(null)

  const params = { page, page_size: 8, ...Object.fromEntries(Object.entries(applied).filter(([, v]) => v)) }
  const { data, loading, error, reload } = useFetch(() => newsApi.history(params), [page, applied])

  useEffect(() => { const t = setTimeout(() => { setApplied((prev) => (JSON.stringify(prev) === JSON.stringify(filters) ? prev : filters)); setPage(1) }, 350); return () => clearTimeout(t) }, [filters])

  const remove = async (id) => {
    try { await newsApi.remove(id); toast.success('Analysis deleted'); setConfirmId(null); reload() } catch (err) { toast.error(errorMessage(err)) }
  }
  const set = (k) => (e) => setFilters({ ...filters, [k]: e.target.value })
  const hasFilters = Object.values(applied).some(Boolean)

  return (
    <div className="space-y-5">
      <div><h1 className="text-3xl font-extrabold">History</h1><p className="text-muted text-sm">Only you can see these analyses.</p></div>

      <div className="glass-card grid gap-3 p-4 md:grid-cols-4">
        <label className="relative md:col-span-1"><span className="sr-only">Search history</span>
          <FiSearch className="text-muted absolute left-3 top-1/2 -translate-y-1/2" />
          <input className="field !pl-9" placeholder="Search text or URL" value={filters.q} onChange={set('q')} /></label>
        <label><span className="sr-only">Classification</span>
          <select className="field" value={filters.classification} onChange={set('classification')}>
            <option value="">All results</option><option>Likely Real</option><option>Likely Fake</option><option>Inconclusive</option>
          </select></label>
        <label><span className="sr-only">From date</span><input type="date" className="field" value={filters.date_from} onChange={set('date_from')} aria-label="From date" /></label>
        <label><span className="sr-only">To date</span><input type="date" className="field" value={filters.date_to} onChange={set('date_to')} aria-label="To date" /></label>
      </div>

      {error ? <ErrorState message={error} onRetry={reload} /> : loading ? (
        <div className="space-y-3">{[0, 1, 2, 3].map((i) => <Skeleton key={i} className="h-20" />)}</div>
      ) : data.items.length === 0 ? (
        hasFilters ? <EmptyState icon={FiSearch} title="No matching analyses" text="Try changing or clearing the filters." />
          : <EmptyState icon={FiClock} title="No history yet" text="Your analyses will be saved here automatically." action={<Link to="/check" className="btn-primary">Check News</Link>} />
      ) : (
        <>
          <div className="glass-card divide-y divider">
            {data.items.map((r) => (
              <div key={r.id} className="flex flex-wrap items-center gap-3 p-4">
                <div className="min-w-0 flex-1">
                  <p className="truncate font-semibold">{r.headline || r.input_text}</p>
                  <p className="text-muted text-xs">{fmtDate(r.created_at)} · {r.source_type}{r.source_url ? ` · ${r.source_url}` : ''}</p>
                </div>
                <span className="text-muted text-sm">{r.confidence}%</span>
                <VerdictBadge prediction={r.prediction} />
                <Link to={`/result/${r.id}`} className="btn-ghost !px-3 !py-1.5 text-sm"><FiEye /> View</Link>
                {confirmId === r.id ? (
                  <span className="flex items-center gap-2 text-sm"><button className="btn-danger" onClick={() => remove(r.id)}>Confirm</button><button className="btn-ghost !px-3 !py-1" onClick={() => setConfirmId(null)}>Cancel</button></span>
                ) : <button className="btn-danger" onClick={() => setConfirmId(r.id)} aria-label="Delete analysis"><FiTrash2 /></button>}
              </div>
            ))}
          </div>
          <div className="flex items-center justify-between text-sm">
            <span className="text-muted">{data.total} result{data.total === 1 ? '' : 's'}</span>
            <div className="flex items-center gap-2">
              <button className="btn-ghost !px-3 !py-2" disabled={page <= 1} onClick={() => setPage(page - 1)} aria-label="Previous page"><FiChevronLeft /></button>
              <span>Page {data.page} of {data.pages}</span>
              <button className="btn-ghost !px-3 !py-2" disabled={page >= data.pages} onClick={() => setPage(page + 1)} aria-label="Next page"><FiChevronRight /></button>
            </div>
          </div>
        </>
      )}
    </div>
  )
}
