import { useCallback, useEffect, useMemo, useState } from 'react'
import { useLocation, useNavigate } from 'react-router-dom'
import { API_BASE_URL, AUTH_TOKEN_KEY, authFetch, readApiResponse } from '../api'
import { AuthContext } from './auth'

export function AuthProvider({ children }) {
  const navigate = useNavigate()
  const location = useLocation()
  const [user, setUser] = useState(null)
  const [token, setToken] = useState(() => localStorage.getItem(AUTH_TOKEN_KEY))
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    const handleUnauthorized = () => {
      setToken(null)
      setUser(null)
      setLoading(false)
      if (location.pathname !== '/login') {
        navigate('/login', { replace: true, state: { from: location } })
      }
    }
    window.addEventListener('oralguard:unauthorized', handleUnauthorized)
    return () => window.removeEventListener('oralguard:unauthorized', handleUnauthorized)
  }, [location, navigate])

  useEffect(() => {
    let active = true
    if (!token) {
      setUser(null)
      setLoading(false)
      return () => { active = false }
    }

    setLoading(true)
    authFetch(`${API_BASE_URL}/auth/me`)
      .then(readApiResponse)
      .then(profile => {
        if (active) setUser(profile)
      })
      .catch(() => {
        if (active) {
          localStorage.removeItem(AUTH_TOKEN_KEY)
          setToken(null)
          setUser(null)
        }
      })
      .finally(() => {
        if (active) setLoading(false)
      })

    return () => { active = false }
  }, [token])

  const authenticate = useCallback(async (endpoint, credentials) => {
    const response = await authFetch(`${API_BASE_URL}/auth/${endpoint}`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(credentials),
    })
    const data = await readApiResponse(response)
    localStorage.setItem(AUTH_TOKEN_KEY, data.access_token)
    setToken(data.access_token)
    setUser(data.user)
    return data.user
  }, [])

  const register = useCallback((credentials) => authenticate('register', credentials), [authenticate])
  const login = useCallback((credentials) => authenticate('login', credentials), [authenticate])
  const logout = useCallback(() => {
    localStorage.removeItem(AUTH_TOKEN_KEY)
    setToken(null)
    setUser(null)
  }, [])

  const value = useMemo(() => ({ user, token, loading, register, login, logout }), [
    user, token, loading, register, login, logout,
  ])
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

