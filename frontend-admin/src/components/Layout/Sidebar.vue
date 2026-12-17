<template>
  <div class="logo">
    <h2>校园维修管理系统</h2>
  </div>
  <el-menu
    :default-active="activeMenu"
    background-color="#001529"
    text-color="#fff"
    active-text-color="#fa8c16"
    router
  >
    <el-menu-item index="/dashboard">
      <el-icon><Odometer /></el-icon>
      <span>仪表盘</span>
    </el-menu-item>
    
    <el-sub-menu index="user">
      <template #title>
        <el-icon><User /></el-icon>
        <span>用户管理</span>
      </template>
      <el-menu-item index="/users">用户列表</el-menu-item>
      <el-menu-item index="/students">学生管理</el-menu-item>
      <el-menu-item index="/workers">工人管理</el-menu-item>
    </el-sub-menu>
    
    <el-menu-item index="/requests">
      <el-icon><Document /></el-icon>
      <span>报修工单</span>
    </el-menu-item>
    
    <el-menu-item index="/categories">
      <el-icon><Collection /></el-icon>
      <span>维修类别</span>
    </el-menu-item>
    
    <el-sub-menu index="equipment">
      <template #title>
        <el-icon><Monitor /></el-icon>
        <span>设备资产</span>
      </template>
      <el-menu-item index="/equipment">设备台账</el-menu-item>
      <el-menu-item index="/equipment-maintenance">设备维修</el-menu-item>
    </el-sub-menu>
    
    <el-sub-menu index="inventory">
      <template #title>
        <el-icon><Box /></el-icon>
        <span>库存管理</span>
      </template>
      <el-menu-item index="/inventory">配件库存</el-menu-item>
      <el-menu-item index="/inventory/alerts">库存预警</el-menu-item>
      <el-menu-item index="/inventory/transactions">库存流水</el-menu-item>
    </el-sub-menu>
    
    <el-sub-menu index="forum">
      <template #title>
        <el-icon><ChatLineRound /></el-icon>
        <span>论坛管理</span>
      </template>
      <el-menu-item index="/forum">帖子与资源</el-menu-item>
    </el-sub-menu>
    
    <el-menu-item index="/guestbook">
      <el-icon><ChatDotRound /></el-icon>
      <span>留言管理</span>
    </el-menu-item>
    
    <el-sub-menu index="system">
      <template #title>
        <el-icon><Setting /></el-icon>
        <span>系统管理</span>
      </template>
      <el-menu-item index="/announcements">公告管理</el-menu-item>
      <el-menu-item index="/area-zones">区域管理</el-menu-item>
      <el-menu-item index="/statistics">数据统计</el-menu-item>
      <el-menu-item index="/spark-analysis">Spark离线分析</el-menu-item>
      <el-menu-item index="/configs">系统配置</el-menu-item>
      <el-menu-item index="/logs">操作日志</el-menu-item>
    </el-sub-menu>
    
    <el-menu-item index="/profile">
      <el-icon><Avatar /></el-icon>
      <span>个人中心</span>
    </el-menu-item>
  </el-menu>
</template>

<script setup>
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import {
  Odometer, User, Document, Collection, Monitor,
  Box, Setting, Avatar, ChatLineRound, ChatDotRound
} from '@element-plus/icons-vue'

const route = useRoute()
const activeMenu = computed(() => route.path)
</script>

<style scoped>
.logo {
  height: 60px;
  display: flex;
  align-items: center;
  justify-content: center;
  background-color: #002140;
  color: #fff;
}

.logo h2 {
  font-size: 16px;
  margin: 0;
}
</style>
