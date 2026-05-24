import { defineStore } from 'pinia'
import { ref } from 'vue'
import { api } from '../api.js'

export const useAuthStore = defineStore('auth', () => {
  const authenticated = ref(false)
  const checked = ref(false)

  async function check() {
    try {
      const res = await api.auth.check()
      authenticated.value = res.authenticated
    } catch {
      authenticated.value = false
    } finally {
      checked.value = true
    }
  }

  async function login(password) {
    await api.auth.login(password)
    authenticated.value = true
    checked.value = true
  }

  async function logout() {
    await api.auth.logout()
    authenticated.value = false
  }

  return { authenticated, checked, check, login, logout }
})
