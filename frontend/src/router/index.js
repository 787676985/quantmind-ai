import { createRouter, createWebHistory } from 'vue-router'
import Dashboard from '../views/Dashboard.vue'

const routes = [
  {
    path: '/login',
    name: 'Login',
    component: () => import('../views/Login.vue')
  },
  {
    path: '/',
    name: 'Dashboard',
    component: Dashboard,
    meta: { requiresAuth: true }
  },
  {
    path: '/stocks',
    name: 'StockPool',
    component: () => import('../views/StockPool.vue'),
    meta: { requiresAuth: true }
  },
  {
    path: '/stock/:tsCode',
    name: 'StockDetail',
    component: () => import('../views/StockDetail.vue'),
    meta: { requiresAuth: true }
  },
  {
    path: '/backtest',
    name: 'Backtest',
    component: () => import('../views/Backtest.vue'),
    meta: { requiresAuth: true }
  },
  {
    path: '/ai',
    name: 'AIAnalysis',
    component: () => import('../views/AIAnalysis.vue'),
    meta: { requiresAuth: true }
  },
  {
    path: '/channels',
    name: 'ChannelManage',
    component: () => import('../views/ChannelManage.vue'),
    meta: { requiresAuth: true }
  },
  {
    path: '/portfolio',
    name: 'PortfolioDiagnosis',
    component: () => import('../views/PortfolioDiagnosis.vue'),
    meta: { requiresAuth: true }
  },
  {
    path: '/notifications',
    name: 'NotificationHistory',
    component: () => import('../views/NotificationHistory.vue'),
    meta: { requiresAuth: true }
  }
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

router.beforeEach((to, from, next) => {
  const token = localStorage.getItem('token')
  if (to.path === '/login') {
    if (token) {
      next('/')
    } else {
      next()
    }
  } else if (to.meta.requiresAuth && !token) {
    next('/login')
  } else {
    next()
  }
})

export default router
