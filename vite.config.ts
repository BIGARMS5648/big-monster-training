import { defineConfig } from 'vitest/config';
import { viteSingleFile } from 'vite-plugin-singlefile';
export default defineConfig({ plugins: [viteSingleFile()], build: { target: 'es2022', chunkSizeWarningLimit: 4000 }, test: { include: ['tests/**/*.test.ts', 'tools/**/*.test.ts'] } });
