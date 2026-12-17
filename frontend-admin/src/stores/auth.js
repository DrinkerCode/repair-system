import { defineStore } from 'pinia'
import { ref } from 'vue'
import { adminLogin, getAdminProfile } from '@/api/auth'

export const useAuthStore = defineStore('auth', () => {
  const token = ref(localStorage.getItem('admin_token') || '')
  const userInfo = ref(null)

  async function login(credentials) {
    const res = await adminLogin(credentials)
    token.value = res.data.token
    localStorage.setItem('admin_token', res.data.token)
    await fetchUserInfo()
  }

  async function fetchUserInfo() {
    const res = await getAdminProfile()
    userInfo.value = res.data
  }

  function logout() {
    token.value = ''
    userInfo.value = null
    localStorage.removeItem('admin_token')
  }

  return { token, userInfo, login, logout, fetchUserInfo }
})
