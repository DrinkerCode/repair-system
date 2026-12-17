<template>
  <div class="student-list">
    <!-- Search Form -->
    <el-card class="search-card">
      <el-form :inline="true" :model="searchForm">
        <el-form-item label="学号">
          <el-input v-model="searchForm.student_number" placeholder="请输入" clearable />
        </el-form-item>
        <el-form-item label="用户名">
          <el-input v-model="searchForm.username" placeholder="请输入" clearable />
        </el-form-item>
        <el-form-item label="学院">
          <el-input v-model="searchForm.college" placeholder="请输入" clearable />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="loadStudents">查询</el-button>
          <el-button @click="resetSearch">重置</el-button>
          <el-button type="success" @click="showAddDialog">新增学生</el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <!-- Student Table -->
    <el-card class="table-card">
      <el-table :data="studentList" stripe v-loading="loading">
        <el-table-column prop="id" label="ID" width="80" />
        <el-table-column prop="student_number" label="学号" width="150" />
        <el-table-column prop="username" label="用户名" width="120" />
        <el-table-column prop="college" label="学院" width="150" />
        <el-table-column prop="major" label="专业" width="150" />
        <el-table-column prop="dormitory_building" label="宿舍楼" width="100" />
        <el-table-column prop="dormitory_room" label="宿舍号" width="100" />
        <el-table-column prop="phone" label="联系电话" width="130" />
        <el-table-column label="操作" width="200" fixed="right">
          <template #default="{ row }">
            <el-button size="small" type="primary" @click="editStudent(row)">编辑</el-button>
            <el-button size="small" type="danger" @click="deleteStudentConfirm(row.id)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>

      <!-- Pagination -->
      <el-pagination
        v-model:current-page="pagination.page"
        v-model:page-size="pagination.page_size"
        :total="pagination.total"
        layout="total, prev, pager, next"
        @current-change="loadStudents"
        style="margin-top: 20px; justify-content: flex-end;"
      />
    </el-card>

    <!-- Add/Edit Dialog -->
    <el-dialog v-model="dialogVisible" :title="dialogTitle" width="600px">
      <el-form ref="formRef" :model="formData" :rules="rules" label-width="100px">
        <el-form-item label="用户ID" prop="user_id">
          <el-input-number v-model="formData.user_id" :min="1" style="width: 100%" />
        </el-form-item>
        <el-form-item label="学号" prop="student_number">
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
        <el-form-item label="宿舍号">
          <el-input v-model="formData.dormitory_room" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" @click="submitForm" :loading="submitting">确定</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { getStudents, createStudent, updateStudent, deleteStudent } from '@/api/admin'

const loading = ref(false)
const submitting = ref(false)
const studentList = ref([])
const dialogVisible = ref(false)
const dialogTitle = ref('新增学生')
const isEdit = ref(false)
const formRef = ref(null)

const searchForm = reactive({
  student_number: '',
  username: '',
  college: ''
})

const pagination = reactive({
  page: 1,
  page_size: 10,
  total: 0
})

const formData = reactive({
  id: null,
  user_id: null,
  student_number: '',
  college: '',
  major: '',
  dormitory_building: '',
  dormitory_room: ''
})

const rules = {
  user_id: [
    { required: true, message: '请输入用户ID', trigger: 'blur' }
  ],
  student_number: [
    { required: true, message: '请输入学号', trigger: 'blur' }
  ]
}

const loadStudents = async () => {
  loading.value = true
  try {
    const params = {
      ...searchForm,
      page: pagination.page,
      page_size: pagination.page_size
    }
    const res = await getStudents(params)
    studentList.value = res.data.students || []
    pagination.total = res.data.total || 0
  } catch (error) {
    console.error('Failed to load students:', error)
  } finally {
    loading.value = false
  }
}

const resetSearch = () => {
  Object.keys(searchForm).forEach(key => searchForm[key] = '')
  pagination.page = 1
  loadStudents()
}

const showAddDialog = () => {
  isEdit.value = false
  dialogTitle.value = '新增学生'
  resetForm()
  dialogVisible.value = true
}

const editStudent = (row) => {
  isEdit.value = true
  dialogTitle.value = '编辑学生'
  Object.assign(formData, row)
  dialogVisible.value = true
}

const submitForm = async () => {
  if (!formRef.value) return
  
  await formRef.value.validate(async (valid) => {
    if (!valid) return
    
    submitting.value = true
    try {
      if (isEdit.value) {
        await updateStudent(formData.id, formData)
        ElMessage.success('更新成功')
      } else {
        await createStudent(formData)
        ElMessage.success('创建成功')
      }
      dialogVisible.value = false
      loadStudents()
    } catch (error) {
      console.error('Submit failed:', error)
    } finally {
      submitting.value = false
    }
  })
}

const deleteStudentConfirm = async (id) => {
  try {
    await ElMessageBox.confirm('确定要删除该学生吗?', '提示', {
      type: 'warning'
    })
    await deleteStudent(id)
    ElMessage.success('删除成功')
    loadStudents()
  } catch (error) {
    if (error !== 'cancel') {
      console.error('Delete failed:', error)
    }
  }
}

const resetForm = () => {
  Object.assign(formData, {
    id: null,
    user_id: null,
    student_number: '',
    college: '',
    major: '',
    dormitory_building: '',
    dormitory_room: ''
  })
  if (formRef.value) {
    formRef.value.clearValidate()
  }
}

onMounted(() => {
  loadStudents()
})
</script>

<style scoped>
.search-card {
  margin-bottom: 20px;
}
</style>
