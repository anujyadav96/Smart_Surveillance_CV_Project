import { EmptyState, fmtDate } from './ui'

const pct = (v) => `${(v * 100).toFixed(2)}%`

export default function ModelPerformance({ model }) {
  if (!model) return <EmptyState title="No trained model yet" text="Run ml_model/train.py to train and save a model. Its test-set metrics will appear here." />
  const cm = model.confusion_matrix
  return (
    <div className="glass-card p-5">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h2 className="font-bold">Model performance</h2>
        <span className="text-muted text-xs">{model.model_name} · {model.model_version} · dataset: {model.dataset}</span>
      </div>
      <div className="mt-4 grid grid-cols-2 gap-3 md:grid-cols-4">
        {Object.entries(model.metrics).map(([k, v]) => (
          <div key={k} className="rounded-xl border p-3 text-center divider">
            <div className="text-accent text-xl font-extrabold">{pct(v)}</div>
            <div className="text-muted text-xs capitalize">{k === 'f1' ? 'F1-score (macro)' : k}</div>
          </div>
        ))}
      </div>
      <div className="mt-5 grid gap-5 md:grid-cols-2">
        <div>
          <h3 className="text-muted mb-2 text-xs font-bold uppercase tracking-wider">Confusion matrix (test set)</h3>
          <table className="w-full text-center text-sm">
            <thead><tr className="text-muted text-xs"><th /><th>Pred. Fake</th><th>Pred. Real</th></tr></thead>
            <tbody>
              {['Actual Fake', 'Actual Real'].map((label, i) => (
                <tr key={label}><td className="text-muted pr-2 text-left text-xs">{label}</td>
                  {cm[i].map((n, j) => <td key={j} className={`rounded-lg border p-3 font-bold divider ${i === j ? 'bg-verdict-real/10 text-real' : 'bg-verdict-fake/10 text-fake'}`}>{n}</td>)}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <div>
          <h3 className="text-muted mb-2 text-xs font-bold uppercase tracking-wider">Models compared (macro F1)</h3>
          <ul className="space-y-2 text-sm">
            {Object.entries(model.all_models || {}).map(([name, m]) => (
              <li key={name} className="flex justify-between rounded-lg border px-3 py-2 divider">
                <span className={name === model.model_name ? 'text-accent font-semibold' : ''}>{name}{name === model.model_name && ' (selected)'}</span><span>{pct(m.f1)}</span>
              </li>
            ))}
          </ul>
          <p className="text-muted mt-3 text-xs">Trained {fmtDate(model.trained_at)} on {model.n_samples?.toLocaleString()} articles ({model.n_test?.toLocaleString()} held out for testing).</p>
        </div>
      </div>
    </div>
  )
}
