<template>
  <div class="stock-alert">
    <el-card>
      <template #header>
        <div class="card-header">
          <span>库存预警 ({{ alertParts.length }} 项)</span>
          <el-button type="danger" @click="exportProcurementList">导出采购清单</el-button>
        </div>
      </template>
      
      <el-table :data="alertParts" stripe v-loading="loading" :row-class-name="getRowClass">
        <el-table-column prop="part_code" label="配件编码" width="120" />
        <el-table-column prop="part_name" label="配件名称" />
        <el-table-column prop="category" label="分类" width="100" />
        <el-table-column prop="current_stock" label="当前库存" width="100">
          <template #default="{ row }">
            <el-tag :type="row.current_stock === 0 ? 'danger' : 'warning'">
              {{ row.current_stock }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="min_stock" label="最低库存" width="100" />
        <el-table-column label="缺口" width="100">
          <template #default="{ row }">
            <span style="color: #f56c6c; font-weight: bold;">
              {{ row.min_stock - row.current_stock }}
            </span>
          </template>
        </el-table-column>
        <el-table-column prop="unit_price" label="单价" width="100">
          <template #default="{ row }">
            ¥{{ row.unit_price.toFixed(2) }}
          </template>
        </el-table-column>
        <el-table-column prop="supplier" label="供应商" width="120" />
        <el-table-column label="操作" width="150">
          <template #default="{ row }">
            <el-button size="small" type="primary" @click="showStockDialog(row)">
              补货
            </el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>
    
    <!-- Stock Adjustment Dialog -->
    <el-dialog v-model="stockDialogVisible" title="库存补货" width="500px">
      <el-form :model="stockForm" label-width="100px">
        <el-form-item label="配件名称">
          <el-input :value="currentPart?.part_name" disabled />
        </el-form-item>
        <el-form-item label="当前库存">
          <el-input :value="currentPart?.current_stock" disabled />
        </el-form-item>
        <el-form-item label="补货数量" required>
          <el-input-number v-model="stockForm.quantity" :min="1" :max="999" />
        </el-form-item>
        <el-form-item label="备注">
          <el-input v-model="stockForm.reason" type="textarea" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="stockDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="submitStockAdjustment" :loading="submitting">
          确认补货
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { getSpareParts, adjustStock } from '@/api/equipment'

const loading = ref(false)
const submitting = ref(false)
const alertParts = ref([])
const stockDialogVisible = ref(false)
const currentPart = ref(null)

const stockForm = reactive({
  quantity: 1,
  reason: '库存预警补货'
})

const loadAlertParts = async () => {
  loading.value = true
  try {
    const res = await getSpareParts({
      page: 1,
      page_size: 100
    })
    alertParts.value = (res.data.parts || []).filter(p => p.is_low_stock)
  } catch (error) {
    console.error('Failed to load alerts:', error)
  } finally {
    loading.value = false
  }
}

const showStockDialog = (part) => {
  currentPart.value = part
  stockForm.quantity = part.min_stock - part.current_stock
  stockForm.reason = '库存预警补货'
  stockDialogVisible.value = true
}

const submitStockAdjustment = async () => {
  submitting.value = true
  try {
    await adjustStock(currentPart.value.id, {
      quantity: stockForm.quantity,
      transaction_type: 'in',
      reason: stockForm.reason
    })
    ElMessage.success('补货成功')
    stockDialogVisible.value = false
    loadAlertParts()
  } catch (error) {
    console.error('Stock adjustment failed:', error)
  } finally {
    submitting.value = false
  }
}

const exportProcurementList = () => {
  const csvContent = "data:text/csv;charset=utf-8,\uFEFF" + 
    "配件编码,配件名称,分类,当前库存,最低库存,缺口,供应商,单价\n" +
    alertParts.value.map(p => 
      `${p.part_code},${p.part_name},${p.category},${p.current_stock},${p.min_stock},${p.min_stock - p.current_stock},${p.supplier},${p.unit_price}`
    ).join("\n")
  
  const link = document.createElement('a')
  link.href = encodeURI(csvContent)
  link.download = `采购清单_${new Date().toLocaleDateString()}.csv`
  link.click()
  ElMessage.success('导出成功')
}

const getRowClass = ({ row }) => {
  return row.current_stock === 0 ? 'zero-stock-row' : ''
}

onMounted(() => {
  loadAlertParts()
})
</script>

<style scoped>
.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

:deep(.zero-stock-row) {
  background-color: #fef0f0 !important;
}
</style>
