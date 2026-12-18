import {defineConfig} from 'vitest/config';
import react from '@vitejs/plugin-react';

// During development, Vite passes /chat on to the Python agent.
export default defineConfig({
  plugins: [react()],
  server: {proxy: {'/chat': 'http://localhost:8000'}},
  test: {environment: 'jsdom'},
});
