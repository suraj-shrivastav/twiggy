import {defineConfig} from 'playwright/test'
export default defineConfig({testDir:'e2e',outputDir:'test-results/playwright',workers:1,use:{baseURL:process.env.WEB_ORIGIN||'http://localhost:3000'},projects:[{name:'desktop',use:{viewport:{width:1366,height:860}}},{name:'mobile',use:{viewport:{width:360,height:800}}}]})
