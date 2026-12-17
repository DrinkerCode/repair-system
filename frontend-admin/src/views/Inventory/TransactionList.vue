<template>
  <div class="transaction-list">
    <!-- Search Form -->
    <el-card class="search-card">
      <el-form :inline="true" :model="searchForm">
        <el-form-item label="配件">
          <el-input v-model="searchForm.part_name" placeholder="请输入配件名称" clearable />
        </el-form-item>
        <el-form-item label="交易类型">
          <el-select v-model="searchForm.transaction_type" placeholder="全部" clearable>
            <el-option label="入库" value="in" />
            <el-option label="出库" value="out" />
            <el-option label="调整" value="adjust" />
            <el-option label="扣减" value="deduction" />
          </el-select>
        </el-form-item>
        <el-form-item label="日期范围">
          <el-date-picker
            v-model="dateRange"
            type="daterange"
            range-separator="至"
            start-placeholder="开始日期"
            end-placeholder="结束日期"
            value-format="YYYY-MM-DD"
          />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="loadTransactions">查询</el-button>
          <el-button @click="resetSearch">重置</el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <!-- Transaction Table -->
    <el-card class="table-card">
      <el-table :data="transactionList" stripe v-loading="loading">
        <el-table-column prop="id" label="ID" width="80" />
        <el-table-column prop="part_code" label="配件编码" width="130" />
        <el-table-column prop="part_name" label="配件名称" min-width="130" />
        <el-table-column prop="transaction_type" label="交易类型" width="100">
          <template #default="{ row }">
            <el-tag :type="getTypeColor(row.transaction_type)">
              {{ getTypeText(row.transaction_type) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="quantity" label="数量" width="100">
          <template #default="{ row }">
            <span :style="{ color: row.quantity < 0 ? '#f56c6c' : '#67c23a', fontWeight: 'bold' }">
              {{ row.quantity > 0 ? '+' : '' }}{{ row.quantity }}
            </span>
          </template>
        </el-table-column>
        <el-table-column prop="stock_before" label="调整前库存" width="110" />
        <el-table-column prop="stock_after" label="调整后库存" width="110" />
        <el-table-column prop="related_work_order_number" label="关联工单" width="180" show-overflow-tooltip>
          <template #default="{ row }">
            {{ row.related_work_order_number || '-' }}
          </template>
        </el-table-column>
        <el-table-column prop="operator_name" label="操作人" width="100" />
        <el-table-column prop="reason" label="备注" min-width="200" show-overflow-tooltip />
        <el-table-column prop="created_at" label="交易时间" width="180" />
      </el-table>

      <!-- Pagination -->
      <el-pagination
        v-model:current-page="pagination.page"
        v-model:page-size="pagination.page_size"
        :total="pagination.total"
        layout="total, prev, pager, next"
        @current-change="loadTransactions"
        style="margin-top: 20px; justify-content: flex-end;"
      />
    </el-card>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { getTransactions } from '@/api/equipment'

const loading = ref(false)
const transactionList = ref([])
const dateRange = ref([])

const searchForm = reactive({
  part_name: '',
  transaction_type: '',
  start_date: '',
  end_date: ''
})

const pagination = reactive({
  page: 1,
  page_size: 10,
  total: 0
})

const loadTransactions = async () => {
  loading.value = true
  try {
    // Set date range if selected
    if (dateRange.value && dateRange.value.length === 2) {
      searchForm.start_date = dateRange.value[0]
      searchForm.end_date = dateRange.value[1]
    } else {
      searchForm.start_date = ''
      searchForm.end_date = ''
    }

    const params = {
      part_name: searchForm.part_name || undefined,
      transaction_type: searchForm.transaction_type || undefined,
      start_date: searchForm.start_date || undefined,
      end_date: searchForm.end_date || undefined,
      page: pagination.page,
      page_size: pagination.page_size
    }
    const res = await getTransactions(params)
    transactionList.value = res.data.transactions || []
    pagination.total = res.data.total || 0
  } catch (error) {
    console.error('Failed to load transactions:', error)
  } finally {
    loading.value = false
  }
}

const resetSearch = () => {
  Object.keys(searchForm).forEach(key => searchForm[key] = '')
  dateRange.value = []
  pagination.page = 1
  loadTransactions()
}

const getTypeText = (type) => {
  const map = {
    in: '入库',
    out: '出库',
    adjust: '调整',
    deduction: '扣减'
  }
  return map[type] || type
}

const getTypeColor = (type) => {
  const map = {
    in: 'success',
    out: 'danger',
    adjust: 'warning',
    deduction: 'info'
  }
  return map[type] || ''
}

onMounted(() => {
  loadTransactions()
})
</script>

<style scoped>
.search-card {
  margin-bottom: 20px;
}
</style>
