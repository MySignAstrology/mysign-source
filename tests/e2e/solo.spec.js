const { test, expect } = require('@playwright/test');
const { go, newEmail, expectNoHorizontalOverflow } = require('./helpers');

/** "Read about someone": them on their own, no score, no pair questions. */
async function account(page) {
  const email = newEmail('solo'), q = page.context().request;
  const code = (await (await q.post('/api/auth/request', { data: { email } })).json()).dev_code;
  await q.post('/api/auth/verify', { data: { email, code } });
  await q.post('/api/consent', { data: { ai: true } });
  const city = (await (await q.get('/api/cities?q=Chicago')).json())[0].id;
  expect((await q.post('/api/onboard', { data: { name: 'Maya', date: '1998-03-14', time: '04:42', city } })).ok()).toBeTruthy();
}

test('read about someone, come back to them, then see the two of you', async ({ page }) => {
  await account(page);
  await page.goto('/app');
  await go(page, 'people');
  await page.locator('#sOpen').click();
  await expect(page.locator('#cRel')).toBeHidden();
  await expect(page.locator('#cKind')).toBeHidden();
  await page.locator('#cName').fill('Theo');
  await page.locator('#cDate').fill('1995-04-11');
  await expect(page.locator('#cGo')).toHaveText('Read about them');
  await page.locator('#cGo').click();
  const solo = page.locator('#vSolo');
  await expect(solo.locator('h2')).toHaveText('Theo');
  await expect(solo).toContainText('Sun in Aries');
  expect(await solo.locator('.item').count()).toBeGreaterThan(3);
  await expect(solo).not.toContainText('/ 100');
  await expect(solo).not.toContainText('Maya');
  await expectNoHorizontalOverflow(page);

  // A reload keeps the page; the same person typed again is not added twice.
  await page.reload();
  await expect(solo.locator('h2')).toHaveText('Theo');
  await page.locator('#soBack').click();
  await expect(page.locator('#pBody .conn')).toHaveCount(1);
  await page.locator('#sOpen').click();
  await page.locator('#cName').fill('theo');
  await page.locator('#cDate').fill('1995-04-11');
  await page.locator('#cGo').click();
  await expect(solo.locator('h2')).toHaveText('Theo');

  await page.locator('#soUs').click();
  const card = page.locator('#pBody .conn');
  await expect(card).toHaveCount(1);
  await expect(card.locator('.deep .score')).toBeVisible();
  await card.locator('[data-solo]').click();
  await expect(solo.locator('h2')).toHaveText('Theo');

  // "Who are we checking?" still asks about the two of them.
  await page.goBack();
  await page.locator('#cOpen').click();
  await expect(page.locator('#cRel')).toBeVisible();
  await expect(page.locator('#cGo')).toHaveText('Check us');
});
