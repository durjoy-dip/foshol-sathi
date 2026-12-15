import {test,expect} from '@playwright/test';
import {openNavigation} from './navigation-helper';
import {selectDistrict} from './district-helper';
import {bangladeshTime} from '../src/dates';
const weather={status:'available',source_url:'https://api.met.no/',retrieved_at:'2026-11-17T01:00:00Z',updated_at:'2026-11-17T00:00:00Z',note_bn:'পরীক্ষার পূর্বাভাস; সরাসরি আবহাওয়া নয়',periods:[0,1,2].map((i)=>({start:`2026-11-${17+i}T00:00:00Z`,end:`2026-11-${i===2?19:18+i}T${i===2?'06':'00'}:00:00Z`,complete:i<2,precipitation_mm:i,temperature_min_c:20,temperature_max_c:28,humidity_min_pct:60,humidity_max_pct:90}))};
for(const width of [360,390,440,768,1024,1280,1440,1920])test(`targeted hierarchy, footer and empty crops ${width}`,async({page},info)=>{
 await page.setViewportSize({width,height:1000});await page.goto('/');await expect(page.locator('.bottom-note')).toHaveCount(1);await expect(page.locator('footer .footer-brand')).toHaveCount(0);await expect(page.locator('footer')).toContainText('তথ্যসূত্রের আলোকে, ফসলের যত্নে');
 if(width<768){await page.emulateMedia({reducedMotion:'no-preference'});await openNavigation(page);await expect(page.getByRole('button',{name:'মেনু বন্ধ করুন'})).toHaveAttribute('aria-expanded','true');expect(await page.locator('.hamburger-lines span').first().evaluate(e=>getComputedStyle(e).transitionDuration.split(', '))).toEqual(['0.225s','0.225s']);await page.keyboard.press('Escape');await page.emulateMedia({reducedMotion:'reduce'});expect(await page.locator('.hamburger-lines span').first().evaluate(e=>getComputedStyle(e).transitionDuration)).toBe('0s');}
 await page.screenshot({path:info.outputPath(`home-${width}.png`),fullPage:true});
 for(const route of ['weather','assistant','health','calendar','reference']){await page.goto('/#/'+route);await expect(page.locator('select').first()).toHaveValue('');await expect(page.locator('select').first().locator('option:checked')).toHaveText('আপনার ফসল বেছে নিন');await expect(page.locator('.bottom-note')).toHaveCount(0);expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth)).toBe(true);}
});
test('each feature owns crop and district, retained weather remains original',async({page})=>{
 await page.goto('/#/weather');await page.locator('#crop').selectOption('potato');await selectDistrict(page,'#district','dhaka');
 for(const [label,selector] of [['কৃষি সহায়ক','#chat-crop'],['ফসলের স্বাস্থ্য','#crop'],['ফসলের ক্যালেন্ডার','#crop'],['ফসলের রোগের উদাহরণ','#crop']]){await openNavigation(page);await page.getByRole('navigation').getByRole('link',{name:label,exact:true}).click();await expect(page.locator(selector)).toHaveValue('');await page.locator(selector).selectOption('aman');}
 await openNavigation(page);await page.getByRole('navigation').getByRole('link',{name:'আবহাওয়া ও ফসলের যত্ন',exact:true}).click();await expect(page.locator('#crop')).toHaveValue('potato');await expect(page.locator('#district')).toHaveValue('ঢাকা');
});
test('three forecast blocks preserve partial duration and long month names',async({page})=>{
 await page.goto('/#/weather');const base=await (await page.request.post('/api/v1/analyze',{multipart:{crop:'tomato',district_id:'dhaka',growth_stage:'unknown',symptoms:'[]'}})).json();
 await page.route('**/api/v1/analyze',r=>r.fulfill({json:{...base,weather}}));await page.locator('#crop').selectOption('tomato');await selectDistrict(page,'#district','dhaka');await page.getByRole('button',{name:'আবহাওয়া ও কৃষি পরামর্শ দেখুন'}).click();
 await expect(page.locator('.forecast-period h4')).toHaveText(['১ম সময়কাল','২য় সময়কাল','৩য় সময়কাল']);await expect(page.locator('.forecast-period').last()).toContainText('আংশিক পূর্বাভাস · ৬ ঘণ্টা');await expect(page.locator('.weather')).toContainText('নভেম্বর');
 for(let month=1;month<=12;month++){const text=bangladeshTime(`2026-${String(month).padStart(2,'0')}-15T00:00:00Z`);expect(text).toContain('বাংলাদেশ সময়');expect(text).not.toMatch(/জানু |ফেব্রু |নভে |ডিসে /);}
});
test('assistant scrolls to question, first-period weather for either district, no typing scroll',async({page},info)=>{
 await page.goto('/#/assistant');await page.locator('#chat-crop').selectOption('tomato');
 await page.route('**/api/v1/assistant',async r=>{await new Promise(resolve=>setTimeout(resolve,200));const body=r.request().postDataJSON();await r.fulfill({json:{topic:'rain',answer_bn:'পরীক্ষার উত্তর। '.repeat(130),advice:[],sources:[],weather:body.question.includes('অনুপলব্ধ')?{status:'unavailable'}:weather,ai:{mode:'source_lookup',message_bn:'পরীক্ষার নির্ধারিত উত্তর'},context:null}});});
 for(const district of ['dhaka','sylhet']){await selectDistrict(page,'#chat-district',district);await page.locator('#chat-question').fill('আগামীকাল বৃষ্টি হলে কী করব?');await page.getByRole('button',{name:'প্রশ্ন পাঠান'}).click();await expect(page.locator('.chat-turn')).toHaveCount(1);await expect(page.locator('.assistant-weather .forecast-period')).toHaveCount(1);await expect(page.locator('.assistant-weather')).toContainText(district==='dhaka'?'ঢাকা':'সিলেট');expect((await page.locator('.chat-turn').boundingBox())!.y).toBeGreaterThanOrEqual(64);expect((await page.locator('.chat-turn').boundingBox())!.y).toBeLessThan(400);}
 await page.screenshot({path:info.outputPath('assistant-first-period.png'),fullPage:true});await page.locator('#chat-question').scrollIntoViewIfNeeded();await page.locator('#chat-question').fill('অনুপলব্ধ পূর্বাভাস');const y=await page.evaluate(()=>scrollY);await page.locator('#chat-question').press('End');expect(await page.evaluate(()=>scrollY)).toBe(y);await page.getByRole('button',{name:'প্রশ্ন পাঠান'}).click();await expect(page.locator('.chat-turn')).toHaveCount(2);await expect(page.locator('.assistant-weather').last()).toContainText('পূর্বাভাস পাওয়া যায়নি');
});

test('short turns stay compact and suggestions, confirmations and typed replies reveal the latest question',async({page})=>{
  await page.emulateMedia({reducedMotion:'reduce'});
  await page.goto('/#/assistant');
  await page.locator('#chat-crop').selectOption('tomato');
  await selectDistrict(page,'#chat-district','dhaka');
  const turns=page.locator('.chat-turn');
  const latest=turns.last();
  const followup=page.locator('.suggestions[aria-label="উত্তর নিশ্চিত করুন"]');
  const draft=page.locator('#chat-question');
  const send=page.getByRole('button',{name:'প্রশ্ন পাঠান'});
  async function checkPosition(count:number){
    await expect(turns).toHaveCount(count);
    const header=await page.locator('.app-header').boundingBox();
    await expect.poll(async()=>{
      const y=(await latest.boundingBox())!.y;
      return y>=Math.max(64,header!.y+header!.height)&&y<400;
    }).toBe(true);
    expect(await latest.evaluate(turn=>{
      const answer=turn.querySelector('.chat-answer')!;
      return turn.getBoundingClientRect().bottom-answer.getBoundingClientRect().bottom;
    })).toBeLessThan(32);
  }

  await page.getByRole('button',{name:'টমেটো গাছে কখন পানি দেব?'}).click();
  await checkPosition(1);
  await followup.getByRole('button',{name:'টমেটো · মাটি এখন ভেজা'}).click();
  await checkPosition(2);
  await expect(latest).toContainText('ভেজা বলেছেন');

  await draft.fill('আগামীকাল বিকালে বৃষ্টি হবে?');
  await send.click();
  await checkPosition(3);
  await expect(latest).toContainText('কোন সময়ের পূর্বাভাস');
  const afterAnswer=(await latest.locator('.chat-answer').boundingBox())!;
  expect((await followup.boundingBox())!.y-afterAnswer.y-afterAnswer.height).toBeLessThan(60);

  await draft.scrollIntoViewIfNeeded();
  await draft.focus();
  const start=await page.evaluate(()=>scrollY);
  await page.keyboard.insertText('কোন সার ইউজ করবো');
  await page.evaluate(()=>new Promise<void>(resolve=>requestAnimationFrame(()=>requestAnimationFrame(()=>resolve()))));
  expect(await page.evaluate(()=>scrollY)).toBe(start);
  await send.click();
  await checkPosition(4);
  await expect(latest).toContainText('সার ও বালাই ব্যবস্থাপনা');
  await expect(latest).not.toContainText('কোন সময়ের পূর্বাভাস');
  await expect(followup.getByRole('link',{name:/আবহাওয়া/})).toHaveAttribute('href','#/weather');
  const inputs=followup.getByRole('link',{name:/সার ও বালাই ব্যবস্থাপনা/});
  await expect(inputs).toHaveAttribute('href','#/inputs');
  await inputs.click();
  await expect(page).toHaveURL(/#\/inputs$/);
});
