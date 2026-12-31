import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

const apiPort = process.env.ROAD_E2E_API_PORT ?? "8000";
const frontendPort = Number(process.env.ROAD_E2E_FRONTEND_PORT ?? "5173");

export default defineConfig({
  plugins: [react()],
  server: {
    port: frontendPort,
    strictPort: true,
    proxy: {
      "/api": {
        target: `http://127.0.0.1:${apiPort}`,
        changeOrigin: true,
      },
    },
  },
});