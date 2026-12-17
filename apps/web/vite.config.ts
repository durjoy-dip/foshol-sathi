import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

const backend = 'http://127.0.0.1:8765';
export default defineConfig({
  plugins: [react(), {
    name: 'absolute-social-images',
    apply: 'build',
    transformIndexHtml(html) {
      // Social crawlers need an absolute URL for the hashed hero image.
      const origin = html.match(/property="og:url" content="([^"]+)"/)?.[1];
      return origin ? html.replace(/((?:og|twitter):image" content=")/g, '$1' + new URL(origin).origin) : html;
    },
  }],
  build: {
    manifest: true,
    rollupOptions: {
      output: {
        // The web manifest is static JSON, so its icon needs a stable path.
        assetFileNames: asset => asset.names.includes('favicon.svg')
          ? 'assets/favicon.svg' : 'assets/[name]-[hash][extname]',
      },
    },
  },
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
