<template>
  <div class="dashboard">
    <h2 class="page-title">数据看板</h2>
    
    <el-row :gutter="20" class="stats-cards">
      <el-col :span="6">
        <el-card shadow="hover">
          <div class="stat-card">
            <div class="stat-value">{{ stats.totalRequests }}</div>
            <div class="stat-label">总报修数</div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card shadow="hover">
          <div class="stat-card">
            <div class="stat-value">{{ stats.pendingRequests }}</div>
            <div class="stat-label">待处理</div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card shadow="hover">
          <div class="stat-card">
            <div class="stat-value">{{ stats.completedRequests }}</div>
            <div class="stat-label">已完成</div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card shadow="hover">
          <div class="stat-card">
            <div class="stat-value">{{ stats.avgRating }}</div>
            <div class="stat-label">平均评分</div>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <el-row :gutter="20" class="charts-row">
      <el-col :span="12">
        <el-card>
          <div ref="categoryChartRef" class="chart-container"></div>
        </el-card>
      </el-col>
      <el-col :span="12">
        <el-card>
          <div ref="trendChartRef" class="chart-container"></div>
        </el-card>
      </el-col>
    </el-row>

    <el-row :gutter="20" class="charts-row">
      <el-col :span="24">
        <el-card>
          <div ref="statusChartRef" class="chart-container" style="height: 300px;"></div>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup>
import { ref, onMounted, onUnmounted } from 'vue'
import * as echarts from 'echarts'
import { getRequestsStats, getRequests } from '@/api/repair'

const stats = ref({
  totalRequests: 0,
  pendingRequests: 0,
  completedRequests: 0,
  avgRating: 0
})

const categoryChartRef = ref(null)
const trendChartRef = ref(null)
const statusChartRef = ref(null)

let categoryChart = null
let trendChart = null
let statusChart = null

const fetchStats = async () => {
  try {
    // Fetch stats from dedicated endpoint
    const res = await getRequestsStats()
    const statsData = res.data
    
    stats.value.totalRequests = statsData.total
    stats.value.pendingRequests = statsData.pending
    stats.value.completedRequests = statsData.completed
    stats.value.avgRating = 4.5 // This would come from API in real implementation
    
    // If no requests, render empty charts
    if (statsData.total === 0) {
      renderEmptyCharts()
    } else {
      // Fetch requests for charts (limit to recent 50)
      const requestsRes = await getRequests({ page: 1, page_size: 50 })
      renderCharts(requestsRes.data)
    }
  } catch (error) {
    console.error('Failed to fetch stats:', error)
    // Render empty charts on error
    renderEmptyCharts()
  }
}

const renderEmptyCharts = () => {
  // Render empty charts for new users
  const categoryOption = {
    title: { text: '报修类型分布', left: 'center' },
    tooltip: { trigger: 'item' },
    legend: { orient: 'vertical', left: 'left', top: 40 },
    series: [{
      type: 'pie',
      radius: '60%',
      data: [],
      label: { show: false }
    }]
  }
  
  categoryChart = echarts.init(categoryChartRef.value)
  categoryChart.setOption(categoryOption)
  
  const trendOption = {
    title: { text: '月度报修趋势', left: 'center' },
    tooltip: { trigger: 'axis' },
    xAxis: { type: 'category', data: [] },
    yAxis: { type: 'value' },
    series: []
  }
  
  trendChart = echarts.init(trendChartRef.value)
  trendChart.setOption(trendOption)
  
  const statusOption = {
    title: { text: '工单状态分布', left: 'center' },
    tooltip: { trigger: 'axis' },
    xAxis: { type: 'category', data: [] },
    yAxis: { type: 'value' },
    series: []
  }
  
  statusChart = echarts.init(statusChartRef.value)
  statusChart.setOption(statusOption)
}

const renderCharts = (requests) => {
  // Category distribution pie chart
  const categoryData = {}
  requests.forEach(req => {
    const cat = req.category_name || '未知'
    categoryData[cat] = (categoryData[cat] || 0) + 1
  })
  
  const categoryOption = {
    title: { text: '报修类型分布', left: 'center' },
    tooltip: { trigger: 'item' },
    legend: { orient: 'vertical', left: 'left', top: 40 },
    series: [{
      type: 'pie',
      radius: '60%',
      data: Object.entries(categoryData).map(([name, value]) => ({ name, value })),
      emphasis: {
        itemStyle: {
          shadowBlur: 10,
          shadowOffsetX: 0,
          shadowColor: 'rgba(0, 0, 0, 0.5)'
        }
      },
      label: { show: true, formatter: '{b}: {c} ({d}%)' }
    }]
  }
  
  categoryChart = echarts.init(categoryChartRef.value)
  categoryChart.setOption(categoryOption)
  
  // Monthly trend line chart
  const monthlyData = {}
  requests.forEach(req => {
    const month = req.created_at?.substring(0, 7) || '未知'
    monthlyData[month] = (monthlyData[month] || 0) + 1
  })
  
  const sortedMonths = Object.keys(monthlyData).sort()
  const trendOption = {
    title: { text: '月度报修趋势', left: 'center' },
    tooltip: { trigger: 'axis' },
    xAxis: {
      type: 'category',
      data: sortedMonths,
      axisLabel: { rotate: 45 }
    },
    yAxis: { type: 'value' },
    series: [{
      data: sortedMonths.map(m => monthlyData[m]),
      type: 'line',
      smooth: true,
      itemStyle: { color: '#1890FF' },
      areaStyle: {
        color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
          { offset: 0, color: 'rgba(24, 144, 255, 0.3)' },
          { offset: 1, color: 'rgba(24, 144, 255, 0.05)' }
        ])
      }
    }]
  }
  
  trendChart = echarts.init(trendChartRef.value)
  trendChart.setOption(trendOption)
  
  // Status distribution bar chart
  const statusData = {}
  requests.forEach(req => {
    const statusMap = {
      'pending': '待处理',
      'assigned': '已分配',
      'in_progress': '处理中',
      'completed': '已完成',
      'cancelled': '已取消'
    }
    const status = statusMap[req.status] || req.status
    statusData[status] = (statusData[status] || 0) + 1
  })
  
  const statusOption = {
    title: { text: '工单状态分布', left: 'center' },
    tooltip: { trigger: 'axis' },
    xAxis: {
      type: 'category',
      data: Object.keys(statusData),
      axisLabel: { rotate: 30 }
    },
    yAxis: { type: 'value' },
    series: [{
      data: Object.values(statusData),
      type: 'bar',
      itemStyle: { color: '#1890FF' },
      label: { show: true, position: 'top' }
    }]
  }
  
  statusChart = echarts.init(statusChartRef.value)
  statusChart.setOption(statusOption)
}

onMounted(() => {
  fetchStats()
  
  window.addEventListener('resize', () => {
    categoryChart?.resize()
    trendChart?.resize()
    statusChart?.resize()
  })
})

onUnmounted(() => {
  categoryChart?.dispose()
  trendChart?.dispose()
  statusChart?.dispose()
})
</script>

<style scoped>
.dashboard {
  padding: 20px;
}

.page-title {
  margin-bottom: 24px;
  color: #262626;
  font-size: 24px;
}

.stats-cards {
  margin-bottom: 24px;
}

.stat-card {
  text-align: center;
  padding: 20px 0;
}

.stat-value {
  font-size: 36px;
  font-weight: bold;
  color: #1890FF;
  margin-bottom: 8px;
}

.stat-label {
  font-size: 14px;
  color: #8c8c8c;
}

.charts-row {
  margin-bottom: 24px;
}

.chart-container {
  width: 100%;
  height: 350px;
}
</style>
