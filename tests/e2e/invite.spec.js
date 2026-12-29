const { test, expect } = require('@playwright/test');
const { go, newEmail, signIn, onboard, continueOnWeb } = require('./helpers');

/**
 * The social loop, end to end, in two separate browsers: she invites, a
 * stranger opens the link, makes an account and a chart, says yes, and each
 * appears in the other's People. Then the stranger turns "share how I'm
 * feeling" off and her card says so.
 */
test('invite a stranger, link up, and respect their privacy', async ({ browser }) => {
  // Two accounts, two sign-ups, an invite and a dozen screens: 24-27 s on CI,
  // too close to the 30 s default (it timed out once at 35 s and passed on retry).
  test.setTimeout(60_000);
  // --- Maya: an account and an invite link
  const maya = await browser.newPage();
  await signIn(maya, 'maya-inv');
  await onboard(maya);
  await go(maya, 'people');
  await maya.click('#inviteBtn');
  await expect(maya.locator('#sheet')).toBeVisible();
  const link = await maya.locator('#sheetInput').inputValue();
  expect(link).toMatch(/\/app\?invite=[A-Za-z0-9_-]{10,}$/);
  await maya.click('#sheetCancel');

  // --- A stranger opens it in their own browser
  const ctx = await browser.newContext();
  const ari = await ctx.newPage();
  await ari.goto(link.replace(/^https?:\/\/[^/]+/, ''));
  await expect(ari.locator('#inviteBar')).toContainText('Maya invited you to link charts');
  await expect(ari).toHaveURL(/\/app$/);                     // the token left the address bar
  await ari.fill('#fEmail', newEmail('ari-inv'));
  await ari.click('#authGo');
  await expect(ari.locator('#devCode')).toContainText(/\d{6}/);
  const code = (await ari.locator('#devCode').innerText()).match(/(\d{6})/)[1];
  await ari.fill('#fCode', code);
  await ari.click('#authGo');
  await continueOnWeb(ari);
  await ari.check('#aiOk');
  await ari.click('#consentGo');
  await onboard(ari, { name: 'Ari', date: '1999-06-21', time: '08:05' });

  // The yes/no arrives once her chart exists. Sharing the mood is opt-in.
  await expect(ari.locator('#sheet')).toBeVisible();
  await expect(ari.locator('#sheetTitle')).toHaveText('Link charts with Maya?');
  await expect(ari.locator('#sheetTogBox')).not.toBeChecked();
  await ari.check('#sheetTogBox');
  await ari.click('#sheetOk');
  await expect(ari.locator('#toast')).toContainText('linked');
  const mayaCard = ari.locator('.conn', { hasText: 'Maya' });
  await expect(mayaCard).toContainText('linked');

  // --- Ari checks in; Maya sees the number and never the words
  await go(ari, 'chat');
  await ari.click('#moods button[data-m="9"]');
  await ari.fill('#ciText', 'nervous about the interview');
  await ari.click('#ciGo');
  await expect(ari.locator('#checkin')).toContainText('9/10');

  await go(maya, 'chat');
  await go(maya, 'people');
  const ariCard = maya.locator('.conn', { hasText: 'Ari' });
  await expect(ariCard).toContainText('linked');
  await expect(ariCard).toContainText('feeling 9/10');
  const raw = await maya.evaluate(() => fetch('/api/connections').then(r => r.text()));
  expect(raw).not.toContain('interview');
  // She can see who joined through her link, and it is spent.
  await expect(maya.locator('#invList')).toContainText('Joined: Ari');
  await expect(maya.locator('#invList [data-inv-cancel]')).toHaveCount(0);

  // A forwarded copy of the same link: a third browser is told up front.
  const ctx3 = await browser.newContext();
  const kim = await ctx3.newPage();
  await kim.goto(link.replace(/^https?:\/\/[^/]+/, ''));
  await expect(kim.locator('#inviteBar')).toContainText('already been used');
  await ctx3.close();

  // Ari opening it again is told they're already linked, not asked to join.
  await ari.goto(link.replace(/^https?:\/\/[^/]+/, ''));
  await expect(ari.locator('#toast')).toContainText('already linked');
  await expect(ari.locator('#sheet')).toBeHidden();

  // --- Ari turns sharing off; Maya's card says so, and the number is gone
  await go(ari, 'settings');
  await expect(ari.locator('#shareMoodBtn')).toHaveText('On');
  await ari.click('#shareMoodBtn');
  await expect(ari.locator('#shareMoodBtn')).toHaveText('Off');

  await go(maya, 'chat');
  await go(maya, 'people');
  await expect(maya.locator('.conn', { hasText: 'Ari' })).toContainText('keeping today private');
  const after = await maya.evaluate(() => fetch('/api/people/today').then(r => r.text()));
  expect(after).not.toContain('"mood":9');

  await ctx.close();
});

/**
 * The growth loop: she saves someone, sends them the score, they open the link
 * with no account, see the score, add their birthday to see why, then make a
 * chart and say yes. One person in her People, not two.
 */
test('send a score, they see why without an account, join, and it is one linked person', async ({ browser }) => {
  const maya = await browser.newPage();
  await signIn(maya, 'maya-send');
  await onboard(maya);
  const row = await maya.evaluate(() => fetch('/api/connections', {
    method: 'POST', headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({name: 'Theo Lane', relation: 'talking', date: '1999-06-21', time: '08:05', city: 'Chicago IL'}),
  }).then(r => r.json()));
  await go(maya, 'people');
  const card = maya.locator('.conn', { hasText: 'Theo' });
  await card.click();
  const send = maya.locator(`[data-send-compat="${row.id}"]`);
  await expect(send).toHaveText('Send to Theo');
  // Near the score it sends, above the day and the reading.
  expect(await send.evaluate((b, id) => !!(b.compareDocumentPosition(document.getElementById('today-' + id)) & 4), row.id)).toBe(true);
  if (process.env.SHOTS) { await maya.waitForTimeout(900); await maya.screenshot({path: `${process.env.SHOTS}/person-top.png`}); }
  await expect(maya.locator(`[data-share-compat="${row.id}"]`)).toBeVisible();
  await send.click();
  await expect(maya.locator('#sheetTitle')).toHaveText('Send this to Theo?');
  await expect(maya.locator('#sheetBody')).toContainText('whoever opens it first');
  const link = await maya.locator('#sheetInput').inputValue();
  expect(link).toMatch(/\/q\/[A-Za-z0-9_-]{10,}$/);
  await maya.click('#sheetCancel');
  await expect(maya.locator('#invList')).toContainText('Sent to Theo');

  const ctx = await browser.newContext();
  const theo = await ctx.newPage();
  await theo.goto(link.replace(/^https?:\/\/[^/]+/, ''));
  await expect(theo.locator('#open h1')).toHaveText('Maya got this with you');
  await expect(theo.locator('#open .score')).toHaveText(String(row.overall));
  await expect(theo.locator('#kind')).toHaveCount(0);           // never hints at how they're saved
  if (process.env.SHOTS) await theo.screenshot({path: `${process.env.SHOTS}/sent-open.png`, fullPage: true});
  await theo.fill('#n', 'Theo');
  await theo.fill('#d', '1999-06-21');
  await expect(theo.locator('#go')).toBeDisabled();
  await theo.check('#ok');
  await theo.click('#go');
  await expect(theo.locator('#score')).toHaveText(String(row.overall));
  await expect(theo.locator('#moved')).toBeHidden();
  await expect(theo.locator('#why li').first()).toBeVisible();
  if (process.env.SHOTS) await theo.screenshot({path: `${process.env.SHOTS}/sent-done.png`, fullPage: true});
  await theo.click('#join');
  await expect(theo.locator('#inviteBar')).toContainText('the full reading is one step away');
  await theo.fill('#fEmail', newEmail('theo-send'));
  await theo.click('#authGo');
  await expect(theo.locator('#devCode')).toContainText(/\d{6}/);
  await theo.fill('#fCode', (await theo.locator('#devCode').innerText()).match(/(\d{6})/)[1]);
  await theo.click('#authGo');
  await continueOnWeb(theo);
  await theo.check('#aiOk');
  await theo.click('#consentGo');
  await onboard(theo, { name: 'Theo', date: '1999-06-21', time: '08:05' });
  await expect(theo.locator('#sheetTitle')).toHaveText('Link up with Maya?');
  await theo.click('#sheetOk');
  await expect(theo.locator('#toast')).toContainText('linked');

  await go(maya, 'chat');
  await go(maya, 'people');
  await expect(maya.locator('.conn', { hasText: 'Theo' })).toHaveCount(1);
  await expect(maya.locator('.conn', { hasText: 'Theo' })).toContainText('linked');
  await maya.locator('.conn', { hasText: 'Theo' }).click();
  await expect(maya.locator(`[data-share-compat="${row.id}"]`)).toBeVisible();
  await expect(maya.locator(`[data-send-compat="${row.id}"]`)).toHaveCount(0);
});

// One link for a group chat: two friends answer it, each sees their own score
// and neither is offered a way into her chart.
test('a group chat link: made only on Send, answered by two friends', async ({ browser }) => {
  const maya = await browser.newPage();
  await maya.addInitScript(() => {
    /** @type {any} */ (navigator).share = async d => { /** @type {any} */ (window).__shared = d; };
  });
  await signIn(maya, 'maya-group');
  await onboard(maya);
  await go(maya, 'people');
  if (process.env.SHOTS) await maya.screenshot({path: `${process.env.SHOTS}/people.png`, fullPage: true});
  await maya.click('#askBtn');
  await expect(maya.locator('#sheetTog')).toContainText('group chat');
  await maya.click('#sheetCancel');
  await expect(maya.locator('#invList')).toBeHidden();          // looking leaves no link behind
  await maya.click('#askBtn');
  await maya.check('#sheetTogBox');
  if (process.env.SHOTS) await maya.screenshot({path: `${process.env.SHOTS}/ask-sheet.png`});
  await maya.click('#sheetOk');
  await expect.poll(() => maya.evaluate(() => /** @type {any} */ (window).__shared?.url || '')).toMatch(/\/q\//);
  const url = await maya.evaluate(() => /** @type {any} */ (window).__shared.url);
  await expect(maya.locator('#invList')).toContainText('Group link waiting');

  for (const [name, date] of [['Jo', '1995-03-14'], ['Sam', '1992-10-02']]) {
    const ctx = await browser.newContext(), p = await ctx.newPage();
    await p.goto(new URL(url).pathname);
    await expect(p.locator('#inApp')).toHaveCount(0);
    await p.fill('#n', name); await p.fill('#d', date); await p.check('#ok');
    await p.click('#go');
    await expect(p.locator('#score')).toHaveText(/^\d+$/);
    await expect(p.locator('#join')).toHaveText('Read about me');
    await expect(p.locator('#join')).toHaveAttribute('href', '/app');
    if (process.env.SHOTS && name === 'Jo') await p.screenshot({path: `${process.env.SHOTS}/group-done.png`, fullPage: true});
    await ctx.close();
  }
  await go(maya, 'chat');
  await go(maya, 'people');
  await expect(maya.locator('.conn')).toHaveCount(2);
  await expect(maya.locator('#invList')).toContainText(/Checked: Jo, Sam · open until/);
  if (process.env.SHOTS) {
    await maya.locator('.conn', {hasText: 'Jo'}).click();
    await maya.locator('[data-send-compat]').waitFor();
    await maya.screenshot({path: `${process.env.SHOTS}/person.png`, fullPage: true});
  }
});
