<template>
  <div class="equipment-list">
    <!-- Search Form -->
    <el-card class="search-card">
      <el-form :inline="true" :model="searchForm">
        <el-form-item label="设备编号">
          <el-input v-model="searchForm.asset_code" placeholder="请输入" clearable />
        </el-form-item>
        <el-form-item label="设备名称">
          <el-input v-model="searchForm.equipment_name" placeholder="请输入" clearable />
        </el-form-item>
        <el-form-item label="状态">
          <el-select v-model="searchForm.status" placeholder="全部" clearable>
            <el-option label="正常" value="normal" />
            <el-option label="维修中" value="maintenance" />
            <el-option label="故障" value="broken" />
            <el-option label="报废" value="retired" />
          </el-select>
        </el-form-item>
        <el-form-item label="位置">
          <el-input v-model="searchForm.location" placeholder="请输入" clearable />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="loadEquipment">查询</el-button>
          <el-button @click="resetSearch">重置</el-button>
          <el-button type="success" @click="showAddDialog">新增设备</el-button>
          <el-button type="warning" @click="handleGenerateQRCodes">批量生成二维码</el-button>
        </el-form-item>
      </el-form>
    </el-card>
    
    <!-- Equipment Table -->
    <el-card class="table-card">
      <el-table :data="equipmentList" stripe v-loading="loading">
        <el-table-column prop="asset_code" label="设备编号" width="120" />
        <el-table-column label="二维码" width="100">
          <template #default="{ row }">
            <el-popover v-if="row.qr_code" trigger="hover" placement="top" :width="220">
              <template #reference>
                <img :src="getQrCodeUrl(row.qr_code)" alt="QR" style="width: 60px; height: 60px; cursor: pointer;" />
              </template>
              <img :src="getQrCodeUrl(row.qr_code)" alt="QR Code" style="width: 200px;" />
            </el-popover>
            <span v-else style="color: #999;">未生成</span>
          </template>
        </el-table-column>
        <el-table-column prop="equipment_name" label="设备名称" />
        <el-table-column prop="model" label="型号" width="120" />
        <el-table-column prop="category" label="分类" width="100" />
        <el-table-column prop="location" label="安装位置" />
        <el-table-column prop="status" label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="getStatusType(row.status)">
              {{ getStatusText(row.status) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="total_repair_count" label="维修次数" width="100" />
        <el-table-column prop="warranty_expiry" label="保修到期" width="120">
          <template #default="{ row }">
            {{ formatDate(row.warranty_expiry) }}
          </template>
        </el-table-column>
        <el-table-column label="操作" width="220" fixed="right">
          <template #default="{ row }">
            <el-button size="small" @click="viewDetail(row.id)">详情</el-button>
            <el-button size="small" type="primary" @click="editEquipment(row)">编辑</el-button>
            <el-button size="small" type="danger" @click="deleteEquipmentConfirm(row.id)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
      
      <!-- Pagination -->
      <el-pagination
        v-model:current-page="pagination.page"
        v-model:page-size="pagination.page_size"
        :total="pagination.total"
        :page-sizes="[10, 20, 50, 100]"
        layout="total, sizes, prev, pager, next, jumper"
        @current-change="loadEquipment"
        @size-change="loadEquipment"
        style="margin-top: 20px; justify-content: flex-end;"
      />
    </el-card>
    
    <!-- Add/Edit Dialog -->
    <el-dialog v-model="dialogVisible" :title="dialogTitle" width="700px">
      <el-form :model="formData" label-width="120px" :rules="rules" ref="formRef">
        <el-form-item label="设备编号" prop="asset_code">
          <el-input v-model="formData.asset_code" :disabled="isEdit" />
        </el-form-item>
        <el-form-item label="设备名称" prop="equipment_name">
          <el-input v-model="formData.equipment_name" />
        </el-form-item>
        <el-form-item label="型号">
          <el-input v-model="formData.model" />
        </el-form-item>
        <el-form-item label="制造商">
          <el-input v-model="formData.manufacturer" />
        </el-form-item>
        <el-form-item label="分类">
          <el-select v-model="formData.category">
            <el-option label="空调" value="空调" />
            <el-option label="电梯" value="电梯" />
            <el-option label="水泵" value="水泵" />
            <el-option label="发电机" value="发电机" />
            <el-option label="其他" value="其他" />
          </el-select>
        </el-form-item>
        <el-form-item label="安装位置" prop="location">
          <el-input v-model="formData.location" />
        </el-form-item>
        <el-form-item label="采购日期">
          <el-date-picker v-model="formData.purchase_date" type="date" value-format="YYYY-MM-DD" />
        </el-form-item>
        <el-form-item label="保修期限(月)">
          <el-input-number v-model="formData.warranty_period" :min="0" />
        </el-form-item>
        <el-form-item label="技术参数">
          <el-input v-model="formData.specifications" type="textarea" :rows="3" placeholder="JSON格式" />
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
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { getEquipment, createEquipment, updateEquipment, deleteEquipment, generateQRCodes } from '@/api/equipment'
import dayjs from 'dayjs'

const router = useRouter()
const loading = ref(false)
const submitting = ref(false)
const equipmentList = ref([])
const dialogVisible = ref(false)
const dialogTitle = ref('新增设备')
const isEdit = ref(false)
const formRef = ref(null)

const searchForm = reactive({
  asset_code: '',
  equipment_name: '',
  status: '',
  location: ''
})

const pagination = reactive({
  page: 1,
  page_size: 10,
  total: 0
})

const formData = reactive({
  id: null,
  asset_code: '',
  equipment_name: '',
  model: '',
  manufacturer: '',
  category: '',
  location: '',
  purchase_date: '',
  warranty_period: null,
  specifications: '',
  remarks: ''
})

const rules = {
  asset_code: [{ required: true, message: '请输入设备编号', trigger: 'blur' }],
  equipment_name: [{ required: true, message: '请输入设备名称', trigger: 'blur' }],
  location: [{ required: true, message: '请输入安装位置', trigger: 'blur' }]
}

const loadEquipment = async () => {
  loading.value = true
  try {
    const params = {
      ...searchForm,
      page: pagination.page,
      page_size: pagination.page_size
    }
    const res = await getEquipment(params)
    equipmentList.value = res.data.equipment || []
    pagination.total = res.data.total || 0
  } catch (error) {
    console.error('Failed to load equipment:', error)
  } finally {
    loading.value = false
  }
}

const resetSearch = () => {
  Object.keys(searchForm).forEach(key => searchForm[key] = '')
  pagination.page = 1
  loadEquipment()
}

const showAddDialog = () => {
  isEdit.value = false
  dialogTitle.value = '新增设备'
  resetForm()
  dialogVisible.value = true
}

const editEquipment = (row) => {
  isEdit.value = true
  dialogTitle.value = '编辑设备'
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
        await updateEquipment(formData.id, formData)
        ElMessage.success('更新成功')
      } else {
        await createEquipment(formData)
        ElMessage.success('创建成功')
      }
      dialogVisible.value = false
      loadEquipment()
    } catch (error) {
      console.error('Submit failed:', error)
    } finally {
      submitting.value = false
    }
  })
}

const deleteEquipmentConfirm = async (id) => {
  try {
    await ElMessageBox.confirm('确定要删除该设备吗?', '提示', {
      type: 'warning'
    })
    await deleteEquipment(id)
    ElMessage.success('删除成功')
    loadEquipment()
  } catch (error) {
    if (error !== 'cancel') {
      console.error('Delete failed:', error)
    }
  }
}

const handleGenerateQRCodes = async () => {
  try {
    await ElMessageBox.confirm('确定要为所有没有二维码的设备生成二维码吗?', '提示', {
      type: 'warning'
    })
    const res = await generateQRCodes()
    ElMessage.success(res.data?.message || '生成成功')
    loadEquipment()
  } catch (error) {
    if (error !== 'cancel') {
      console.error('Generate QR codes failed:', error)
      ElMessage.error('生成失败')
    }
  }
}

const viewDetail = (id) => {
  router.push(`/equipment/${id}`)
}

const formatDate = (dateStr) => {
  if (!dateStr) return '-'
  return dayjs(dateStr).format('YYYY-MM-DD')
}

const getQrCodeUrl = (qr_code) => {
  if (!qr_code) return ''
  // If it's a file path (starts with /uploads), prepend base URL
  if (qr_code.startsWith('/uploads')) {
    return `http://localhost:5000${qr_code}`
  }
  // If it's already base64 or full URL, return as is
  return qr_code
}

const getStatusText = (status) => {
  const map = {
    normal: '正常',
    maintenance: '维修中',
    broken: '故障',
    retired: '报废'
  }
  return map[status] || status
}

const getStatusType = (status) => {
  const map = {
    normal: 'success',
    maintenance: 'warning',
    broken: 'danger',
    retired: 'info'
  }
  return map[status] || ''
}

const resetForm = () => {
  Object.keys(formData).forEach(key => {
    if (key === 'id') formData[key] = null
    else if (typeof formData[key] === 'number') formData[key] = null
    else formData[key] = ''
  })
  formRef.value?.clearValidate()
}

onMounted(() => {
  loadEquipment()
})
</script>

<style scoped>
.search-card {
  margin-bottom: 20px;
}

.table-card {
  margin-bottom: 20px;
}
</style>
