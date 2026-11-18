import {chromium} from '../../apps/web/node_modules/playwright/index.mjs';
const browser=await chromium.launch({channel:'chrome',headless:true});
try{for(const width of [390,1440]){
 const page=await browser.newPage({viewport:{width,height:1000},reducedMotion:'reduce'});
 await page.goto('http://127.0.0.1:8774/');await page.evaluate(()=>document.fonts.ready);for(const img of await page.locator('.landing-page img').all())await img.scrollIntoViewIfNeeded();await page.evaluate(()=>scrollTo(0,0));await page.screenshot({path:`reports/phase91e/home-${width}.png`,fullPage:true});
 await page.goto('http://127.0.0.1:8774/#/weather');await page.locator('#crop').selectOption('potato');await page.locator('#district').fill('dhaka');await page.locator('#district-option-dhaka').click();await page.getByRole('button',{name:'আবহাওয়া ও কৃষি পরামর্শ দেখুন'}).click();await page.locator('.submitted-context').waitFor();await page.screenshot({path:`reports/phase91e/weather-${width}.png`});
 await page.goto('http://127.0.0.1:8774/#/assistant');await page.locator('#chat-crop').selectOption('tomato');await page.locator('#chat-district').fill('sylhet');await page.locator('#chat-district-option-sylhet').click();await page.locator('#chat-question').fill('আগামীকাল বৃষ্টি হলে কী করব?');await page.getByRole('button',{name:'প্রশ্ন পাঠান'}).click();await page.locator('.chat-turn').waitFor();await page.screenshot({path:`reports/phase91e/assistant-${width}.png`});await page.close();
}}finally{await browser.close();}
