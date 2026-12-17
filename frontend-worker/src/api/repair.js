import request from './request'

// Get available orders (pending orders that can be accepted)
export function getAvailableOrders(params) {
  return request.get('/worker/available-orders', { params })
}

// Get my assigned orders
export function getMyOrders(params) {
  return request.get('/worker/my-orders', { params })
}

// Get order detail
export function getOrderDetail(id) {
  return request.get(`/requests/${id}`)
}

// Accept an order
export function acceptOrder(id) {
  return request.post(`/worker/orders/${id}/accept`)
}

// Start working on an order
export function startOrder(id) {
  return request.put(`/worker/orders/${id}/start`)
}

// Complete an order with solution and images
export function completeOrder(id, formData) {
  return request.put(`/worker/orders/${id}/complete`, formData, {
    headers: { 'Content-Type': 'multipart/form-data' }
  })
}

// Get available spare parts for workers
export function getSpareParts(params) {
  return request.get('/worker/spare-parts', { params })
}

// Get worker statistics
export function getWorkerStatistics() {
  return request.get('/worker/statistics')
}

// Get repair categories
export function getCategories() {
  return request.get('/categories')
}

// Get announcements
export function getAnnouncements(params) {
  return request.get('/worker/announcements', { params })
}

// Get duration prediction for a request
export function getDurationPrediction(id, workHours = null) {
  const params = workHours ? { work_hours: workHours } : {}
  return request.get(`/requests/${id}/predict-duration`, { params })
}
