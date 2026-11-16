import {selectDistrict} from './district-helper';
import {test,expect} from '@playwright/test';
const expectedMode=process.env.EXPECT_AI==='1'?'ai_selection':'source_lookup';
async function question(page:import('@playwright/test').Page,text:string){
 await page.getByLabel('আপনার প্রশ্ন লিখুন').fill(text);
 const response=page.waitForResponse(r=>r.url().includes('/api/v1/assistant'));
 await page.getByRole('button',{name:'প্রশ্ন পাঠান'}).click();
 const r=await response;expect(r.status()).toBe(200);const body=await r.json();expect(body.ai.mode).toBe(expectedMode);return body;
}
test('exact dry and wet replies answer the moisture clarification',async({page})=>{
 await page.goto('/#/assistant');await selectDistrict(page,'#chat-district','dhaka');
 const initial=await question(page,'টমেটো গাছে কখন পানি দেব?');expect(initial.clarification_bn).toBeTruthy();
 const dry=await question(page,'মাটি এখন শুকনো। কী করব?');expect(dry.context.soil_moisture).toBe('dry');expect(dry.clarification_bn).toBeNull();expect(dry.advice[0].id).toBe('soil-watering');
 await expect(page.locator('.chat-answer').last()).toContainText('শুকনো বলেছেন');await expect(page.locator('.chat-answer').last().locator('.clarification')).toHaveCount(0);
 const wet=await question(page,'মাটি এখন ভিজা, কি করবো?');expect(wet.context.soil_moisture).toBe('wet');expect(wet.clarification_bn).toBeNull();expect(wet.advice[0].id).toBe('soil-moisture');
 await expect(page.locator('.chat-answer').last()).toContainText('ভেজা বলেছেন');
});
test('potato standing water directly receives the drainage source',async({page})=>{
 await page.goto('/#/assistant');await selectDistrict(page,'#chat-district','dhaka');await page.locator('#chat-crop').selectOption('potato');
 const body=await question(page,'আলুর জমিতে পানি জমে থাকলে কী করব?');expect(body.topic).toBe('waterlogging');expect(body.advice[0].id).toBe('potato-waterlogging');
 expect(body.sources.some((s:{id:string})=>s.id==='umn-potato-drainage')).toBe(true);
 await expect(page.locator('.chat-action').first()).toContainText('নিষ্কাশন');await expect(page.locator('.chat-answer').locator('.clarification')).toHaveCount(0);
});
test('crop changes clear observation and preserve separate water advice',async({page})=>{
 await page.goto('/#/assistant');await selectDistrict(page,'#chat-district','dhaka');
 expect((await question(page,'মাটি এখন শুকনো। কী করব?')).context.soil_moisture).toBe('dry');
 await page.locator('#chat-crop').selectOption('aman');await expect(page.locator('.chat-answer')).toHaveCount(0);
 const aman=await question(page,'সেচ কখন দেব?');expect(aman.context.soil_moisture).toBe('unknown');expect(aman.clarification_bn).toBeTruthy();expect(aman.advice.every((a:{crop:string})=>a.crop==='aman')).toBe(true);
 expect((await question(page,'মাটি এখন ভেজা। কী করব?')).context.soil_moisture).toBe('wet');
 await page.locator('#chat-crop').selectOption('potato');const potato=await question(page,'সেচ কখন দেব?');expect(potato.context.soil_moisture).toBe('unknown');expect(potato.clarification_bn).toBeTruthy();expect(potato.advice.every((a:{crop:string})=>a.crop==='potato')).toBe(true);
});
