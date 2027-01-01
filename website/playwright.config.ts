import { defineConfig, devices } from "@playwright/test";
import { API_PORT, WEBSITE_PORT } from "./e2e/settings";

const website = `http://localhost:${WEBSITE_PORT}`;

// Its own ports and database, so it can run next to a development server.
export default defineConfig({
  testDir: "./e2e",
  fullyParallel: true,
  forbidOnly: !!process.env.CI,
  reporter: process.env.CI ? [["list"], ["html", { open: "never" }]] : "list",
  use: { baseURL: website, trace: "retain-on-failure" },
  projects: [
    { name: "desktop", use: devices["Desktop Chrome"] },
    { name: "phone", use: devices["Pixel 7"] },
  ],
  webServer: [
    {
      command: "node e2e/start-api.ts",
      url: `http://127.0.0.1:${API_PORT}/v1/health`,
    },
    {
      command: `npm run build && npm run start -- --port ${WEBSITE_PORT}`,
      url: website,
      timeout: 180_000,
      env: { API_URL: `http://127.0.0.1:${API_PORT}` },
    },
  ],
});
