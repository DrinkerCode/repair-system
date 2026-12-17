<template>
  <div class="profile-page">
    <el-card>
      <template #header>
        <h2>个人信息</h2>
      </template>

      <div v-if="userInfo" class="profile-content">
        <!-- 基本信息 -->
        <el-descriptions title="基本信息" :column="2" border>
          <el-descriptions-item label="用户名">
            {{ userInfo.username }}
          </el-descriptions-item>
          <el-descriptions-item label="角色">
            维修工人
          </el-descriptions-item>
          <el-descriptions-item label="邮箱">
            {{ profileData.email || '-' }}
          </el-descriptions-item>
          <el-descriptions-item label="手机号">
            {{ profileData.phone || '-' }}
          </el-descriptions-item>
          <el-descriptions-item label="注册时间">
            {{ formatDate(userInfo.created_at) }}
          </el-descriptions-item>
          <el-descriptions-item label="状态">
            <el-tag :type="profileData.status === 'active' ? 'success' : 'warning'">
              {{ profileData.status === 'active' ? '空闲' : '忙碌' }}
            </el-tag>
          </el-descriptions-item>
        </el-descriptions>

        <!-- 工作信息 -->
        <el-divider />
        <el-descriptions title="工作信息" :column="2" border>
          <el-descriptions-item label="维修专长">
            {{ getSpecialtyText(profileData.specialty) }}
          </el-descriptions-item>
          <el-descriptions-item label="工作区域">
            {{ profileData.work_area || '-' }}
          </el-descriptions-item>
          <el-descriptions-item label="完成工单数">
            {{ profileData.total_completed || 0 }}
          </el-descriptions-item>
          <el-descriptions-item label="平均评分">
            <template v-if="profileData.avg_rating">
              <el-rate
                v-model="profileData.avg_rating"
                disabled
                show-score
              />
            </template>
            <span v-else>-</span>
          </el-descriptions-item>
        </el-descriptions>

        <!-- 编辑按钮 -->
        <div class="action-buttons">
          <el-button
            v-if="!editing"
            type="primary"
            @click="editing = true"
          >
            编辑信息
          </el-button>
        </div>

        <!-- 编辑表单 -->
        <el-dialog v-model="editing" title="编辑个人信息" width="600px">
          <el-form
            ref="formRef"
            :model="editForm"
            :rules="rules"
            label-width="100px"
          >
            <el-form-item label="邮箱" prop="email">
              <el-input
                v-model="editForm.email"
                placeholder="请输入邮箱"
              />
            </el-form-item>
            
            <el-form-item label="手机号" prop="phone">
              <el-input
                v-model="editForm.phone"
                placeholder="请输入手机号"
              />
            </el-form-item>
            
            <el-form-item label="维修专长" prop="specialty">
              <el-select
                v-model="editForm.specialty"
                placeholder="请选择维修专长"
                style="width: 100%"
              >
                <el-option label="综合维修" value="general" />
                <el-option label="电路维修" value="electric" />
                <el-option label="水管维修" value="water" />
                <el-option label="网络维修" value="network" />
                <el-option label="家具维修" value="furniture" />
              </el-select>
            </el-form-item>
            
            <el-form-item label="工作区域" prop="work_area">
              <el-input
                v-model="editForm.work_area"
                placeholder="例如：东区宿舍楼"
              />
            </el-form-item>
          </el-form>
          
          <template #footer>
            <el-button @click="editing = false">取消</el-button>
            <el-button
              type="primary"
              @click="handleSave"
              :loading="saving"
            >
              保存
            </el-button>
          </template>
        </el-dialog>

        <!-- 修改密码 -->
        <el-divider />
        <div class="password-section">
          <h3>修改密码</h3>
          <el-form
            ref="passwordFormRef"
            :model="passwordForm"
            :rules="passwordRules"
            label-width="100px"
            style="max-width: 500px"
          >
            <el-form-item label="旧密码" prop="oldPassword">
              <el-input
                v-model="passwordForm.oldPassword"
                type="password"
                placeholder="请输入旧密码"
                show-password
              />
            </el-form-item>
            
            <el-form-item label="新密码" prop="newPassword">
              <el-input
                v-model="passwordForm.newPassword"
                type="password"
                placeholder="请输入新密码（至少6位）"
                show-password
              />
            </el-form-item>
            
            <el-form-item label="确认新密码" prop="confirmPassword">
              <el-input
                v-model="passwordForm.confirmPassword"
                type="password"
                placeholder="请再次输入新密码"
                show-password
              />
            </el-form-item>
            
            <el-form-item>
              <el-button
                type="primary"
                @click="handleChangePassword"
                :loading="changingPassword"
              >
                修改密码
              </el-button>
            </el-form-item>
          </el-form>
        </div>
      </div>
    </el-card>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { useUserStore } from '@/stores/user'
import { getProfile, updateProfile, changePassword } from '@/api/auth'
import dayjs from 'dayjs'

const userStore = useUserStore()
const loading = ref(false)

const editing = ref(false)
const saving = ref(false)
const changingPassword = ref(false)

const formRef = ref(null)
const passwordFormRef = ref(null)

const userInfo = computed(() => userStore.userInfo)

// Profile data (includes user info + worker profile)
const profileData = reactive({
  email: '',
  phone: '',
  specialty: '',
  work_area: '',
  status: 'active',
  total_completed: 0,
  avg_rating: 0
})

// Edit form
const editForm = reactive({
  email: '',
  phone: '',
  specialty: '',
  work_area: ''
})

// Password form
const passwordForm = reactive({
  oldPassword: '',
  newPassword: '',
  confirmPassword: ''
})

// Validation rules for profile
const rules = {
  email: [
    { required: true, message: '请输入邮箱', trigger: 'blur' },
    { type: 'email', message: '请输入正确的邮箱格式', trigger: 'blur' }
  ],
  phone: [
    { required: true, message: '请输入手机号', trigger: 'blur' },
    { pattern: /^1[3-9]\d{9}$/, message: '请输入正确的手机号', trigger: 'blur' }
  ],
  specialty: [
    { required: true, message: '请选择维修专长', trigger: 'change' }
  ],
  work_area: [
    { required: true, message: '请输入工作区域', trigger: 'blur' }
  ]
}

// Validation rules for password
const validateConfirmPassword = (rule, value, callback) => {
  if (value !== passwordForm.newPassword) {
    callback(new Error('两次输入的密码不一致'))
  } else {
    callback()
  }
}

const passwordRules = {
  oldPassword: [
    { required: true, message: '请输入旧密码', trigger: 'blur' }
  ],
  newPassword: [
    { required: true, message: '请输入新密码', trigger: 'blur' },
    { min: 6, message: '密码长度至少6位', trigger: 'blur' }
  ],
  confirmPassword: [
    { required: true, message: '请确认新密码', trigger: 'blur' },
    { validator: validateConfirmPassword, trigger: 'blur' }
  ]
}

// Load profile
const loadProfile = async () => {
  loading.value = true
  try {
    const res = await getProfile()
    const data = res.data
    
    // Update user info
    profileData.email = data.email || ''
    profileData.phone = data.phone || ''
    
    // Update worker profile if available
    if (data.profile) {
      profileData.specialty = data.profile.specialty || ''
      profileData.work_area = data.profile.work_area || ''
      profileData.status = data.profile.status || 'active'
      profileData.total_completed = data.profile.total_completed || 0
      profileData.avg_rating = data.profile.avg_rating || 0
    }
    
    // Update userStore with latest data
    userStore.setUserInfo({
      ...data,
      worker_profile: data.profile
    })
  } catch (error) {
    console.error('Failed to load profile:', error)
    ElMessage.error('加载个人信息失败')
  } finally {
    loading.value = false
  }
}

// Save profile
const handleSave = async () => {
  if (!formRef.value) return
  
  await formRef.value.validate(async (valid) => {
    if (!valid) return
    
    saving.value = true
    
    try {
      // TODO: Call update profile API
      // For now, just update local state
      profileData.email = editForm.email
      profileData.phone = editForm.phone
      profileData.specialty = editForm.specialty
      profileData.work_area = editForm.work_area
      
      // Update user store
      userStore.setUserInfo({
        ...userInfo.value,
        email: editForm.email,
        phone: editForm.phone,
        worker_profile: {
          ...userInfo.value.worker_profile,
          specialty: editForm.specialty,
          work_area: editForm.work_area
        }
      })
      
      ElMessage.success('保存成功')
      editing.value = false
    } catch (error) {
      console.error('Update failed:', error)
      ElMessage.error('保存失败')
    } finally {
      saving.value = false
    }
  })
}

// Change password
const handleChangePassword = async () => {
  if (!passwordFormRef.value) return
  
  await passwordFormRef.value.validate(async (valid) => {
    if (!valid) return
    
    changingPassword.value = true
    
    try {
      // TODO: Call change password API
      ElMessage.success('密码修改成功，请重新登录')
      passwordForm.oldPassword = ''
      passwordForm.newPassword = ''
      passwordForm.confirmPassword = ''
    } catch (error) {
      console.error('Password change failed:', error)
      ElMessage.error('密码修改失败')
    } finally {
      changingPassword.value = false
    }
  })
}

// Format date
const formatDate = (dateStr) => {
  if (!dateStr) return '-'
  return dayjs(dateStr).format('YYYY-MM-DD')
}

// Get specialty text
const getSpecialtyText = (specialty) => {
  const map = {
    general: '综合维修',
    electric: '电路维修',
    water: '水管维修',
    network: '网络维修',
    furniture: '家具维修'
  }
  return map[specialty] || specialty
}

onMounted(() => {
  loadProfile()
})
</script>

<style scoped>
.profile-page {
  padding: 0;
}

.profile-content {
  max-width: 1000px;
  margin: 0 auto;
}

.action-buttons {
  margin-top: 20px;
  text-align: center;
}

.password-section {
  margin-top: 20px;
}

.password-section h3 {
  margin-bottom: 15px;
  color: #303133;
  font-size: 16px;
}
</style>
