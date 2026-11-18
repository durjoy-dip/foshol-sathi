import {selectDistrict} from './district-helper';
import {test,expect} from '@playwright/test';
// Run each project against a fresh process: nine cases remain within the real API rate limit.
for (const width of [360,390,440,768,1360]) {
 test(`climate workflow without symptoms at ${width}px`,async({page})=>{
  await page.setViewportSize({width,height:900});await page.goto('/#/weather');await page.locator('#crop').selectOption('tomato');
  await expect(page.locator('footer')).not.toContainText(/Odyssey|Congress/);
  await expect(page.getByLabel('আপনার জেলা')).toHaveValue('');
  await selectDistrict(page,'#district',width===390?'rajshahi':'dhaka');
  const responsePromise=page.waitForResponse(r=>r.url().includes('/api/v1/analyze'));
  await page.getByRole('button',{name:'আবহাওয়া ও কৃষি পরামর্শ দেখুন'}).click();
  const response=await responsePromise;expect(response.status()).toBe(200);const body=await response.json();
  expect(body.observations).toEqual([]);expect(body.advice.length).toBeGreaterThan(0);
  expect(body.finding).toBeNull();expect(body.image.analyzed_by_model).toBe(false);
  expect(body.ai.mode).toBe(process.env.EXPECT_AI==='1'?'ai_selection':'source_lookup');
  await expect(page.locator('.advice-card').first()).toBeVisible();
  expect(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth)).toBe(false);
  await page.screenshot({path:`test-results/climate-${width}.png`,fullPage:true});
 });
}
for(const kind of ['rain','dry','unavailable']){
 test(`explicit forecast fixture ${kind}`,async({page})=>{
  await page.route('**/api/v1/analyze',async route=>{
   const response=await route.fetch();const body=await response.json();
   body.weather=kind==='unavailable'?{status:'unavailable'}:{status:'available',provider:'MET Norway',precipitation_mm:kind==='rain'?5:0,temperature_min_c:21,temperature_max_c:29,humidity_min_pct:50,humidity_max_pct:90,forecast_start:'2026-11-16T00:00:00Z',forecast_end:'2026-11-17T00:00:00Z',updated_at:'2026-11-15T23:00:00Z',retrieved_at:'2026-11-15T23:30:00Z',note_bn:'পরীক্ষার পূর্বাভাস — সরাসরি আবহাওয়া নয়',source_url:'https://api.met.no/'};
   await route.fulfill({response,json:body});
  });
  await page.goto('/#/weather');await page.locator('#crop').selectOption('tomato');await selectDistrict(page,'#district','rajshahi');
  await page.getByRole('button',{name:'আবহাওয়া ও কৃষি পরামর্শ দেখুন'}).click();
  await expect(page.locator('.weather')).toContainText('রাজশাহী');
  await expect(page.locator('.weather')).toContainText(kind==='unavailable'?'পূর্বাভাস পাওয়া যায়নি':'পরীক্ষার পূর্বাভাস');
 });
}
test('network failure recovers',async({page})=>{
 await page.goto('/#/weather');await page.locator('#crop').selectOption('tomato');await selectDistrict(page,'#district','dhaka');
 await page.route('**/api/v1/analyze',r=>r.abort());
 await page.getByRole('button',{name:'আবহাওয়া ও কৃষি পরামর্শ দেখুন'}).click();
 await expect(page.getByRole('alert')).toBeVisible();
 await expect(page.getByRole('button',{name:'আবহাওয়া ও কৃষি পরামর্শ দেখুন'})).toBeEnabled();
});
