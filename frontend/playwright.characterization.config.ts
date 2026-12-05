import { defineConfig, devices } from "@playwright/test";

/**
 * Final Milestone Deliverable 5a: characterization tests for the legacy
 * temporary clip store (`frontend/src/data/clips.ts`).
 *
 * The specs live in the root `tests/characterization/` directory. They run
 * in Chromium against Vite's module server, like the existing unit specs.
 * This config is separate from `playwright.config.ts`, so `npm test` is
 * unchanged.
 *
 * Run: cd frontend && npx playwright test -c playwright.characterization.config.ts
 */
export default defineConfig({
  testDir: "../tests/characterization",
  fullyParallel: true,
  reporter: [["list"]],
  use: {
    baseURL: "http://localhost:5173",
    trace: "on-first-retry",
  },
  webServer: {
    command: "npm run dev -- --port 5173 --strictPort",
    url: "http://localhost:5173",
    reuseExistingServer: !process.env.CI,
    timeout: 60_000,
  },
  projects: [{ name: "chromium", use: { ...devices["Desktop Chrome"] } }],
});
