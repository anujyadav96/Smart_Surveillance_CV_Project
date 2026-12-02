import { FiAlertTriangle, FiInbox } from 'react-icons/fi'

export const VERDICTS = {
  'Likely Real': { text: 'text-real', bg: 'bg-verdict-real/15', border: 'border-verdict-real', bar: '#10b981', label: 'LIKELY REAL' },
  'Likely Fake': { text: 'text-fake', bg: 'bg-verdict-fake/15', border: 'border-verdict-fake', bar: '#ef4444', label: 'LIKELY FAKE' },
  Inconclusive: { text: 'text-warn', bg: 'bg-verdict-warn/15', border: 'border-verdict-warn', bar: '#f59e0b', label: 'INCONCLUSIVE' },
}
const fallback = VERDICTS.Inconclusive

export function VerdictBadge({ prediction }) {
  const v = VERDICTS[prediction] || fallback
  return (
    <span className={`inline-flex items-center gap-1.5 rounded-full border px-3 py-1 text-xs font-bold ${v.text} ${v.bg} ${v.border}`}>
      <span className="h-1.5 w-1.5 rounded-full bg-current" />
      {prediction}
    </span>
  )
}

export function VerdictRing({ prediction }) {
  const v = VERDICTS[prediction] || fallback
  const [a, b] = v.label.split(' ')
  return (
    <div className={`grid h-44 w-44 place-items-center rounded-full border-[6px] ${v.border} ${v.bg}`} role="img" aria-label={`Verdict: ${prediction}`}>
      <div className="text-center leading-none">
        <div className="text-xs font-semibold text-muted">{b ? a : 'Verdict'}</div>
        <div className={`mt-1 text-3xl font-extrabold ${v.text}`}>{b || a}</div>
      </div>
    </div>
  )
}

export function ConfidenceBar({ value, prediction }) {
  const v = VERDICTS[prediction] || fallback
  const pct = Math.max(0, Math.min(100, Number(value) || 0))
  return (
    <div>
      <div className="mb-2 flex items-baseline justify-between text-sm">
        <span className="text-muted">Model confidence</span>
        <span className={`text-xl font-extrabold ${v.text}`}>{pct}%</span>
      </div>
      <div className="h-3 overflow-hidden rounded-full" style={{ background: 'var(--border)' }} role="progressbar" aria-valuenow={pct} aria-valuemin={0} aria-valuemax={100}>
        <div data-testid="confidence-fill" className="h-full rounded-full transition-all duration-700" style={{ width: `${pct}%`, background: v.bar }} />
      </div>
    </div>
  )
}

export function Skeleton({ className = 'h-6 w-full' }) {
  return <div className={`skeleton ${className}`} aria-hidden="true" />
}

export function EmptyState({ icon: Icon = FiInbox, title, text, action }) {
  return (
    <div className="glass-card flex flex-col items-center px-6 py-14 text-center">
      <span className="grid h-14 w-14 place-items-center rounded-2xl bg-brand-violet/15 text-2xl text-accent"><Icon /></span>
      <h3 className="mt-4 text-lg font-bold">{title}</h3>
      {text && <p className="text-muted mt-1 max-w-sm text-sm">{text}</p>}
      {action && <div className="mt-5">{action}</div>}
    </div>
  )
}

export function ErrorState({ message, onRetry }) {
  return (
    <div className="glass-card flex flex-col items-center px-6 py-12 text-center" role="alert">
      <span className="grid h-14 w-14 place-items-center rounded-2xl bg-verdict-fake/15 text-2xl text-fake"><FiAlertTriangle /></span>
      <h3 className="mt-4 text-lg font-bold">Could not load this data</h3>
      <p className="text-muted mt-1 max-w-sm text-sm">{message}</p>
      {onRetry && <button onClick={onRetry} className="btn-outline mt-5">Try again</button>}
    </div>
  )
}

export function StatCard({ label, value, icon: Icon, tone = 'text-accent', loading }) {
  return (
    <div className="glass-card p-5">
      <div className="flex items-center justify-between">
        <span className="text-muted text-sm font-medium">{label}</span>
        {Icon && <Icon className={`text-xl ${tone}`} />}
      </div>
      {loading ? <Skeleton className="mt-3 h-9 w-24" /> : <div className={`mt-2 text-3xl font-extrabold ${tone}`}>{value}</div>}
    </div>
  )
}

export function Spinner({ className = 'h-5 w-5' }) {
  return <span className={`inline-block animate-spin rounded-full border-2 border-current border-t-transparent ${className}`} aria-label="Loading" />
}

export const fmtDate = (iso) => (iso ? new Date(iso).toLocaleString(undefined, { dateStyle: 'medium', timeStyle: 'short' }) : '-')
