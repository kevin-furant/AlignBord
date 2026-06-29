import axios from 'axios'

const api = axios.create({
  baseURL: '/api',
  timeout: 30000
})

// ── 请求拦截器：自动添加 token ──
api.interceptors.request.use(config => {
  const token = localStorage.getItem('alignbord_token')
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

// ── 响应拦截器：401 → 跳转登录 ──
api.interceptors.response.use(
  res => res,
  err => {
    if (err.response?.status === 401) {
      localStorage.removeItem('alignbord_token')
      if (window.location.hash !== '#/login') {
        window.location.hash = '#/login'
      }
    }
    return Promise.reject(err)
  }
)

// ── 认证 ──
export function login(username, password) {
  return api.post('/login', { username, password })
}

export function getMe() {
  return api.get('/me')
}

// ── 文件上传 ──
export function uploadFile(formData) {
  return api.post('/upload', formData, {
    headers: { 'Content-Type': 'multipart/form-data' }
  })
}

// ── 查询（按批次名） ──
export function queryTable(tableName, page = 1, size = 20) {
  return api.get(`/tables/${tableName}`, {
    params: { page, size }
  })
}

// ── 查询（按基因组名称） ──
export function queryByGenome(genomeName, page = 1, size = 20) {
  return api.get('/batches', {
    params: { genome_name: genomeName, page, size }
  })
}

// ── 获取所有批次列表 ──
export function listTables() {
  return api.get('/tables')
}

// ── 导出 ──
export function exportTable(tableName) {
  return api.get(`/tables/${tableName}/export`, {
    responseType: 'blob'
  })
}

// ── 用户管理 ──
export function createUser(username, password, role = 'user') {
  return api.post('/users', { username, password, role })
}

export function listUsers() {
  return api.get('/users')
}
