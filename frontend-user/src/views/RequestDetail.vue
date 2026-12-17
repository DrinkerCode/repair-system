<template>
  <div class="request-detail-page">
    <el-card v-loading="loading">
      <template #header>
        <div class="card-header">
          <h2>工单详情</h2>
          <el-button @click="$router.back()">返回</el-button>
        </div>
      </template>

      <div v-if="request" class="detail-content">
        <!-- 基本信息 -->
        <el-descriptions title="基本信息" :column="2" border>
          <el-descriptions-item label="工单号">
            {{ request.request_number }}
          </el-descriptions-item>
          <el-descriptions-item label="状态">
            <el-tag :type="getStatusType(request.status)">
              {{ getStatusText(request.status) }}
            </el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="报修标题" :span="2">
            {{ request.title }}
          </el-descriptions-item>
          <el-descriptions-item label="报修类别">
            {{ request.category_name }}
          </el-descriptions-item>
          <el-descriptions-item label="紧急程度">
            <el-tag :type="getUrgencyType(request.urgency_level)">
              {{ getUrgencyText(request.urgency_level) }}
            </el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="报修位置" :span="2">
            {{ request.location }}
          </el-descriptions-item>
          <el-descriptions-item label="创建时间">
            {{ formatDate(request.created_at) }}
          </el-descriptions-item>
          <el-descriptions-item label="更新时间">
            {{ formatDate(request.updated_at) }}
          </el-descriptions-item>
        </el-descriptions>

        <!-- 详细描述 -->
        <el-divider />
        <div class="section">
          <h3>详细描述</h3>
          <p class="description-text">{{ request.description }}</p>
        </div>

        <!-- 图片展示 -->
        <el-divider v-if="request.images && request.images.length > 0" />
        <div v-if="request.images && request.images.length > 0" class="section">
          <h3>现场照片</h3>
          <el-image
            v-for="(img, index) in request.images"
            :key="index"
            :src="getImageUrl(img)"
            :preview-src-list="request.images.map(i => getImageUrl(i))"
            fit="cover"
            class="request-image"
          />
        </div>

        <!-- 处理记录 -->
        <el-divider v-if="request.work_order" />
        <div v-if="request.work_order" class="section">
          <h3>处理记录</h3>
          <el-descriptions :column="2" border>
            <el-descriptions-item label="维修工人">
              {{ request.work_order.worker_name || '未分配' }}
            </el-descriptions-item>
            <el-descriptions-item label="接单时间">
              {{ formatDate(request.work_order.accept_time) }}
            </el-descriptions-item>
            <el-descriptions-item label="开始时间">
              {{ formatDate(request.work_order.start_time) }}
            </el-descriptions-item>
            <el-descriptions-item label="完成时间">
              {{ formatDate(request.work_order.complete_time) }}
            </el-descriptions-item>
            <el-descriptions-item label="工时（小时）">
              {{ request.work_order.work_hours || '-' }}
            </el-descriptions-item>
            <el-descriptions-item label="评分">
              <el-rate
                v-if="request.work_order.rating"
                v-model="request.work_order.rating"
                disabled
                show-score
              />
              <span v-else>-</span>
            </el-descriptions-item>
            <el-descriptions-item label="处理说明" :span="2">
              {{ request.work_order.solution_description || '暂无' }}
            </el-descriptions-item>
          </el-descriptions>

          <!-- 预测信息 -->
          <div v-if="request.duration_prediction && request.duration_prediction.can_predict" class="prediction-info">
            <el-alert
              title="维修时长预测"
              type="info"
              :closable="false"
              show-icon
            >
              <div class="prediction-content">
                <p v-if="request.duration_prediction.predicted_hours">
                  <strong>预测时长：</strong>{{ request.duration_prediction.predicted_hours }} 小时
                </p>
                <p>
                  <strong>历史平均：</strong>{{ request.duration_prediction.average_hours }} 小时
                </p>
                <p>
                  <strong>历史范围：</strong>{{ request.duration_prediction.min_hours }} - {{ request.duration_prediction.max_hours }} 小时
                </p>
                <p>
                  <strong>数据量：</strong>{{ request.duration_prediction.data_count }} 条历史记录
                </p>
                <p v-if="request.duration_prediction.r_squared">
                  <strong>模型准确度 (R²)：</strong>{{ (request.duration_prediction.r_squared * 100).toFixed(2) }}%
                </p>
              </div>
            </el-alert>
          </div>

          <!-- 处理结果图片 -->
          <div v-if="request.work_order.result_images && request.work_order.result_images.length > 0" class="result-images">
            <h4>处理结果照片</h4>
            <el-image
              v-for="(img, index) in request.work_order.result_images"
              :key="index"
              :src="getImageUrl(img)"
              :preview-src-list="request.work_order.result_images.map(i => getImageUrl(i))"
              fit="cover"
              class="request-image"
            />
          </div>
        </div>

        <!-- 操作按钮 -->
        <div v-if="request.status === 'pending'" class="action-buttons">
          <el-button type="danger" @click="handleCancel">取消工单</el-button>
        </div>

        <!-- 评价按钮 -->
        <div v-if="request.status === 'completed' && !request.work_order?.rating" class="action-buttons">
          <el-button type="primary" @click="showRatingDialog = true">评价服务</el-button>
        </div>
      </div>
    </el-card>

    <!-- 评价对话框 -->
    <el-dialog v-model="showRatingDialog" title="评价服务" width="500px">
      <el-form :model="ratingForm" label-width="80px">
        <el-form-item label="评分">
          <el-rate v-model="ratingForm.rating" :max="5" />
        </el-form-item>
        <el-form-item label="评价">
          <el-input
            v-model="ratingForm.comment"
            type="textarea"
            :rows="4"
            placeholder="请输入您的评价和建议"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showRatingDialog = false">取消</el-button>
        <el-button type="primary" @click="submitRating" :loading="submittingRating">
          提交评价
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { getRequestDetail, cancelRequest as apiCancelRequest, rateRequest } from '@/api/repair'
import dayjs from 'dayjs'

const route = useRoute()
const router = useRouter()
const loading = ref(false)
const request = ref(null)
const showRatingDialog = ref(false)
const submittingRating = ref(false)

const ratingForm = ref({
  rating: 5,
  comment: ''
})

// 加载工单详情
const loadDetail = async () => {
  loading.value = true
  
  try {
    const res = await getRequestDetail(route.params.id)
    request.value = res.data
  } catch (error) {
    console.error('Failed to load detail:', error)
    ElMessage.error('加载失败')
  } finally {
    loading.value = false
  }
}

// 取消工单
const handleCancel = async () => {
  try {
    await apiCancelRequest(route.params.id)
    ElMessage.success('工单已取消')
    loadDetail()
  } catch (error) {
    console.error('Cancel failed:', error)
    ElMessage.error('取消失败')
  }
}

// 提交评价
const submitRating = async () => {
  if (!ratingForm.value.rating || ratingForm.value.rating < 1 || ratingForm.value.rating > 5) {
    ElMessage.warning('请选择评分')
    return
  }
  
  submittingRating.value = true
  
  try {
    await rateRequest(route.params.id, {
      rating: ratingForm.value.rating,
      comment: ratingForm.value.comment
    })
    
    ElMessage.success('评价提交成功')
    showRatingDialog.value = false
    loadDetail()
  } catch (error) {
    console.error('Rating failed:', error)
    ElMessage.error(error.response?.data?.message || '评价失败')
  } finally {
    submittingRating.value = false
  }
}

// 格式化日期
const formatDate = (dateStr) => {
  if (!dateStr) return '-'
  return dayjs(dateStr).format('YYYY-MM-DD HH:mm:ss')
}

// 获取图片URL
const getImageUrl = (path) => {
  if (!path) return ''
  if (path.startsWith('http')) return path
  return `http://localhost:5000/uploads/${path}`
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

onMounted(() => {
  loadDetail()
})
</script>

<style scoped>
.request-detail-page {
  padding: 20px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.detail-content {
  max-width: 1000px;
  margin: 0 auto;
}

.section {
  margin: 20px 0;
}

.section h3 {
  margin-bottom: 15px;
  color: #303133;
  font-size: 16px;
}

.description-text {
  line-height: 1.8;
  color: #606266;
  white-space: pre-wrap;
}

.request-image {
  width: 150px;
  height: 150px;
  margin-right: 10px;
  margin-bottom: 10px;
  border-radius: 4px;
  cursor: pointer;
}

.result-images {
  margin-top: 20px;
}

.result-images h4 {
  margin-bottom: 10px;
  color: #606266;
  font-size: 14px;
}

.action-buttons {
  margin-top: 30px;
  text-align: center;
}

.prediction-info {
  margin-top: 20px;
}

.prediction-content p {
  margin: 8px 0;
  line-height: 1.6;
  color: #606266;
}

.prediction-content strong {
  color: #303133;
}
</style>
