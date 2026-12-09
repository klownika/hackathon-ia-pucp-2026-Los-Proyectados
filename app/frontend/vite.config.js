import { defineConfig, loadEnv } from 'vite'
import react from '@vitejs/plugin-react'

// En desarrollo, /api y /health se redirigen al backend de la plataforma (Docker, puerto 3000).
// Así el frontend usa rutas relativas igual que en producción, donde FastAPI sirve dist/.
// BACKEND_URL cambia el destino; se lee del entorno o de .env.
export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), '')
  const backend = env.BACKEND_URL || 'http://localhost:3000'

  return {
    plugins: [react()],
    server: {
      port: 5173,
      proxy: {
        '/api': backend,
        '/health': backend
      }
    }
  }
})
