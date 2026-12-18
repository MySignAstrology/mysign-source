// After every sign-in on the website (Dec 2026): "Want the app?" — the App
// Store, or carry on in the browser. Never in the App Store shell (WRAPPED),
// and not on Android until Google Play is live.
const { test, expect } = require('@playwright/test');
const { newEmail } = require('./helpers');

async function enterCode(page, tag) {
  await page.addInitScript(() => { try { localStorage.setItem('ms_install_seen', '1'); } catch (e) {} });
  await page.goto('/app');
  await page.fill('#fEmail', newEmail(tag));
  await page.click('#authGo');
  await expect(page.locator('#devCode')).toBeVisible();
  const code = (await page.locator('#devCode').innerText()).match(/(\d{6})/)[1];
  await page.fill('#fCode', code);
  await page.click('#authGo');
}

test('after signing in: the App Store, or continue on the web', async ({ page }) => {
  // The store opens in a new tab (noopener). Headless Chromium does not surface
  // an off-site noopener tab, so record the call the tap makes instead.
  await page.addInitScript(() => { window.__opened = []; window.open = (...a) => { window.__opened.push(a); return null; }; });
  await enterCode(page, 'getapp');
  await expect(page.locator('#sheetTitle')).toHaveText('You’re in. Want the app?');
  await expect(page.locator('#sheetOk')).toHaveText('Download on the App Store');
  await expect(page.locator('#sheetCancel')).toHaveText('Continue on the web');
  await page.click('#sheetOk');
  const opened = await page.evaluate(() => window.__opened);
  expect(opened).toHaveLength(1);
  expect(opened[0][0]).toBe('https://apps.apple.com/us/app/my-sign-birth-chart-people/id6838563033?ct=web_signin&mt=8');
  expect(opened[0].slice(1)).toEqual(['_blank', 'noopener']);
  // The web app carries on behind it.
  await expect(page.locator('#vConsent')).toHaveClass(/on/);
});

test('continue on the web goes straight on', async ({ page }) => {
  await enterCode(page, 'getappweb');
  await page.click('#sheetCancel');
  await expect(page.locator('#sheet')).toBeHidden();
  await expect(page.locator('#vConsent')).toHaveClass(/on/);
});

test.describe('on Android', () => {
  test.use({ userAgent: 'Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Mobile Safari/537.36' });
  test('no App Store offer until Google Play is live', async ({ page }) => {
    await enterCode(page, 'getappdroid');
    await expect(page.locator('#vConsent')).toHaveClass(/on/);
    await expect(page.locator('#sheet')).toBeHidden();
  });
});
