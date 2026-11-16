import type {Page} from '@playwright/test';
export async function selectDistrict(page:Page,selector:string,id:string){
 const input=page.locator(selector);await input.fill(id);await page.getByRole('option').filter({has:page.locator('span',{hasText:new RegExp('^'+id+'$')})}).click();
}
