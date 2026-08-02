<script setup>
import { ref } from 'vue'
import { ElMessage } from 'element-plus'
import { portfolioDiagnosis } from '../api/ai'
import ScoreBadge from '../components/ScoreBadge.vue'
import SignalTag from '../components/SignalTag.vue'

const positions = ref([{ ts_code: '', name: '', cost: 0, volume: 0 }])
const result = ref(null)
const loading = ref(false)

const addPosition = () => positions.value.push({ ts_code: '', name: '', cost: 0, volume: 0 })
const removePosition = (index) => positions.value.splice(index, 1)

const handleDiagnosis = async () => {
  loading.value = true
  try {
    result.value = await portfolioDiagnosis({ positions: positions.value })
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || e.message || '持仓诊断失败')
  } finally {
    loading.value = false
  }
}

const parseText = (text) => {
  const lines = text.trim().split('\n')
  positions.value = lines.map(line => {
    const parts = line.trim().split(/\s+/)
    return { ts_code: parts[0] || '', name: '', cost: Number(parts[1]) || 0, volume: Number(parts[2]) || 0 }
  })
}
</script>

<template>
  <div class="page-container">
    <el-card class="card-gap">
      <template #header>持仓输入</template>
      <el-input type="textarea" :rows="3" placeholder="粘贴格式：代码 成本 数量，每行一个" @blur="e => parseText(e.target.value)" class="card-gap" />
      <el-button type="primary" @click="addPosition">添加持仓</el-button>
      <el-button type="success" :loading="loading" @click="handleDiagnosis">开始诊断</el-button>
    </el-card>

    <el-card class="card-gap">
      <el-table :data="positions">
        <el-table-column label="代码"><template #default="{ row }"><el-input v-model="row.ts_code" /></template></el-table-column>
        <el-table-column label="名称"><template #default="{ row }"><el-input v-model="row.name" /></template></el-table-column>
        <el-table-column label="成本价"><template #default="{ row }"><el-input-number v-model="row.cost" :precision="2" /></template></el-table-column>
        <el-table-column label="数量"><template #default="{ row }"><el-input-number v-model="row.volume" /></template></el-table-column>
        <el-table-column label="操作"><template #default="{ $index }"><el-button type="danger" size="small" @click="removePosition($index)">删除</el-button></template></el-table-column>
      </el-table>
    </el-card>

    <el-empty v-if="!result" description="请输入持仓并点击诊断" />
    <div v-else>
      <el-card class="card-gap">
        <template #header>诊断总览</template>
        <el-row :gutter="20">
          <el-col :span="6"><el-statistic title="总市值" :value="result.summary.total_value" /></el-col>
          <el-col :span="6"><el-statistic title="总盈亏" :value="result.summary.total_profit" /></el-col>
          <el-col :span="6"><el-statistic title="盈亏百分比" :value="`${(result.summary.total_profit_pct || 0).toFixed(2)}%`" /></el-col>
          <el-col :span="6"><el-statistic title="风险等级" :value="result.summary.risk_level" /></el-col>
        </el-row>
      </el-card>

      <el-row :gutter="20">
        <el-col v-for="pos in result.positions" :key="pos.ts_code" :xs="24" :md="12" :lg="8" class="card-gap">
          <el-card>
            <h4>{{ pos.name }}（{{ pos.ts_code }}）</h4>
            <p>现价：{{ pos.current_price }} | 成本：{{ pos.cost }}</p>
            <p>盈亏：{{ ((pos.profit_pct || 0) * 100).toFixed(2) }}% | 权重：{{ ((pos.weight || 0) * 100).toFixed(2) }}%</p>
            <ScoreBadge :score="pos.score" />
            <SignalTag :signal="pos.signal" />
            <p><strong>建议：</strong>{{ pos.suggestion }}</p>
            <p><strong>理由：</strong>{{ pos.reason }}</p>
          </el-card>
        </el-col>
      </el-row>
    </div>
  </div>
</template>
