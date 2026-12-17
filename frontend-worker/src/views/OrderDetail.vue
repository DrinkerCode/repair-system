<template>
  <div class="order-detail-page">
    <el-card v-loading="loading">
      <template #header>
        <div class="card-header">
          <h2>工单详情</h2>
          <el-button @click="$router.back()">返回</el-button>
        </div>
      </template>

      <div v-if="order" class="detail-content">
        <!-- 基本信息 -->
        <el-descriptions title="基本信息" :column="2" border>
          <el-descriptions-item label="工单号">
            {{ order.request_number }}
          </el-descriptions-item>
          <el-descriptions-item label="状态">
            <el-tag :type="getStatusType(order.status)">
              {{ getStatusText(order.status) }}
            </el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="报修标题" :span="2">
            {{ order.title }}
          </el-descriptions-item>
          <el-descriptions-item label="报修类别">
            {{ order.category_name }}
          </el-descriptions-item>
          <el-descriptions-item label="紧急程度">
            <el-tag :type="getUrgencyType(order.urgency_level)">
              {{ getUrgencyText(order.urgency_level) }}
            </el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="报修位置" :span="2">
            {{ order.location }}
          </el-descriptions-item>
          <el-descriptions-item label="创建时间">
            {{ formatDate(order.created_at) }}
          </el-descriptions-item>
          <el-descriptions-item label="更新时间">
            {{ formatDate(order.updated_at) }}
          </el-descriptions-item>
        </el-descriptions>

        <!-- 详细描述 -->
        <el-divider />
        <div class="section">
          <h3>详细描述</h3>
          <p class="description-text">{{ order.description }}</p>
        </div>

        <!-- 图片展示 -->
        <el-divider v-if="order.images && order.images.length > 0" />
        <div v-if="order.images && order.images.length > 0" class="section">
          <h3>现场照片</h3>
          <el-image
            v-for="(img, index) in order.images"
            :key="index"
            :src="getImageUrl(img)"
            :preview-src-list="order.images.map(i => getImageUrl(i))"
            fit="cover"
            class="order-image"
          />
        </div>

        <!-- 处理记录 -->
        <el-divider v-if="order.work_order" />
        <div v-if="order.work_order" class="section">
          <h3>处理记录</h3>
          <el-descriptions :column="2" border>
            <el-descriptions-item label="接单时间">
              {{ formatDate(order.work_order.accept_time) }}
            </el-descriptions-item>
            <el-descriptions-item label="开始时间">
              {{ formatDate(order.work_order.start_time) }}
            </el-descriptions-item>
            <el-descriptions-item label="完成时间">
              {{ formatDate(order.work_order.complete_time) }}
            </el-descriptions-item>
            <el-descriptions-item label="工时（小时）">
              {{ order.work_order.work_hours || '-' }}
            </el-descriptions-item>
            <el-descriptions-item label="评分" :span="2">
              <el-rate
                v-if="order.work_order.rating"
                v-model="order.work_order.rating"
                disabled
                show-score
              />
              <span v-else>-</span>
            </el-descriptions-item>
            <el-descriptions-item label="处理说明" :span="2">
              {{ order.work_order.solution_description || '暂无' }}
            </el-descriptions-item>
          </el-descriptions>

          <!-- 预测信息 -->
          <div v-if="order.duration_prediction && order.duration_prediction.can_predict" class="prediction-info">
            <el-alert
              title="维修时长预测"
              type="info"
              :closable="false"
              show-icon
            >
              <div class="prediction-content">
                <p v-if="order.duration_prediction.predicted_hours">
                  <strong>预测时长：</strong>{{ order.duration_prediction.predicted_hours }} 小时
                </p>
                <p>
                  <strong>历史平均：</strong>{{ order.duration_prediction.average_hours }} 小时
                </p>
                <p>
                  <strong>历史范围：</strong>{{ order.duration_prediction.min_hours }} - {{ order.duration_prediction.max_hours }} 小时
                </p>
                <p>
                  <strong>数据量：</strong>{{ order.duration_prediction.data_count }} 条历史记录
                </p>
                <p v-if="order.duration_prediction.r_squared">
                  <strong>模型准确度 (R²)：</strong>{{ (order.duration_prediction.r_squared * 100).toFixed(2) }}%
                </p>
              </div>
            </el-alert>
          </div>

          <!-- 处理结果图片 -->
          <div v-if="order.work_order.result_images && order.work_order.result_images.length > 0" class="result-images">
            <h4>处理结果照片</h4>
            <el-image
              v-for="(img, index) in order.work_order.result_images"
              :key="index"
              :src="getImageUrl(img)"
              :preview-src-list="order.work_order.result_images.map(i => getImageUrl(i))"
              fit="cover"
              class="order-image"
            />
          </div>
        </div>

        <!-- 操作按钮 -->
        <div class="action-buttons">
          <el-button
            v-if="order.status === 'assigned'"
            type="primary"
            @click="handleStart"
            :loading="actionLoading"
          >
            开始维修
          </el-button>

          <el-button
            v-if="order.status === 'in_progress'"
            type="success"
            @click="showCompleteDialog = true"
          >
            完成工单
          </el-button>
        </div>
      </div>
    </el-card>

    <!-- 完成工单对话框 -->
    <el-dialog v-model="showCompleteDialog" title="完成工单" width="600px">
      <el-form :model="completeForm" label-width="100px">
        <el-form-item label="处理说明" prop="solution">
          <el-input
            v-model="completeForm.solution"
            type="textarea"
            :rows="4"
            placeholder="请描述维修过程和结果"
          />
        </el-form-item>
        
        <el-form-item label="工时（小时）" prop="workHours">
          <el-input-number
            v-model="completeForm.workHours"
            :min="0"
            :max="999"
            :step="0.5"
            style="width: 100%"
          />
        </el-form-item>
        
        <el-form-item label="使用配件">
          <div class="parts-section">
            <el-button type="primary" size="small" @click="handleOpenPartsSelector">
              选择配件
            </el-button>
            <div v-if="selectedParts && selectedParts.length > 0" class="selected-parts-list">
              <el-tag
                v-for="(part, index) in selectedParts"
                :key="index"
                closable
                @close="removePart(index)"
                class="part-tag"
              >
                {{ part.part_name }} x{{ part.quantity }}
              </el-tag>
            </div>
            <div v-else class="no-parts-hint">未选择配件（可选）</div>
          </div>
        </el-form-item>
        
        <el-form-item label="结果照片">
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
                最多上传5张照片，单张不超过5MB
              </div>
            </template>
          </el-upload>
        </el-form-item>
      </el-form>
      
      <template #footer>
        <el-button @click="showCompleteDialog = false">取消</el-button>
        <el-button type="primary" @click="submitComplete" :loading="actionLoading">
          提交
        </el-button>
      </template>
    </el-dialog>

    <!-- 配件选择对话框 -->
    <el-dialog v-model="showPartsSelector" title="选择使用配件" width="800px">
      <div class="parts-selector">
        <el-input
          v-model="partsSearch"
          placeholder="搜索配件名称或编码"
          prefix-icon="Search"
          clearable
          @input="loadSpareParts"
          style="margin-bottom: 15px"
        />
        
        <el-table
          :data="availableParts"
          border
          stripe
          max-height="400"
          @selection-change="handlePartSelection"
        >
          <el-table-column type="selection" width="55" />
          <el-table-column prop="part_code" label="配件编码" width="120" />
          <el-table-column prop="part_name" label="配件名称" />
          <el-table-column prop="category" label="分类" width="100" />
          <el-table-column prop="specification" label="规格" width="120" />
          <el-table-column prop="current_stock" label="库存" width="80" />
          <el-table-column prop="unit_price" label="单价" width="80">
            <template #default="{ row }">
              ¥{{ row.unit_price.toFixed(2) }}
            </template>
          </el-table-column>
          <el-table-column label="数量" width="150">
            <template #default="{ row }">
              <el-input-number
                v-if="tempSelectedParts.has(row.id)"
                :model-value="tempSelectedParts.get(row.id).quantity"
                :min="1"
                :max="row.current_stock"
                size="small"
                @update:model-value="(val) => updatePartQuantity(row.id, val)"
              />
              <span v-else>-</span>
            </template>
          </el-table-column>
        </el-table>
      </div>
      
      <template #footer>
        <el-button @click="showPartsSelector = false">取消</el-button>
        <el-button type="primary" @click="confirmPartsSelection">确定</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { Plus, Search } from '@element-plus/icons-vue'
import { getOrderDetail, startOrder, completeOrder, getSpareParts } from '@/api/repair'
import dayjs from 'dayjs'

const route = useRoute()
const router = useRouter()
const loading = ref(false)
const actionLoading = ref(false)
const order = ref(null)
const showCompleteDialog = ref(false)

const completeForm = ref({
  solution: '',
  workHours: 0
})

const imageList = ref([])
const imageFiles = ref([])

// Spare parts selection
const showPartsSelector = ref(false)
const partsSearch = ref('')
const availableParts = ref([])
const selectedParts = ref([]) // Array of {part_id, part_name, quantity, unit_price}
const tempSelectedParts = ref(new Map()) // Temporary storage during selection

// Load order detail
const loadDetail = async () => {
  loading.value = true
  
  try {
    const res = await getOrderDetail(route.params.id)
    order.value = res.data
  } catch (error) {
    console.error('Failed to load detail:', error)
    ElMessage.error('加载失败')
  } finally {
    loading.value = false
  }
}

// Start order
const handleStart = async () => {
  actionLoading.value = true
  
  try {
    await startOrder(route.params.id)
    ElMessage.success('已开始处理')
    loadDetail()
  } catch (error) {
    console.error('Start failed:', error)
    ElMessage.error(error.response?.data?.message || '操作失败')
  } finally {
    actionLoading.value = false
  }
}

// Image upload handlers
const handleImageChange = (file, fileList) => {
  imageList.value = fileList
  imageFiles.value = fileList.map(f => f.raw).filter(Boolean)
}

const handleImageRemove = (file, fileList) => {
  imageList.value = fileList
  imageFiles.value = fileList.map(f => f.raw).filter(Boolean)
}

// Complete order
const submitComplete = async () => {
  if (!completeForm.value.solution) {
    ElMessage.warning('请输入处理说明')
    return
  }
  
  actionLoading.value = true
  
  try {
    const formData = new FormData()
    formData.append('solution_description', completeForm.value.solution)
    formData.append('work_hours', completeForm.value.workHours)
    
    // Add parts used data
    if (selectedParts.value.length > 0) {
      formData.append('parts_used', JSON.stringify(selectedParts.value))
    }
    
    imageFiles.value.forEach(file => {
      formData.append('result_images', file)
    })
    
    await completeOrder(route.params.id, formData)
    
    ElMessage.success('工单已完成')
    showCompleteDialog.value = false
    selectedParts.value = []
    loadDetail()
  } catch (error) {
    console.error('Complete failed:', error)
    ElMessage.error(error.response?.data?.message || '操作失败')
  } finally {
    actionLoading.value = false
  }
}

// Load spare parts
const loadSpareParts = async () => {
  try {
    console.log('Loading spare parts...')
    const params = {
      page: 1,
      page_size: 100,
      in_stock_only: true
    }
    if (partsSearch.value) {
      params.search = partsSearch.value
    }
    const res = await getSpareParts(params)
    console.log('Parts loaded:', res.data)
    availableParts.value = res.data.parts
  } catch (error) {
    console.error('Failed to load parts:', error)
    ElMessage.error('加载配件列表失败')
  }
}

// Handle open parts selector
const handleOpenPartsSelector = async () => {
  showPartsSelector.value = true
  await loadSpareParts()
}

// Handle part selection in table
const handlePartSelection = (selection) => {
  tempSelectedParts.value.clear()
  selection.forEach(part => {
    // Keep existing quantity or set default to 1
    const existing = selectedParts.value.find(p => p.part_id === part.id)
    tempSelectedParts.value.set(part.id, {
      part_id: part.id,
      part_name: part.part_name,
      quantity: existing ? existing.quantity : 1,
      unit_price: part.unit_price
    })
  })
}

// Check if part is selected
const isPartSelected = (partId) => {
  return tempSelectedParts.value.has(partId)
}

// Get part quantity
const getPartQuantity = (partId) => {
  const part = tempSelectedParts.value.get(partId)
  return part ? part.quantity : 1
}

// Update part quantity
const updatePartQuantity = (partId, quantity) => {
  const part = tempSelectedParts.value.get(partId)
  if (part) {
    part.quantity = quantity
  }
}

// Confirm parts selection
const confirmPartsSelection = () => {
  selectedParts.value = Array.from(tempSelectedParts.value.values())
  showPartsSelector.value = false
  ElMessage.success(`已选择 ${selectedParts.value.length} 个配件`)
}

// Remove selected part
const removePart = (index) => {
  selectedParts.value.splice(index, 1)
}

// Format date
const formatDate = (dateStr) => {
  if (!dateStr) return '-'
  return dayjs(dateStr).format('YYYY-MM-DD HH:mm:ss')
}

// Get image URL
const getImageUrl = (path) => {
  if (!path) return ''
  if (path.startsWith('http')) return path
  return `http://localhost:5000/uploads/${path}`
}

// Get status text
const getStatusText = (status) => {
  const map = {
    pending: '待处理',
    assigned: '已分配',
    in_progress: '处理中',
    completed: '已完成'
  }
  return map[status] || status
}

// Get status type
const getStatusType = (status) => {
  const map = {
    pending: 'info',
    assigned: 'warning',
    in_progress: '',
    completed: 'success'
  }
  return map[status] || ''
}

// Get urgency text
const getUrgencyText = (level) => {
  const map = {
    low: '一般',
    medium: '较急',
    high: '紧急'
  }
  return map[level] || level
}

// Get urgency type
const getUrgencyType = (level) => {
  const map = {
    low: 'info',
    medium: '',
    high: 'danger'
  }
  return map[level] || ''
}

onMounted(() => {
  loadDetail()
})
</script>

<style scoped>
.order-detail-page {
  padding: 0;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.detail-content {
  max-width: 1000px;
  margin: 0 auto;
}

.section {
  margin: 20px 0;
}

.section h3 {
  margin-bottom: 15px;
  color: #303133;
  font-size: 16px;
}

.description-text {
  line-height: 1.8;
  color: #606266;
  white-space: pre-wrap;
}

.order-image {
  width: 150px;
  height: 150px;
  margin-right: 10px;
  margin-bottom: 10px;
  border-radius: 4px;
  cursor: pointer;
}

.result-images {
  margin-top: 20px;
}

.result-images h4 {
  margin-bottom: 10px;
  color: #606266;
  font-size: 14px;
}

.action-buttons {
  margin-top: 30px;
  text-align: center;
}

.el-upload__tip {
  color: #909399;
  font-size: 12px;
  margin-top: 8px;
}

.parts-section {
  width: 100%;
}

.selected-parts-list {
  margin-top: 10px;
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.part-tag {
  margin-right: 0;
}

.no-parts-hint {
  margin-top: 10px;
  color: #909399;
  font-size: 13px;
}

.parts-selector {
  padding: 10px 0;
}

.prediction-info {
  margin-top: 20px;
}

.prediction-content p {
  margin: 8px 0;
  line-height: 1.6;
  color: #606266;
}

.prediction-content strong {
  color: #303133;
}
</style>
