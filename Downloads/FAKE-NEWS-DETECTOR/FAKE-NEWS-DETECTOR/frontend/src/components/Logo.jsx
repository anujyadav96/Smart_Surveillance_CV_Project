import { Link } from 'react-router-dom'
import { FiShield } from 'react-icons/fi'

export default function Logo() {
  return (
    <Link to="/" className="flex items-center gap-2 font-extrabold tracking-tight">
      <span className="grid h-9 w-9 place-items-center rounded-xl bg-gradient-to-br from-brand-cyan to-brand-violet text-[#06101f]"><FiShield /></span>
      <span>FAKE NEWS <span className="text-accent">DETECTOR</span></span>
    </Link>
  )
}
