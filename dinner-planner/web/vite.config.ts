import {defineConfig} from 'vite';
import react from '@vitejs/plugin-react';

// `npm run dev` serves the page on 5173 and passes /api on to the Python
// server on 8080. `npm run build` writes web/dist, which the server serves.
export default defineConfig({
  plugins: [react()],
  server: {proxy: {'/api': 'http://127.0.0.1:8080'}, fs: {allow: ['..']}},
  build: {chunkSizeWarningLimit: 2000},
  test: {environment: 'jsdom'},
});
