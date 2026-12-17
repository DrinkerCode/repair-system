<template>
  <div class="chat-assistant-page">
    <el-card class="chat-container">
      <template #header>
        <div class="card-header">
          <h2>智能客服助手</h2>
          <el-button @click="clearChat" size="small">清空对话</el-button>
        </div>
      </template>

      <!-- 输入区域 - 顶部固定 -->
      <div class="input-area">
        <el-input
          v-model="inputMessage"
          type="textarea"
          :rows="3"
          placeholder="请输入您的问题..."
          :disabled="loading"
          @keydown.enter.ctrl="handleSend"
        />
        <div class="input-actions">
          <el-text size="small" type="info">Ctrl + Enter 发送</el-text>
          <el-button type="primary" @click="handleSend" :loading="loading" :disabled="!inputMessage.trim()">
            发送
          </el-button>
        </div>
      </div>

      <!-- 聊天消息区域 - 倒序显示：最新消息在上，往下滑显示更早的 -->
      <div ref="messagesContainer" class="messages-container" @scroll="handleScroll">
        <!-- 消息列表：最新 → 最旧 -->
        <div
          v-for="(msg, index) in messages"
          :key="msg.id || index"
          :class="['message-item', msg.role === 'user' ? 'user-message' : 'assistant-message']"
        >
          <el-avatar
            v-if="msg.role === 'assistant'"
            :size="40"
            src="https://cube.elemecdn.com/0/88/03b4d395311ea50f7506db67461fejpeg.jpeg"
          />
          
          <div class="message-content">
            <div class="message-text">{{ msg.content }}</div>
            <div class="message-time">{{ formatTime(msg.time) }}</div>
          </div>

          <el-avatar
            v-if="msg.role === 'user'"
            :size="40"
            :src="userAvatar"
          >
            {{ userInitial }}
          </el-avatar>
        </div>

        <!-- 加载更多指示器 - 底部 -->
        <div v-if="hasMore && loadingHistory" class="loading-more">
          <el-icon class="is-loading"><Loading /></el-icon>
          <span>加载中...</span>
        </div>
        
        <div v-if="messages.length === 0 && !loadingHistory" class="welcome-message">
          <el-empty description="您好！我是校园维修系统智能助手">
            <template #description>
              <p>我可以帮您：</p>
              <ul>
                <li>解答报修流程相关问题</li>
                <li>查询工单状态</li>
                <li>提供常见故障的自助解决建议</li>
                <li>其他系统使用帮助</li>
              </ul>
            </template>
          </el-empty>
        </div>

        <!-- 加载指示器 -->
        <div v-if="loading" class="message-item assistant-message">
          <el-avatar :size="40" src="https://cube.elemecdn.com/0/88/03b4d395311ea50f7506db67461fejpeg.jpeg" />
          <div class="message-content">
            <div class="typing-indicator">
              <span></span>
              <span></span>
              <span></span>
            </div>
          </div>
        </div>
      </div>
    </el-card>

    <!-- 快捷问题 -->
    <el-card class="quick-questions" style="margin-top: 20px">
      <template #header>
        <h3>常见问题</h3>
      </template>
      <el-space wrap>
        <el-button
          v-for="question in quickQuestions"
          :key="question"
          size="small"
          @click="handleQuickQuestion(question)"
        >
          {{ question }}
        </el-button>
      </el-space>
    </el-card>
  </div>
</template>

<script setup>
import { ref, nextTick, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { Loading } from '@element-plus/icons-vue'
import { sendMessage as apiSendMessage, createSession, getChatHistory } from '@/api/chat'
import { useUserStore } from '@/stores/user'
import dayjs from 'dayjs'

const userStore = useUserStore()
const messagesContainer = ref(null)
const loading = ref(false)
const inputMessage = ref('')
const messages = ref([])
const hasMore = ref(true)
const loadingHistory = ref(false)
const currentPage = ref(1)
const pageSize = 20

const userAvatar = 'https://cube.elemecdn.com/3/7c/3ea6beec64369c2642b92c6726f1epng.png'
const userInitial = userStore.userInfo?.username?.charAt(0).toUpperCase() || 'U'

// 快捷问题
const quickQuestions = ref([
  '如何提交报修申请？',
  '如何查看我的工单状态？',
  '报修后多久会有人处理？',
  '如何取消已提交的工单？',
  '维修完成后如何评价？'
])

// 发送消息
const handleSend = async () => {
  const message = inputMessage.value.trim()
  if (!message || loading.value) return

  // Get or create session
  const sessionId = await getSessionId()
  if (!sessionId) {
    ElMessage.error('无法创建会话，请重试')
    return
  }

  // 添加用户消息 - unshift to add at the TOP (newest first)
  messages.value.unshift({
    role: 'user',
    content: message,
    time: new Date()
  })

  inputMessage.value = ''
  loading.value = true

  // 滚动到顶部显示最新消息
  await scrollToTop()

  try {
    // 调用API
    const res = await apiSendMessage({
      message: message,
      session_id: sessionId
    })

    // 添加助手回复 - unshift to add at the TOP
    messages.value.unshift({
      role: 'assistant',
      content: res.data.reply,
      time: new Date()
    })

  } catch (error) {
    console.error('Send message failed:', error)
    
    // 错误提示 - unshift to add at the TOP
    messages.value.unshift({
      role: 'assistant',
      content: '抱歉，我遇到了一些问题，请稍后再试。',
      time: new Date()
    })
  } finally {
    loading.value = false
    await scrollToTop()
  }
}

// 滚动到顶部
const scrollToTop = async () => {
  await nextTick()
  if (messagesContainer.value) {
    messagesContainer.value.scrollTop = 0
  }
}

// 快捷问题
const handleQuickQuestion = (question) => {
  inputMessage.value = question
  handleSend()
}

// 清空对话
const clearChat = () => {
  messages.value = []
  localStorage.removeItem('chat_session_id')
  ElMessage.success('对话已清空')
}

// 滚动到底部
const scrollToBottom = async () => {
  await nextTick()
  if (messagesContainer.value) {
    messagesContainer.value.scrollTop = messagesContainer.value.scrollHeight
  }
}

// 格式化时间
const formatTime = (time) => {
  return dayjs(time).format('HH:mm:ss')
}

// 获取会话ID
const getSessionId = async () => {
  let sessionId = localStorage.getItem('chat_session_id')
  
  // Always create a new session if none exists or if it's an old fake format
  if (!sessionId || sessionId.startsWith('session_')) {
    // Clear old invalid session
    if (sessionId && sessionId.startsWith('session_')) {
      console.log('[CHAT] Clearing old fake session:', sessionId)
      localStorage.removeItem('chat_session_id')
    }
    
    try {
      console.log('[CHAT] Creating new session...')
      const res = await createSession()
      sessionId = res.data.session_token
      localStorage.setItem('chat_session_id', sessionId)
      console.log('[CHAT] New session created:', sessionId)
    } catch (error) {
      console.error('Failed to create session:', error)
      ElMessage.error('创建会话失败')
      return null
    }
  }
  
  return sessionId
}

onMounted(async () => {
  // Load chat history on mount
  await loadChatHistory()
})

// 加载聊天记录（第一页 - 最新20条）
const loadChatHistory = async () => {
  const sessionId = localStorage.getItem('chat_session_id')
  if (!sessionId) return
  
  loadingHistory.value = true
  try {
    const res = await getChatHistory({
      session_id: sessionId,
      page: 1,
      page_size: pageSize
    })
    
    // Backend returns newest first (DESC order)
    const historyData = res.data
    
    // Keep as-is: newest messages at the TOP
    messages.value = historyData.data.map(msg => ({
      id: msg.id,
      role: msg.role,
      content: msg.content,
      time: new Date(msg.created_at)
    }))
    
    hasMore.value = historyData.page < historyData.pages
    currentPage.value = 1
    
    // Scroll to top to show newest messages
    await nextTick()
    if (messagesContainer.value) {
      messagesContainer.value.scrollTop = 0
    }
  } catch (error) {
    console.error('Failed to load chat history:', error)
  } finally {
    loadingHistory.value = false
  }
}

// 加载更多消息（加载更早的消息 - 添加到列表底部）
const loadMoreMessages = async () => {
  const sessionId = localStorage.getItem('chat_session_id')
  if (!sessionId || loadingHistory.value || !hasMore.value) return
  
  loadingHistory.value = true
  try {
    // Save current scroll position
    const container = messagesContainer.value
    const oldScrollHeight = container.scrollHeight
    const oldScrollTop = container.scrollTop
    
    const nextPage = currentPage.value + 1
    const res = await getChatHistory({
      session_id: sessionId,
      page: nextPage,
      page_size: pageSize
    })
    
    const historyData = res.data
    
    // Backend returns newest first, so just append to bottom
    const olderMessages = historyData.data.map(msg => ({
      id: msg.id,
      role: msg.role,
      content: msg.content,
      time: new Date(msg.created_at)
    }))
    
    // Append older messages to the bottom of the list
    messages.value = [...messages.value, ...olderMessages]
    
    hasMore.value = historyData.page < historyData.pages
    currentPage.value = nextPage
    
    // Maintain scroll position after appending
    await nextTick()
    const newScrollHeight = container.scrollHeight
    container.scrollTop = oldScrollTop + (newScrollHeight - oldScrollHeight)
    
  } catch (error) {
    console.error('Failed to load more messages:', error)
    ElMessage.error('加载失败')
  } finally {
    loadingHistory.value = false
  }
}

// 处理滚动事件 - 滚动到底部时自动加载更早的消息
const handleScroll = async (e) => {
  const container = e.target
  
  // Calculate distance from bottom
  const scrollBottom = container.scrollHeight - container.scrollTop - container.clientHeight
  
  // When scrolled near bottom (within 100px) and there are more messages, auto-load
  if (scrollBottom < 100 && hasMore.value && !loadingHistory.value) {
    await loadMoreMessages()
  }
}
</script>

<style scoped>
.chat-assistant-page {
  padding: 20px;
}

.chat-container {
  height: calc(100vh - 200px);
  display: flex;
  flex-direction: column;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.input-area {
  border-bottom: 1px solid #e4e7ed;
  padding: 20px;
  background-color: white;
}

.input-actions {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-top: 10px;
}

.messages-container {
  flex: 1;
  overflow-y: auto;
  padding: 20px;
  background-color: #f5f7fa;
}

.loading-more {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  padding: 10px;
  color: #909399;
  font-size: 14px;
}

.welcome-message {
  text-align: center;
  padding: 40px 0;
}

.welcome-message ul {
  text-align: left;
  margin-top: 10px;
  padding-left: 20px;
}

.welcome-message li {
  margin: 5px 0;
  color: #606266;
}

.message-item {
  display: flex;
  gap: 12px;
  margin-bottom: 20px;
  animation: fadeIn 0.3s ease-in;
}

@keyframes fadeIn {
  from {
    opacity: 0;
    transform: translateY(10px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

.user-message {
  flex-direction: row-reverse;
}

.assistant-message {
  flex-direction: row;
}

.message-content {
  max-width: 60%;
  background-color: white;
  padding: 12px 16px;
  border-radius: 8px;
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
}

.user-message .message-content {
  background-color: #409EFF;
  color: white;
}

.message-text {
  line-height: 1.6;
  white-space: pre-wrap;
  word-break: break-word;
}

.message-time {
  font-size: 12px;
  color: #909399;
  margin-top: 5px;
  text-align: right;
}

.user-message .message-time {
  color: rgba(255, 255, 255, 0.8);
}

.typing-indicator {
  display: flex;
  gap: 4px;
  padding: 8px 0;
}

.typing-indicator span {
  width: 8px;
  height: 8px;
  background-color: #909399;
  border-radius: 50%;
  animation: typing 1.4s infinite;
}

.typing-indicator span:nth-child(2) {
  animation-delay: 0.2s;
}

.typing-indicator span:nth-child(3) {
  animation-delay: 0.4s;
}

@keyframes typing {
  0%, 60%, 100% {
    transform: translateY(0);
  }
  30% {
    transform: translateY(-10px);
  }
}

.input-area {
  margin-top: 20px;
  border-top: 1px solid #e4e7ed;
  padding-top: 20px;
}

.input-actions {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-top: 10px;
}

.quick-questions {
  max-height: 200px;
  overflow-y: auto;
}
</style>
