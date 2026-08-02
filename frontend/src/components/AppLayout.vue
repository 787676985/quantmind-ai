<script setup>
import { ref, onMounted } from 'vue'
import Sidebar from './Sidebar.vue'
import { getNotificationStatus } from '../api/notification'

const currentDate = ref('')
const feishuStatus = ref({ enabled: false, webhook_configured: false })

onMounted(async () => {
  currentDate.value = new Date().toLocaleDateString('zh-CN')
  try {
    feishuStatus.value = await getNotificationStatus()
  } catch (e) {
    console.error('Get feishu status failed:', e)
  }
})
</script>

<template>
  <el-container class="layout-container">
    <el-aside width="220px" class="aside">
      <Sidebar />
    </el-aside>
    <el-container>
      <el-header class="header">
        <div class="header-title">QuantMind AI 量化分析系统</div>
        <div class="header-right">
          <span class="date">{{ currentDate }}</span>
          <el-tag :type="feishuStatus.enabled && feishuStatus.webhook_configured ? 'success' : 'info'" size="small">
            飞书{{ feishuStatus.enabled && feishuStatus.webhook_configured ? '已配置' : '未配置' }}
          </el-tag>
        </div>
      </el-header>
      <el-main class="main">
        <router-view />
      </el-main>
    </el-container>
  </el-container>
</template>

<style scoped>
.layout-container {
  height: 100vh;
}

.aside {
  background-color: #304156;
}

.header {
  background-color: #fff;
  box-shadow: 0 1px 4px rgba(0, 0, 0, 0.08);
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.header-title {
  font-size: 18px;
  font-weight: 600;
  color: #303133;
}

.header-right {
  display: flex;
  align-items: center;
  gap: 16px;
}

.date {
  color: #606266;
  font-size: 14px;
}

.main {
  background-color: #f0f2f5;
  overflow-y: auto;
}
</style>
