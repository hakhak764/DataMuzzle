import { defineConfig } from "@playwright/test";
export default defineConfig({ testDir: ".", testMatch: "screens.mjs", outputDir: "../out/screens-results", timeout: 60_000, workers: 3, fullyParallel: true, reporter: [["list"]] });
