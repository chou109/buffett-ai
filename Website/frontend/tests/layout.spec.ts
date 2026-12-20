import { test,expect } from '@playwright/test'

test('homepage renders at desktop, tablet and phone widths',async({page})=>{
  const errors:string[]=[]
  page.on('pageerror',e=>errors.push(e.message))
  await page.goto('/')
  await expect(page.getByRole('heading',{name:'巴菲特投资研究院'})).toBeVisible()
  await page.evaluate(async()=>{await document.fonts.ready;await Promise.all(Array.from(document.images).map(i=>i.decode().catch(()=>null)))})
  for (const [width,height] of [[1440,960],[1280,840],[1024,800],[768,900],[390,844],[360,780]]){
    await page.setViewportSize({width,height})
    await page.screenshot({path:'../logs/home-'+width+'.png',fullPage:true})
    expect.soft(await page.evaluate(()=>document.documentElement.scrollWidth)).toBeLessThanOrEqual(width+1)
  }
  await page.getByRole('searchbox',{name:'搜索公司'}).fill('苹果')
  await expect(page.locator('.suggestions')).toContainText('AAPL')
  await page.keyboard.press('Escape')
  await page.getByRole('button',{name:'下一条札记'}).click()
  await expect(page.locator('.notebook')).toContainText('1992')
  await page.getByRole('button',{name:'港股',exact:true}).click()
  await expect(page.locator('.company-grid')).toContainText('腾讯控股')
  expect(errors).toEqual([])
})
