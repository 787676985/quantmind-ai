<script setup>
import { ref, onMounted, reactive } from 'vue'
import { ElMessage } from 'element-plus'
import {
  getChannels, createChannel, updateChannel, deleteChannel, testChannel, discoverModels,
  getModels, addModel, setDefaultModel, toggleModel
} from '../api/ai'

const channels = ref([])
const models = ref([])
const selectedChannel = ref(null)
const channelDialog = ref(false)
const modelDialog = ref(false)
const testResult = ref(null)

const channelForm = reactive({
  id: null, name: '', protocol: 'openai_compatible', base_url: '', api_key: '', description: '', auto_discovery: true
})

const modelForm = reactive({ model_id: '', display_name: '' })

const protocols = [
  { label: 'OpenAI Compatible', value: 'openai_compatible' },
  { label: 'Anthropic', value: 'anthropic' },
  { label: 'Ollama', value: 'ollama' }
]

const loadChannels = async () => {
  try {
    channels.value = (await getChannels()).data || []
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || e.message || '加载渠道失败')
  }
}

const loadModels = async (channelId) => {
  try {
    models.value = (await getModels(channelId)).data || []
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || e.message || '加载模型失败')
  }
}

const handleSelectChannel = (row) => {
  selectedChannel.value = row
  loadModels(row.id)
}

const openChannelDialog = (row) => {
  if (row) {
    Object.assign(channelForm, row)
  } else {
    Object.assign(channelForm, { id: null, name: '', protocol: 'openai_compatible', base_url: '', api_key: '', description: '', auto_discovery: true })
  }
  channelDialog.value = true
}

const saveChannel = async () => {
  try {
    if (channelForm.id) {
      await updateChannel(channelForm.id, channelForm)
    } else {
      await createChannel(channelForm)
    }
    channelDialog.value = false
    ElMessage.success(channelForm.id ? '渠道更新成功' : '渠道创建成功')
    loadChannels()
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || e.message || '保存渠道失败')
  }
}

const handleDelete = async (id) => {
  try {
    await deleteChannel(id)
    ElMessage.success('渠道已删除')
    loadChannels()
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || e.message || '删除渠道失败')
  }
}

const handleTest = async (id) => {
  try {
    testResult.value = await testChannel(id)
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || e.message || '测试渠道失败')
  }
}

const handleDiscover = async (id) => {
  try {
    const res = await discoverModels(id)
    ElMessage.success(`发现 ${res.models_found} 个模型`)
    if (selectedChannel.value?.id === id) loadModels(id)
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || e.message || '发现模型失败')
  }
}

const openModelDialog = () => {
  Object.assign(modelForm, { model_id: '', display_name: '' })
  modelDialog.value = true
}

const saveModel = async () => {
  try {
    await addModel({ ...modelForm, channel_id: selectedChannel.value.id })
    modelDialog.value = false
    ElMessage.success('模型添加成功')
    loadModels(selectedChannel.value.id)
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || e.message || '添加模型失败')
  }
}

const handleSetDefault = async (id) => {
  try {
    await setDefaultModel(id)
    ElMessage.success('已设为默认模型')
    loadModels(selectedChannel.value.id)
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || e.message || '设置默认模型失败')
  }
}

const handleToggleModel = async (row) => {
  try {
    await toggleModel(row.id, !row.is_active)
    ElMessage.success(row.is_active ? '模型已禁用' : '模型已启用')
    loadModels(selectedChannel.value.id)
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || e.message || '切换模型状态失败')
  }
}

onMounted(loadChannels)
</script>

<template>
  <div class="page-container">
    <el-row :gutter="20">
      <el-col :xs="24" :lg="12">
        <el-card>
          <template #header>
            <div class="card-header">
              <span>渠道列表</span>
              <el-button type="primary" @click="openChannelDialog(null)">添加渠道</el-button>
            </div>
          </template>
          <el-table :data="channels" highlight-current-row @row-click="handleSelectChannel" stripe>
            <el-table-column prop="name" label="名称" />
            <el-table-column prop="protocol" label="协议" />
            <el-table-column prop="base_url" label="Base URL" show-overflow-tooltip />
            <el-table-column label="状态">
              <template #default="{ row }">
                <el-tag :type="row.is_active ? 'success' : 'info'">{{ row.is_active ? '启用' : '禁用' }}</el-tag>
              </template>
            </el-table-column>
            <el-table-column label="操作" width="220">
              <template #default="{ row }">
                <el-button size="small" @click.stop="handleTest(row.id)">测试</el-button>
                <el-button size="small" type="primary" @click.stop="handleDiscover(row.id)">发现</el-button>
                <el-button size="small" @click.stop="openChannelDialog(row)">编辑</el-button>
                <el-button size="small" type="danger" @click.stop="handleDelete(row.id)">删除</el-button>
              </template>
            </el-table-column>
          </el-table>
        </el-card>

        <el-alert v-if="testResult" :title="testResult.message" :type="testResult.success ? 'success' : 'error'" :closable="false" class="card-gap" />
      </el-col>

      <el-col :xs="24" :lg="12">
        <el-card>
          <template #header>
            <div class="card-header">
              <span>{{ selectedChannel ? selectedChannel.name + ' 的模型' : '模型列表' }}</span>
              <el-button v-if="selectedChannel" type="primary" @click="openModelDialog">手动添加</el-button>
            </div>
          </template>
          <el-table :data="models" stripe>
            <el-table-column prop="model_id" label="模型ID" />
            <el-table-column prop="display_name" label="显示名称" />
            <el-table-column prop="provider" label="提供商" />
            <el-table-column label="状态">
              <template #default="{ row }">
                <el-tag :type="row.is_active ? 'success' : 'info'">{{ row.is_active ? '启用' : '禁用' }}</el-tag>
              </template>
            </el-table-column>
            <el-table-column label="默认">
              <template #default="{ row }">
                <el-tag v-if="row.is_default" type="warning">默认</el-tag>
              </template>
            </el-table-column>
            <el-table-column label="操作" width="180">
              <template #default="{ row }">
                <el-button size="small" @click="handleSetDefault(row.id)">设为默认</el-button>
                <el-button size="small" @click="handleToggleModel(row)">{{ row.is_active ? '禁用' : '启用' }}</el-button>
              </template>
            </el-table-column>
          </el-table>
          <el-empty v-if="!selectedChannel" description="请先选择一个渠道" />
        </el-card>
      </el-col>
    </el-row>

    <el-dialog v-model="channelDialog" :title="channelForm.id ? '编辑渠道' : '添加渠道'" width="500px">
      <el-form :model="channelForm" label-position="top">
        <el-form-item label="名称"><el-input v-model="channelForm.name" /></el-form-item>
        <el-form-item label="协议">
          <el-select v-model="channelForm.protocol"><el-option v-for="p in protocols" :key="p.value" :label="p.label" :value="p.value" /></el-select>
        </el-form-item>
        <el-form-item label="Base URL"><el-input v-model="channelForm.base_url" /></el-form-item>
        <el-form-item label="API Key"><el-input v-model="channelForm.api_key" type="password" show-password /></el-form-item>
        <el-form-item label="描述"><el-input v-model="channelForm.description" type="textarea" /></el-form-item>
        <el-form-item label="自动发现"><el-switch v-model="channelForm.auto_discovery" /></el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="channelDialog = false">取消</el-button>
        <el-button type="primary" @click="saveChannel">保存</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="modelDialog" title="手动添加模型" width="400px">
      <el-form :model="modelForm" label-position="top">
        <el-form-item label="模型ID"><el-input v-model="modelForm.model_id" /></el-form-item>
        <el-form-item label="显示名称"><el-input v-model="modelForm.display_name" /></el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="modelDialog = false">取消</el-button>
        <el-button type="primary" @click="saveModel">保存</el-button>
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
</style>
