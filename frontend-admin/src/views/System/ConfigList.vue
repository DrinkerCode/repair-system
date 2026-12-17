<template>
  <div class="config-list">
    <el-card>
      <template #header>
        <div class="card-header">
          <span>系统配置</span>
          <el-button type="primary" @click="saveConfigs" :loading="saving">保存修改</el-button>
        </div>
      </template>

      <el-table :data="configList" stripe v-loading="loading">
        <el-table-column prop="id" label="ID" width="80" />
        <el-table-column prop="config_key" label="配置键" width="200" />
        <el-table-column prop="config_value" label="配置值" min-width="200">
          <template #default="{ row }">
            <el-input 
              v-if="row.editable" 
              v-model="row.config_value" 
              size="small"
            />
            <span v-else>{{ row.config_value }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="description" label="描述" min-width="250" show-overflow-tooltip />
        <el-table-column label="操作" width="100" fixed="right">
          <template #default="{ row }">
            <el-button size="small" type="primary" @click="toggleEdit(row)">
              {{ row.editable ? '完成' : '编辑' }}
            </el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { getConfigs, updateConfig } from '@/api/admin'

const loading = ref(false)
const saving = ref(false)
const configList = ref([])

const loadConfigs = async () => {
  loading.value = true
  try {
    const res = await getConfigs({ page: 1, page_size: 100 })
    console.log('Load configs response:', res)
    // Backend returns data as array directly
    configList.value = (res.data || []).map(config => ({
      ...config,
      editable: false
    }))
    console.log('Config list loaded:', configList.value)
  } catch (error) {
    console.error('Failed to load configs:', error)
    ElMessage.error('加载配置失败')
  } finally {
    loading.value = false
  }
}

const toggleEdit = (row) => {
  row.editable = !row.editable
}

const saveConfigs = async () => {
  saving.value = true
  try {
    const editableConfigs = configList.value.filter(config => !config.editable)
    console.log('Saving configs:', editableConfigs)
    
    const promises = editableConfigs.map(config => 
      updateConfig(config.id, { config_value: config.config_value })
    )
    
    await Promise.all(promises)
    ElMessage.success('保存成功')
    loadConfigs()
  } catch (error) {
    console.error('Save failed:', error)
    ElMessage.error(error.response?.data?.message || '保存失败')
  } finally {
    saving.value = false
  }
}

onMounted(() => {
  loadConfigs()
})
</script>

<style scoped>
.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}
</style>
