<template>
  <div class="worker-list">
    <!-- Search Form -->
    <el-card class="search-card">
      <el-form :inline="true" :model="searchForm">
        <el-form-item label="工号">
          <el-input v-model="searchForm.worker_number" placeholder="请输入" clearable />
        </el-form-item>
        <el-form-item label="用户名">
          <el-input v-model="searchForm.username" placeholder="请输入" clearable />
        </el-form-item>
        <el-form-item label="专业方向">
          <el-input v-model="searchForm.specialty" placeholder="请输入" clearable />
        </el-form-item>
        <el-form-item label="状态">
          <el-select v-model="searchForm.status" placeholder="全部" clearable>
            <el-option label="活跃" value="active" />
            <el-option label="忙碌" value="busy" />
            <el-option label="不活跃" value="inactive" />
          </el-select>
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="loadWorkers">查询</el-button>
          <el-button @click="resetSearch">重置</el-button>
          <el-button type="success" @click="showAddDialog">新增工人</el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <!-- Worker Table -->
    <el-card class="table-card">
      <el-table :data="workerList" stripe v-loading="loading">
        <el-table-column prop="id" label="ID" width="80" />
        <el-table-column prop="worker_number" label="工号" width="120" />
        <el-table-column prop="username" label="用户名" width="120" />
        <el-table-column prop="specialty" label="专业方向" width="150" />
        <el-table-column prop="work_area" label="工作区域" width="150" />
        <el-table-column prop="phone" label="联系电话" width="130" />
        <el-table-column prop="status" label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="getStatusType(row.status)">
              {{ getStatusText(row.status) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="rating" label="评分" width="100">
          <template #default="{ row }">
            {{ row.rating?.toFixed(1) || '5.0' }}
          </template>
        </el-table-column>
        <el-table-column prop="total_completed" label="完成工单" width="100" />
        <el-table-column label="操作" width="200" fixed="right">
          <template #default="{ row }">
            <el-button size="small" type="primary" @click="editWorker(row)">编辑</el-button>
            <el-button size="small" type="danger" @click="deleteWorkerConfirm(row.id)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>

      <!-- Pagination -->
      <el-pagination
        v-model:current-page="pagination.page"
        v-model:page-size="pagination.page_size"
        :total="pagination.total"
        layout="total, prev, pager, next"
        @current-change="loadWorkers"
        style="margin-top: 20px; justify-content: flex-end;"
      />
    </el-card>

    <!-- Add/Edit Dialog -->
    <el-dialog v-model="dialogVisible" :title="dialogTitle" width="600px">
      <el-form ref="formRef" :model="formData" :rules="rules" label-width="100px">
        <el-form-item label="用户ID" prop="user_id">
          <el-input-number v-model="formData.user_id" :min="1" style="width: 100%" />
        </el-form-item>
        <el-form-item label="工号" prop="worker_number">
          <el-input v-model="formData.worker_number" />
        </el-form-item>
        <el-form-item label="专业方向">
          <el-select v-model="formData.specialty" style="width: 100%">
            <el-option label="电工" value="electric" />
            <el-option label="水管工" value="water" />
            <el-option label="网络" value="network" />
            <el-option label="家具" value="furniture" />
            <el-option label="综合" value="general" />
          </el-select>
        </el-form-item>
        <el-form-item label="工作区域">
          <el-input v-model="formData.work_area" />
        </el-form-item>
        <el-form-item label="状态">
          <el-select v-model="formData.status" style="width: 100%">
            <el-option label="活跃" value="active" />
            <el-option label="忙碌" value="busy" />
            <el-option label="不活跃" value="inactive" />
          </el-select>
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
import { getWorkers, createWorker, updateWorker, deleteWorker } from '@/api/admin'

const loading = ref(false)
const submitting = ref(false)
const workerList = ref([])
const dialogVisible = ref(false)
const dialogTitle = ref('新增工人')
const isEdit = ref(false)
const formRef = ref(null)

const searchForm = reactive({
  worker_number: '',
  username: '',
  specialty: '',
  status: ''
})

const pagination = reactive({
  page: 1,
  page_size: 10,
  total: 0
})

const formData = reactive({
  id: null,
  user_id: null,
  worker_number: '',
  specialty: 'general',
  work_area: '',
  status: 'active'
})

const rules = {
  user_id: [
    { required: true, message: '请输入用户ID', trigger: 'blur' }
  ],
  worker_number: [
    { required: true, message: '请输入工号', trigger: 'blur' }
  ]
}

const loadWorkers = async () => {
  loading.value = true
  try {
    const params = {
      ...searchForm,
      page: pagination.page,
      page_size: pagination.page_size
    }
    const res = await getWorkers(params)
    workerList.value = res.data.workers || []
    pagination.total = res.data.total || 0
  } catch (error) {
    console.error('Failed to load workers:', error)
  } finally {
    loading.value = false
  }
}

const resetSearch = () => {
  Object.keys(searchForm).forEach(key => searchForm[key] = '')
  pagination.page = 1
  loadWorkers()
}

const showAddDialog = () => {
  isEdit.value = false
  dialogTitle.value = '新增工人'
  resetForm()
  dialogVisible.value = true
}

const editWorker = (row) => {
  isEdit.value = true
  dialogTitle.value = '编辑工人'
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
        await updateWorker(formData.id, formData)
        ElMessage.success('更新成功')
      } else {
        await createWorker(formData)
        ElMessage.success('创建成功')
      }
      dialogVisible.value = false
      loadWorkers()
    } catch (error) {
      console.error('Submit failed:', error)
    } finally {
      submitting.value = false
    }
  })
}

const deleteWorkerConfirm = async (id) => {
  try {
    await ElMessageBox.confirm('确定要删除该工人吗?', '提示', {
      type: 'warning'
    })
    await deleteWorker(id)
    ElMessage.success('删除成功')
    loadWorkers()
  } catch (error) {
    if (error !== 'cancel') {
      console.error('Delete failed:', error)
    }
  }
}

const getStatusText = (status) => {
  const map = {
    active: '活跃',
    busy: '忙碌',
    inactive: '不活跃'
  }
  return map[status] || status
}

const getStatusType = (status) => {
  const map = {
    active: 'success',
    busy: 'warning',
    inactive: 'info'
  }
  return map[status] || ''
}

const resetForm = () => {
  Object.assign(formData, {
    id: null,
    user_id: null,
    worker_number: '',
    specialty: 'general',
    work_area: '',
    status: 'active'
  })
  if (formRef.value) {
    formRef.value.clearValidate()
  }
}

onMounted(() => {
  loadWorkers()
})
</script>

<style scoped>
.search-card {
  margin-bottom: 20px;
}
</style>
