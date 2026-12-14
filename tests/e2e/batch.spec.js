// @ts-check
// A screen's reads go as one request (/api/batch), so one warm server answers
// them instead of each waking its own (api.prefetch in app/static/index.html).
const { test, expect } = require('@playwright/test');
const { signIn, onboard } = require('./helpers');

test.beforeEach(({}, ti) => test.skip(ti.project.name !== 'mobile', 'one walk is enough'));

test('opening Today asks for its reads in one request, and draws them', async ({ page }) => {
  await signIn(page, 'batch');
  await onboard(page);
  await page.click('#tabMe');
  await expect(page.locator('#vMe')).toHaveClass(/on/);
  await page.waitForTimeout(2000);          // let the front page's own reads settle
  const seen = [];
  page.on('request', r => { const u = new URL(r.url()); if (u.pathname.startsWith('/api/')) seen.push(u.pathname + u.search); });
  await page.click('#mePath [data-go="today"]');
  await expect(page.locator('#vToday')).toHaveClass(/on/);
  await expect(page.locator('#today')).not.toBeEmpty();
  const batches = seen.filter(u => u.startsWith('/api/batch'));
  expect(batches).toHaveLength(1);
  expect(batches[0]).toContain('u=%2Fapi%2Ftoday');
  expect(seen.filter(u => /^\/api\/(today|people\/today|memory\/today|sky\/events)$/.test(u))).toEqual([]);
});

test('when the batch fails, each read is asked for on its own', async ({ page }) => {
  await page.route('**/api/batch*', r => r.fulfill({ status: 404, body: '{"detail":"Not Found"}' }));
  await signIn(page, 'batch-old');
  await onboard(page);
  await page.click('#tabMe');
  await page.waitForTimeout(1000);
  await page.click('#mePath [data-go="today"]');
  await expect(page.locator('#today')).not.toBeEmpty();
});
