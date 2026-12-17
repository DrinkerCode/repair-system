import request from './request'

export function sendMessage(data) {
  return request.post('/chat/send', data)
}

export function getChatHistory(params) {
  return request.get('/chat/history', { params })
}

export function createSession() {
  return request.post('/chat/sessions')
}
