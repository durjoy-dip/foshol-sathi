import { chromium } from '../../apps/web/node_modules/playwright/index.mjs';
const browser=await chromium.launch({channel:'chrome',headless:true});
try { const page=await browser.newPage({viewport:{width:1440,height:1000}}); await page.goto('https://innovation.brac.net/fif/innovationchallenge/',{waitUntil:'networkidle',timeout:60000}); await page.screenshot({path:'reports/phase91d/brac-reference.png',fullPage:true}); } finally { await browser.close(); }
