import {openNavigation} from './navigation-helper';
import {selectDistrict} from './district-helper';
import {test,expect} from '@playwright/test';
for(const crop of ['tomato','aman','potato']){
 test(`multi-crop ${crop}`,async({page},info)=>{
  await page.goto('/#/weather');await page.locator('#crop').selectOption('tomato');await selectDistrict(page,'#district','sylhet');await page.locator('#crop').selectOption(crop);
  await page.locator('#stage').selectOption(crop==='aman'?'flowering':crop==='potato'?'tuber':'seedling');
  const req=page.waitForResponse(r=>r.url().includes('/api/v1/analyze'));
  await page.getByRole('button',{name:'আবহাওয়া ও কৃষি পরামর্শ দেখুন'}).click();const body=await (await req).json();
  expect(body.crop).toBe(crop);expect(body.advice.length).toBeGreaterThan(0);expect(body.advice.every((a:{crop:string})=>a.crop===crop)).toBe(true);
  expect(body.ai.mode).toBe(process.env.EXPECT_AI==='1'?'ai_selection':'source_lookup');
  await expect(page.locator('.advice-card').first()).toBeVisible();expect(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth)).toBe(false);
  await page.screenshot({path:`test-results/phase85-${crop}-${info.project.name}.png`,fullPage:true});
  await openNavigation(page);await page.getByRole('link',{name:'ফসলের ক্যালেন্ডার',exact:true}).click();await expect(page.getByRole('heading',{name:'ফসলের ক্যালেন্ডার',exact:true})).toBeVisible();
  await expect(page.locator('#crop')).toHaveValue('');await expect(page.locator('.form-card')).toContainText('আপনার ফসল বেছে নিন');
 });
}
test('soil clarification answered and crop switch clears chat',async({page})=>{
 await page.goto('/#/assistant');await page.locator('#chat-crop').selectOption('tomato');await selectDistrict(page,'#chat-district','dhaka');
 await page.getByLabel('আপনার প্রশ্ন লিখুন').fill('সেচ কখন দেব');await page.getByRole('button',{name:'প্রশ্ন পাঠান'}).click();
 await expect(page.locator('.clarification')).toContainText('মাটি এখন ভেজা নাকি শুকনো');
 await page.getByLabel('আপনার প্রশ্ন লিখুন').fill('মাটি এখন শুকনো');await page.getByRole('button',{name:'প্রশ্ন পাঠান'}).click();
 await expect(page.locator('.chat-answer')).toHaveCount(2);await expect(page.locator('.chat-answer').last()).toContainText('শুকনো বলেছেন');
 await expect(page.locator('.chat-answer').last().locator('.clarification')).toHaveCount(0);
 await page.locator('#chat-crop').selectOption('aman');await expect(page.locator('.chat-answer')).toHaveCount(0);
 await page.getByLabel('আপনার প্রশ্ন লিখুন').fill('সেচ কখন দেব');await page.getByRole('button',{name:'প্রশ্ন পাঠান'}).click();
 await expect(page.locator('.clarification')).toContainText('মাটি এখন ভেজা নাকি শুকনো');
 await expect(page.locator('.chat-answer')).not.toContainText('টমেটোর জন্য');
});
test('health guidance is optional and non-diagnostic',async({page})=>{
 await page.goto('/#/health');await page.locator('#crop').selectOption('tomato');await page.locator('#crop').selectOption('aman');
 await page.getByLabel('জমিতে পানি জমেছে',{exact:true}).check();await page.locator('#health-context-stage').selectOption('unknown');await page.getByRole('button',{name:'সতর্কতা দেখুন'}).click();
 await expect(page.getByRole('heading',{name:'আপনার করণীয় ও সতর্কতা'})).toBeVisible();await expect(page.locator('main')).not.toContainText('টমেটো গাছ জলাবদ্ধতা সহ্য');
});
test('late response cannot leak a previous crop into a new context',async({page})=>{
 let release!:()=>void;const held=new Promise<void>(resolve=>{release=resolve;});
 let received!:()=>void;const pending=new Promise<void>(resolve=>{received=resolve;});
 await page.route('**/api/v1/analyze',async route=>{const response=await route.fetch();received();await held;await route.fulfill({response});});
 await page.goto('/#/weather');await page.locator('#crop').selectOption('tomato');await selectDistrict(page,'#district','dhaka');
 await page.getByRole('button',{name:'আবহাওয়া ও কৃষি পরামর্শ দেখুন'}).click();await pending;
 await openNavigation(page);await page.getByRole('banner').getByRole('link',{name:'কৃষি সহায়ক',exact:true}).click();
 await page.locator('#chat-crop').selectOption('potato');
 await page.getByRole('link',{name:'আবহাওয়া ও যত্ন'}).click();release();
 await expect(page.getByRole('button',{name:'আবহাওয়া ও কৃষি পরামর্শ দেখুন'})).toBeEnabled();
 await expect(page.locator('#crop')).toHaveValue('tomato');await expect(page.locator('.advice-card').first()).toBeVisible();
});
