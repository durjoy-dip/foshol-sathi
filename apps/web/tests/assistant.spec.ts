import {selectDistrict} from './district-helper';
import {test,expect} from '@playwright/test';
test('assistant inherits district, answers Bangla and retains follow-up',async({page},info)=>{
 await page.goto('/');await selectDistrict(page,'#district','dhaka');
 await page.getByRole('banner').getByRole('link',{name:'কৃষি সহায়ক',exact:true}).click();
 await expect(page.getByRole('heading',{name:'কৃষি সহায়ক',exact:true})).toBeVisible();
 await expect(page.getByLabel('আপনার জেলা',{exact:true})).toHaveValue('ঢাকা');
 await page.getByLabel('আপনার প্রশ্ন লিখুন').fill('আগামীকাল বৃষ্টি হলে কী করব?');
 const response=page.waitForResponse(r=>r.url().includes('/api/v1/assistant'));
 await page.getByRole('button',{name:'প্রশ্ন পাঠান'}).click();
 const body=await (await response).json();expect(body.status).toBe('answered');expect(body.sources.length).toBeGreaterThan(0);
 expect(body.ai.mode).toBe(process.env.EXPECT_AI==='1'?'ai_selection':'source_lookup');
 await expect(page.locator('.chat-answer')).toContainText('পূর্বাভাস');
 await page.getByLabel('আপনার প্রশ্ন লিখুন').fill('তারপর কী করব');
 const follow=page.waitForResponse(r=>r.url().includes('/api/v1/assistant'));
 await page.getByRole('button',{name:'প্রশ্ন পাঠান'}).click();
 expect((await (await follow).json()).context_used).toBe(true);
 await expect(page.locator('.chat-answer')).toHaveCount(2);
 expect(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth)).toBe(false);
 await page.screenshot({path:`test-results/assistant-${info.project.name}.png`,fullPage:true});
 await page.getByRole('button',{name:'নতুন আলাপ শুরু করুন'}).click();await expect(page.locator('.chat-answer')).toHaveCount(0);
});
test('unsupported question is honestly rejected',async({page})=>{
 await page.goto('/#/assistant');await selectDistrict(page,'#chat-district','rajshahi');
 await page.getByLabel('আপনার প্রশ্ন লিখুন').fill('ধানের সেচ কীভাবে');
 await page.getByRole('button',{name:'প্রশ্ন পাঠান'}).click();
 await expect(page.locator('.chat-answer')).toContainText('যথেষ্ট যাচাইকৃত তথ্য নেই');
 await expect(page.locator('.chat-sources')).toHaveCount(0);
});
