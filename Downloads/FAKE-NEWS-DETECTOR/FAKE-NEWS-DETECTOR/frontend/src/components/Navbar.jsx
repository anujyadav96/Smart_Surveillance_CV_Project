import { useState } from 'react'
import { Link, NavLink, useNavigate } from 'react-router-dom'
import { FiLogOut, FiMenu, FiX } from 'react-icons/fi'
import { useAuth } from '../context/AuthContext'
import Logo from './Logo'
import ThemeToggle from './ThemeToggle'

const links = [
  { to: '/', label: 'Home' },
  { to: '/check', label: 'Check News' },
  { to: '/dashboard', label: 'Dashboard' },
  { to: '/about', label: 'About' },
]

export default function Navbar() {
  const [open, setOpen] = useState(false)
  const { user, logout } = useAuth()
  const navigate = useNavigate()

  const linkClass = ({ isActive }) =>
    `rounded-lg px-3 py-2 text-sm font-semibold transition ${isActive ? 'text-accent' : 'text-muted hover:text-accent'}`
  const handleLogout = () => { logout(); setOpen(false); navigate('/') }

  const authLinks = user ? (
    <>
      <Link to="/profile" className="px-2 text-sm font-semibold text-muted hover:text-accent" onClick={() => setOpen(false)}>{user.name.split(' ')[0]}</Link>
      <button onClick={handleLogout} className="btn-ghost !px-3 !py-2 text-sm" aria-label="Log out"><FiLogOut /> Logout</button>
    </>
  ) : (
    <>
      <Link to="/login" className="px-3 text-sm font-semibold text-muted hover:text-accent" onClick={() => setOpen(false)}>Login</Link>
      <Link to="/signup" className="btn-primary !py-2 text-sm" onClick={() => setOpen(false)}>Sign Up</Link>
    </>
  )

  return (
    <header className="sticky top-0 z-50 border-b backdrop-blur-xl divider" style={{ background: 'var(--nav-bg)' }}>
      <nav className="mx-auto flex h-16 max-w-7xl items-center justify-between px-4 sm:px-6" aria-label="Main">
        <Logo />
        <div className="hidden items-center gap-1 md:flex">
          {links.map((l) => <NavLink key={l.to} to={l.to} end={l.to === '/'} className={linkClass}>{l.label}</NavLink>)}
        </div>
        <div className="hidden items-center gap-3 md:flex"><ThemeToggle />{authLinks}</div>
        <div className="flex items-center gap-2 md:hidden">
          <ThemeToggle />
          <button onClick={() => setOpen((o) => !o)} aria-label="Toggle menu" aria-expanded={open} className="glass-card grid h-10 w-10 cursor-pointer place-items-center">
            {open ? <FiX /> : <FiMenu />}
          </button>
        </div>
      </nav>
      {open && (
        <div className="flex flex-col gap-1 border-t px-4 py-3 md:hidden divider">
          {links.map((l) => <NavLink key={l.to} to={l.to} end={l.to === '/'} className={linkClass} onClick={() => setOpen(false)}>{l.label}</NavLink>)}
          <div className="mt-2 flex items-center gap-3">{authLinks}</div>
        </div>
      )}
    </header>
  )
}
