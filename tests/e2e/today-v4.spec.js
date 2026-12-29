const { test, expect } = require('@playwright/test');
const { signIn, onboard, go } = require('./helpers');

// Copy arm v4 (engine/todaycard.py): the short read and the next date under the
// line. The card is put into the answer here, since the tests have no model.
const V4 = {
  text: 'You’re being lovely to everyone and quietly furious that nobody has noticed.',
  why: 'Because today puts some pressure on your heart. Saturn is pulling against your Moon.',
  read: 'Someone asks if you can take one more thing, and you say of course in your warmest voice. They walk off thinking you’re fine. Saturn is leaning on your Moon, and it lifts after January 24.',
  next: { when: 'Around February 4', text: 'you stop rehearsing it and say the whole sentence, to a face.', date: '2027-02-04', why: 'Saturn reaches your Mercury' },
  src: 'gen', tone: 'tense', variant: 'v4',
};

async function open(page, line, variant) {
  const card = b => (b && b.onboarded ? { ...b, line, copy_variant: variant } : b);
  await page.route('**/api/today', async route => {
    const r = await route.fetch();
    await route.fulfill({ response: r, json: card(await r.json()) });
  });
  // The page asks for a screen's reads together (/api/batch).
  await page.route('**/api/batch?**', async route => {
    const r = await route.fetch();
    const all = await r.json();
    if (all['/api/today']) all['/api/today'].body = card(all['/api/today'].body);
    await route.fulfill({ response: r, json: all });
  });
  await signIn(page, 'v4');
  await onboard(page);
  await go(page, 'chat');
  await expect(page.locator('#oneline blockquote')).toHaveText(line.text);
}

// The page keeps reading ahead after the last check; without this, a read still
// being answered when the test ends fails it ("Response has been disposed").
test.afterEach(({ page }) => page.unrouteAll({ behavior: 'ignoreErrors' }));

test('v4 shows the read and the next date, and nothing runs off the side', async ({ page }, info) => {
  await open(page, V4, 'v4');
  const box = page.locator('#oneline');
  await expect(box.locator('.lnread')).toHaveText(V4.read);
  await expect(box.locator('.lnnext b')).toHaveText('Around February 4');
  await expect(box.locator('.lnnext p')).toHaveText('You stop rehearsing it and say the whole sentence, to a face.');
  await expect(box.locator('figcaption')).not.toContainText('Because today');   // the read gives the reason
  await expect(box.locator('#shareLine')).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
  if (process.env.SHOTS) {
    await page.waitForTimeout(1700);
    await box.scrollIntoViewIfNeeded();
    await box.screenshot({ path: `${process.env.SHOTS}/${info.project.name}.png` });
  }
});

test('an older line has neither', async ({ page }) => {
  await open(page, { text: V4.text, why: V4.why }, 'v3');
  await expect(page.locator('#oneline figcaption')).toContainText('Because today');
  await expect(page.locator('#oneline .lnread, #oneline .lnnext')).toHaveCount(0);
});
