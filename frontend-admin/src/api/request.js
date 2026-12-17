import axios from 'axios'
import { ElMessage } from 'element-plus'
import router from '@/router'

const request = axios.create({
  baseURL: 'http://localhost:5000/api/v1',
  timeout: 300000  // 5分钟超时，适应Spark ETL任务
})

// Request interceptor
request.interceptors.request.use(
  config => {
    const token = localStorage.getItem('admin_token')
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
    
    // Handle blob responses (file downloads)
    if (response.config.responseType === 'blob') {
      return response // Return full response object for blob downloads
    }
    
    // Handle JSON responses
    if (res.code !== 200) {
      ElMessage.error(res.message || '请求失败')
      return Promise.reject(new Error(res.message))
    }
    return res
  },
  error => {
    // Handle blob error responses
    if (error.config?.responseType === 'blob' && error.response?.data instanceof Blob) {
      // Try to parse error message from blob
      const reader = new FileReader()
      reader.readAsText(error.response.data)
      reader.onload = () => {
        try {
          const errorData = JSON.parse(reader.result)
          ElMessage.error(errorData.message || '服务器错误')
        } catch (e) {
          ElMessage.error('服务器错误')
        }
      }
    } else {
      if (error.response?.status === 401) {
        localStorage.removeItem('admin_token')
        router.push('/login')
      } else if (error.response?.status === 403) {
        ElMessage.error('权限不足')
      } else if (error.response?.status === 500) {
        ElMessage.error('服务器错误')
      }
    }
    return Promise.reject(error)
  }
)

export default request
