import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// The frontend calls relative `/api/...` paths; Vite forwards them to the
// FastAPI backend, so no CORS setup is needed. Test configs point
// YAPPIFY_API_URL at an isolated test backend.
const apiProxy = {
  "/api": {
    target: process.env.YAPPIFY_API_URL ?? "http://127.0.0.1:8000",
  },
};

export default defineConfig({
  plugins: [react()],
  server: { proxy: apiProxy },
  preview: { proxy: apiProxy },
});
