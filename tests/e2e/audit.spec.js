// Fixes from the November 2026 audit, for issues already on main.
const { test, expect } = require('@playwright/test');
const { go, signIn, onboard } = require('./helpers');

test('tapping Today mid-reply keeps her message and the reply', async ({ page }) => {
  await signIn(page, 'audit-midreply');
  await onboard(page);
  await go(page, 'chat');
  await page.route('**/api/message', async route => {
    await new Promise(r => setTimeout(r, 2500));
    await route.continue();
  });
  await page.fill('#input', 'should i answer him');
  await page.click('#send');
  await go(page, 'chat');                        // used to wipe the thread
  await expect(page.locator('.msg.user').last()).toContainText('should i answer him');
  await expect(page.locator('.msg.bot').last()).not.toBeEmpty({ timeout: 20_000 });
  await expect(page.locator('.msg.bot').last()).not.toContainText('Tap a number', { timeout: 1000 });
});

test('the mood dial is one Tab stop and arrow keys choose', async ({ page }) => {
  await signIn(page, 'audit-radio');
  await onboard(page);
  await go(page, 'chat');
  const first = page.locator('#moods button[data-m="1"]');
  await expect(first).toHaveAttribute('tabindex', '0');
  await expect(page.locator('#moods button[data-m="2"]')).toHaveAttribute('tabindex', '-1');
  await first.focus();
  await page.keyboard.press('ArrowRight');
  await expect(page.locator('#moods button[data-m="2"]')).toBeFocused();
  await expect(page.locator('#moods button[data-m="2"]')).toHaveAttribute('aria-checked', 'true');
  await expect(page.locator('#ciGo')).toBeEnabled();
  await page.keyboard.press('ArrowLeft');
  await page.keyboard.press('ArrowLeft');                 // wraps to 10
  await expect(page.locator('#moods button[data-m="10"]')).toHaveAttribute('aria-checked', 'true');
});

test('the add-to-Home-Screen offer waits for a check-in, not the first load', async ({ page, isMobile }) => {
  test.skip(!isMobile, 'phones only');
  await signIn(page, 'audit-install', { installOffer: true });
  await onboard(page);
  await go(page, 'chat');
  await page.reload();
  await expect(page.locator('#greet')).not.toBeEmpty({ timeout: 15_000 });
  await expect(page.locator('#sheet')).toBeHidden();
  await go(page, 'chat');
  await page.click('#moods button[data-m="6"]');
  await page.click('#ciGo');
  await expect(page.locator('#sheetTitle')).toContainText('morning note');
});

// ---------------------------------------------------- second audit, Nov 2026

test('the landing page never scrolls sideways at 320px', async ({ page }) => {
  await page.setViewportSize({ width: 320, height: 640 });
  await page.goto('/');
  const wide = () => page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
  expect(await wide()).toBeLessThanOrEqual(1);
});

test('sign out says so when the network fails, and works once it is back', async ({ page }) => {
  await signIn(page, 'audit2-signout');
  await onboard(page);
  await go(page, 'settings');
  await page.route('**/api/auth/signout', route => route.abort());
  await page.click('#signOut');
  await expect(page.locator('#toast')).toContainText('sign you out');
  await page.unroute('**/api/auth/signout');
  await page.click('#signOut');
  await expect(page.locator('#vAuth')).toHaveClass(/on/, { timeout: 10_000 });
});

test('the period tag only appears once she turns cycle tracking on', async ({ page }) => {
  await signIn(page, 'audit2-cycle');
  await onboard(page);
  await go(page, 'chat');
  await page.click('#moods button[data-m="5"]');
  await expect(page.locator('#ciTagList button[data-t="period"]')).toHaveCount(0);
  await go(page, 'settings');
  await page.click('#cycleBtn');
  await expect(page.locator('#cycleBtn')).toHaveAttribute('aria-checked', 'true');
  await go(page, 'chat');
  await page.click('#moods button[data-m="5"]');
  await expect(page.locator('#ciTagList button[data-t="period"]')).toHaveCount(1);
});

test('the line reaction does not come back while it is being sent', async ({ page }) => {
  await signIn(page, 'audit2-react');
  await onboard(page);
  await go(page, 'chat');
  await page.route('**/api/message', async route => { await new Promise(r => setTimeout(r, 2000)); await route.continue(); });
  await page.locator('#oneline .lnreact button[data-r="sort"]').click();
  await page.evaluate(() => renderToday());                 // a redraw mid-flight
  await expect(page.locator('#oneline .lnreact')).toHaveCount(0);
  await expect(page.locator('.msg.bot').last()).not.toBeEmpty({ timeout: 20_000 });
});
