<template>
  <div class="equipment-detail" v-loading="loading">
    <el-card v-if="equipment">
      <template #header>
        <div class="card-header">
          <span>设备详情 - {{ equipment.asset_code }}</span>
          <el-button @click="$router.back()">返回</el-button>
        </div>
      </template>

      <!-- Basic Info -->
      <el-descriptions :column="2" border>
        <el-descriptions-item label="设备编号">{{ equipment.asset_code }}</el-descriptions-item>
        <el-descriptions-item label="设备名称">{{ equipment.equipment_name }}</el-descriptions-item>
        <el-descriptions-item label="型号">{{ equipment.model || '-' }}</el-descriptions-item>
        <el-descriptions-item label="制造商">{{ equipment.manufacturer || '-' }}</el-descriptions-item>
        <el-descriptions-item label="分类">{{ equipment.category || '-' }}</el-descriptions-item>
        <el-descriptions-item label="安装位置">{{ equipment.location }}</el-descriptions-item>
        <el-descriptions-item label="状态">
          <el-tag :type="getStatusType(equipment.status)">
            {{ getStatusText(equipment.status) }}
          </el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="采购日期">
          {{ formatDate(equipment.purchase_date) }}
        </el-descriptions-item>
        <el-descriptions-item label="保修期限">
          {{ equipment.warranty_period ? `${equipment.warranty_period}个月` : '-' }}
        </el-descriptions-item>
        <el-descriptions-item label="保修到期">
          {{ formatDate(equipment.warranty_expiry) }}
        </el-descriptions-item>
        <el-descriptions-item label="维修次数">
          {{ equipment.total_repair_count || 0 }}
        </el-descriptions-item>
      </el-descriptions>

      <!-- QR Code -->
      <el-divider content-position="left">二维码</el-divider>
      <div class="qr-code-section">
        <img :src="getQrCodeUrl(equipment.qr_code)" alt="QR Code" style="width: 200px; height: 200px;" />
        <p>扫描此二维码可查看设备信息</p>
      </div>

      <!-- Specifications -->
      <el-divider content-position="left" v-if="equipment.specifications">技术参数</el-divider>
      <div v-if="equipment.specifications" class="specs-content">
        <pre>{{ formatSpecs(equipment.specifications) }}</pre>
      </div>

      <!-- Remarks -->
      <el-divider content-position="left" v-if="equipment.remarks">备注</el-divider>
      <div v-if="equipment.remarks" class="remarks-content">
        {{ equipment.remarks }}
      </div>
    </el-card>

    <!-- Repair History -->
    <el-card v-if="equipment" class="repair-history-card">
      <template #header>
        <span>维修历史</span>
      </template>
      <el-table :data="repairHistory" stripe v-loading="historyLoading">
        <el-table-column label="工单号" width="150">
          <template #default="{ row }">
            {{ row.request_number || '-' }}
          </template>
        </el-table-column>
        <el-table-column label="故障描述" min-width="200" show-overflow-tooltip>
          <template #default="{ row }">
            {{ row.fault_description || row.title }}
          </template>
        </el-table-column>
        <el-table-column prop="worker_name" label="维修工人" width="120" />
        <el-table-column label="维修措施" min-width="200" show-overflow-tooltip>
          <template #default="{ row }">
            {{ row.repair_action || '-' }}
          </template>
        </el-table-column>
        <el-table-column label="使用备件" width="200">
          <template #default="{ row }">
            <div v-if="row.parts_used && row.parts_used.length > 0">
              <el-tag v-for="(part, idx) in row.parts_used" :key="idx" size="small" style="margin-right: 5px; margin-bottom: 5px;">
                {{ part.part_name || part.part_code || `配件${part.part_id}` }} x{{ part.quantity }}
              </el-tag>
            </div>
            <span v-else>-</span>
          </template>
        </el-table-column>
        <el-table-column label="评分" width="120">
          <template #default="{ row }">
            <el-rate v-if="row.rating" v-model="row.rating" disabled show-score text-color="#ff9900" />
            <span v-else>-</span>
          </template>
        </el-table-column>
        <el-table-column prop="result" label="结果" width="120">
          <template #default="{ row }">
            <el-tag :type="getResultType(row.result)">
              {{ getResultText(row.result) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="repair_date" label="维修日期" width="180">
          <template #default="{ row }">
            {{ formatDate(row.repair_date) }}
          </template>
        </el-table-column>
      </el-table>

      <el-pagination
        v-model:current-page="historyPagination.page"
        v-model:page-size="historyPagination.page_size"
        :total="historyPagination.total"
        layout="total, prev, pager, next"
        @current-change="loadRepairHistory"
        style="margin-top: 20px; justify-content: flex-end;"
      />
    </el-card>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { getEquipmentDetail, getEquipmentRepairHistory } from '@/api/equipment'
import dayjs from 'dayjs'

const route = useRoute()
const loading = ref(false)
const historyLoading = ref(false)
const equipment = ref(null)
const repairHistory = ref([])

const historyPagination = reactive({
  page: 1,
  page_size: 10,
  total: 0
})

const loadDetail = async () => {
  loading.value = true
  try {
    const res = await getEquipmentDetail(route.params.id)
    equipment.value = res.data
  } catch (error) {
    console.error('Failed to load equipment detail:', error)
  } finally {
    loading.value = false
  }
}

const loadRepairHistory = async () => {
  historyLoading.value = true
  try {
    const res = await getEquipmentRepairHistory(route.params.id, {
      page: historyPagination.page,
      page_size: historyPagination.page_size
    })
    repairHistory.value = res.data.history || []
    historyPagination.total = res.data.total || 0
  } catch (error) {
    console.error('Failed to load repair history:', error)
  } finally {
    historyLoading.value = false
  }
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

const formatDate = (date) => {
  return date ? dayjs(date).format('YYYY-MM-DD') : '-'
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

const formatSpecs = (specs) => {
  try {
    const parsed = typeof specs === 'string' ? JSON.parse(specs) : specs
    return JSON.stringify(parsed, null, 2)
  } catch {
    return specs
  }
}

const getResultText = (result) => {
  const map = {
    completed: '已完成',
    pending_parts: '待配件',
    cannot_fix: '无法修复'
  }
  return map[result] || result || '-'
}

const getResultType = (result) => {
  const map = {
    completed: 'success',
    pending_parts: 'warning',
    cannot_fix: 'danger'
  }
  return map[result] || ''
}

onMounted(() => {
  loadDetail()
  loadRepairHistory()
})
</script>

<style scoped>
.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.qr-code-section {
  text-align: center;
  padding: 20px;
}

.qr-code-section p {
  margin-top: 10px;
  color: #999;
}

.specs-content pre {
  background-color: #f5f7fa;
  padding: 15px;
  border-radius: 4px;
  overflow-x: auto;
}

.remarks-content {
  padding: 15px;
  background-color: #f5f7fa;
  border-radius: 4px;
  line-height: 1.6;
}

.repair-history-card {
  margin-top: 20px;
}
</style>
