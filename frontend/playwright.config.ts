import { defineConfig, devices } from "@playwright/test";

// The tests read the built interface in dist/: run `npm run build` first.
export default defineConfig({
  testDir: "tests/acceptance",
  testMatch: "*.e2e.ts", // not *.spec.ts, which Vitest would also collect
  workers: 1, // the tests that measure delays must not compete with others
  retries: 0,
  timeout: 60_000,
  forbidOnly: !!process.env.CI,
  reporter: [["list"], ["html", { open: "never" }]],
  use: {
    ...devices["Desktop Chrome"],
    trace: "retain-on-failure",
  },
});
