import request from './request'

export function adminLogin(data) {
  return request.post('/auth/login', data)
}

export function getAdminProfile() {
  return request.get('/auth/profile')
}

export function updateProfile(data) {
  return request.put('/auth/profile', data)
}

export function changePassword(data) {
  return request.put('/auth/change-password', data)
}
