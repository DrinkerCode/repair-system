<template>
  <div class="parts-list">
    <!-- Search Form -->
    <el-card class="search-card">
      <el-form :inline="true" :model="searchForm">
        <el-form-item label="配件编码">
          <el-input v-model="searchForm.part_code" placeholder="请输入" clearable />
        </el-form-item>
        <el-form-item label="配件名称">
          <el-input v-model="searchForm.part_name" placeholder="请输入" clearable />
        </el-form-item>
        <el-form-item label="分类">
          <el-input v-model="searchForm.category" placeholder="请输入" clearable />
        </el-form-item>
        <el-form-item label="库存状态">
          <el-select v-model="searchForm.stock_status" placeholder="全部" clearable>
            <el-option label="库存充足" value="normal" />
            <el-option label="库存预警" value="low" />
            <el-option label="缺货" value="out" />
          </el-select>
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="loadParts">查询</el-button>
          <el-button @click="resetSearch">重置</el-button>
          <el-button type="success" @click="showAddDialog">新增配件</el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <!-- Parts Table -->
    <el-card class="table-card">
      <el-table :data="partsList" stripe v-loading="loading">
        <el-table-column prop="part_code" label="配件编码" width="120" />
        <el-table-column prop="part_name" label="配件名称" min-width="150" />
        <el-table-column prop="category" label="分类" width="100" />
        <el-table-column prop="current_stock" label="当前库存" width="100">
          <template #default="{ row }">
            <el-tag :type="getStockType(row)">
              {{ row.current_stock }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="min_stock" label="最低库存" width="100" />
        <el-table-column label="库存状态" width="100">
          <template #default="{ row }">
            <el-tag v-if="row.current_stock === 0" type="danger">缺货</el-tag>
            <el-tag v-else-if="row.is_low_stock" type="warning">预警</el-tag>
            <el-tag v-else type="success">充足</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="unit_price" label="单价" width="100">
          <template #default="{ row }">
            ¥{{ row.unit_price?.toFixed(2) || '0.00' }}
          </template>
        </el-table-column>
        <el-table-column prop="supplier" label="供应商" width="150" show-overflow-tooltip />
        <el-table-column label="操作" width="200" fixed="right">
          <template #default="{ row }">
            <el-button size="small" type="primary" @click="editPart(row)">编辑</el-button>
            <el-button size="small" type="success" @click="showStockDialog(row)">调整库存</el-button>
          </template>
        </el-table-column>
      </el-table>

      <!-- Pagination -->
      <el-pagination
        v-model:current-page="pagination.page"
        v-model:page-size="pagination.page_size"
        :total="pagination.total"
        layout="total, prev, pager, next"
        @current-change="loadParts"
        style="margin-top: 20px; justify-content: flex-end;"
      />
    </el-card>

    <!-- Add/Edit Dialog -->
    <el-dialog v-model="dialogVisible" :title="dialogTitle" width="600px">
      <el-form ref="formRef" :model="formData" :rules="rules" label-width="100px">
        <el-form-item label="配件编码" prop="part_code">
          <el-input v-model="formData.part_code" :disabled="isEdit" />
        </el-form-item>
        <el-form-item label="配件名称" prop="part_name">
          <el-input v-model="formData.part_name" />
        </el-form-item>
        <el-form-item label="分类">
          <el-input v-model="formData.category" />
        </el-form-item>
        <el-form-item label="当前库存">
          <el-input-number v-model="formData.current_stock" :min="0" style="width: 100%" />
        </el-form-item>
        <el-form-item label="最低库存">
          <el-input-number v-model="formData.min_stock" :min="0" style="width: 100%" />
        </el-form-item>
        <el-form-item label="单价">
          <el-input-number v-model="formData.unit_price" :min="0" :precision="2" style="width: 100%" />
        </el-form-item>
        <el-form-item label="供应商">
          <el-input v-model="formData.supplier" />
        </el-form-item>
        <el-form-item label="备注">
          <el-input v-model="formData.remarks" type="textarea" :rows="3" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" @click="submitForm" :loading="submitting">确定</el-button>
      </template>
    </el-dialog>

    <!-- Stock Adjustment Dialog -->
    <el-dialog v-model="stockDialogVisible" title="库存调整" width="500px">
      <el-form :model="stockForm" label-width="100px">
        <el-form-item label="配件名称">
          <el-input :value="currentPart?.part_name" disabled />
        </el-form-item>
        <el-form-item label="当前库存">
          <el-input :value="currentPart?.current_stock" disabled />
        </el-form-item>
        <el-form-item label="调整数量" required>
          <el-input-number v-model="stockForm.quantity" style="width: 100%" />
        </el-form-item>
        <el-form-item label="调整类型" required>
          <el-radio-group v-model="stockForm.type">
            <el-radio label="in">入库</el-radio>
            <el-radio label="out">出库</el-radio>
            <el-radio label="adjust">调整</el-radio>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="备注">
          <el-input v-model="stockForm.reason" type="textarea" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="stockDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="submitStockAdjustment" :loading="submitting">确定</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { getSpareParts, createSparePart, updateSparePart, adjustStock } from '@/api/equipment'

const loading = ref(false)
const submitting = ref(false)
const partsList = ref([])
const dialogVisible = ref(false)
const stockDialogVisible = ref(false)
const dialogTitle = ref('新增配件')
const isEdit = ref(false)
const formRef = ref(null)
const currentPart = ref(null)

const searchForm = reactive({
  part_code: '',
  part_name: '',
  category: '',
  stock_status: ''
})

const pagination = reactive({
  page: 1,
  page_size: 10,
  total: 0
})

const formData = reactive({
  id: null,
  part_code: '',
  part_name: '',
  category: '',
  current_stock: 0,
  min_stock: 0,
  unit_price: 0,
  supplier: '',
  remarks: ''
})

const stockForm = reactive({
  quantity: 0,
  type: 'in',
  reason: ''
})

const rules = {
  part_code: [
    { required: true, message: '请输入配件编码', trigger: 'blur' }
  ],
  part_name: [
    { required: true, message: '请输入配件名称', trigger: 'blur' }
  ]
}

const loadParts = async () => {
  loading.value = true
  try {
    const params = {
      ...searchForm,
      page: pagination.page,
      page_size: pagination.page_size
    }
    const res = await getSpareParts(params)
    partsList.value = res.data.parts || []
    pagination.total = res.data.total || 0
  } catch (error) {
    console.error('Failed to load parts:', error)
  } finally {
    loading.value = false
  }
}

const resetSearch = () => {
  Object.keys(searchForm).forEach(key => searchForm[key] = '')
  pagination.page = 1
  loadParts()
}

const showAddDialog = () => {
  isEdit.value = false
  dialogTitle.value = '新增配件'
  resetForm()
  dialogVisible.value = true
}

const editPart = (row) => {
  isEdit.value = true
  dialogTitle.value = '编辑配件'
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
        await updateSparePart(formData.id, formData)
        ElMessage.success('更新成功')
      } else {
        await createSparePart(formData)
        ElMessage.success('创建成功')
      }
      dialogVisible.value = false
      loadParts()
    } catch (error) {
      console.error('Submit failed:', error)
    } finally {
      submitting.value = false
    }
  })
}

const showStockDialog = (part) => {
  currentPart.value = part
  stockForm.quantity = 0
  stockForm.type = 'in'
  stockForm.reason = ''
  stockDialogVisible.value = true
}

const submitStockAdjustment = async () => {
  if (!stockForm.quantity) {
    ElMessage.warning('请输入调整数量')
    return
  }
  
  submitting.value = true
  try {
    await adjustStock(currentPart.value.id, {
      quantity: stockForm.quantity,
      type: stockForm.type,
      reason: stockForm.reason
    })
    ElMessage.success('调整成功')
    stockDialogVisible.value = false
    loadParts()
  } catch (error) {
    console.error('Stock adjustment failed:', error)
  } finally {
    submitting.value = false
  }
}

const getStockType = (row) => {
  if (row.current_stock === 0) return 'danger'
  if (row.is_low_stock) return 'warning'
  return 'success'
}

const resetForm = () => {
  Object.assign(formData, {
    id: null,
    part_code: '',
    part_name: '',
    category: '',
    current_stock: 0,
    min_stock: 0,
    unit_price: 0,
    supplier: '',
    remarks: ''
  })
  if (formRef.value) {
    formRef.value.clearValidate()
  }
}

onMounted(() => {
  loadParts()
})
</script>

<style scoped>
.search-card {
  margin-bottom: 20px;
}
</style>
