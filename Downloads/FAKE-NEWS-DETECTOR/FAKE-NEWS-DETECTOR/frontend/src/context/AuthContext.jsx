import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react'
import { authApi, tokenStore } from '../services/api'

const AuthContext = createContext(null)

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null)
  const [loading, setLoading] = useState(!!tokenStore.get())

  const logout = useCallback(() => { tokenStore.clear(); setUser(null) }, [])

  useEffect(() => {
    if (!tokenStore.get()) return
    authApi.profile().then(setUser).catch(() => tokenStore.clear()).finally(() => setLoading(false))
  }, [])

  useEffect(() => {
    window.addEventListener('fnd:unauthorized', logout)
    return () => window.removeEventListener('fnd:unauthorized', logout)
  }, [logout])

  const startSession = (res) => { tokenStore.set(res.access_token); setUser(res.user); return res.user }
  const login = async (email, password) => startSession(await authApi.login({ email, password }))
  const register = async (name, email, password) => startSession(await authApi.register({ name, email, password }))

  const value = useMemo(() => ({ user, loading, login, register, logout, setUser }), [user, loading, logout])
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export const useAuth = () => useContext(AuthContext)
