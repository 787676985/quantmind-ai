<script setup>
import { useRoute } from 'vue-router'
import { ref, watch } from 'vue'

const route = useRoute()
const activePath = ref(route.path)

watch(() => route.path, (path) => {
  activePath.value = path
})

const menuItems = [
  { path: '/', icon: 'DataAnalysis', title: '仪表盘' },
  { path: '/stocks', icon: 'TrendCharts', title: '股票池' },
  { path: '/backtest', icon: 'SetUp', title: '策略回测' },
  { path: '/ai', icon: 'MagicStick', title: 'AI 分析' },
  { path: '/channels', icon: 'Setting', title: '渠道管理' },
  { path: '/portfolio', icon: 'Collection', title: '持仓诊断' },
  { path: '/notifications', icon: 'Bell', title: '通知历史' }
]
</script>

<template>
  <el-menu
    :default-active="activePath"
    router
    class="sidebar-menu"
    background-color="#304156"
    text-color="#bfcbd9"
    active-text-color="#409EFF"
  >
    <div class="logo">
      <span>QuantMind AI</span>
    </div>
    <el-menu-item v-for="item in menuItems" :key="item.path" :index="item.path">
      <el-icon>
        <component :is="item.icon" />
      </el-icon>
      <span>{{ item.title }}</span>
    </el-menu-item>
  </el-menu>
</template>

<style scoped>
.sidebar-menu {
  height: 100%;
  border-right: none;
}

.logo {
  height: 60px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #fff;
  font-size: 18px;
  font-weight: bold;
  border-bottom: 1px solid #1f2d3d;
}
</style>
