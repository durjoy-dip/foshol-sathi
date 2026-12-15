import {test,expect} from '@playwright/test';
import {openNavigation} from './navigation-helper';

test('direct Live Docs shows real metadata and only posts the fixed example on request',async({page},info)=>{
  const errors:string[]=[];
  const requests:unknown[]=[];
  page.on('pageerror',e=>errors.push(e.message));
  page.on('request',request=>{
    if(new URL(request.url()).pathname==='/mcp')requests.push(request.postDataJSON());
  });
  await page.goto('/docs');
  await expect(page).toHaveTitle('Live Docs | Foshol Sathi');
  await expect(page.locator('.docs-status strong')).toHaveText('Ready');
  await expect(page.locator('.docs-tools article')).toHaveCount(6);
  const metadata=await (await page.request.get('/api/v1/system-summary')).json();
  await expect(page.locator('.docs-lock')).toContainText(metadata.model_revision);
  await expect(page.locator('.docs-lock')).toContainText(metadata.knowledge_version);
  for(const name of Object.keys(metadata.mcp_tools))await expect(page.locator('.docs-tools')).toContainText(name);
  for(const uri of Object.keys(metadata.mcp_resources))await expect(page.locator('.portal')).toContainText(uri);
  await expect(page.locator('.docs-evidence')).toContainText('10/48');
  await expect(page.locator('.docs-evidence')).toContainText('16.67%');
  await expect(page.getByRole('link',{name:'Swagger UI'})).toHaveAttribute('href','/api/docs');
  await expect(page.locator('.docs-status')).toContainText('disabled');
  await page.getByRole('button',{name:'Refresh status'}).click();
  const check=page.getByRole('button',{name:'Run Aman MCP check'});
  await expect(check).toBeEnabled();
  await page.locator('.docs-commands summary').click();
  await expect(page.locator('.docs-commands')).toContainText(new URL(page.url()).origin+'/mcp');
  await expect(page.locator('.docs-commands')).toContainText('python -m services.mcp.server');
  await page.getByRole('button',{name:'Copy Call Aman triage'}).click();
  await expect(page.getByRole('button',{name:'Copy Call Aman triage'})).toHaveText(/Copied|Copy manually/);
  expect(requests).toEqual([]);
  await check.click();
  const reply=page.locator('.docs-response');
  await expect(reply).toContainText('Verified response · escalate');
  await expect(reply).toContainText('diagnosis = null');
  await reply.locator('summary').click();
  await expect(reply.locator('pre')).toContainText('rice-brown-rrdi');
  expect(requests).toEqual([{jsonrpc:'2.0',id:3,method:'tools/call',params:{
    name:'triage_crop_health',arguments:{crop:'aman',growth_stage:'vegetative',symptoms:['spots'],
      context_answers:{spread:'widespread',soil:'wet',irrigation:'recent'}},
  }}]);
  for(const width of [360,768,1280,1920]){
    await page.setViewportSize({width,height:920});
    await page.evaluate(()=>window.scrollTo(0,0));
    expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth)).toBe(true);
    if(width===360||width===1280)await page.screenshot({path:info.outputPath('docs-'+width+'.png')});
  }
  await page.locator('.docs-check').screenshot({path:info.outputPath('check.png')});
  expect(errors).toEqual([]);
});

test('docs footer, direct path and hash routes preserve the farmer navigation',async({page})=>{
  await page.goto('/');
  await page.getByRole('link',{name:/Live Docs/}).click();
  await expect(page).toHaveURL(/\/#\/docs$/);
  await expect(page.locator('main h1')).toHaveText('Foshol Sathi');
  await expect(page.locator('#main-content')).toBeFocused();
  await page.getByRole('link',{name:'Open crop care'}).click();
  await expect(page.locator('#district')).toBeVisible();
  await page.goto('/docs');
  await openNavigation(page);
  await page.getByRole('navigation').getByRole('link',{name:'ফসলের স্বাস্থ্য',exact:true}).click();
  await expect(page.locator('#crop')).toBeVisible();
  await page.goBack();
  await expect(page.locator('.docs-tools article')).toHaveCount(6);
  await page.locator('.brand').click();
  await expect(page.locator('#home-title')).toBeVisible();
});

test('readiness and summary errors remain visible, with recovery and rate-limit feedback',async({page})=>{
  let requests=0;
  await page.route('**/readyz',r=>r.fulfill({status:503,json:{}}),{times:1});
  await page.route('**/api/v1/system-summary',r=>r.abort(),{times:1});
  await page.route('**/mcp',r=>{
    requests++;
    return r.fulfill({status:requests===1?429:200,json:{result:{isError:true}}});
  });
  await page.goto('/docs');
  await expect(page.locator('.docs-status strong')).toHaveText('Unavailable');
  await expect(page.getByRole('alert')).toContainText('System summary unavailable');
  await expect(page.locator('.docs-check')).toHaveCount(0);
  await expect(page.locator('.docs-evidence')).toBeVisible();
  await page.getByRole('button',{name:'Refresh status'}).click();
  await expect(page.locator('.docs-status strong')).toHaveText('Ready');
  expect(requests).toBe(0);
  const check=page.getByRole('button',{name:'Run Aman MCP check'});
  await check.click();
  await expect(page.locator('.docs-response')).toContainText('limit reached');
  await check.click();
  await expect(page.locator('.docs-response')).toContainText('could not verify');
  expect(requests).toBe(2);
});
