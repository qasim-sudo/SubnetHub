// Vite settings for the SubnetHub frontend.
import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

export default defineConfig({
  plugins: [vue()],
  server: {
    // During development, send every /api request to the FastAPI backend.
    // On the VMs, Nginx does the same job, so the frontend code never changes.
    proxy: {
      '/api': 'http://127.0.0.1:8000',
    },
  },
})
