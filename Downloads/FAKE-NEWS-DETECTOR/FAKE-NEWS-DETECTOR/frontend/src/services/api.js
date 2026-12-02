import axios from 'axios'

const TOKEN_KEY = 'fnd-token'
export const tokenStore = {
  get() { try { return localStorage.getItem(TOKEN_KEY) } catch { return null } },
  set(t) { try { localStorage.setItem(TOKEN_KEY, t) } catch { /* ignore */ } },
  clear() { try { localStorage.removeItem(TOKEN_KEY) } catch { /* ignore */ } },
}

const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || 'http://localhost:8000',
  timeout: 45000,
})

api.interceptors.request.use((cfg) => {
  const t = tokenStore.get()
  if (t) cfg.headers.Authorization = `Bearer ${t}`
  return cfg
})

api.interceptors.response.use(
  (r) => r,
  (err) => {
    if (err.response?.status === 401 && tokenStore.get()) window.dispatchEvent(new Event('fnd:unauthorized'))
    return Promise.reject(err)
  },
)

export function errorMessage(err, fallback = 'Something went wrong. Please try again.') {
  const d = err?.response?.data?.detail
  if (typeof d === 'string') return d
  if (Array.isArray(d) && d[0]?.msg) return d[0].msg.replace(/^Value error, /, '')
  if (err?.response?.status === 429) return 'Too many requests. Please wait a moment and try again.'
  if (err?.code === 'ERR_NETWORK') return 'Cannot reach the server. Check that the backend is running.'
  return fallback
}

const data = (p) => p.then((r) => r.data)

export const authApi = {
  register: (b) => data(api.post('/api/auth/register', b)),
  login: (b) => data(api.post('/api/auth/login', b)),
  profile: () => data(api.get('/api/auth/profile')),
  updateProfile: (b) => data(api.put('/api/auth/profile', b)),
  changePassword: (b) => data(api.post('/api/auth/change-password', b)),
  forgot: (b) => data(api.post('/api/auth/forgot-password', b)),
  reset: (b) => data(api.post('/api/auth/reset-password', b)),
}

export const newsApi = {
  analyzeText: (b) => data(api.post('/api/news/analyze', b)),
  analyzeUrl: (url) => data(api.post('/api/news/analyze-url', { url })),
  extractImage: (file) => {
    const fd = new FormData()
    fd.append('file', file)
    fd.append('extract_only', 'true')
    return data(api.post('/api/news/analyze-image', fd))
  },
  history: (params) => data(api.get('/api/news/history', { params })),
  item: (id) => data(api.get(`/api/news/history/${id}`)),
  remove: (id) => data(api.delete(`/api/news/history/${id}`)),
  report: async (id) => (await api.get(`/api/news/history/${id}/report`, { responseType: 'blob' })).data,
}

export const dashApi = {
  stats: () => data(api.get('/api/dashboard/stats')),
  charts: () => data(api.get('/api/dashboard/charts')),
  publicStats: () => data(api.get('/api/dashboard/public')),
}

export const adminApi = {
  users: (params) => data(api.get('/api/admin/users', { params })),
  stats: () => data(api.get('/api/admin/stats')),
  setRole: (id, role) => data(api.patch(`/api/admin/users/${id}`, { role })),
  remove: (id) => data(api.delete(`/api/admin/users/${id}`)),
}

export default api
