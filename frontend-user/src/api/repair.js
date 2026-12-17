import request from './request'

export function createRequest(formData) {
  return request.post('/requests', formData, {
    headers: { 'Content-Type': 'multipart/form-data' }
  })
}

export function getRequests(params) {
  return request.get('/requests', { params })
}

export function getRequestDetail(id) {
  return request.get(`/requests/${id}`)
}

export function cancelRequest(id) {
  return request.put(`/requests/${id}/cancel`)
}

export function getCategories() {
  return request.get('/categories')
}

export function classifyPreview(data) {
  return request.post('/classify-preview', data)
}

export function rateRequest(id, data) {
  return request.post(`/requests/${id}/rate`, data)
}

// Get duration prediction for a request
export function getDurationPrediction(id, workHours = null) {
  const params = workHours ? { work_hours: workHours } : {}
  return request.get(`/requests/${id}/predict-duration`, { params })
}

// Get repair request statistics for dashboard
export function getRequestsStats() {
  return request.get('/requests/stats')
}

// Get announcements
export function getAnnouncements(params) {
  return request.get('/announcements', { params })
}
