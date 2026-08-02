<script setup>
import { ref, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { marketOverview, getMarketOverview, recommend, getRecommend, riskWarning, getRiskWarning, portfolioDiagnosis } from '../api/ai'
import ScoreBadge from '../components/ScoreBadge.vue'
import SignalTag from '../components/SignalTag.vue'

const activeTab = ref('market')
const date = ref(new Date().toISOString().split('T')[0])
const topN = ref(10)

const marketData = ref(null)
const recommendData = ref(null)
const riskData = ref(null)
const diagnosisResult = ref(null)
const positions = ref([{ ts_code: '', name: '', cost: 0, volume: 0 }])

const loading = ref({})

const setLoading = (key, val) => { loading.value[key] = val }

const handleMarketOverview = async () => {
  setLoading('market', true)
  try {
    marketData.value = await marketOverview({ trade_date: date.value })
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || e.message || '生成市场总览失败')
  } finally {
    setLoading('market', false)
  }
}

const loadMarketOverview = async () => {
  setLoading('market', true)
  try {
    marketData.value = await getMarketOverview({ analysis_date: date.value })
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || e.message || '加载市场总览失败')
  } finally {
    setLoading('market', false)
  }
}

const handleRecommend = async () => {
  setLoading('recommend', true)
  try {
    recommendData.value = await recommend({ top_n: topN.value })
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || e.message || '生成推荐失败')
  } finally {
    setLoading('recommend', false)
  }
}

const loadRecommend = async () => {
  setLoading('recommend', true)
  try {
    recommendData.value = await getRecommend({ date: date.value })
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || e.message || '加载推荐失败')
  } finally {
    setLoading('recommend', false)
  }
}

const handleRiskWarning = async () => {
  setLoading('risk', true)
  try {
    riskData.value = await riskWarning({})
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || e.message || '生成风险预警失败')
  } finally {
    setLoading('risk', false)
  }
}

const loadRiskWarning = async () => {
  setLoading('risk', true)
  try {
    riskData.value = await getRiskWarning({ analysis_date: date.value })
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || e.message || '加载风险预警失败')
  } finally {
    setLoading('risk', false)
  }
}

const addPosition = () => {
  positions.value.push({ ts_code: '', name: '', cost: 0, volume: 0 })
}

const removePosition = (index) => {
  positions.value.splice(index, 1)
}

const handleDiagnosis = async () => {
  setLoading('diagnosis', true)
  try {
    diagnosisResult.value = await portfolioDiagnosis({ positions: positions.value })
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || e.message || '持仓诊断失败')
  } finally {
    setLoading('diagnosis', false)
  }
}

onMounted(() => {
  loadMarketOverview()
  loadRecommend()
  loadRiskWarning()
})
</script>

<template>
  <div class="page-container">
    <el-tabs v-model="activeTab" type="border-card">
      <el-tab-pane label="📈 市场总览" name="market">
        <el-date-picker v-model="date" value-format="YYYY-MM-DD" class="card-gap" />
        <el-button type="primary" :loading="loading.market" @click="handleMarketOverview" class="card-gap">生成分析</el-button>
        <el-empty v-if="!marketData" description="暂无市场总览数据" />
        <el-card v-else>
          <template #header>{{ marketData.trade_date }} 市场总览</template>
          <p><strong>市场情绪：</strong>{{ marketData.market_sentiment }}</p>
          <p>{{ marketData.overview }}</p>
          <p><strong>指数表现：</strong></p>
          <ul>
            <li v-for="idx in marketData.indexes" :key="idx.name">{{ idx.name }}：{{ idx.close }}（{{ idx.pct_chg }}%）</li>
          </ul>
          <p><strong>风险提示：</strong></p>
          <ul>
            <li v-for="tip in marketData.risk_tips" :key="tip">{{ tip }}</li>
          </ul>
          <p><strong>明日展望：</strong>{{ marketData.tomorrow_outlook }}</p>
        </el-card>
      </el-tab-pane>

      <el-tab-pane label="⭐ 选股推荐" name="recommend">
        <el-select v-model="topN" class="card-gap">
          <el-option label="Top 5" :value="5" />
          <el-option label="Top 10" :value="10" />
          <el-option label="Top 20" :value="20" />
        </el-select>
        <el-button type="primary" :loading="loading.recommend" @click="handleRecommend" class="card-gap">生成推荐</el-button>
        <el-empty v-if="!recommendData" description="暂无选股推荐" />
        <div v-else class="recommend-list">
          <el-card v-for="stock in recommendData.stocks" :key="stock.ts_code" class="card-gap">
            <div class="recommend-header">
              <h3>{{ stock.rank }}. {{ stock.name }}（{{ stock.ts_code }}）</h3>
              <ScoreBadge :score="stock.score" />
              <SignalTag :signal="stock.signal" />
            </div>
            <p><strong>推荐理由：</strong>{{ stock.reason }}</p>
            <p><strong>风险等级：</strong>{{ stock.risk_level }}</p>
            <p><strong>目标价：</strong>{{ stock.target_price || '-' }}</p>
          </el-card>
        </div>
      </el-tab-pane>

      <el-tab-pane label="🚨 风险预警" name="risk">
        <el-button type="danger" :loading="loading.risk" @click="handleRiskWarning" class="card-gap">触发检查</el-button>
        <el-empty v-if="!riskData || riskData.total === 0" description="暂无风险预警" />
        <el-timeline v-else>
          <el-timeline-item v-for="item in riskData.items" :key="item.ts_code + item.rule" :type="item.severity === '高' ? 'danger' : item.severity === '中' ? 'warning' : 'info'">
            <h4>{{ item.name }}（{{ item.ts_code }}）- {{ item.rule }}</h4>
            <p>{{ item.detail }}</p>
            <p><strong>AI分析：</strong>{{ item.ai_analysis }}</p>
            <p><strong>建议：</strong>{{ item.suggestion }}</p>
          </el-timeline-item>
        </el-timeline>
      </el-tab-pane>

      <el-tab-pane label="💼 持仓诊断" name="diagnosis">
        <el-button type="primary" @click="addPosition" class="card-gap">添加持仓</el-button>
        <el-button type="success" :loading="loading.diagnosis" @click="handleDiagnosis" class="card-gap">开始诊断</el-button>
        <el-table :data="positions" class="card-gap">
          <el-table-column label="代码"><template #default="{ row }"><el-input v-model="row.ts_code" /></template></el-table-column>
          <el-table-column label="名称"><template #default="{ row }"><el-input v-model="row.name" /></template></el-table-column>
          <el-table-column label="成本价"><template #default="{ row }"><el-input-number v-model="row.cost" /></template></el-table-column>
          <el-table-column label="数量"><template #default="{ row }"><el-input-number v-model="row.volume" /></template></el-table-column>
          <el-table-column label="操作"><template #default="{ $index }"><el-button type="danger" size="small" @click="removePosition($index)">删除</el-button></template></el-table-column>
        </el-table>
        <el-empty v-if="!diagnosisResult" description="请先输入持仓并点击诊断" />
        <div v-else>
          <el-row :gutter="20" class="card-gap">
            <el-col :span="8"><el-statistic title="总市值" :value="diagnosisResult.summary.total_value" /></el-col>
            <el-col :span="8"><el-statistic title="总盈亏" :value="diagnosisResult.summary.total_profit" /></el-col>
            <el-col :span="8"><el-statistic title="风险等级" :value="diagnosisResult.summary.risk_level" /></el-col>
          </el-row>
          <el-card v-for="pos in diagnosisResult.positions" :key="pos.ts_code" class="card-gap">
            <h4>{{ pos.name }}（{{ pos.ts_code }}）</h4>
            <p>现价：{{ pos.current_price }} | 成本：{{ pos.cost }} | 盈亏：{{ ((pos.profit_pct || 0) * 100).toFixed(2) }}%</p>
            <p>建议：{{ pos.suggestion }}</p>
            <p>理由：{{ pos.reason }}</p>
          </el-card>
        </div>
      </el-tab-pane>
    </el-tabs>
  </div>
</template>

<style scoped>
.recommend-list {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(320px, 1fr));
  gap: 16px;
}

.recommend-header {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 12px;
}
</style>
