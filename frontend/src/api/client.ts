import axios from 'axios'
import { ElMessage } from 'element-plus'

export const TOKEN_KEY = 'vpm.token'
export const USER_KEY = 'vpm.user'

const client = axios.create({ baseURL: '/api', timeout: 20000 })

client.interceptors.request.use((config) => {
  const token = localStorage.getItem(TOKEN_KEY)
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

function describe(detail: unknown, status?: number): string {
  if (typeof detail === 'string') return detail
  if (Array.isArray(detail)) {
    const first = detail[0] as { msg?: string } | undefined
    if (first?.msg) return first.msg
  }
  if (status === 403) return '没有修改权限：只有项目创建者可以保存'
  return status ? `请求失败（${status}）` : '网络异常，请确认后端已启动'
}

client.interceptors.response.use(
  (response) => response,
  (error) => {
    const status: number | undefined = error.response?.status
    const detail = error.response?.data?.detail

    if (status === 401) {
      localStorage.removeItem(TOKEN_KEY)
      localStorage.removeItem(USER_KEY)
      if (window.location.pathname !== '/login') {
        window.location.href = '/login'
      }
      return Promise.reject(error)
    }

    ElMessage.error(describe(detail, status))
    return Promise.reject(error)
  },
)

export default client
