<template>
  <el-container class="main-layout">
    <!-- Sidebar -->
    <el-aside width="200px" class="sidebar">
      <div class="sidebar-header">
        <h3>维修管理系统</h3>
      </div>
      
      <el-menu
        :default-active="activeMenu"
        router
        class="sidebar-menu"
      >
        <el-menu-item index="/">
          <el-icon><DataAnalysis /></el-icon>
          <span>工作台</span>
        </el-menu-item>
        
        <el-menu-item index="/available-orders">
          <el-icon><Bell /></el-icon>
          <span>可接工单</span>
        </el-menu-item>
        
        <el-menu-item index="/my-orders">
          <el-icon><List /></el-icon>
          <span>我的工单</span>
        </el-menu-item>
        
        <el-menu-item index="/profile">
          <el-icon><User /></el-icon>
          <span>个人信息</span>
        </el-menu-item>
        
        <el-menu-item index="/announcements">
          <el-icon><Document /></el-icon>
          <span>公告信息</span>
        </el-menu-item>
        
        <el-menu-item index="/forum">
          <el-icon><ChatLineRound /></el-icon>
          <span>技术论坛</span>
        </el-menu-item>
        
        <el-menu-item index="/resources">
          <el-icon><Document /></el-icon>
          <span>资源库</span>
        </el-menu-item>
        
        <el-menu-item @click="goToMyGuestbook">
          <el-icon><ChatDotRound /></el-icon>
          <span>留言板</span>
        </el-menu-item>
      </el-menu>
    </el-aside>

    <!-- Main Content -->
    <el-container>
      <!-- Header -->
      <el-header class="header">
        <div class="header-left">
          <span class="page-title">{{ pageTitle }}</span>
        </div>
        
        <div class="header-right">
          <el-dropdown @command="handleCommand">
            <span class="user-info">
              <el-avatar :size="32" :src="userAvatar">
                {{ userInitial }}
              </el-avatar>
              <span class="username">{{ userInfo?.username }}</span>
              <el-icon><ArrowDown /></el-icon>
            </span>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item command="profile">个人信息</el-dropdown-item>
                <el-dropdown-item command="logout" divided>退出登录</el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
        </div>
      </el-header>

      <!-- Content Area -->
      <el-main class="main-content">
        <router-view />
      </el-main>
    </el-container>
  </el-container>
</template>

<script setup>
import { computed } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import { DataAnalysis, Bell, List, User, ArrowDown, Document, ChatLineRound, ChatDotRound } from '@element-plus/icons-vue'
import { useUserStore } from '@/stores/user'

const router = useRouter()
const route = useRoute()
const userStore = useUserStore()

const activeMenu = computed(() => route.path)

const userInfo = computed(() => userStore.userInfo)

const pageTitle = computed(() => {
  const routeMap = {
    '/': '工作台',
    '/available-orders': '可接工单',
    '/my-orders': '我的工单',
    '/profile': '个人信息',
    '/announcements': '公告信息',
    '/forum': '技术论坛',
    '/resources': '资源库'
  }
  // Check if it's a guestbook route
  if (route.path.startsWith('/guestbook')) {
    return '留言板'
  }
  return routeMap[route.path] || '维修管理系统'
})

const userAvatar = computed(() => {
  return 'https://cube.elemecdn.com/0/88/03b4d395311ea50f7506db67461fejpeg.jpeg'
})

const userInitial = computed(() => {
  return userInfo.value?.username?.charAt(0)?.toUpperCase() || 'U'
})

const handleCommand = (command) => {
  if (command === 'profile') {
    router.push('/profile')
  } else if (command === 'logout') {
    userStore.logout()
    ElMessage.success('已退出登录')
    router.push('/login')
  }
}

const goToMyGuestbook = () => {
  const userId = userInfo.value?.id
  if (userId) {
    router.push(`/guestbook/${userId}`)
  }
}
</script>

<style scoped>
.main-layout {
  height: 100vh;
}

.sidebar {
  background-color: #001529;
  color: white;
}

.sidebar-header {
  height: 60px;
  display: flex;
  align-items: center;
  justify-content: center;
  background-color: #002140;
}

.sidebar-header h3 {
  color: white;
  font-size: 16px;
  margin: 0;
}

.sidebar-menu {
  border-right: none;
  background-color: #fff7e6;
}

:deep(.el-menu-item) {
  color: #8c5400;
}

:deep(.el-menu-item:hover),
:deep(.el-menu-item.is-active) {
  color: #d46b08;
  background-color: #ffe7ba;
}

.header {
  background-color: white;
  border-bottom: 1px solid #e8e8e8;
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 0 20px;
}

.page-title {
  font-size: 18px;
  font-weight: 500;
  color: #262626;
}

.user-info {
  display: flex;
  align-items: center;
  gap: 8px;
  cursor: pointer;
}

.username {
  font-size: 14px;
  color: #262626;
}

.main-content {
  background-color: #f0f2f5;
  padding: 20px;
}
</style>
