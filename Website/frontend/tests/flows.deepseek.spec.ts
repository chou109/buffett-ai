import {test,expect} from '@playwright/test'
test.skip(!process.env.RESEARCH_URL?.endsWith(':3117'),'Run scripts.flow_test with disposable personal data')

test('DeepSeek is configured on the server and the UI never requests a key',async({page})=>{
  let configured=false,denied=false,checked=0
  await page.route('**/api/home',async route=>{
    const data=await (await route.fetch()).json()
    await route.fulfill({json:{...data,models:configured?['deepseek-flash']:[],defaultModel:'deepseek-flash'}})
  })
  await page.route('**/api/deepseek/check',route=>{
    checked++
    expect(route.request().method()).toBe('POST')
    expect(route.request().postDataJSON()).toEqual({})
    return denied?route.fulfill({status:503,json:{detail:'DeepSeek 认证失败，请检查服务器上的 API Key。'}}):
      route.fulfill({json:{model:'deepseek-flash'}})
  })
  await page.setViewportSize({width:1280,height:860})
  await page.goto('/#/company/AAPL')
  await expect(page.locator('.decision-summary')).toBeVisible()
  const settings=page.getByRole('button',{name:'设置',exact:true})
  await settings.click()
  const dialog=page.getByRole('dialog')
  await expect(dialog).toContainText('DEEPSEEK_API_KEY')
  await expect(dialog.locator('input')).toHaveCount(0)
  await expect(dialog).toContainText('未配置')
  await page.screenshot({path:'../logs/deepseek-not-configured.png'})
  configured=true
  await dialog.getByText('刷新配置').click()
  await expect(dialog).toContainText('已配置')
  await expect(dialog.locator('input')).toHaveCount(0)
  expect(checked).toEqual(0)
  await dialog.getByText('测试连接').click()
  await expect(dialog).toContainText('认证通过')
  await page.screenshot({path:'../logs/deepseek-settings.png'})
  denied=true
  await page.setViewportSize({width:375,height:810})
  await dialog.getByText('测试连接').click()
  await expect(dialog).toContainText('认证失败')
  await expect(dialog).not.toContainText('认证通过')
  expect(checked).toEqual(2)
  expect(await dialog.evaluate(el=>el.scrollWidth<=el.clientWidth)).toBeTruthy()
  await page.screenshot({path:'../logs/deepseek-mobile.png'})
  await dialog.getByText('完成').click()
  await expect(page.locator('.chat-head')).toContainText('DeepSeek V4.1 Flash')
  await expect(page.locator('.chat-foot')).toContainText('发送至 DeepSeek')
  await page.getByRole('button',{name:'关联财报'}).click()
  await expect(dialog).toContainText('相关摘录将发送给 DeepSeek')
})
