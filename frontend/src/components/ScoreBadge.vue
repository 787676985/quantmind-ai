<script setup>
import { computed } from 'vue'

const props = defineProps({
  score: {
    type: Number,
    default: 0
  }
})

const gradeInfo = computed(() => {
  const s = props.score
  if (s >= 90) return { grade: 'S', type: 'danger' }
  if (s >= 80) return { grade: 'A', type: 'warning' }
  if (s >= 70) return { grade: 'B', type: 'primary' }
  if (s >= 60) return { grade: 'C', type: 'info' }
  return { grade: 'D', type: '' }
})
</script>

<template>
  <el-tag :type="gradeInfo.type" size="large" effect="dark">
    {{ gradeInfo.grade }} · {{ (score || 0).toFixed(1) }}
  </el-tag>
</template>
