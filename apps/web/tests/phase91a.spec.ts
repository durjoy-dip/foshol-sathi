import {openNavigation} from './navigation-helper';
import {test,expect} from '@playwright/test';
import {selectDistrict} from './district-helper';

test('all 64 districts, Bengali variants, exact match, IME, Enter and no matches',async({page})=>{
 await page.goto('/#care');await page.locator('#crop').selectOption('tomato');const input=page.locator('#district');
 const options=await (await page.request.get('/api/v1/options')).json();expect(options.districts).toHaveLength(64);
 for(const d of options.districts){await selectDistrict(page,'#district',d.id);await expect(input).toHaveValue(d.label_bn);}
 for(const q of ['ঢাকা','Dhaka',' ঢাকা। ']){await input.fill(q);await expect(page.getByRole('option').first()).toContainText('dhaka');await input.press('Enter');await expect(input).toHaveValue('ঢাকা');}
 for(const [q,id] of [["Cox’s Bazar",'cox-s-bazar'],['Comilla','cumilla'],['ফেনি','feni']]){await input.fill(q);await expect(page.getByRole('option').first()).toContainText(id);await input.press('Enter');}
 await input.fill('খাগড়াছড়ি');await expect(page.getByRole('option').first()).toContainText('khagrachhari');await input.press('Enter');
 await input.fill('ঢাকা');await input.dispatchEvent('compositionstart');await input.press('Enter');await expect(input).toHaveAttribute('aria-expanded','true');await input.dispatchEvent('compositionend');await input.press('Enter');await expect(input).toHaveValue('ঢাকা');
 await input.fill('nonesuch');await expect(page.getByRole('status').filter({hasText:'কোনো জেলা'})).toBeVisible();await input.press('Enter');await expect(page.locator('.results')).toHaveCount(0);await input.press('Escape');await expect(input).toHaveAttribute('aria-expanded','false');
 await input.fill('a');await input.press('ArrowDown');const highlighted=await input.getAttribute('aria-activedescendant');expect(highlighted).toBeTruthy();const name=await page.locator('#'+highlighted).innerText();await input.press('Enter');await expect(input).toHaveValue(name.split(' ')[0]);
});

for(const width of [360,390,768,1024,1280,1440,1920])test(`fixed navigation and feature top at ${width}`,async({page},info)=>{
 await page.setViewportSize({width,height:1000});await page.goto('/#/weather');await page.locator('#crop').selectOption('tomato');await page.evaluate(()=>document.fonts.ready);
 const header=page.locator('.app-header');expect(await header.evaluate(e=>getComputedStyle(e).position)).toBe('fixed');
 for(const route of ['#/assistant','#/health','#/calendar']){await page.goto('/'+route);await expect(page.locator('h1')).toBeVisible();await expect.poll(()=>page.evaluate(()=>scrollY)).toBe(0);expect((await page.locator('h1').boundingBox())!.y).toBeGreaterThanOrEqual((await header.boundingBox())!.height);expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth)).toBe(true);}
 await page.goBack();await expect.poll(()=>page.evaluate(()=>scrollY)).toBe(0);await page.goForward();await expect.poll(()=>page.evaluate(()=>scrollY)).toBe(0);
 await openNavigation(page);await page.getByRole('navigation').getByRole('link').first().click();await expect(page.getByRole('heading',{name:'আবহাওয়া ও ফসলের যত্ন',exact:true})).toBeVisible();expect((await page.locator('#care').boundingBox())!.y).toBeGreaterThanOrEqual((await header.boundingBox())!.height);
 await page.screenshot({path:info.outputPath(`fixed-${width}.png`)});
});

test('retained results, edits, error and late-response isolation',async({page})=>{
 await page.goto('/#care');await page.locator('#crop').selectOption('tomato');await selectDistrict(page,'#district','dhaka');
 // Baseline API response supplies the real contract; subsequent responses are explicit UI fixtures.
 const base=await (await page.request.post('/api/v1/analyze',{multipart:{crop:'tomato',district_id:'dhaka',growth_stage:'unknown',symptoms:'[]'}})).json();
 let fail=false;let delayed=false;
 await page.route('**/api/v1/analyze',async route=>{const district=route.request().postData()?.includes('rajshahi')?'rajshahi':'dhaka';if(delayed)await new Promise(r=>setTimeout(r,900));if(fail)await route.fulfill({status:503,json:{error:{message_bn:'পরীক্ষার সংযোগ ব্যর্থ'}}});else await route.fulfill({json:{...base,district_id:district,weather:{status:'unavailable'}}});});
 const submit=page.getByRole('button',{name:'আবহাওয়া ও কৃষি পরামর্শ দেখুন'});await submit.click();await expect(page.locator('.results')).toBeVisible();
 await selectDistrict(page,'#district','rajshahi');await expect(page.locator('.pending-context')).toBeVisible();await expect(page.locator('.results .weather')).toContainText('ঢাকা');await expect(page.locator('.submitted-context strong')).toHaveText('জেলা: ঢাকা');
 fail=true;await submit.click();await expect(page.getByRole('alert')).toContainText('পরীক্ষার');await expect(page.locator('.results .weather')).toContainText('ঢাকা');await expect(page.locator('.submitted-context strong')).toHaveText('জেলা: ঢাকা');
 fail=false;delayed=true;await submit.click();await selectDistrict(page,'#district','feni');await page.waitForTimeout(1000);await expect(page.locator('.results .weather')).toContainText('ঢাকা');await expect(page.locator('.submitted-context strong')).toHaveText('জেলা: ঢাকা');
 delayed=false;await selectDistrict(page,'#district','rajshahi');await submit.click();await expect(page.locator('.results .weather')).toContainText('রাজশাহী');await expect(page.locator('.pending-context')).toHaveCount(0);
 await page.getByRole('button',{name:'নতুন করে তথ্য দিন'}).click();await expect(page.locator('#district')).toBeFocused();await expect(page.locator('#district')).toHaveValue('রাজশাহী');expect((await page.locator('#district').boundingBox())!.y).toBeGreaterThan((await page.locator('.app-header').boundingBox())!.height);
});
