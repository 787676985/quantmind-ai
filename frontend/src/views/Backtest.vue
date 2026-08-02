<script setup>
import { ref, onMounted, reactive } from 'vue'
import { ElMessage } from 'element-plus'
import { use } from 'echarts/core'
import { CanvasRenderer } from 'echarts/renderers'
import { LineChart } from 'echarts/charts'
import { TitleComponent, TooltipComponent, LegendComponent, GridComponent } from 'echarts/components'
import VChart from 'vue-echarts'
import { runBacktest, getBacktestResults, getBacktestDetail } from '../api/backtest'
import { getStrategyList } from '../api/strategy'
import { getStockList } from '../api/stocks'

use([CanvasRenderer, LineChart, TitleComponent, TooltipComponent, LegendComponent, GridComponent])

const strategies = ref([])
const stocks = ref([])
const form = reactive({
  strategy_name: '',
  ts_codes: [],
  start_date: '',
  end_date: '',
  initial_capital: 1000000,
  commission_rate: 0.0003
})

const result = ref(null)
const history = ref([])
const loading = ref(false)

const returnChartOption = ref({})
const drawdownChartOption = ref({})

const loadOptions = async () => {
  try {
    const [sRes, stRes] = await Promise.all([getStockList({ page_size: 1000 }), getStrategyList()])
    stocks.value = sRes.data || []
    strategies.value = stRes.data || []
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || e.message || '加载回测选项失败')
  }
}

const loadHistory = async () => {
  try {
    const res = await getBacktestResults({ page_size: 10 })
    history.value = res.data || []
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || e.message || '加载回测历史失败')
  }
}

const handleRun = async () => {
  loading.value = true
  try {
    result.value = await runBacktest({ ...form })
    buildCharts()
    loadHistory()
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || e.message || '回测运行失败')
  } finally {
    loading.value = false
  }
}

const buildCharts = () => {
  if (!result.value) return
  const dailyValues = result.value.daily_values || []
  const dates = dailyValues.map(d => d.date)
  const values = dailyValues.map(d => d.total_value)
  const maxDrawdowns = dailyValues.map(d => d.max_drawdown || 0)

  returnChartOption.value = {
    title: { text: '收益曲线', left: 'center' },
    tooltip: { trigger: 'axis' },
    xAxis: { type: 'category', data: dates },
    yAxis: { type: 'value' },
    series: [{ data: values, type: 'line', smooth: true }]
  }

  drawdownChartOption.value = {
    title: { text: '回撤曲线', left: 'center' },
    tooltip: { trigger: 'axis' },
    xAxis: { type: 'category', data: dates },
    yAxis: { type: 'value' },
    series: [{ data: maxDrawdowns, type: 'line', areaStyle: {}, smooth: true }]
  }
}

const viewDetail = async (id) => {
  try {
    result.value = await getBacktestDetail(id)
    buildCharts()
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || e.message || '加载回测详情失败')
  }
}

const formatPct = (val) => val ? `${(val * 100).toFixed(2)}%` : '-'

onMounted(() => {
  loadOptions()
  loadHistory()
})
</script>

<template>
  <div class="page-container">
    <el-row :gutter="20">
      <el-col :xs="24" :lg="8">
        <el-card>
          <template #header>回测配置</template>
          <el-form :model="form" label-position="top">
            <el-form-item label="策略">
              <el-select v-model="form.strategy_name" placeholder="选择策略">
                <el-option v-for="s in strategies" :key="s" :label="s" :value="s" />
              </el-select>
            </el-form-item>
            <el-form-item label="股票池">
              <el-select v-model="form.ts_codes" multiple filterable placeholder="选择股票">
                <el-option v-for="stock in stocks" :key="stock.ts_code" :label="`${stock.name} ${stock.ts_code}`" :value="stock.ts_code" />
              </el-select>
            </el-form-item>
            <el-form-item label="起始日期">
              <el-date-picker v-model="form.start_date" type="date" value-format="YYYY-MM-DD" />
            </el-form-item>
            <el-form-item label="结束日期">
              <el-date-picker v-model="form.end_date" type="date" value-format="YYYY-MM-DD" />
            </el-form-item>
            <el-form-item label="初始资金">
              <el-input-number v-model="form.initial_capital" :min="10000" :step="100000" />
            </el-form-item>
            <el-form-item label="手续费率">
              <el-input-number v-model="form.commission_rate" :min="0" :max="0.01" :step="0.0001" />
            </el-form-item>
            <el-button type="primary" :loading="loading" @click="handleRun">开始回测</el-button>
          </el-form>
        </el-card>
      </el-col>

      <el-col :xs="24" :lg="16">
        <el-card v-if="result" class="card-gap">
          <template #header>回测结果</template>
          <el-row :gutter="20" class="card-gap">
            <el-col :span="6"><el-statistic title="总收益率" :value="formatPct(result.total_return)" /></el-col>
            <el-col :span="6"><el-statistic title="年化收益率" :value="formatPct(result.annual_return)" /></el-col>
            <el-col :span="6"><el-statistic title="最大回撤" :value="formatPct(result.max_drawdown)" /></el-col>
            <el-col :span="6"><el-statistic title="胜率" :value="formatPct(result.win_rate)" /></el-col>
          </el-row>
          <v-chart class="chart" :option="returnChartOption" autoresize />
          <v-chart class="chart" :option="drawdownChartOption" autoresize />
          <el-table :data="result.trades || []" stripe>
            <el-table-column prop="date" label="日期" />
            <el-table-column prop="action" label="操作" />
            <el-table-column prop="ts_code" label="代码" />
            <el-table-column prop="price" label="价格" />
            <el-table-column prop="shares" label="数量" />
          </el-table>
        </el-card>

        <el-card>
          <template #header>历史回测</template>
          <el-table :data="history" stripe>
            <el-table-column prop="strategy_name" label="策略" />
            <el-table-column prop="start_date" label="开始" />
            <el-table-column prop="end_date" label="结束" />
            <el-table-column label="总收益率">
              <template #default="{ row }">{{ formatPct(row.total_return) }}</template>
            </el-table-column>
            <el-table-column label="最大回撤">
              <template #default="{ row }">{{ formatPct(row.max_drawdown) }}</template>
            </el-table-column>
            <el-table-column label="操作">
              <template #default="{ row }">
                <el-button size="small" @click="viewDetail(row.id)">查看</el-button>
              </template>
            </el-table-column>
          </el-table>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<style scoped>
.chart {
  height: 300px;
  margin-bottom: 20px;
}
</style>
