const configuredApiUrl = import.meta.env.VITE_API_URL || 'https://oralguard-api.onrender.com'

export const API_BASE_URL = configuredApiUrl.replace(/\/+$/, '')
export const AUTH_TOKEN_KEY = 'oralguard.accessToken'

export function clearAuthToken() {
  localStorage.removeItem(AUTH_TOKEN_KEY)
  window.dispatchEvent(new Event('oralguard:unauthorized'))
}

export async function authFetch(input, init = {}) {
  const headers = new Headers(init.headers || {})
  const token = localStorage.getItem(AUTH_TOKEN_KEY)
  if (token) headers.set('Authorization', `Bearer ${token}`)

  const response = await fetch(input, { ...init, headers })
  if (response.status === 401) clearAuthToken()
  return response
}

export async function readApiResponse(response) {
  const data = await response.json().catch(() => ({}))
  if (!response.ok) {
    const error = new Error(data.detail || `Request failed (${response.status})`)
    error.status = response.status
    throw error
  }
  return data
}
