import api from './index'

export const runBacktest = (params) => api.post('/backtest/run', params)
export const getBacktestResults = (params) => api.get('/backtest/results', { params })
export const getBacktestDetail = (id) => api.get(`/backtest/results/${id}`)
