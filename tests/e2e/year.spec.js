const { test, expect } = require('@playwright/test');
const { go, signIn, onboard } = require('./helpers');

/**
 * "Your 2027" as a stranger meets it: one birthday, three dates, a story card
 * to post, and nothing about her in the address bar.
 */
test('a birthday gives three dates and a story card', async ({ page }) => {
  await page.goto('/2027');
  await page.fill('#yDate', '1994-12-01');
  await page.click('#yGo');
  await expect(page.locator('#res')).toBeVisible();
  await expect(page.locator('#rSign')).toHaveText('Sagittarius Sun');
  await expect(page.locator('#rMo li')).toHaveCount(3);
  expect(page.url()).not.toContain('1994');
  const download = page.waitForEvent('download');
  await page.click('#rPost');
  expect((await download).suggestedFilename()).toBe('my-2027.png');
});

test('an empty or young birthday is refused in words', async ({ page }) => {
  await page.goto('/2027');
  await page.click('#yGo');
  await expect(page.locator('#yErr')).toHaveText('Add your birthday first.');
  await page.fill('#yDate', '2015-06-01');
  await page.click('#yGo');
  await expect(page.locator('#yErr')).toContainText('18 and over');
});

test('Today offers Your 2027 around New Year, and not in spring', async ({ page }) => {
  await signIn(page, 'year-link');
  await onboard(page);
  for (const [day, shown] of [['2026-12-14', false], ['2026-12-28', true], ['2027-01-31', true], ['2027-02-01', false]]) {
    await page.clock.setFixedTime(new Date(`${day}T12:00:00`));
    await go(page, 'today');
    await expect(page.locator('#year2027')).toBeVisible({ visible: shown });
    if (shown) await expect(page.locator('#year2027 a')).toHaveAttribute('href', '/2027');
  }
});

test('the shop drops the holidays after Christmas Day', async ({ page }) => {
  for (const [day, eyebrow, banner] of [
    ['2026-12-01', 'The holiday gift edit', /Order by Dec 12/],
    ['2026-12-25', 'The holiday gift edit', /Ordering now/],
    ['2026-12-26', 'The Capricorn season gift edit', /Capricorn season/],
    ['2027-01-02', 'The Capricorn season gift edit', /Capricorn season/]]) {
    await page.clock.setFixedTime(new Date(`${day}T12:00:00`));
    await page.goto('/shop');
    await expect(page.locator('#seasonEyebrow')).toHaveText(eyebrow);
    await expect(page.locator('#announce')).toHaveText(banner);
  }
});
