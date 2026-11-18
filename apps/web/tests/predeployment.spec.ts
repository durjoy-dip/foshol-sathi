import {test,expect} from '@playwright/test';
import {selectDistrict} from './district-helper';
import {bangladeshDate,bangladeshTime} from '../src/dates';
for(const crop of ['tomato','aman','potato'])test(`health result scroll after crop/symptom/repeated submissions ${crop}`,async({page},info)=>{
 await page.emulateMedia({reducedMotion:'reduce'});await page.goto('/#/health');await page.locator('#crop').selectOption(crop);
 const submit=page.getByRole('button',{name:'সতর্কতা দেখুন'});const heading=page.getByRole('heading',{name:'আপনার করণীয় ও সতর্কতা'});
 for(const symptom of [crop==='aman'?'পাতায় বাদামি দাগ':'পাতায় দাগ','ঠিক বুঝতে পারছি না']){
  await page.getByLabel(symptom,{exact:true}).check();await submit.click();await expect(heading).toBeFocused();await expect.poll(async()=>Math.round((await heading.boundingBox())!.y)).toBeGreaterThanOrEqual((await page.locator('.app-header').boundingBox())!.height);expect((await heading.boundingBox())!.y).toBeLessThan(210);
 }
 await submit.click();await expect(heading).toBeFocused();
 await page.locator('#crop').selectOption(crop==='tomato'?'potato':'tomato');await page.getByLabel('পাতায় দাগ',{exact:true}).check();await submit.click();await expect(heading).toBeFocused();expect((await heading.boundingBox())!.y).toBeLessThan(210);
 await page.screenshot({path:info.outputPath(`health-${crop}.png`)});
});
test('date-only reference omits invented time while midnight intervals stay accurate',async({page})=>{
 expect(bangladeshDate('2026-11-19')).toContain('নভেম্বর');expect(bangladeshDate('2026-11-19')).not.toContain('০০:০০');expect(bangladeshTime('2026-11-18T18:00:00+00:00')).toContain('০০:০০');
 await page.goto('/#/assistant');await page.locator('#chat-crop').selectOption('tomato');await selectDistrict(page,'#chat-district','dhaka');
 await page.route('**/api/v1/assistant',r=>r.fulfill({json:{topic:'rain',answer_bn:'পরীক্ষার উত্তর',advice:[],sources:[],ai:{mode:'source_lookup',message_bn:'পরীক্ষার নির্ধারিত উত্তর'},weather:{status:'available',calendar_day:'2026-11-19',forecast_start:'2026-11-18T18:00:00+00:00',forecast_end:'2026-11-19T18:00:00+00:00',precipitation_mm:0}}}));
 await page.locator('#chat-question').fill('আগামীকাল বৃষ্টি হবে?');await page.getByRole('button',{name:'প্রশ্ন পাঠান'}).click();await expect(page.locator('.weather-district')).toHaveText('জেলা: ঢাকা');await expect(page.locator('.forecast-reference-date')).not.toContainText('০০:০০');await expect(page.locator('.forecast-period')).toContainText('০০:০০');
});
test('chat reset clears conversation/context and keeps independently selected farm',async({page},info)=>{
 await page.goto('/#/assistant');await page.locator('#chat-crop').selectOption('tomato');await selectDistrict(page,'#chat-district','dhaka');await page.locator('#chat-question').fill('টমেটো গাছে কখন পানি দেব?');const response=page.waitForResponse(r=>r.url().includes('/api/v1/assistant'));await page.getByRole('button',{name:'প্রশ্ন পাঠান'}).click();const body=await(await response).json();expect(body.ai.mode).toBe(process.env.EXPECT_AI==='1'?'ai_selection':'source_lookup');await expect(page.locator('.chat-turn')).toHaveCount(1);
 const reset=page.getByRole('button',{name:'নতুন আলাপ শুরু করুন'});await reset.scrollIntoViewIfNeeded();expect((await reset.boundingBox())!.height).toBeGreaterThanOrEqual(48);await page.screenshot({path:info.outputPath('reset-button.png')});await reset.focus();await page.keyboard.press('Enter');await expect(page.locator('.chat-turn')).toHaveCount(0);await expect(page.locator('#chat-question')).toBeFocused();await expect(page.locator('#chat-question')).toHaveValue('');await expect(page.locator('#chat-crop')).toHaveValue('tomato');await expect(page.locator('#chat-district')).toHaveValue('ঢাকা');
});
test('reference return actions, concise text and legal acknowledgements',async({page})=>{
 await page.emulateMedia({reducedMotion:'reduce'});const errors:string[]=[];page.on('pageerror',e=>errors.push(e.message));await page.goto('/#/reference');await expect(page.getByRole('button',{name:'ফসল পরিবর্তন করুন'})).toHaveCount(0);
 for(const crop of ['tomato','aman','potato']){await page.locator('#crop').selectOption(crop);const buttons=page.getByRole('button',{name:'ফসল পরিবর্তন করুন'});await expect(buttons).toHaveCount(1);await expect(page.locator('.reference-entry button')).toHaveCount(0);expect(await buttons.evaluate(e=>e.previousElementSibling?.classList.contains('reference-list'))).toBe(true);await buttons.scrollIntoViewIfNeeded();await buttons.click();await expect(page.locator('#crop')).toBeFocused();expect((await page.locator('#crop').boundingBox())!.y).toBeGreaterThanOrEqual((await page.locator('.app-header').boundingBox())!.height);await expect(page.locator('.reference-entry').first()).toContainText('লাইসেন্স');}
 await expect(page.locator('main')).not.toContainText('মাপ কমিয়ে WebP');await expect(page.locator('main')).not.toContainText('পর্যালোচনা বাকি');await expect(page.locator('main')).not.toContainText('সব ছবির স্বীকৃতি ও পরিবর্তনের বিবরণ');const credits=await(await page.request.get('/licenses/PHOTOGRAPHY.txt')).text();expect(credits).toContain('Resized and WebP');expect(credits).toContain('Donald Groth');
 for(const route of ['weather','assistant','health','calendar','reference']){await page.goto('/#/'+route);await expect(page.locator('main h1')).toBeVisible();expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth)).toBe(true);}expect(errors).toEqual([]);
});

test('health Retry resubmits the same observations and growth stage',async({page})=>{
 await page.goto('/#/health');
 await page.locator('#crop').selectOption('aman');
 const symptom=page.getByLabel('জমিতে পানি জমেছে',{exact:true});
 await symptom.check();
 await page.locator('#health-context-stage').selectOption('flowering');
 const bodies:unknown[]=[];
 await page.route('**/api/v1/crop-health',async route=>{
  bodies.push(route.request().postDataJSON());
  if(bodies.length===1)await route.abort();
  else await route.continue();
 });
 await page.getByRole('button',{name:'সতর্কতা দেখুন'}).click();
 await expect(page.getByRole('alert')).toContainText('সতর্কতা পাওয়া যায়নি');
 await page.getByRole('button',{name:'আবার চেষ্টা করুন'}).click();
 await expect(page.getByRole('heading',{name:'আপনার করণীয় ও সতর্কতা'})).toBeVisible();
 await expect(symptom).toBeChecked();
 expect(bodies).toEqual(Array(2).fill({crop:'aman',growth_stage:'flowering',symptoms:['waterlogged']}));
});

test('assistant localizes connection failures and allows resubmission',async({page})=>{
 await page.goto('/#/assistant');
 await page.locator('#chat-crop').selectOption('tomato');
 await selectDistrict(page,'#chat-district','dhaka');
 const question=page.locator('#chat-question');
 const send=page.getByRole('button',{name:'প্রশ্ন পাঠান'});
 await question.fill('সেচ দেব কি?');
 await page.route('**/api/v1/assistant',route=>route.abort());
 await send.click();
 await expect(page.getByRole('alert')).toHaveText('সংযোগ পাওয়া যায়নি। আবার চেষ্টা করুন।');
 await expect(question).toHaveValue('সেচ দেব কি?');
 await page.unroute('**/api/v1/assistant');
 await send.click();
 await expect(page.locator('.chat-turn')).toHaveCount(1);
});

test('weather advice numbering follows displayed groups',async({page})=>{
 await page.goto('/#/weather');
 await page.locator('#crop').selectOption('aman');
 await page.locator('#stage').selectOption('flowering');
 await selectDistrict(page,'#district','dhaka');
 await expect(page.locator('input[type=file]')).toHaveCount(0);
 await expect(page.locator('.submit-note')).toContainText('ছবি আপলোড করা যায় না');
 await page.route('**/api/v1/analyze',async route=>{
  const response=await route.fetch();
  const body=await response.json();
  // Reproduce the audit's watch-then-now ordering independently of the reranker.
  body.advice.sort((a:{group:string},b:{group:string})=>Number(b.group==='watch')-Number(a.group==='watch'));
  expect(body.advice.map((card:{group:string})=>card.group)).toEqual(['watch','now']);
  await route.fulfill({response,json:body});
 });
 await page.getByRole('button',{name:'আবহাওয়া ও কৃষি পরামর্শ দেখুন'}).click();
 await expect(page.locator('.advice-number')).toHaveText(['১','২']);
});

test('the assembled Bangla homepage and local assets are served and ready',async({page})=>{
 const ready=await page.request.get('/readyz');
 expect(ready.ok()).toBe(true);
 await page.goto('/');
 await expect(page.locator('html')).toHaveAttribute('lang','bn');
 await expect(page.locator('#home-title')).toBeVisible();
 const assets=await page.locator('script[src^="/assets/"], link[href^="/assets/"]').evaluateAll(
  elements=>elements.map(element=>element.getAttribute('src')||element.getAttribute('href')!)
 );
 expect(assets.length).toBeGreaterThanOrEqual(3);
 for(const asset of assets)expect((await page.request.get(asset)).ok()).toBe(true);
 await expect.poll(()=>page.locator('.landscape-hero img').evaluate(
  (img:HTMLImageElement)=>img.naturalWidth
 )).toBeGreaterThan(0);
 expect((await page.request.get('/licenses/PHOTOGRAPHY.txt')).ok()).toBe(true);
});
