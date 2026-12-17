<template>
  <div class="profile">
    <el-row :gutter="20">
      <el-col :span="8">
        <el-card>
          <div class="user-info">
            <el-avatar :size="100" :src="userInfo?.avatar || ''">
              {{ userInfo?.username?.charAt(0)?.toUpperCase() }}
            </el-avatar>
            <h3>{{ userInfo?.username }}</h3>
            <p>{{ userInfo?.email }}</p>
            <el-tag type="success">{{ getRoleText(userInfo?.role) }}</el-tag>
          </div>
        </el-card>
      </el-col>

      <el-col :span="16">
        <el-card>
          <template #header>
            <span>个人信息</span>
          </template>
          <el-form ref="formRef" :model="formData" :rules="rules" label-width="100px">
            <el-form-item label="用户名">
              <el-input v-model="formData.username" disabled />
            </el-form-item>
            <el-form-item label="邮箱" prop="email">
              <el-input v-model="formData.email" />
            </el-form-item>
            <el-form-item label="当前密码" prop="old_password">
              <el-input v-model="formData.old_password" type="password" show-password placeholder="修改密码时填写" />
            </el-form-item>
            <el-form-item label="新密码" prop="new_password">
              <el-input v-model="formData.new_password" type="password" show-password placeholder="修改密码时填写" />
            </el-form-item>
            <el-form-item label="确认密码" prop="confirm_password">
              <el-input v-model="formData.confirm_password" type="password" show-password placeholder="修改密码时填写" />
            </el-form-item>
            <el-form-item>
              <el-button type="primary" @click="submitForm" :loading="submitting">保存修改</el-button>
              <el-button @click="resetForm">重置</el-button>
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
import { getAdminProfile, updateProfile, changePassword } from '@/api/auth'
import { useAuthStore } from '@/stores/auth'

const authStore = useAuthStore()
const formRef = ref(null)
const submitting = ref(false)
const userInfo = ref(null)

const formData = reactive({
  username: '',
  email: '',
  old_password: '',
  new_password: '',
  confirm_password: ''
})

const rules = {
  email: [
    { required: true, message: '请输入邮箱', trigger: 'blur' },
    { type: 'email', message: '请输入正确的邮箱格式', trigger: 'blur' }
  ],
  old_password: [
    { 
      validator: (rule, value, callback) => {
        if ((formData.new_password || formData.confirm_password) && !value) {
          callback(new Error('请输入当前密码'))
        } else {
          callback()
        }
      },
      trigger: 'blur'
    }
  ],
  new_password: [
    { 
      validator: (rule, value, callback) => {
        if (value && value.length < 6) {
          callback(new Error('密码至少6个字符'))
        } else {
          callback()
        }
      },
      trigger: 'blur'
    }
  ],
  confirm_password: [
    { 
      validator: (rule, value, callback) => {
        if (value && value !== formData.new_password) {
          callback(new Error('两次输入密码不一致'))
        } else {
          callback()
        }
      },
      trigger: 'blur'
    }
  ]
}

const loadProfile = async () => {
  try {
    const res = await getAdminProfile()
    userInfo.value = res.data
    formData.username = res.data.username
    formData.email = res.data.email
  } catch (error) {
    console.error('Failed to load profile:', error)
  }
}

const submitForm = async () => {
  if (!formRef.value) return
  
  await formRef.value.validate(async (valid) => {
    if (!valid) return
    
    submitting.value = true
    try {
      // Update profile
      await updateProfile({
        email: formData.email
      })

      // Change password if provided
      if (formData.old_password && formData.new_password) {
        await changePassword({
          old_password: formData.old_password,
          new_password: formData.new_password
        })
        ElMessage.success('密码修改成功，请重新登录')
        authStore.logout()
        setTimeout(() => {
          window.location.href = '/login'
        }, 1500)
      } else {
        ElMessage.success('保存成功')
        loadProfile()
      }
    } catch (error) {
      console.error('Submit failed:', error)
    } finally {
      submitting.value = false
    }
  })
}

const resetForm = () => {
  formData.old_password = ''
  formData.new_password = ''
  formData.confirm_password = ''
  if (formRef.value) {
    formRef.value.clearValidate()
  }
}

const getRoleText = (role) => {
  const map = {
    admin: '管理员',
    student: '学生',
    worker: '工人'
  }
  return map[role] || role
}

onMounted(() => {
  loadProfile()
})
</script>

<style scoped>
.user-info {
  text-align: center;
  padding: 20px 0;
}

.user-info h3 {
  margin: 15px 0 5px;
}

.user-info p {
  color: #999;
  margin-bottom: 10px;
}
</style>
