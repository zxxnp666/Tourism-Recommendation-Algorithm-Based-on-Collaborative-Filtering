<template>
  <div class="page">
    <header class="header">
      <button class="back-btn" @click="router.push('/preference')">← 重新规划</button>
      <h2>🗺️ 推荐路线</h2>
      <span class="strategy-badge">{{ strategyLabel }}</span>
    </header>

    <div class="layout">
      <!-- 左侧：路线信息面板 -->
      <aside class="sidebar">
        <!-- 路线类型切换 Tab -->
        <div class="tabs">
          <button
            v-for="r in routes"
            :key="r.route_type"
            :class="['tab', { active: activeType === r.route_type }]"
            @click="switchRoute(r.route_type)"
          >
            {{ routeIcon(r.route_type) }} {{ r.route_type_label }}
          </button>
        </div>

        <!-- 路线统计 -->
        <div v-if="activeRoute" class="stats">
          <div class="stat-item">
            <span class="stat-icon">📍</span>
            <span>{{ activeRoute.poi_sequence.length }} 个景点</span>
          </div>
          <div class="stat-item">
            <span class="stat-icon">🛣️</span>
            <span>{{ activeRoute.total_distance }} km</span>
          </div>
          <div class="stat-item">
            <span class="stat-icon">⏱️</span>
            <span>约 {{ activeRoute.estimated_duration }} 小时</span>
          </div>
          <div class="stat-item">
            <span class="stat-icon">💰</span>
            <span>约 ¥{{ activeRoute.estimated_cost }}</span>
          </div>
        </div>

        <!-- 景点列表 -->
        <div class="poi-list">
          <div
            v-for="(poi, idx) in activeRoute?.poi_sequence"
            :key="poi.id"
            :class="['poi-item', { selected: selectedPoi?.id === poi.id }]"
            @click="selectPoi(poi)"
          >
            <div class="poi-index">{{ idx + 1 }}</div>
            <div class="poi-info">
              <div class="poi-name">
                {{ poi.name }}
                <span v-if="poi.crowding_index > 0.8" class="crowding-badge">🔴 拥挤</span>
              </div>
              <div class="poi-meta">
                ⭐ {{ poi.rating }} · {{ poi.open_hours }}
              </div>
              <div v-if="idx > 0" class="poi-travel">
                🚶 {{ Math.round(poi.travel_minutes) }} 分钟路程
              </div>
            </div>
          </div>
        </div>
      </aside>

      <!-- 右侧：地图 -->
      <main class="map-container">
        <div id="amap-container" ref="mapRef"></div>

        <!-- 景点详情弹窗 -->
        <div v-if="selectedPoi" class="poi-popup">
          <button class="close-btn" @click="selectedPoi = null">✕</button>
          <h3>{{ selectedPoi.name }}</h3>
          <p>⭐ 评分：{{ selectedPoi.rating }}</p>
          <p>🕐 开放时间：{{ selectedPoi.open_hours }}</p>
          <p>📍 地址：{{ selectedPoi.address || '暂无' }}</p>
          <p>
            👥 拥挤度：
            <span :class="selectedPoi.crowding_index > 0.8 ? 'crowded' : 'normal'">
              {{ crowdingLabel(selectedPoi.crowding_index) }}
            </span>
          </p>
          <div class="tags">
            <span v-for="tag in selectedPoi.type_tags" :key="tag" class="tag">{{ tag }}</span>
          </div>
        </div>
      </main>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted, watch } from 'vue'
import { useRouter } from 'vue-router'
import AMapLoader from '@amap/amap-jsapi-loader'

const router = useRouter()

// 从 sessionStorage 读取路线数据
const rawData = sessionStorage.getItem('routeData')
const routeData = rawData ? JSON.parse(rawData) : null

const routes = ref(routeData?.routes || [])
const activeType = ref(routes.value[0]?.route_type || 'food')
const selectedPoi = ref(null)

const strategyLabel = computed(() =>
  routeData?.strategy === 'collaborative' ? '🤖 协同过滤推荐' : '📋 内容过滤推荐'
)

const activeRoute = computed(() =>
  routes.value.find(r => r.route_type === activeType.value)
)

// 高德地图实例
let map = null
let markers = []
let polyline = null
const mapRef = ref(null)
const AMAP_KEY = import.meta.env.VITE_AMAP_KEY || ''
const AMAP_SECRET = import.meta.env.VITE_AMAP_SECRET || ''

function routeIcon(type) {
  return { food: '🍜', scenic: '🏔️', composite: '✨' }[type] || '📍'
}

function crowdingLabel(index) {
  if (index > 0.8) return `${Math.round(index * 100)}% 🔴 拥挤`
  if (index > 0.5) return `${Math.round(index * 100)}% 🟡 较多`
  return `${Math.round(index * 100)}% 🟢 舒适`
}

function switchRoute(type) {
  activeType.value = type
  selectedPoi.value = null
  renderMap()
}

function selectPoi(poi) {
  selectedPoi.value = poi
}

async function initMap() {
  if (!AMAP_KEY) {
    console.warn('未配置高德地图 Key（VITE_AMAP_KEY），地图功能不可用')
    return
  }
  try {
    // 配置安全密钥（高德 JS API 2.0 要求）
    if (AMAP_SECRET) {
      window._AMapSecurityConfig = { securityJsCode: AMAP_SECRET }
    }
    const AMap = await AMapLoader.load({
      key: AMAP_KEY,
      version: '2.0',
      plugins: ['AMap.Polyline', 'AMap.Marker'],
    })
    map = new AMap.Map('amap-container', {
      zoom: 13,
      center: [120.1551, 30.2461], // 默认杭州
    })
    renderMap()
  } catch (e) {
    console.error('高德地图加载失败:', e)
  }
}

function renderMap() {
  if (!map) return

  // 清除旧标记和路线
  markers.forEach(m => map.remove(m))
  markers = []
  if (polyline) map.remove(polyline)

  const pois = activeRoute.value?.poi_sequence || []
  if (!pois.length) return

  const path = []

  pois.forEach((poi, idx) => {
    const position = [poi.longitude, poi.latitude]
    path.push(position)

    const marker = new AMap.Marker({
      position,
      label: {
        content: `<div class="map-label">${idx + 1}. ${poi.name}</div>`,
        offset: new AMap.Pixel(0, -30),
      },
      icon: poi.crowding_index > 0.8
        ? 'https://webapi.amap.com/theme/v1.3/markers/n/mark_r.png'
        : 'https://webapi.amap.com/theme/v1.3/markers/n/mark_b.png',
    })
    marker.on('click', () => selectPoi(poi))
    map.add(marker)
    markers.push(marker)
  })

  // 绘制路线折线
  polyline = new AMap.Polyline({
    path,
    strokeColor: '#667eea',
    strokeWeight: 4,
    strokeOpacity: 0.8,
  })
  map.add(polyline)
  map.setFitView()
}

onMounted(() => {
  if (!routeData) {
    router.push('/preference')
    return
  }
  initMap()
})

onUnmounted(() => {
  if (map) map.destroy()
})

watch(activeType, () => renderMap())
</script>

<style scoped>
.page { min-height: 100vh; display: flex; flex-direction: column; background: #f5f7fa; }
.header {
  background: #fff; padding: 14px 24px;
  display: flex; align-items: center; gap: 16px;
  box-shadow: 0 2px 8px rgba(0,0,0,0.06); z-index: 10;
}
.header h2 { flex: 1; font-size: 18px; color: #333; }
.back-btn { background: none; border: 1px solid #ddd; padding: 6px 14px; border-radius: 6px; cursor: pointer; font-size: 14px; }
.strategy-badge { font-size: 12px; color: #667eea; background: #eef2ff; padding: 4px 10px; border-radius: 12px; }

.layout { display: flex; flex: 1; overflow: hidden; }

.sidebar {
  width: 320px; background: #fff; overflow-y: auto;
  box-shadow: 2px 0 8px rgba(0,0,0,0.06); display: flex; flex-direction: column;
}
.tabs { display: flex; border-bottom: 1px solid #eee; }
.tab {
  flex: 1; padding: 12px 4px; border: none; background: none;
  font-size: 13px; cursor: pointer; color: #888; transition: all .2s;
}
.tab.active { color: #667eea; border-bottom: 2px solid #667eea; font-weight: 600; }

.stats { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; padding: 12px 16px; background: #f9fafb; }
.stat-item { display: flex; align-items: center; gap: 6px; font-size: 13px; color: #555; }
.stat-icon { font-size: 16px; }

.poi-list { flex: 1; padding: 8px; }
.poi-item {
  display: flex; gap: 12px; padding: 12px; border-radius: 10px;
  cursor: pointer; transition: background .15s; margin-bottom: 6px;
}
.poi-item:hover, .poi-item.selected { background: #eef2ff; }
.poi-index {
  width: 28px; height: 28px; border-radius: 50%;
  background: #667eea; color: #fff; display: flex;
  align-items: center; justify-content: center; font-size: 13px; flex-shrink: 0;
}
.poi-name { font-size: 14px; font-weight: 600; color: #333; }
.poi-meta { font-size: 12px; color: #888; margin-top: 2px; }
.poi-travel { font-size: 12px; color: #aaa; margin-top: 2px; }
.crowding-badge { font-size: 11px; background: #fff5f5; color: #e53e3e; padding: 2px 6px; border-radius: 4px; margin-left: 6px; }

.map-container { flex: 1; position: relative; }
#amap-container { width: 100%; height: 100%; min-height: 500px; }

.poi-popup {
  position: absolute; bottom: 24px; right: 24px;
  background: #fff; border-radius: 12px; padding: 20px;
  box-shadow: 0 8px 32px rgba(0,0,0,0.15); width: 260px; z-index: 100;
}
.poi-popup h3 { font-size: 16px; margin-bottom: 10px; color: #333; }
.poi-popup p { font-size: 13px; color: #555; margin-bottom: 6px; }
.close-btn { position: absolute; top: 12px; right: 12px; background: none; border: none; cursor: pointer; font-size: 16px; color: #aaa; }
.crowded { color: #e53e3e; font-weight: 600; }
.normal { color: #38a169; }
.tags { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 10px; }
.tag { font-size: 11px; background: #eef2ff; color: #667eea; padding: 3px 8px; border-radius: 10px; }

@media (max-width: 768px) {
  .layout { flex-direction: column; }
  .sidebar { width: 100%; max-height: 45vh; }
  #amap-container { min-height: 300px; }
  .poi-popup { bottom: 8px; right: 8px; left: 8px; width: auto; }
}
</style>
