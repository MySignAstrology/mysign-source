const { test, expect } = require('@playwright/test');
const { go, newEmail } = require('./helpers');

/** Which messages are hers and which are a suggestion she tapped (engine/topics.py). */
async function account(page) {
  const email = newEmail('topics'), q = page.context().request;
  const code = (await (await q.post('/api/auth/request', { data: { email } })).json()).dev_code;
  await q.post('/api/auth/verify', { data: { email, code } });
  await q.post('/api/consent', { data: { ai: true } });
  const city = (await (await q.get('/api/cities?q=Chicago')).json())[0].id;
  expect((await q.post('/api/onboard', { data: { name: 'Maya', date: '1998-03-14', time: '04:42', city } })).ok()).toBeTruthy();
}

test('a tapped suggestion is marked, her own words are not', async ({ page }) => {
  await account(page);
  const sent = [];
  // Answered here: the free cap would stop a run of messages, and the reply isn't the point.
  await page.route('**/api/message', async r => {
    sent.push(r.request().postDataJSON());
    await new Promise(ok => setTimeout(ok, 400));
    await r.abort();
  });
  await page.goto('/app');
  await go(page, 'me');
  await page.locator('#meAsks button').first().click();
  await expect.poll(() => sent.length).toBe(1);
  expect(sent[0]).toMatchObject({ text: 'Are we a good match?', suggested: true });

  // It never left, so it is back in the box, still a suggestion. Edited, it is hers.
  const box = page.locator('#input');
  await expect(box).toHaveValue('Are we a good match?');
  await box.press('Enter');
  await expect.poll(() => sent.length).toBe(2);
  expect(sent[1].suggested).toBe(true);
  await expect(box).toHaveValue('Are we a good match?');
  await box.press('End');
  await box.pressSequentially(' Really?');
  await box.press('Enter');
  await expect.poll(() => sent.length).toBe(3);
  expect(sent[2]).toEqual({ text: 'Are we a good match? Really?' });

  // Two of hers in a row: the second waits its turn and stays hers.
  await expect(box).toHaveValue('Are we a good match? Really?');
  await box.press('Enter');
  await box.pressSequentially('and work?');
  await box.press('Enter');
  await expect.poll(() => sent.length).toBe(5);
  expect(sent[4]).toEqual({ text: 'and work?' });
});
