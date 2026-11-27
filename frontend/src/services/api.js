import axios from 'axios'

const api = axios.create({ baseURL: '/api/v1', timeout: 30000 })
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('nci_access_token')
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})
api.interceptors.response.use(
  (response) => response,
  (error) => {
    const message = error.response?.data?.detail || error.response?.data?.message || error.message || 'Something went wrong.'
    return Promise.reject(new Error(message))
  },
)
export default api
export const unwrap = (response) => response.data?.data
