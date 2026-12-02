import { FiFileText } from 'react-icons/fi'

export default function AnalyzingOverlay({ message = 'Analysing text with the ML model...' }) {
  return (
    <div className="fixed inset-0 z-[90] grid place-items-center bg-black/60 backdrop-blur-sm" role="alertdialog" aria-live="assertive" aria-label="Analysing">
      <div className="glass-card relative w-72 overflow-hidden p-8 text-center" style={{ background: 'var(--surface-solid)' }}>
        <div className="relative mx-auto grid h-24 w-20 place-items-center overflow-hidden rounded-lg border divider text-3xl text-accent">
          <FiFileText />
          <span className="scan-line absolute left-0 right-0 h-0.5 bg-brand-cyan shadow-[0_0_12px_#22d3ee]" />
        </div>
        <p className="mt-5 font-semibold">{message}</p>
        <p className="text-muted mt-1 text-xs">This usually takes a few seconds.</p>
      </div>
    </div>
  )
}
