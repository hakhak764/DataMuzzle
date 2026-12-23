import { defineConfig } from "@playwright/test";
export default defineConfig({
  testDir: ".",
  testMatch: "*.spec.mjs",
  outputDir: "../out/results",
  timeout: 40_000,
  workers: 3,
  fullyParallel: true,
  retries: 0,   // a flaky guard is a broken guard
  reporter: [["list"], ["json", { outputFile: "../out/results.json" }]],
});
