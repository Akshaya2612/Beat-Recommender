import react from '@vitejs/plugin-react';
import { defineConfig } from 'vitest/config';

// GitHub Pages serves the site from /hit-radar/, so only the production build needs that base.
export default defineConfig(({ command }) => ({
  base: command === 'build' ? '/hit-radar/' : '/',
  plugins: [react()],
  test: { environment: 'jsdom' },
}));
