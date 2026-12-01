import { Navigate, useLocation } from 'react-router-dom'
import { useAuth } from '../context/auth'

export default function ProtectedRoute({ children }) {
  const { user, loading } = useAuth()
  const location = useLocation()

  if (loading) {
    return <main className="container auth-loading" aria-label="Checking your account"><span className="loading-spinner" /></main>
  }
  if (!user) return <Navigate to="/login" replace state={{ from: location }} />
  return children
}
