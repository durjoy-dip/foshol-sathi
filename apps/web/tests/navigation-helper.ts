import type {Page} from '@playwright/test';
export async function openNavigation(page:Page){const button=page.getByRole('button',{name:'মেনু খুলুন',exact:true});if(await button.isVisible())await button.click();}
