<template>
  <el-container class="layout-container">
    <el-aside width="200px" class="sidebar">
      <div class="logo">
        <h3>校园维修系统</h3>
      </div>
      <el-menu
        :default-active="activeMenu"
        router
        background-color="#001529"
        text-color="#fff"
        active-text-color="#1890FF"
      >
        <el-menu-item index="/dashboard">
          <span>数据看板</span>
        </el-menu-item>
        <el-menu-item index="/create-request">
          <span>提交报修</span>
        </el-menu-item>
        <el-menu-item index="/my-requests">
          <span>我的工单</span>
        </el-menu-item>
        <el-menu-item index="/chat">
          <span>智能助手</span>
        </el-menu-item>
        <el-menu-item index="/notifications">
          <span>消息通知</span>
        </el-menu-item>
        <el-menu-item index="/announcements">
          <span>公告信息</span>
        </el-menu-item>
        <el-menu-item @click="goToMyGuestbook">
          <span>留言板</span>
        </el-menu-item>
        <el-menu-item index="/profile">
          <span>个人中心</span>
        </el-menu-item>
      </el-menu>
    </el-aside>
    
    <el-container>
      <el-header class="header">
        <div class="header-left">
          <span class="welcome-text">欢迎, {{ userStore.userInfo?.username }}</span>
        </div>
        <div class="header-right">
          <el-badge :value="unreadCount" :hidden="unreadCount === 0">
            <el-button type="text" @click="$router.push('/notifications')">
              消息
            </el-button>
          </el-badge>
          <el-dropdown @command="handleCommand">
            <span class="user-dropdown">
              {{ userStore.userInfo?.username }}
              <el-icon><arrow-down /></el-icon>
            </span>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item command="profile">个人中心</el-dropdown-item>
                <el-dropdown-item command="logout" divided>退出登录</el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
        </div>
      </el-header>
      
      <el-main class="main-content">
        <router-view />
      </el-main>
    </el-container>
  </el-container>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useUserStore } from '@/stores/user'
import { ArrowDown } from '@element-plus/icons-vue'
import { ElMessageBox } from 'element-plus'

const route = useRoute()
const router = useRouter()
const userStore = useUserStore()

const activeMenu = computed(() => route.path)
const unreadCount = ref(0)

const handleCommand = (command) => {
  if (command === 'logout') {
    ElMessageBox.confirm('确定要退出登录吗?', '提示', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning'
    }).then(() => {
      userStore.logout()
      router.push('/login')
    })
  } else if (command === 'profile') {
    router.push('/profile')
  }
}

const goToMyGuestbook = () => {
  const userId = userStore.userInfo?.id
  if (userId) {
    router.push(`/guestbook/${userId}`)
  }
}

onMounted(async () => {
  if (!userStore.userInfo) {
    await userStore.fetchProfile()
  }
})
</script>

<style scoped>
.layout-container {
  height: 100vh;
}

.sidebar {
  background-color: #001529;
  color: white;
}

.logo {
  height: 60px;
  display: flex;
  align-items: center;
  justify-content: center;
  background-color: #002140;
}

.logo h3 {
  color: white;
  margin: 0;
  font-size: 16px;
}

.header {
  background-color: white;
  border-bottom: 1px solid #e8e8e8;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 24px;
}

.welcome-text {
  color: #262626;
}

.header-right {
  display: flex;
  align-items: center;
  gap: 16px;
}

.user-dropdown {
  cursor: pointer;
  color: #262626;
  display: flex;
  align-items: center;
  gap: 4px;
}

.main-content {
  background-color: #F0F2F5;
  padding: 24px;
}
</style>
