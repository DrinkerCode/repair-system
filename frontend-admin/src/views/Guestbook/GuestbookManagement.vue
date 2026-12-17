<template>
  <div class="guestbook-management">
    <!-- 筛选区域 -->
    <el-card class="filter-card" shadow="never">
      <el-form :inline="true" :model="filterForm">
        <el-form-item label="用户搜索">
          <el-input
            v-model="filterForm.keyword"
            placeholder="用户名或ID"
            clearable
            style="width: 200px"
          />
        </el-form-item>
        <el-form-item label="关键词">
          <el-input
            v-model="filterForm.contentKeyword"
            placeholder="留言内容"
            clearable
            style="width: 200px"
          />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="handleSearch">
            <el-icon><Search /></el-icon>
            搜索
          </el-button>
          <el-button @click="handleReset">重置</el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <!-- 留言列表表格 -->
    <el-card class="table-card" shadow="never">
      <el-table
        :data="messages"
        v-loading="loading"
        stripe
        style="width: 100%"
      >
        <el-table-column prop="id" label="ID" width="80" />
        
        <el-table-column label="留言者" width="180">
          <template #default="{ row }">
            <div class="user-cell">
              <el-avatar :size="32" :src="row.author?.avatar || defaultAvatar" />
              <div>
                <div>{{ row.author?.username || '未知' }}</div>
                <div style="font-size: 12px; color: #909399;">{{ getRoleText(row.author?.role) }}</div>
              </div>
            </div>
          </template>
        </el-table-column>
        
        <el-table-column label="留言内容" min-width="250">
          <template #default="{ row }">
            <el-tooltip :content="row.content" placement="top">
              <span class="content-preview">{{ truncateContent(row.content) }}</span>
            </el-tooltip>
          </template>
        </el-table-column>
        
        <el-table-column label="管理员回复" min-width="200">
          <template #default="{ row }">
            <span v-if="row.reply_content" class="reply-text">{{ truncateContent(row.reply_content) }}</span>
            <span v-else class="no-reply">待回复</span>
          </template>
        </el-table-column>
        
        <el-table-column label="已读状态" width="100" align="center">
          <template #default="{ row }">
            <el-tag :type="row.is_read ? 'success' : 'info'">
              {{ row.is_read ? '已读' : '未读' }}
            </el-tag>
          </template>
        </el-table-column>
        
        <el-table-column label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="row.is_hidden ? 'danger' : 'success'">
              {{ row.is_hidden ? '已隐藏' : '正常' }}
            </el-tag>
          </template>
        </el-table-column>
        
        <el-table-column label="时间" width="160">
          <template #default="{ row }">
            {{ formatTime(row.created_at) }}
          </template>
        </el-table-column>
        
        <el-table-column label="操作" width="200" fixed="right">
          <template #default="{ row }">
            <div style="display: flex; gap: 6px;">
              <el-button size="small" type="primary" @click="viewDetail(row)">
                详情
              </el-button>
              <el-button size="small" type="success" @click="showReplyDialog(row)">
                回复
              </el-button>
              <el-button size="small" type="danger" @click="handleDelete(row)">
                删除
              </el-button>
            </div>
          </template>
        </el-table-column>
      </el-table>

      <!-- 分页 -->
      <div class="pagination-container">
        <el-pagination
          v-model:current-page="currentPage"
          :page-size="pageSize"
          :total="total"
          layout="total, prev, pager, next, jumper"
          @current-change="loadMessages"
        />
      </div>
    </el-card>

    <!-- 详情对话框 -->
    <el-dialog
      v-model="detailDialogVisible"
      title="留言详情"
      width="700px"
    >
      <div v-if="currentMessage" class="detail-content">
        <el-descriptions :column="2" border>
          <el-descriptions-item label="ID">{{ currentMessage.id }}</el-descriptions-item>
          <el-descriptions-item label="已读状态">
            <el-tag :type="currentMessage.is_read ? 'success' : 'info'">
              {{ currentMessage.is_read ? '已读' : '未读' }}
            </el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="留言者">
            {{ currentMessage.author?.username }}
          </el-descriptions-item>
          <el-descriptions-item label="角色">
            {{ getRoleText(currentMessage.author?.role) }}
          </el-descriptions-item>
          <el-descriptions-item label="创建时间" :span="2">
            {{ formatFullTime(currentMessage.created_at) }}
          </el-descriptions-item>
          <el-descriptions-item label="留言内容" :span="2">
            <div class="message-text">{{ currentMessage.content }}</div>
          </el-descriptions-item>
        </el-descriptions>

        <!-- 图片附件 -->
        <div v-if="currentMessage.images && currentMessage.images.length > 0" class="images-section">
          <h4>图片附件</h4>
          <div class="image-grid">
            <el-image
              v-for="(img, index) in currentMessage.images"
              :key="index"
              :src="getImageUrl(img)"
              :preview-src-list="currentMessage.images.map(i => getImageUrl(i))"
              :initial-index="index"
              fit="cover"
              class="detail-image"
            />
          </div>
        </div>

        <!-- 管理员回复 -->
        <div class="reply-section">
          <h4>管理员回复</h4>
          <div v-if="currentMessage.reply_content" class="admin-reply">
            <p class="reply-text">{{ currentMessage.reply_content }}</p>
            <p class="reply-time" v-if="currentMessage.reply_at">
              回复时间：{{ formatFullTime(currentMessage.reply_at) }}
            </p>
          </div>
          <el-empty v-else description="暂无回复" :image-size="80" />
        </div>
      </div>
    </el-dialog>

    <!-- 回复对话框 -->
    <el-dialog
      v-model="replyDialogVisible"
      title="回复留言"
      width="600px"
    >
      <el-form :model="replyForm" label-width="80px">
        <el-form-item label="留言内容">
          <div class="original-message">{{ currentMessage?.content }}</div>
        </el-form-item>
        <el-form-item label="回复内容">
          <el-input
            v-model="replyForm.reply_content"
            type="textarea"
            :rows="6"
            placeholder="请输入回复内容..."
            maxlength="1000"
            show-word-limit
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="replyDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="submitReply" :loading="replyLoading">
          发送回复
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Search } from '@element-plus/icons-vue'
import request from '@/api/request'
import dayjs from 'dayjs'
import relativeTime from 'dayjs/plugin/relativeTime'
import 'dayjs/locale/zh-cn'

dayjs.extend(relativeTime)
dayjs.locale('zh-cn')

// 数据
const loading = ref(false)
const messages = ref([])
const currentPage = ref(1)
const pageSize = ref(20)
const total = ref(0)

const filterForm = reactive({
  keyword: '',
  contentKeyword: ''
})

const detailDialogVisible = ref(false)
const replyDialogVisible = ref(false)
const currentMessage = ref(null)
const replyForm = reactive({
  reply_content: ''
})
const replyLoading = ref(false)

const defaultAvatar = 'https://cube.elemecdn.com/0/88/03b4d3dbbde6c4e7c0c2a2f8f7c8dpng.png'

// 加载留言列表
const loadMessages = async () => {
  loading.value = true
  try {
    const params = {
      page: currentPage.value,
      page_size: pageSize.value
    }
    
    if (filterForm.keyword) {
      params.keyword = filterForm.keyword
    }
    if (filterForm.contentKeyword) {
      params.keyword = filterForm.contentKeyword
    }

    const response = await request.get('/admin/guestbook', { params })

    if (response.code === 200) {
      messages.value = response.data.messages
      total.value = response.data.total
    }
  } catch (error) {
    console.error('Failed to load messages:', error)
    ElMessage.error('加载留言列表失败')
  } finally {
    loading.value = false
  }
}

// 搜索
const handleSearch = () => {
  currentPage.value = 1
  loadMessages()
}

// 重置
const handleReset = () => {
  filterForm.keyword = ''
  filterForm.contentKeyword = ''
  currentPage.value = 1
  loadMessages()
}

// 查看详情
const viewDetail = (row) => {
  currentMessage.value = row
  detailDialogVisible.value = true
}

// 显示回复对话框
const showReplyDialog = (row) => {
  currentMessage.value = row
  replyForm.reply_content = row.reply_content || ''
  replyDialogVisible.value = true
}

// 提交回复
const submitReply = async () => {
  if (!replyForm.reply_content.trim()) {
    ElMessage.warning('回复内容不能为空')
    return
  }
  
  replyLoading.value = true
  try {
    const response = await request.put(`/admin/guestbook/messages/${currentMessage.value.id}`, {
      reply_content: replyForm.reply_content.trim()
    })

    if (response.code === 200) {
      ElMessage.success('回复成功')
      replyDialogVisible.value = false
      loadMessages()
    }
  } catch (error) {
    console.error('Failed to reply:', error)
    ElMessage.error('回复失败')
  } finally {
    replyLoading.value = false
  }
}

// 删除留言
const handleDelete = async (row) => {
  try {
    await ElMessageBox.confirm('确定要删除这条留言吗？此操作不可恢复！', '警告', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning'
    })

    const response = await request.delete(`/admin/guestbook/messages/${row.id}`)
    
    if (response.code === 200) {
      ElMessage.success('删除成功')
      loadMessages()
    }
  } catch (error) {
    if (error !== 'cancel') {
      console.error('Failed to delete message:', error)
      ElMessage.error('删除失败')
    }
  }
}

// 截断内容
const truncateContent = (content, maxLength = 50) => {
  if (!content) return ''
  return content.length > maxLength ? content.substring(0, maxLength) + '...' : content
}

// 获取角色文本
const getRoleText = (role) => {
  const roleMap = {
    'student': '学生',
    'worker': '工人',
    'admin': '管理员'
  }
  return roleMap[role] || '未知'
}

// 格式化时间（相对时间）
const formatTime = (time) => {
  return dayjs(time).fromNow()
}

// 格式化完整时间
const formatFullTime = (time) => {
  return dayjs(time).format('YYYY-MM-DD HH:mm:ss')
}

// 获取图片URL
const getImageUrl = (filename) => {
  return `http://localhost:5000/uploads/guestbook_images/${filename}`
}

onMounted(() => {
  loadMessages()
})
</script>

<style scoped>
.guestbook-management {
  padding: 20px;
}

.filter-card {
  margin-bottom: 16px;
}

.table-card {
  margin-bottom: 16px;
}

.user-cell {
  display: flex;
  align-items: center;
  gap: 8px;
}

.content-preview {
  color: #606266;
}

.pagination-container {
  display: flex;
  justify-content: center;
  margin-top: 20px;
}

.detail-content {
  max-height: 600px;
  overflow-y: auto;
}

.message-text {
  white-space: pre-wrap;
  line-height: 1.6;
}

.images-section {
  margin-top: 20px;
}

.images-section h4 {
  margin-bottom: 12px;
  color: #303133;
}

.image-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(120px, 1fr));
  gap: 8px;
}

.detail-image {
  width: 120px;
  height: 120px;
  border-radius: 4px;
  cursor: pointer;
}

.reply-section {
  margin-top: 20px;
}

.reply-section h4 {
  margin-bottom: 12px;
  color: #303133;
}

.admin-reply {
  padding: 16px;
  background-color: #f5f7fa;
  border-radius: 4px;
}

.reply-text {
  line-height: 1.6;
  color: #606266;
  margin: 0;
}

.reply-time {
  margin-top: 8px;
  font-size: 12px;
  color: #909399;
}

.original-message {
  padding: 12px;
  background-color: #f5f7fa;
  border-radius: 4px;
  line-height: 1.6;
  color: #606266;
}

.no-reply {
  color: #909399;
  font-style: italic;
}
</style>
