import {defineConfig} from '@playwright/test'

export default defineConfig({
  testDir:'./tests',
  workers:1,timeout:150000,
  reporter:'list',
  use:{baseURL:process.env.RESEARCH_URL || 'http://127.0.0.1:3107',channel:'chrome',headless:true,locale:'zh-CN'},
  expect:{timeout:15000}
})
