<template>
  <div class="request-detail" v-loading="loading">
    <el-card v-if="request">
      <template #header>
        <div class="card-header">
          <span>工单详情 - {{ request.request_number }}</span>
          <el-button @click="$router.back()">返回</el-button>
        </div>
      </template>

      <!-- Basic Info -->
      <el-descriptions :column="2" border>
        <el-descriptions-item label="工单号">{{ request.request_number }}</el-descriptions-item>
        <el-descriptions-item label="标题">{{ request.title }}</el-descriptions-item>
        <el-descriptions-item label="类别">{{ request.category_name }}</el-descriptions-item>
        <el-descriptions-item label="紧急程度">
          <el-tag :type="getUrgencyType(request.urgency)">
            {{ getUrgencyText(request.urgency) }}
          </el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="状态">
          <el-tag :type="getStatusType(request.status)">
            {{ getStatusText(request.status) }}
          </el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="位置">{{ request.location || '-' }}</el-descriptions-item>
        <el-descriptions-item label="报修人">{{ request.student_name }}</el-descriptions-item>
        <el-descriptions-item label="联系电话">{{ request.student_phone || '-' }}</el-descriptions-item>
        <el-descriptions-item label="维修工人">
          {{ request.worker_name || '未分配' }}
        </el-descriptions-item>
        <el-descriptions-item label="创建时间">
          {{ formatDate(request.created_at) }}
        </el-descriptions-item>
        <el-descriptions-item label="更新时间">
          {{ formatDate(request.updated_at) }}
        </el-descriptions-item>
      </el-descriptions>

      <!-- Description -->
      <el-divider content-position="left">问题描述</el-divider>
      <div class="description-content">
        {{ request.description || '无' }}
      </div>

      <!-- Images -->
      <el-divider content-position="left" v-if="request.images && request.images.length > 0">
        图片
      </el-divider>
      <div v-if="request.images && request.images.length > 0" class="image-gallery">
        <el-image
          v-for="(img, index) in request.images"
          :key="index"
          :src="img"
          :preview-src-list="request.images"
          fit="cover"
          style="width: 150px; height: 150px; margin-right: 10px; cursor: pointer;"
        />
      </div>

      <!-- Work Order Info -->
      <el-divider content-position="left" v-if="request.work_order">工单信息</el-divider>
      <el-descriptions v-if="request.work_order" :column="2" border>
        <el-descriptions-item label="工单ID">{{ request.work_order.id }}</el-descriptions-item>
        <el-descriptions-item label="开始时间">
          {{ formatDate(request.work_order.started_at) || '-' }}
        </el-descriptions-item>
        <el-descriptions-item label="完成时间">
          {{ formatDate(request.work_order.completed_at) || '-' }}
        </el-descriptions-item>
        <el-descriptions-item label="维修费用">
          ¥{{ request.work_order.cost || '0.00' }}
        </el-descriptions-item>
      </el-descriptions>

      <!-- Evaluation -->
      <el-divider content-position="left" v-if="request.evaluation">评价信息</el-divider>
      <el-descriptions v-if="request.evaluation" :column="2" border>
        <el-descriptions-item label="评分">
          <el-rate v-model="request.evaluation.rating" disabled />
        </el-descriptions-item>
        <el-descriptions-item label="评价时间">
          {{ formatDate(request.evaluation.created_at) }}
        </el-descriptions-item>
        <el-descriptions-item label="评价内容" :span="2">
          {{ request.evaluation.comment || '无' }}
        </el-descriptions-item>
      </el-descriptions>
    </el-card>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { getRequestDetail } from '@/api/admin'
import dayjs from 'dayjs'

const route = useRoute()
const loading = ref(false)
const request = ref(null)

const loadDetail = async () => {
  loading.value = true
  try {
    const res = await getRequestDetail(route.params.id)
    request.value = res.data
  } catch (error) {
    console.error('Failed to load request detail:', error)
  } finally {
    loading.value = false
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
  loadDetail()
})
</script>

<style scoped>
.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.description-content {
  padding: 15px;
  background-color: #f5f7fa;
  border-radius: 4px;
  line-height: 1.6;
  white-space: pre-wrap;
}

.image-gallery {
  display: flex;
  flex-wrap: wrap;
  padding: 10px 0;
}
</style>
