<template>
  <div class="register-container">
    <el-card class="register-card">
      <h2>维修工人注册</h2>
      
      <el-form
        ref="formRef"
        :model="formData"
        :rules="rules"
        label-width="80px"
        class="register-form"
      >
        <el-form-item label="用户名" prop="username">
          <el-input
            v-model="formData.username"
            placeholder="请输入用户名"
          />
        </el-form-item>
        
        <el-form-item label="邮箱" prop="email">
          <el-input
            v-model="formData.email"
            placeholder="请输入邮箱"
          />
        </el-form-item>
        
        <el-form-item label="手机号" prop="phone">
          <el-input
            v-model="formData.phone"
            placeholder="请输入手机号"
          />
        </el-form-item>
        
        <el-form-item label="密码" prop="password">
          <el-input
            v-model="formData.password"
            type="password"
            placeholder="请输入密码（至少6位）"
          />
        </el-form-item>
        
        <el-form-item label="确认密码" prop="confirmPassword">
          <el-input
            v-model="formData.confirmPassword"
            type="password"
            placeholder="请再次输入密码"
          />
        </el-form-item>
        
        <el-form-item label="专长" prop="specialty">
          <el-select
            v-model="formData.specialty"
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
        
        <el-form-item label="工作区域" prop="workArea">
          <el-input
            v-model="formData.workArea"
            placeholder="例如：东区宿舍楼"
          />
        </el-form-item>
        
        <el-form-item>
          <el-button
            type="primary"
            @click="handleRegister"
            :loading="loading"
            class="register-button"
          >
            注册
          </el-button>
        </el-form-item>
        
        <div class="login-link">
          已有账号？
          <el-button link type="primary" @click="$router.push('/login')">
            立即登录
          </el-button>
        </div>
      </el-form>
    </el-card>
  </div>
</template>

<script setup>
import { ref, reactive } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { register } from '@/api/auth'

const router = useRouter()
const formRef = ref(null)
const loading = ref(false)

const formData = reactive({
  username: '',
  email: '',
  phone: '',
  password: '',
  confirmPassword: '',
  specialty: 'general',
  workArea: ''
})

const validateConfirmPassword = (rule, value, callback) => {
  if (value !== formData.password) {
    callback(new Error('两次输入的密码不一致'))
  } else {
    callback()
  }
}

const rules = {
  username: [
    { required: true, message: '请输入用户名', trigger: 'blur' },
    { min: 3, max: 20, message: '用户名长度在3到20个字符', trigger: 'blur' }
  ],
  email: [
    { required: true, message: '请输入邮箱', trigger: 'blur' },
    { type: 'email', message: '请输入正确的邮箱格式', trigger: 'blur' }
  ],
  phone: [
    { required: true, message: '请输入手机号', trigger: 'blur' },
    { pattern: /^1[3-9]\d{9}$/, message: '请输入正确的手机号', trigger: 'blur' }
  ],
  password: [
    { required: true, message: '请输入密码', trigger: 'blur' },
    { min: 6, message: '密码长度至少6位', trigger: 'blur' }
  ],
  confirmPassword: [
    { required: true, message: '请确认密码', trigger: 'blur' },
    { validator: validateConfirmPassword, trigger: 'blur' }
  ],
  specialty: [
    { required: true, message: '请选择维修专长', trigger: 'change' }
  ],
  workArea: [
    { required: true, message: '请输入工作区域', trigger: 'blur' }
  ]
}

const handleRegister = async () => {
  if (!formRef.value) return
  
  await formRef.value.validate(async (valid) => {
    if (!valid) return
    
    loading.value = true
    
    try {
      const registerData = {
        username: formData.username,
        email: formData.email,
        phone: formData.phone,
        password: REDACTED
        role: 'worker',
        profile: {
          specialty: formData.specialty,
          work_area: formData.workArea
        }
      }
      
      await register(registerData)
      
      ElMessage.success('注册成功，请登录')
      router.push('/login')
    } catch (error) {
      console.error('Register failed:', error)
    } finally {
      loading.value = false
    }
  })
}
</script>

<style scoped>
.register-container {
  display: flex;
  justify-content: center;
  align-items: center;
  min-height: 100vh;
  background-color: #fff7e6;
  padding: 20px;
}

.register-card {
  width: 500px;
}

.register-card h2 {
  text-align: center;
  margin-bottom: 30px;
  color: #d46b08;
}

.register-form {
  margin-top: 20px;
}

.register-button {
  width: 100%;
  background-color: #fa8c16;
  border-color: #fa8c16;
}

.register-button:hover {
  background-color: #faad14;
  border-color: #faad14;
}

.login-link {
  text-align: center;
  margin-top: 10px;
}
</style>
