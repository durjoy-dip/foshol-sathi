import {openNavigation} from './navigation-helper';
import {test,expect} from '@playwright/test';
import {selectDistrict} from './district-helper';
for(const crop of ['tomato','aman','potato'])test(`health ${crop}: stages, real options, multiselect and linked actions`,async({page})=>{
 await page.goto('/#/health');await expect(page.locator('#district')).toHaveCount(0);await page.locator('#crop').selectOption(crop);await expect(page.locator('#stage')).toHaveCount(0);
 await expect(page.getByLabel('জমিতে পানি জমেছে',{exact:true})).toBeVisible();await page.getByLabel('জমিতে পানি জমেছে',{exact:true}).check();await page.getByLabel(crop==='aman'?'পাতায় বাদামি দাগ':'পাতায় দাগ',{exact:true}).check();
 await expect(page.locator('.symptom.selected')).toHaveCount(2);if(crop==='aman')await page.locator('#health-context-stage').selectOption('unknown');await page.getByRole('button',{name:'সতর্কতা দেখুন'}).click();await expect(page.locator('.health-guidance')).toHaveCount(2);await expect(page.locator('.health-guidance a').first()).toBeVisible();await expect(page.getByRole('heading',{name:'আপনার করণীয় ও সতর্কতা'})).toBeVisible();await expect(page.locator('input[type=file]')).toHaveCount(0);
 if(crop==='aman'||crop==='potato'){const symptom=crop==='aman'?'শীষে রঙিন গুটির মতো অংশ':'তোলা আলুর গায়ে খসখসে দাগ';await page.getByLabel(symptom,{exact:true}).check();await expect(page.locator('#health-context-stage')).toBeVisible();await page.locator('#health-context-stage').selectOption('seedling');await expect(page.getByRole('alert')).toContainText('প্রযোজ্য নয়');await page.locator('#health-context-stage').selectOption('harvest');await expect(page.getByRole('button',{name:'সতর্কতা দেখুন'})).toBeEnabled();}
 await page.locator('#crop').selectOption(crop==='aman'?'tomato':'aman');await expect(page.locator('.symptom.selected')).toHaveCount(0);await expect(page.locator('.health-guidance')).toHaveCount(0);
});
test('five verified calendars, crop-specific district boundaries and explicit unsupported state',async({page})=>{
 await page.goto('/#/calendar');await expect(page.locator('#stage')).toHaveCount(0);
 for(const [crop,district,region,period] of [['tomato','dhaka','ঢাকা অঞ্চল','সেপ্টেম্বর–ফেব্রুয়ারি'],['tomato','rajshahi','রাজশাহী অঞ্চল','নভেম্বর–এপ্রিল'],['aman','dhaka','ঢাকা অঞ্চল','জুন–নভেম্বর'],['aman','rangpur','রংপুর অঞ্চল','জুন–অক্টোবর'],['potato','dhaka','ঢাকা অঞ্চল','অক্টোবর–জানুয়ারি']]){await page.locator('#crop').selectOption(crop);await selectDistrict(page,'#district',district);await expect(page.locator('.form-card')).toContainText(region);await expect(page.locator('.form-card')).toContainText(period);await expect(page.locator('.form-card a')).toHaveAttribute('href',/bamis.gov.bd\/res\/public\/calendars\//);}
 await page.locator('#crop').selectOption('tomato');await selectDistrict(page,'#district','kishoreganj');await expect(page.locator('.form-card')).toContainText('ঢাকা অঞ্চল');await page.locator('#crop').selectOption('potato');await expect(page.locator('#district')).toHaveValue('');await page.locator('#district').fill('kishoreganj');await expect(page.getByRole('listbox').getByRole('option')).toHaveCount(0);

});
for(const width of [360,390,768,1024,1280,1440,1920])test(`photo library and feature navigation at ${width}px`,async({page},info)=>{
 await page.setViewportSize({width,height:1000});await page.goto('/');await openNavigation(page);const nav=page.getByRole('navigation');await expect(nav.getByRole('link')).toHaveCount(5);
 for(const image of await page.locator('.feature-overview img').all()){await image.scrollIntoViewIfNeeded();await expect.poll(()=>image.evaluate((e:HTMLImageElement)=>e.complete&&e.naturalWidth>0)).toBe(true);await expect(image).toHaveAttribute('alt',/.+/);}
 if([390,1440].includes(width)){await page.evaluate(()=>scrollTo(0,0));await page.screenshot({path:info.outputPath(`home-${width}.png`),fullPage:true});}
 await openNavigation(page);await page.getByRole('navigation').getByRole('link',{name:'ফসলের রোগের উদাহরণ',exact:true}).click();await expect(page.getByRole('heading',{name:'ফসলের রোগের উদাহরণ',exact:true})).toBeVisible();
 for(const crop of ['tomato','aman','potato']){await page.locator('#crop').selectOption(crop);await expect(page.locator('.reference-entry')).toHaveCount(3);for(const image of await page.locator('.reference-entry img').all()){await image.scrollIntoViewIfNeeded();await expect.poll(()=>image.evaluate((e:HTMLImageElement)=>e.complete&&e.naturalWidth>0)).toBe(true);await expect(image).toHaveAttribute('alt',/.+/);}await expect(page.locator('.reference-entry').first()).toContainText('লাইসেন্স');}
 expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth)).toBe(true);await page.screenshot({path:info.outputPath(`library-${width}.png`),fullPage:true});
});
