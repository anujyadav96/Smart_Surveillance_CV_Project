import { useRef, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { FiFileText, FiImage, FiLink, FiTrash2, FiUploadCloud, FiZap } from 'react-icons/fi'
import AnalyzingOverlay from '../components/AnalyzingOverlay'
import { Spinner } from '../components/ui'
import { useToast } from '../context/ToastContext'
import { errorMessage, newsApi } from '../services/api'

const MAX_CHARS = 50000
const MIN_CHARS = 20
const SAMPLE = {
  headline: 'City council approves annual transport budget',
  text: 'The city council announced on Tuesday that the annual transport budget was approved after a public hearing. According to a spokesperson for the agency, the full report and survey data will be published next month, and residents can submit comments to the committee until the end of the quarter.',
}
const TABS = [
  { id: 'text', label: 'Text', icon: FiFileText },
  { id: 'url', label: 'URL', icon: FiLink },
  { id: 'image', label: 'Screenshot', icon: FiImage },
]

export default function CheckNews() {
  const [tab, setTab] = useState('text')
  const [headline, setHeadline] = useState('')
  const [text, setText] = useState('')
  const [url, setUrl] = useState('')
  const [file, setFile] = useState(null)
  const [preview, setPreview] = useState(null)
  const [extracted, setExtracted] = useState(false)
  const [busy, setBusy] = useState(null) // 'analyse' | 'ocr'
  const [error, setError] = useState('')
  const fileRef = useRef(null)
  const navigate = useNavigate()
  const toast = useToast()

  const clearAll = () => {
    setHeadline(''); setText(''); setUrl(''); setFile(null); setPreview(null); setExtracted(false); setError('')
    if (fileRef.current) fileRef.current.value = ''
  }
  const loadSample = () => { setTab('text'); setHeadline(SAMPLE.headline); setText(SAMPLE.text); setError('') }

  const finish = (res) => navigate(`/result/${res.id}`)
  const fail = (err) => { const m = errorMessage(err); setError(m); toast.error(m) }

  const analyseText = async () => {
    if (text.trim().length < MIN_CHARS) return setError(`Please enter at least ${MIN_CHARS} characters of article text.`)
    if (text.length > MAX_CHARS) return setError(`Text is too long (max ${MAX_CHARS} characters).`)
    setError(''); setBusy('analyse')
    try { finish(await newsApi.analyzeText({ headline: headline.trim() || null, text, source_type: extracted ? 'image' : 'text' })) }
    catch (err) { fail(err) } finally { setBusy(null) }
  }

  const analyseUrl = async () => {
    try { const u = new URL(url.trim()); if (!['http:', 'https:'].includes(u.protocol)) throw new Error() }
    catch { return setError('Enter a full link starting with http:// or https://') }
    setError(''); setBusy('analyse')
    try { finish(await newsApi.analyzeUrl(url.trim())) } catch (err) { fail(err) } finally { setBusy(null) }
  }

  const pickFile = (f) => {
    setError('')
    if (!f) return
    if (!/\.(jpe?g|png)$/i.test(f.name) || !['image/jpeg', 'image/png'].includes(f.type)) return setError('Only JPG, JPEG or PNG screenshots are supported.')
    if (f.size > 5 * 1024 * 1024) return setError('The image must be smaller than 5 MB.')
    setFile(f); setPreview(URL.createObjectURL(f)); setExtracted(false)
  }

  const runOcr = async () => {
    setError(''); setBusy('ocr')
    try { const r = await newsApi.extractImage(file); setText(r.text); setExtracted(true); toast.success('Text extracted. Review and edit it before analysing.') }
    catch (err) { fail(err) } finally { setBusy(null) }
  }

  const count = text.length
  return (
    <div>
      {busy === 'analyse' && <AnalyzingOverlay />}
      <h1 className="text-3xl font-extrabold">Check News</h1>
      <p className="text-muted mt-1 text-sm">Submit a headline, article, link or screenshot. The result is a model classification, not proof of truth.</p>

      <div className="glass-card mt-6 p-5 sm:p-6">
        <div role="tablist" className="mb-5 flex gap-2">
          {TABS.map(({ id, label, icon: Icon }) => (
            <button key={id} role="tab" aria-selected={tab === id} onClick={() => { setTab(id); setError('') }}
              className={`flex cursor-pointer items-center gap-2 rounded-xl border px-4 py-2 text-sm font-semibold transition ${tab === id ? 'border-brand-cyan bg-brand-cyan/10 text-accent' : 'text-muted divider hover:text-accent'}`}>
              <Icon />{label}
            </button>
          ))}
        </div>

        {tab === 'url' && (
          <div className="space-y-3">
            <label className="block text-sm font-semibold">Article URL
              <input className="field mt-1.5 font-normal" placeholder="https://example.com/news/article" value={url} onChange={(e) => setUrl(e.target.value)} aria-invalid={!!error} />
            </label>
            <p className="text-muted text-xs">The server downloads the page, extracts the readable article text, and analyses it. Private/internal addresses are blocked.</p>
          </div>
        )}

        {tab === 'image' && (
          <div className="space-y-4">
            <label onDragOver={(e) => e.preventDefault()} onDrop={(e) => { e.preventDefault(); pickFile(e.dataTransfer.files[0]) }}
              className="flex cursor-pointer flex-col items-center gap-2 rounded-xl border-2 border-dashed p-8 text-center divider hover:border-brand-cyan">
              <FiUploadCloud className="text-accent text-3xl" />
              <span className="text-sm font-semibold">{file ? file.name : 'Drop a screenshot here or click to browse'}</span>
              <span className="text-muted text-xs">JPG, JPEG or PNG, up to 5 MB</span>
              <input ref={fileRef} type="file" accept=".jpg,.jpeg,.png,image/jpeg,image/png" className="sr-only" onChange={(e) => pickFile(e.target.files[0])} />
            </label>
            {preview && <img src={preview} alt="Uploaded screenshot preview" className="max-h-56 rounded-xl border divider" />}
            {file && !extracted && (
              <button className="btn-outline" onClick={runOcr} disabled={busy === 'ocr'}>{busy === 'ocr' ? <><Spinner /> Reading image...</> : 'Extract text (OCR)'}</button>
            )}
          </div>
        )}

        {(tab === 'text' || (tab === 'image' && extracted)) && (
          <div className="space-y-4">
            {tab === 'text' && (
              <label className="block text-sm font-semibold">Headline <span className="text-muted font-normal">(optional)</span>
                <input className="field mt-1.5 font-normal" maxLength={300} value={headline} onChange={(e) => setHeadline(e.target.value)} placeholder="Paste the headline" />
              </label>
            )}
            <label className="block text-sm font-semibold">{tab === 'image' ? 'Extracted text (editable)' : 'Article text'}
              <textarea className="field mt-1.5 min-h-56 resize-y font-normal" value={text} onChange={(e) => setText(e.target.value)} placeholder="Paste the full article text here..." aria-invalid={!!error && tab !== 'url'} />
            </label>
            <div className={`text-right text-xs ${count > MAX_CHARS ? 'text-fake' : 'text-muted'}`}>{count.toLocaleString()} / {MAX_CHARS.toLocaleString()} characters</div>
          </div>
        )}

        {error && <p className="text-fake mt-3 text-sm font-medium" role="alert">{error}</p>}

        <div className="mt-5 flex flex-wrap items-center gap-3">
          {tab === 'text' && <button className="btn-primary" onClick={analyseText} disabled={!!busy}><FiZap /> Analyse News</button>}
          {tab === 'url' && <button className="btn-primary" onClick={analyseUrl} disabled={!!busy}><FiZap /> Analyse URL</button>}
          {tab === 'image' && extracted && <button className="btn-primary" onClick={analyseText} disabled={!!busy}><FiZap /> Analyse Text</button>}
          {tab === 'text' && <button className="btn-ghost" onClick={loadSample}>Use sample news</button>}
          <button className="btn-ghost" onClick={clearAll}><FiTrash2 /> Clear</button>
        </div>
      </div>
    </div>
  )
}
