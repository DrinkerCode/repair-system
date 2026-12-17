<template>
  <div class="dashboard">
    <!-- Statistics Cards -->
    <el-row :gutter="20" class="stats-row">
      <el-col :span="6">
        <el-card shadow="hover">
          <div class="stat-card">
            <div class="stat-icon" style="background: #409eff;">
              <el-icon :size="30"><Document /></el-icon>
            </div>
            <div class="stat-content">
              <div class="stat-value">{{ stats.totalRequests }}</div>
              <div class="stat-label">总工单数</div>
            </div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card shadow="hover">
          <div class="stat-card">
            <div class="stat-icon" style="background: #67c23a;">
              <el-icon :size="30"><CircleCheck /></el-icon>
            </div>
            <div class="stat-content">
              <div class="stat-value">{{ stats.completedRequests }}</div>
              <div class="stat-label">已完成</div>
            </div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card shadow="hover">
          <div class="stat-card">
            <div class="stat-icon" style="background: #e6a23c;">
              <el-icon :size="30"><Clock /></el-icon>
            </div>
            <div class="stat-content">
              <div class="stat-value">{{ stats.pendingRequests }}</div>
              <div class="stat-label">待处理</div>
            </div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card shadow="hover">
          <div class="stat-card">
            <div class="stat-icon" style="background: #f56c6c;">
              <el-icon :size="30"><UserFilled /></el-icon>
            </div>
            <div class="stat-content">
              <div class="stat-value">{{ stats.totalWorkers }}</div>
              <div class="stat-label">维修工人</div>
            </div>
          </div>
        </el-card>
      </el-col>
    </el-row>
    
    <!-- Quick Statistics Cards (Last 7 Days) -->
    <el-card class="quick-stats-card" v-loading="statsLoading">
      <template #header>
        <div class="card-header">
          <span>近7日统计概览</span>
          <div>
            <el-button type="warning" size="small" @click="showCalcDialog = true" style="margin-right: 8px;">
              <el-icon><Refresh /></el-icon>
              手动计算
            </el-button>
            <el-button type="success" size="small" @click="handleExportStats">
              <el-icon><Download /></el-icon>
              导出Excel
            </el-button>
          </div>
        </div>
      </template>
      <el-row :gutter="20">
        <el-col :span="6">
          <div class="quick-stat-item">
            <div class="quick-stat-label">总报修数</div>
            <div class="quick-stat-value">{{ quickStats.total_requests || 0 }}</div>
          </div>
        </el-col>
        <el-col :span="6">
          <div class="quick-stat-item">
            <div class="quick-stat-label">已完成</div>
            <div class="quick-stat-value" style="color: #67c23a;">{{ quickStats.completed_requests || 0 }}</div>
          </div>
        </el-col>
        <el-col :span="6">
          <div class="quick-stat-item">
            <div class="quick-stat-label">完工率</div>
            <div class="quick-stat-value" :style="{ color: getCompletionColor(quickStats.completion_rate) }">
              {{ quickStats.completion_rate || 0 }}%
            </div>
          </div>
        </el-col>
        <el-col :span="6">
          <div class="quick-stat-item">
            <div class="quick-stat-label">平均响应</div>
            <div class="quick-stat-value" style="font-size: 22px;">
              {{ quickStats.avg_response_hours || 0 }}小时
            </div>
          </div>
        </el-col>
      </el-row>
    </el-card>
    
    <!-- Manual Calculate Dialog -->
    <el-dialog v-model="showCalcDialog" title="手动计算统计数据" width="500px">
      <el-form label-width="80px">
        <el-form-item label="日期范围">
          <el-date-picker
            v-model="calcDateRange"
            type="daterange"
            range-separator="至"
            start-placeholder="开始日期"
            end-placeholder="结束日期"
            value-format="YYYY-MM-DD"
            style="width: 100%;"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showCalcDialog = false">取消</el-button>
        <el-button type="primary" @click="handleCalcStats" :loading="calcLoading">开始计算</el-button>
      </template>
    </el-dialog>
    
    <!-- Charts -->
    <el-row :gutter="20" class="chart-row">
      <el-col :span="16">
        <el-card>
          <template #header>工单趋势</template>
          <div ref="trendChartRef" style="height: 300px;"></div>
        </el-card>
      </el-col>
      <el-col :span="8">
        <el-card>
          <template #header>类别分布</template>
          <div ref="categoryChartRef" style="height: 300px;"></div>
        </el-card>
      </el-col>
    </el-row>
    
    <!-- Recent Requests -->
    <el-card class="recent-requests">
      <template #header>
        <div class="card-header">
          <span>最近工单</span>
          <el-button type="primary" size="small" @click="$router.push('/requests')">
            查看全部
          </el-button>
        </div>
      </template>
      <el-table :data="recentRequests" stripe v-loading="loading">
        <el-table-column prop="request_number" label="工单号" width="180" />
        <el-table-column prop="title" label="标题" />
        <el-table-column prop="status" label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="getStatusType(row.status)">
              {{ getStatusText(row.status) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="urgency_level" label="紧急程度" width="100">
          <template #default="{ row }">
            <el-tag :type="getUrgencyType(row.urgency_level)">
              {{ getUrgencyText(row.urgency_level) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="created_at" label="创建时间" width="180" />
        <el-table-column label="操作" width="100">
          <template #default="{ row }">
            <el-button size="small" @click="$router.push(`/requests/${row.id}`)">
              详情
            </el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted, onBeforeUnmount } from 'vue'
import { useRouter } from 'vue-router'
import * as echarts from 'echarts'
import { Document, CircleCheck, Clock, UserFilled, Download, Refresh } from '@element-plus/icons-vue'
import { getRequests, getWorkers } from '@/api/admin'
import request from '@/api/request'
import { ElMessage } from 'element-plus'
import dayjs from 'dayjs'

const router = useRouter()
const loading = ref(false)
const statsLoading = ref(false)
const showCalcDialog = ref(false)
const calcLoading = ref(false)
const calcDateRange = ref([dayjs().subtract(7, 'day').format('YYYY-MM-DD'), dayjs().format('YYYY-MM-DD')])
const trendChartRef = ref(null)
const categoryChartRef = ref(null)
let trendChart = null
let categoryChart = null

const stats = reactive({
  totalRequests: 0,
  completedRequests: 0,
  pendingRequests: 0,
  totalWorkers: 0
})

const quickStats = reactive({
  total_requests: 0,
  completed_requests: 0,
  completion_rate: 0,
  avg_response_hours: 0,
  daily_data: []
})

const recentRequests = ref([])

// Load quick statistics (last 7 days)
const loadQuickStats = async () => {
  statsLoading.value = true
  try {
    const response = await request.get('/admin/statistics/summary')
    // request interceptor already unwraps response.data
    if (response.code === 200) {
      const data = response.data
      quickStats.total_requests = data.total_requests || 0
      quickStats.completed_requests = data.completed_requests || 0
      quickStats.completion_rate = data.completion_rate || 0
      quickStats.avg_response_hours = data.avg_response_hours || 0
      quickStats.daily_data = data.daily_data || []
    }
  } catch (error) {
    console.error('Failed to load quick stats:', error)
  } finally {
    statsLoading.value = false
  }
}

// Manually calculate statistics for date range
const handleCalcStats = async () => {
  calcLoading.value = true
  try {
    const [startDate, endDate] = calcDateRange.value
    const response = await request.post('/admin/statistics/calculate', {
      start_date: startDate,
      end_date: endDate
    })
    
    if (response.code === 200) {
      ElMessage.success(response.message || '计算成功')
      showCalcDialog.value = false
      loadQuickStats()
      loadStats()
    }
  } catch (error) {
    console.error('Failed to calculate stats:', error)
    ElMessage.error('计算失败')
  } finally {
    calcLoading.value = false
  }
}

// Export statistics to Excel
const handleExportStats = async () => {
  try {
    ElMessage.info('正在生成Excel文件...')
    
    const response = await request.get('/admin/statistics/export', {
      params: {
        start_date: dayjs().subtract(7, 'day').format('YYYY-MM-DD'),
        end_date: dayjs().format('YYYY-MM-DD')
      },
      responseType: 'blob'
    })
    
    // Create download link
    const url = window.URL.createObjectURL(new Blob([response.data]))
    const link = document.createElement('a')
    link.href = url
    link.setAttribute('download', `statistics_${dayjs().format('YYYYMMDD')}.xlsx`)
    document.body.appendChild(link)
    link.click()
    link.remove()
    window.URL.revokeObjectURL(url)
    
    ElMessage.success('Excel文件下载成功')
  } catch (error) {
    console.error('Failed to export stats:', error)
    ElMessage.error('导出失败')
  }
}

// Get completion rate color
const getCompletionColor = (rate) => {
  if (!rate) return '#f56c6c'
  if (rate < 50) return '#f56c6c'
  if (rate < 80) return '#e6a23c'
  return '#67c23a'
}

// Load statistics
const loadStats = async () => {
  try {
    const [requestsRes, workersRes] = await Promise.all([
      getRequests({ page: 1, page_size: 100 }),
      getWorkers({ page: 1, page_size: 100 })
    ])
    
    // API helper already unwraps response, so requestsRes is {code, data, message}
    const allRequests = requestsRes.data.requests || []
    stats.totalRequests = requestsRes.data.total || 0
    stats.completedRequests = allRequests.filter(r => r.status === 'completed').length
    stats.pendingRequests = allRequests.filter(r => r.status === 'pending' || r.status === 'assigned').length
    stats.totalWorkers = workersRes.data.total || 0
    
    recentRequests.value = allRequests.slice(0, 10)
  } catch (error) {
    console.error('Failed to load stats:', error)
  }
}

// Initialize trend chart with real data
const initTrendChart = () => {
  if (!trendChartRef.value) return
  
  trendChart = echarts.init(trendChartRef.value)
  
  // Use real daily data from backend
  const dailyData = quickStats.daily_data
  
  if (!dailyData || dailyData.length === 0) {
    // Show empty state if no data
    const option = {
      title: {
        text: '暂无数据',
        left: 'center',
        top: 'middle',
        textStyle: {
          color: '#999',
          fontSize: 16
        }
      }
    }
    trendChart.setOption(option)
    return
  }
  
  const dates = dailyData.map(d => dayjs(d.stat_date).format('MM-DD'))
  const data = dailyData.map(d => d.total_requests || 0)
  
  const option = {
    tooltip: {
      trigger: 'axis'
    },
    grid: {
      left: '3%',
      right: '4%',
      bottom: '3%',
      containLabel: true
    },
    xAxis: {
      type: 'category',
      boundaryGap: false,
      data: dates
    },
    yAxis: {
      type: 'value'
    },
    series: [
      {
        name: '工单数',
        type: 'line',
        smooth: true,
        data: data,
        areaStyle: {
          color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
            { offset: 0, color: 'rgba(64, 158, 255, 0.3)' },
            { offset: 1, color: 'rgba(64, 158, 255, 0.05)' }
          ])
        },
        itemStyle: {
          color: '#409eff'
        }
      }
    ]
  }
  
  trendChart.setOption(option)
}

// Initialize category chart
const initCategoryChart = () => {
  if (!categoryChartRef.value) return
  
  categoryChart = echarts.init(categoryChartRef.value)
  
  const option = {
    tooltip: {
      trigger: 'item'
    },
    series: [
      {
        name: '类别分布',
        type: 'pie',
        radius: ['40%', '70%'],
        avoidLabelOverlap: false,
        itemStyle: {
          borderRadius: 10,
          borderColor: '#fff',
          borderWidth: 2
        },
        label: {
          show: true,
          formatter: '{b}: {c} ({d}%)'
        },
        data: [
          { value: 35, name: '电器维修', itemStyle: { color: '#409eff' } },
          { value: 25, name: '水管维修', itemStyle: { color: '#67c23a' } },
          { value: 20, name: '家具维修', itemStyle: { color: '#e6a23c' } },
          { value: 15, name: '网络维修', itemStyle: { color: '#f56c6c' } },
          { value: 5, name: '其他', itemStyle: { color: '#909399' } }
        ]
      }
    ]
  }
  
  categoryChart.setOption(option)
}

// Status helpers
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
    in_progress: '',
    completed: 'success',
    cancelled: 'danger'
  }
  return map[status] || ''
}

const getUrgencyText = (level) => {
  const map = {
    low: '一般',
    medium: '较急',
    high: '紧急'
  }
  return map[level] || level
}

const getUrgencyType = (level) => {
  const map = {
    low: 'info',
    medium: '',
    high: 'danger'
  }
  return map[level] || ''
}

// Resize handler
const handleResize = () => {
  trendChart?.resize()
  categoryChart?.resize()
}

onMounted(async () => {
  loading.value = true
  await loadStats()
  loading.value = false
  
  // Load quick statistics first, then initialize charts
  await loadQuickStats()
  
  setTimeout(() => {
    initTrendChart()
    initCategoryChart()
    window.addEventListener('resize', handleResize)
  }, 100)
})

onBeforeUnmount(() => {
  window.removeEventListener('resize', handleResize)
  trendChart?.dispose()
  categoryChart?.dispose()
})
</script>

<style scoped>
.dashboard {
  padding: 0;
}

.stats-row {
  margin-bottom: 20px;
}

.stat-card {
  display: flex;
  align-items: center;
  gap: 15px;
}

.stat-icon {
  width: 60px;
  height: 60px;
  border-radius: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #fff;
}

.stat-content {
  flex: 1;
}

.stat-value {
  font-size: 28px;
  font-weight: bold;
  color: #303133;
  line-height: 1;
}

.stat-label {
  font-size: 14px;
  color: #909399;
  margin-top: 8px;
}

.chart-row {
  margin-bottom: 20px;
}

.quick-stats-card {
  margin-bottom: 20px;
}

.quick-stat-item {
  text-align: center;
  padding: 15px 0;
}

.quick-stat-label {
  font-size: 14px;
  color: #909399;
  margin-bottom: 10px;
}

.quick-stat-value {
  font-size: 28px;
  font-weight: bold;
  color: #303133;
}

.recent-requests {
  margin-top: 20px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}
</style>
