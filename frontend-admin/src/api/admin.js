import request from './request'

// === Users Management ===
export function getUsers(params) {
  return request.get('/admin/users', { params })
}

export function createUser(data) {
  const formData = new FormData()
  for (let key in data) {
    if (data[key] !== null && data[key] !== undefined) {
      formData.append(key, data[key])
    }
  }
  return request.post('/admin/users', formData, {
    headers: { 'Content-Type': 'multipart/form-data' }
  })
}

export function updateUser(id, data) {
  const formData = new FormData()
  for (let key in data) {
    if (data[key] !== null && data[key] !== undefined) {
      formData.append(key, data[key])
    }
  }
  return request.put(`/admin/users/${id}`, formData, {
    headers: { 'Content-Type': 'multipart/form-data' }
  })
}

export function deleteUser(id) {
  return request.delete(`/admin/users/${id}`)
}

// === Student Profiles ===
export function getStudents(params) {
  return request.get('/admin/students', { params })
}

export function createStudent(data) {
  return request.post('/admin/students', data)
}

export function updateStudent(id, data) {
  return request.put(`/admin/students/${id}`, data)
}

export function deleteStudent(id) {
  return request.delete(`/admin/students/${id}`)
}

// === Worker Profiles ===
export function getWorkers(params) {
  return request.get('/admin/workers', { params })
}

export function createWorker(data) {
  return request.post('/admin/workers', data)
}

export function updateWorker(id, data) {
  return request.put(`/admin/workers/${id}`, data)
}

export function deleteWorker(id) {
  return request.delete(`/admin/workers/${id}`)
}

// === Categories ===
export function getCategories(params) {
  return request.get('/admin/categories', { params })
}

export function createCategory(data) {
  return request.post('/admin/categories', data)
}

export function updateCategory(id, data) {
  return request.put(`/admin/categories/${id}`, data)
}

export function deleteCategory(id) {
  return request.delete(`/admin/categories/${id}`)
}

// === Repair Requests ===
export function getRequests(params) {
  return request.get('/admin/requests', { params })
}

export function getRequestDetail(id) {
  return request.get(`/admin/requests/${id}`)
}

export function assignRequest(id, data) {
  return request.post(`/admin/requests/${id}/assign`, data)
}

export function cancelRequest(id) {
  return request.post(`/admin/requests/${id}/cancel`)
}

export function deleteRequest(id) {
  return request.delete(`/admin/requests/${id}`)
}

// === Work Orders ===
export function getWorkOrders(params) {
  return request.get('/admin/work-orders', { params })
}

export function getWorkOrderDetail(id) {
  return request.get(`/admin/work-orders/${id}`)
}

// === Notifications ===
export function getNotifications(params) {
  return request.get('/admin/notifications', { params })
}

export function createNotification(data) {
  return request.post('/admin/notifications', data)
}

export function deleteNotification(id) {
  return request.delete(`/admin/notifications/${id}`)
}

// === Area Zones ===
export function getAreaZones(params) {
  return request.get('/admin/area-zones', { params })
}

export function createAreaZone(data) {
  return request.post('/admin/area-zones', data)
}

export function updateAreaZone(id, data) {
  return request.put(`/admin/area-zones/${id}`, data)
}

export function deleteAreaZone(id) {
  return request.delete(`/admin/area-zones/${id}`)
}

// === Blacklist ===
export function getBlacklist(params) {
  return request.get('/admin/blacklist', { params })
}

export function addToBlacklist(data) {
  return request.post('/admin/blacklist', data)
}

export function removeFromBlacklist(id) {
  return request.delete(`/admin/blacklist/${id}`)
}

// === Evaluation Records ===
export function getEvaluations(params) {
  return request.get('/admin/evaluations', { params })
}

// === Chat Sessions ===
export function getChatSessions(params) {
  return request.get('/admin/chat-sessions', { params })
}

export function deleteChatSession(id) {
  return request.delete(`/admin/chat-sessions/${id}`)
}

// === File Uploads ===
export function getFileUploads(params) {
  return request.get('/admin/file-uploads', { params })
}

export function deleteFileUpload(id) {
  return request.delete(`/admin/file-uploads/${id}`)
}

// === Classification Logs ===
export function getClassificationLogs(params) {
  return request.get('/admin/classification-logs', { params })
}

// === Statistics ===
export function getDailyStatistics(params) {
  return request.get('/admin/statistics/daily', { params })
}

// === Announcements ===
export function getAnnouncements(params) {
  return request.get('/admin/announcements', { params })
}

export function createAnnouncement(data) {
  return request.post('/admin/announcements', data)
}

export function updateAnnouncement(id, data) {
  return request.put(`/admin/announcements/${id}`, data)
}

export function deleteAnnouncement(id) {
  return request.delete(`/admin/announcements/${id}`)
}

// === System Configs ===
export function getConfigs(params) {
  return request.get('/admin/configs', { params })
}

export function updateConfig(id, data) {
  return request.put(`/admin/configs/${id}`, data)
}

// === Operation Logs ===
export function getOperationLogs(params) {
  return request.get('/admin/logs', { params })
}

// === Spark Analysis ===
export function getSparkTasks(params) {
  return request.get('/admin/spark/tasks', { params })
}

export function runSparkETL(data) {
  return request.post('/admin/spark/etl/run', data)
}

export function generateSparkReport(data) {
  return request.post('/admin/spark/report/generate', data)
}

export function getSparkReports(params) {
  return request.get('/admin/spark/reports', { params })
}

export function getSparkReportDetail(id) {
  return request.get(`/admin/spark/reports/${id}`)
}

export function exportSparkReport(id) {
  return request.get(`/admin/spark/reports/${id}/export`, {
    responseType: 'blob'
  })
}

export function getETLResults(params) {
  return request.get('/admin/spark/etl-results', { params })
}
