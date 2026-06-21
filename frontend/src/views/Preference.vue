<template>
  <div class="page">
    <header class="header">
      <h2>🎯 设置旅游偏好</h2>
      <span class="user-info">{{ authStore.username }} · <a @click="handleLogout">退出</a></span>
    </header>

    <div class="card">
      <section class="section">
        <h3>景点类型偏好</h3>
        <div class="tag-group">
          <label
            v-for="tag in POI_TYPES"
            :key="tag"
            :class="['tag', { active: form.poi_types.includes(tag) }]"
            @click="toggleTag(tag)"
          >{{ tag }}</label>
        </div>
      </section>

      <section class="section">
        <h3>出行方式</h3>
        <div class="radio-group">
          <label v-for="mode in TRAVEL_MODES" :key="mode" class="radio-item">
            <input type="radio" v-model="form.travel_mode" :value="mode" />
            {{ mode }}
          </label>
        </div>
      </section>

      <section class="section">
        <h3>每日预算（元）</h3>
        <input v-model.number="form.budget" type="number" min="0" step="50" class="input-field" />
      </section>

      <section class="section">
        <h3>行程天数</h3>
        <div class="days-group">
          <button
            v-for="d in [1,2,3,4,5,6,7]"
            :key="d"
            :class="['day-btn', { active: form.trip_days === d }]"
            @click="form.trip_days = d"
            type="button"
          >{{ d }}天</button>
        </div>
      </section>

      <section class="section">
        <h3>目的地城市</h3>
        <input v-model="city" type="text" placeholder="如：杭州、北京、成都" class="input-field" />
      </section>

      <p v-if="error" class="error">{{ error }}</p>

      <button @click="handleSubmit" :disabled="loading" class="btn-primary">
        {{ loading ? '生成中...' : '🚀 生成个性化路线' }}
      </button>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import { preferenceApi, routeApi } from '@/api'

const router = useRouter()
const authStore = useAuthStore()

const POI_TYPES = ['景区', '自然风光', '历史文化', '宗教', '演艺', '美食', '餐厅', '小吃', '民宿', '购物']
const TRAVEL_MODES = ['步行', '驾车', '公交']

const form = ref({ poi_types: [], travel_mode: '步行', budget: 500, trip_days: 1 })
const city = ref('杭州')
const loading = ref(false)
const error = ref('')

onMounted(async () => {
  try {
    const pref = await preferenceApi.get()
    form.value = { ...form.value, ...pref }
  } catch {}
})

function toggleTag(tag) {
  const idx = form.value.poi_types.indexOf(tag)
  if (idx >= 0) form.value.poi_types.splice(idx, 1)
  else form.value.poi_types.push(tag)
}

async function handleSubmit() {
  error.value = ''
  loading.value = true
  try {
    await preferenceApi.save(form.value)
    const result = await routeApi.generate({ city: city.value, trip_days: form.value.trip_days })
    sessionStorage.setItem('routeData', JSON.stringify(result))
    router.push({ name: 'RouteResult' })
  } catch (e) {
    const msg = e.response?.data?.detail || e.message || '生成路线失败，请稍后重试'
    error.value = msg
  } finally {
    loading.value = false
  }
}

function handleLogout() {
  authStore.logout()
  router.push('/login')
}
</script>

<style scoped>
.page { min-height: 100vh; background: #f5f7fa; }
.header {
  background: #fff; padding: 16px 24px;
  display: flex; justify-content: space-between; align-items: center;
  box-shadow: 0 2px 8px rgba(0,0,0,0.06);
}
.header h2 { font-size: 20px; color: #333; }
.user-info { font-size: 14px; color: #888; }
.user-info a { color: #667eea; cursor: pointer; }
.card { max-width: 680px; margin: 24px auto; background: #fff; border-radius: 16px; padding: 32px; box-shadow: 0 4px 20px rgba(0,0,0,0.06); }
.section { margin-bottom: 28px; }
.section h3 { font-size: 15px; color: #444; margin-bottom: 12px; }
.tag-group { display: flex; flex-wrap: wrap; gap: 10px; }
.tag {
  padding: 6px 16px; border-radius: 20px; border: 1.5px solid #ddd;
  cursor: pointer; font-size: 14px; transition: all .2s; user-select: none;
}
.tag.active { background: #667eea; color: #fff; border-color: #667eea; }
.radio-group { display: flex; gap: 24px; }
.radio-item { display: flex; align-items: center; gap: 6px; font-size: 14px; cursor: pointer; }
.input-field {
  width: 100%; padding: 10px 14px; border: 1px solid #ddd;
  border-radius: 8px; font-size: 14px; outline: none;
}
.input-field:focus { border-color: #667eea; }
.days-group { display: flex; gap: 10px; flex-wrap: wrap; }
.day-btn {
  padding: 8px 18px; border-radius: 8px; border: 1.5px solid #ddd;
  cursor: pointer; font-size: 14px; background: #fff; transition: all .2s;
}
.day-btn.active { background: #667eea; color: #fff; border-color: #667eea; }
.error { color: #e53e3e; font-size: 13px; margin-bottom: 12px; }
.btn-primary {
  width: 100%; padding: 14px;
  background: linear-gradient(135deg, #667eea, #764ba2);
  color: #fff; border: none; border-radius: 10px; font-size: 16px;
  cursor: pointer; transition: opacity .2s;
}
.btn-primary:disabled { opacity: 0.6; cursor: not-allowed; }

@media (max-width: 768px) {
  .card { margin: 12px; padding: 20px; }
}
</style>
