import api from './index'

export const getNotificationStatus = () => api.get('/notification/status')
export const sendNotification = (data) => api.post('/notification/send', data)
export const triggerNotification = (type, data) => api.post(`/notification/trigger/${type}`, data || {})
export const getNotificationHistory = (params) => api.get('/notification/history', { params })
