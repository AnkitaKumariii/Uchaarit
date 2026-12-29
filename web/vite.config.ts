import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

export default defineConfig({
  plugins: [react()],
  build: { rolldownOptions: { input: ['index.html', 'privacy.html'] } },
  server: {
    proxy: { '/talk': { target: 'ws://127.0.0.1:8000', ws: true }, '/challenge': { target: 'ws://127.0.0.1:8000', ws: true }, '/topics': 'http://127.0.0.1:8000', '/account': 'http://127.0.0.1:8000', '/pronunciation': 'http://127.0.0.1:8000', '/extras': 'http://127.0.0.1:8000', '/guide': 'http://127.0.0.1:8000', '/cowork': 'http://127.0.0.1:8000' },
  },
})
