import axios from 'axios'

const apiOrigin = (import.meta.env.VITE_API_BASE_URL || '').replace(/\/$/, '')

const api = axios.create({
  baseURL: apiOrigin ? `${apiOrigin}/api` : '/api',
  withCredentials: true,
  xsrfCookieName: 'csrftoken',
  xsrfHeaderName: 'X-CSRFToken',
  headers: {
    'Content-Type': 'application/json',
  },
})

let csrfToken = ''

api.interceptors.request.use((config) => {
  if (csrfToken) {
    config.headers['X-CSRFToken'] = csrfToken
  }
  return config
})

export async function ensureCsrf() {
  const response = await api.get('/auth/csrf/')
  csrfToken = response.data.csrfToken || csrfToken
}

export async function downloadFile(path, filename) {
  const response = await api.get(path, { responseType: 'blob' })
  const url = URL.createObjectURL(response.data)
  const link = document.createElement('a')
  link.href = url
  link.download = filename
  link.click()
  URL.revokeObjectURL(url)
}

export function getErrorMessage(error, fallback = 'Something went wrong.') {
  const data = error.response?.data
  if (!data) {
    return fallback
  }
  if (typeof data.detail === 'string') {
    return data.detail
  }
  const firstValue = Object.values(data)[0]
  if (Array.isArray(firstValue) && firstValue[0]) {
    return firstValue[0]
  }
  if (typeof firstValue === 'string') {
    return firstValue
  }
  return fallback
}

export default api
