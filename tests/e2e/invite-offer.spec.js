// @ts-check
// Right after she adds someone, the app asks once: "Send <name> your score?"
// (offerSend in app/static/index.html). Send shares the same link as the
// "Send to" button on their card; "Not now" twice and it stops asking.
const { test, expect } = require('@playwright/test');
const { go, signIn, onboard } = require('./helpers');

test.beforeEach(({}, ti) => test.skip(ti.project.name !== 'mobile', 'one walk is enough'));

async function toPeople(page, tag) {
  // The phone's share sheet, imitated: what was handed to it is kept.
  await page.addInitScript(() => {
    /** @type {any} */ (navigator).share = async d => { /** @type {any} */ (window).__shared = d; };
  });
  await signIn(page, tag, { sendOffer: true });
  await onboard(page);
  await go(page, 'people');
  await expect(page.locator('#vPeople')).toHaveClass(/on/);
}

async function add(page, name, date = '1997-06-02') {
  await page.click('#cOpen');
  await page.fill('#cName', name);
  await page.fill('#cDate', date);
  await page.fill('#cCity', 'chicago, il');
  await page.locator('#cAc button').first().click();
  await page.click('#cGo');
  await expect(page.locator('.conn').filter({ hasText: name })).toBeVisible({ timeout: 20000 });
}

test('adding someone offers to send them the score, and Send shares their link', async ({ page }) => {
  await toPeople(page, 'offer-send');
  await add(page, 'Theo Park');
  await expect(page.locator('#sheet')).toBeVisible();
  await expect(page.locator('#sheetTitle')).toHaveText('Send Theo your score?');
  await expect(page.locator('#sheetBody')).toContainText(/opens on your score of \d+, no app or sign-up needed/);
  await expect(page.locator('#sheetBody')).toContainText('whoever opens it first can link with you');
  await expect(page.locator('#sheetOk')).toHaveText('Send to Theo');
  await page.click('#sheetOk');
  await expect.poll(() => page.evaluate(() => /** @type {any} */ (window).__shared?.url || ''))
    .toMatch(/\/q\/[A-Za-z0-9_-]{10,}$/);
  const sent = await page.evaluate(() => /** @type {any} */ (window).__shared);
  expect(sent.text).toContain('no app needed');
  // The card's own button hands back the same waiting link, never a second one.
  await page.evaluate(() => { /** @type {any} */ (window).__shared = null; });
  await page.locator('.conn').filter({ hasText: 'Theo' }).locator('[data-send-compat]').click();
  await expect(page.locator('#sheetInput')).toHaveValue(sent.url);
});

test('"Not now" twice and it stops asking', async ({ page }) => {
  await toPeople(page, 'offer-later');
  await add(page, 'Ana Ruiz', '1995-01-20');
  await expect(page.locator('#sheetTitle')).toHaveText('Send Ana your score?');
  await page.click('#sheetCancel');
  await expect(page.locator('#sheet')).toBeHidden();
  await add(page, 'Ben Cole', '1993-09-09');
  await expect(page.locator('#sheetTitle')).toHaveText('Send Ben your score?');
  await page.click('#sheetCancel');
  await add(page, 'Cal Dunn', '1991-04-04');
  // The card opens as usual, and no sheet follows.
  await page.waitForTimeout(800);
  await expect(page.locator('#sheet')).toBeHidden();
  expect(await page.evaluate(() => /** @type {any} */ (window).__shared || null)).toBeNull();
});
