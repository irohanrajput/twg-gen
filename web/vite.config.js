import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

const API_URL = process.env.API_URL || "http://localhost:8100";

export default defineConfig({
  plugins: [react()],
  server: { proxy: { "/api": API_URL, "/openapi.json": API_URL } },
});
