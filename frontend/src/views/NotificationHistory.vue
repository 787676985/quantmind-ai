<script setup>
import { ref, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { getNotificationHistory, triggerNotification, sendNotification } from '../api/notification'

const history = ref([])
const total = ref(0)
const page = ref(1)
const pageSize = ref(20)
const type = ref('')
const status = ref('')
const sendDialog = ref(false)
const sendForm = ref({ title: '', content: '' })

const loadHistory = async () => {
  try {
    const res = await getNotificationHistory({
      page: page.value,
      page_size: pageSize.value,
      type: type.value,
      status: status.value
    })
    history.value = res.data || []
    total.value = res.total || 0
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || e.message || '加载通知历史失败')
  }
}

const handleTrigger = async (typeName) => {
  try {
    await triggerNotification(typeName, {})
    ElMessage.success('触发成功')
    loadHistory()
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || e.message || '触发通知失败')
  }
}

const handleSend = async () => {
  try {
    await sendNotification(sendForm.value)
    sendDialog.value = false
    ElMessage.success('发送成功')
    loadHistory()
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || e.message || '发送通知失败')
  }
}

onMounted(loadHistory)
</script>

<template>
  <div class="page-container">
    <el-card class="card-gap">
      <template #header>
        <div class="card-header">
          <span>通知历史</span>
          <div>
            <el-button type="primary" @click="sendDialog = true">发送自定义消息</el-button>
            <el-button @click="handleTrigger('all')">触发全部</el-button>
          </div>
        </div>
      </template>

      <el-form inline>
        <el-form-item label="类型">
          <el-select v-model="type" clearable>
            <el-option label="市场总览" value="market_overview" />
            <el-option label="选股推荐" value="stock_recommendation" />
            <el-option label="风险预警" value="risk_warning" />
            <el-option label="收盘复盘" value="daily_summary" />
            <el-option label="策略日报" value="strategy_report" />
          </el-select>
        </el-form-item>
        <el-form-item label="状态">
          <el-select v-model="status" clearable>
            <el-option label="发送成功" value="sent" />
            <el-option label="发送失败" value="failed" />
            <el-option label="待发送" value="pending" />
          </el-select>
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="loadHistory">查询</el-button>
        </el-form-item>
      </el-form>

      <el-table :data="history" stripe>
        <el-table-column prop="type" label="类型" />
        <el-table-column prop="title" label="标题" />
        <el-table-column prop="status" label="状态">
          <template #default="{ row }">
            <el-tag :type="row.status === 'sent' ? 'success' : row.status === 'failed' ? 'danger' : 'info'">{{ row.status }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="sent_at" label="发送时间" />
        <el-table-column prop="error_msg" label="错误信息" show-overflow-tooltip />
      </el-table>

      <div class="pagination-wrapper">
        <el-pagination
          v-model:current-page="page"
          v-model:page-size="pageSize"
          :total="total"
          layout="total, prev, pager, next"
          @current-change="loadHistory"
        />
      </div>
    </el-card>

    <el-dialog v-model="sendDialog" title="发送自定义消息" width="400px">
      <el-form :model="sendForm" label-position="top">
        <el-form-item label="标题"><el-input v-model="sendForm.title" /></el-form-item>
        <el-form-item label="内容"><el-input v-model="sendForm.content" type="textarea" /></el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="sendDialog = false">取消</el-button>
        <el-button type="primary" @click="handleSend">发送</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<style scoped>
.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.pagination-wrapper {
  margin-top: 16px;
  display: flex;
  justify-content: flex-end;
}
</style>
