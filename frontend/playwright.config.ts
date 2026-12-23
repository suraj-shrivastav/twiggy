import { defineConfig } from "playwright/test";

const origin = process.env.WEB_ORIGIN;
const baseURL = origin || "http://127.0.0.1:3000";

export default defineConfig({
  testDir: "e2e",
  outputDir: "test-results/playwright",
  workers: 1,
  use: { baseURL },
  webServer: origin
    ? undefined
    : {
        command: "npm run dev -- --hostname 127.0.0.1",
        url: baseURL,
        reuseExistingServer: !process.env.CI,
        timeout: 120000,
      },
  projects: [
    { name: "desktop", use: { viewport: { width: 1366, height: 860 } } },
    { name: "mobile", use: { viewport: { width: 360, height: 800 } } },
  ],
});
