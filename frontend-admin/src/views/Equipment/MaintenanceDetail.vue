<template>
  <div class="maintenance-detail">
    <el-card>
      <template #header>
        <div class="card-header">
          <span>维修工单详情</span>
          <div>
            <el-button @click="$router.go(-1)">返回</el-button>
            <el-button 
              v-if="detail.status === 'assigned' || detail.status === 'in_progress'"
              type="success" 
              @click="showCompleteDialog = true"
            >
              完成工单
            </el-button>
          </div>
        </div>
      </template>

      <el-descriptions :column="2" border>
        <el-descriptions-item label="工单编号">{{ detail.maintenance_number }}</el-descriptions-item>
        <el-descriptions-item label="状态">
          <el-tag :type="getStatusType(detail.status)">
            {{ getStatusLabel(detail.status) }}
          </el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="设备名称">
          <router-link :to="`/equipment/${detail.equipment_id}`" target="_blank">
            {{ detail.equipment_name }}
          </router-link>
        </el-descriptions-item>
        <el-descriptions-item label="设备编号">{{ detail.asset_code }}</el-descriptions-item>
        <el-descriptions-item label="工单标题" :span="2">{{ detail.title }}</el-descriptions-item>
        <el-descriptions-item label="故障描述" :span="2">
          <div style="white-space: pre-wrap;">{{ detail.fault_description }}</div>
        </el-descriptions-item>
        <el-descriptions-item label="紧急程度">
          <el-tag :type="getUrgencyType(detail.urgency_level)">
            {{ getUrgencyLabel(detail.urgency_level) }}
          </el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="预计完成时间">{{ detail.expected_completion_time || '-' }}</el-descriptions-item>
        <el-descriptions-item label="负责工人">{{ detail.assigned_worker_name || '-' }}</el-descriptions-item>
        <el-descriptions-item label="创建人">{{ detail.created_by_name }}</el-descriptions-item>
        <el-descriptions-item label="创建时间">{{ detail.created_at }}</el-descriptions-item>
        <el-descriptions-item label="更新时间">{{ detail.updated_at }}</el-descriptions-item>
      </el-descriptions>

      <!-- Repair Info Section (only shown when completed) -->
      <div v-if="detail.status === 'completed'" style="margin-top: 30px;">
        <h3 style="margin-bottom: 15px;">维修信息</h3>
        <el-descriptions :column="2" border>
          <el-descriptions-item label="维修内容" :span="2">
            <div style="white-space: pre-wrap;">{{ detail.repair_action || '-' }}</div>
          </el-descriptions-item>
          <el-descriptions-item label="使用备件" :span="2">
            <div v-if="detail.parts_used && detail.parts_used.length > 0">
              <el-tag 
                v-for="(part, index) in detail.parts_used" 
                :key="index" 
                style="margin-right: 5px; margin-bottom: 5px;"
              >
                备件ID: {{ part.part_id }}, 数量: {{ part.quantity }}
              </el-tag>
            </div>
            <span v-else>-</span>
          </el-descriptions-item>
          <el-descriptions-item label="维修评分">
            <el-rate v-model="detail.rating" disabled :max="5" show-score />
          </el-descriptions-item>
          <el-descriptions-item label="完成时间">{{ detail.completed_at }}</el-descriptions-item>
        </el-descriptions>
      </div>

      <!-- Complete Dialog -->
      <el-dialog v-model="showCompleteDialog" title="完成维修工单" width="600px">
        <el-form :model="completeForm" :rules="completeRules" ref="completeFormRef" label-width="120px">
          <el-form-item label="维修内容" prop="repair_action">
            <el-input v-model="completeForm.repair_action" type="textarea" :rows="4" placeholder="请填写维修内容" />
          </el-form-item>
          <el-form-item label="使用备件">
            <el-button size="small" @click="addPart">添加备件</el-button>
            <div v-for="(part, index) in completeForm.parts_used" :key="index" style="margin-top: 10px;">
              <el-select v-model="part.part_id" placeholder="选择备件" filterable style="width: 200px; margin-right: 10px;">
                <el-option
                  v-for="item in spareParts"
                  :key="item.id"
                  :label="`${item.part_name} (${item.part_code})`"
                  :value="item.id"
                />
              </el-select>
              <el-input-number v-model="part.quantity" :min="1" placeholder="数量" style="width: 120px;" />
              <el-button size="small" type="danger" @click="removePart(index)" style="margin-left: 10px;">删除</el-button>
            </div>
          </el-form-item>
          <el-form-item label="维修评分" prop="rating">
            <el-rate v-model="completeForm.rating" :max="5" show-text />
          </el-form-item>
        </el-form>
        <template #footer>
          <el-button @click="showCompleteDialog = false">取消</el-button>
          <el-button type="primary" @click="handleComplete" :loading="completeLoading">确认完成</el-button>
        </template>
      </el-dialog>
    </el-card>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import { getMaintenanceDetail, completeMaintenance, getSpareParts } from '@/api/equipment'

const route = useRoute()
const loading = ref(false)
const completeLoading = ref(false)
const showCompleteDialog = ref(false)
const completeFormRef = ref(null)

const detail = ref({})
const spareParts = ref([])

const completeForm = reactive({
  repair_action: '',
  parts_used: [],
  rating: 5
})

const completeRules = {
  repair_action: [{ required: true, message: '请填写维修内容', trigger: 'blur' }],
  rating: [{ required: true, message: '请选择维修评分', trigger: 'change' }]
}

const getStatusLabel = (status) => {
  const map = {
    pending: '待处理',
    assigned: '已分配',
    in_progress: '维修中',
    completed: '已完成',
    cancelled: '已取消'
  }
  return map[status] || status
}

const getStatusType = (status) => {
  const map = {
    pending: 'info',
    assigned: 'primary',
    in_progress: 'warning',
    completed: 'success',
    cancelled: 'danger'
  }
  return map[status] || ''
}

const getUrgencyLabel = (level) => {
  const map = { low: '低', medium: '中', high: '高' }
  return map[level] || level
}

const getUrgencyType = (level) => {
  const map = { low: 'info', medium: '', high: 'danger' }
  return map[level] || ''
}

const loadDetail = async () => {
  loading.value = true
  try {
    const res = await getMaintenanceDetail(route.params.id)
    if (res.code === 200) {
      detail.value = res.data
    }
  } catch (error) {
    ElMessage.error('加载详情失败')
  } finally {
    loading.value = false
  }
}

const addPart = () => {
  completeForm.parts_used.push({ part_id: null, quantity: 1 })
}

const removePart = (index) => {
  completeForm.parts_used.splice(index, 1)
}

const handleComplete = async () => {
  try {
    await completeFormRef.value.validate()
    completeLoading.value = true
    
    const res = await completeMaintenance(route.params.id, {
      ...completeForm,
      parts_used: completeForm.parts_used.filter(p => p.part_id)
    })
    
    if (res.code === 200) {
      ElMessage.success('工单已完成')
      showCompleteDialog.value = false
      loadDetail()
    }
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error('完成工单失败')
    }
  } finally {
    completeLoading.value = false
  }
}

const loadSpareParts = async () => {
  try {
    const res = await getSpareParts({ page: 1, page_size: 100 })
    if (res.code === 200) {
      spareParts.value = res.data.parts || []
    }
  } catch (error) {
    console.error('加载备件列表失败:', error)
  }
}

onMounted(() => {
  loadDetail()
  loadSpareParts()
})
</script>

<style scoped>
.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}
</style>
