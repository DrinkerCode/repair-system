<template>
  <div class="request-list">
    <!-- Search Form -->
    <el-card class="search-card">
      <el-form :inline="true" :model="searchForm">
        <el-form-item label="工单号">
          <el-input v-model="searchForm.request_number" placeholder="请输入" clearable />
        </el-form-item>
        <el-form-item label="标题">
          <el-input v-model="searchForm.title" placeholder="请输入" clearable />
        </el-form-item>
        <el-form-item label="状态">
          <el-select v-model="searchForm.status" placeholder="全部" clearable>
            <el-option label="待处理" value="pending" />
            <el-option label="已分配" value="assigned" />
            <el-option label="处理中" value="in_progress" />
            <el-option label="已完成" value="completed" />
            <el-option label="已取消" value="cancelled" />
          </el-select>
        </el-form-item>
        <el-form-item label="紧急程度">
          <el-select v-model="searchForm.urgency" placeholder="全部" clearable>
            <el-option label="低" value="low" />
            <el-option label="中" value="medium" />
            <el-option label="高" value="high" />
          </el-select>
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="loadRequests">查询</el-button>
          <el-button @click="resetSearch">重置</el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <!-- Request Table -->
    <el-card class="table-card">
      <el-table :data="requestList" stripe v-loading="loading">
        <el-table-column prop="request_number" label="工单号" width="150" />
        <el-table-column prop="title" label="标题" min-width="200" show-overflow-tooltip />
        <el-table-column prop="category_name" label="类别" width="120" />
        <el-table-column prop="urgency" label="紧急程度" width="100">
          <template #default="{ row }">
            <el-tag :type="getUrgencyType(row.urgency)">
              {{ getUrgencyText(row.urgency) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="status" label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="getStatusType(row.status)">
              {{ getStatusText(row.status) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="student_name" label="报修人" width="120" />
        <el-table-column prop="worker_name" label="维修工人" width="120">
          <template #default="{ row }">
            {{ row.assigned_worker_name || '-' }}
          </template>
        </el-table-column>
        <el-table-column label="预测时长" width="120">
          <template #default="{ row }">
            <span v-if="row.assigned_worker_id && row.duration_prediction && row.duration_prediction.predicted_hours">
              <el-tag type="success" size="small">
                {{ row.duration_prediction.predicted_hours.toFixed(1) }}小时
              </el-tag>
            </span>
            <span v-else style="color: #909399;">-</span>
          </template>
        </el-table-column>
        <el-table-column prop="created_at" label="创建时间" width="180">
          <template #default="{ row }">
            {{ formatDate(row.created_at) }}
          </template>
        </el-table-column>
        <el-table-column label="操作" width="250" fixed="right">
          <template #default="{ row }">
            <el-button size="small" @click="viewDetail(row.id)">详情</el-button>
            <el-button 
              v-if="row.status === 'pending'" 
              size="small" 
              type="primary" 
              @click="showAssignDialog(row)"
            >
              分配
            </el-button>
            <el-button 
              v-if="['pending', 'assigned'].includes(row.status)" 
              size="small" 
              type="danger" 
              @click="cancelRequest(row.id)"
            >
              取消
            </el-button>
          </template>
        </el-table-column>
      </el-table>

      <!-- Pagination -->
      <el-pagination
        v-model:current-page="pagination.page"
        v-model:page-size="pagination.page_size"
        :total="pagination.total"
        layout="total, prev, pager, next"
        @current-change="loadRequests"
        style="margin-top: 20px; justify-content: flex-end;"
      />
    </el-card>

    <!-- Assign Dialog -->
    <el-dialog v-model="assignDialogVisible" title="分配工单" width="500px">
      <el-form :model="assignForm" label-width="100px">
        <el-form-item label="工单号">
          <el-input :value="currentRequest?.request_number" disabled />
        </el-form-item>
        <el-form-item label="选择工人" required>
          <el-select v-model="assignForm.worker_id" placeholder="请选择工人" style="width: 100%">
            <el-option
              v-for="worker in availableWorkers"
              :key="worker.id"
              :label="`${worker.username} (${worker.worker_number}) - ${worker.specialty}`"
              :value="worker.id"
            />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="assignDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="submitAssign" :loading="submitting">确定</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { getRequests, assignRequest, cancelRequest as cancelRequestApi } from '@/api/admin'
import { getWorkers } from '@/api/admin'
import dayjs from 'dayjs'

const router = useRouter()
const loading = ref(false)
const submitting = ref(false)
const requestList = ref([])
const availableWorkers = ref([])
const assignDialogVisible = ref(false)
const currentRequest = ref(null)

const searchForm = reactive({
  request_number: '',
  title: '',
  status: '',
  urgency: ''
})

const pagination = reactive({
  page: 1,
  page_size: 10,
  total: 0
})

const assignForm = reactive({
  worker_id: null
})

const loadRequests = async () => {
  loading.value = true
  try {
    const params = {
      ...searchForm,
      page: pagination.page,
      page_size: pagination.page_size
    }
    const res = await getRequests(params)
    requestList.value = res.data.requests || []
    pagination.total = res.data.total || 0
  } catch (error) {
    console.error('Failed to load requests:', error)
  } finally {
    loading.value = false
  }
}

const loadAvailableWorkers = async () => {
  try {
    const res = await getWorkers({ status: 'active', page: 1, page_size: 100 })
    availableWorkers.value = res.data.workers || []
  } catch (error) {
    console.error('Failed to load workers:', error)
  }
}

const resetSearch = () => {
  Object.keys(searchForm).forEach(key => searchForm[key] = '')
  pagination.page = 1
  loadRequests()
}

const viewDetail = (id) => {
  router.push(`/requests/${id}`)
}

const showAssignDialog = (row) => {
  currentRequest.value = row
  assignForm.worker_id = null
  assignDialogVisible.value = true
  loadAvailableWorkers()
}

const submitAssign = async () => {
  if (!assignForm.worker_id) {
    ElMessage.warning('请选择工人')
    return
  }
  
  submitting.value = true
  try {
    await assignRequest(currentRequest.value.id, { worker_id: assignForm.worker_id })
    ElMessage.success('分配成功')
    assignDialogVisible.value = false
    loadRequests()
  } catch (error) {
    console.error('Assign failed:', error)
    const message = error.response?.data?.message || '分配失败'
    ElMessage.error(message)
  } finally {
    submitting.value = false
  }
}

const cancelRequest = async (id) => {
  try {
    await ElMessageBox.confirm('确定要取消该工单吗?', '提示', {
      type: 'warning'
    })
    await cancelRequestApi(id)
    ElMessage.success('取消成功')
    loadRequests()
  } catch (error) {
    if (error !== 'cancel') {
      console.error('Cancel failed:', error)
    }
  }
}

const getStatusText = (status) => {
  const map = {
    pending: '待处理',
    assigned: '已分配',
    in_progress: '处理中',
    completed: '已完成',
    cancelled: '已取消'
  }
  return map[status] || status
}

const getStatusType = (status) => {
  const map = {
    pending: 'info',
    assigned: 'warning',
    in_progress: 'primary',
    completed: 'success',
    cancelled: 'danger'
  }
  return map[status] || ''
}

const getUrgencyText = (urgency) => {
  const map = {
    low: '低',
    medium: '中',
    high: '高'
  }
  return map[urgency] || urgency
}

const getUrgencyType = (urgency) => {
  const map = {
    low: 'info',
    medium: '',
    high: 'danger'
  }
  return map[urgency] || ''
}

const formatDate = (date) => {
  return date ? dayjs(date).format('YYYY-MM-DD HH:mm:ss') : '-'
}

onMounted(() => {
  loadRequests()
})
</script>

<style scoped>
.search-card {
  margin-bottom: 20px;
}
</style>
