import api from './index'

export const getStockList = (params) => api.get('/stocks', { params })
export const getStockDetail = (tsCode) => api.get(`/stocks/${tsCode}`)
