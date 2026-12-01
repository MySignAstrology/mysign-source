const { test, expect } = require('@playwright/test');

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
