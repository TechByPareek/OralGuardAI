import { Link } from 'react-router-dom'
import { ShieldCheck } from 'lucide-react'

export default function BrandLink({ className = '' }) {
  return (
    <Link
      className={`brand-link ${className}`.trim()}
      to="/"
      aria-label="OralGuard home"
    >
      <span className="brand-mark"><ShieldCheck size={18} /></span>
      <span>OralGuard</span>
    </Link>
  )
}
