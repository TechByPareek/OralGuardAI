import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { ChevronDown, LayoutDashboard, LogOut } from 'lucide-react'
import BrandLink from './BrandLink'
import { useAuth } from '../context/auth'

export default function SiteHeader({ children, className = '' }) {
  const { user, logout, loading } = useAuth()
  const [menuOpen, setMenuOpen] = useState(false)
  const navigate = useNavigate()

  const signOut = () => {
    logout()
    setMenuOpen(false)
    navigate('/')
  }

  return (
    <header className={`site-nav ${className}`.trim()}>
      <div className="container nav-inner">
        <BrandLink />
        {children}
        {!loading && (user
          ? (
            <div className="account-menu">
              <button
                className="account-avatar"
                type="button"
                aria-expanded={menuOpen}
                aria-label="Open account menu"
                onClick={() => setMenuOpen(open => !open)}
              >
                {(user.name || user.email || 'U').charAt(0).toUpperCase()} <ChevronDown size={14} />
              </button>
              {menuOpen && (
                <div className="account-dropdown">
                  <span className="account-email">{user.name || user.email}</span>
                  <Link to="/dashboard" onClick={() => setMenuOpen(false)}><LayoutDashboard size={15} /> Dashboard</Link>
                  <button type="button" onClick={signOut}><LogOut size={15} /> Sign out</button>
                </div>
              )}
            </div>
          )
          : <Link className="btn-ghost nav-auth-button" to="/login">Sign in</Link>)}
      </div>
    </header>
  )
}
