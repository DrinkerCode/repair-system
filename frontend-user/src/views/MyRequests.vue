<template>
  <div class="my-requests-page">
    <el-card>
      <template #header>
        <div class="card-header">
          <h2>我的维修申请</h2>
          <el-button type="primary" @click="$router.push('/create-request')">
            <el-icon><Plus /></el-icon>
            新建报修
          </el-button>
        </div>
      </template>

      <!-- 筛选条件 -->
      <el-form :inline="true" class="filter-form">
        <el-form-item label="状态">
          <el-select v-model="filters.status" placeholder="全部状态" clearable style="width: 150px">
            <el-option label="待处理" value="pending" />
            <el-option label="已分配" value="assigned" />
            <el-option label="处理中" value="in_progress" />
            <el-option label="已完成" value="completed" />
            <el-option label="已取消" value="cancelled" />
          </el-select>
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="loadRequests">查询</el-button>
          <el-button @click="resetFilters">重置</el-button>
        </el-form-item>
      </el-form>

      <!-- 工单列表 -->
      <el-table
        v-loading="loading"
        :data="requests"
        stripe
        style="width: 100%"
      >
        <el-table-column prop="request_number" label="工单号" width="160" />
        <el-table-column prop="title" label="标题" min-width="200" show-overflow-tooltip />
        <el-table-column prop="category_name" label="类别" width="120" />
        <el-table-column prop="location" label="位置" width="150" show-overflow-tooltip />
        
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
        
        <el-table-column label="紧急程度" width="100">
          <template #default="{ row }">
            <el-tag :type="getUrgencyType(row.urgency_level)" size="small">
              {{ getUrgencyText(row.urgency_level) }}
            </el-tag>
          </template>
        </el-table-column>

        <el-table-column label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="getStatusType(row.status)">
              {{ getStatusText(row.status) }}
            </el-tag>
          </template>
        </el-table-column>

        <el-table-column prop="created_at" label="创建时间" width="180">
          <template #default="{ row }">
            {{ formatDate(row.created_at) }}
          </template>
        </el-table-column>

        <el-table-column label="操作" width="200" fixed="right">
          <template #default="{ row }">
            <el-button link type="primary" size="small" @click="viewDetail(row.id)">
              查看详情
            </el-button>
            <el-button
              v-if="row.status === 'pending'"
              link
              type="danger"
              size="small"
              @click="cancelRequest(row.id)"
            >
              取消
            </el-button>
          </template>
        </el-table-column>
      </el-table>

      <!-- 分页 -->
      <div class="pagination-container">
        <el-pagination
          v-model:current-page="currentPage"
          v-model:page-size="pageSize"
          :total="total"
          :page-sizes="[10, 20, 50, 100]"
          layout="total, sizes, prev, pager, next, jumper"
          @size-change="handleSizeChange"
          @current-change="handlePageChange"
        />
      </div>
    </el-card>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus } from '@element-plus/icons-vue'
import { getRequests, cancelRequest as apiCancelRequest } from '@/api/repair'
import dayjs from 'dayjs'

const router = useRouter()
const loading = ref(false)
const requests = ref([])
const total = ref(0)
const currentPage = ref(1)
const pageSize = ref(10)

const filters = reactive({
  status: ''
})

// 加载工单列表
const loadRequests = async () => {
  loading.value = true
  
  try {
    const params = {
      page: currentPage.value,
      page_size: pageSize.value
    }
    
    if (filters.status) {
      params.status = filters.status
    }
    
    const res = await getRequests(params)
    requests.value = res.data
    total.value = res.total || 0
    
  } catch (error) {
    console.error('Failed to load requests:', error)
    ElMessage.error('加载失败，请重试')
  } finally {
    loading.value = false
  }
}

// 重置筛选
const resetFilters = () => {
  filters.status = ''
  currentPage.value = 1
  loadRequests()
}

// 分页处理
const handlePageChange = (page) => {
  currentPage.value = page
  loadRequests()
}

const handleSizeChange = (size) => {
  pageSize.value = size
  currentPage.value = 1
  loadRequests()
}

// 查看详情
const viewDetail = (id) => {
  router.push(`/request/${id}`)
}

// 取消工单
const cancelRequest = async (id) => {
  try {
    await ElMessageBox.confirm('确定要取消这个工单吗？', '提示', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning'
    })
    
    await apiCancelRequest(id)
    ElMessage.success('工单已取消')
    loadRequests()
    
  } catch (error) {
    if (error !== 'cancel') {
      console.error('Cancel failed:', error)
      ElMessage.error('取消失败，请重试')
    }
  }
}

// 格式化日期
const formatDate = (dateStr) => {
  return dayjs(dateStr).format('YYYY-MM-DD HH:mm')
}

// 获取紧急程度文本
const getUrgencyText = (level) => {
  const map = {
    low: '一般',
    medium: '较急',
    high: '紧急'
  }
  return map[level] || level
}

// 获取紧急程度标签类型
const getUrgencyType = (level) => {
  const map = {
    low: 'info',
    medium: '',
    high: 'danger'
  }
  return map[level] || ''
}

// 获取状态文本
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

// 获取状态标签类型
const getStatusType = (status) => {
  const map = {
    pending: 'info',
    assigned: 'warning',
    in_progress: '',
    completed: 'success',
    cancelled: 'danger'
  }
  return map[status] || ''
}

onMounted(() => {
  loadRequests()
})
</script>

<style scoped>
.my-requests-page {
  padding: 20px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.filter-form {
  margin-bottom: 20px;
}

.pagination-container {
  margin-top: 20px;
  display: flex;
  justify-content: flex-end;
}
</style>
