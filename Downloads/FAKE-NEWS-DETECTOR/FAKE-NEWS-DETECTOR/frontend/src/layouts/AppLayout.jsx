import { NavLink, Outlet, useLocation } from 'react-router-dom'
import { FiClock, FiGrid, FiSearch, FiShield, FiUser } from 'react-icons/fi'
import Navbar from '../components/Navbar'
import PageTransition from '../components/PageTransition'
import { useAuth } from '../context/AuthContext'

export default function AppLayout() {
  const { user } = useAuth()
  const { pathname } = useLocation()
  const items = [
    { to: '/dashboard', label: 'Overview', icon: FiGrid },
    { to: '/check', label: 'Check News', icon: FiSearch },
    { to: '/history', label: 'History', icon: FiClock },
    { to: '/profile', label: 'Profile', icon: FiUser },
    ...(user?.role === 'admin' ? [{ to: '/admin', label: 'Admin', icon: FiShield }] : []),
  ]
  const cls = ({ isActive }) =>
    `flex items-center gap-3 whitespace-nowrap rounded-xl px-4 py-2.5 text-sm font-semibold transition ${
      isActive ? 'bg-brand-violet/20 text-accent' : 'text-muted hover:text-accent'}`

  return (
    <div className="min-h-screen">
      <Navbar />
      <div className="mx-auto flex max-w-[88rem] flex-col gap-6 px-4 py-6 sm:px-6 lg:flex-row">
        <aside className="lg:w-60 lg:shrink-0">
          <nav className="glass-card hide-scrollbar flex gap-1 overflow-x-auto p-2 lg:sticky lg:top-24 lg:flex-col" aria-label="Workspace">
            {items.map(({ to, label, icon: Icon }) => (
              <NavLink key={to} to={to} className={cls}><Icon className="text-lg" />{label}</NavLink>
            ))}
          </nav>
        </aside>
        <main className="min-w-0 flex-1"><PageTransition key={pathname}><Outlet /></PageTransition></main>
      </div>
    </div>
  )
}
