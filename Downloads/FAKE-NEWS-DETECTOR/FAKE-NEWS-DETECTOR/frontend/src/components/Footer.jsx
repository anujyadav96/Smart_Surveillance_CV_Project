import { Link } from 'react-router-dom'
import Logo from './Logo'

export default function Footer() {
  return (
    <footer className="mt-20 border-t divider">
      <div className="mx-auto grid max-w-7xl gap-8 px-4 py-12 sm:px-6 md:grid-cols-3">
        <div>
          <Logo />
          <p className="text-muted mt-3 max-w-xs text-sm">A machine-learning assistant that flags writing patterns common in misleading news.</p>
        </div>
        <div className="text-sm">
          <h4 className="font-bold">Product</h4>
          <ul className="text-muted mt-3 space-y-2">
            <li><Link className="hover:text-accent" to="/check">Check News</Link></li>
            <li><Link className="hover:text-accent" to="/dashboard">Dashboard</Link></li>
            <li><Link className="hover:text-accent" to="/about">About</Link></li>
          </ul>
        </div>
        <div className="text-sm">
          <h4 className="font-bold">Responsible use</h4>
          <p className="text-muted mt-3">Results are model classifications, not fact verification. Confirm important claims with trusted sources.</p>
        </div>
      </div>
      <div className="text-muted border-t py-5 text-center text-xs divider">© {new Date().getFullYear()} Fake News Detector. B.Tech AIML project.</div>
    </footer>
  )
}
