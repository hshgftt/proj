import { createRouter, createWebHistory } from 'vue-router'
import { TOKEN_KEY } from '../api/client'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    {
      path: '/login',
      name: 'login',
      component: () => import('../views/LoginView.vue'),
      meta: { public: true },
    },
    {
      path: '/',
      component: () => import('../layouts/AppLayout.vue'),
      children: [
        { path: '', redirect: '/projects' },
        {
          path: 'projects',
          name: 'projects',
          component: () => import('../views/ProjectListView.vue'),
        },
        {
          path: 'projects/:id',
          name: 'project-plan',
          component: () => import('../views/ProjectPlanView.vue'),
          props: true,
        },
        {
          path: 'projects/:id/sub/:subId',
          name: 'sub-target',
          component: () => import('../views/TargetDefView.vue'),
          props: true,
        },
        {
          path: 'platforms',
          name: 'platforms',
          component: () => import('../views/PlatformView.vue'),
        },
      ],
    },
    { path: '/:pathMatch(.*)*', redirect: '/projects' },
  ],
})

router.beforeEach((to) => {
  if (to.meta.public) return true
  if (!localStorage.getItem(TOKEN_KEY)) {
    return { name: 'login', query: { redirect: to.fullPath } }
  }
  return true
})

export default router
