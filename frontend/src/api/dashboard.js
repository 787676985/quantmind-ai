import { getScores } from './strategy'
import { getMarketOverview } from './ai'
import { getRiskWarning } from './ai'
import { getNotificationStatus } from './notification'

export const getDashboardData = async () => {
  const today = new Date().toISOString().split('T')[0]
  const results = await Promise.allSettled([
    getScores({ page: 1, page_size: 10 }),
    getMarketOverview({ analysis_date: today }),
    getRiskWarning({ analysis_date: today }),
    getNotificationStatus()
  ])

  const getValue = (result, fallback = null) =>
    result.status === 'fulfilled' ? result.value : fallback

  return {
    scores: getValue(results[0], { data: [] }).data || [],
    overview: getValue(results[1]),
    risk: getValue(results[2]),
    feishuStatus: getValue(results[3])
  }
}
