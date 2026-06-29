import { createRouter, createWebHashHistory } from 'vue-router'

const routes = [
  {
    path: '/login',
    name: 'Login',
    component: () => import('../views/LoginView.vue'),
    meta: { title: '登录', noAuth: true }
  },
  {
    path: '/',
    redirect: '/upload'
  },
  {
    path: '/upload',
    name: 'Upload',
    component: () => import('../views/UploadView.vue'),
    meta: { title: '上传测序结果' }
  },
  {
    path: '/query',
    name: 'Query',
    component: () => import('../views/QueryView.vue'),
    meta: { title: '查询批次数据' }
  },
  {
    path: '/users',
    name: 'Users',
    component: () => import('../views/UserManagement.vue'),
    meta: { title: '用户管理' }
  }
]

const router = createRouter({
  history: createWebHashHistory(),
  routes
})

router.beforeEach((to, _from, next) => {
  if (to.meta.noAuth) {
    next()
    return
  }
  const token = localStorage.getItem('alignbord_token')
  if (!token) {
    next('/login')
  } else {
    next()
  }
})

export default router
