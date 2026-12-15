import {expect, test, type Page} from '@playwright/test';
import {selectDistrict} from './district-helper';

async function assistant(page:Page) {
  await page.goto('/#/assistant');
  await page.locator('#chat-crop').selectOption('tomato');
  await selectDistrict(page,'#chat-district','dhaka');
}

test('voice drafts are editable, never sent automatically, and read-aloud stops',async({page},info)=>{
  const errors:string[]=[];
  page.on('pageerror',e=>errors.push(e.message));
  await page.emulateMedia({reducedMotion:'reduce'});
  await page.addInitScript(()=>{
    class Recognition {
      lang=''; interimResults=false; continuous=true;
      onresult?: (event:unknown)=>void;
      onend?: ()=>void;
      start(){
        document.documentElement.dataset.config=JSON.stringify([this.lang,this.interimResults,this.continuous]);
        window.addEventListener('transcript',e=>this.onresult?.({
          results:[[{transcript:(e as CustomEvent).detail}]]
        }));
      }
      stop(){this.onend?.();}
      abort(){document.documentElement.dataset.aborted='yes';}
    }
    Object.defineProperty(window,'SpeechRecognition',{value:undefined});
    Object.defineProperty(window,'webkitSpeechRecognition',{value:Recognition});
    Object.defineProperty(window,'SpeechSynthesisUtterance',{value:class {
      constructor(public text:string){}
    }});
    Object.defineProperty(window,'speechSynthesis',{value:{
      getVoices:()=>[{lang:'en-US'},{lang:'bn-IN'},{lang:'bn-BD'}],
      speak:(message:SpeechSynthesisUtterance)=>{
        document.documentElement.dataset.read=message.lang+' '+message.text;
      },
      cancel:()=>{document.documentElement.dataset.cancel='yes';},
    }});
  });
  let posts=0;
  page.on('request',r=>{if(r.url().endsWith('/api/v1/assistant'))posts++;});
  await page.route('**/api/v1/assistant',async route=>{
    const response=await route.fetch();
    const body=await response.json();
    expect(body.topic).toBe('rain');
    expect(body.context.forecast_period).toBe('tomorrow');
    const first={
      start:'2026-12-15T18:00:00Z',end:'2026-12-16T18:00:00Z',complete:true,
      precipitation_mm:0,temperature_min_c:11.6,temperature_max_c:22,
      humidity_min_pct:61,humidity_max_pct:90,
    };
    await route.fulfill({response,json:{
      ...body,weather:{status:'available',retrieved_at:'2026-12-15T05:00:00Z',
        updated_at:'2026-12-15T04:00:00Z',periods:[first,{...first,precipitation_mm:99}]},
      advice:[{...body.advice[0],title_bn:'মাঠ যাচাই',text_bn:'২-৩ মিমি, ৫–৬ °C ও ৭০—৮০%।',
        applicability_bn:'কেন এই পরামর্শ: পরীক্ষার তথ্য',source_ids:['source']}],
      sources:[{id:'source',title:'https://api.met.no/',url:'https://api.met.no/'}],
      clarification_bn:'মাটি কি ভেজা?',
    }});
  });
  await assistant(page);
  const draft=page.locator('#chat-question');
  const mic=page.getByRole('button',{name:'কণ্ঠে প্রশ্ন করুন'});
  const send=page.getByRole('button',{name:'প্রশ্ন পাঠান'});
  const say=(text:string)=>page.evaluate(value=>window.dispatchEvent(
    new CustomEvent('transcript',{detail:value})),text);
  await draft.fill('ভাই,');
  expect((await mic.boundingBox())!.height).toBeGreaterThanOrEqual(48);
  await mic.click();
  await expect(page.locator('html')).toHaveAttribute('data-config','["bn-BD",true,false]');
  const stop=page.getByRole('button',{name:'শোনা বন্ধ করুন'});
  await expect(stop).toHaveAttribute('aria-pressed','true');
  await say('আগামীকাল');
  await say('আগামীকাল বৃষ্টি হবে');
  await expect(draft).toHaveValue('ভাই, আগামীকাল বৃষ্টি হবে');
  await expect(send).toBeDisabled();
  await page.locator('.chat-compose').screenshot({path:info.outputPath('voice.png')});
  await stop.click();
  await expect(mic).toHaveAttribute('aria-pressed','false');
  expect(posts).toBe(0);
  await draft.fill('ভাই, আগামীকাল বৃষ্টি হলে কি করবো');
  await send.click();
  await expect(page.locator('.chat-answer')).toContainText('পূর্বাভাস');
  await expect(page.locator('.assistant-weather .forecast-chart')).toHaveCount(0);
  expect(posts).toBe(1);
  await page.getByRole('button',{name:'উত্তর শুনুন'}).click();
  await expect(page.locator('html')).toHaveAttribute('data-read',/^bn-BD .*পূর্বাভাস/s);
  const read=await page.locator('html').getAttribute('data-read');
  expect(read).toContain('ঢাকা জেলায় বৃষ্টিপাত ০ মিলিমিটার, তাপমাত্রা ১১.৬ থেকে ২২ ডিগ্রি সেলসিয়াস, আর্দ্রতা ৬১ থেকে ৯০ শতাংশ।');
  expect(read).toContain('মাঠ যাচাই। ২ থেকে ৩ মিলিমিটার, ৫ থেকে ৬ ডিগ্রি সেলসিয়াস ও ৭০ থেকে ৮০ শতাংশ। মাটি কি ভেজা?');
  expect(read).not.toMatch(/–|—|মাইনাস|°C|%|মিমি|৯৯|https?:|CC BY|MET Norway|স্থানীয় আবহাওয়া|কেন এই পরামর্শ|বাংলাদেশ সময়|[0-9০-৯]:[0-9০-৯]/);
  await page.getByRole('button',{name:'থামান',exact:true}).click();
  await expect(page.locator('html')).toHaveAttribute('data-cancel','yes');
  await mic.click();
  await page.locator('#chat-crop').selectOption('aman');
  await say('অন্য ফসলের কথা');
  await expect(draft).toHaveValue('');
  await expect(page.locator('html')).toHaveAttribute('data-aborted','yes');
  expect(errors).toEqual([]);
});

test('read-aloud skips unknown measures and waits for a Bangla voice',async({page})=>{
  await page.addInitScript(()=>{
    let voices=[{lang:'en-US'}];
    const speech=new EventTarget();
    Object.defineProperty(window,'SpeechSynthesisUtterance',{value:class {
      constructor(public text:string){}
    }});
    Object.defineProperty(window,'speechSynthesis',{value:Object.assign(speech,{
      getVoices:()=>voices,
      speak:(u:SpeechSynthesisUtterance)=>{document.documentElement.dataset.read=u.lang+' '+u.text;},
      cancel:()=>{},
    })});
    window.addEventListener('load-bangla',()=>{
      voices=[...voices,{lang:'bn-IN-local'}];
      speech.dispatchEvent(new Event('voiceschanged'));
    });
  });
  await assistant(page);
  await page.route('**/api/v1/assistant',route=>route.fulfill({json:{
    topic:'temperature',answer_bn:'পূর্বাভাস দেখুন।',advice:[],sources:[],ai:{message_bn:'পরীক্ষা'},
    weather:{status:'available',periods:[{
      start:'2026-12-15T18:00:00Z',end:'2026-12-16T00:00:00Z',complete:false,
      precipitation_mm:null,temperature_min_c:null,temperature_max_c:22,
      humidity_min_pct:null,humidity_max_pct:null,
    }]},
  }}));
  await page.locator('#chat-question').fill('তাপমাত্রা কেমন হবে?');
  await page.getByRole('button',{name:'প্রশ্ন পাঠান'}).click();
  await expect(page.locator('.chat-answer')).toBeVisible();
  const read=page.getByRole('button',{name:'উত্তর শুনুন'});
  await expect(read).toHaveCount(0);
  await page.evaluate(()=>window.dispatchEvent(new Event('load-bangla')));
  await read.click();
  await expect(page.locator('html')).toHaveAttribute('data-read',
    'bn-IN-local পূর্বাভাস দেখুন। ঢাকা জেলায় আংশিক পূর্বাভাসে সর্বোচ্চ তাপমাত্রা ২২ ডিগ্রি সেলসিয়াস।');
});

for(const denied of [true,false])test(denied?'microphone permission denied':'speech APIs absent',async({page})=>{
  const errors:string[]=[];
  page.on('pageerror',e=>errors.push(e.message));
  await page.addInitScript(deny=>{
    class Refused {
      onerror?: (event:unknown)=>void;
      start(){this.onerror?.({error:'not-allowed'});}
    }
    Object.defineProperty(window,'SpeechRecognition',{value:deny?Refused:undefined});
    Object.defineProperty(window,'webkitSpeechRecognition',{value:undefined});
    Object.defineProperty(window,'speechSynthesis',{value:undefined});
  },denied);
  await assistant(page);
  const draft=page.locator('#chat-question');
  await draft.fill('টমেটো কখন তুলব?');
  const mic=page.getByRole('button',{name:'কণ্ঠে প্রশ্ন করুন'});
  if(denied){
    await mic.click();
    await expect(page.locator('.speech-status')).toContainText('অনুমতি');
    await expect(draft).toHaveValue('টমেটো কখন তুলব?');
  }else await expect(mic).toHaveCount(0);
  await page.getByRole('button',{name:'প্রশ্ন পাঠান'}).click();
  await expect(page.locator('.chat-action').first()).toBeVisible();
  await expect(page.getByRole('button',{name:'উত্তর শুনুন'})).toHaveCount(0);
  expect(errors).toEqual([]);
});

test('Aman spot context is optional, deduplicated and retained on Retry',async({page},info)=>{
  await page.goto('/#/health');
  const crop=page.locator('#crop');
  await crop.selectOption('aman');
  await page.getByLabel('পাতায় বাদামি দাগ',{exact:true}).check();
  const groups=page.locator('.triage-questions fieldset');
  await expect(groups).toHaveCount(3);
  const spread=page.getByRole('button',{name:'একাধিক পাতায় বা অনেক গাছে'});
  await spread.click();
  await page.getByLabel('পাতা হলুদ বা শুকাচ্ছে',{exact:true}).check();
  await expect(groups).toHaveCount(3);
  await expect(spread).toHaveAttribute('aria-pressed','false');
  await spread.focus();
  await page.keyboard.press('Space');
  await page.getByRole('button',{name:'ভেজা বা স্যাঁতসেঁতে মাটি'}).click();
  await page.getByRole('button',{name:'গত ২ দিনের মধ্যে সেচ দেওয়া হয়েছে'}).click();
  await page.locator('.triage-questions').screenshot({path:info.outputPath('triage.png')});
  const bodies:unknown[]=[];
  await page.route('**/api/v1/crop-health',async route=>{
    bodies.push(route.request().postDataJSON());
    if(bodies.length===1)await route.abort();
    else await route.continue();
  });
  await page.getByRole('button',{name:'সতর্কতা দেখুন'}).click();
  await page.getByRole('button',{name:'আবার চেষ্টা করুন'}).click();
  await expect(page.locator('.triage-result')).toHaveAttribute('data-level','escalate');
  await expect(page.locator('.triage-result')).toContainText('কৃষি কর্মকর্তার');
  await expect(page.locator('.health-disclosure')).toContainText('নিশ্চিত রোগ নির্ণয় নয়');
  await expect(page.locator('.health-guidance')).toHaveCount(2);
  expect(bodies).toEqual(Array(2).fill({crop:'aman',growth_stage:'unknown',symptoms:['spots','yellowing'],
    context_answers:{spread:'widespread',soil:'wet',irrigation:'recent'}}));
  await page.locator('.triage-result').screenshot({path:info.outputPath('result.png')});
  await spread.click();
  await expect(page.locator('.health-results')).toHaveCount(0);
  await crop.selectOption('potato');
  await expect(groups).toHaveCount(0);
  await page.getByLabel('পাতায় দাগ',{exact:true}).check();
  await expect(groups).toHaveCount(3);
  await expect(page.locator('.triage-choices [aria-pressed=true]')).toHaveCount(0);
});

test('chart distinguishes zero, unknown, constant temperatures and a partial window',async({page},info)=>{
  await page.goto('/#/weather');
  let dry=false;
  await page.route('**/api/v1/analyze',async route=>{
    const response=await route.fetch();
    const body=await response.json();
    const periods=(dry?[0,0,0]:[0,12,null]).map((precipitation_mm,i)=>({
      precipitation_mm,temperature_min_c:24,temperature_max_c:24,complete:i<2,
      start:new Date(Date.UTC(2026,11,14+i)).toISOString(),
      end:new Date(Date.UTC(2026,11,14+i,i===2?6:24)).toISOString(),
    }));
    await route.fulfill({response,json:{...body,weather:{status:'available',periods}}});
  });
  await page.locator('#crop').selectOption('aman');
  await selectDistrict(page,'#district','dhaka');
  await page.getByRole('button',{name:'আবহাওয়া ও কৃষি পরামর্শ দেখুন'}).click();
  const chart=page.locator('.forecast-chart');
  await expect(chart.getByRole('img')).toHaveAttribute('aria-label',/০ মিমি.*১২ মিমি.*আংশিক ৬ ঘণ্টা.*অজানা/);
  await expect(chart.locator('[data-coverage=partial]')).toHaveCount(1);
  await expect(chart.locator('circle')).toHaveCount(6);
  await expect(chart.locator('g rect')).toHaveCount(2);
  await expect(chart.locator('g text').filter({hasText:/^০ মিমি$/})).toHaveCount(1);
  await expect(chart).not.toContainText('বৃষ্টির পূর্বাভাস নেই');
  expect(await chart.innerHTML()).not.toMatch(/NaN|Infinity/);
  for(const width of [360,768,1440]){
    await page.setViewportSize({width,height:900});
    expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth)).toBe(true);
    await chart.screenshot({path:info.outputPath('chart-'+width+'.png')});
  }
  dry=true;
  await page.getByRole('button',{name:'আবহাওয়া ও কৃষি পরামর্শ দেখুন'}).click();
  await expect(chart).toContainText('বৃষ্টির পূর্বাভাস নেই (০ মিমি)');
  await expect(chart.locator('g text').filter({hasText:/^০ মিমি$/})).toHaveCount(3);
  await expect(chart.locator('g text').filter({hasText:/^০$/})).toHaveCount(0);
  expect(await chart.innerHTML()).not.toMatch(/NaN|Infinity/);
});
