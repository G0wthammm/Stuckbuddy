import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// In development, /api requests are forwarded to the FastAPI server.
export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      '/api': 'http://localhost:8000',
    },
  },
})
