<template>
  <div class="announcements-page" v-loading="loading">
    <el-card>
      <template #header>
        <div class="card-header">
          <h2>公告信息</h2>
        </div>
      </template>

      <el-empty v-if="!loading && announcements.length === 0" description="暂无公告" />

      <div v-else class="announcement-list">
        <el-card 
          v-for="announcement in announcements" 
          :key="announcement.id" 
          class="announcement-item"
          shadow="hover"
        >
          <div class="announcement-header">
            <h3 class="announcement-title">{{ announcement.title }}</h3>
            <el-tag v-if="isExpiringSoon(announcement.expire_time)" type="warning" size="small">
              即将过期
            </el-tag>
          </div>
          
          <div class="announcement-meta">
            <el-icon><Calendar /></el-icon>
            <span>发布时间: {{ formatDate(announcement.publish_time) }}</span>
            <span v-if="announcement.expire_time" class="expire-time">
              <el-icon><Clock /></el-icon>
              过期时间: {{ formatDate(announcement.expire_time) }}
            </span>
          </div>

          <div class="announcement-content">
            {{ announcement.content }}
          </div>
        </el-card>
      </div>

      <el-pagination
        v-if="pagination.total > 0"
        v-model:current-page="pagination.page"
        v-model:page-size="pagination.page_size"
        :total="pagination.total"
        layout="total, prev, pager, next"
        @current-change="loadAnnouncements"
        style="margin-top: 20px; justify-content: flex-end;"
      />
    </el-card>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { getAnnouncements } from '@/api/repair'
import { Calendar, Clock } from '@element-plus/icons-vue'
import dayjs from 'dayjs'
import { ElMessage } from 'element-plus'

const loading = ref(false)
const announcements = ref([])

const pagination = reactive({
  page: 1,
  page_size: 1,
  total: 0
})

const loadAnnouncements = async () => {
  loading.value = true
  try {
    const res = await getAnnouncements({
      page: pagination.page,
      page_size: pagination.page_size
    })
    if (res.code === 200) {
      announcements.value = res.data.announcements || []
      pagination.total = res.data.total || 0
    }
  } catch (error) {
    ElMessage.error('加载公告失败')
    console.error('Failed to load announcements:', error)
  } finally {
    loading.value = false
  }
}

const formatDate = (date) => {
  return date ? dayjs(date).format('YYYY-MM-DD HH:mm') : '-'
}

const isExpiringSoon = (expireTime) => {
  if (!expireTime) return false
  const expireDate = dayjs(expireTime)
  const now = dayjs()
  const diffDays = expireDate.diff(now, 'day')
  return diffDays <= 7 && diffDays >= 0
}

onMounted(() => {
  loadAnnouncements()
})
</script>

<style scoped>
.announcements-page {
  max-width: 1200px;
  margin: 0 auto;
}

.card-header h2 {
  margin: 0;
  font-size: 20px;
  color: #262626;
}

.announcement-list {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.announcement-item {
  transition: all 0.3s;
}

.announcement-item:hover {
  transform: translateY(-2px);
}

.announcement-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12px;
}

.announcement-title {
  margin: 0;
  font-size: 18px;
  color: #262626;
  font-weight: 600;
}

.announcement-meta {
  display: flex;
  align-items: center;
  gap: 16px;
  margin-bottom: 16px;
  color: #8c8c8c;
  font-size: 14px;
}

.announcement-meta .el-icon {
  margin-right: 4px;
}

.expire-time {
  color: #ff9800;
}

.announcement-content {
  line-height: 1.8;
  color: #595959;
  font-size: 15px;
  white-space: pre-wrap;
}
</style>
