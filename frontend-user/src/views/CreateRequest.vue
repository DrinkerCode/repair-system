<template>
  <div class="create-request-page">
    <el-card>
      <template #header>
        <h2>提交维修申请</h2>
      </template>

      <el-form
        ref="formRef"
        :model="formData"
        :rules="rules"
        label-width="100px"
        class="request-form"
      >
        <!-- 报修类别 -->
        <el-form-item label="报修类别" prop="category_id">
          <el-select
            v-model="formData.category_id"
            placeholder="请选择报修类别"
            style="width: 100%"
            @change="handleCategoryChange"
          >
            <el-option
              v-for="category in categories"
              :key="category.id"
              :label="category.category_name"
              :value="category.id"
            >
              <span>{{ category.icon }} {{ category.category_name }}</span>
            </el-option>
          </el-select>
        </el-form-item>

        <!-- 报修标题 -->
        <el-form-item label="报修标题" prop="title">
          <el-input
            v-model="formData.title"
            placeholder="请简要描述问题，如：宿舍空调不制冷"
            maxlength="200"
            show-word-limit
          />
        </el-form-item>

        <!-- 详细描述 -->
        <el-form-item label="详细描述" prop="description">
          <el-input
            v-model="formData.description"
            type="textarea"
            :rows="5"
            placeholder="请详细描述故障情况，包括发生时间、具体位置、故障现象等"
            maxlength="1000"
            show-word-limit
          />
        </el-form-item>

        <!-- 紧急程度 -->
        <el-form-item label="紧急程度" prop="urgency_level">
          <el-radio-group v-model="formData.urgency_level">
            <el-radio label="low">一般</el-radio>
            <el-radio label="medium">较急</el-radio>
            <el-radio label="high">紧急</el-radio>
          </el-radio-group>
          <div class="urgency-tip">
            <el-text size="small" type="info">
              紧急程度会影响工单处理优先级，请根据实际情况选择
            </el-text>
          </div>
        </el-form-item>

        <!-- 报修位置 -->
        <el-form-item label="报修位置" prop="location">
          <el-input
            v-model="formData.location"
            placeholder="请输入具体位置，如：东区宿舍3号楼502室"
          />
        </el-form-item>

        <!-- 图片上传 -->
        <el-form-item label="上传照片">
          <el-upload
            action="#"
            list-type="picture-card"
            :auto-upload="false"
            :on-change="handleImageChange"
            :on-remove="handleImageRemove"
            :file-list="imageList"
            :limit="5"
            accept="image/*"
          >
            <el-icon><Plus /></el-icon>
            <template #tip>
              <div class="el-upload__tip">
                最多上传5张图片，单张不超过5MB
              </div>
            </template>
          </el-upload>
        </el-form-item>

        <!-- 智能分类预览 -->
        <el-form-item v-if="classificationResult" label="智能分类">
          <el-alert
            :title="`预估分类：${classificationResult.category}（置信度：${(classificationResult.confidence * 100).toFixed(1)}%）`"
            type="info"
            :closable="false"
            show-icon
          />
        </el-form-item>

        <!-- 提交按钮 -->
        <el-form-item>
          <el-button type="primary" @click="submitForm" :loading="submitting">
            提交报修
          </el-button>
          <el-button @click="resetForm">重置</el-button>
        </el-form-item>
      </el-form>
    </el-card>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { Plus } from '@element-plus/icons-vue'
import { createRequest, getCategories, classifyPreview } from '@/api/repair'

const router = useRouter()
const formRef = ref(null)
const submitting = ref(false)
const categories = ref([])
const imageList = ref([])
const imageFiles = ref([])
const classificationResult = ref(null)

// 表单数据
const formData = reactive({
  category_id: null,
  title: '',
  description: '',
  urgency_level: 'medium',
  location: '',
  images: []
})

// 表单验证规则
const rules = {
  category_id: [
    { required: true, message: '请选择报修类别', trigger: 'change' }
  ],
  title: [
    { required: true, message: '请输入报修标题', trigger: 'blur' },
    { min: 5, max: 200, message: '标题长度在5到200个字符', trigger: 'blur' }
  ],
  description: [
    { required: true, message: '请输入详细描述', trigger: 'blur' },
    { min: 10, max: 1000, message: '描述长度在10到1000个字符', trigger: 'blur' }
  ],
  urgency_level: [
    { required: true, message: '请选择紧急程度', trigger: 'change' }
  ],
  location: [
    { required: true, message: '请输入报修位置', trigger: 'blur' }
  ]
}

// 加载维修类别
const loadCategories = async () => {
  try {
    const res = await getCategories()
    categories.value = res.data
  } catch (error) {
    console.error('Failed to load categories:', error)
  }
}

// 类别变化时触发智能分类预览
let classifyTimeout = null
const handleCategoryChange = () => {
  if (classifyTimeout) clearTimeout(classifyTimeout)
  
  classifyTimeout = setTimeout(async () => {
    if (formData.title && formData.description) {
      try {
        const res = await classifyPreview({
          title: formData.title,
          description: formData.description
        })
        classificationResult.value = res.data
      } catch (error) {
        console.error('Classification preview failed:', error)
      }
    }
  }, 500)
}

// 监听标题和描述变化，触发智能分类
const handleTextInput = () => {
  if (classifyTimeout) clearTimeout(classifyTimeout)
  
  classifyTimeout = setTimeout(async () => {
    if (formData.title && formData.description) {
      try {
        const res = await classifyPreview({
          title: formData.title,
          description: formData.description
        })
        classificationResult.value = res.data
      } catch (error) {
        console.error('Classification preview failed:', error)
      }
    }
  }, 800)
}

// 图片上传处理
const handleImageChange = (file, fileList) => {
  imageList.value = fileList
  imageFiles.value = fileList.map(f => f.raw).filter(Boolean)
}

const handleImageRemove = (file, fileList) => {
  imageList.value = fileList
  imageFiles.value = fileList.map(f => f.raw).filter(Boolean)
}

// 提交表单
const submitForm = async () => {
  if (!formRef.value) return
  
  await formRef.value.validate(async (valid) => {
    if (!valid) return
    
    submitting.value = true
    
    try {
      // 构建FormData
      const submitData = new FormData()
      submitData.append('category_id', formData.category_id)
      submitData.append('title', formData.title)
      submitData.append('description', formData.description)
      submitData.append('urgency_level', formData.urgency_level)
      submitData.append('location', formData.location)
      
      // 添加图片
      imageFiles.value.forEach((file, index) => {
        submitData.append(`images`, file)
      })
      
      const res = await createRequest(submitData)
      
      ElMessage.success('报修申请提交成功！')
      
      // 跳转到我的工单页面
      setTimeout(() => {
        router.push('/my-requests')
      }, 1500)
      
    } catch (error) {
      console.error('Submit failed:', error)
      ElMessage.error(error.response?.data?.message || '提交失败，请重试')
    } finally {
      submitting.value = false
    }
  })
}

// 重置表单
const resetForm = () => {
  if (formRef.value) {
    formRef.value.resetFields()
  }
  imageList.value = []
  imageFiles.value = []
  classificationResult.value = null
}

onMounted(() => {
  loadCategories()
})
</script>

<style scoped>
.create-request-page {
  padding: 20px;
}

.request-form {
  max-width: 800px;
  margin: 0 auto;
}

.urgency-tip {
  margin-top: 8px;
}

.el-upload__tip {
  color: #909399;
  font-size: 12px;
  margin-top: 8px;
}
</style>
