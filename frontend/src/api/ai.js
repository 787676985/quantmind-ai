import api from './index'

export const getChannels = () => api.get('/ai/channels')
export const createChannel = (data) => api.post('/ai/channels', data)
export const updateChannel = (id, data) => api.put(`/ai/channels/${id}`, data)
export const deleteChannel = (id) => api.delete(`/ai/channels/${id}`)
export const testChannel = (id) => api.post(`/ai/channels/${id}/test`)
export const discoverModels = (id) => api.post(`/ai/channels/${id}/discover`)

export const getModels = (channelId) => api.get('/ai/models', { params: { channel_id: channelId } })
export const addModel = (data) => api.post('/ai/models', data)
export const setDefaultModel = (id) => api.put(`/ai/models/${id}/default`)
export const toggleModel = (id, isActive) => api.put(`/ai/models/${id}/toggle?is_active=${isActive}`)

export const marketOverview = (data) => api.post('/ai/analysis/market-overview', data || {})
export const getMarketOverview = (params) => api.get('/ai/analysis/market-overview', { params })
export const stockAnalysis = (tsCode, data) => api.post(`/ai/analysis/stock/${tsCode}`, data || {})
export const getStockAnalysis = (tsCode) => api.get(`/ai/analysis/stock/${tsCode}`)
export const portfolioDiagnosis = (data) => api.post('/ai/analysis/portfolio-diagnosis', data)
export const recommend = (data) => api.post('/ai/analysis/recommend', data || {})
export const getRecommend = (params) => api.get('/ai/analysis/recommend', { params })
export const riskWarning = (data) => api.post('/ai/analysis/risk-warning', data || {})
export const getRiskWarning = (params) => api.get('/ai/analysis/risk-warning', { params })
