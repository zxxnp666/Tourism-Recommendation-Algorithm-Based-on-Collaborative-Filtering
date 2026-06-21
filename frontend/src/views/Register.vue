<template>
  <div class="auth-page">
    <div class="auth-card">
      <h1 class="title">🗺️ 创建账号</h1>
      <p class="subtitle">加入我们，开启个性化旅程</p>

      <form @submit.prevent="handleRegister">
        <div class="field">
          <label>用户名</label>
          <input v-model="form.username" type="text" placeholder="请输入用户名（最多50字符）" required />
        </div>
        <div class="field">
          <label>邮箱</label>
          <input v-model="form.email" type="email" placeholder="请输入邮箱" required />
        </div>
        <div class="field">
          <label>密码</label>
          <input v-model="form.password" type="password" autocomplete="new-password" placeholder="至少8位字符" required />
          <span v-if="form.password && form.password.length < 8" class="hint">密码长度不足8位</span>
        </div>
        <p v-if="error" class="error">{{ error }}</p>
        <p v-if="success" class="success">{{ success }}</p>
        <button type="submit" :disabled="loading || form.password.length < 8" class="btn-primary">
          {{ loading ? '注册中...' : '注册' }}
        </button>
      </form>

      <p class="switch-link">
        已有账号？<router-link to="/login">立即登录</router-link>
      </p>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'

const router = useRouter()
const authStore = useAuthStore()

const form = ref({ username: '', email: '', password: '' })
const error = ref('')
const success = ref('')
const loading = ref(false)

async function handleRegister() {
  error.value = ''
  success.value = ''
  loading.value = true
  try {
    await authStore.register(form.value)
    success.value = '注册成功！正在跳转登录...'
    setTimeout(() => router.push('/login'), 1500)
  } catch (e) {
    error.value = e.response?.data?.detail || '注册失败，请稍后重试'
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.auth-page {
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
}
.auth-card {
  background: #fff;
  border-radius: 16px;
  padding: 40px;
  width: 100%;
  max-width: 400px;
  box-shadow: 0 20px 60px rgba(0,0,0,0.15);
}
.title { font-size: 24px; text-align: center; color: #333; margin-bottom: 6px; }
.subtitle { text-align: center; color: #888; margin-bottom: 28px; font-size: 14px; }
.field { margin-bottom: 16px; }
.field label { display: block; font-size: 14px; color: #555; margin-bottom: 6px; }
.field input {
  width: 100%; padding: 10px 14px; border: 1px solid #ddd;
  border-radius: 8px; font-size: 14px; outline: none; transition: border-color .2s;
}
.field input:focus { border-color: #f5576c; }
.hint { font-size: 12px; color: #e53e3e; margin-top: 4px; display: block; }
.error { color: #e53e3e; font-size: 13px; margin-bottom: 12px; }
.success { color: #38a169; font-size: 13px; margin-bottom: 12px; }
.btn-primary {
  width: 100%; padding: 12px;
  background: linear-gradient(135deg, #f093fb, #f5576c);
  color: #fff; border: none; border-radius: 8px; font-size: 16px;
  cursor: pointer; transition: opacity .2s;
}
.btn-primary:disabled { opacity: 0.6; cursor: not-allowed; }
.switch-link { text-align: center; margin-top: 20px; font-size: 14px; color: #666; }
.switch-link a { color: #f5576c; font-weight: 600; }
</style>
