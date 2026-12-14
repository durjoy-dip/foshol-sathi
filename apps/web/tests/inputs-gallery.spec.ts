import {expect, test, type Page} from '@playwright/test';
import {selectDistrict} from './district-helper';
import {openNavigation} from './navigation-helper';
import library from '../../../content/disease_library.json' with {type:'json'};

const send='নির্দেশিকা দেখুন';
const ipm='নিরাপদ IPM ও বালাইনাশক';
const guidePath='**/api/v1/inputs/guide';
async function choose(page:Page,crop:string,stage:string){
  await page.locator('#crop').selectOption(crop);
  await page.locator('#stage').selectOption(stage);
}

test('district is optional, seasonal nutrient classes are distinct from fertilizer and harvest',async({page},info)=>{
  await page.goto('/');
  await page.locator('.inputs-feature a').click();
  await expect(page).toHaveURL(/#\/inputs$/);
  await expect(page.locator('#district')).not.toHaveAttribute('required','');
  await choose(page,'tomato','vegetative');
  await page.getByRole('button',{name:send}).click();
  const result=page.locator('.input-result');
  await expect(page.locator('#guide-title')).toBeFocused();
  await expect(result).toContainText('জেলা বাছাই না করায়');
  await expect(result).toContainText('SRDI');
  await expect(result).toContainText('১৫ ও ৩৫');
  await result.locator('summary').first().click();
  await expect(result.locator('table')).toContainText('কেজি/হেক্টর');
  await expect(result.locator('tbody tr')).toHaveCount(7);
  await expect(result.locator('tbody tr').first()).toContainText('১২১–১৬০');
  await result.locator('summary').last().click();
  await expect(result.locator('a[href*="apps.barc.gov.bd"]')).toHaveCount(2);
  for(const width of [360,768,1280,1920]){
    await page.setViewportSize({width,height:900});
    expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth)).toBe(true);
    if(width===360||width===1280)await page.locator('.inputs-page').screenshot({path:info.outputPath('guide-'+width+'.png')});
  }
  await page.locator('#stage').selectOption('harvest');
  await expect(result).toHaveCount(0);
  await page.getByRole('button',{name:send}).click();
  await expect(result).toContainText('সংগ্রহের সময় সার দেবেন না');
  await expect(result.locator('table')).toHaveCount(0);
});

test('rain warning first, four IPM steps, retry and independent farm',async({page},info)=>{
  await page.goto('/#/inputs');
  const posts:unknown[]=[];
  await page.route(guidePath,async route=>{
    posts.push(route.request().postDataJSON());
    if(posts.length===1)return route.abort();
    const response=await route.fetch();
    const body=await response.json();
    await route.fulfill({response,json:{...body,weather_warning_bn:'পূর্বাভাসে বৃষ্টি রয়েছে — ভারী বৃষ্টির আগে ইউরিয়া উপরিপ্রয়োগ বা স্প্রে পিছিয়ে দিন।',weather:{
      status:'available',periods:[
        {start:'2026-12-14T00:00:00Z',end:'2026-12-15T00:00:00Z',complete:true,precipitation_mm:0},
        {start:'2026-12-15T00:00:00Z',end:'2026-12-15T06:00:00Z',complete:false,precipitation_mm:7},
      ],note_bn:'পরীক্ষার পূর্বাভাস',
    }}});
  });
  await page.getByRole('button',{name:ipm}).click();
  await choose(page,'aman','vegetative');
  await selectDistrict(page,'#district','dhaka');
  await expect(page.getByRole('button',{name:send})).toBeDisabled();
  await page.locator('#issue').selectOption('waterlogged');
  await page.getByRole('button',{name:send}).click();
  await page.getByRole('button',{name:'আবার চেষ্টা করুন'}).click();
  await expect(page.locator('#guide-title + .input-rain')).toContainText('ঢাকা');
  const periods=page.getByText('ঢাকা জেলার পূর্বাভাসের সব সময়কাল দেখুন');
  await periods.click();
  await expect(page.locator('.forecast-period')).toHaveCount(2);
  await expect(page.locator('.forecast-period').last()).toContainText('৭ মিমি');
  await periods.click();
  expect(posts).toEqual(Array(2).fill({mode:'ipm',crop:'aman',district_id:'dhaka',issue_id:'waterlogged',growth_stage:'vegetative'}));
  const steps=page.locator('.ipm-steps li');
  await expect(steps).toHaveCount(4);
  await expect(steps.first()).toContainText('সব পানি বের করবেন না');
  await expect(steps.nth(1)).toContainText('১৬১২৩');
  await expect(steps.last()).toContainText('PHI');
  await expect(page.locator('.input-safety')).toContainText('সার কোনো রোগের ওষুধ নয়');
  await page.locator('.input-result').screenshot({path:info.outputPath('ipm.png')});
  await page.locator('#crop').selectOption('potato');
  await expect(steps).toHaveCount(0);
  await expect(page.locator('#issue')).toHaveValue('');
  await expect(page.locator('#stage option[value="tuber"]')).toHaveCount(1);
  await openNavigation(page);
  await page.getByRole('navigation').getByRole('link',{name:'আবহাওয়া ও ফসলের যত্ন'}).click();
  await expect(page.locator('#district')).toHaveValue('');
  await expect(page.locator('#crop')).toHaveValue('');
  await openNavigation(page);
  await page.getByRole('navigation').getByRole('link',{name:'সার ও বালাই ব্যবস্থাপনা'}).click();
  await expect(page.locator('#district')).toHaveValue('ঢাকা');
  await expect(page.locator('#crop')).toHaveValue('potato');
});

test('option recovery and an unavailable forecast still allow a guide',async({page})=>{
  await page.goto('/#/inputs');
  await page.route('**/api/v1/inputs/options?*',r=>r.abort(),{times:1});
  await page.locator('#crop').selectOption('potato');
  await page.getByRole('button',{name:'আবার চেষ্টা করুন'}).click();
  await page.locator('#stage').selectOption('tuber');
  await selectDistrict(page,'#district','dhaka');
  await page.route(guidePath,async route=>{
    const response=await route.fetch();
    await route.fulfill({response,json:{...await response.json(),weather:{status:'unavailable'},weather_warning_bn:null}});
  });
  await page.getByRole('button',{name:send}).click();
  await expect(page.locator('.input-result')).toContainText('ঢাকা জেলার পূর্বাভাস পাওয়া যায়নি');
  await expect(page.locator('.input-rain')).toHaveCount(0);
  await expect(page.locator('.soil-disclaimer')).toContainText('SAAO');
});

test('all credited photos switch by keyboard or touch, with matching counters and sources',async({page})=>{
  await page.goto('/#/reference');
  for(const crop of ['tomato','potato','aman']){
    await page.locator('#crop').selectOption(crop);
    for(const item of library.filter(r=>r.crop===crop)){
      const gallery=page.locator('.reference-entry').filter({has:page.getByRole('heading',{name:item.name_bn,exact:true})});
      const radios=gallery.getByRole('radio');
      await expect(radios).toHaveCount(item.images.length===1?0:item.images.length);
      for(const [i,photo] of item.images.entries()){
        if(i===1){
          await radios.first().focus();
          await page.keyboard.press('ArrowRight');
        }else if(i>1)await radios.nth(i).click();
        if(item.images.length>1){
          await expect(radios.nth(i)).toBeChecked();
          expect((await radios.nth(i).boundingBox())!.height).toBeGreaterThanOrEqual(48);
        }
        const main=gallery.locator('.gallery-main');
        await main.scrollIntoViewIfNeeded();
        await expect(main).toHaveAttribute('alt',photo.alt_bn);
        await expect.poll(()=>main.evaluate((img:HTMLImageElement)=>img.complete&&img.naturalWidth===Number(img.getAttribute('width')))).toBe(true);
        const caption=gallery.locator('figcaption');
        await expect(caption).toContainText(photo.author);
        await expect(caption).toContainText(photo.caption_bn);
        await expect(caption.locator('strong')).toHaveText((i+1).toLocaleString('bn-BD')+' / '+item.images.length.toLocaleString('bn-BD'));
        await expect(caption.locator('a').first()).toHaveAttribute('href',photo.page);
        await expect(caption.locator('a').last()).toHaveAttribute('href',photo.licence_url);
      }
    }
  }
});
