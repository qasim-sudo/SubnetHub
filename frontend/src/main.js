// Starts the Vue app: loads the theme, the router and the main layout.
import { createApp } from 'vue'
import App from './App.vue'
import router from './router.js'
import { loadSavedTheme } from './theme.js'
import './style.css'

loadSavedTheme()

const app = createApp(App)
app.use(router)
app.mount('#app')
