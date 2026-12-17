<template>
  <div class="area-zone-management" v-loading="loading">
    <el-card>
      <template #header>
        <div class="card-header">
          <h2>区域管理</h2>
          <el-button type="primary" @click="showAddDialog">
            <el-icon><Plus /></el-icon>
            添加区域
          </el-button>
        </div>
      </template>

      <!-- Search Bar -->
      <div class="search-bar">
        <el-input
          v-model="searchKeyword"
          placeholder="搜索区域名称..."
          clearable
          @clear="handleSearch"
          @keyup.enter="handleSearch"
          style="width: 300px;"
        >
          <template #prefix>
            <el-icon><Search /></el-icon>
          </template>
        </el-input>
        <el-button type="primary" @click="handleSearch">
          <el-icon><Search /></el-icon>
          搜索
        </el-button>
        <el-button @click="resetSearch">
          <el-icon><Refresh /></el-icon>
          重置
        </el-button>
      </div>

      <!-- Area Zones Table -->
      <el-table :data="zones" stripe border style="margin-top: 20px;">
        <el-table-column prop="id" label="ID" width="80" />
        <el-table-column prop="zone_name" label="区域名称" width="200" />
        <el-table-column label="包含建筑" min-width="250">
          <template #default="{ row }">
            <el-tag
              v-for="(building, idx) in row.buildings"
              :key="idx"
              size="small"
              style="margin-right: 5px; margin-bottom: 5px;"
            >
              {{ building }}
            </el-tag>
            <span v-if="!row.buildings || row.buildings.length === 0">-</span>
          </template>
        </el-table-column>
        <el-table-column label="负责人员" min-width="250">
          <template #default="{ row }">
            <div v-if="row.responsible_workers && row.responsible_workers.length > 0">
              <el-tag
                v-for="worker in row.responsible_workers"
                :key="worker.id"
                type="success"
                size="small"
                style="margin-right: 5px; margin-bottom: 5px;"
              >
                {{ worker.name }}
              </el-tag>
            </div>
            <span v-else style="color: #999;">未分配</span>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="200" fixed="right">
          <template #default="{ row }">
            <el-button type="primary" size="small" @click="viewDetail(row)">
              详情
            </el-button>
            <el-button type="warning" size="small" @click="editZone(row)">
              编辑
            </el-button>
            <el-button type="danger" size="small" @click="handleDelete(row)">
              删除
            </el-button>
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
        @size-change="handleSizeChange"
        @current-change="handlePageChange"
        style="margin-top: 20px; justify-content: flex-end;"
      />
    </el-card>

    <!-- Add/Edit Dialog -->
    <el-dialog
      v-model="dialogVisible"
      :title="isEdit ? '编辑区域' : '添加区域'"
      width="600px"
      @close="resetForm"
    >
      <el-form :model="form" :rules="rules" ref="formRef" label-width="120px">
        <el-form-item label="区域名称" prop="zone_name">
          <el-input v-model="form.zone_name" placeholder="例如：东区、西区、南区等" />
        </el-form-item>
        
        <el-form-item label="包含建筑">
          <div style="width: 100%;">
            <el-input
              v-model="buildingInput"
              placeholder="输入建筑名称后点击添加"
              @keyup.enter="addBuilding"
              style="margin-bottom: 10px;"
            >
              <template #append>
                <el-button @click="addBuilding">添加</el-button>
              </template>
            </el-input>
            <div class="building-tags">
              <el-tag
                v-for="(building, idx) in form.buildings"
                :key="idx"
                closable
                @close="removeBuilding(idx)"
                style="margin-right: 10px; margin-bottom: 10px;"
              >
                {{ building }}
              </el-tag>
              <span v-if="form.buildings.length === 0" style="color: #999;">
                暂无建筑，请添加
              </span>
            </div>
          </div>
        </el-form-item>

        <el-form-item label="负责人员">
          <el-select
            v-model="form.worker_ids"
            multiple
            filterable
            placeholder="选择负责的维修人员"
            style="width: 100%;"
          >
            <el-option
              v-for="worker in workers"
              :key="worker.id"
              :label="worker.name"
              :value="worker.id"
            >
              <span>{{ worker.name }}</span>
              <span style="color: #8492a6; font-size: 13px; margin-left: 10px;">
                {{ worker.phone || '无电话' }}
              </span>
            </el-option>
          </el-select>
        </el-form-item>
      </el-form>

      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" @click="handleSubmit" :loading="submitting">
          {{ isEdit ? '更新' : '创建' }}
        </el-button>
      </template>
    </el-dialog>

    <!-- Detail Dialog -->
    <el-dialog v-model="detailVisible" title="区域详情" width="600px">
      <el-descriptions :column="1" border v-if="currentZone">
        <el-descriptions-item label="区域名称">
          {{ currentZone.zone_name }}
        </el-descriptions-item>
        <el-descriptions-item label="包含建筑">
          <el-tag
            v-for="(building, idx) in currentZone.buildings"
            :key="idx"
            size="small"
            style="margin-right: 5px; margin-bottom: 5px;"
          >
            {{ building }}
          </el-tag>
          <span v-if="!currentZone.buildings || currentZone.buildings.length === 0">
            -
          </span>
        </el-descriptions-item>
        <el-descriptions-item label="负责人员">
          <div v-if="currentZone.responsible_workers && currentZone.responsible_workers.length > 0">
            <div v-for="worker in currentZone.responsible_workers" :key="worker.id" style="margin-bottom: 10px;">
              <el-tag type="success">{{ worker.name }}</el-tag>
              <span style="margin-left: 10px;">{{ worker.phone || '无电话' }}</span>
            </div>
          </div>
          <span v-else style="color: #999;">未分配</span>
        </el-descriptions-item>
      </el-descriptions>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus, Search, Refresh } from '@element-plus/icons-vue'
import request from '@/api/request'

const loading = ref(false)
const submitting = ref(false)
const searchKeyword = ref('')
const dialogVisible = ref(false)
const detailVisible = ref(false)
const isEdit = ref(false)
const currentZone = ref(null)
const buildingInput = ref('')
const formRef = ref(null)

const zones = ref([])
const workers = ref([])

const pagination = reactive({
  page: 1,
  page_size: 20,
  total: 0
})

const form = reactive({
  zone_name: '',
  buildings: [],
  worker_ids: []
})

const rules = {
  zone_name: [
    { required: true, message: '请输入区域名称', trigger: 'blur' }
  ]
}

// Fetch area zones
const fetchZones = async () => {
  loading.value = true
  try {
    const params = {
      page: pagination.page,
      page_size: pagination.page_size
    }
    if (searchKeyword.value) {
      params.keyword = searchKeyword.value
    }
    
    const response = await request.get('/admin/area-zones', { params })
    if (response.code === 200) {
      zones.value = response.data.zones
      pagination.total = response.data.total
    }
  } catch (error) {
    ElMessage.error('获取区域列表失败')
    console.error(error)
  } finally {
    loading.value = false
  }
}

// Fetch all workers
const fetchWorkers = async () => {
  try {
    const response = await request.get('/admin/workers', {
      params: { page: 1, page_size: 1000 }
    })
    if (response.code === 200) {
      workers.value = response.data.workers.map(w => ({
        id: w.id,
        name: w.username || w.worker_number || 'Unknown',
        phone: w.phone || null
      }))
      console.log('Workers loaded:', workers.value)
    } else {
      console.error('Failed to load workers:', response)
    }
  } catch (error) {
    console.error('Failed to fetch workers:', error)
  }
}

// Search handler
const handleSearch = () => {
  pagination.page = 1
  fetchZones()
}

// Reset search
const resetSearch = () => {
  searchKeyword.value = ''
  pagination.page = 1
  fetchZones()
}

// Pagination handlers
const handleSizeChange = () => {
  fetchZones()
}

const handlePageChange = () => {
  fetchZones()
}

// Show add dialog
const showAddDialog = () => {
  isEdit.value = false
  dialogVisible.value = true
}

// Edit zone
const editZone = (zone) => {
  isEdit.value = true
  currentZone.value = zone
  form.zone_name = zone.zone_name
  form.buildings = [...zone.buildings]
  form.worker_ids = [...zone.responsible_worker_ids]
  dialogVisible.value = true
}

// View detail
const viewDetail = (zone) => {
  currentZone.value = zone
  detailVisible.value = true
}

// Add building
const addBuilding = () => {
  if (buildingInput.value.trim()) {
    form.buildings.push(buildingInput.value.trim())
    buildingInput.value = ''
  }
}

// Remove building
const removeBuilding = (index) => {
  form.buildings.splice(index, 1)
}

// Reset form
const resetForm = () => {
  form.zone_name = ''
  form.buildings = []
  form.worker_ids = []
  buildingInput.value = ''
  if (formRef.value) {
    formRef.value.resetFields()
  }
}

// Submit form
const handleSubmit = async () => {
  if (!formRef.value) return
  
  try {
    await formRef.value.validate()
    submitting.value = true
    
    const data = {
      zone_name: form.zone_name,
      buildings: form.buildings,
      worker_ids: form.worker_ids
    }
    
    let response
    if (isEdit.value) {
      response = await request.put(`/admin/area-zones/${currentZone.value.id}`, data)
    } else {
      response = await request.post('/admin/area-zones', data)
    }
    
    if (response.code === 200) {
      ElMessage.success(isEdit.value ? '更新成功' : '创建成功')
      dialogVisible.value = false
      fetchZones()
    } else {
      ElMessage.error(response.message || '操作失败')
    }
  } catch (error) {
    if (error !== false) {
      ElMessage.error(isEdit.value ? '更新失败' : '创建失败')
      console.error(error)
    }
  } finally {
    submitting.value = false
  }
}

// Delete zone
const handleDelete = async (zone) => {
  try {
    await ElMessageBox.confirm(
      `确定要删除区域"${zone.zone_name}"吗？`,
      '确认删除',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning'
      }
    )
    
    const response = await request.delete(`/admin/area-zones/${zone.id}`)
    if (response.code === 200) {
      ElMessage.success('删除成功')
      fetchZones()
    } else {
      ElMessage.error(response.message || '删除失败')
    }
  } catch (error) {
    if (error !== 'cancel') {
      console.error(error)
    }
  }
}

// Initialize
onMounted(() => {
  fetchZones()
  fetchWorkers()
})
</script>

<style scoped>
.area-zone-management {
  padding: 20px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.card-header h2 {
  margin: 0;
  font-size: 20px;
}

.search-bar {
  display: flex;
  gap: 10px;
  align-items: center;
}

.building-tags {
  min-height: 40px;
  padding: 10px;
  background: #f5f7fa;
  border-radius: 4px;
}
</style>
