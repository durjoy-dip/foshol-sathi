import {test,expect} from '@playwright/test';
import {openNavigation} from './navigation-helper';
for(const width of [360,390,440,768,1024,1280,1440,1920])test(`compact menu, titles, photographs and feature headings ${width}`,async({page},info)=>{
 await page.setViewportSize({width,height:1000});await page.goto('/');await expect(page).toHaveTitle('ফসলসাথী');await page.evaluate(()=>document.fonts.ready);
 if(width<768){expect((await page.locator('.app-header').boundingBox())!.height).toBe(64);await expect(page.getByRole('navigation')).toBeHidden();await openNavigation(page);await expect(page.getByRole('navigation').getByRole('link')).toHaveCount(6);await page.keyboard.press('Escape');await expect(page.getByRole('button',{name:'মেনু খুলুন'})).toBeFocused();await expect(page.getByRole('navigation')).toBeHidden();}
 for(const img of await page.locator('.landing-page img').all()){await img.scrollIntoViewIfNeeded();await expect.poll(()=>img.evaluate((e:HTMLImageElement)=>e.complete&&e.naturalWidth>0)).toBe(true);}
 await expect(page.locator('.photo-credit')).toHaveCount(0);await expect(page.locator('.feature-overview h3 .feature-icon')).toHaveCount(6);
 await page.evaluate(()=>scrollTo(0,0));await page.screenshot({path:info.outputPath(`home-${width}.png`),fullPage:true});
 const favicon=await page.locator('link[rel="icon"]').getAttribute('href');expect((await (await page.request.get(favicon!)).text())).toContain('#D5E85B');
 for(const name of ['আবহাওয়া ও ফসলের যত্ন','কৃষি সহায়ক','ফসলের স্বাস্থ্য','ফসলের ক্যালেন্ডার','ফসলের রোগের উদাহরণ','সার ও বালাই ব্যবস্থাপনা']){await openNavigation(page);await page.getByRole('navigation').getByRole('link',{name,exact:true}).click();await expect(page).toHaveTitle(name+' | ফসলসাথী');await expect(page.locator('main h1 .feature-icon')).toBeVisible();if(width<768)await expect(page.getByRole('navigation')).toBeHidden();expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth)).toBe(true);expect((await page.locator('main h1').boundingBox())!.y).toBeGreaterThanOrEqual((await page.locator('.app-header').boundingBox())!.height);}
});
test('mobile menu keyboard path closes after destination and restores Escape focus',async({page})=>{
 await page.setViewportSize({width:390,height:844});await page.goto('/');
 const toggle=page.getByRole('button',{name:'মেনু খুলুন'});await toggle.focus();await page.keyboard.press('Enter');await expect(page.getByRole('button',{name:'মেনু বন্ধ করুন'})).toHaveAttribute('aria-expanded','true');
 await page.keyboard.press('Tab');await expect(page.getByRole('navigation').getByRole('link').first()).toBeFocused();await page.keyboard.press('Enter');await expect(page).toHaveURL(/#\/weather$/);await expect(page.getByRole('navigation')).toBeHidden();await expect(page.locator('#main-content')).toBeFocused();
 await openNavigation(page);await page.keyboard.press('Tab');await page.keyboard.press('Escape');await expect(page.getByRole('button',{name:'মেনু খুলুন'})).toBeFocused();
});
