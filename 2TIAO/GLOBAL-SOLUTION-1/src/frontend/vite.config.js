import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// /api é redirecionado para o backend FastAPI (uvicorn na porta 8000)
export default defineConfig({
  plugins: [react()],
  // build vai para ../../public, servido pela Vercel junto com a API (index.py)
  build: { outDir: '../../public', emptyOutDir: true },
  server: { port: 5173, proxy: { '/api': 'http://localhost:8000' } },
  preview: { port: 4173, proxy: { '/api': 'http://localhost:8000' } },
})
