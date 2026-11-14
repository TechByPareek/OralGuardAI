const configuredApiUrl = import.meta.env.VITE_API_URL || 'https://oralguard-api.onrender.com'

export const API_BASE_URL = configuredApiUrl.replace(/\/+$/, '')
