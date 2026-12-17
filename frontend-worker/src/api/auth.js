import request from './request'

// Worker login
export function login(data) {
  return request.post('/auth/login', data)
}

// Worker register
export function register(data) {
  return request.post('/auth/register', data)
}

// Get current user profile
export function getProfile() {
  return request.get('/auth/profile')
}

// Update user profile
export function updateProfile(data) {
  return request.put('/auth/profile', data)
}

// Change password
export function changePassword(data) {
  return request.put('/auth/password', data)
}
