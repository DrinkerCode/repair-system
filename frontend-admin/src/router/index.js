import { createRouter, createWebHistory } from 'vue-router'

const routes = [
  {
    path: '/login',
    name: 'Login',
    component: () => import('@/views/Login.vue'),
    meta: { requiresAuth: false }
  },
  {
    path: '/register',
    name: 'Register',
    component: () => import('@/views/Register.vue'),
    meta: { requiresAuth: false }
  },
  {
    path: '/',
    component: () => import('@/components/Layout/AdminLayout.vue'),
    redirect: '/dashboard',
    meta: { requiresAuth: true },
    children: [
      {
        path: 'dashboard',
        name: 'Dashboard',
        component: () => import('@/views/Dashboard.vue'),
        meta: { title: '仪表盘' }
      },
      // User Management
      {
        path: 'users',
        name: 'UserList',
        component: () => import('@/views/User/UserList.vue'),
        meta: { title: '用户管理' }
      },
      {
        path: 'students',
        name: 'StudentList',
        component: () => import('@/views/User/StudentList.vue'),
        meta: { title: '学生管理' }
      },
      {
        path: 'workers',
        name: 'WorkerList',
        component: () => import('@/views/User/WorkerList.vue'),
        meta: { title: '工人管理' }
      },
      // Request Management
      {
        path: 'requests',
        name: 'RequestList',
        component: () => import('@/views/Request/RequestList.vue'),
        meta: { title: '报修工单' }
      },
      {
        path: 'requests/:id',
        name: 'RequestDetail',
        component: () => import('@/views/Request/RequestDetail.vue'),
        meta: { title: '工单详情' }
      },
      // Category Management
      {
        path: 'categories',
        name: 'CategoryList',
        component: () => import('@/views/Category/CategoryList.vue'),
        meta: { title: '维修类别' }
      },
      // Equipment Management
      {
        path: 'equipment',
        name: 'EquipmentList',
        component: () => import('@/views/Equipment/EquipmentList.vue'),
        meta: { title: '设备台账' }
      },
      {
        path: 'equipment/:id',
        name: 'EquipmentDetail',
        component: () => import('@/views/Equipment/EquipmentDetail.vue'),
        meta: { title: '设备详情' }
      },
      {
        path: 'equipment-maintenance',
        name: 'MaintenanceList',
        component: () => import('@/views/Equipment/MaintenanceList.vue'),
        meta: { title: '设备维修' }
      },
      {
        path: 'equipment-maintenance/:id',
        name: 'MaintenanceDetail',
        component: () => import('@/views/Equipment/MaintenanceDetail.vue'),
        meta: { title: '维修详情' }
      },
      // Inventory Management
      {
        path: 'inventory',
        name: 'PartsList',
        component: () => import('@/views/Inventory/PartsList.vue'),
        meta: { title: '配件库存' }
      },
      {
        path: 'inventory/alerts',
        name: 'StockAlert',
        component: () => import('@/views/Inventory/StockAlert.vue'),
        meta: { title: '库存预警' }
      },
      {
        path: 'inventory/transactions',
        name: 'TransactionList',
        component: () => import('@/views/Inventory/TransactionList.vue'),
        meta: { title: '库存流水' }
      },
      // Forum Management
      {
        path: 'forum',
        name: 'ForumManagement',
        component: () => import('@/views/Forum/ForumManagement.vue'),
        meta: { title: '论坛管理' }
      },
      // Guestbook Management
      {
        path: 'guestbook',
        name: 'GuestbookManagement',
        component: () => import('@/views/Guestbook/GuestbookManagement.vue'),
        meta: { title: '留言管理' }
      },
      // System Management
      {
        path: 'announcements',
        name: 'AnnouncementList',
        component: () => import('@/views/System/AnnouncementList.vue'),
        meta: { title: '公告管理' }
      },
      {
        path: 'area-zones',
        name: 'AreaZoneList',
        component: () => import('@/views/System/AreaZoneList.vue'),
        meta: { title: '区域管理' }
      },
      {
        path: 'statistics',
        name: 'Statistics',
        component: () => import('@/views/System/Statistics.vue'),
        meta: { title: '数据统计' }
      },
      {
        path: 'configs',
        name: 'ConfigList',
        component: () => import('@/views/System/ConfigList.vue'),
        meta: { title: '系统配置' }
      },
      {
        path: 'logs',
        name: 'OperationLog',
        component: () => import('@/views/System/OperationLog.vue'),
        meta: { title: '操作日志' }
      },
      // Spark Analysis
      {
        path: 'spark-analysis',
        name: 'SparkAnalysis',
        component: () => import('@/views/SparkAnalysis.vue'),
        meta: { title: 'Spark离线分析' }
      },
      // Profile
      {
        path: 'profile',
        name: 'Profile',
        component: () => import('@/views/Profile.vue'),
        meta: { title: '个人中心' }
      }
    ]
  }
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

router.beforeEach((to, from, next) => {
  const token = localStorage.getItem('admin_token')
  if (to.meta.requiresAuth && !token) {
    next('/login')
  } else if (to.path === '/login' && token) {
    next('/')
  } else {
    next()
  }
})

export default router
