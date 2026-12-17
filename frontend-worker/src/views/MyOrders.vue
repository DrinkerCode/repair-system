<template>
  <div class="my-orders-page">
    <el-card>
      <template #header>
        <h2>我的工单</h2>
      </template>

      <!-- 筛选条件 -->
      <el-form :inline="true" class="filter-form">
        <el-form-item label="状态">
          <el-select v-model="filters.status" placeholder="全部状态" clearable style="width: 150px">
            <el-option label="已分配" value="assigned" />
            <el-option label="处理中" value="in_progress" />
            <el-option label="已完成" value="completed" />
          </el-select>
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="loadOrders">查询</el-button>
          <el-button @click="resetFilters">重置</el-button>
        </el-form-item>
      </el-form>

      <!-- 工单列表 -->
      <el-table
        v-loading="loading"
        :data="orders"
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

        <el-table-column prop="updated_at" label="更新时间" width="180">
          <template #default="{ row }">
            {{ formatDate(row.updated_at) }}
          </template>
        </el-table-column>

        <el-table-column label="操作" width="200" fixed="right">
          <template #default="{ row }">
            <el-button link type="primary" size="small" @click="viewDetail(row.id)">
              查看详情
            </el-button>
            <el-button
              v-if="row.status === 'assigned'"
              link
              type="success"
              size="small"
              @click="handleStart(row.id)"
            >
              开始维修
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
          :page-sizes="[10, 20, 50]"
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
import { getMyOrders, startOrder } from '@/api/repair'
import dayjs from 'dayjs'

const router = useRouter()
const loading = ref(false)
const orders = ref([])
const total = ref(0)
const currentPage = ref(1)
const pageSize = ref(10)

const filters = reactive({
  status: ''
})

// Load orders
const loadOrders = async () => {
  loading.value = true
  
  try {
    const params = {
      page: currentPage.value,
      page_size: pageSize.value
    }
    
    if (filters.status) {
      params.status = filters.status
    }
    
    const res = await getMyOrders(params)
    orders.value = res.data
    total.value = res.total || 0
  } catch (error) {
    console.error('Failed to load orders:', error)
    ElMessage.error('加载失败')
  } finally {
    loading.value = false
  }
}

// Reset filters
const resetFilters = () => {
  filters.status = ''
  currentPage.value = 1
  loadOrders()
}

// View detail
const viewDetail = (id) => {
  router.push(`/order/${id}`)
}

// Start order
const handleStart = async (id) => {
  try {
    await ElMessageBox.confirm('确定开始处理这个工单吗？', '提示', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'info'
    })
    
    await startOrder(id)
    ElMessage.success('已开始处理')
    loadOrders()
  } catch (error) {
    if (error !== 'cancel') {
      console.error('Start failed:', error)
      ElMessage.error(error.response?.data?.message || '操作失败')
    }
  }
}

// Pagination
const handlePageChange = (page) => {
  currentPage.value = page
  loadOrders()
}

const handleSizeChange = (size) => {
  pageSize.value = size
  currentPage.value = 1
  loadOrders()
}

// Format date
const formatDate = (dateStr) => {
  return dayjs(dateStr).format('YYYY-MM-DD HH:mm')
}

// Get urgency text
const getUrgencyText = (level) => {
  const map = {
    low: '一般',
    medium: '较急',
    high: '紧急'
  }
  return map[level] || level
}

// Get urgency type
const getUrgencyType = (level) => {
  const map = {
    low: 'info',
    medium: '',
    high: 'danger'
  }
  return map[level] || ''
}

// Get status text
const getStatusText = (status) => {
  const map = {
    assigned: '已分配',
    in_progress: '处理中',
    completed: '已完成'
  }
  return map[status] || status
}

// Get status type
const getStatusType = (status) => {
  const map = {
    assigned: 'warning',
    in_progress: '',
    completed: 'success'
  }
  return map[status] || ''
}

onMounted(() => {
  loadOrders()
})
</script>

<style scoped>
.my-orders-page {
  padding: 0;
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
