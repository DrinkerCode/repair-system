<template>
  <div class="forum-post-detail">
    <div v-loading="loading" class="post-container">
      <!-- Back button -->
      <el-button @click="$router.back()" class="back-btn">
        ← 返回论坛
      </el-button>

      <!-- Post Content -->
      <div v-if="post" class="post-card">
        <!-- Post Header -->
        <div class="post-header">
          <el-avatar :size="50" :src="post.author?.avatar || ''">
            {{ post.author?.username?.charAt(0)?.toUpperCase() }}
          </el-avatar>
          <div class="post-author-info">
            <div class="author-name">{{ post.author?.username }}</div>
            <div class="post-meta">
              <el-tag size="small" :type="getPostTypeColor(post.post_type)">
                {{ getPostTypeText(post.post_type) }}
              </el-tag>
              <span class="post-time">{{ formatFullTime(post.created_at) }}</span>
            </div>
          </div>
          <el-tag v-if="post.is_pinned" type="danger">置顶</el-tag>
          <el-tag v-if="post.is_essence" type="warning">精华</el-tag>
        </div>

        <!-- Post Body -->
        <div class="post-body">
          <h2 class="post-title">{{ post.title }}</h2>
          <div class="post-content" v-html="post.content"></div>
          
          <!-- Post Images -->
          <div v-if="post.images && post.images.length > 0" class="post-images">
            <el-image
              v-for="(img, index) in post.images"
              :key="index"
              :src="img"
              :preview-src-list="post.images"
              :initial-index="index"
              fit="contain"
              class="post-image-large"
            />
          </div>
          
          <!-- Tags -->
          <div v-if="post.tags && post.tags.length > 0" class="post-tags">
            <el-tag v-for="tag in post.tags" :key="tag" class="tag-item">
              #{{ tag }}
            </el-tag>
          </div>
        </div>

        <!-- Post Stats -->
        <div class="post-stats-bar">
          <div class="stats">
            <span>👍 {{ post.likes_count }} 赞</span>
            <span>💬 {{ post.comments_count }} 评论</span>
            <span>👁 {{ post.views_count }} 浏览</span>
          </div>
          <div class="actions">
            <el-button 
              :type="post.is_liked ? 'primary' : ''"
              @click="toggleLike"
            >
              {{ post.is_liked ? '已点赞' : '点赞' }}
            </el-button>
          </div>
        </div>
      </div>

      <!-- Comments Section -->
      <div v-if="post" class="comments-section">
        <h3 class="section-title">评论 ({{ post.comments_count }})</h3>
        
        <!-- Comment Input -->
        <div class="comment-input">
          <el-input
            v-model="newComment"
            type="textarea"
            :rows="3"
            placeholder="写下你的评论..."
          />
          <div class="comment-actions">
            <el-button type="primary" @click="submitComment" :loading="submitting">
              发表评论
            </el-button>
          </div>
        </div>

        <!-- Comments List -->
        <div v-for="comment in post.comments" :key="comment.id" class="comment-item">
          <div class="comment-header">
            <el-avatar :size="36" :src="comment.user?.avatar || ''">
              {{ comment.user?.username?.charAt(0)?.toUpperCase() }}
            </el-avatar>
            <div class="comment-author-info">
              <div class="comment-author-name">{{ comment.user?.username }}</div>
              <div class="comment-time">{{ formatFullTime(comment.created_at) }}</div>
            </div>
          </div>
          
          <div class="comment-content">
            <p>{{ comment.content }}</p>
            <div v-if="comment.images && comment.images.length > 0" class="comment-images">
              <el-image
                v-for="(img, idx) in comment.images"
                :key="idx"
                :src="img"
                :preview-src-list="comment.images"
                fit="cover"
                class="comment-image"
              />
            </div>
          </div>
          
          <div class="comment-footer">
            <el-button 
              size="small" 
              :type="comment.is_liked ? 'primary' : 'text'"
              @click="toggleCommentLike(comment)"
            >
              👍 {{ comment.likes_count }}
            </el-button>
            <el-button size="small" text @click="replyToComment(comment)">
              回复
            </el-button>
          </div>
          
          <!-- Replies -->
          <div v-if="comment.replies && comment.replies.length > 0" class="replies">
            <div v-for="reply in comment.replies" :key="reply.id" class="reply-item">
              <div class="reply-header">
                <el-avatar :size="28" :src="reply.user?.avatar || ''">
                  {{ reply.user?.username?.charAt(0)?.toUpperCase() }}
                </el-avatar>
                <span class="reply-author">{{ reply.user?.username }}</span>
                <span class="reply-time">{{ formatFullTime(reply.created_at) }}</span>
              </div>
              <div class="reply-content">{{ reply.content }}</div>
            </div>
          </div>
        </div>

        <el-empty v-if="!post.comments || post.comments.length === 0" description="暂无评论" />
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import dayjs from 'dayjs'
import 'dayjs/locale/zh-cn'

dayjs.locale('zh-cn')

const route = useRoute()
const loading = ref(false)
const submitting = ref(false)
const post = ref(null)
const newComment = ref('')
const replyingTo = ref(null)

const loadPost = async () => {
  loading.value = true
  try {
    const token = localStorage.getItem('worker_token')
    const response = await fetch(`/api/v1/forum/posts/${route.params.id}`, {
      headers: {
        'Authorization': `Bearer ${token}`
      }
    })
    const data = await response.json()
    
    if (data.code === 200) {
      post.value = data.data
    }
  } catch (error) {
    console.error('Failed to load post:', error)
    ElMessage.error('加载帖子失败')
  } finally {
    loading.value = false
  }
}

const toggleLike = async () => {
  try {
    const token = localStorage.getItem('worker_token')
    const response = await fetch('/api/v1/forum/likes', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${token}`
      },
      body: JSON.stringify({ post_id: post.value.id })
    })
    
    const data = await response.json()
    
    if (data.code === 200) {
      post.value.is_liked = data.data.is_liked
      post.value.likes_count += data.data.is_liked ? 1 : -1
    }
  } catch (error) {
    console.error('Toggle like error:', error)
  }
}

const toggleCommentLike = async (comment) => {
  try {
    const token = localStorage.getItem('worker_token')
    const response = await fetch('/api/v1/forum/likes', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${token}`
      },
      body: JSON.stringify({ comment_id: comment.id })
    })
    
    const data = await response.json()
    
    if (data.code === 200) {
      comment.is_liked = data.data.is_liked
      comment.likes_count += data.data.is_liked ? 1 : -1
    }
  } catch (error) {
    console.error('Toggle comment like error:', error)
  }
}

const submitComment = async () => {
  if (!newComment.value.trim()) {
    ElMessage.warning('请输入评论内容')
    return
  }
  
  submitting.value = true
  try {
    const token = localStorage.getItem('worker_token')
    const response = await fetch(`/api/v1/forum/posts/${post.value.id}/comments`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${token}`
      },
      body: JSON.stringify({
        content: newComment.value,
        parent_id: replyingTo.value?.id || null
      })
    })
    
    const data = await response.json()
    
    if (data.code === 200) {
      ElMessage.success('评论成功')
      newComment.value = ''
      replyingTo.value = null
      loadPost()
    } else {
      ElMessage.error(data.message || '评论失败')
    }
  } catch (error) {
    console.error('Submit comment error:', error)
    ElMessage.error('评论失败')
  } finally {
    submitting.value = false
  }
}

const replyToComment = (comment) => {
  replyingTo.value = comment
  newComment.value = `@${comment.user?.username} `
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

const formatFullTime = (time) => {
  if (!time) return ''
  return dayjs(time).format('YYYY-MM-DD HH:mm:ss')
}

onMounted(() => {
  loadPost()
})
</script>

<style scoped>
.forum-post-detail {
  padding: 20px;
  max-width: 800px;
  margin: 0 auto;
}

.back-btn {
  margin-bottom: 16px;
}

.post-container {
  min-height: 400px;
}

.post-card {
  background: #fff;
  border-radius: 8px;
  padding: 24px;
  margin-bottom: 20px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.08);
}

.post-header {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 20px;
  padding-bottom: 16px;
  border-bottom: 1px solid #f0f0f0;
}

.post-author-info {
  flex: 1;
}

.author-name {
  font-weight: 600;
  font-size: 16px;
  color: #262626;
}

.post-meta {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-top: 4px;
}

.post-time {
  font-size: 13px;
  color: #8c8c8c;
}

.post-body {
  margin-bottom: 20px;
}

.post-title {
  font-size: 20px;
  font-weight: 600;
  color: #262626;
  margin-bottom: 16px;
}

.post-content {
  font-size: 15px;
  color: #595959;
  line-height: 1.8;
  white-space: pre-wrap;
  margin-bottom: 16px;
}

.post-images {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 12px;
  margin-bottom: 16px;
}

.post-image-large {
  width: 100%;
  height: 300px;
  border-radius: 4px;
  cursor: pointer;
}

.post-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.post-stats-bar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding-top: 16px;
  border-top: 1px solid #f0f0f0;
}

.stats {
  display: flex;
  gap: 20px;
  font-size: 14px;
  color: #8c8c8c;
}

.comments-section {
  background: #fff;
  border-radius: 8px;
  padding: 24px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.08);
}

.section-title {
  font-size: 16px;
  font-weight: 600;
  margin-bottom: 16px;
}

.comment-input {
  margin-bottom: 24px;
}

.comment-actions {
  margin-top: 12px;
  text-align: right;
}

.comment-item {
  padding: 16px 0;
  border-bottom: 1px solid #f0f0f0;
}

.comment-header {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 12px;
}

.comment-author-info {
  flex: 1;
}

.comment-author-name {
  font-weight: 600;
  font-size: 14px;
  color: #262626;
}

.comment-time {
  font-size: 12px;
  color: #8c8c8c;
}

.comment-content {
  margin-bottom: 12px;
}

.comment-content p {
  font-size: 14px;
  color: #595959;
  line-height: 1.6;
  margin: 0;
}

.comment-images {
  display: flex;
  gap: 8px;
  margin-top: 8px;
}

.comment-image {
  width: 80px;
  height: 80px;
  border-radius: 4px;
  cursor: pointer;
}

.comment-footer {
  display: flex;
  gap: 12px;
}

.replies {
  margin-left: 48px;
  margin-top: 12px;
  padding: 12px;
  background: #fafafa;
  border-radius: 4px;
}

.reply-item {
  margin-bottom: 8px;
}

.reply-header {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 4px;
}

.reply-author {
  font-weight: 600;
  font-size: 13px;
  color: #262626;
}

.reply-time {
  font-size: 12px;
  color: #8c8c8c;
}

.reply-content {
  font-size: 13px;
  color: #595959;
  line-height: 1.5;
}
</style>
