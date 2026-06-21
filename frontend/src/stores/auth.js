import { defineStore } from 'pinia'
import { ref } from 'vue'
import request from '@/api/request'

export const useAuthStore = defineStore('auth', () => {
  const token = ref(localStorage.getItem('token') || '')
  const username = ref(localStorage.getItem('username') || '')

  async function login(credentials) {
    const data = await request.post('/auth/login', credentials)
    token.value = data.access_token
    username.value = data.username
    localStorage.setItem('token', data.access_token)
    localStorage.setItem('username', data.username)
  }

  async function register(payload) {
    return request.post('/auth/register', payload)
  }

  function logout() {
    request.post('/auth/logout').catch(() => {})
    token.value = ''
    username.value = ''
    localStorage.removeItem('token')
    localStorage.removeItem('username')
  }

  return { token, username, login, register, logout }
})
