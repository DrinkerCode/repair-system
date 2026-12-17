<template>
  <div class="available-orders-page">
    <el-card>
      <template #header>
        <div class="card-header">
          <h2>可接工单</h2>
          <el-button type="primary" @click="showFilter = !showFilter">
            <el-icon><Filter /></el-icon>
            {{ showFilter ? '隐藏筛选' : '显示筛选' }}
          </el-button>
        </div>
      </template>

      <!-- 筛选条件 -->
      <el-collapse-transition>
        <div v-show="showFilter" class="filter-section">
          <el-form :model="filters" inline>
            <el-form-item label="关键词">
              <el-input
                v-model="filters.keyword"
                placeholder="搜索标题/描述"
                clearable
                @keyup.enter="handleSearch"
                style="width: 200px"
              >
                <template #prefix>
                  <el-icon><Search /></el-icon>
                </template>
              </el-input>
            </el-form-item>
            
            <el-form-item label="维修类别">
              <el-select
                v-model="filters.category_id"
                placeholder="全部类别"
                clearable
                style="width: 150px"
              >
                <el-option
                  v-for="cat in categories"
                  :key="cat.id"
                  :label="cat.category_name"
                  :value="cat.id"
                />
              </el-select>
            </el-form-item>
            
            <el-form-item label="紧急程度">
              <el-select
                v-model="filters.urgency_level"
                placeholder="全部"
                clearable
                style="width: 120px"
              >
                <el-option label="一般" value="low" />
                <el-option label="较急" value="medium" />
                <el-option label="紧急" value="high" />
              </el-select>
            </el-form-item>
            
            <el-form-item label="发布时间">
              <el-date-picker
                v-model="filters.dateRange"
                type="daterange"
                range-separator="至"
                start-placeholder="开始日期"
                end-placeholder="结束日期"
                value-format="YYYY-MM-DD"
                style="width: 240px"
              />
            </el-form-item>
            
            <el-form-item>
              <el-button type="primary" @click="handleSearch">
                <el-icon><Search /></el-icon>
                搜索
              </el-button>
              <el-button @click="handleReset">
                <el-icon><Refresh /></el-icon>
                重置
              </el-button>
            </el-form-item>
          </el-form>
        </div>
      </el-collapse-transition>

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
        
        <el-table-column label="紧急程度" width="100">
          <template #default="{ row }">
            <el-tag :type="getUrgencyType(row.urgency_level)" size="small">
              {{ getUrgencyText(row.urgency_level) }}
            </el-tag>
          </template>
        </el-table-column>

        <el-table-column prop="created_at" label="发布时间" width="180">
          <template #default="{ row }">
            {{ formatDate(row.created_at) }}
          </template>
        </el-table-column>

        <el-table-column label="操作" width="180" fixed="right">
          <template #default="{ row }">
            <el-button
              type="primary"
              size="small"
              @click="handleAccept(row.id)"
            >
              接单
            </el-button>
            <el-button
              type="default"
              size="small"
              @click="handleViewDetail(row.id)"
            >
              查看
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
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Filter, Search, Refresh } from '@element-plus/icons-vue'
import { getAvailableOrders, acceptOrder, getCategories } from '@/api/repair'
import dayjs from 'dayjs'

const router = useRouter()
const loading = ref(false)
const showFilter = ref(false)
const orders = ref([])
const categories = ref([])
const total = ref(0)
const currentPage = ref(1)
const pageSize = ref(10)

const filters = ref({
  keyword: '',
  category_id: null,
  urgency_level: '',
  dateRange: []
})

// Load categories
const loadCategories = async () => {
  try {
    const res = await getCategories()
    categories.value = res.data
  } catch (error) {
    console.error('Failed to load categories:', error)
  }
}

// Load available orders
const loadOrders = async () => {
  loading.value = true
  
  try {
    const params = {
      page: currentPage.value,
      page_size: pageSize.value
    }
    
    // Add filter parameters
    if (filters.value.keyword) {
      params.keyword = filters.value.keyword
    }
    if (filters.value.category_id) {
      params.category_id = filters.value.category_id
    }
    if (filters.value.urgency_level) {
      params.urgency_level = filters.value.urgency_level
    }
    if (filters.value.dateRange && filters.value.dateRange.length === 2) {
      params.start_date = filters.value.dateRange[0]
      params.end_date = filters.value.dateRange[1]
    }
    
    const res = await getAvailableOrders(params)
    
    orders.value = res.data
    total.value = res.total || 0
  } catch (error) {
    console.error('Failed to load orders:', error)
    ElMessage.error('加载失败')
  } finally {
    loading.value = false
  }
}

// Search
const handleSearch = () => {
  currentPage.value = 1
  loadOrders()
}

// Reset filters
const handleReset = () => {
  filters.value = {
    keyword: '',
    category_id: null,
    urgency_level: '',
    dateRange: []
  }
  currentPage.value = 1
  loadOrders()
}

// Accept order
const handleAccept = async (id) => {
  try {
    await ElMessageBox.confirm('确定要接这个工单吗？', '提示', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'info'
    })
    
    await acceptOrder(id)
    ElMessage.success('接单成功')
    loadOrders()
  } catch (error) {
    if (error !== 'cancel') {
      console.error('Accept failed:', error)
      ElMessage.error(error.response?.data?.message || '接单失败')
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

// View order detail
const handleViewDetail = (id) => {
  router.push(`/order/${id}`)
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

// Get urgency tag type
const getUrgencyType = (level) => {
  const map = {
    low: 'info',
    medium: '',
    high: 'danger'
  }
  return map[level] || ''
}

onMounted(() => {
  loadCategories()
  loadOrders()
})
</script>

<style scoped>
.available-orders-page {
  padding: 0;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.card-header h2 {
  margin: 0;
}

.filter-section {
  margin-bottom: 20px;
  padding: 20px;
  background-color: #fafafa;
  border-radius: 4px;
}

.pagination-container {
  margin-top: 20px;
  display: flex;
  justify-content: flex-end;
}
</style>
