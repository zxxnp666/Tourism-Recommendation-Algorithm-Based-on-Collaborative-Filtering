import request from './request'

export const authApi = {
  register: (data) => request.post('/auth/register', data),
  login: (data) => request.post('/auth/login', data),
  logout: () => request.post('/auth/logout'),
}

export const poiApi = {
  list: (params) => request.get('/poi/list', { params }),
  detail: (id) => request.get(`/poi/${id}`),
}

export const preferenceApi = {
  save: (data) => request.post('/preference/save', data),
  get: () => request.get('/preference/me'),
  rate: (data) => request.post('/preference/rate', data),
  toggleFavorite: (data) => request.post('/preference/favorite', data),
  getFavorites: () => request.get('/preference/favorites'),
}

export const routeApi = {
  generate: (data) => request.post('/recommend/routes', data),
}

export const monitorApi = {
  getCrowding: (poiId) => request.get(`/monitor/crowding/${poiId}`),
  getBatchCrowding: (poiIds) => request.get('/monitor/crowding/batch', { params: { poi_ids: poiIds.join(',') } }),
}
