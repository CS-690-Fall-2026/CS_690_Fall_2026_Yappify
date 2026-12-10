import { defineConfig, devices } from "@playwright/test";

/**
 * Final Milestone 5b: the suite runs against an isolated FastAPI test backend
 * (temporary database, YAPPIFY_TEST_MODE=1) on its own ports, so a developer's
 * running Vite (5173) or backend (8000) and backend/data/yappify.db are never
 * used. All clips share one upload slot and one recording slot, so tests run
 * serially and the backend is reset before each locked acceptance spec
 * (docs/backend-design.md §9).
 */
const BACKEND_PORT = 8001;
const FRONTEND_PORT = 5174;
const chrome = { ...devices["Desktop Chrome"] };
const RESET = /e2e-setup\/reset\.setup\.ts$/;

export default defineConfig({
  testDir: "./tests",
  fullyParallel: false,
  workers: 1,
  reporter: [["list"]],
  use: {
    baseURL: `http://localhost:${FRONTEND_PORT}`,
    trace: "on-first-retry",
  },
  webServer: [
    {
      command: `node scripts/test-backend.mjs ${BACKEND_PORT}`,
      url: `http://127.0.0.1:${BACKEND_PORT}/api/health`,
      reuseExistingServer: false,
      timeout: 60_000,
      stdout: "pipe",
    },
    {
      command: `npm run dev -- --port ${FRONTEND_PORT} --strictPort`,
      url: `http://localhost:${FRONTEND_PORT}`,
      reuseExistingServer: false,
      timeout: 60_000,
      env: { YAPPIFY_API_URL: `http://127.0.0.1:${BACKEND_PORT}` },
    },
  ],
  projects: [
    { name: "reset", testMatch: RESET, use: chrome },
    {
      name: "chromium",
      testMatch: /(unit|integration|property)\/.*\.spec\.ts$/,
      dependencies: ["reset"],
      use: chrome,
    },
  ],
});
