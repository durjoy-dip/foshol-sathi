import {chromium} from '../../apps/web/node_modules/playwright/index.mjs';
const browser=await chromium.launch({channel:'chrome',headless:true});
try{
 for(const width of [390,1440]){
  const page=await browser.newPage({viewport:{width,height:1000},reducedMotion:'reduce'});
  await page.goto('http://127.0.0.1:8774/');await page.evaluate(()=>document.fonts.ready);for(const img of await page.locator('.landing-page img').all())await img.scrollIntoViewIfNeeded();await page.evaluate(()=>scrollTo(0,0));await page.screenshot({path:`reports/phase91d/home-${width}.png`,fullPage:true});await page.goto('http://127.0.0.1:8774/#/weather');await page.locator('#district').waitFor();await page.evaluate(()=>document.fonts.ready);await page.screenshot({path:`reports/phase91d/weather-${width}.png`,fullPage:true});
  await page.goto('http://127.0.0.1:8774/#/health');await page.getByLabel('পাতায় দাগ',{exact:true}).check();await page.getByRole('button',{name:'সতর্কতা দেখুন'}).click();await page.locator('.health-guidance').waitFor();await page.evaluate(()=>scrollTo(0,0));await page.screenshot({path:`reports/phase91d/health-result-${width}.png`,fullPage:true});
  await page.goto('http://127.0.0.1:8774/#/calendar');await page.locator('#district').fill('rajshahi');await page.locator('#district-option-rajshahi').click();await page.locator('.calendar-period').waitFor();await page.evaluate(()=>scrollTo(0,0));await page.screenshot({path:`reports/phase91d/calendar-${width}.png`,fullPage:true});await page.close();
 }
}finally{await browser.close();}
