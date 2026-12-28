import { defineConfig, devices } from '@playwright/test'

export default defineConfig({
  testDir: './tests', fullyParallel: false, workers: 1,
  reporter: 'list', use: { baseURL: process.env.TRACE_TEST_URL || 'http://127.0.0.1:5173', trace: 'retain-on-failure' },
  projects: [{ name: 'chromium', use: { ...devices['Desktop Chrome'],
    launchOptions: { ...(process.env.TRACE_BROWSER_PATH ? { executablePath: process.env.TRACE_BROWSER_PATH } : {}) },
  } }],
})
