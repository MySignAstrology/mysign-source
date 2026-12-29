const { test, expect } = require('@playwright/test');
const { go, newEmail, expectNoHorizontalOverflow } = require('./helpers');

/** No birth time, and the Moon changed sign that day: the page says both signs,
 *  claims neither, and never opens the long read about one of them. */
test('a Moon the birthday cannot settle is shown as either sign', async ({ page }) => {
  const q = page.context().request, email = newEmail('unsure');
  const code = (await (await q.post('/api/auth/request', { data: { email } })).json()).dev_code;
  await q.post('/api/auth/verify', { data: { email, code } });
  await q.post('/api/consent', { data: { ai: true } });
  const city = (await (await q.get('/api/cities?q=New York')).json())[0].id;
  expect((await q.post('/api/onboard', { data: { name: 'Ana', date: '1993-03-15', city } })).ok()).toBeTruthy();

  await page.goto('/app');
  await go(page, 'chart');
  const moon = page.locator('#rdBig3 .b3').nth(1), both = 'Sagittarius or Capricorn';
  await expect(moon).toContainText(both);
  await expect(moon).toContainText('not certain');
  await expect(moon.locator('[data-addtime]')).toBeVisible();
  await expect(moon).not.toHaveAttribute('data-place');
  await expect(page.locator('#rdWheel figcaption')).toContainText('The Moon changed sign that day');
  await expect(page.locator('#vReading')).not.toContainText(/Moon in (Sagittarius|Capricorn)(?! or)|(Sagittarius|Capricorn) Moon/);
  await expectNoHorizontalOverflow(page);
  if (process.env.SHOTS) {
    await moon.screenshot({ path: `${process.env.SHOTS}/moon-${test.info().project.name}.png` });
    await page.locator('#rdWheel').screenshot({ path: `${process.env.SHOTS}/wheel-${test.info().project.name}.png` });
  }

  await page.click('#rdChapGo');
  await page.click('#chNav [data-k="Moon"]');
  const chap = page.locator('#chBody');
  await expect(chap.locator('h2')).toHaveText(`Moon in ${both}.`);
  await expect(chap).toContainText('It changed sign the day you were born');
  await expect(chap.locator('[data-place]')).toHaveCount(0);
  await expectNoHorizontalOverflow(page);
  if (process.env.SHOTS) await page.screenshot({ path: `${process.env.SHOTS}/chapter-${test.info().project.name}.png` });
});
