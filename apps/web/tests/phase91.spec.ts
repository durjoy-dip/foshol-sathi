import {selectDistrict} from './district-helper';
import {test,expect} from '@playwright/test';

const names=['আবহাওয়া ও ফসলের যত্ন','কৃষি সহায়ক','ফসলের স্বাস্থ্য','ফসলের ক্যালেন্ডার'];
for(const width of [360,390,440,768,1024,1440]){
 test(`editorial home and shared navigation at ${width}px`,async({page},info)=>{
  await page.setViewportSize({width,height:1000});await page.goto('/');await page.evaluate(()=>document.fonts.ready);
  const nav=page.getByRole('navigation',{name:'প্রধান সুবিধা'});await expect(nav.getByRole('link')).toHaveCount(4);
  for(const name of names){const link=nav.getByRole('link',{name,exact:true});await expect(link).toBeVisible();const box=await link.boundingBox();expect(box!.height).toBeGreaterThanOrEqual(48);expect(box!.y+box!.height).toBeLessThan(1000);}
  await expect(page.getByRole('link',{name:'আবহাওয়াভিত্তিক যত্ন দেখুন'})).toBeVisible();
  const photograph=page.locator('.hero-photograph img');await expect(photograph).toBeVisible();expect(await photograph.evaluate((img:HTMLImageElement)=>img.complete&&img.naturalWidth>0)).toBe(true);
  expect(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth)).toBe(false);
  // Full-page capture does not trigger offscreen lazy images: verify real scroll loading first.
  const fields=page.locator('.feature-climate img');await fields.scrollIntoViewIfNeeded();await expect.poll(()=>fields.evaluate((img:HTMLImageElement)=>img.complete&&img.naturalWidth>0)).toBe(true);await page.evaluate(()=>scrollTo(0,0));
  await page.screenshot({path:info.outputPath(`homepage-${width}.png`),fullPage:true});
  await selectDistrict(page,'#district','dhaka');await page.locator('#crop').selectOption('aman');await page.locator('#stage').selectOption('flowering');
  await nav.getByRole('link',{name:names[1],exact:true}).click();await expect(page.locator('#chat-district')).toHaveValue('ঢাকা');await expect(page.locator('#chat-crop')).toHaveValue('aman');await expect(page.locator('#chat-stage')).toHaveValue('flowering');
  await expect(nav.locator('[aria-current=page]')).toHaveText(names[1]);
  await nav.getByRole('link',{name:names[2],exact:true}).click();await expect(page.locator('#crop')).toHaveValue('aman');await expect(page.locator('input[type=file]')).toHaveCount(0);
  await nav.getByRole('link',{name:names[3],exact:true}).click();await expect(page.locator('#crop')).toHaveValue('aman');await expect(page.locator('.form-card')).toContainText('ঢাকা অঞ্চলের');
  for(const route of ['#/assistant','#/health','#/calendar']){await page.goto('/'+route);await expect(nav).toBeVisible();expect(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth)).toBe(false);}
  // Full navigation above was deliberate; fresh direct routes reset ephemeral farm context.
  await nav.getByRole('link',{name:names[0],exact:true}).click();await page.getByRole('link',{name:'আবহাওয়াভিত্তিক যত্ন দেখুন'}).click();await expect(page.locator('#care')).toBeFocused();
  await selectDistrict(page,'#district','dhaka');const response=page.waitForResponse(r=>r.url().includes('/api/v1/analyze'));
  await page.getByRole('button',{name:'আবহাওয়া ও কৃষি পরামর্শ দেখুন'}).click();const r=await response;expect(r.status()).toBe(200);const body=await r.json();expect(body.finding).toBeNull();expect(body.advice.length).toBeGreaterThan(0);expect(body.ai.mode).toBe(process.env.EXPECT_AI==='1'?'ai_selection':'source_lookup');
  await expect(page.locator('.advice-card').first()).toBeVisible();expect(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth)).toBe(false);
 });
}
test('keyboard skip link preserves the current feature route',async({page})=>{
 await page.emulateMedia({reducedMotion:'reduce'});
 await page.goto('/#/assistant');await page.keyboard.press('Tab');await expect(page.getByRole('link',{name:'মূল বিষয়বস্তুতে যান'})).toBeFocused();await page.keyboard.press('Enter');await expect(page.locator('#main-content')).toBeFocused();await expect(page).toHaveURL(/#\/assistant$/);
 const link=page.getByRole('navigation',{name:'প্রধান সুবিধা'}).getByRole('link',{name:names[3],exact:true});await link.focus();expect(await link.evaluate(e=>getComputedStyle(e).outlineStyle)).not.toBe('none');expect(await link.evaluate(e=>getComputedStyle(e).transitionDuration)).toBe('0s');await page.keyboard.press('Enter');await expect(page.getByRole('heading',{name:names[3],exact:true})).toBeVisible();
});
test('options failure keeps shared navigation and retry available',async({page})=>{
 await page.route('**/api/v1/options',r=>r.abort());await page.goto('/#/health');await expect(page.getByRole('alert')).toBeVisible();await expect(page.getByRole('navigation',{name:'প্রধান সুবিধা'}).getByRole('link')).toHaveCount(4);await page.unroute('**/api/v1/options');await page.getByRole('button',{name:'আবার সংযোগ করুন'}).click();await expect(page.locator('#district')).toBeVisible();
});
test('missing photograph does not block the real advisory form',async({page})=>{
 await page.route('**/assets/bangladesh-farmer*',r=>r.abort());await page.goto('/');await page.getByRole('link',{name:'আবহাওয়াভিত্তিক যত্ন দেখুন'}).click();await expect(page.locator('#district')).toBeVisible();await expect(page.getByRole('button',{name:'আবহাওয়া ও কৃষি পরামর্শ দেখুন'})).toBeEnabled();
});
test('main text and action color pairs meet readable contrast',async({page})=>{
 await page.goto('/');
 const results=await page.evaluate(()=>{
  const luminance=(color:string)=>{const rgb=color.match(/[\d.]+/g)!.slice(0,3).map(Number).map(v=>{v/=255;return v<=.04045?v/12.92:((v+.055)/1.055)**2.4;});return .2126*rgb[0]+.7152*rgb[1]+.0722*rgb[2];};
  return ['.hero-copy h1','.hero-description','.hero-cta','.primary-nav a','.hero-crops span','.feature-climate p','.feature-climate-copy>a','.feature-supporting p'].map(selector=>{
   const node=document.querySelector(selector)!;let bg:Element|null=node;
   while(bg&&['rgba(0, 0, 0, 0)','transparent'].includes(getComputedStyle(bg).backgroundColor))bg=bg.parentElement;
   const a=luminance(getComputedStyle(node).color),b=luminance(bg?getComputedStyle(bg).backgroundColor:'rgb(255,255,255)');
   return {selector,ratio:(Math.max(a,b)+.05)/(Math.min(a,b)+.05)};
  });
 });
 for(const result of results)expect(result.ratio, result.selector).toBeGreaterThanOrEqual(4.5);
});
