import request from './request'

// === Equipment Assets ===
export function getEquipment(params) {
  return request.get('/admin/equipment', { params })
}

export function getEquipmentDetail(id) {
  return request.get(`/admin/equipment/${id}`)
}

export function createEquipment(data) {
  return request.post('/admin/equipment', data)
}

export function updateEquipment(id, data) {
  return request.put(`/admin/equipment/${id}`, data)
}

export function deleteEquipment(id) {
  return request.delete(`/admin/equipment/${id}`)
}

export function generateQRCodes() {
  return request.post('/admin/equipment/generate-qr-codes')
}

export function getEquipmentRepairHistory(equipmentId, params) {
  return request.get(`/admin/equipment/${equipmentId}/repair-history`, { params })
}

// === Spare Parts Inventory ===
export function getSpareParts(params) {
  return request.get('/admin/inventory/parts', { params })
}

export function getSparePartDetail(id) {
  return request.get(`/admin/inventory/parts/${id}`)
}

export function createSparePart(data) {
  return request.post('/admin/inventory/parts', data)
}

export function updateSparePart(id, data) {
  return request.put(`/admin/inventory/parts/${id}`, data)
}

export function adjustStock(id, data) {
  return request.post(`/admin/inventory/parts/${id}/stock`, data)
}

// === Inventory Transactions ===
export function getTransactions(params) {
  return request.get('/admin/inventory/transactions', { params })
}

// === Equipment Maintenance ===
export function getMaintenanceOrders(params) {
  return request.get('/admin/equipment-maintenance', { params })
}

export function getMaintenanceDetail(id) {
  return request.get(`/admin/equipment-maintenance/${id}`)
}

export function createMaintenance(data) {
  return request.post('/admin/equipment-maintenance', data)
}

export function updateMaintenance(id, data) {
  return request.put(`/admin/equipment-maintenance/${id}`, data)
}

export function completeMaintenance(id, data) {
  return request.post(`/admin/equipment-maintenance/${id}/complete`, data)
}

export function deleteMaintenance(id) {
  return request.delete(`/admin/equipment-maintenance/${id}`)
}
