import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { authApi } from '@/api/auth'
import router from '@/router'

export const useAuthStore = defineStore('auth', () => {
  const user = ref(null)
  const accessToken = ref(null)

  const isAuthenticated = computed(() => !!accessToken.value)

  function setAuth(userData, token) {
    user.value = userData
    accessToken.value = token
  }

  function clearAuth() {
    user.value = null
    accessToken.value = null
  }

  async function register(email, fullName, password) {
    const { data } = await authApi.register({ email, full_name: fullName, password })
    setAuth(data.user, data.access_token)
  }

  async function login(email, password) {
    const { data } = await authApi.login({ email, password })
    setAuth(data.user, data.access_token)
  }

  async function logout() {
    try {
      await authApi.logout()
    } finally {
      clearAuth()
      router.push('/login')
    }
  }

  async function refreshTokens() {
    const { data } = await authApi.refresh()
    accessToken.value = data.access_token
    if (data.user) user.value = data.user
    return data.access_token
  }

  async function fetchMe() {
    const { data } = await authApi.me()
    user.value = data
  }

  return {
    user,
    accessToken,
    isAuthenticated,
    setAuth,
    clearAuth,
    register,
    login,
    logout,
    refreshTokens,
    fetchMe,
  }
})
