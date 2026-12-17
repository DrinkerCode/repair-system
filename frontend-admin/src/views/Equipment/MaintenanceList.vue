<template>
  <div class="maintenance-list">
    <el-card>
      <template #header>
        <div class="card-header">
          <span>设备维修工单</span>
          <el-button type="primary" @click="handleCreate">
            <el-icon><Plus /></el-icon> 新建工单
          </el-button>
        </div>
      </template>

      <!-- Search Form -->
      <el-form :model="searchForm" inline>
        <el-form-item label="设备">
          <el-input v-model="searchForm.search" placeholder="设备名称/编号" clearable />
        </el-form-item>
        <el-form-item label="状态">
          <el-select v-model="searchForm.status" placeholder="请选择" clearable>
            <el-option label="待处理" value="pending" />
            <el-option label="已分配" value="assigned" />
            <el-option label="维修中" value="in_progress" />
            <el-option label="已完成" value="completed" />
            <el-option label="已取消" value="cancelled" />
          </el-select>
        </el-form-item>
        <el-form-item label="维修工人">
          <el-select v-model="searchForm.worker_id" placeholder="请选择" clearable>
            <el-option v-for="worker in workers" :key="worker.id" :label="worker.username" :value="worker.id" />
          </el-select>
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="loadData">查询</el-button>
          <el-button @click="resetSearch">重置</el-button>
        </el-form-item>
      </el-form>

      <!-- Table -->
      <el-table :data="tableData" v-loading="loading" stripe border style="width: 100%">
        <el-table-column prop="maintenance_number" label="工单编号" width="160" />
        <el-table-column prop="equipment_name" label="设备名称" width="150" />
        <el-table-column prop="asset_code" label="设备编号" width="130" />
        <el-table-column prop="title" label="工单标题" min-width="150" show-overflow-tooltip />
        <el-table-column prop="urgency_level" label="紧急程度" width="100">
          <template #default="{ row }">
            <el-tag :type="getUrgencyType(row.urgency_level)">
              {{ getUrgencyLabel(row.urgency_level) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="status" label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="getStatusType(row.status)">
              {{ getStatusLabel(row.status) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="assigned_worker_name" label="维修工人" width="120" />
        <el-table-column prop="created_by_name" label="创建人" width="100" />
        <el-table-column prop="created_at" label="创建时间" width="180" />
        <el-table-column label="操作" width="200" fixed="right">
          <template #default="{ row }">
            <el-button size="small" @click="handleView(row)">查看</el-button>
            <el-button size="small" type="primary" @click="handleEdit(row)" v-if="row.status !== 'completed' && row.status !== 'cancelled'">编辑</el-button>
            <el-button size="small" type="danger" @click="handleDelete(row)" v-if="row.status !== 'completed'">删除</el-button>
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
        @current-change="loadData"
        @size-change="loadData"
        style="margin-top: 20px; justify-content: flex-end;"
      />
    </el-card>

    <!-- Create/Edit Dialog -->
    <el-dialog
      v-model="dialogVisible"
      :title="dialogMode === 'create' ? '新建维修工单' : '编辑维修工单'"
      width="600px"
    >
      <el-form :model="formData" :rules="rules" ref="formRef" label-width="120px">
        <el-form-item label="选择设备" prop="equipment_id">
          <el-select v-model="formData.equipment_id" placeholder="请选择设备" filterable style="width: 100%">
            <el-option v-for="eq in equipmentList" :key="eq.id" :label="`${eq.equipment_name} (${eq.asset_code})`" :value="eq.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="工单标题" prop="title">
          <el-input v-model="formData.title" placeholder="请输入工单标题" />
        </el-form-item>
        <el-form-item label="故障描述" prop="fault_description">
          <el-input v-model="formData.fault_description" type="textarea" :rows="4" placeholder="请详细描述故障" />
        </el-form-item>
        <el-form-item label="紧急程度" prop="urgency_level">
          <el-select v-model="formData.urgency_level" style="width: 100%">
            <el-option label="低" value="low" />
            <el-option label="中" value="medium" />
            <el-option label="高" value="high" />
          </el-select>
        </el-form-item>
        <el-form-item label="预计完成时间" prop="expected_completion_time">
          <el-date-picker
            v-model="formData.expected_completion_time"
            type="datetime"
            placeholder="选择预计完成时间"
            style="width: 100%"
          />
        </el-form-item>
        <el-form-item label="指定维修工人" prop="assigned_worker_id">
          <el-select v-model="formData.assigned_worker_id" placeholder="请选择维修工人" clearable style="width: 100%">
            <el-option v-for="worker in workers" :key="worker.id" :label="worker.username" :value="worker.id" />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" @click="handleSubmit" :loading="submitLoading">确定</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus } from '@element-plus/icons-vue'
import dayjs from 'dayjs'
import {
  getMaintenanceOrders,
  getMaintenanceDetail,
  createMaintenance,
  updateMaintenance,
  deleteMaintenance,
  getEquipment
} from '@/api/equipment'
import { getUsers } from '@/api/admin'

const router = useRouter()
const loading = ref(false)
const submitLoading = ref(false)
const dialogVisible = ref(false)
const dialogMode = ref('create')
const formRef = ref(null)

const searchForm = reactive({
  search: '',
  status: '',
  worker_id: null
})

const pagination = reactive({
  page: 1,
  page_size: 20,
  total: 0
})

const tableData = ref([])
const workers = ref([])
const equipmentList = ref([])

const formData = reactive({
  equipment_id: null,
  title: '',
  fault_description: '',
  urgency_level: 'medium',
  expected_completion_time: '',
  assigned_worker_id: null
})

const rules = {
  equipment_id: [{ required: true, message: '请选择设备', trigger: 'change' }],
  title: [{ required: true, message: '请输入工单标题', trigger: 'blur' }],
  fault_description: [{ required: true, message: '请输入故障描述', trigger: 'blur' }]
}

const getUrgencyLabel = (level) => {
  const map = { low: '低', medium: '中', high: '高' }
  return map[level] || level
}

const getUrgencyType = (level) => {
  const map = { low: 'info', medium: '', high: 'danger' }
  return map[level] || ''
}

const getStatusLabel = (status) => {
  const map = {
    pending: '待处理',
    assigned: '已分配',
    in_progress: '维修中',
    completed: '已完成',
    cancelled: '已取消'
  }
  return map[status] || status
}

const getStatusType = (status) => {
  const map = {
    pending: 'info',
    assigned: 'primary',
    in_progress: 'warning',
    completed: 'success',
    cancelled: 'danger'
  }
  return map[status] || ''
}

const loadData = async () => {
  loading.value = true
  try {
    const params = {
      page: pagination.page,
      page_size: pagination.page_size,
      ...searchForm
    }
    const res = await getMaintenanceOrders(params)
    if (res.code === 200) {
      tableData.value = res.data.maintenance_orders
      pagination.total = res.data.total
    }
  } catch (error) {
    ElMessage.error('加载数据失败')
  } finally {
    loading.value = false
  }
}

const loadWorkers = async () => {
  try {
    const res = await getUsers({ role: 'worker', page: 1, page_size: 100 })
    if (res.code === 200) {
      workers.value = res.data.users
    }
  } catch (error) {
    console.error('Failed to load workers:', error)
  }
}

const loadEquipment = async () => {
  try {
    const res = await getEquipment({ page: 1, page_size: 100 })
    if (res.code === 200) {
      equipmentList.value = res.data.equipment
    }
  } catch (error) {
    console.error('Failed to load equipment:', error)
  }
}

const resetSearch = () => {
  searchForm.search = ''
  searchForm.status = ''
  searchForm.worker_id = null
  pagination.page = 1
  loadData()
}

const handleCreate = () => {
  dialogMode.value = 'create'
  Object.assign(formData, {
    equipment_id: null,
    title: '',
    fault_description: '',
    urgency_level: 'medium',
    expected_completion_time: '',
    assigned_worker_id: null
  })
  dialogVisible.value = true
}

const handleEdit = async (row) => {
  dialogMode.value = 'edit'
  try {
    const res = await getMaintenanceDetail(row.id)
    if (res.code === 200) {
      Object.assign(formData, {
        equipment_id: res.data.equipment_id,
        title: res.data.title,
        fault_description: res.data.fault_description,
        urgency_level: res.data.urgency_level,
        expected_completion_time: res.data.expected_completion_time,
        assigned_worker_id: res.data.assigned_worker_id
      })
      dialogVisible.value = true
    }
  } catch (error) {
    ElMessage.error('加载工单详情失败')
  }
}

const handleView = (row) => {
  router.push(`/equipment-maintenance/${row.id}`)
}

const handleDelete = async (row) => {
  try {
    await ElMessageBox.confirm('确定要删除此工单吗？', '提示', {
      type: 'warning'
    })
    const res = await deleteMaintenance(row.id)
    if (res.code === 200) {
      ElMessage.success('删除成功')
      loadData()
    }
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error('删除失败')
    }
  }
}

const handleSubmit = async () => {
  try {
    await formRef.value.validate()
    submitLoading.value = true
    
    const data = {
      ...formData,
      expected_completion_time: formData.expected_completion_time
        ? dayjs(formData.expected_completion_time).format('YYYY-MM-DD HH:mm:ss')
        : ''
    }
    
    let res
    if (dialogMode.value === 'create') {
      res = await createMaintenance(data)
    } else {
      res = await updateMaintenance(tableData.value.find(item => item.maintenance_number === formData.maintenance_number)?.id || formData.id, data)
    }
    
    if (res.code === 200) {
      ElMessage.success(dialogMode.value === 'create' ? '创建成功' : '更新成功')
      dialogVisible.value = false
      loadData()
    }
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error('操作失败')
    }
  } finally {
    submitLoading.value = false
  }
}

onMounted(() => {
  loadData()
  loadWorkers()
  loadEquipment()
})
</script>

<style scoped>
.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}
</style>
