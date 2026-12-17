import { defineStore } from 'pinia'
import { ref, computed } from 'vue'

export const useUserStore = defineStore('user', () => {
  const token = ref(localStorage.getItem('worker_token') || '')
  const userInfo = ref(JSON.parse(localStorage.getItem('worker_user_info') || 'null'))

  const isAuthenticated = computed(() => !!token.value)

  function setToken(newToken) {
    token.value = newToken
    localStorage.setItem('worker_token', newToken)
  }

  function setUserInfo(info) {
    userInfo.value = info
    localStorage.setItem('worker_user_info', JSON.stringify(info))
  }

  function logout() {
    token.value = ''
    userInfo.value = null
    localStorage.removeItem('worker_token')
    localStorage.removeItem('worker_user_info')
  }

  return {
    token,
    userInfo,
    isAuthenticated,
    setToken,
    setUserInfo,
    logout
  }
})
