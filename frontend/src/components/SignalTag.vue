<script setup>
import { computed } from 'vue'

const props = defineProps({
  signal: {
    type: String,
    default: 'hold'
  }
})

const signalMap = {
  strong_buy: { text: '强烈买入', type: 'success' },
  buy: { text: '买入', type: 'primary' },
  hold: { text: '持有', type: 'info' },
  sell: { text: '卖出', type: 'warning' },
  strong_sell: { text: '强烈卖出', type: 'danger' }
}

const info = computed(() => signalMap[props.signal] || signalMap.hold)
</script>

<template>
  <el-tag :type="info.type" effect="light">
    {{ info.text }}
  </el-tag>
</template>
