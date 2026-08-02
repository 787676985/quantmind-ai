<script setup>
import { useRouter } from 'vue-router'
import ScoreBadge from './ScoreBadge.vue'
import SignalTag from './SignalTag.vue'

const props = defineProps({
  data: {
    type: Array,
    default: () => []
  },
  loading: {
    type: Boolean,
    default: false
  },
  total: {
    type: Number,
    default: 0
  },
  page: {
    type: Number,
    default: 1
  },
  pageSize: {
    type: Number,
    default: 20
  }
})

const emit = defineEmits(['page-change', 'row-click', 'score'])
const router = useRouter()

const handleRowClick = (row) => {
  emit('row-click', row)
}

const goDetail = (row) => {
  router.push(`/stock/${row.ts_code}`)
}

const handleScore = (row) => {
  emit('score', row.ts_code)
}

const formatPct = (val) => {
  if (val === undefined || val === null) return '-'
  const num = Number(val)
  const sign = num >= 0 ? '+' : ''
  return `${sign}${num.toFixed(2)}%`
}
</script>

<template>
  <div v-loading="loading">
    <el-table :data="data" stripe highlight-current-row @row-click="handleRowClick">
      <el-table-column type="index" label="排名" width="70" />
      <el-table-column label="名称" min-width="120">
        <template #default="{ row }">
          <el-link type="primary" @click.stop="goDetail(row)">{{ row.name || '-' }}</el-link>
        </template>
      </el-table-column>
      <el-table-column prop="ts_code" label="代码" min-width="100" />
      <el-table-column label="最新价" min-width="100">
        <template #default="{ row }">
          {{ (row.close || 0).toFixed(2) }}
        </template>
      </el-table-column>
      <el-table-column label="涨跌幅" min-width="100">
        <template #default="{ row }">
          <span :class="row.pct_chg >= 0 ? 'up' : 'down'">
            {{ formatPct(row.pct_chg) }}
          </span>
        </template>
      </el-table-column>
      <el-table-column label="评分" min-width="100">
        <template #default="{ row }">
          <ScoreBadge :score="row.total_score" />
        </template>
      </el-table-column>
      <el-table-column label="评级" min-width="80">
        <template #default="{ row }">
          <el-tag>{{ row.grade || '-' }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="信号" min-width="100">
        <template #default="{ row }">
          <SignalTag :signal="row.signal" />
        </template>
      </el-table-column>
      <el-table-column prop="industry" label="行业" min-width="120" />
      <el-table-column label="操作" min-width="150" fixed="right">
        <template #default="{ row }">
          <el-button size="small" @click.stop="goDetail(row)">详情</el-button>
          <el-button size="small" type="primary" @click.stop="handleScore(row)">评分</el-button>
        </template>
      </el-table-column>
    </el-table>

    <div class="pagination-wrapper">
      <el-pagination
        :current-page="props.page"
        :page-size="props.pageSize"
        :total="total"
        layout="total, sizes, prev, pager, next"
        :page-sizes="[10, 20, 50, 100]"
        @current-change="(p) => emit('page-change', p)"
        @size-change="(s) => emit('page-change', 1, s)"
      />
    </div>
  </div>
</template>

<style scoped>
.pagination-wrapper {
  margin-top: 16px;
  display: flex;
  justify-content: flex-end;
}

.up {
  color: #f56c6c;
}

.down {
  color: #67c23a;
}
</style>
