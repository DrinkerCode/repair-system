<template>
  <div class="spark-analysis">
    <el-card class="header-card">
      <div class="page-header">
        <h2>Spark离线数据分析</h2>
        <p class="description">基于Apache Spark的大数据批量处理、ETL和智能分析系统</p>
      </div>
    </el-card>

    <el-row :gutter="20" class="stats-row">
      <el-col :span="6">
        <el-card class="stat-card">
          <div class="stat-content">
            <div class="stat-icon task-icon">
              <i class="el-icon-s-order"></i>
            </div>
            <div class="stat-info">
              <div class="stat-value">{{ stats.totalTasks }}</div>
              <div class="stat-label">总任务数</div>
            </div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card class="stat-card">
          <div class="stat-content">
            <div class="stat-icon success-icon">
              <i class="el-icon-success"></i>
            </div>
            <div class="stat-info">
              <div class="stat-value">{{ stats.completedTasks }}</div>
              <div class="stat-label">完成任务</div>
            </div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card class="stat-card">
          <div class="stat-content">
            <div class="stat-icon report-icon">
              <i class="el-icon-document"></i>
            </div>
            <div class="stat-info">
              <div class="stat-value">{{ stats.totalReports }}</div>
              <div class="stat-label">分析报告</div>
            </div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card class="stat-card">
          <div class="stat-content">
            <div class="stat-icon data-icon">
              <i class="el-icon-data-line"></i>
            </div>
            <div class="stat-info">
              <div class="stat-value">{{ stats.totalRecords }}</div>
              <div class="stat-label">处理记录</div>
            </div>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <el-tabs v-model="activeTab" type="border-card" @tab-change="handleTabChange">
      <el-tab-pane label="ETL任务管理" name="etl">
        <el-card>
          <div class="toolbar">
            <el-button type="primary" @click="showRunETLDialog">
              <i class="el-icon-video-play"></i> 执行ETL任务
            </el-button>
            <el-button @click="refreshTasks">
              <i class="el-icon-refresh"></i> 刷新
            </el-button>
          </div>

          <el-table :data="tasks" v-loading="loading" stripe border>
            <el-table-column prop="id" label="ID" width="80" />
            <el-table-column prop="task_name" label="任务名称" min-width="200" />
            <el-table-column prop="task_type" label="类型" width="100">
              <template #default="{ row }">
                <el-tag :type="getTypeColor(row.task_type)">{{ getTaskTypeChinese(row.task_type) }}</el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="status" label="状态" width="120">
              <template #default="{ row }">
                <el-tag :type="getStatusColor(row.status)">{{ getStatusText(row.status) }}</el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="input_record_count" label="输入记录" width="100" />
            <el-table-column prop="output_record_count" label="输出记录" width="100" />
            <el-table-column prop="duration_seconds" label="耗时(秒)" width="100">
              <template #default="{ row }">
                {{ row.duration_seconds ? row.duration_seconds.toFixed(2) : '-' }}
              </template>
            </el-table-column>
            <el-table-column prop="created_at" label="创建时间" width="180" />
            <el-table-column label="操作" width="150" fixed="right">
              <template #default="{ row }">
                <el-button size="small" @click="viewTaskDetail(row)">详情</el-button>
              </template>
            </el-table-column>
          </el-table>

          <el-pagination
            v-if="pagination.total > 0"
            @current-change="handlePageChange"
            :current-page="pagination.page"
            :page-size="pagination.per_page"
            :total="pagination.total"
            layout="total, prev, pager, next"
            style="margin-top: 20px; text-align: right"
          />
        </el-card>
      </el-tab-pane>

      <el-tab-pane label="分析报告" name="reports">
        <el-card>
          <div class="toolbar">
            <el-button type="primary" @click="showGenerateReportDialog">
              <i class="el-icon-document-add"></i> 生成报告
            </el-button>
            <el-button @click="refreshReports">
              <i class="el-icon-refresh"></i> 刷新
            </el-button>
          </div>

          <el-table :data="reports" v-loading="reportLoading" stripe border>
            <el-table-column prop="id" label="ID" width="80" />
            <el-table-column prop="report_name" label="报告名称" min-width="250" />
            <el-table-column prop="report_type" label="报告类型" width="120">
              <template #default="{ row }">
                <el-tag>{{ getReportTypeChinese(row.report_type) }}</el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="report_period_start" label="开始日期" width="120" />
            <el-table-column prop="report_period_end" label="结束日期" width="120" />
            <el-table-column prop="generator_name" label="生成者" width="120" />
            <el-table-column prop="created_at" label="生成时间" width="180" />
            <el-table-column label="操作" width="200" fixed="right">
              <template #default="{ row }">
                <el-button size="small" type="primary" @click="viewReportDetail(row)">查看</el-button>
                <el-button size="small" type="success" @click="exportReport(row)">导出</el-button>
              </template>
            </el-table-column>
          </el-table>

          <el-pagination
            v-if="reportPagination.total > 0"
            @current-change="handleReportPageChange"
            :current-page="reportPagination.page"
            :page-size="reportPagination.per_page"
            :total="reportPagination.total"
            layout="total, prev, pager, next"
            style="margin-top: 20px; text-align: right"
          />
        </el-card>
      </el-tab-pane>

      <el-tab-pane label="ETL结果数据" name="results">
        <el-card>
          <div class="toolbar">
            <el-select v-model="resultFilter.category" placeholder="选择类别" clearable style="width: 150px">
              <el-option label="维修数据" value="repair" />
              <el-option label="设备数据" value="equipment" />
              <el-option label="库存数据" value="inventory" />
            </el-select>
            <el-button type="primary" @click="loadETLResults">
              <i class="el-icon-search"></i> 查询
            </el-button>
          </div>

          <el-table :data="etlResults" v-loading="resultLoading" stripe border max-height="500">
            <el-table-column prop="id" label="ID" width="80" />
            <el-table-column prop="metric_name" label="指标名称" width="200">
              <template #default="{ row }">
                {{ getMetricNameChinese(row.metric_name) }}
              </template>
            </el-table-column>
            <el-table-column prop="metric_category" label="类别" width="120">
              <template #default="{ row }">
                <el-tag :type="getCategoryColor(row.metric_category)">{{ getCategoryChinese(row.metric_category) }}</el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="metric_value" label="指标值" width="120" />
            <el-table-column prop="dimension" label="维度" min-width="150" />
            <el-table-column prop="data_date" label="数据日期" width="120" />
            <el-table-column prop="created_at" label="创建时间" width="180" />
          </el-table>

          <el-pagination
            v-if="resultPagination.total > 0"
            @current-change="handleResultPageChange"
            :current-page="resultPagination.page"
            :page-size="resultPagination.per_page"
            :total="resultPagination.total"
            layout="total, prev, pager, next"
            style="margin-top: 20px; text-align: right"
          />
        </el-card>
      </el-tab-pane>
    </el-tabs>

    <!-- 执行ETL对话框 -->
    <el-dialog v-model="etlDialogVisible" title="执行ETL任务" width="500px">
      <el-form :model="etlForm" label-width="100px">
        <el-form-item label="开始日期">
          <el-date-picker
            v-model="etlForm.start_date"
            type="date"
            placeholder="选择开始日期"
            format="YYYY-MM-DD"
            value-format="YYYY-MM-DD"
            style="width: 100%"
          />
        </el-form-item>
        <el-form-item label="结束日期">
          <el-date-picker
            v-model="etlForm.end_date"
            type="date"
            placeholder="选择结束日期"
            format="YYYY-MM-DD"
            value-format="YYYY-MM-DD"
            style="width: 100%"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="etlDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="confirmRunETL" :loading="etlRunning">
          确认执行
        </el-button>
      </template>
    </el-dialog>

    <!-- 生成报告对话框 -->
    <el-dialog v-model="reportDialogVisible" title="生成分析报告" width="500px">
      <el-form :model="reportForm" label-width="100px">
        <el-form-item label="报告名称">
          <el-input v-model="reportForm.report_name" placeholder="输入报告名称" />
        </el-form-item>
        <el-form-item label="报告类型">
          <el-select v-model="reportForm.report_type" style="width: 100%">
            <el-option label="日报" value="daily" />
            <el-option label="周报" value="weekly" />
            <el-option label="月报" value="monthly" />
            <el-option label="自定义" value="custom" />
          </el-select>
        </el-form-item>
        <el-form-item label="开始日期">
          <el-date-picker
            v-model="reportForm.start_date"
            type="date"
            placeholder="选择开始日期"
            format="YYYY-MM-DD"
            value-format="YYYY-MM-DD"
            style="width: 100%"
          />
        </el-form-item>
        <el-form-item label="结束日期">
          <el-date-picker
            v-model="reportForm.end_date"
            type="date"
            placeholder="选择结束日期"
            format="YYYY-MM-DD"
            value-format="YYYY-MM-DD"
            style="width: 100%"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="reportDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="confirmGenerateReport" :loading="reportGenerating">
          生成报告
        </el-button>
      </template>
    </el-dialog>

    <!-- 任务详情对话框 -->
    <el-dialog v-model="taskDetailVisible" title="任务详情" width="700px">
      <el-descriptions :column="2" border v-if="selectedTask">
        <el-descriptions-item label="任务ID">{{ selectedTask.id }}</el-descriptions-item>
        <el-descriptions-item label="任务名称">{{ selectedTask.task_name }}</el-descriptions-item>
        <el-descriptions-item label="任务类型">{{ selectedTask.task_type }}</el-descriptions-item>
        <el-descriptions-item label="状态">
          <el-tag :type="getStatusColor(selectedTask.status)">
            {{ getStatusText(selectedTask.status) }}
          </el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="开始时间">{{ selectedTask.start_time }}</el-descriptions-item>
        <el-descriptions-item label="结束时间">{{ selectedTask.end_time || '-' }}</el-descriptions-item>
        <el-descriptions-item label="耗时">{{ selectedTask.duration_seconds ? selectedTask.duration_seconds.toFixed(2) + '秒' : '-' }}</el-descriptions-item>
        <el-descriptions-item label="输入记录">{{ selectedTask.input_record_count }}</el-descriptions-item>
        <el-descriptions-item label="输出记录">{{ selectedTask.output_record_count }}</el-descriptions-item>
        <el-descriptions-item label="创建者">{{ selectedTask.creator_name }}</el-descriptions-item>
        <el-descriptions-item label="创建时间">{{ selectedTask.created_at }}</el-descriptions-item>
        <el-descriptions-item label="更新时间">{{ selectedTask.updated_at }}</el-descriptions-item>
        <el-descriptions-item label="错误信息" :span="2" v-if="selectedTask.error_message">
          <el-alert :title="selectedTask.error_message" type="error" :closable="false" />
        </el-descriptions-item>
      </el-descriptions>
    </el-dialog>

    <!-- 报告详情对话框 -->
    <el-dialog v-model="reportDetailVisible" title="报告详情" width="900px">
      <div v-if="selectedReport" class="report-detail">
        <el-descriptions :column="2" border>
          <el-descriptions-item label="报告名称">{{ selectedReport.report_name }}</el-descriptions-item>
          <el-descriptions-item label="报告类型">{{ getReportTypeChinese(selectedReport.report_type) }}</el-descriptions-item>
          <el-descriptions-item label="开始日期">{{ selectedReport.report_period_start }}</el-descriptions-item>
          <el-descriptions-item label="结束日期">{{ selectedReport.report_period_end }}</el-descriptions-item>
          <el-descriptions-item label="生成者">{{ selectedReport.generator_name }}</el-descriptions-item>
          <el-descriptions-item label="生成时间">{{ selectedReport.created_at }}</el-descriptions-item>
        </el-descriptions>

        <el-divider content-position="left">分析结果</el-divider>
        
        <el-tabs type="border-card">
          <el-tab-pane label="维修分析">
            <pre class="json-display">{{ formatJsonWithChinese(selectedReport.report_data.repair_analysis) }}</pre>
          </el-tab-pane>
          <el-tab-pane label="设备分析">
            <pre class="json-display">{{ formatJsonWithChinese(selectedReport.report_data.equipment_analysis) }}</pre>
          </el-tab-pane>
          <el-tab-pane label="库存分析">
            <pre class="json-display">{{ formatJsonWithChinese(selectedReport.report_data.inventory_analysis) }}</pre>
          </el-tab-pane>
        </el-tabs>
      </div>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted, computed } from 'vue'
import { ElMessage } from 'element-plus'
import {
  getSparkTasks,
  runSparkETL,
  generateSparkReport,
  getSparkReports,
  getSparkReportDetail,
  exportSparkReport,
  getETLResults
} from '@/api/admin'

// 中文映射字典
const metricNameMap = {
  'total_requests': '总工单数',
  'avg_completion_hours': '平均完成时长(小时)',
  'requests_by_category': '工单按类别',
  'requests_by_status': '工单按状态',
  'completion_rate': '完成率',
  'pending_count': '待处理数',
  'completed_count': '已完成数',
  'total_equipment': '设备总数',
  'equipment_by_category': '设备按类别',
  'equipment_by_status': '设备按状态',
  'equipment_utilization_rate': '设备利用率',
  'total_stock_in': '总入库数',
  'total_stock_out': '总出库数',
  'stock_balance': '库存余额',
  'inventory_turnover_rate': '库存周转率'
}

const categoryMap = {
  'repair': '维修数据',
  'equipment': '设备数据',
  'inventory': '库存数据'
}

const statusMap = {
  'pending': '待处理',
  'in_progress': '进行中',
  'completed': '已完成',
  'cancelled': '已取消',
  'assigned': '已分配'
}

const equipmentStatusMap = {
  'normal': '正常',
  'maintenance': '维修中',
  'fault': '故障',
  'retired': '已报废'
}

const taskTypeMap = {
  'etl': 'ETL任务',
  'analysis': '分析任务',
  'report': '报告任务'
}

const reportTypeMap = {
  'daily': '日报',
  'weekly': '周报',
  'monthly': '月报',
  'custom': '自定义报告'
}

// 转换函数
const getMetricNameChinese = (name) => metricNameMap[name] || name
const getCategoryChinese = (cat) => categoryMap[cat] || cat
const getStatusChinese = (status) => statusMap[status] || status
const getEquipmentStatusChinese = (status) => equipmentStatusMap[status] || status
const getTaskTypeChinese = (type) => taskTypeMap[type] || type
const getReportTypeChinese = (type) => reportTypeMap[type] || type

const activeTab = ref('etl')
const loading = ref(false)
const reportLoading = ref(false)
const resultLoading = ref(false)
const etlRunning = ref(false)
const reportGenerating = ref(false)

const stats = reactive({
  totalTasks: 0,
  completedTasks: 0,
  totalReports: 0,
  totalRecords: 0
})

const tasks = ref([])
const pagination = reactive({
  page: 1,
  per_page: 20,
  total: 0
})

const reports = ref([])
const reportPagination = reactive({
  page: 1,
  per_page: 20,
  total: 0
})

const etlResults = ref([])
const resultPagination = reactive({
  page: 1,
  per_page: 50,
  total: 0
})

const resultFilter = reactive({
  category: ''
})

const etlDialogVisible = ref(false)
const etlForm = reactive({
  start_date: '',
  end_date: ''
})

const reportDialogVisible = ref(false)
const reportForm = reactive({
  report_name: '',
  report_type: 'custom',
  start_date: '',
  end_date: ''
})

const taskDetailVisible = ref(false)
const selectedTask = ref(null)

const reportDetailVisible = ref(false)
const selectedReport = ref(null)

onMounted(() => {
  loadStats()
  loadTasks()
  loadReports()
  loadETLResults()  // 自动加载ETL结果数据
})

const loadStats = async () => {
  try {
    const [taskRes, reportRes] = await Promise.all([
      getSparkTasks({ page: 1, per_page: 1 }),
      getSparkReports({ page: 1, per_page: 1 })
    ])
    
    if (taskRes.code === 200) {
      stats.totalTasks = taskRes.data.total
      const completedRes = await getSparkTasks({ page: 1, per_page: 1, status: 'completed' })
      if (completedRes.code === 200) {
        stats.completedTasks = completedRes.data.total
      }
    }
    
    if (reportRes.code === 200) {
      stats.totalReports = reportRes.data.total
    }
  } catch (error) {
    console.error('Failed to load stats:', error)
  }
}

const loadTasks = async () => {
  loading.value = true
  try {
    const res = await getSparkTasks({
      page: pagination.page,
      per_page: pagination.per_page
    })
    
    if (res.code === 200) {
      tasks.value = res.data.tasks
      pagination.total = res.data.total
    } else {
      ElMessage.error(res.message || '加载任务失败')
    }
  } catch (error) {
    ElMessage.error('加载任务失败')
  } finally {
    loading.value = false
  }
}

const loadReports = async () => {
  reportLoading.value = true
  try {
    const res = await getSparkReports({
      page: reportPagination.page,
      per_page: reportPagination.per_page
    })
    
    if (res.code === 200) {
      reports.value = res.data.reports
      reportPagination.total = res.data.total
    } else {
      ElMessage.error(res.message || '加载报告失败')
    }
  } catch (error) {
    ElMessage.error('加载报告失败')
  } finally {
    reportLoading.value = false
  }
}

const loadETLResults = async () => {
  resultLoading.value = true
  try {
    const params = {
      page: resultPagination.page,
      per_page: resultPagination.per_page
    }
    
    if (resultFilter.category) {
      params.metric_category = resultFilter.category
    }
    
    const res = await getETLResults(params)
    
    if (res.code === 200) {
      etlResults.value = res.data.results
      resultPagination.total = res.data.total
    } else {
      ElMessage.error(res.message || '加载ETL结果失败')
    }
  } catch (error) {
    ElMessage.error('加载ETL结果失败')
  } finally {
    resultLoading.value = false
  }
}

const showRunETLDialog = () => {
  const today = new Date()
  const lastMonth = new Date()
  lastMonth.setMonth(lastMonth.getMonth() - 1)
  
  etlForm.start_date = lastMonth.toISOString().split('T')[0]
  etlForm.end_date = today.toISOString().split('T')[0]
  etlDialogVisible.value = true
}

const confirmRunETL = async () => {
  if (!etlForm.start_date || !etlForm.end_date) {
    ElMessage.warning('请选择日期范围')
    return
  }
  
  etlRunning.value = true
  try {
    const res = await runSparkETL(etlForm)
    
    if (res.code === 200) {
      ElMessage.success('ETL任务执行成功')
      etlDialogVisible.value = false
      loadTasks()
      loadStats()
    } else {
      ElMessage.error(res.message || 'ETL任务执行失败')
    }
  } catch (error) {
    ElMessage.error('ETL任务执行失败')
  } finally {
    etlRunning.value = false
  }
}

const showGenerateReportDialog = () => {
  const today = new Date()
  const lastMonth = new Date()
  lastMonth.setMonth(lastMonth.getMonth() - 1)
  
  reportForm.report_name = `分析报告_${today.toISOString().split('T')[0].replace(/-/g, '')}`
  reportForm.start_date = lastMonth.toISOString().split('T')[0]
  reportForm.end_date = today.toISOString().split('T')[0]
  reportDialogVisible.value = true
}

const confirmGenerateReport = async () => {
  if (!reportForm.start_date || !reportForm.end_date) {
    ElMessage.warning('请选择日期范围')
    return
  }
  
  reportGenerating.value = true
  try {
    const res = await generateSparkReport(reportForm)
    
    if (res.code === 200) {
      ElMessage.success('报告生成成功')
      reportDialogVisible.value = false
      loadReports()
      loadStats()
    } else {
      ElMessage.error(res.message || '报告生成失败')
    }
  } catch (error) {
    ElMessage.error('报告生成失败')
  } finally {
    reportGenerating.value = false
  }
}

const viewTaskDetail = (task) => {
  selectedTask.value = task
  taskDetailVisible.value = true
}

const viewReportDetail = async (report) => {
  try {
    const res = await getSparkReportDetail(report.id)
    
    if (res.code === 200) {
      selectedReport.value = res.data
      reportDetailVisible.value = true
    } else {
      ElMessage.error(res.message || '加载报告详情失败')
    }
  } catch (error) {
    ElMessage.error('加载报告详情失败')
  }
}

const exportReport = async (report) => {
  try {
    const response = await exportSparkReport(report.id)
    
    // 创建下载链接 - response已经是blob对象
    const url = window.URL.createObjectURL(new Blob([response.data]))
    const link = document.createElement('a')
    link.href = url
    
    // 生成文件名
    const filename = `spark_report_${report.id}_${report.report_period_start}.xlsx`
    link.setAttribute('download', filename)
    
    document.body.appendChild(link)
    link.click()
    document.body.removeChild(link)
    window.URL.revokeObjectURL(url)
    
    ElMessage.success('报告导出成功')
  } catch (error) {
    console.error('Export error:', error)
    ElMessage.error('报告导出失败: ' + (error.response?.data?.message || error.message))
  }
}

const handleTabChange = (tab) => {
  if (tab === 'etl') {
    loadTasks()
  } else if (tab === 'reports') {
    loadReports()
  } else if (tab === 'results') {
    loadETLResults()  // 切换到ETL结果Tab时刷新数据
  }
}

const refreshTasks = () => {
  pagination.page = 1
  loadTasks()
}

const refreshReports = () => {
  reportPagination.page = 1
  loadReports()
}

const handlePageChange = (page) => {
  pagination.page = page
  loadTasks()
}

const handleReportPageChange = (page) => {
  reportPagination.page = page
  loadReports()
}

const handleResultPageChange = (page) => {
  resultPagination.page = page
  loadETLResults()
}

const getTypeColor = (type) => {
  const colors = {
    etl: 'primary',
    analysis: 'success',
    report: 'warning'
  }
  return colors[type] || ''
}

const getStatusColor = (status) => {
  const colors = {
    pending: 'info',
    running: 'warning',
    completed: 'success',
    failed: 'danger'
  }
  return colors[status] || ''
}

const getStatusText = (status) => {
  const texts = {
    pending: '等待中',
    running: '运行中',
    completed: '已完成',
    failed: '失败'
  }
  return texts[status] || status
}

const getCategoryColor = (category) => {
  const colors = {
    repair: 'primary',
    equipment: 'success',
    inventory: 'warning',
    user: 'info'
  }
  return colors[category] || ''
}

// 格式化JSON为中文
const formatJsonWithChinese = (data) => {
  if (!data) return ''
  
  const formatValue = (obj) => {
    if (typeof obj !== 'object' || obj === null) return obj
    
    const result = {}
    for (const [key, value] of Object.entries(obj)) {
      // 转换指标名称
      let newKey = getMetricNameChinese(key)
      
      // 如果是对象，递归处理
      if (typeof value === 'object' && value !== null) {
        result[newKey] = formatValue(value)
      } else {
        // 如果是状态值，转换
        if (key === 'requests_by_status' && typeof value === 'object') {
          const statusObj = {}
          for (const [status, count] of Object.entries(value)) {
            statusObj[getStatusChinese(status)] = count
          }
          result[newKey] = statusObj
        } else if (key === 'equipment_by_status' && typeof value === 'object') {
          const statusObj = {}
          for (const [status, count] of Object.entries(value)) {
            statusObj[getEquipmentStatusChinese(status)] = count
          }
          result[newKey] = statusObj
        } else {
          result[newKey] = value
        }
      }
    }
    return result
  }
  
  return JSON.stringify(formatValue(data), null, 2)
}
</script>

<style scoped>
.spark-analysis {
  padding: 20px;
}

.header-card {
  margin-bottom: 20px;
}

.page-header h2 {
  margin: 0 0 10px 0;
  color: #303133;
  font-size: 24px;
}

.description {
  margin: 0;
  color: #909399;
  font-size: 14px;
}

.stats-row {
  margin-bottom: 20px;
}

.stat-card {
  height: 120px;
}

.stat-content {
  display: flex;
  align-items: center;
  height: 100%;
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
  margin-right: 15px;
}

.task-icon {
  background-color: #409EFF;
}

.success-icon {
  background-color: #67C23A;
}

.report-icon {
  background-color: #E6A23C;
}

.data-icon {
  background-color: #909399;
}

.stat-info {
  flex: 1;
}

.stat-value {
  font-size: 28px;
  font-weight: bold;
  color: #303133;
  margin-bottom: 5px;
}

.stat-label {
  font-size: 14px;
  color: #909399;
}

.toolbar {
  margin-bottom: 20px;
  display: flex;
  gap: 10px;
}

.json-display {
  background-color: #f5f7fa;
  padding: 15px;
  border-radius: 4px;
  overflow-x: auto;
  font-size: 13px;
  line-height: 1.6;
  max-height: 400px;
  overflow-y: auto;
}

.report-detail {
  max-height: 600px;
  overflow-y: auto;
}
</style>
