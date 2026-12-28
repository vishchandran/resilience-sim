import fs from 'node:fs'
import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  server: {
    host: '127.0.0.1',
    port: 5178,
    strictPort: true,
    https: {
      key: fs.readFileSync(process.env.JOURNEY_TLS_KEY),
      cert: fs.readFileSync(process.env.JOURNEY_TLS_CERT),
    },
  },
})
