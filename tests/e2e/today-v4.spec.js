const { test, expect } = require('@playwright/test');
const { signIn, onboard, go } = require('./helpers');

// Copy arm v4 (engine/todaycard.py): the short read and the next date under the
// line. The card is put into the answer here, since the tests have no model.
const V4 = {
  text: 'You’re being lovely and quietly furious about it.',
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

test('the line goes to a friend as words, with nothing private in the link', async ({ page }) => {
  await page.addInitScript(() => {
    window.__sent = [];
    navigator.share = async d => { window.__sent.push(d); };
  });
  await open(page, V4, 'v4');
  await page.click('#sendLine');
  const [d] = await page.evaluate(() => window.__sent);
  expect(d.text).toBe(`My Sign says this is me today: “${V4.text}” Be honest, is it?`);
  expect(d.url).toBe(new URL('/?from=line', page.url()).href);
  // And that link is the website, for someone who has never heard of us.
  expect((await page.request.get(d.url)).url()).toBe(d.url);
});

test.describe('inside the iPhone app', () => {
  test.use({ userAgent: 'Mozilla/5.0 (iPhone) MySignApp/1.0' });
  test('the link is the website, never the app’s own address', async ({ page }) => {
    await page.addInitScript(() => { window.__sent = []; navigator.share = async d => { window.__sent.push(d); }; });
    await open(page, V4, 'v4');
    await page.click('#sendLine');
    expect((await page.evaluate(() => window.__sent))[0].url).toBe('https://mysignapp.com/?from=line');
  });
});

test('with no share sheet it is copied, line and link together', async ({ page, context }) => {
  await context.grantPermissions(['clipboard-read', 'clipboard-write']);
  await page.addInitScript(() => { navigator.share = undefined; });
  await open(page, V4, 'v4');
  await page.click('#sendLine');
  await expect(page.locator('#toast, .toast').filter({ hasText: 'Copied' }).first()).toBeVisible();
  const got = await page.evaluate(() => navigator.clipboard.readText());
  expect(got).toContain(V4.text); expect(got).toContain('/?from=line');
});
