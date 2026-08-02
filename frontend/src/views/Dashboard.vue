<script setup>
import { ref, onMounted, computed } from 'vue'
import { use } from 'echarts/core'
import { CanvasRenderer } from 'echarts/renderers'
import { PieChart, BarChart } from 'echarts/charts'
import { TitleComponent, TooltipComponent, LegendComponent, GridComponent } from 'echarts/components'
import VChart from 'vue-echarts'
import { getDashboardData } from '../api/dashboard'
import { getScores } from '../api/strategy'
import StockTable from '../components/StockTable.vue'

use([CanvasRenderer, PieChart, BarChart, TitleComponent, TooltipComponent, LegendComponent, GridComponent])

const loading = ref(false)
const scores = ref([])
const overview = ref(null)
const risk = ref(null)
const feishuStatus = ref({ enabled: false, webhook_configured: false })

const stats = computed(() => {
  const total = scores.value.length
  const sCount = scores.value.filter(item => item.grade === 'S').length
  const aCount = scores.value.filter(item => item.grade === 'A').length
  const warningCount = risk.value?.total || 0
  return [
    { title: '今日评分股票数', value: total, color: '#409EFF' },
    { title: 'S/A 级数量', value: sCount + aCount, color: '#67C23A' },
    { title: '今日预警数', value: warningCount, color: '#F56C6C' },
    { title: '飞书通知状态', value: feishuStatus.value.enabled ? '已启用' : '未启用', color: '#E6A23C' }
  ]
})

const gradeChartOption = computed(() => {
  const grades = { S: 0, A: 0, B: 0, C: 0, D: 0 }
  scores.value.forEach(item => {
    grades[item.grade] = (grades[item.grade] || 0) + 1
  })
  return {
    title: { text: '评分分布', left: 'center' },
    tooltip: { trigger: 'item' },
    legend: { bottom: '0%' },
    series: [{
      type: 'pie',
      radius: '60%',
      data: Object.entries(grades).map(([name, value]) => ({ name, value })),
      emphasis: { itemStyle: { shadowBlur: 10, shadowOffsetX: 0, shadowColor: 'rgba(0,0,0,0.5)' } }
    }]
  }
})

const industryChartOption = computed(() => {
  const map = {}
  scores.value.forEach(item => {
    map[item.industry] = (map[item.industry] || 0) + 1
  })
  const sorted = Object.entries(map).sort((a, b) => b[1] - a[1]).slice(0, 10)
  return {
    title: { text: '行业评分排名', left: 'center' },
    tooltip: { trigger: 'axis' },
    grid: { left: '3%', right: '4%', bottom: '3%', containLabel: true },
    xAxis: { type: 'category', data: sorted.map(i => i[0]), axisLabel: { rotate: 30 } },
    yAxis: { type: 'value' },
    series: [{ data: sorted.map(i => i[1]), type: 'bar' }]
  }
})

const loadData = async () => {
  loading.value = true
  try {
    const data = await getDashboardData()
    scores.value = data.scores
    overview.value = data.overview
    risk.value = data.risk
    feishuStatus.value = data.feishuStatus
  } catch (e) {
    console.error('Load dashboard failed:', e)
  } finally {
    loading.value = false
  }
}

onMounted(loadData)
</script>

<template>
  <div v-loading="loading" class="page-container">
    <el-row :gutter="20" class="card-gap">
      <el-col v-for="stat in stats" :key="stat.title" :xs="24" :sm="12" :md="6">
        <el-card shadow="hover">
          <div class="stat-card">
            <div class="stat-title">{{ stat.title }}</div>
            <div class="stat-value" :style="{ color: stat.color }">{{ stat.value }}</div>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <el-row :gutter="20" class="card-gap">
      <el-col :xs="24" :lg="14">
        <el-card>
          <template #header>
            <span>评分 Top 10</span>
          </template>
          <StockTable :data="scores.slice(0, 10)" :total="scores.length" />
        </el-card>
      </el-col>
      <el-col :xs="24" :lg="10">
        <el-card>
          <template #header>
            <span>最新市场总览</span>
          </template>
          <div v-if="overview" class="overview-content">
            <p><strong>市场情绪：</strong>{{ overview.market_sentiment }}</p>
            <p>{{ overview.overview }}</p>
            <p><strong>明日展望：</strong>{{ overview.tomorrow_outlook }}</p>
          </div>
          <el-empty v-else description="暂无市场总览数据" />
        </el-card>
      </el-col>
    </el-row>

    <el-row :gutter="20">
      <el-col :xs="24" :lg="12">
        <el-card>
          <v-chart class="chart" :option="gradeChartOption" autoresize />
        </el-card>
      </el-col>
      <el-col :xs="24" :lg="12">
        <el-card>
          <v-chart class="chart" :option="industryChartOption" autoresize />
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<style scoped>
.stat-card {
  text-align: center;
}

.stat-title {
  color: #909399;
  font-size: 14px;
  margin-bottom: 8px;
}

.stat-value {
  font-size: 28px;
  font-weight: bold;
}

.overview-content {
  line-height: 1.8;
  color: #606266;
}

.chart {
  height: 320px;
}
</style>
