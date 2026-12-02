import { useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { FiAlertTriangle, FiCheckCircle, FiDownload, FiExternalLink, FiGlobe, FiMessageSquare, FiSearch } from 'react-icons/fi'
import { ConfidenceBar, ErrorState, Skeleton, Spinner, VerdictRing, fmtDate } from '../components/ui'
import { useToast } from '../context/ToastContext'
import useFetch from '../hooks/useFetch'
import { errorMessage, newsApi } from '../services/api'

function Indicator({ icon: Icon, title, children, tone = 'text-accent' }) {
  return (
    <div className="glass-card p-4">
      <div className="flex items-center gap-2 text-sm font-bold"><Icon className={tone} />{title}</div>
      <div className="text-muted mt-2 text-sm">{children}</div>
    </div>
  )
}

export default function Result() {
  const { id } = useParams()
  const toast = useToast()
  const { data: a, loading, error, reload } = useFetch(() => newsApi.item(id), [id])
  const [downloading, setDownloading] = useState(false)

  const download = async () => {
    setDownloading(true)
    try {
      const blob = await newsApi.report(id)
      const href = URL.createObjectURL(blob)
      const link = Object.assign(document.createElement('a'), { href, download: `fake-news-report-${id}.pdf` })
      document.body.appendChild(link); link.click(); link.remove(); URL.revokeObjectURL(href)
    } catch (err) { toast.error(errorMessage(err)) } finally { setDownloading(false) }
  }

  if (error) return <ErrorState message={error} onRetry={reload} />
  if (loading) return <div className="grid gap-5 lg:grid-cols-2"><Skeleton className="h-96" /><Skeleton className="h-96" /></div>

  const fc = a.fact_check || {}
  const sv = a.source_verification
  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-3xl font-extrabold">Analysis Result</h1>
          <p className="text-muted text-sm">{fmtDate(a.created_at)} · {a.model_name} ({a.model_version}) · input: {a.source_type}</p>
        </div>
        <div className="flex gap-2">
          <Link to="/check" className="btn-ghost">New analysis</Link>
          <button className="btn-primary" onClick={download} disabled={downloading}>{downloading ? <Spinner /> : <FiDownload />} Download PDF Report</button>
        </div>
      </div>

      <div className="grid gap-5 lg:grid-cols-5">
        <section className="glass-card p-5 lg:col-span-2">
          <h2 className="text-muted text-xs font-bold uppercase tracking-wider">Analysed text</h2>
          {a.headline && <p className="mt-3 font-bold">{a.headline}</p>}
          {a.source_url && <a href={a.source_url} target="_blank" rel="noreferrer noopener" className="text-accent mt-1 inline-flex items-center gap-1 break-all text-xs">{a.source_url}<FiExternalLink /></a>}
          <div className="hide-scrollbar text-muted mt-3 max-h-96 overflow-y-auto whitespace-pre-line text-sm leading-relaxed">{a.input_text}</div>
        </section>

        <section className="glass-card p-5 lg:col-span-3">
          <div className="flex flex-col items-center gap-6 sm:flex-row">
            <VerdictRing prediction={a.prediction} />
            <div className="w-full flex-1">
              <ConfidenceBar value={a.confidence} prediction={a.prediction} />
              <p className="text-muted mt-3 text-xs">Real {a.probabilities.real}% · Fake {a.probabilities.fake}%. This is the model's score for the text, <strong>not</strong> the probability that the story is factually true.</p>
            </div>
          </div>
        </section>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <Indicator icon={FiGlobe} title="Source verification">
          <p className="text-[var(--text)] font-semibold">{sv.status}</p>
          {sv.domain && <p>{sv.domain} · {sv.https ? 'HTTPS' : 'No HTTPS'}</p>}
          <p className="mt-1 text-xs">{sv.detail}</p>
        </Indicator>
        <Indicator icon={FiSearch} title="Fact-check matches" tone={fc.matches?.length ? 'text-warn' : 'text-accent'}>
          {fc.matches?.length ? <p>{fc.matches.length} related fact-check(s) found below.</p> : <p>{fc.message || 'No matching fact-check found'}</p>}
          {!fc.matches?.length && fc.configured && <p className="mt-1 text-xs">No match does not mean the claim is true or false.</p>}
        </Indicator>
        <Indicator icon={FiMessageSquare} title="Text sentiment">
          <p className="text-[var(--text)] font-semibold">{a.sentiment.label}</p><p>Score {a.sentiment.score} (-1 to +1)</p>
        </Indicator>
        <Indicator icon={FiAlertTriangle} title="Suspicious language" tone={a.suspicious_patterns.length ? 'text-warn' : 'text-real'}>
          {a.suspicious_patterns.length ? <p>{a.suspicious_patterns.length} indicator(s) found (heuristic).</p> : <p>No suspicious patterns detected.</p>}
        </Indicator>
      </div>

      <div className="grid gap-5 lg:grid-cols-2">
        <section className="glass-card p-5">
          <h2 className="font-bold">Important keywords</h2>
          <p className="text-muted mb-3 text-xs">Words that moved the model's score the most (from its learned weights).</p>
          <div className="flex flex-wrap gap-2">
            {a.keywords.map((k) => (
              <span key={k.word} title={`weight ${k.weight}`} className={`rounded-full border px-3 py-1 text-xs font-semibold ${k.direction === 'fake' ? 'text-fake border-verdict-fake/50 bg-verdict-fake/10' : 'text-real border-verdict-real/50 bg-verdict-real/10'}`}>
                {k.word} <span className="opacity-70">→ {k.direction}</span>
              </span>
            ))}
          </div>
        </section>
        <section className="glass-card p-5">
          <h2 className="font-bold">Prediction explanation</h2>
          <p className="text-muted mt-2 text-sm leading-relaxed">{a.explanation}</p>
          {a.suspicious_patterns.length > 0 && (
            <ul className="mt-4 space-y-2 text-sm">
              {a.suspicious_patterns.map((p) => (
                <li key={p.pattern}><span className="text-warn font-semibold">{p.pattern} ({p.count})</span><span className="text-muted"> - {p.description}</span></li>
              ))}
              <li className="text-muted text-xs">These language indicators are simple rules shown for context; they do not affect the model's prediction.</li>
            </ul>
          )}
        </section>
      </div>

      {fc.matches?.length > 0 && (
        <section className="glass-card p-5">
          <h2 className="font-bold">Independent fact-checks</h2>
          <ul className="mt-3 space-y-3">
            {fc.matches.map((m) => (
              <li key={m.article_url} className="rounded-xl border p-3 text-sm divider">
                <p className="font-semibold">{m.claim}</p>
                <p className="text-muted mt-1">{m.source} rated it <strong className="text-warn">{m.rating}</strong>{m.publication_date ? ` · ${new Date(m.publication_date).toLocaleDateString()}` : ''}</p>
                <a href={m.article_url} target="_blank" rel="noreferrer noopener" className="text-accent mt-1 inline-flex items-center gap-1 text-xs">Read the fact-check <FiExternalLink /></a>
              </li>
            ))}
          </ul>
        </section>
      )}

      <section className="glass-card flex gap-3 p-5 text-sm">
        <FiCheckCircle className="text-accent mt-0.5 shrink-0 text-lg" />
        <div><h2 className="font-bold">Model limitations</h2><p className="text-muted mt-1">{a.limitations}</p></div>
      </section>
    </div>
  )
}
