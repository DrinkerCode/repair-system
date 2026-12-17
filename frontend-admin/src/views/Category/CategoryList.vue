<template>
  <div class="category-list">
    <!-- Search Form -->
    <el-card class="search-card">
      <el-form :inline="true" :model="searchForm">
        <el-form-item label="类别名称">
          <el-input v-model="searchForm.category_name" placeholder="请输入" clearable />
        </el-form-item>
        <el-form-item label="状态">
          <el-select v-model="searchForm.is_active" placeholder="全部" clearable>
            <el-option label="启用" :value="true" />
            <el-option label="禁用" :value="false" />
          </el-select>
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="loadCategories">查询</el-button>
          <el-button @click="resetSearch">重置</el-button>
          <el-button type="success" @click="showAddDialog">新增类别</el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <!-- Category Table -->
    <el-card class="table-card">
      <el-table :data="categoryList" stripe v-loading="loading">
        <el-table-column prop="id" label="ID" width="80" />
        <el-table-column prop="category_name" label="类别名称" min-width="200" />
        <el-table-column prop="description" label="描述" min-width="300" show-overflow-tooltip />
        <el-table-column prop="is_active" label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="row.is_active ? 'success' : 'info'">
              {{ row.is_active ? '启用' : '禁用' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="created_at" label="创建时间" width="180">
          <template #default="{ row }">
            {{ formatDate(row.created_at) }}
          </template>
        </el-table-column>
        <el-table-column label="操作" width="200" fixed="right">
          <template #default="{ row }">
            <el-button size="small" type="primary" @click="editCategory(row)">编辑</el-button>
            <el-button size="small" type="danger" @click="deleteCategoryConfirm(row.id)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>

      <!-- Pagination -->
      <el-pagination
        v-model:current-page="pagination.page"
        v-model:page-size="pagination.page_size"
        :total="pagination.total"
        layout="total, prev, pager, next"
        @current-change="loadCategories"
        style="margin-top: 20px; justify-content: flex-end;"
      />
    </el-card>

    <!-- Add/Edit Dialog -->
    <el-dialog v-model="dialogVisible" :title="dialogTitle" width="600px">
      <el-form ref="formRef" :model="formData" :rules="rules" label-width="100px">
        <el-form-item label="类别名称" prop="category_name">
          <el-input v-model="formData.category_name" placeholder="请输入类别名称" />
        </el-form-item>
        <el-form-item label="描述">
          <el-input v-model="formData.description" type="textarea" :rows="3" placeholder="请输入类别描述" />
        </el-form-item>
        <el-form-item label="状态">
          <el-switch v-model="formData.is_active" active-text="启用" inactive-text="禁用" />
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
import { getCategories, createCategory, updateCategory, deleteCategory } from '@/api/admin'
import dayjs from 'dayjs'

const loading = ref(false)
const submitting = ref(false)
const categoryList = ref([])
const dialogVisible = ref(false)
const dialogTitle = ref('新增类别')
const isEdit = ref(false)
const formRef = ref(null)

const searchForm = reactive({
  category_name: '',
  is_active: null
})

const pagination = reactive({
  page: 1,
  page_size: 10,
  total: 0
})

const formData = reactive({
  id: null,
  category_name: '',
  description: '',
  is_active: true
})

const rules = {
  category_name: [
    { required: true, message: '请输入类别名称', trigger: 'blur' }
  ]
}

const loadCategories = async () => {
  loading.value = true
  try {
    const res = await getCategories(searchForm)
    categoryList.value = res.data || []
    pagination.total = categoryList.value.length
  } catch (error) {
    console.error('Failed to load categories:', error)
  } finally {
    loading.value = false
  }
}

const resetSearch = () => {
  Object.keys(searchForm).forEach(key => {
    if (key === 'is_active') {
      searchForm[key] = null
    } else {
      searchForm[key] = ''
    }
  })
  pagination.page = 1
  loadCategories()
}

const showAddDialog = () => {
  isEdit.value = false
  dialogTitle.value = '新增类别'
  resetForm()
  dialogVisible.value = true
}

const editCategory = (row) => {
  isEdit.value = true
  dialogTitle.value = '编辑类别'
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
        await updateCategory(formData.id, formData)
        ElMessage.success('更新成功')
      } else {
        await createCategory(formData)
        ElMessage.success('创建成功')
      }
      dialogVisible.value = false
      loadCategories()
    } catch (error) {
      console.error('Submit failed:', error)
    } finally {
      submitting.value = false
    }
  })
}

const deleteCategoryConfirm = async (id) => {
  try {
    await ElMessageBox.confirm('确定要删除该类别吗?', '提示', {
      type: 'warning'
    })
    await deleteCategory(id)
    ElMessage.success('删除成功')
    loadCategories()
  } catch (error) {
    if (error !== 'cancel') {
      console.error('Delete failed:', error)
    }
  }
}

const formatDate = (date) => {
  return date ? dayjs(date).format('YYYY-MM-DD HH:mm:ss') : '-'
}

const resetForm = () => {
  Object.assign(formData, {
    id: null,
    category_name: '',
    description: '',
    is_active: true
  })
  if (formRef.value) {
    formRef.value.clearValidate()
  }
}

onMounted(() => {
  loadCategories()
})
</script>

<style scoped>
.search-card {
  margin-bottom: 20px;
}
</style>
