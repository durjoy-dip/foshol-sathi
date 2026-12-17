import {expect, test, type Page} from '@playwright/test';
import {selectDistrict} from './district-helper';
import library from '../../../content/disease_library.json' with {type:'json'};

const paths={
  weather:'**/api/v1/analyze',assistant:'**/api/v1/assistant',health:'**/api/v1/crop-health',
  inputs:'**/api/v1/inputs/guide',docs:'**/mcp',
};
async function prepare(page:Page,feature:keyof typeof paths) {
  await page.goto(feature==='docs'?'/docs':'/#/'+feature);
  if(feature==='docs')return page.getByRole('button',{name:'Run Aman MCP check'});
  const prefix=feature==='assistant'?'#chat-':'#';
  await page.locator(prefix+'crop').selectOption('tomato');
  if(feature==='weather'||feature==='assistant')await selectDistrict(page,prefix+'district','dhaka');
  if(feature==='assistant')await page.locator('#chat-question').fill('পাতায় দাগ হয়েছে কী করব?');
  if(feature==='health')await page.getByLabel('পাতায় দাগ',{exact:true}).check();
  if(feature==='inputs')await page.locator('#stage').selectOption('vegetative');
  return page.locator('button.submit');
}

for(const feature of ['inputs','health','weather','assistant','docs'] as const) {
  test(`response errors and exact Retry-After on ${feature}`,async({page})=>{
    const button=await prepare(page,feature);
    const message='জমির তথ্য আবার যাচাই করুন।';
    const banner=feature==='docs'?page.locator('.docs-response'):page.getByRole('alert');
    for(const wait of ['12','1','invalid','']) {
      await page.route(paths[feature],route=>route.fulfill({
        status:wait?429:422,headers:wait?{'Retry-After':wait}:{},json:{error:{message_bn:message}},
      }),{times:1});
      await button.click();
      if(wait==='12'||wait==='1'){
        await expect(banner).toContainText(feature==='docs'?
          `Shared request limit reached. Wait ${wait} second${wait==='1'?'':'s'} before retrying.`:
          `এখন সেবা ব্যস্ত। ${wait==='1'?'১':'১২'} সেকেন্ড পরে আবার চেষ্টা করুন।`);
      }else{
        await expect(banner).toContainText(wait&&feature==='docs'?'Please retry shortly.':message);
      }
    }
  });
}

test('cursor distinguishes incomplete forms from a pending request',async({page})=>{
  await page.goto('/#/assistant');
  await expect(page.locator('.suggestions button').first()).toHaveCSS('cursor','not-allowed');
  await page.goto('/#/inputs');
  const submit=page.locator('button.submit');
  await expect(submit).toHaveCSS('cursor','not-allowed');
  await page.locator('#crop').selectOption('tomato');
  await page.locator('#stage').selectOption('vegetative');
  let release!:()=>void;
  const held=new Promise<void>(resolve=>{release=resolve;});
  await page.route(paths.inputs,async route=>{
    await held;
    await route.fulfill({status:429,body:'Busy'});
  });
  await submit.click();
  try{
    await expect(submit).toHaveCSS('cursor','wait');
    await expect(page.locator('.input-modes button').first()).toHaveCSS('cursor','not-allowed');
  }finally{release();}
  await expect(page.getByRole('alert')).toHaveText('এখন সেবা ব্যস্ত। একটু পরে আবার চেষ্টা করুন।');
});

test('docs copy feedback resets and external API views preserve the portal',async({page})=>{
  await page.addInitScript(()=>Object.defineProperty(navigator,'clipboard',{value:{writeText:async()=>{}}}));
  await page.goto('/docs');
  for(const path of ['/api/docs','/api/redoc','/openapi.json']){
    const link=page.locator(`a[href="${path}"]`);
    await expect(link).toHaveAttribute('target','_blank');
    await expect(link).toHaveAttribute('rel','noreferrer');
  }
  await page.locator('.docs-commands summary').click();
  const copy=page.getByRole('button',{name:'Copy Call Aman triage'});
  await copy.click();
  await expect(copy).toHaveText('Copied');
  await expect(copy).toHaveText('Copy',{timeout:3500});
});

test('previous selection requires a tap, preserves stage isolation and optional district can be cleared',async({page})=>{
  await prepare(page,'weather');
  await page.locator('#stage').selectOption('flowering');
  await expect(page.locator('.district-clear')).toHaveCount(0);
  for(const feature of ['inputs','assistant','health','reference','calendar']){
    await page.goto('/#/'+feature);
    const prefix=feature==='assistant'?'#chat-':'#';
    const crop=page.locator(prefix+'crop');
    const district=page.locator(prefix+'district');
    const single=feature==='health'||feature==='reference';
    await expect(crop).toHaveValue('');
    if(!single)await expect(district).toHaveValue('');
    const chip=page.locator('.farm-reuse');
    await expect(chip).toHaveText(single?'আগের ফসল বসান: টমেটো':'আগের বাছাই বসান: ঢাকা · টমেটো');
    await chip.click();
    await expect(crop).toHaveValue('tomato');
    await expect(chip).toHaveCount(0);
    if(!single)await expect(district).toHaveValue('ঢাকা');
    if(feature==='inputs'){
      await expect(page.locator('#stage')).toHaveValue('');
      const clear=page.getByRole('button',{name:'জেলা মুছুন'});
      const box=await clear.boundingBox();
      expect(Math.min(box!.width,box!.height)).toBeGreaterThanOrEqual(48);
      await clear.focus();
      await page.keyboard.press('Enter');
      await expect(district).toHaveValue('');
      await expect(district).toBeFocused();
      await expect(clear).toHaveCount(0);
      await selectDistrict(page,'#district','rajshahi');
      await clear.click();
      await expect(district).toHaveValue('');
      await selectDistrict(page,'#district','dhaka');
    }
    if(feature==='calendar')await expect(page.locator('.form-card')).toContainText('ঢাকা অঞ্চল');
  }
  await page.reload();
  await expect(page.locator('#crop')).toHaveValue('');
  await expect(page.locator('.farm-reuse')).toHaveCount(0);
});

test('calendar rejects an unsupported selection and a crop-only choice cannot invent a pair',async({page})=>{
  await page.goto('/#/weather');
  await page.locator('#crop').selectOption('potato');
  await selectDistrict(page,'#district','sylhet');
  await page.goto('/#/calendar');
  await expect(page.locator('#crop')).toHaveValue('');
  await expect(page.locator('.farm-reuse')).toHaveCount(0);
  await page.goto('/#/health');
  await page.locator('#crop').selectOption('aman');
  await page.goto('/#/reference');
  await expect(page.locator('.farm-reuse')).toHaveText('আগের ফসল বসান: আমন ধান');
  await page.goto('/#/assistant');
  await expect(page.locator('.farm-reuse')).toHaveText('আগের বাছাই বসান: সিলেট · আলু');
});

test('assistant links symptoms and safe pest referrals to the right tabs after weather',async({page})=>{
  const submit=await prepare(page,'assistant');
  const latest=page.locator('.chat-answer').last();
  const strip=page.locator('[aria-label="উত্তর নিশ্চিত করুন"]');
  const first=page.waitForResponse(paths.assistant);
  await submit.click();
  const response=await first;
  expect(response.status()).toBe(200);
  expect(await response.json()).toMatchObject({status:'answered',topic:'symptom',advice:[{id:'wet-foliage'}]});
  await expect(latest).toContainText('রোগ নিশ্চিত করা যায় না');
  await expect(strip.locator('a[href="#/health"]')).toBeVisible();
  await page.locator('#chat-question').fill('আজ রাতে বৃষ্টি হবে?');
  await submit.click();
  await expect(latest).toContainText('কোন সময়ের পূর্বাভাস');
  await page.locator('#chat-question').fill('পোকা লেগেছে কী করব?');
  await submit.click();
  await expect(latest).toContainText('নিরাপদ IPM');
  await expect(strip.locator('button')).toHaveCount(0);
  for(const route of ['weather','health','inputs'])await expect(strip.locator(`a[href="#/${route}"]`)).toBeVisible();
});

test('hotline is in IPM step two and health escalation',async({page})=>{
  const submit=await prepare(page,'inputs');
  await page.locator('.input-modes button').last().click();
  await page.locator('#issue').selectOption('waterlogged');
  await submit.click();
  const label='কৃষি কল সেন্টার ১৬১২৩ (কল চার্জ প্রযোজ্য)';
  await expect(page.locator('.ipm-steps li').nth(1).getByRole('link',{name:label})).toHaveAttribute('href','tel:16123');
  await expect(page.locator('.placement')).toHaveCount(0);
  await (await prepare(page,'health')).click();
  await expect(page.locator('.health-escalation').getByRole('link',{name:label})).toHaveAttribute('href','tel:16123');
});

test('library shows real photo counts and zoom follows the current credit, keyboard and backdrop',async({page})=>{
  await page.goto('/#/reference');
  await expect(page.locator('#crop')).toHaveValue('');
  const picks=page.locator('.crop-picks button');
  await expect(picks).toHaveText(['টমেটো · ৮ ছবি','আমন ধান · ৬ ছবি','আলু · ৭ ছবি']);
  await picks.first().click();
  await expect(picks).toHaveCount(0);
  const gallery=page.locator('.disease-gallery').first();
  const photo=library.find(r=>r.crop==='tomato')!.images[1];
  await gallery.getByRole('radio').nth(1).check();
  const open=gallery.locator('.gallery-zoom');
  const dialog=page.getByRole('dialog');
  await open.focus();
  await page.keyboard.press('Enter');
  await expect(dialog).toHaveAccessibleName(photo.caption_bn);
  await expect(dialog).toContainText(photo.author);
  await expect(dialog.locator('img')).toHaveAttribute('src',(await gallery.locator('.gallery-main').getAttribute('src'))!);
  await expect(dialog.locator('a').first()).toHaveAttribute('href',photo.page);
  await expect(dialog.locator('a').last()).toHaveAttribute('href',photo.licence_url);
  await page.keyboard.press('Escape');
  await expect(dialog).toHaveCount(0);
  await expect(open).toBeFocused();
  await gallery.locator('.gallery-main').click();
  await dialog.getByRole('button',{name:'বন্ধ করুন'}).click();
  await expect(dialog).toHaveCount(0);
  await open.click();
  await expect(dialog).toBeVisible();
  await page.mouse.click(2,2);
  await expect(dialog).toHaveCount(0);
});

const placements={
  tomato:{seedling:'শেষ চাষে মাটিতে ও গর্তে',vegetative:'রিং করে',flowering:'রিং করে',harvest:null},
  potato:{seedling:'শেষ চাষে মাটিতে মেশান',vegetative:'সারির পাশে',tuber:'সারির পাশে',harvest:null},
  aman:{seedling:'আর্দ্র মাটিতে সমানভাবে',vegetative:'আর্দ্র মাটিতে সমানভাবে',flowering:null,harvest:null},
};

for(const [crop,stages] of Object.entries(placements))test(`placement diagrams for ${crop} follow each stage at all widths`,async({page})=>{
  await page.goto('/#/inputs');
  await page.locator('#crop').selectOption(crop);
  const figure=page.locator('.placement');
  const diagram=figure.locator('svg[role="img"]');
  for(const [stage,label] of Object.entries(stages)){
    await page.locator('#stage').selectOption(stage);
    await expect(page.locator('.input-result')).toHaveCount(0);
    await page.locator('button.submit').click();
    await expect(page.locator('#guide-title')).toBeVisible();
    if(!label){
      await expect(figure).toHaveCount(0);
      await expect(page.locator('.input-products')).toHaveCount(0);
      continue;
    }
    await expect(diagram).toBeVisible();
    await expect(diagram).toHaveAccessibleName(new RegExp(label));
    await expect(figure.locator('figcaption')).toContainText(label);
    await expect(page.locator('.input-products li').first()).toBeVisible();
    await expect(page.locator('.input-reference table')).toBeHidden();
    if(crop!=='aman'&&stage!=='seedling')await expect(diagram).toContainText('পাতায় ফেলবেন না');
    if(crop==='aman'&&stage==='seedling')await expect(figure).toContainText('টিএসপি ও জিংক সংরক্ষণে একসঙ্গে মেশাবেন না');
    else await expect(figure.locator('.storage-warning')).toHaveCount(0);
    for(const width of [360,768,1280,1920]){
      await page.setViewportSize({width,height:900});
      expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth)).toBe(true);
      expect(await diagram.evaluate(svg=>{
        const bounds=svg.getBoundingClientRect();
        return bounds.width>=260&&bounds.left>=0&&bounds.right<=innerWidth&&
          Array.from(svg.querySelectorAll('text')).every(text=>{
            const box=text.getBoundingClientRect();
            return box.left>=bounds.left&&box.right<=bounds.right&&box.top>=bounds.top&&box.bottom<=bounds.bottom;
          });
      })).toBe(true);
    }
  }
});

const note='এই ব্রাউজারে বাংলা কণ্ঠস্বর না থাকায় পড়ে শোনানো বন্ধ আছে।';
for(const voice of [true,false])for(const feature of ['weather','health','inputs'] as const){
  test(`speech on ${feature} with ${voice?'Bangla':'English only'}`,async({page})=>{
    await page.addInitScript(bangla=>{
      Object.defineProperty(window,'SpeechSynthesisUtterance',{value:class {
        constructor(public text:string){}
      }});
      Object.defineProperty(window,'speechSynthesis',{value:{
        getVoices:()=>[{lang:bangla?'bn-BD':'en-GB'}],
        speak:(u:SpeechSynthesisUtterance)=>{document.documentElement.dataset.read=u.lang+' '+u.text;},
        cancel:()=>{delete document.documentElement.dataset.read;},
      }});
    },voice);
    if(feature==='weather')await page.route(paths.weather,async route=>{
      const response=await route.fetch();
      const data=await response.json();
      data.weather={status:'available',periods:[
        {start:'2026-12-16T18:00:00Z',end:'2026-12-17T00:00:00Z',complete:false,
          precipitation_mm:2,temperature_min_c:15,temperature_max_c:25,humidity_min_pct:40,humidity_max_pct:90},
      ]};
      data.advice[0].text_bn='২–৩ মিমি, ৫–৬ °C ও ৭০–৮০%।';
      await route.fulfill({response,json:data});
    });
    const submit=await prepare(page,feature);
    const response=page.waitForResponse(paths[feature]);
    await submit.click();
    expect((await response).ok()).toBe(true);
    const read=page.getByRole('button',{name:'পরামর্শ শুনুন'});
    const html=page.locator('html');
    if(!voice){
      await expect(page.getByText(note,{exact:true})).toBeVisible();
      await expect(read).toHaveCount(0);
      await page.goto('/#/assistant');
      await expect(page.getByText(note,{exact:true})).toHaveCount(1);
      await expect(page.getByRole('button',{name:'উত্তর শুনুন'})).toHaveCount(0);
      return;
    }
    await read.click();
    await expect(page.getByText(note,{exact:true})).toHaveCount(0);
    const spoken=await html.getAttribute('data-read');
    expect(spoken).toMatch(/^bn-BD /);
    expect(spoken).not.toMatch(/https?:|CC BY|MET Norway|তথ্যসূত্র|বাংলাদেশ সময়|লাইসেন্স|শুনুন|মিমি|°C|%|\d+:\d+|[০-৯]:[০-৯]/);
    if(feature==='weather'){
      expect(spoken).toContain('৬ ঘণ্টার আংশিক পূর্বাভাস');
      expect(spoken).toContain('১৫ থেকে ২৫ ডিগ্রি সেলসিয়াস');
      expect(spoken).toContain('২ থেকে ৩ মিলিমিটার, ৫ থেকে ৬ ডিগ্রি সেলসিয়াস ও ৭০ থেকে ৮০ শতাংশ');
    }else if(feature==='health')expect(spoken).toContain('নিশ্চিত রোগ নির্ণয় নয়');
    else expect(spoken).toContain('পাতায় ফেলবেন না');
    await page.getByRole('button',{name:'থামান'}).click();
    await expect(html).not.toHaveAttribute('data-read',/.+/);
    await read.click();
    if(feature==='weather'){
      await page.locator('.edit-context').click();
      await expect(html).not.toHaveAttribute('data-read',/.+/);
      await read.click();
    }
    if(feature==='health')await page.goto('/#/reference');
    else await page.locator('#stage').selectOption('seedling');
    await expect(html).not.toHaveAttribute('data-read',/.+/);
    if(feature==='inputs'){
      await page.locator('.input-modes button').last().click();
      await page.locator('#issue').selectOption('waterlogged');
      await page.locator('button.submit').click();
      await read.click();
      await expect(html).toHaveAttribute('data-read',/১৬১২৩/);
      await page.locator('.input-modes button').first().click();
      await expect(html).not.toHaveAttribute('data-read',/.+/);
    }
  });
}

test('metadata uses local bundled assets and an absolute social preview',async({page})=>{
  await page.goto('/');
  const manifest=await page.locator('link[rel="manifest"]').getAttribute('href');
  expect(manifest).toMatch(/^\/assets\/manifest-.*\.webmanifest$/);
  const data=await (await page.request.get(manifest!)).json();
  expect(data.short_name).toBe('ফসলসাথী');
  expect(data.start_url).toBe('/');
  expect((await page.request.get(data.icons[0].src)).ok()).toBe(true);
  const preview=await page.locator('meta[property="og:image"]').getAttribute('content');
  expect(preview).toMatch(/^https:\/\/[^/]+\/assets\/.+\.webp$/);
  expect((await page.request.get(new URL(preview!).pathname)).ok()).toBe(true);
});

test('inputs scroll hides submit button, weather aligns with tool column, and return links share arrow icon',async({page})=>{
  await page.emulateMedia({reducedMotion:'reduce'});
  await page.goto('/#/inputs');
  await page.locator('#crop').selectOption('aman');
  await page.locator('#stage').selectOption('flowering');
  await selectDistrict(page,'#district','rajshahi');
  const submit=page.locator('button.submit');
  await submit.click();
  const title=page.locator('#guide-title');
  await expect(title).toBeFocused();
  const headerBottom=(await page.locator('.app-header').boundingBox())!.height;
  await expect.poll(async()=>Math.round((await title.boundingBox())!.y)).toBeGreaterThanOrEqual(Math.round(headerBottom));
  expect((await title.boundingBox())!.y).toBeLessThan(headerBottom+40);
  const submitBox=(await submit.boundingBox())!;
  expect(submitBox.y+submitBox.height).toBeLessThanOrEqual(headerBottom+1);

  await page.goto('/#/weather');
  const weatherH1=(await page.locator('main h1').boundingBox())!;
  const weatherCard=(await page.locator('#care').boundingBox())!;
  expect(Math.abs(weatherH1.x-weatherCard.x)).toBeLessThanOrEqual(2);
  await page.goto('/#/assistant');
  const assistantH1=(await page.locator('main h1').boundingBox())!;
  expect(Math.abs(weatherH1.x-assistantH1.x)).toBeLessThanOrEqual(2);

  for(const route of ['#/assistant','#/health','#/calendar','#/reference','#/inputs']){
    await page.goto('/'+route);
    const back=page.locator('.page-return');
    await expect(back).toHaveText('আবহাওয়া ও যত্ন');
    await expect(back.locator('svg')).toHaveCount(1);
    const icon=(await back.locator('svg').boundingBox())!;
    expect(Math.round(icon.width)).toBe(18);
  }
});
