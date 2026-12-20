import {test,expect} from '@playwright/test'

test('search suggestions stay in front of the market table',async({page})=>{
  await page.goto('/')
  for(const [width,height] of [[1550,940],[1440,900],[1280,810],[768,980],[390,844],[360,740]]){
    await page.setViewportSize({width,height})
    await page.evaluate(()=>window.scrollTo(0,0))
    const field=page.getByRole('searchbox',{name:'搜索公司'})
    await field.click()
    const menu=page.locator('.suggestions')
    await expect(menu).toBeVisible()
    await page.screenshot({path:'../logs/menu-'+width+'.png'})
    const covered=await menu.evaluate(el=>{
      const box=el.getBoundingClientRect()
      let blocked=0
      for(let y=box.top+12;y<Math.min(innerHeight,box.bottom)-10;y+=14){
        for(let x=box.left+14;x<box.right-18;x+=34){
          if(!el.contains(document.elementFromPoint(x,y)))blocked++
        }
      }
      return blocked
    })
    expect(covered,'other cards are covering search results at '+width).toBe(0)
    await page.keyboard.press('Escape')
    await expect(menu).toHaveCount(0)
    await field.blur()
  }
  await page.setViewportSize({width:1440,height:900})
  const field=page.getByRole('searchbox',{name:'搜索公司'})
  await field.fill('A')
  await expect(page.locator('.suggestions')).toContainText('AAPL')
  await page.keyboard.press('ArrowDown')
  await page.keyboard.press('Escape')
  await expect(page.locator('.suggestions')).not.toBeVisible()
})
