<script setup>
import { ref, onMounted, reactive } from 'vue'
import { ElMessage } from 'element-plus'
import { getScores, scoreStock } from '../api/strategy'
import StockTable from '../components/StockTable.vue'

const loading = ref(false)
const tableData = ref([])
const total = ref(0)
const page = ref(1)
const pageSize = ref(20)

const filters = reactive({
  keyword: '',
  industry: '',
  grade: '',
  signal: '',
  sortBy: 'total_score'
})

const industryOptions = ref([])
const gradeOptions = ['S', 'A', 'B', 'C', 'D']
const signalOptions = [
  { label: '强烈买入', value: 'strong_buy' },
  { label: '买入', value: 'buy' },
  { label: '持有', value: 'hold' },
  { label: '卖出', value: 'sell' },
  { label: '强烈卖出', value: 'strong_sell' }
]

const loadData = async () => {
  loading.value = true
  try {
    const res = await getScores({
      page: page.value,
      page_size: pageSize.value,
      keyword: filters.keyword,
      industry: filters.industry,
      grade: filters.grade,
      signal: filters.signal,
      sort_by: filters.sortBy
    })
    tableData.value = res.data || []
    total.value = res.total || 0
    updateIndustryOptions()
  } catch (e) {
    console.error('Load stock pool failed:', e)
  } finally {
    loading.value = false
  }
}

const updateIndustryOptions = () => {
  const industries = new Set(tableData.value.map(item => item.industry).filter(Boolean))
  industryOptions.value = Array.from(industries)
}

const handleSearch = () => {
  page.value = 1
  loadData()
}

const handleReset = () => {
  filters.keyword = ''
  filters.industry = ''
  filters.grade = ''
  filters.signal = ''
  filters.sortBy = 'total_score'
  page.value = 1
  loadData()
}

const handlePageChange = (current, size) => {
  page.value = current || 1
  pageSize.value = size || pageSize.value
  loadData()
}

const handleScore = async (tsCode) => {
  try {
    await scoreStock(tsCode)
    ElMessage.success('评分成功')
    loadData()
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || e.message || '评分失败')
  }
}

onMounted(loadData)
</script>

<template>
  <div class="page-container">
    <el-card class="card-gap">
      <el-form :model="filters" inline>
        <el-form-item label="搜索">
          <el-input v-model="filters.keyword" placeholder="名称/代码" clearable />
        </el-form-item>
        <el-form-item label="行业">
          <el-select v-model="filters.industry" placeholder="选择行业" clearable>
            <el-option v-for="item in industryOptions" :key="item" :label="item" :value="item" />
          </el-select>
        </el-form-item>
        <el-form-item label="评级">
          <el-select v-model="filters.grade" placeholder="选择评级" clearable>
            <el-option v-for="item in gradeOptions" :key="item" :label="item" :value="item" />
          </el-select>
        </el-form-item>
        <el-form-item label="信号">
          <el-select v-model="filters.signal" placeholder="选择信号" clearable>
            <el-option v-for="item in signalOptions" :key="item.value" :label="item.label" :value="item.value" />
          </el-select>
        </el-form-item>
        <el-form-item label="排序">
          <el-select v-model="filters.sortBy">
            <el-option label="评分" value="total_score" />
            <el-option label="涨跌幅" value="pct_chg" />
          </el-select>
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="handleSearch">搜索</el-button>
          <el-button @click="handleReset">重置</el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <el-card>
      <StockTable
        :data="tableData"
        :loading="loading"
        :total="total"
        :page="page"
        :page-size="pageSize"
        @page-change="handlePageChange"
        @score="handleScore"
      />
    </el-card>
  </div>
</template>
