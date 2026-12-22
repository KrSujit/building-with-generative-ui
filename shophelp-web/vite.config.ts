import {defineConfig} from 'vitest/config';
import react from '@vitejs/plugin-react';

// During development, Vite passes /chat on to the Python agent.
// If the agent runs on another port, start Vite with SHOPHELP_PORT set to it.
const agentPort = process.env.SHOPHELP_PORT ?? '8000';

export default defineConfig({
  plugins: [react()],
  server: {proxy: {'/chat': `http://localhost:${agentPort}`}},
  test: {environment: 'jsdom'},
});
