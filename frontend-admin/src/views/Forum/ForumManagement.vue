<template>
  <div class="forum-management">
    <!-- Tabs for Forum and Resources -->
    <el-tabs v-model="activeTab" @tab-change="loadData">
      <el-tab-pane label="论坛帖子" name="posts">
        <!-- Filter and Search -->
        <el-card class="filter-card">
          <div class="filter-header">
            <el-select v-model="filterType" placeholder="帖子类型" clearable @change="loadData" style="width: 150px;">
              <el-option label="全部" value="" />
              <el-option label="分享" value="share" />
              <el-option label="求助" value="question" />
              <el-option label="教程" value="tutorial" />
              <el-option label="经验" value="experience" />
            </el-select>
            <el-select v-model="filterStatus" placeholder="状态" clearable @change="loadData" style="width: 150px; margin-left: 12px;">
              <el-option label="全部" value="" />
              <el-option label="已发布" value="published" />
              <el-option label="已隐藏" value="hidden" />
              <el-option label="已删除" value="deleted" />
            </el-select>
            <el-input
              v-model="keyword"
              placeholder="搜索标题或内容"
              clearable
              @keyup.enter="loadData"
              style="width: 300px; margin-left: 12px;"
            />
            <el-button type="primary" @click="loadData" style="margin-left: 12px;">
              <el-icon><Search /></el-icon>
              搜索
            </el-button>
          </div>
        </el-card>

        <!-- Posts Table -->
        <el-table :data="posts" v-loading="loading" stripe style="margin-top: 20px;">
          <el-table-column prop="id" label="ID" width="80" />
          <el-table-column prop="post_number" label="编号" width="200" />
          <el-table-column prop="author.username" label="作者" width="120" />
          <el-table-column prop="title" label="标题" min-width="200" show-overflow-tooltip />
          <el-table-column prop="post_type" label="类型" width="100">
            <template #default="{ row }">
              <el-tag :type="getPostTypeColor(row.post_type)">
                {{ getPostTypeText(row.post_type) }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column prop="likes_count" label="点赞" width="80" />
          <el-table-column prop="comments_count" label="评论" width="80" />
          <el-table-column prop="views_count" label="浏览" width="80" />
          <el-table-column label="标记" width="120">
            <template #default="{ row }">
              <el-tag v-if="row.is_pinned" type="danger" size="small">置顶</el-tag>
              <el-tag v-if="row.is_essence" type="warning" size="small">精华</el-tag>
            </template>
          </el-table-column>
          <el-table-column prop="status" label="状态" width="100">
            <template #default="{ row }">
              <el-tag :type="getStatusType(row.status)">
                {{ getStatusText(row.status) }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column prop="created_at" label="发布时间" width="180" />
          <el-table-column label="操作" width="200" fixed="right">
            <template #default="{ row }">
              <el-button size="small" type="primary" @click="editPost(row)">编辑</el-button>
              <el-button size="small" :type="row.status === 'published' ? 'warning' : 'success'" 
                @click="togglePostStatus(row)">
                {{ row.status === 'published' ? '隐藏' : '显示' }}
              </el-button>
              <el-button size="small" type="danger" @click="deletePost(row)">删除</el-button>
            </template>
          </el-table-column>
        </el-table>

        <!-- Pagination -->
        <el-pagination
          v-if="pagination.total > 0"
          v-model:current-page="pagination.page"
          :page-size="pagination.page_size"
          :total="pagination.total"
          layout="prev, pager, next"
          @current-change="loadData"
          style="margin-top: 20px; display: flex; justify-content: center;"
        />
      </el-tab-pane>

      <el-tab-pane label="资源库" name="resources">
        <!-- Filter and Search -->
        <el-card class="filter-card">
          <div class="filter-header">
            <el-select v-model="resourceFilterType" placeholder="文件类型" clearable @change="loadResources" style="width: 150px;">
              <el-option label="全部" value="" />
              <el-option label="PDF" value="pdf" />
              <el-option label="Word" value="doc" />
              <el-option label="Excel" value="xls" />
              <el-option label="视频" value="mp4" />
              <el-option label="图片" value="jpg" />
            </el-select>
            <el-input
              v-model="resourceKeyword"
              placeholder="搜索资源标题"
              clearable
              @keyup.enter="loadResources"
              style="width: 300px; margin-left: 12px;"
            />
            <el-button type="primary" @click="loadResources" style="margin-left: 12px;">
              <el-icon><Search /></el-icon>
              搜索
            </el-button>
          </div>
        </el-card>

        <!-- Resources Table -->
        <el-table :data="resources" v-loading="loading" stripe style="margin-top: 20px;">
          <el-table-column prop="id" label="ID" width="80" />
          <el-table-column prop="title" label="标题" min-width="200" show-overflow-tooltip />
          <el-table-column prop="file_name" label="文件名" min-width="200" show-overflow-tooltip />
          <el-table-column prop="file_type" label="文件类型" width="100" />
          <el-table-column style="" prop="file_size" label="文件大小" width="120">
            <template #default="{ row }">
              {{ formatFileSize(row.file_size) }}
            </template>
          </el-table-column>
          <el-table-column prop="uploader_id" label="上传者ID" width="120" />
          <el-table-column prop="download_count" label="下载次数" width="100" />
          <el-table-column prop="status" label="状态" width="100">
            <template #default="{ row }">
              <el-tag :type="row.status === 'active' ? 'success' : 'info'">
                {{ row.status === 'active' ? '可用' : '隐藏' }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column prop="created_at" label="上传时间" width="180" />
          <el-table-column label="操作" width="250" fixed="right">
            <template #default="{ row }">
              <div style="display: flex; gap: 6px; flex-wrap: nowrap;">
                <el-button size="small" type="primary" @click="editResource(row)">编辑</el-button>
                <el-button size="small" :type="row.status === 'active' ? 'warning' : 'success'" 
                  @click="toggleResourceStatus(row)">
                  {{ row.status === 'active' ? '隐藏' : '显示' }}
                </el-button>
                <el-button size="small" type="danger" @click="deleteResource(row)">删除</el-button>
              </div>
            </template>
          </el-table-column>
        </el-table>

        <!-- Pagination -->
        <el-pagination
          v-if="resourcePagination.total > 0"
          v-model:current-page="resourcePagination.page"
          :page-size="resourcePagination.page_size"
          :total="resourcePagination.total"
          layout="prev, pager, next"
          @current-change="loadResources"
          style="margin-top: 20px; display: flex; justify-content: center;"
        />
      </el-tab-pane>
    </el-tabs>

    <!-- Edit Post Dialog -->
    <el-dialog v-model="showEditPostDialog" title="编辑帖子" width="600px">
      <el-form :model="editPostForm" label-width="80px">
        <el-form-item label="标题">
          <el-input v-model="editPostForm.title" />
        </el-form-item>
        <el-form-item label="类型">
          <el-select v-model="editPostForm.post_type">
            <el-option label="分享" value="share" />
            <el-option label="求助" value="question" />
            <el-option label="教程" value="tutorial" />
            <el-option label="经验" value="experience" />
          </el-select>
        </el-form-item>
        <el-form-item label="置顶">
          <el-switch v-model="editPostForm.is_pinned" />
        </el-form-item>
        <el-form-item label="精华">
          <el-switch v-model="editPostForm.is_essence" />
        </el-form-item>
        <el-form-item label="状态">
          <el-select v-model="editPostForm.status">
            <el-option label="已发布" value="published" />
            <el-option label="已隐藏" value="hidden" />
            <el-option label="已删除" value="deleted" />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showEditPostDialog = false">取消</el-button>
        <el-button type="primary" @click="savePostEdit" :loading="saving">保存</el-button>
      </template>
    </el-dialog>

    <!-- Edit Resource Dialog -->
    <el-dialog v-model="showEditResourceDialog" title="编辑资源" width="600px">
      <el-form :model="editResourceForm" label-width="80px">
        <el-form-item label="标题">
          <el-input v-model="editResourceForm.title" />
        </el-form-item>
        <el-form-item label="描述">
          <el-input v-model="editResourceForm.description" type="textarea" :rows="3" />
        </el-form-item>
        <el-form-item label="状态">
          <el-select v-model="editResourceForm.status">
            <el-option label="可用" value="active" />
            <el-option label="隐藏" value="hidden" />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showEditResourceDialog = false">取消</el-button>
        <el-button type="primary" @click="saveResourceEdit" :loading="saving">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Search } from '@element-plus/icons-vue'

const activeTab = ref('posts')
const loading = ref(false)
const saving = ref(false)

// Posts
const posts = ref([])
const filterType = ref('')
const filterStatus = ref('')
const keyword = ref('')
const showEditPostDialog = ref(false)
const editPostForm = reactive({ id: null, title: '', post_type: '', is_pinned: false, is_essence: false, status: 'published' })

const pagination = reactive({ page: 1, page_size: 20, total: 0 })

// Resources
const resources = ref([])
const resourceFilterType = ref('')
const resourceKeyword = ref('')
const showEditResourceDialog = ref(false)
const editResourceForm = reactive({ id: null, title: '', description: '', status: 'active' })

const resourcePagination = reactive({ page: 1, page_size: 20, total: 0 })

const loadData = async () => {
  if (activeTab.value === 'posts') {
    await loadPosts()
  } else {
    await loadResources()
  }
}

const loadPosts = async () => {
  loading.value = true
  try {
    const token = localStorage.getItem('admin_token')
    const params = new URLSearchParams({
      page: pagination.page,
      page_size: pagination.page_size,
      show_all: 'true'
    })
    
    if (filterType.value) params.append('post_type', filterType.value)
    if (filterStatus.value) params.append('status', filterStatus.value)
    if (keyword.value) params.append('keyword', keyword.value)
    
    const response = await fetch(`/api/v1/forum/posts?${params}`, {
      headers: { 'Authorization': `Bearer ${token}` }
    })
    const data = await response.json()
    
    if (data.code === 200) {
      posts.value = data.data.posts
      pagination.total = data.data.total
    }
  } catch (error) {
    console.error('Failed to load posts:', error)
    ElMessage.error('加载失败')
  } finally {
    loading.value = false
  }
}

const loadResources = async () => {
  loading.value = true
  try {
    const token = localStorage.getItem('admin_token')
    const params = new URLSearchParams({
      page: resourcePagination.page,
      page_size: resourcePagination.page_size
    })
    
    if (resourceFilterType.value) params.append('file_type', resourceFilterType.value)
    if (resourceKeyword.value) params.append('keyword', resourceKeyword.value)
    
    const response = await fetch(`/api/v1/forum/resources?${params}`, {
      headers: { 'Authorization': `Bearer ${token}` }
    })
    const data = await response.json()
    
    if (data.code === 200) {
      resources.value = data.data.resources
      resourcePagination.total = data.data.total
    }
  } catch (error) {
    console.error('Failed to load resources:', error)
    ElMessage.error('加载失败')
  } finally {
    loading.value = false
  }
}

const editPost = (post) => {
  Object.assign(editPostForm, {
    id: post.id,
    title: post.title,
    post_type: post.post_type,
    is_pinned: post.is_pinned,
    is_essence: post.is_essence,
    status: post.status
  })
  showEditPostDialog.value = true
}

const savePostEdit = async () => {
  saving.value = true
  try {
    const token = localStorage.getItem('admin_token')
    const response = await fetch(`/api/v1/forum/posts/${editPostForm.id}`, {
      method: 'PUT',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${token}`
      },
      body: JSON.stringify({
        title: editPostForm.title,
        post_type: editPostForm.post_type,
        is_pinned: editPostForm.is_pinned,
        is_essence: editPostForm.is_essence,
        status: editPostForm.status
      })
    })
    
    const data = await response.json()
    
    if (data.code === 200) {
      ElMessage.success('保存成功')
      showEditPostDialog.value = false
      loadPosts()
    } else {
      ElMessage.error(data.message || '保存失败')
    }
  } catch (error) {
    console.error('Save error:', error)
    ElMessage.error('保存失败')
  } finally {
    saving.value = false
  }
}

const togglePostStatus = async (post) => {
  try {
    await ElMessageBox.confirm(
      `确定要${post.status === 'published' ? '隐藏' : '显示'}这个帖子吗？`,
      '确认操作',
      { confirmButtonText: '确定', cancelButtonText: '取消', type: 'warning' }
    )
    
    const token = localStorage.getItem('admin_token')
    const response = await fetch(`/api/v1/forum/posts/${post.id}`, {
      method: 'PUT',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${token}`
      },
      body: JSON.stringify({
        status: post.status === 'published' ? 'hidden' : 'published'
      })
    })
    
    const data = await response.json()
    
    if (data.code === 200) {
      ElMessage.success('操作成功')
      loadPosts()
    } else {
      ElMessage.error(data.message || '操作失败')
    }
  } catch {
    // User cancelled
  }
}

const deletePost = async (post) => {
  try {
    await ElMessageBox.confirm('确定要删除这个帖子吗？此操作不可恢复！', '确认删除', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'error'
    })
    
    const token = localStorage.getItem('admin_token')
    const response = await fetch(`/api/v1/forum/posts/${post.id}`, {
      method: 'DELETE',
      headers: { 'Authorization': `Bearer ${token}` }
    })
    
    const data = await response.json()
    
    if (data.code === 200) {
      ElMessage.success('删除成功')
      loadPosts()
    } else {
      ElMessage.error(data.message || '删除失败')
    }
  } catch {
    // User cancelled
  }
}

const editResource = (resource) => {
  Object.assign(editResourceForm, {
    id: resource.id,
    title: resource.title,
    description: resource.description || '',
    status: resource.status
  })
  showEditResourceDialog.value = true
}

const saveResourceEdit = async () => {
  saving.value = true
  try {
    const token = localStorage.getItem('admin_token')
    const response = await fetch(`/api/v1/forum/resources/${editResourceForm.id}`, {
      method: 'PUT',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${token}`
      },
      body: JSON.stringify({
        title: editResourceForm.title,
        description: editResourceForm.description,
        status: editResourceForm.status
      })
    })
    
    const data = await response.json()
    
    if (data.code === 200) {
      ElMessage.success('保存成功')
      showEditResourceDialog.value = false
      loadResources()
    } else {
      ElMessage.error(data.message || '保存失败')
    }
  } catch (error) {
    console.error('Save error:', error)
    ElMessage.error('保存失败')
  } finally {
    saving.value = false
  }
}

const toggleResourceStatus = async (resource) => {
  try {
    await ElMessageBox.confirm(
      `确定要${resource.status === 'active' ? '隐藏' : '显示'}这个资源吗？`,
      '确认操作',
      { confirmButtonText: '确定', cancelButtonText: '取消', type: 'warning' }
    )
    
    const token = localStorage.getItem('admin_token')
    const response = await fetch(`/api/v1/forum/resources/${resource.id}`, {
      method: 'PUT',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${token}`
      },
      body: JSON.stringify({
        status: resource.status === 'active' ? 'hidden' : 'active'
      })
    })
    
    const data = await response.json()
    
    if (data.code === 200) {
      ElMessage.success('操作成功')
      loadResources()
    } else {
      ElMessage.error(data.message || '操作失败')
    }
  } catch {
    // User cancelled
  }
}

const deleteResource = async (resource) => {
  try {
    await ElMessageBox.confirm('确定要删除这个资源吗？此操作不可恢复！', '确认删除', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'error'
    })
    
    const token = localStorage.getItem('admin_token')
    const response = await fetch(`/api/v1/forum/resources/${resource.id}`, {
      method: 'DELETE',
      headers: { 'Authorization': `Bearer ${token}` }
    })
    
    const data = await response.json()
    
    if (data.code === 200) {
      ElMessage.success('删除成功')
      loadResources()
    } else {
      ElMessage.error(data.message || '删除失败')
    }
  } catch {
    // User cancelled
  }
}

const getPostTypeText = (type) => {
  const map = { share: '分享', question: '求助', tutorial: '教程', experience: '经验' }
  return map[type] || type
}

const getPostTypeColor = (type) => {
  const map = { share: 'success', question: 'warning', tutorial: 'primary', experience: '' }
  return map[type] || ''
}

const getStatusText = (status) => {
  const map = { published: '已发布', hidden: '已隐藏', deleted: '已删除' }
  return map[status] || status
}

const getStatusType = (status) => {
  const map = { published: 'success', hidden: 'warning', deleted: 'danger' }
  return map[status] || ''
}

const formatFileSize = (bytes) => {
  if (!bytes) return '0 B'
  const k = 1024
  const sizes = ['B', 'KB', 'MB', 'GB']
  const i = Math.floor(Math.log(bytes) / Math.log(k))
  return Math.round(bytes / Math.pow(k, i) * 100) / 100 + ' ' + sizes[i]
}

onMounted(() => {
  loadPosts()
})
</script>

<style scoped>
.forum-management {
  padding: 20px;
}

.filter-card {
  margin-bottom: 20px;
}

.filter-header {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 12px;
}
</style>
