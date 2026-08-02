<script setup>
import { ref, onMounted, watch } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import { use } from 'echarts/core'
import { CanvasRenderer } from 'echarts/renderers'
import { CandlestickChart, LineChart, BarChart } from 'echarts/charts'
import { TitleComponent, TooltipComponent, LegendComponent, GridComponent, DataZoomComponent } from 'echarts/components'
import VChart from 'vue-echarts'
import { getStockDetail } from '../api/stocks'
import { getDailyQuotes } from '../api/quotes'
import { getStockScores, scoreStock } from '../api/strategy'
import { stockAnalysis, getStockAnalysis } from '../api/ai'
import ScoreBadge from '../components/ScoreBadge.vue'
import SignalTag from '../components/SignalTag.vue'

use([CanvasRenderer, CandlestickChart, LineChart, BarChart, TitleComponent, TooltipComponent, LegendComponent, GridComponent, DataZoomComponent])

const route = useRoute()
const tsCode = route.params.tsCode

watch(() => route.params.tsCode, (newCode) => {
  if (newCode) {
    loadAll()
  }
})

const activeTab = ref('chart')
const stockInfo = ref({})
const quotes = ref([])
const scoreInfo = ref(null)
const analysis = ref(null)
const loading = ref({})

const setLoading = (key, val) => { loading.value[key] = val }

const chartOption = ref({})

const buildChart = () => {
  const dates = quotes.value.map(q => q.trade_date)
  const kData = quotes.value.map(q => [q.open, q.close, q.low, q.high])
  const volData = quotes.value.map(q => q.vol)
  const ma5 = quotes.value.map((q, i) => i >= 4 ? calcMA(5, i) : null)
  const ma10 = quotes.value.map((q, i) => i >= 9 ? calcMA(10, i) : null)
  const ma20 = quotes.value.map((q, i) => i >= 19 ? calcMA(20, i) : null)

  chartOption.value = {
    tooltip: { trigger: 'axis' },
    legend: { data: ['K线', 'MA5', 'MA10', 'MA20'] },
    grid: [{ left: '10%', right: '10%', top: '10%', height: '55%' }, { left: '10%', right: '10%', top: '70%', height: '20%' }],
    xAxis: [{ type: 'category', data: dates, scale: true, gridIndex: 0 }, { type: 'category', data: dates, gridIndex: 1 }],
    yAxis: [{ scale: true, gridIndex: 0 }, { scale: true, gridIndex: 1 }],
    dataZoom: [{ type: 'inside', xAxisIndex: [0, 1] }, { type: 'slider', xAxisIndex: [0, 1] }],
    series: [
      { name: 'K线', type: 'candlestick', xAxisIndex: 0, yAxisIndex: 0, data: kData },
      { name: 'MA5', type: 'line', xAxisIndex: 0, yAxisIndex: 0, data: ma5, smooth: true },
      { name: 'MA10', type: 'line', xAxisIndex: 0, yAxisIndex: 0, data: ma10, smooth: true },
      { name: 'MA20', type: 'line', xAxisIndex: 0, yAxisIndex: 0, data: ma20, smooth: true },
      { name: '成交量', type: 'bar', xAxisIndex: 1, yAxisIndex: 1, data: volData }
    ]
  }
}

const calcMA = (day, index) => {
  let sum = 0
  for (let i = index - day + 1; i <= index; i++) sum += quotes.value[i].close
  return (sum / day).toFixed(2)
}

const loadAll = async () => {
  setLoading('page', true)
  try {
    stockInfo.value = await getStockDetail(tsCode)
    const quoteRes = await getDailyQuotes(tsCode, { limit: 60 })
    quotes.value = quoteRes.data || []
    buildChart()

    try { scoreInfo.value = await getStockScores(tsCode) } catch (e) { console.error(e) }
    try { analysis.value = await getStockAnalysis(tsCode) } catch (e) { console.error(e) }
  } catch (e) {
    console.error('Load stock detail failed:', e)
  } finally {
    setLoading('page', false)
  }
}

const handleScore = async () => {
  setLoading('score', true)
  try {
    await scoreStock(tsCode)
    scoreInfo.value = await getStockScores(tsCode)
    ElMessage.success('评分完成')
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || e.message || '评分失败')
  } finally {
    setLoading('score', false)
  }
}

const handleAnalyze = async () => {
  setLoading('analysis', true)
  try {
    analysis.value = await stockAnalysis(tsCode)
    ElMessage.success('AI分析完成')
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || e.message || 'AI分析失败')
  } finally {
    setLoading('analysis', false)
  }
}

onMounted(loadAll)
</script>

<template>
  <div v-loading="loading.page" class="page-container">
    <el-card class="card-gap">
      <div class="stock-header">
        <div>
          <h2>{{ stockInfo.name || '-' }} <span class="ts-code">{{ tsCode }}</span></h2>
        </div>
        <div class="stock-tags" v-if="scoreInfo">
          <ScoreBadge :score="scoreInfo.total_score" />
          <SignalTag :signal="scoreInfo.signal" />
          <el-tag>{{ scoreInfo.grade }}</el-tag>
          <el-button type="primary" :loading="loading.score" @click="handleScore">重新评分</el-button>
        </div>
      </div>
    </el-card>

    <el-tabs v-model="activeTab" type="border-card">
      <el-tab-pane label="📈 行情图表" name="chart">
        <v-chart class="kline-chart" :option="chartOption" autoresize />
      </el-tab-pane>

      <el-tab-pane label="📊 策略评分" name="score">
        <el-empty v-if="!scoreInfo" description="暂无评分数据" />
        <div v-else>
          <el-row :gutter="20" class="card-gap">
            <el-col :span="8">
              <div class="big-score">{{ (scoreInfo.total_score || 0).toFixed(1) }}</div>
              <div class="score-label">综合评分</div>
            </el-col>
            <el-col :span="16">
              <div v-for="(val, key) in scoreInfo.group_scores" :key="key" class="score-bar">
                <span>{{ key }}</span>
                <el-progress :percentage="Number(val)" />
              </div>
            </el-col>
          </el-row>
          <el-collapse>
            <el-collapse-item v-for="detail in scoreInfo.strategy_details" :key="detail.strategy_name" :title="detail.strategy_name">
              <p>得分：{{ detail.score }}</p>
              <p>信号：{{ detail.signal }}</p>
              <p>{{ detail.detail }}</p>
            </el-collapse-item>
          </el-collapse>
        </div>
      </el-tab-pane>

      <el-tab-pane label="🤖 AI 分析" name="ai">
        <el-button type="primary" :loading="loading.analysis" @click="handleAnalyze" class="card-gap">生成 AI 分析</el-button>
        <el-empty v-if="!analysis" description="暂无AI分析，点击上方按钮生成" />
        <div v-else class="ai-cards">
          <el-card><p><strong>摘要：</strong>{{ analysis.summary }}</p></el-card>
          <el-card><p><strong>基本面：</strong>{{ analysis.fundamental }}</p></el-card>
          <el-card><p><strong>技术面：</strong>{{ analysis.technical }}</p></el-card>
          <el-card><p><strong>资金流向：</strong>{{ analysis.money_flow }}</p></el-card>
          <el-card><p><strong>风险：</strong>{{ analysis.risk }}</p></el-card>
          <el-card><p><strong>建议：</strong>{{ analysis.recommendation }}</p></el-card>
        </div>
      </el-tab-pane>

      <el-tab-pane label="💰 资金流向" name="flow">
        <el-empty description="资金流向数据待接入" />
      </el-tab-pane>

      <el-tab-pane label="📋 基本面" name="fundamental">
        <el-empty description="基本面数据待接入" />
      </el-tab-pane>
    </el-tabs>
  </div>
</template>

<style scoped>
.stock-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.ts-code {
  color: #909399;
  font-size: 16px;
  font-weight: normal;
}

.stock-tags {
  display: flex;
  align-items: center;
  gap: 12px;
}

.kline-chart {
  height: 500px;
}

.big-score {
  font-size: 64px;
  font-weight: bold;
  color: #409EFF;
  text-align: center;
}

.score-label {
  text-align: center;
  color: #909399;
}

.score-bar {
  margin-bottom: 16px;
}

.ai-cards .el-card {
  margin-bottom: 12px;
}
</style>
