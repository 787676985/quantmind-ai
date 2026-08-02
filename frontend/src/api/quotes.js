import api from './index'

export const getDailyQuotes = (tsCode, params) => api.get(`/quotes/${tsCode}/daily`, { params })
