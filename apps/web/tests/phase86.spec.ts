import {test,expect} from '@playwright/test';

for(const crop of ['tomato','aman','potato']){
 test(`failed vision gate keeps ${crop} manual health workflow usable`,async({page})=>{
  await page.goto('/#/health');await page.locator('#crop').selectOption('tomato');await page.locator('#crop').selectOption(crop);
  // Research weights must not create a photo-analysis entry point after a failed gate.
  await expect(page.locator('input[type=file]')).toHaveCount(0);
  await page.getByLabel('জমিতে পানি জমেছে',{exact:true}).check();
  const response=page.waitForResponse(r=>r.url().endsWith('/api/v1/crop-health'));
  if(crop==='aman')await page.locator('#health-context-stage').selectOption('unknown');
  await page.getByRole('button',{name:'সতর্কতা দেখুন'}).click();
  const r=await response;expect(r.status()).toBe(200);const body=await r.json();
  expect(body.crop).toBe(crop);expect(body.diagnosis).toBeNull();expect(body.mode).toBe('source_lookup');
  expect(body.guidance.length).toBeGreaterThan(0);
  await expect(page.getByRole('heading',{name:'আপনার করণীয় ও সতর্কতা'})).toBeVisible();
  expect(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth)).toBe(false);
 });
}
