// The pages of the app and their URLs.
import { createRouter, createWebHistory } from 'vue-router'
import { currentUser, isAdmin, loadCurrentUserOnce } from './auth.js'
import HomePage from './pages/HomePage.vue'
import LoginPage from './pages/LoginPage.vue'
import RegisterPage from './pages/RegisterPage.vue'
import AccountPage from './pages/AccountPage.vue'
import DevicesPage from './pages/DevicesPage.vue'
import RequestsPage from './pages/RequestsPage.vue'
import MyIpsPage from './pages/MyIpsPage.vue'
import LabsPage from './pages/LabsPage.vue'
import AdminRequestsPage from './pages/AdminRequestsPage.vue'
import NotFoundPage from './pages/NotFoundPage.vue'

const routes = [
  { path: '/', component: HomePage },
  { path: '/login', component: LoginPage },
  { path: '/register', component: RegisterPage },
  // meta.needsLogin: only for logged-in users
  { path: '/account', component: AccountPage, meta: { needsLogin: true } },
  { path: '/devices', component: DevicesPage, meta: { needsLogin: true } },
  { path: '/requests', component: RequestsPage, meta: { needsLogin: true } },
  { path: '/my-ips', component: MyIpsPage, meta: { needsLogin: true } },
  { path: '/labs', component: LabsPage, meta: { needsLogin: true } },
  // meta.needsAdmin: only for admins
  { path: '/admin/requests', component: AdminRequestsPage, meta: { needsLogin: true, needsAdmin: true } },
  // Any other URL shows the "not found" page.
  { path: '/:pathMatch(.*)*', component: NotFoundPage },
]

const router = createRouter({
  history: createWebHistory(),
  routes: routes,
})

// Before every page change: if the page needs a login and nobody is logged in,
// go to the login page instead. The backend still checks every request (401/403);
// this only saves the user from seeing an empty page.
router.beforeEach(async function (to) {
  await loadCurrentUserOnce()
  if (to.meta.needsLogin && currentUser.value === null) {
    return '/login'
  }
  // A normal user who types an admin URL goes back to the start page.
  if (to.meta.needsAdmin && !isAdmin()) {
    return '/'
  }
  return true
})

export default router
