import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

const backend = 'http://127.0.0.1:8765';
export default defineConfig({
  plugins: [react()],
  build: { manifest: true },
  server: {
    proxy: {
      '/api': backend, // Includes /api/docs and /api/redoc.
      '/openapi.json': backend,
      '/mcp': backend,
      '/healthz': backend,
      '/readyz': backend,
    },
  },
});
