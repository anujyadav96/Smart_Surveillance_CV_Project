import { FiMoon, FiSun } from 'react-icons/fi'
import { useTheme } from '../context/ThemeContext'

export default function ThemeToggle() {
  const { theme, toggleTheme } = useTheme()
  return (
    <button onClick={toggleTheme} aria-label={theme === 'dark' ? 'Switch to light mode' : 'Switch to dark mode'}
      className="glass-card grid h-10 w-10 cursor-pointer place-items-center transition hover:scale-105">
      {theme === 'dark' ? <FiSun /> : <FiMoon />}
    </button>
  )
}
