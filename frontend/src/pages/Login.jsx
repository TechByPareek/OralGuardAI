import { useEffect, useState } from 'react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import { Eye, EyeOff, ShieldCheck } from 'lucide-react'
import { motion } from 'framer-motion'
import BrandLink from '../components/BrandLink'
import { useAuth } from '../context/auth'

export default function Login() {
  const [mode, setMode] = useState('login')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [name, setName] = useState('')
  const [showPassword, setShowPassword] = useState(false)
  const [error, setError] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const { user, login, register } = useAuth()
  const location = useLocation()
  const navigate = useNavigate()
  const returnTo = location.state?.from
  const guestDestination = returnTo === '/dashboard' || returnTo?.pathname === '/dashboard'
    ? '/'
    : returnTo || '/'

  useEffect(() => {
    if (user) navigate(returnTo || '/dashboard', { replace: true })
  }, [navigate, returnTo, user])

  const switchMode = nextMode => {
    setMode(nextMode)
    setError('')
  }

  const handleSubmit = async event => {
    event.preventDefault()
    setSubmitting(true)
    setError('')
    try {
      if (mode === 'register') await register({ email, password, name: name.trim() || undefined })
      else await login({ email, password })

      const destination = returnTo || '/dashboard'
      navigate(destination, { replace: true })
    } catch (requestError) {
      if (mode === 'register' && requestError.status === 409) {
        setError('This email is already registered')
      } else if (mode === 'login' && requestError.status === 401) {
        setError('Incorrect email or password')
      } else {
        setError(requestError.message || 'Unable to continue. Please try again.')
      }
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="page-shell auth-page">
      <header className="auth-topbar container"><BrandLink /><Link to="/">Back to OralGuard</Link></header>
      <main className="auth-main container">
        <motion.section className="auth-card glass-card" initial={{ opacity: 0, y: 14 }} animate={{ opacity: 1, y: 0 }}>
          <span className="auth-icon"><ShieldCheck size={20} /></span>
          <p className="eyebrow">Optional account</p>
          <h1>{mode === 'login' ? 'Welcome back' : 'Save reports privately'}</h1>
          <p className="auth-description">Guest mode stores nothing. Sign in only if you want to save your reports. They are private to you and you can delete them anytime.</p>

          <div className="auth-tabs" role="tablist" aria-label="Account action">
            <button type="button" role="tab" aria-selected={mode === 'login'} className={mode === 'login' ? 'active' : ''} onClick={() => switchMode('login')}>Sign in</button>
            <button type="button" role="tab" aria-selected={mode === 'register'} className={mode === 'register' ? 'active' : ''} onClick={() => switchMode('register')}>Create account</button>
          </div>

          <form className="auth-form" onSubmit={handleSubmit}>
            {mode === 'register' && (
              <label className="auth-field">Name <span>(optional)</span>
                <input autoComplete="name" value={name} onChange={event => setName(event.target.value)} maxLength={100} />
              </label>
            )}
            <label className="auth-field">Email
              <input type="email" autoComplete="email" required value={email} onChange={event => setEmail(event.target.value)} />
            </label>
            <label className="auth-field">Password
              <span className="password-input-wrap">
                <input type={showPassword ? 'text' : 'password'} autoComplete={mode === 'login' ? 'current-password' : 'new-password'} minLength={8} maxLength={128} required value={password} onChange={event => setPassword(event.target.value)} />
                <button type="button" className="password-toggle" aria-label={showPassword ? 'Hide password' : 'Show password'} onClick={() => setShowPassword(show => !show)}>
                  {showPassword ? <EyeOff size={17} /> : <Eye size={17} />}
                </button>
              </span>
              {mode === 'register' && <small>Use at least 8 characters.</small>}
            </label>
            {error && <p className="form-error" role="alert">{error}</p>}
            <button className="btn-primary auth-submit" type="submit" disabled={submitting}>
              {submitting ? 'Please wait…' : mode === 'login' ? 'Sign in' : 'Create account'}
            </button>
          </form>

          <Link className="guest-link" to={guestDestination}>Continue as guest</Link>
          <p className="auth-privacy"><Link to="/privacy">Read our privacy details</Link></p>
        </motion.section>
      </main>
    </div>
  )
}
