// @ts-check
// The iPhone app suggests its Home Screen widget once, from her second day on
// (widgetNudge in app/static/index.html). Never on the first day, never twice,
// never in a browser.
const { test, expect } = require('@playwright/test');
const { signIn, onboard } = require('./helpers');

test.beforeEach(({}, ti) => test.skip(ti.project.name !== 'mobile', 'one walk is enough'));

/** Inside the iPhone app (the shell, imitated), first opened on `firstDay`. */
async function app(page, firstDay) {
  await page.addInitScript(d => {
    window.Capacitor = { isNativePlatform: () => true };
    try { if (d && !localStorage.getItem('ms_first_day')) localStorage.setItem('ms_first_day', d); } catch (e) {}
  }, firstDay);
}

test('from the second day, once: the widget, and how to add it', async ({ page }) => {
  await app(page, '2026-01-01');
  await signIn(page, 'widget-offer');
  await onboard(page);
  await page.reload();
  await expect(page.locator('#sheetTitle')).toHaveText('Put your day on your Home Screen');
  await page.click('#sheetOk');
  await expect(page.locator('#sheetTitle')).toHaveText('Add the widget');
  await expect(page.locator('#sheetBody')).toContainText('Search for My Sign');
  await page.click('#sheetOk');
  await expect(page.locator('#sheet')).toBeHidden();
  await page.reload();
  await expect(page.locator('#tabbar')).toBeVisible();
  await page.waitForTimeout(800);
  await expect(page.locator('#sheet')).toBeHidden();             // never twice
});

test('not on the first day it is opened', async ({ page }) => {
  await app(page, null);
  await signIn(page, 'widget-day1');
  await onboard(page);
  await page.reload();
  await expect(page.locator('#tabbar')).toBeVisible();
  await page.waitForTimeout(800);
  await expect(page.locator('#sheet')).toBeHidden();
  expect(await page.evaluate(() => localStorage.getItem('ms_first_day'))).toBe(
    await page.evaluate(() => new Date().toLocaleDateString('en-CA')));
});

test('not in a browser', async ({ page }) => {
  await page.addInitScript(() => { try { localStorage.setItem('ms_first_day', '2026-01-01'); } catch (e) {} });
  await signIn(page, 'widget-web');
  await onboard(page);
  await page.reload();
  await expect(page.locator('#tabbar')).toBeVisible();
  await page.waitForTimeout(800);
  await expect(page.locator('#sheet')).toBeHidden();
});
