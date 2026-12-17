import axios from 'axios'
import { ElMessage } from 'element-plus'

const request = axios.create({
  baseURL: '/api/v1',
  timeout: 30000
})

// Request interceptor
request.interceptors.request.use(
  config => {
    const token = localStorage.getItem('worker_token')
    if (token) {
      config.headers.Authorization = `Bearer ${token}`
    }
    return config
  },
  error => {
    return Promise.reject(error)
  }
)

// Response interceptor
request.interceptors.response.use(
  response => {
    const res = response.data
    // Accept both 200 (OK) and 201 (Created) as success
    if (res.code !== 200 && res.code !== 201) {
      ElMessage.error(res.message || '请求失败')
      return Promise.reject(new Error(res.message || '请求失败'))
    }
    return res
  },
  error => {
    if (error.response) {
      const errorMsg = error.response.data?.message || error.response.data?.error || '请求失败'
      console.error('API Error:', error.response.status, errorMsg)
      
      switch (error.response.status) {
        case 401:
          // Don't redirect on login/register failures, only on authenticated requests
          const currentPath = window.location.pathname
          if (currentPath !== '/login' && currentPath !== '/register') {
            ElMessage.error('未授权，请重新登录')
            localStorage.removeItem('worker_token')
            localStorage.removeItem('worker_user_info')
            window.location.href = '/login'
          } else {
            // For login page, just show the error message
            ElMessage.error(errorMsg)
          }
          break
        case 403:
          ElMessage.error('权限不足')
          break
        case 422:
          ElMessage.error(`验证失败: ${errorMsg}`)
          break
        case 404:
          ElMessage.error('请求的资源不存在')
          break
        case 500:
          ElMessage.error('服务器错误')
          break
        default:
          ElMessage.error(errorMsg)
      }
    } else {
      console.error('Network Error:', error.message)
      ElMessage.error('网络错误，请检查网络连接')
    }
    return Promise.reject(error)
  }
)

export default request
