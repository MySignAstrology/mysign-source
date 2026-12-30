// Coming back to the Oracle: a fresh page, with what was said before behind
// "Show earlier messages". This sitting's messages never fold away.
const { test, expect } = require('@playwright/test');
const { signIn, onboard, go } = require('./helpers');

const msg = (i, minutesAgo, extra = {}) => ({
  id: `m${i}`, role: i % 2 ? 'assistant' : 'user', text: `line ${i}`, tools: [],
  at: new Date(Date.now() - minutesAgo * 60_000).toISOString(), ...extra });

// The real state with this conversation in it.
async function withThread(page, thread) {
  await page.route('**/api/state', async route => {
    const r = await route.fetch(); const j = await r.json();
    await route.fulfill({ response: r, json: { ...j, thread } });
  });
}
const lines = page => page.locator('#thread .msg').filter({ hasText: /line \d/ });
const earlier = page => page.getByRole('button', { name: 'Show earlier messages' });

test('an old conversation opens fresh, and comes back ten at a time', async ({ page }, ti) => {
  await signIn(page, 'fresh');
  await onboard(page);
  await withThread(page, Array.from({ length: 24 }, (_, i) => msg(i, 3000 - i)));
  await page.reload();
  await go(page, 'chat');
  await expect(earlier(page)).toBeVisible();
  await expect(lines(page)).toHaveCount(0);
  await expect(page.locator('#thread .opener')).toBeVisible();
  await expect(page.locator('#todayStart')).toBeVisible();
  await page.waitForTimeout(800);
  await earlier(page).scrollIntoViewIfNeeded();
  await page.screenshot({ path: ti.outputPath('fresh.png') });

  const top = () => page.locator('#thread .opener').evaluate(e => e.getBoundingClientRect().top);
  const before = await top();
  await earlier(page).click();
  await expect(lines(page)).toHaveCount(10);
  await expect(lines(page).first()).toContainText('line 14');
  await expect(lines(page).last()).toContainText('line 23');
  await page.waitForTimeout(300);
  expect(Math.abs(await top() - before)).toBeLessThan(40);
  await page.screenshot({ path: ti.outputPath('earlier.png') });
  await earlier(page).click();
  await earlier(page).click();
  await expect(lines(page)).toHaveCount(24);
  await expect(lines(page).first()).toContainText('line 0');
  await expect(earlier(page)).toHaveCount(0);
});

test('this sitting stays on screen; only what came before it folds', async ({ page }) => {
  await signIn(page, 'fresh-now');
  await onboard(page);
  await withThread(page, [msg(0, 600), msg(1, 599), msg(2, 40), msg(3, 39), msg(4, 12), msg(5, 11)]);
  await page.reload();
  await go(page, 'chat');
  await expect(lines(page)).toHaveCount(4);
  await expect(lines(page).first()).toContainText('line 2');
  await expect(earlier(page)).toBeVisible();
  await expect(page.locator('#thread .opener')).toHaveCount(0);
});

test('a crisis reply from today is never folded away', async ({ page }) => {
  await signIn(page, 'fresh-red');
  await onboard(page);
  await withThread(page, [msg(0, 900), msg(1, 899), msg(2, 300), msg(3, 299, { tier: 'red' })]);
  await page.reload();
  await go(page, 'chat');
  await expect(page.locator('#thread .msg.crisis')).toBeVisible();
  await expect(lines(page)).toHaveCount(2);
});

test('a real message is still there after changing tabs, and Lune opens fresh', async ({ page }) => {
  await signIn(page, 'fresh-real');
  await onboard(page);
  await go(page, 'chat');
  await page.fill('#input', 'How is my week looking?');
  await page.click('#send');
  await expect(page.locator('#thread .msg.bot .report')).toHaveCount(1, { timeout: 15_000 });
  await go(page, 'me');
  await go(page, 'chat');
  await expect(page.locator('#thread .msg.user')).toHaveText('How is my week looking?');
  await expect(earlier(page)).toHaveCount(0);

  await page.route(/\/api\/chats\/(?!lune)[^/]+$/, async route => {
    const r = await route.fetch(); const j = await r.json();
    await route.fulfill({ response: r, json: { ...j, thread: [msg(0, 600), msg(1, 599)] } });
  });
  await page.evaluate(() => openLune());
  await expect(page.locator('#thread .lunehero.opener')).toBeVisible();
  await expect(lines(page)).toHaveCount(0);
  await earlier(page).click();
  await expect(lines(page)).toHaveCount(2);
});
