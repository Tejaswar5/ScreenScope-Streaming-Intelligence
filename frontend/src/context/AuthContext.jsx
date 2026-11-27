import { createContext, useContext, useEffect, useMemo, useState } from 'react'
import api, { unwrap } from '../services/api'

const AuthContext = createContext(null)
export function AuthProvider({ children }) {
  const [user, setUser] = useState(null)
  const [loading, setLoading] = useState(true)
  useEffect(() => {
    const token = localStorage.getItem('nci_access_token')
    if (!token) { setLoading(false); return }
    api.get('/auth/me').then((r) => setUser(unwrap(r))).catch(() => localStorage.removeItem('nci_access_token')).finally(() => setLoading(false))
  }, [])
  const authenticate = async (path, payload) => {
    const data = unwrap(await api.post(path, payload))
    localStorage.setItem('nci_access_token', data.access_token)
    setUser(data.user)
    return data.user
  }
  const value = useMemo(() => ({ user, loading, login: (p) => authenticate('/auth/login', p), register: (p) => authenticate('/auth/register', p), logout: () => { localStorage.removeItem('nci_access_token'); setUser(null) } }), [user, loading])
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}
export const useAuth = () => useContext(AuthContext)
