<template>
  <div class="profile-page">
    <el-row :gutter="20">
      <!-- 左侧：个人信息卡片 -->
      <el-col :span="8">
        <el-card>
          <div class="profile-header">
            <el-avatar :size="100" :src="userInfo.avatar || defaultAvatar">
              {{ userInfo.username?.charAt(0).toUpperCase() }}
            </el-avatar>
            <h3>{{ userInfo.username }}</h3>
            <p class="role-tag">{{ getRoleText(userInfo.role) }}</p>
          </div>
          
          <el-divider />
          
          <div class="profile-stats">
            <div class="stat-item">
              <div class="stat-value">{{ stats.totalRequests }}</div>
              <div class="stat-label">总报修数</div>
            </div>
            <div class="stat-item">
              <div class="stat-value">{{ stats.completedRequests }}</div>
              <div class="stat-label">已完成</div>
            </div>
            <div class="stat-item">
              <div class="stat-value">{{ stats.pendingRequests }}</div>
              <div class="stat-label">待处理</div>
            </div>
          </div>
        </el-card>
      </el-col>

      <!-- 右侧：信息编辑 -->
      <el-col :span="16">
        <el-card>
          <template #header>
            <div class="card-header">
              <h3>个人信息</h3>
              <el-button type="primary" @click="handleEdit" v-if="!editing">
                编辑资料
              </el-button>
              <div v-else>
                <el-button @click="cancelEdit">取消</el-button>
                <el-button type="primary" @click="saveProfile" :loading="saving">
                  保存
                </el-button>
              </div>
            </div>
          </template>

          <el-form
            ref="formRef"
            :model="formData"
            :rules="rules"
            label-width="100px"
            :disabled="!editing"
          >
            <el-form-item label="用户名">
              <el-input v-model="formData.username" disabled />
            </el-form-item>

            <el-form-item label="邮箱" prop="email">
              <el-input v-model="formData.email" />
            </el-form-item>

            <el-form-item label="手机号" prop="phone">
              <el-input v-model="formData.phone" />
            </el-form-item>

            <!-- 学生专属字段 -->
            <template v-if="userInfo.role === 'student'">
              <el-form-item label="学号">
                <el-input v-model="formData.student_number" />
              </el-form-item>
              <el-form-item label="学院">
                <el-input v-model="formData.college" />
              </el-form-item>
              <el-form-item label="专业">
                <el-input v-model="formData.major" />
              </el-form-item>
              <el-form-item label="宿舍楼">
                <el-input v-model="formData.dormitory_building" />
              </el-form-item>
              <el-form-item label="宿舍房间">
                <el-input v-model="formData.dormitory_room" />
              </el-form-item>
            </template>
          </el-form>
        </el-card>

        <!-- 修改密码 -->
        <el-card style="margin-top: 20px">
          <template #header>
            <h3>修改密码</h3>
          </template>

          <el-form
            ref="passwordFormRef"
            :model="passwordForm"
            :rules="passwordRules"
            label-width="100px"
          >
            <el-form-item label="当前密码" prop="old_password">
              <el-input
                v-model="passwordForm.old_password"
                type="password"
                show-password
              />
            </el-form-item>

            <el-form-item label="新密码" prop="new_password">
              <el-input
                v-model="passwordForm.new_password"
                type="password"
                show-password
              />
            </el-form-item>

            <el-form-item label="确认密码" prop="confirm_password">
              <el-input
                v-model="passwordForm.confirm_password"
                type="password"
                show-password
              />
            </el-form-item>

            <el-form-item>
              <el-button type="primary" @click="handleChangePassword" :loading="changingPassword">
                修改密码
              </el-button>
            </el-form-item>
          </el-form>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { getProfile, updateProfile, changePassword } from '@/api/auth'
import { getRequestsStats } from '@/api/repair'

const formRef = ref(null)
const passwordFormRef = ref(null)
const editing = ref(false)
const saving = ref(false)
const changingPassword = ref(false)
const userInfo = ref({})
const stats = ref({
  totalRequests: 0,
  completedRequests: 0,
  pendingRequests: 0
})

const defaultAvatar = 'https://cube.elemecdn.com/3/7c/3ea6beec64369c2642b92c6726f1epng.png'

const formData = reactive({
  username: '',
  email: '',
  phone: '',
  student_number: '',
  college: '',
  major: '',
  dormitory_building: '',
  dormitory_room: ''
})

const passwordForm = reactive({
  old_password: '',
  new_password: '',
  confirm_password: ''
})

const rules = {
  email: [
    { required: true, message: '请输入邮箱', trigger: 'blur' },
    { type: 'email', message: '请输入正确的邮箱格式', trigger: 'blur' }
  ],
  phone: [
    { required: true, message: '请输入手机号', trigger: 'blur' },
    { pattern: /^1[3-9]\d{9}$/, message: '请输入正确的手机号', trigger: 'blur' }
  ]
}

const passwordRules = {
  old_password: [
    { required: true, message: '请输入当前密码', trigger: 'blur' }
  ],
  new_password: [
    { required: true, message: '请输入新密码', trigger: 'blur' },
    { min: 6, max: 20, message: '密码长度在6到20个字符', trigger: 'blur' }
  ],
  confirm_password: [
    { required: true, message: '请确认新密码', trigger: 'blur' },
    {
      validator: (rule, value, callback) => {
        if (value !== passwordForm.new_password) {
          callback(new Error('两次输入的密码不一致'))
        } else {
          callback()
        }
      },
      trigger: 'blur'
    }
  ]
}

// 加载用户信息
const loadProfile = async () => {
  try {
    const res = await getProfile()
    // Backend returns user data directly in res.data, with profile nested inside
    userInfo.value = res.data
    
    // 填充表单数据
    Object.assign(formData, {
      username: res.data.username,
      email: res.data.email,
      phone: res.data.phone,
      ...(res.data.profile || {})
    })
  } catch (error) {
    console.error('Failed to load profile:', error)
    ElMessage.error('加载个人信息失败')
  }
}

// 加载统计数据
const loadStats = async () => {
  try {
    const res = await getRequestsStats()
    stats.value = {
      totalRequests: res.data.total,
      completedRequests: res.data.completed,
      pendingRequests: res.data.pending
    }
  } catch (error) {
    console.error('Failed to load stats:', error)
  }
}

// 开始编辑
const handleEdit = () => {
  editing.value = true
}

// 取消编辑
const cancelEdit = () => {
  editing.value = false
  loadProfile() // 重新加载原始数据
}

// 保存个人信息
const saveProfile = async () => {
  if (!formRef.value) return
  
  await formRef.value.validate(async (valid) => {
    if (!valid) return
    
    saving.value = true
    
    try {
      // Structure the data properly for backend
      const updateData = {
        email: formData.email,
        phone: formData.phone
      }
      
      // Add profile data nested under 'profile' key
      if (userInfo.value.role === 'student') {
        updateData.profile = {
          college: formData.college,
          major: formData.major,
          dormitory_building: formData.dormitory_building,
          dormitory_room: formData.dormitory_room
        }
      } else if (userInfo.value.role === 'worker') {
        updateData.profile = {
          specialty: formData.specialty,
          work_area: formData.work_area
        }
      }
      
      await updateProfile(updateData)
      ElMessage.success('保存成功')
      editing.value = false
      loadProfile()
    } catch (error) {
      console.error('Update failed:', error)
      ElMessage.error(error.response?.data?.message || '保存失败')
    } finally {
      saving.value = false
    }
  })
}

// 修改密码
const handleChangePassword = async () => {
  if (!passwordFormRef.value) return
  
  await passwordFormRef.value.validate(async (valid) => {
    if (!valid) return
    
    changingPassword.value = true
    
    try {
      await changePassword({
        old_password: passwordForm.old_password,
        new_password: passwordForm.new_password
      })
      
      ElMessage.success('密码修改成功，请重新登录')
      
      // 清空表单
      passwordForm.old_password = ''
      passwordForm.new_password = ''
      passwordForm.confirm_password = ''
      
      // 延迟跳转到登录页
      setTimeout(() => {
        window.location.href = '/login'
      }, 1500)
      
    } catch (error) {
      console.error('Change password failed:', error)
      ElMessage.error(error.response?.data?.message || '修改失败')
    } finally {
      changingPassword.value = false
    }
  })
}

// 获取角色文本
const getRoleText = (role) => {
  const map = {
    student: '学生',
    worker: '维修工人',
    admin: '管理员'
  }
  return map[role] || role
}

onMounted(() => {
  loadProfile()
  loadStats()
})
</script>

<style scoped>
.profile-page {
  padding: 20px;
}

.profile-header {
  text-align: center;
  padding: 20px 0;
}

.profile-header h3 {
  margin: 15px 0 5px;
  color: #303133;
}

.role-tag {
  color: #909399;
  font-size: 14px;
  margin: 0;
}

.profile-stats {
  display: flex;
  justify-content: space-around;
  padding: 20px 0;
}

.stat-item {
  text-align: center;
}

.stat-value {
  font-size: 24px;
  font-weight: bold;
  color: #409EFF;
  margin-bottom: 5px;
}

.stat-label {
  font-size: 12px;
  color: #909399;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}
</style>
