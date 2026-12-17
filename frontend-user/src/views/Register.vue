<template>
  <div class="register-container">
    <el-card class="register-card">
      <h2 class="title">校园维修系统 - 用户注册</h2>
      <el-form :model="registerForm" :rules="rules" ref="formRef">
        <el-form-item prop="username">
          <el-input v-model="registerForm.username" placeholder="用户名" size="large" />
        </el-form-item>
        <el-form-item prop="email">
          <el-input v-model="registerForm.email" placeholder="邮箱" size="large" />
        </el-form-item>
        <el-form-item prop="phone">
          <el-input v-model="registerForm.phone" placeholder="手机号" size="large" />
        </el-form-item>
        <el-form-item prop="password">
          <el-input v-model="registerForm.password" type="password" placeholder="密码" size="large" show-password />
        </el-form-item>
        <el-form-item prop="role">
          <el-select v-model="registerForm.role" placeholder="选择角色" size="large" style="width: 100%">
            <el-option label="学生" value="student" />
            <el-option label="维修工人" value="worker" />
          </el-select>
        </el-form-item>
        
        <!-- Student specific fields -->
        <template v-if="registerForm.role === 'student'">
          <el-form-item prop="student_number">
            <el-input v-model="registerForm.student_number" placeholder="学号" size="large" />
          </el-form-item>
          <el-form-item prop="college">
            <el-input v-model="registerForm.college" placeholder="学院" size="large" />
          </el-form-item>
          <el-form-item prop="major">
            <el-input v-model="registerForm.major" placeholder="专业" size="large" />
          </el-form-item>
        </template>
        
        <!-- Worker specific fields -->
        <template v-if="registerForm.role === 'worker'">
          <el-form-item prop="worker_number">
            <el-input v-model="registerForm.worker_number" placeholder="工号" size="large" />
          </el-form-item>
          <el-form-item prop="specialty">
            <el-select v-model="registerForm.specialty" placeholder="专业领域" size="large" style="width: 100%">
              <el-option label="水电" value="electric" />
              <el-option label="水管" value="water" />
              <el-option label="网络" value="network" />
              <el-option label="家具" value="furniture" />
              <el-option label="综合" value="general" />
            </el-select>
          </el-form-item>
        </template>
        
        <el-form-item>
          <el-button type="primary" size="large" style="width: 100%" :loading="loading" @click="handleRegister">
            注册
          </el-button>
        </el-form-item>
        <div class="links">
          <router-link to="/login">已有账号? 立即登录</router-link>
        </div>
      </el-form>
    </el-card>
  </div>
</template>

<script setup>
import { ref, reactive } from 'vue'
import { useRouter } from 'vue-router'
import { useUserStore } from '@/stores/user'
import { ElMessage } from 'element-plus'

const router = useRouter()
const userStore = useUserStore()
const formRef = ref(null)
const loading = ref(false)

const registerForm = reactive({
  username: '',
  email: '',
  phone: '',
  password: '',
  role: 'student',
  student_number: '',
  college: '',
  major: '',
  worker_number: '',
  specialty: 'general'
})

const rules = {
  username: [{ required: true, message: '请输入用户名', trigger: 'blur' }],
  email: [
    { required: true, message: '请输入邮箱', trigger: 'blur' },
    { type: 'email', message: '邮箱格式不正确', trigger: 'blur' }
  ],
  phone: [{ required: true, message: '请输入手机号', trigger: 'blur' }],
  password: [
    { required: true, message: '请输入密码', trigger: 'blur' },
    { min: 6, message: '密码长度至少6位', trigger: 'blur' }
  ],
  role: [{ required: true, message: '请选择角色', trigger: 'change' }]
}

const handleRegister = async () => {
  if (!formRef.value) return
  
  await formRef.value.validate(async (valid) => {
    if (valid) {
      loading.value = true
      try {
        await userStore.register(registerForm)
        ElMessage.success('注册成功，请登录')
        router.push('/login')
      } catch (error) {
        console.error('Registration failed:', error)
      } finally {
        loading.value = false
      }
    }
  })
}
</script>

<style scoped>
.register-container {
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  background-color: #F0F2F5;
  padding: 40px 0;
}

.register-card {
  width: 500px;
  padding: 20px;
}

.title {
  text-align: center;
  margin-bottom: 30px;
  color: #1890FF;
}

.links {
  text-align: center;
  margin-top: 10px;
}

.links a {
  color: #1890FF;
  text-decoration: none;
}
</style>
