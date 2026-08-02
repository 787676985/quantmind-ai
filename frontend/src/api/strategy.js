import api from './index'

export const getStrategyList = () => api.get('/strategy/list')
export const scoreStock = (tsCode) => api.post(`/strategy/score/${tsCode}`)
export const scoreBatch = (tsCodes) => api.post('/strategy/score/batch', { ts_codes: tsCodes })
export const getScores = (params) => api.get('/strategy/scores', { params })
export const getStockScores = (tsCode, params) => api.get(`/strategy/scores/${tsCode}`, { params })
