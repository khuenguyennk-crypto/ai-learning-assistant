import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],

  // Đọc file .env ở thư mục gốc dự án (dùng chung với backend)
  envDir: '..',

  server: {
    port: 5173,
    // Gọi /api/... sẽ được chuyển tới Django -> không lo lỗi CORS
    proxy: {
      '/api': 'http://127.0.0.1:8000',
    },
  },
})
