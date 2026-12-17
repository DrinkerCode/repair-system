<template>
  <div class="resources">
    <!-- Header with filters -->
    <el-card class="filter-card">
      <div class="filter-header">
        <div class="filter-left">
          <el-select v-model="filterType" placeholder="文件类型" clearable @change="loadResources" style="width: 150px;">
            <el-option label="全部" value="" />
            <el-option label="PDF文档" value="pdf" />
            <el-option label="Word文档" value="doc" />
            <el-option label="图片" value="image" />
            <el-option label="视频" value="video" />
          </el-select>
          <el-input
            v-model="keyword"
            placeholder="搜索资源"
            clearable
            @keyup.enter="loadResources"
            style="width: 300px; margin-left: 12px;"
          >
            <template #prefix>
              <el-icon><Search /></el-icon>
            </template>
          </el-input>
        </div>
        <el-button type="primary" @click="showUploadDialog = true">
          <el-icon><Upload /></el-icon>
          上传资源
        </el-button>
      </div>
    </el-card>

    <!-- Resources Grid -->
    <div class="resources-grid" v-loading="loading">
      <el-card
        v-for="resource in resources"
        :key="resource.id"
        class="resource-card"
        shadow="hover"
      >
        <div class="resource-icon">
          <el-icon :size="48">
            <Document v-if="resource.file_type === 'pdf' || resource.file_type === 'doc'" />
            <Picture v-else-if="resource.file_type === 'image'" />
            <VideoCamera v-else-if="resource.file_type === 'video'" />
            <FolderOpened v-else />
          </el-icon>
        </div>
        
        <div class="resource-info">
          <h3 class="resource-title">{{ resource.title }}</h3>
          <p class="resource-description">{{ resource.description || '暂无描述' }}</p>
          
          <div class="resource-meta">
            <span class="meta-item">
              <el-icon><User /></el-icon>
              {{ resource.uploader_id }}
            </span>
            <span class="meta-item">
              <el-icon><Download /></el-icon>
              {{ resource.download_count }}
            </span>
            <span class="meta-item">
              <el-icon><Clock /></el-icon>
              {{ formatTime(resource.created_at) }}
            </span>
          </div>
          
          <!-- Tags -->
          <div v-if="resource.tags && resource.tags.length > 0" class="resource-tags">
            <el-tag v-for="tag in resource.tags" :key="tag" size="small" class="tag-item">
              #{{ tag }}
            </el-tag>
          </div>
          
          <div class="resource-actions">
            <el-button type="primary" size="small" @click="downloadResource(resource)">
              <el-icon><Download /></el-icon>
              下载
            </el-button>
          </div>
        </div>
      </el-card>

      <!-- Empty State -->
      <el-empty v-if="!loading && resources.length === 0" description="暂无资源" />
      
      <!-- Pagination -->
      <el-pagination
        v-if="pagination.total > 0"
        v-model:current-page="pagination.page"
        :page-size="pagination.page_size"
        :total="pagination.total"
        layout="prev, pager, next"
        @current-change="loadResources"
        class="pagination"
      />
    </div>

    <!-- Upload Dialog -->
    <el-dialog
      v-model="showUploadDialog"
      title="上传资源"
      width="600px"
    >
      <el-form :model="uploadForm" label-width="80px">
        <el-form-item label="标题">
          <el-input v-model="uploadForm.title" placeholder="资源标题" />
        </el-form-item>
        
        <el-form-item label="描述">
          <el-input
            v-model="uploadForm.description"
            type="textarea"
            :rows="3"
            placeholder="资源描述"
          />
        </el-form-item>
        
        <el-form-item label="文件">
          <el-upload
            ref="uploadRef"
            :auto-upload="false"
            :limit="1"
            :on-change="handleFileChange"
            drag
          >
            <el-icon class="el-icon--upload"><UploadFilled /></el-icon>
            <div class="el-upload__text">
              将文件拖到此处，或<em>点击上传</em>
            </div>
            <template #tip>
              <div class="el-upload__tip">
                支持PDF、Word、图片、视频文件，最大100MB
              </div>
            </template>
          </el-upload>
        </el-form-item>
        
        <el-form-item label="标签">
          <el-input
            v-model="uploadForm.tagsInput"
            placeholder="输入标签，用逗号分隔"
          />
        </el-form-item>
      </el-form>
      
      <template #footer>
        <el-button @click="showUploadDialog = false">取消</el-button>
        <el-button type="primary" @click="uploadResource" :loading="uploading">
          上传
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { Search, Upload, Document, Picture, VideoCamera, FolderOpened, User, Download, Clock, UploadFilled } from '@element-plus/icons-vue'
import dayjs from 'dayjs'
import 'dayjs/locale/zh-cn'

dayjs.locale('zh-cn')

const loading = ref(false)
const uploading = ref(false)
const showUploadDialog = ref(false)
const filterType = ref('')
const keyword = ref('')
const resources = ref([])
const selectedFile = ref(null)

const pagination = reactive({
  page: 1,
  page_size: 12,
  total: 0
})

const uploadForm = reactive({
  title: '',
  description: '',
  tagsInput: '',
  tags: []
})

const loadResources = async () => {
  loading.value = true
  try {
    const token = localStorage.getItem('worker_token')
    const params = new URLSearchParams({
      page: pagination.page,
      page_size: pagination.page_size
    })
    
    if (filterType.value) params.append('file_type', filterType.value)
    if (keyword.value) params.append('keyword', keyword.value)
    
    const response = await fetch(`/api/v1/forum/resources?${params}`, {
      headers: {
        'Authorization': `Bearer ${token}`
      }
    })
    const data = await response.json()
    
    if (data.code === 200) {
      resources.value = data.data.resources
      pagination.total = data.data.total
    }
  } catch (error) {
    console.error('Failed to load resources:', error)
    ElMessage.error('加载资源失败')
  } finally {
    loading.value = false
  }
}

const handleFileChange = (file) => {
  selectedFile.value = file.raw
}

const uploadResource = async () => {
  if (!uploadForm.title) {
    ElMessage.warning('请输入标题')
    return
  }
  
  if (!selectedFile.value) {
    ElMessage.warning('请选择文件')
    return
  }
  
  uploading.value = true
  try {
    const token = localStorage.getItem('worker_token')
    
    const formData = new FormData()
    formData.append('file', selectedFile.value)
    formData.append('title', uploadForm.title)
    formData.append('description', uploadForm.description)
    formData.append('tags', uploadForm.tagsInput)
    
    const response = await fetch('/api/v1/forum/resources', {
      method: 'POST',
      headers: {
        'Authorization': `Bearer ${token}`
      },
      body: formData
    })
    
    const data = await response.json()
    
    if (data.code === 200) {
      ElMessage.success('上传成功')
      showUploadDialog.value = false
      resetUploadForm()
      loadResources()
    } else {
      ElMessage.error(data.message || '上传失败')
    }
  } catch (error) {
    console.error('Upload error:', error)
    ElMessage.error('上传失败')
  } finally {
    uploading.value = false
  }
}

const downloadResource = async (resource) => {
  try {
    const token = localStorage.getItem('worker_token')
    const response = await fetch(`/api/v1/forum/resources/${resource.id}/download`, {
      method: 'POST',
      headers: {
        'Authorization': `Bearer ${token}`
      }
    })
    
    const data = await response.json()
    
    if (data.code === 200) {
      // Get backend API base URL from environment or default
      const backendUrl = import.meta.env.VITE_API_BASE_URL || 'http://localhost:5000'
      const fullUrl = `${backendUrl}${data.data.download_url}`
      
      // Open file in new tab or trigger download
      window.open(fullUrl, '_blank')
      resource.download_count++
      ElMessage.success('开始下载')
    } else {
      ElMessage.error(data.message || '下载失败')
    }
  } catch (error) {
    console.error('Download error:', error)
    ElMessage.error('下载失败')
  }
}

const resetUploadForm = () => {
  uploadForm.title = ''
  uploadForm.description = ''
  uploadForm.tagsInput = ''
  uploadForm.tags = []
  selectedFile.value = null
}

const formatTime = (time) => {
  if (!time) return ''
  return dayjs(time).format('YYYY-MM-DD')
}

onMounted(() => {
  loadResources()
})
</script>

<style scoped>
.resources {
  padding: 20px;
}

.filter-card {
  margin-bottom: 20px;
}

.filter-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.filter-left {
  display: flex;
  align-items: center;
}

.resources-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(300px, 1fr));
  gap: 20px;
  min-height: 400px;
}

.resource-card {
  transition: all 0.3s;
}

.resource-card:hover {
  transform: translateY(-4px);
}

.resource-icon {
  display: flex;
  justify-content: center;
  align-items: center;
  height: 100px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  border-radius: 8px;
  color: white;
  margin-bottom: 16px;
}

.resource-info {
  padding: 0 4px;
}

.resource-title {
  font-size: 16px;
  font-weight: 600;
  color: #262626;
  margin-bottom: 8px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.resource-description {
  font-size: 14px;
  color: #595959;
  margin-bottom: 12px;
  overflow: hidden;
  text-overflow: ellipsis;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
}

.resource-meta {
  display: flex;
  gap: 16px;
  font-size: 13px;
  color: #8c8c8c;
  margin-bottom: 12px;
}

.meta-item {
  display: flex;
  align-items: center;
  gap: 4px;
}

.resource-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin-bottom: 12px;
}

.tag-item {
  cursor: pointer;
}

.resource-actions {
  display: flex;
  justify-content: center;
}

.resource-actions .el-button {
  width: 100%;
}

.pagination {
  margin-top: 24px;
  display: flex;
  justify-content: center;
  grid-column: 1 / -1;
}
</style>
