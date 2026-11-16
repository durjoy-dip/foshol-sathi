import {selectDistrict} from './district-helper';
import {test,expect} from '@playwright/test';

for(const crop of ['tomato','aman','potato']){
 test(`failed vision gate keeps ${crop} manual health workflow usable`,async({page})=>{
  await page.goto('/#/health');await selectDistrict(page,'#district','dhaka');await page.locator('#crop').selectOption(crop);
  // Research weights must not create a photo-analysis entry point after a failed gate.
  await expect(page.locator('input[type=file]')).toHaveCount(0);
  const response=page.waitForResponse(r=>r.url().includes('/api/v1/analyze'));
  await page.getByRole('button',{name:'সতর্কতা দেখুন'}).click();
  const r=await response;expect(r.status()).toBe(200);const body=await r.json();
  expect(body.crop).toBe(crop);expect(body.finding).toBeNull();expect(body.status).toBe('unknown');
  expect(body.image.analyzed_by_model).toBe(false);expect(body.advice.length).toBeGreaterThan(0);
  await expect(page.getByRole('heading',{name:'রোগ নির্ণয় করা হয়নি'})).toBeVisible();
  expect(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth)).toBe(false);
 });
}
