<template>
  <div class="guestbook-container">
    <!-- 留言列表 -->
    <el-card class="messages-card" shadow="never">
      <template #header>
        <div class="card-header">
          <span>我的留言</span>
          <el-button type="primary" @click="showNewMessageDialog">
            <el-icon><Plus /></el-icon>
            新建留言
          </el-button>
        </div>
      </template>

      <el-table :data="messages" v-loading="loading" stripe style="width: 100%">
        <el-table-column prop="id" label="ID" width="80" />
        
        <el-table-column label="留言内容" min-width="300">
          <template #default="{ row }">
            <el-tooltip :content="row.content" placement="top">
              <span class="content-preview">{{ truncateContent(row.content) }}</span>
            </el-tooltip>
          </template>
        </el-table-column>
        
        <el-table-column label="图片数" width="80" align="center">
          <template #default="{ row }">
            {{ row.images?.length || 0 }}
          </template>
        </el-table-column>
        
        <el-table-column label="管理员回复" min-width="200">
          <template #default="{ row }">
            <span v-if="row.reply_content" class="reply-text">{{ truncateContent(row.reply_content) }}</span>
            <span v-else class="no-reply">待回复</span>
          </template>
        </el-table-column>
        
        <el-table-column label="回复时间" width="160">
          <template #default="{ row }">
            {{ row.reply_at ? formatTime(row.reply_at) : '-' }}
          </template>
        </el-table-column>
        
        <el-table-column label="创建时间" width="160">
          <template #default="{ row }">
            {{ formatTime(row.created_at) }}
          </template>
        </el-table-column>
        
        <el-table-column label="操作" width="120" fixed="right">
          <template #default="{ row }">
            <el-button size="small" type="primary" @click="viewDetail(row)" link>
              查看
            </el-button>
            <el-button size="small" type="danger" @click="handleDelete(row)" link>
              删除
            </el-button>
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

    <!-- 新建留言对话框 -->
    <el-dialog v-model="newMessageDialogVisible" title="新建留言" width="600px">
      <el-form :model="newMessageForm" label-width="80px">
        <el-form-item label="留言内容">
          <el-input
            v-model="newMessageForm.content"
            type="textarea"
            :rows="6"
            placeholder="请输入留言内容..."
            maxlength="1000"
            show-word-limit
          />
        </el-form-item>
        
        <!-- 图片上传 -->
        <el-form-item label="图片附件">
          <div v-if="uploadImages.length > 0" class="image-preview">
            <div v-for="(img, index) in uploadImages" :key="index" class="preview-item">
              <el-image :src="img.url" fit="cover" class="preview-image" />
              <el-icon class="remove-image" @click="removeImage(index)"><Close /></el-icon>
            </div>
          </div>
          <el-upload
            ref="uploadRef"
            :auto-upload="false"
            :on-change="handleImageSelect"
            :show-file-list="false"
            accept="image/*"
            multiple
            :limit="9"
          >
            <el-button size="small">
              <el-icon><Picture /></el-icon>
              添加图片 ({{ uploadImages.length }}/9)
            </el-button>
          </el-upload>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="newMessageDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="submitNewMessage" :loading="submitLoading">
          提交留言
        </el-button>
      </template>
    </el-dialog>

    <!-- 详情对话框 -->
    <el-dialog v-model="detailDialogVisible" title="留言详情" width="700px">
      <div v-if="currentMessage" class="detail-content">
        <el-descriptions :column="1" border>
          <el-descriptions-item label="留言内容">
            <div class="message-text">{{ currentMessage.content }}</div>
          </el-descriptions-item>
          
          <el-descriptions-item label="图片附件" v-if="currentMessage.images && currentMessage.images.length > 0">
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
          </el-descriptions-item>
          
          <el-descriptions-item label="管理员回复">
            <div v-if="currentMessage.reply_content" class="reply-content">
              {{ currentMessage.reply_content }}
            </div>
            <span v-else class="no-reply">待回复</span>
          </el-descriptions-item>
          
          <el-descriptions-item label="回复时间" v-if="currentMessage.reply_at">
            {{ formatFullTime(currentMessage.reply_at) }}
          </el-descriptions-item>
          
          <el-descriptions-item label="留言时间">
            {{ formatFullTime(currentMessage.created_at) }}
          </el-descriptions-item>
        </el-descriptions>
      </div>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus, Picture, Close } from '@element-plus/icons-vue'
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

const newMessageDialogVisible = ref(false)
const detailDialogVisible = ref(false)
const currentMessage = ref(null)
const submitLoading = ref(false)

const newMessageForm = reactive({
  content: ''
})

const uploadImages = ref([])
const uploadRef = ref(null)

// 加载留言列表
const loadMessages = async () => {
  loading.value = true
  try {
    const response = await request.get('/guestbook/my-messages', {
      params: {
        page: currentPage.value,
        page_size: pageSize.value
      }
    })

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

// 显示新建留言对话框
const showNewMessageDialog = () => {
  newMessageForm.content = ''
  uploadImages.value = []
  newMessageDialogVisible.value = true
}

// 提交新留言
const submitNewMessage = async () => {
  if (!newMessageForm.content.trim()) {
    ElMessage.warning('请输入留言内容')
    return
  }

  submitLoading.value = true
  try {
    const formData = new FormData()
    formData.append('content', newMessageForm.content)
    
    // 添加图片
    uploadImages.value.forEach(img => {
      formData.append('images', img.file)
    })

    const response = await request.post('/guestbook', formData, {
      headers: {
        'Content-Type': 'multipart/form-data'
      }
    })

    if (response.code === 200) {
      ElMessage.success('留言成功')
      newMessageDialogVisible.value = false
      newMessageForm.content = ''
      uploadImages.value = []
      currentPage.value = 1
      loadMessages()
    }
  } catch (error) {
    console.error('Failed to submit message:', error)
    ElMessage.error(error.response?.data?.message || '留言失败')
  } finally {
    submitLoading.value = false
  }
}

// 查看详情
const viewDetail = (row) => {
  currentMessage.value = row
  detailDialogVisible.value = true
}

// 删除留言
const handleDelete = async (row) => {
  try {
    await ElMessageBox.confirm('确定要删除这条留言吗？', '提示', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning'
    })

    const response = await request.delete(`/guestbook/${row.id}`)
    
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

// 处理图片选择
const handleImageSelect = (file) => {
  if (uploadImages.value.length >= 9) {
    ElMessage.warning('最多只能上传9张图片')
    return
  }

  const isImage = file.raw.type.startsWith('image/')
  if (!isImage) {
    ElMessage.error('只能上传图片文件')
    return
  }

  const isLt5M = file.raw.size / 1024 / 1024 < 5
  if (!isLt5M) {
    ElMessage.error('图片大小不能超过5MB')
    return
  }

  uploadImages.value.push({
    file: file.raw,
    url: URL.createObjectURL(file.raw)
  })
}

// 移除图片
const removeImage = (index) => {
  uploadImages.value.splice(index, 1)
}

// 获取图片URL
const getImageUrl = (filename) => {
  return `http://localhost:5000/uploads/guestbook_images/${filename}`
}

// 格式化时间
const formatTime = (time) => {
  return dayjs(time).fromNow()
}

// 格式化完整时间
const formatFullTime = (time) => {
  return dayjs(time).format('YYYY-MM-DD HH:mm:ss')
}

// 截断内容
const truncateContent = (content, maxLength = 50) => {
  if (!content) return ''
  return content.length > maxLength ? content.substring(0, maxLength) + '...' : content
}

onMounted(() => {
  loadMessages()
})
</script>

<style scoped>
.guestbook-container {
  padding: 20px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.content-preview {
  color: #606266;
}

.reply-text {
  color: #409eff;
}

.no-reply {
  color: #909399;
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

.reply-content {
  color: #409eff;
  line-height: 1.6;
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

.image-preview {
  display: flex;
  gap: 8px;
  margin-bottom: 12px;
  flex-wrap: wrap;
}

.preview-item {
  position: relative;
  width: 80px;
  height: 80px;
}

.preview-image {
  width: 100%;
  height: 100%;
  border-radius: 4px;
}

.remove-image {
  position: absolute;
  top: -8px;
  right: -8px;
  background: #f56c6c;
  color: white;
  border-radius: 50%;
  padding: 2px;
  cursor: pointer;
  font-size: 12px;
}
</style>
