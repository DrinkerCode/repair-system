<template>
  <div class="statistics-page" v-loading="loading">
    <el-card>
      <template #header>
        <div class="card-header">
          <h2>数据统计</h2>
          <div class="header-actions">
            <el-date-picker
              v-model="dateRange"
              type="daterange"
              range-separator="至"
              start-placeholder="开始日期"
              end-placeholder="结束日期"
              format="YYYY-MM-DD"
              value-format="YYYY-MM-DD"
              @change="handleDateRangeChange"
              style="width: 280px;"
            />
            <el-select v-model="daysRange" placeholder="快速选择" @change="handleQuickSelect" style="width: 150px; margin-left: 10px;">
              <el-option label="近7天" :value="7" />
              <el-option label="近15天" :value="15" />
              <el-option label="近30天" :value="30" />
              <el-option label="近90天" :value="90" />
            </el-select>
            <el-button type="primary" @click="handleCalculateStats" style="margin-left: 10px;">
              <el-icon><Refresh /></el-icon>
              重新计算
            </el-button>
            <el-button type="success" @click="handleExportExcel" style="margin-left: 10px;">
              <el-icon><Download /></el-icon>
              导出Excel
            </el-button>
          </div>
        </div>
      </template>

      <!-- Summary Cards -->
      <el-row :gutter="20" class="summary-cards">
        <el-col :span="6">
          <el-card shadow="hover">
            <div class="summary-card">
              <div class="summary-icon" style="background: #409eff;">
                <el-icon :size="32"><Document /></el-icon>
              </div>
              <div class="summary-content">
                <div class="summary-value">{{ summary.total_requests || 0 }}</div>
                <div class="summary-label">总报修数</div>
              </div>
            </div>
          </el-card>
        </el-col>
        <el-col :span="6">
          <el-card shadow="hover">
            <div class="summary-card">
              <div class="summary-icon" style="background: #67c23a;">
                <el-icon :size="32"><CircleCheck /></el-icon>
              </div>
              <div class="summary-content">
                <div class="summary-value">{{ summary.completed_requests || 0 }}</div>
                <div class="summary-label">已完成</div>
              </div>
            </div>
          </el-card>
        </el-col>
        <el-col :span="6">
          <el-card shadow="hover">
            <div class="summary-card">
              <div class="summary-icon" style="background: #e6a23c;">
                <el-icon :size="32"><Clock /></el-icon>
              </div>
              <div class="summary-content">
                <div class="summary-value">{{ summary.avg_response_hours || 0 }}h</div>
                <div class="summary-label">平均响应时间</div>
              </div>
            </div>
          </el-card>
        </el-col>
        <el-col :span="6">
          <el-card shadow="hover">
            <div class="summary-card">
              <div class="summary-icon" style="background: #f56c6c;">
                <el-icon :size="32"><Timer /></el-icon>
              </div>
              <div class="summary-content">
                <div class="summary-value">{{ summary.avg_completion_hours || 0 }}h</div>
                <div class="summary-label">平均完成时间</div>
              </div>
            </div>
          </el-card>
        </el-col>
      </el-row>

      <!-- Completion Rate -->
      <el-card style="margin-top: 20px;">
        <template #header>
          <h3>完工率</h3>
        </template>
        <div class="completion-rate">
          <el-progress 
            :percentage="summary.completion_rate || 0" 
            :color="getProgressColor"
            :stroke-width="20"
          />
          <div class="rate-text">
            {{ summary.completed_requests || 0 }} / {{ summary.total_requests || 0 }} ({{ summary.completion_rate || 0 }}%)
          </div>
        </div>
      </el-card>

      <!-- Charts Row -->
      <el-row :gutter="20" style="margin-top: 20px;">
        <!-- Trend Chart -->
        <el-col :span="16">
          <el-card>
            <template #header>
              <h3>报修趋势</h3>
            </template>
            <div ref="trendChartRef" class="chart-container"></div>
          </el-card>
        </el-col>

        <!-- Category Distribution -->
        <el-col :span="8">
          <el-card>
            <template #header>
              <h3>分类分布</h3>
            </template>
            <div ref="categoryChartRef" class="chart-container"></div>
          </el-card>
        </el-col>
      </el-row>

      <!-- Daily Data Table -->
      <el-card style="margin-top: 20px;">
        <template #header>
          <h3>每日统计明细</h3>
        </template>
        <el-table :data="dailyData" stripe border max-height="400">
          <el-table-column prop="stat_date" label="日期" width="120" />
          <el-table-column prop="total_requests" label="总报修数" width="100" />
          <el-table-column prop="completed_requests" label="已完成" width="100" />
          <el-table-column label="完成率" width="100">
            <template #default="{ row }">
              {{ row.total_requests > 0 ? ((row.completed_requests / row.total_requests * 100).toFixed(1) + '%') : '0%' }}
            </template>
          </el-table-column>
          <el-table-column prop="avg_response_hours" label="平均响应(小时)" width="130">
            <template #default="{ row }">
              {{ row.avg_response_hours || '-' }}
            </template>
          </el-table-column>
          <el-table-column prop="avg_completion_hours" label="平均完成(小时)" width="140">
            <template #default="{ row }">
              {{ row.avg_completion_hours || '-' }}
            </template>
          </el-table-column>
          <el-table-column label="分类分布" min-width="200">
            <template #default="{ row }">
              <el-tag
                v-for="(count, category) in row.category_distribution"
                :key="category"
                size="small"
                style="margin-right: 5px; margin-bottom: 5px;"
              >
                {{ category }}: {{ count }}
              </el-tag>
              <span v-if="!row.category_distribution || Object.keys(row.category_distribution).length === 0">
                -
              </span>
            </template>
          </el-table-column>
        </el-table>
      </el-card>
    </el-card>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted, nextTick } from 'vue'
import { ElMessage } from 'element-plus'
import { Document, CircleCheck, Clock, Timer, Refresh, Download } from '@element-plus/icons-vue'
import * as echarts from 'echarts'
import request from '@/api/request'
import dayjs from 'dayjs'

const loading = ref(false)
const summary = ref({})
const dailyData = ref([])
const daysRange = ref(7)
const dateRange = ref([])

const trendChartRef = ref(null)
const categoryChartRef = ref(null)

let trendChart = null
let categoryChart = null

// Fetch summary statistics
const fetchSummary = async () => {
  try {
    const response = await request.get('/admin/statistics', {
      params: { days: daysRange.value }
    })
    console.log('Fetch summary response:', response)
    if (response.code === 200) {
      summary.value = response.data
      dailyData.value = response.data.daily_data || []
      console.log('Daily data loaded:', dailyData.value)
      
      // Update charts after data is loaded
      await nextTick()
      updateCharts()
    }
  } catch (error) {
    ElMessage.error('获取统计数据失败')
    console.error('Fetch summary error:', error)
  }
}

// Update charts
const updateCharts = () => {
  updateTrendChart()
  updateCategoryChart()
}

// Update trend chart
const updateTrendChart = () => {
  if (!trendChartRef.value) return
  
  if (!trendChart) {
    trendChart = echarts.init(trendChartRef.value)
  }
  
  const dates = dailyData.value.map(d => d.stat_date).reverse()
  const totalRequests = dailyData.value.map(d => d.total_requests).reverse()
  const completedRequests = dailyData.value.map(d => d.completed_requests).reverse()
  
  const option = {
    tooltip: {
      trigger: 'axis',
      axisPointer: {
        type: 'cross'
      }
    },
    legend: {
      data: ['总报修数', '已完成']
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
        name: '总报修数',
        type: 'line',
        data: totalRequests,
        smooth: true,
        itemStyle: { color: '#409eff' },
        areaStyle: {
          color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
            { offset: 0, color: 'rgba(64, 158, 255, 0.3)' },
            { offset: 1, color: 'rgba(64, 158, 255, 0.05)' }
          ])
        }
      },
      {
        name: '已完成',
        type: 'line',
        data: completedRequests,
        smooth: true,
        itemStyle: { color: '#67c23a' },
        areaStyle: {
          color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
            { offset: 0, color: 'rgba(103, 194, 58, 0.3)' },
            { offset: 1, color: 'rgba(103, 194, 58, 0.05)' }
          ])
        }
      }
    ]
  }
  
  trendChart.setOption(option)
}

// Update category chart
const updateCategoryChart = () => {
  if (!categoryChartRef.value) return
  
  if (!categoryChart) {
    categoryChart = echarts.init(categoryChartRef.value)
  }
  
  // Aggregate category distribution from all days
  const categoryCount = {}
  dailyData.value.forEach(day => {
    const dist = day.category_distribution || {}
    Object.entries(dist).forEach(([category, count]) => {
      categoryCount[category] = (categoryCount[category] || 0) + count
    })
  })
  
  const categories = Object.keys(categoryCount)
  const counts = Object.values(categoryCount)
  
  const option = {
    tooltip: {
      trigger: 'item',
      formatter: '{b}: {c} ({d}%)'
    },
    legend: {
      orient: 'vertical',
      left: 'left',
      type: 'scroll'
    },
    series: [
      {
        name: '分类分布',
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
          formatter: '{b}: {d}%'
        },
        emphasis: {
          label: {
            show: true,
            fontSize: 14,
            fontWeight: 'bold'
          }
        },
        data: categories.map((cat, idx) => ({
          name: cat,
          value: counts[idx]
        }))
      }
    ]
  }
  
  categoryChart.setOption(option)
}

// Handle date range change
const handleDateRangeChange = (dates) => {
  if (dates && dates.length === 2) {
    const days = dayjs(dates[1]).diff(dayjs(dates[0]), 'day') + 1
    daysRange.value = days
    fetchSummary()
  }
}

// Handle quick select
const handleQuickSelect = (days) => {
  dateRange.value = []
  daysRange.value = days
  fetchSummary()
}

// Calculate statistics
const handleCalculateStats = async () => {
  try {
    loading.value = true
    const response = await request.post('/admin/statistics/calculate', {
      start_date: dayjs().subtract(daysRange.value, 'day').format('YYYY-MM-DD'),
      end_date: dayjs().format('YYYY-MM-DD')
    })
    console.log('Calculate stats response:', response)
    if (response.code === 200) {
      ElMessage.success(response.message || '统计计算成功')
      fetchSummary()
    } else {
      ElMessage.error(response.message || '计算失败')
    }
  } catch (error) {
    console.error('Calculate stats error:', error)
    ElMessage.error(error.response?.data?.message || error.message || '计算失败')
  } finally {
    loading.value = false
  }
}

// Export to Excel
const handleExportExcel = async () => {
  try {
    ElMessage.info('正在生成Excel文件...')
    
    const params = {}
    if (dateRange.value && dateRange.value.length === 2) {
      params.start_date = dateRange.value[0]
      params.end_date = dateRange.value[1]
    } else {
      params.start_date = dayjs().subtract(daysRange.value, 'day').format('YYYY-MM-DD')
      params.end_date = dayjs().format('YYYY-MM-DD')
    }
    
    const response = await request.get('/admin/statistics/export', {
      params,
      responseType: 'blob'
    })
    
    // Create download link
    const url = window.URL.createObjectURL(new Blob([response.data]))
    const link = document.createElement('a')
    link.href = url
    const filename = `statistics_${params.start_date}_to_${params.end_date}.xlsx`
    link.setAttribute('download', filename)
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

// Get progress color
const getProgressColor = (percentage) => {
  if (percentage < 50) return '#f56c6c'
  if (percentage < 80) return '#e6a23c'
  return '#67c23a'
}

// Initialize
onMounted(() => {
  fetchSummary()
  
  // Resize charts on window resize
  window.addEventListener('resize', () => {
    trendChart?.resize()
    categoryChart?.resize()
  })
})
</script>

<style scoped>
.statistics-page {
  padding: 20px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.card-header h2 {
  margin: 0;
  font-size: 20px;
}

.header-actions {
  display: flex;
  align-items: center;
}

.summary-cards {
  margin-top: 10px;
}

.summary-card {
  display: flex;
  align-items: center;
  gap: 15px;
}

.summary-icon {
  width: 60px;
  height: 60px;
  border-radius: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: white;
}

.summary-content {
  flex: 1;
}

.summary-value {
  font-size: 28px;
  font-weight: bold;
  color: #303133;
}

.summary-label {
  font-size: 14px;
  color: #909399;
  margin-top: 5px;
}

.completion-rate {
  padding: 20px 0;
}

.rate-text {
  text-align: center;
  margin-top: 10px;
  font-size: 16px;
  color: #606266;
}

.chart-container {
  height: 350px;
  width: 100%;
}
</style>
