import {chromium} from '../../apps/web/node_modules/playwright/index.mjs';
import {writeFileSync} from 'node:fs';
const browser=await chromium.launch({channel:'chrome',headless:true});
try{
 for(const width of [390,1440]){
  const page=await browser.newPage({viewport:{width,height:1000},reducedMotion:'reduce'});
  await page.goto('http://127.0.0.1:8774/#/weather');await page.locator('#district').fill('gaibandha');await page.locator('#district-option-gaibandha').click();await page.locator('#crop').selectOption('potato');
  const response=page.waitForResponse(r=>r.url().includes('/api/v1/analyze'));
  await page.getByRole('button',{name:'আবহাওয়া ও কৃষি পরামর্শ দেখুন'}).click();const body=await (await response).json();
  await page.locator('.submitted-context').waitFor();await page.evaluate(()=>document.fonts.ready);await page.locator('.results').scrollIntoViewIfNeeded();
  await page.screenshot({path:`reports/phase91d/result-${width}.png`,fullPage:false});
  writeFileSync(`reports/phase91d/result-${width}.json`,JSON.stringify({district_id:body.district_id,crop:body.crop,weather:body.weather,ai_mode:body.ai.mode},null,2));
  if(width===390){await page.evaluate(()=>scrollTo(0,0));await page.getByRole('button',{name:'মেনু খুলুন'}).click();await page.screenshot({path:'reports/phase91d/menu-390.png'});}
  await page.close();
 }
}finally{await browser.close();}
