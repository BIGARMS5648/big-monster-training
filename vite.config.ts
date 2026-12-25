import { defineConfig } from 'vitest/config';
import { viteSingleFile } from 'vite-plugin-singlefile';
export default defineConfig({ base: './', plugins: [viteSingleFile()], build: { target: 'es2022', chunkSizeWarningLimit: 4000 }, test: { include: process.env.SIM ? ['tools/**/*.test.ts'] : ['tests/**/*.test.ts'] } });
