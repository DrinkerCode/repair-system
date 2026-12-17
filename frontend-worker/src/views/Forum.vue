<template>
  <div class="forum">
    <!-- Header with filters -->
    <el-card class="filter-card">
      <div class="filter-header">
        <el-radio-group v-model="filterType" @change="loadPosts">
          <el-radio-button label="">全部</el-radio-button>
          <el-radio-button label="share">分享</el-radio-button>
          <el-radio-button label="question">求助</el-radio-button>
          <el-radio-button label="tutorial">教程</el-radio-button>
          <el-radio-button label="experience">经验</el-radio-button>
        </el-radio-group>
        
        <el-button type="primary" @click="showCreateDialog = true">
          <el-icon><Plus /></el-icon>
          发布帖子
        </el-button>
      </div>
    </el-card>

    <!-- Posts Feed (WeChat Moments Style) -->
    <div class="posts-feed" v-loading="loading">
      <div 
        v-for="post in posts" 
        :key="post.id" 
        class="post-card"
        @click="viewPostDetail(post.id)"
      >
        <!-- Post Header -->
        <div class="post-header">
          <el-avatar :size="40" :src="post.author?.avatar || ''">
            {{ post.author?.username?.charAt(0)?.toUpperCase() }}
          </el-avatar>
          <div class="post-author-info">
            <div class="author-name">{{ post.author?.username }}</div>
            <div class="post-meta">
              <el-tag size="small" :type="getPostTypeColor(post.post_type)">
                {{ getPostTypeText(post.post_type) }}
              </el-tag>
              <span class="post-time">{{ formatTime(post.created_at) }}</span>
            </div>
          </div>
          <el-tag v-if="post.is_pinned" type="danger" size="small">置顶</el-tag>
          <el-tag v-if="post.is_essence" type="warning" size="small">精华</el-tag>
        </div>

        <!-- Post Content -->
        <div class="post-content">
          <h3 class="post-title">{{ post.title }}</h3>
          <p class="post-text">{{ truncateContent(post.content) }}</p>
          
          <!-- Post Images -->
          <div v-if="post.images && post.images.length > 0" class="post-images">
            <el-image
              v-for="(img, index) in post.images.slice(0, 9)"
              :key="index"
              :src="img"
              :preview-src-list="post.images"
              :initial-index="index"
              fit="cover"
              class="post-image"
            />
          </div>
          
          <!-- Tags -->
          <div v-if="post.tags && post.tags.length > 0" class="post-tags">
            <el-tag
              v-for="tag in post.tags"
              :key="tag"
              size="small"
              class="tag-item"
            >
              #{{ tag }}
            </el-tag>
          </div>
        </div>

        <!-- Post Footer (Like & Comment) -->
        <div class="post-footer">
          <div class="post-stats">
            <span>👍 {{ post.likes_count }}</span>
            <span>💬 {{ post.comments_count }}</span>
            <span>👁 {{ post.views_count }}</span>
          </div>
          
          <div class="post-actions">
            <el-button 
              size="small" 
              :type="post.is_liked ? 'primary' : ''"
              @click.stop="toggleLike(post)"
            >
              {{ post.is_liked ? ' 已赞' : '👍 点赞' }}
            </el-button>
            <el-button size="small" @click.stop="viewPostDetail(post.id)">
              💬 评论
            </el-button>
          </div>
        </div>
      </div>

      <!-- Empty State -->
      <el-empty v-if="!loading && posts.length === 0" description="暂无帖子" />
      
      <!-- Pagination -->
      <el-pagination
        v-if="pagination.total > 0"
        v-model:current-page="pagination.page"
        :page-size="pagination.page_size"
        :total="pagination.total"
        layout="prev, pager, next"
        @current-change="loadPosts"
        class="pagination"
      />
    </div>

    <!-- Create Post Dialog -->
    <el-dialog
      v-model="showCreateDialog"
      title="发布新帖子"
      width="600px"
    >
      <el-form :model="newPost" label-width="80px">
        <el-form-item label="标题">
          <el-input v-model="newPost.title" placeholder="请输入标题" />
        </el-form-item>
        
        <el-form-item label="类型">
          <el-select v-model="newPost.post_type">
            <el-option label="分享" value="share" />
            <el-option label="求助" value="question" />
            <el-option label="教程" value="tutorial" />
            <el-option label="经验" value="experience" />
          </el-select>
        </el-form-item>
        
        <el-form-item label="内容">
          <el-input
            v-model="newPost.content"
            type="textarea"
            :rows="6"
            placeholder="分享你的维修经验、技术问题..."
          />
        </el-form-item>
        
        <el-form-item label="标签">
          <el-input
            v-model="newPost.tagsInput"
            placeholder="输入标签，用逗号分隔"
          />
        </el-form-item>
      </el-form>
      
      <template #footer>
        <el-button @click="showCreateDialog = false">取消</el-button>
        <el-button type="primary" @click="createPost" :loading="creating">
          发布
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { Plus } from '@element-plus/icons-vue'
import dayjs from 'dayjs'
import relativeTime from 'dayjs/plugin/relativeTime'
import 'dayjs/locale/zh-cn'

dayjs.extend(relativeTime)
dayjs.locale('zh-cn')

const router = useRouter()

const loading = ref(false)
const creating = ref(false)
const showCreateDialog = ref(false)
const filterType = ref('')
const posts = ref([])

const pagination = reactive({
  page: 1,
  page_size: 10,
  total: 0
})

const newPost = reactive({
  title: '',
  content: '',
  post_type: 'share',
  tagsInput: '',
  tags: []
})

const loadPosts = async () => {
  loading.value = true
  try {
    const token = localStorage.getItem('worker_token')
    const response = await fetch(`/api/v1/forum/posts?page=${pagination.page}&page_size=${pagination.page_size}${filterType.value ? `&post_type=${filterType.value}` : ''}`, {
      headers: {
        'Authorization': `Bearer ${token}`
      }
    })
    const data = await response.json()
    
    if (data.code === 200) {
      posts.value = data.data.posts
      pagination.total = data.data.total
    }
  } catch (error) {
    console.error('Failed to load posts:', error)
    ElMessage.error('加载帖子失败')
  } finally {
    loading.value = false
  }
}

const createPost = async () => {
  if (!newPost.title || !newPost.content) {
    ElMessage.warning('请填写标题和内容')
    return
  }
  
  creating.value = true
  try {
    const token = localStorage.getItem('worker_token')
    
    // Parse tags
    newPost.tags = newPost.tagsInput
      ? newPost.tagsInput.split(',').map(t => t.trim()).filter(t => t)
      : []
    
    const response = await fetch('/api/v1/forum/posts', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${token}`
      },
      body: JSON.stringify({
        title: newPost.title,
        content: newPost.content,
        post_type: newPost.post_type,
        tags: newPost.tags
      })
    })
    
    const data = await response.json()
    
    if (data.code === 200) {
      ElMessage.success('发布成功')
      showCreateDialog.value = false
      resetNewPost()
      loadPosts()
    } else {
      ElMessage.error(data.message || '发布失败')
    }
  } catch (error) {
    console.error('Create post error:', error)
    ElMessage.error('发布失败')
  } finally {
    creating.value = false
  }
}

const toggleLike = async (post) => {
  try {
    const token = localStorage.getItem('worker_token')
    const response = await fetch('/api/v1/forum/likes', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${token}`
      },
      body: JSON.stringify({ post_id: post.id })
    })
    
    const data = await response.json()
    
    if (data.code === 200) {
      post.is_liked = data.data.is_liked
      post.likes_count += data.data.is_liked ? 1 : -1
    }
  } catch (error) {
    console.error('Toggle like error:', error)
  }
}

const viewPostDetail = (postId) => {
  router.push(`/forum-post/${postId}`)
}

const resetNewPost = () => {
  newPost.title = ''
  newPost.content = ''
  newPost.post_type = 'share'
  newPost.tagsInput = ''
  newPost.tags = []
}

const getPostTypeText = (type) => {
  const map = {
    share: '分享',
    question: '求助',
    tutorial: '教程',
    experience: '经验'
  }
  return map[type] || type
}

const getPostTypeColor = (type) => {
  const map = {
    share: 'success',
    question: 'warning',
    tutorial: 'primary',
    experience: ''
  }
  return map[type] || ''
}

const truncateContent = (content) => {
  if (!content) return ''
  return content.length > 200 ? content.substring(0, 200) + '...' : content
}

const formatTime = (time) => {
  if (!time) return ''
  return dayjs(time).fromNow()
}

onMounted(() => {
  loadPosts()
})
</script>

<style scoped>
.forum {
  padding: 20px;
  max-width: 800px;
  margin: 0 auto;
}

.filter-card {
  margin-bottom: 20px;
}

.filter-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.posts-feed {
  min-height: 400px;
}

.post-card {
  background: #fff;
  border-radius: 8px;
  padding: 20px;
  margin-bottom: 16px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.08);
  cursor: pointer;
  transition: all 0.3s;
}

.post-card:hover {
  box-shadow: 0 4px 16px rgba(0, 0, 0, 0.12);
  transform: translateY(-2px);
}

.post-header {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 16px;
}

.post-author-info {
  flex: 1;
}

.author-name {
  font-weight: 600;
  font-size: 15px;
  color: #262626;
}

.post-meta {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-top: 4px;
}

.post-time {
  font-size: 12px;
  color: #8c8c8c;
}

.post-content {
  margin-bottom: 16px;
}

.post-title {
  font-size: 16px;
  font-weight: 600;
  color: #262626;
  margin-bottom: 8px;
}

.post-text {
  font-size: 14px;
  color: #595959;
  line-height: 1.6;
  margin-bottom: 12px;
}

.post-images {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 8px;
  margin-bottom: 12px;
}

.post-image {
  width: 100%;
  height: 120px;
  border-radius: 4px;
  cursor: pointer;
}

.post-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.tag-item {
  cursor: pointer;
}

.post-footer {
  border-top: 1px solid #f0f0f0;
  padding-top: 12px;
}

.post-stats {
  display: flex;
  gap: 16px;
  font-size: 13px;
  color: #8c8c8c;
  margin-bottom: 12px;
}

.post-actions {
  display: flex;
  gap: 12px;
}

.post-actions .el-button {
  flex: 1;
}

.pagination {
  margin-top: 24px;
  display: flex;
  justify-content: center;
}
</style>
