import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { login as apiLogin, register as apiRegister, getProfile } from '@/api/auth'

export const useUserStore = defineStore('user', () => {
  const token = ref(localStorage.getItem('token') || '')
  const userInfo = ref(JSON.parse(localStorage.getItem('user') || 'null'))

  const isLoggedIn = computed(() => !!token.value)
  const userRole = computed(() => userInfo.value?.role || '')

  async function login(loginData) {
    const res = await apiLogin(loginData)
    token.value = res.data.token
    userInfo.value = res.data.user
    
    localStorage.setItem('token', token.value)
    localStorage.setItem('user', JSON.stringify(userInfo.value))
    
    return res.data
  }

  async function register(registerData) {
    return await apiRegister(registerData)
  }

  async function fetchProfile() {
    const res = await getProfile()
    userInfo.value = res.data
    
    localStorage.setItem('user', JSON.stringify(userInfo.value))
    
    return res.data
  }

  function logout() {
    token.value = ''
    userInfo.value = null
    localStorage.removeItem('token')
    localStorage.removeItem('user')
  }

  return {
    token,
    userInfo,
    isLoggedIn,
    userRole,
    login,
    register,
    fetchProfile,
    logout
  }
})
