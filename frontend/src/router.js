// The pages of the app and their URLs.
import { createRouter, createWebHistory } from 'vue-router'
import HomePage from './pages/HomePage.vue'
import NotFoundPage from './pages/NotFoundPage.vue'

const routes = [
  { path: '/', component: HomePage },
  // Any other URL shows the "not found" page.
  { path: '/:pathMatch(.*)*', component: NotFoundPage },
]

const router = createRouter({
  history: createWebHistory(),
  routes: routes,
})

export default router
