<template>
  <div class="notifications-page">
    <el-card>
      <template #header>
        <div class="card-header">
          <h2>通知中心</h2>
          <el-button type="primary" @click="handleMarkAllRead" :disabled="unreadCount === 0">
            全部标记为已读
          </el-button>
        </div>
      </template>

      <!-- 统计信息 -->
      <el-alert
        v-if="unreadCount > 0"
        :title="`您有 ${unreadCount} 条未读消息`"
        type="warning"
        :closable="false"
        show-icon
        style="margin-bottom: 20px"
      />

      <!-- 通知列表 -->
      <el-table
        v-loading="loading"
        :data="notifications"
        stripe
        style="width: 100%"
        @row-click="handleRowClick"
      >
        <el-table-column width="50">
          <template #default="{ row }">
            <el-badge v-if="!row.is_read" is-dot />
          </template>
        </el-table-column>

        <el-table-column label="类型" width="100">
          <template #default="{ row }">
            <el-tag :type="getNotificationType(row.type)" size="small">
              {{ getTypeText(row.type) }}
            </el-tag>
          </template>
        </el-table-column>

        <el-table-column prop="title" label="标题" min-width="200" show-overflow-tooltip />
        
        <el-table-column prop="content" label="内容" min-width="300" show-overflow-tooltip />

        <el-table-column prop="created_at" label="时间" width="180">
          <template #default="{ row }">
            {{ formatDate(row.created_at) }}
          </template>
        </el-table-column>

        <el-table-column label="操作" width="120" fixed="right">
          <template #default="{ row }">
            <el-button
              v-if="!row.is_read"
              link
              type="primary"
              size="small"
              @click.stop="handleMarkRead(row.id)"
            >
              标记已读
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
import { ElMessage } from 'element-plus'
import { getNotifications, getUnreadCount, markAsRead, markAllAsRead as apiMarkAllAsRead } from '@/api/notification'
import dayjs from 'dayjs'

const loading = ref(false)
const notifications = ref([])
const total = ref(0)
const currentPage = ref(1)
const pageSize = ref(10)
const unreadCount = ref(0)

// 加载通知列表
const loadNotifications = async () => {
  loading.value = true
  
  try {
    const res = await getNotifications({
      page: currentPage.value,
      page_size: pageSize.value
    })
    
    notifications.value = res.data
    total.value = res.total || 0
    
  } catch (error) {
    console.error('Failed to load notifications:', error)
    ElMessage.error('加载失败')
  } finally {
    loading.value = false
  }
}

// 加载未读数
const loadUnreadCount = async () => {
  try {
    const res = await getUnreadCount()
    unreadCount.value = res.data.count
  } catch (error) {
    console.error('Failed to load unread count:', error)
  }
}

// 分页处理
const handlePageChange = (page) => {
  currentPage.value = page
  loadNotifications()
}

const handleSizeChange = (size) => {
  pageSize.value = size
  currentPage.value = 1
  loadNotifications()
}

// 标记单条为已读
const handleMarkRead = async (id) => {
  try {
    await markAsRead(id)
    ElMessage.success('已标记为已读')
    loadNotifications()
    loadUnreadCount()
  } catch (error) {
    console.error('Mark read failed:', error)
    ElMessage.error('操作失败')
  }
}

// 全部标记为已读
const handleMarkAllRead = async () => {
  try {
    await apiMarkAllAsRead()
    ElMessage.success('已全部标记为已读')
    loadNotifications()
    loadUnreadCount()
  } catch (error) {
    console.error('Mark all read failed:', error)
    ElMessage.error('操作失败')
  }
}

// 行点击事件
const handleRowClick = (row) => {
  if (!row.is_read) {
    handleMarkRead(row.id)
  }
}

// 格式化日期
const formatDate = (dateStr) => {
  return dayjs(dateStr).format('YYYY-MM-DD HH:mm:ss')
}

// 获取类型文本
const getTypeText = (type) => {
  const map = {
    system: '系统通知',
    work_order: '工单通知'
  }
  return map[type] || type
}

// 获取类型标签颜色
const getNotificationType = (type) => {
  const map = {
    system: 'info',
    work_order: 'warning'
  }
  return map[type] || ''
}

onMounted(() => {
  loadNotifications()
  loadUnreadCount()
})
</script>

<style scoped>
.notifications-page {
  padding: 20px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.pagination-container {
  margin-top: 20px;
  display: flex;
  justify-content: flex-end;
}

:deep(.el-table__row) {
  cursor: pointer;
}

:deep(.el-table__row:hover) {
  background-color: #f5f7fa;
}
</style>
