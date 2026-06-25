import { defineConfig, devices } from "@playwright/test";

// Thin E2E smoke (docs/testing §6). Assumes the backend (:8080, seeded) and the
// Vite dev server (:5173) are already running; CI starts both before this.
export default defineConfig({
  testDir: "./tests",
  timeout: 30_000,
  retries: process.env.CI ? 1 : 0,
  use: {
    baseURL: process.env.E2E_BASE_URL ?? "http://localhost:5173",
    trace: "on-first-retry",
  },
  projects: [{ name: "chromium", use: { ...devices["Desktop Chrome"] } }],
});
