import { createRouter, createWebHistory } from 'vue-router'

import Overview from '@/views/Overview.vue'
import VisitDeskView from '@/views/VisitDeskView.vue'
import WorkbenchView from '@/views/WorkbenchView.vue'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/', name: 'overview', component: Overview },
    // 上门协调台是固定路径，必须放在 /:moduleKey 之前，否则会被当成模块 key
    { path: '/visit-desk', name: 'visit-desk', component: VisitDeskView },
    { path: '/:moduleKey', name: 'module', component: WorkbenchView, props: true },
  ],
})

export default router
