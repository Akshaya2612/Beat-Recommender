import tailwindcss from '@tailwindcss/vite';
import react from '@vitejs/plugin-react';
import { fileURLToPath } from 'node:url';
import { defineConfig } from 'vitest/config';

// GitHub Pages serves the site from /hit-radar/, so only the production build needs that base.
export default defineConfig(({ command }) => ({
  base: command === 'build' ? '/hit-radar/' : '/',
  plugins: [react(), tailwindcss()],
  resolve: { alias: { '@': fileURLToPath(new URL('./src', import.meta.url)) } },
  test: { environment: 'jsdom' },
}));
