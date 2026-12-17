<template>
  <div class="dashboard-page">
    <!-- Statistics Cards -->
    <el-row :gutter="20" style="margin-bottom: 20px">
      <el-col :span="6">
        <el-card shadow="hover">
          <div class="stat-card">
            <div class="stat-icon completed">
              <el-icon><CircleCheck /></el-icon>
            </div>
            <div class="stat-info">
              <div class="stat-value">{{ statistics.completed_count || 0 }}</div>
              <div class="stat-label">已完成工单</div>
            </div>
          </div>
        </el-card>
      </el-col>
      
      <el-col :span="6">
        <el-card shadow="hover">
          <div class="stat-card">
            <div class="stat-icon progress">
              <el-icon><Loading /></el-icon>
            </div>
            <div class="stat-info">
              <div class="stat-value">{{ statistics.in_progress_count || 0 }}</div>
              <div class="stat-label">进行中工单</div>
            </div>
          </div>
        </el-card>
      </el-col>
      
      <el-col :span="6">
        <el-card shadow="hover">
          <div class="stat-card">
            <div class="stat-icon assigned">
              <el-icon><Document /></el-icon>
            </div>
            <div class="stat-info">
              <div class="stat-value">{{ statistics.assigned_count || 0 }}</div>
              <div class="stat-label">已分配工单</div>
            </div>
          </div>
        </el-card>
      </el-col>
      
      <el-col :span="6">
        <el-card shadow="hover">
          <div class="stat-card">
            <div class="stat-icon rating">
              <el-icon><Star /></el-icon>
            </div>
            <div class="stat-info">
              <div class="stat-value">{{ statistics.avg_rating || 0 }}</div>
              <div class="stat-label">平均评分</div>
            </div>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <!-- Row 2: Additional Stats -->
    <el-row :gutter="20" style="margin-bottom: 20px">
      <el-col :span="6">
        <el-card shadow="hover">
          <div class="stat-card">
            <div class="stat-icon time">
              <el-icon><Clock /></el-icon>
            </div>
            <div class="stat-info">
              <div class="stat-value">{{ statistics.avg_work_hours?.toFixed(1) || 0 }}</div>
              <div class="stat-label">平均工时（小时）</div>
            </div>
          </div>
        </el-card>
      </el-col>
      
      <el-col :span="6">
        <el-card shadow="hover">
          <div class="stat-card">
            <div class="stat-icon today">
              <el-icon><Calendar /></el-icon>
            </div>
            <div class="stat-info">
              <div class="stat-value">{{ statistics.today_count || 0 }}</div>
              <div class="stat-label">今日完成</div>
            </div>
          </div>
        </el-card>
      </el-col>
      
      <el-col :span="6">
        <el-card shadow="hover">
          <div class="stat-card">
            <div class="stat-icon week">
              <el-icon><Tickets /></el-icon>
            </div>
            <div class="stat-info">
              <div class="stat-value">{{ statistics.week_count || 0 }}</div>
              <div class="stat-label">本周完成</div>
            </div>
          </div>
        </el-card>
      </el-col>
      
      <el-col :span="6">
        <el-card shadow="hover">
          <div class="stat-card">
            <div class="stat-icon month">
              <el-icon><Date /></el-icon>
            </div>
            <div class="stat-info">
              <div class="stat-value">{{ statistics.month_count || 0 }}</div>
              <div class="stat-label">本月完成</div>
            </div>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <!-- Charts Row 1 -->
    <el-row :gutter="20" style="margin-bottom: 20px">
      <el-col :span="12">
        <el-card>
          <template #header>
            <h3>月度完成趋势</h3>
          </template>
          <div ref="trendChartRef" class="chart-container"></div>
        </el-card>
      </el-col>
      
      <el-col :span="12">
        <el-card>
          <template #header>
            <h3>工单状态分布</h3>
          </template>
          <div ref="statusChartRef" class="chart-container"></div>
        </el-card>
      </el-col>
    </el-row>

    <!-- Charts Row 2 -->
    <el-row :gutter="20">
      <el-col :span="12">
        <el-card>
          <template #header>
            <h3>评分分布</h3>
          </template>
          <div ref="ratingChartRef" class="chart-container"></div>
        </el-card>
      </el-col>
      
      <el-col :span="12">
        <el-card>
          <template #header>
            <h3>工单类型分布</h3>
          </template>
          <div ref="categoryChartRef" class="chart-container"></div>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup>
import { ref, onMounted, onBeforeUnmount } from 'vue'
import * as echarts from 'echarts'
import { CircleCheck, Loading, Star, Document, Clock, Calendar, Tickets, Timer } from '@element-plus/icons-vue'
import { getWorkerStatistics } from '@/api/repair'
import { ElMessage } from 'element-plus'

const statistics = ref({
  completed_count: 0,
  in_progress_count: 0,
  assigned_count: 0,
  avg_rating: 0,
  avg_work_hours: 0,
  today_count: 0,
  week_count: 0,
  month_count: 0,
  monthly_trend: [],
  status_distribution: [],
  rating_distribution: [],
  category_distribution: []
})

const trendChartRef = ref(null)
const statusChartRef = ref(null)
const ratingChartRef = ref(null)
const categoryChartRef = ref(null)

let trendChart = null
let statusChart = null
let ratingChart = null
let categoryChart = null

// Load statistics
const loadStatistics = async () => {
  try {
    const res = await getWorkerStatistics()
    statistics.value = res.data
    
    // Render all charts
    renderTrendChart()
    renderStatusChart()
    renderRatingChart()
    renderCategoryChart()
  } catch (error) {
    console.error('Failed to load statistics:', error)
    ElMessage.error('加载统计数据失败')
  }
}

// Render trend chart
const renderTrendChart = () => {
  if (!trendChartRef.value) return
  
  trendChart = echarts.init(trendChartRef.value)
  
  const months = statistics.value.monthly_trend?.map(item => item.month) || []
  const counts = statistics.value.monthly_trend?.map(item => item.count) || []
  
  const option = {
    tooltip: {
      trigger: 'axis',
      axisPointer: {
        type: 'cross'
      }
    },
    xAxis: {
      type: 'category',
      data: months,
      axisLabel: {
        rotate: 45
      }
    },
    yAxis: {
      type: 'value',
      name: '完成工单数',
      minInterval: 1
    },
    series: [{
      data: counts,
      type: 'line',
      smooth: true,
      areaStyle: {
        color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
          { offset: 0, color: 'rgba(250, 140, 22, 0.5)' },
          { offset: 1, color: 'rgba(250, 140, 22, 0.1)' }
        ])
      },
      lineStyle: {
        width: 3,
        color: '#fa8c16'
      },
      itemStyle: {
        color: '#fa8c16'
      },
      emphasis: {
        focus: 'series'
      }
    }],
    grid: {
      left: '3%',
      right: '4%',
      bottom: '15%',
      containLabel: true
    }
  }
  
  trendChart.setOption(option)
}

// Render status distribution chart
const renderStatusChart = () => {
  if (!statusChartRef.value) return
  
  statusChart = echarts.init(statusChartRef.value)
  
  const data = statistics.value.status_distribution || []
  
  const option = {
    tooltip: {
      trigger: 'item',
      formatter: '{b}: {c} ({d}%)'
    },
    legend: {
      orient: 'vertical',
      right: '5%',
      top: 'center'
    },
    series: [{
      type: 'pie',
      radius: ['40%', '70%'],
      avoidLabelOverlap: false,
      itemStyle: {
        borderRadius: 10,
        borderColor: '#fff',
        borderWidth: 2
      },
      label: {
        show: false,
        position: 'center'
      },
      emphasis: {
        label: {
          show: true,
          fontSize: 20,
          fontWeight: 'bold'
        }
      },
      labelLine: {
        show: false
      },
      data: data.map((item, index) => ({
        value: item.count,
        name: item.status,
        itemStyle: {
          color: ['#fa8c16', '#1890ff', '#52c41a', '#faad14'][index % 4]
        }
      }))
    }],
    color: ['#fa8c16', '#1890ff', '#52c41a', '#faad14']
  }
  
  statusChart.setOption(option)
}

// Render rating distribution chart
const renderRatingChart = () => {
  if (!ratingChartRef.value) return
  
  ratingChart = echarts.init(ratingChartRef.value)
  
  const data = statistics.value.rating_distribution || []
  
  const option = {
    tooltip: {
      trigger: 'axis',
      axisPointer: {
        type: 'shadow'
      }
    },
    xAxis: {
      type: 'category',
      data: data.map(item => item.rating + '星'),
      axisLabel: {
        fontSize: 12
      }
    },
    yAxis: {
      type: 'value',
      name: '工单数量',
      minInterval: 1
    },
    series: [{
      data: data.map(item => item.count),
      type: 'bar',
      barWidth: '50%',
      itemStyle: {
        color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
          { offset: 0, color: '#faad14' },
          { offset: 1, color: '#fa8c16' }
        ]),
        borderRadius: [5, 5, 0, 0]
      },
      emphasis: {
        itemStyle: {
          color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
            { offset: 0, color: '#ffc53d' },
            { offset: 1, color: '#faad14' }
          ])
        }
      }
    }],
    grid: {
      left: '3%',
      right: '4%',
      bottom: '3%',
      containLabel: true
    }
  }
  
  ratingChart.setOption(option)
}

// Render category distribution chart
const renderCategoryChart = () => {
  if (!categoryChartRef.value) return
  
  categoryChart = echarts.init(categoryChartRef.value)
  
  const data = statistics.value.category_distribution || []
  
  const option = {
    tooltip: {
      trigger: 'item',
      formatter: '{b}: {c} ({d}%)'
    },
    legend: {
      orient: 'vertical',
      left: 'left'
    },
    series: [{
      type: 'pie',
      radius: '65%',
      center: ['60%', '50%'],
      itemStyle: {
        borderRadius: 8,
        borderColor: '#fff',
        borderWidth: 2
      },
      label: {
        show: true,
        formatter: '{b}: {d}%'
      },
      emphasis: {
        label: {
          show: true,
          fontSize: 14,
          fontWeight: 'bold'
        }
      },
      data: data.map((item, index) => ({
        value: item.count,
        name: item.category,
        itemStyle: {
          color: ['#fa8c16', '#1890ff', '#52c41a', '#722ed1', '#13c2c2', '#eb2f96'][index % 6]
        }
      }))
    }]
  }
  
  categoryChart.setOption(option)
}

// Handle window resize
const handleResize = () => {
  if (trendChart) trendChart.resize()
  if (statusChart) statusChart.resize()
  if (ratingChart) ratingChart.resize()
  if (categoryChart) categoryChart.resize()
}

onMounted(() => {
  loadStatistics()
  window.addEventListener('resize', handleResize)
})

onBeforeUnmount(() => {
  if (trendChart) trendChart.dispose()
  if (statusChart) statusChart.dispose()
  if (ratingChart) ratingChart.dispose()
  if (categoryChart) categoryChart.dispose()
  window.removeEventListener('resize', handleResize)
})
</script>

<style scoped>
.dashboard-page {
  padding: 0;
}

.stat-card {
  display: flex;
  align-items: center;
  gap: 20px;
}

.stat-icon {
  width: 60px;
  height: 60px;
  border-radius: 8px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 28px;
  color: white;
}

.stat-icon.completed {
  background-color: #52c41a;
}

.stat-icon.progress {
  background-color: #1890ff;
}

.stat-icon.assigned {
  background-color: #722ed1;
}

.stat-icon.rating {
  background-color: #faad14;
}

.stat-icon.time {
  background-color: #13c2c2;
}

.stat-icon.today {
  background-color: #eb2f96;
}

.stat-icon.week {
  background-color: #fa541c;
}

.stat-icon.month {
  background-color: #2f54eb;
}

.stat-info {
  flex: 1;
}

.stat-value {
  font-size: 28px;
  font-weight: bold;
  color: #262626;
}

.stat-label {
  font-size: 14px;
  color: #8c8c8c;
  margin-top: 5px;
}

.chart-container {
  height: 350px;
  width: 100%;
}

:deep(.el-card__header) {
  padding: 15px 20px;
}

:deep(.el-card__header h3) {
  margin: 0;
  font-size: 16px;
  font-weight: 600;
  color: #262626;
}
</style>
