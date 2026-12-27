import path from "node:path";
import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { defineConfig } from "vitest/config";

export default defineConfig({
  plugins: [react(), tailwindcss()],
  resolve: { alias: { "@": path.resolve(import.meta.dirname, "src") } },
  server: {
    proxy: {
      // The backend only accepts its own address as Host and Origin (AD-8).
      "/api": {
        target: "http://localhost:8000",
        changeOrigin: true,
        headers: { origin: "http://localhost:8000" },
      },
      "/ws": {
        target: "ws://localhost:8000",
        ws: true,
        changeOrigin: true,
        headers: { origin: "http://localhost:8000" },
      },
    },
  },
  test: { include: ["src/**/*.test.ts"] },
});
