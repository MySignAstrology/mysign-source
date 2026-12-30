const { test, expect } = require('@playwright/test');
const { go, newEmail, expectNoHorizontalOverflow } = require('./helpers');

const fun = t => ({ headline: t, dynamic: t, sections: [], green_flags: [], watch_outs: [] });

/** A compatibility read saved in an older wording: the page asks for a new one
 *  once, shows it, and keeps the old one if it can't be written. */
for (const works of [true, false]) {
  test(`an older compatibility read is ${works ? 'replaced' : 'kept when no new one comes'}`, async ({ page }) => {
    const q = page.context().request, email = newEmail('oldwords');
    const code = (await (await q.post('/api/auth/request', { data: { email } })).json()).dev_code;
    await q.post('/api/auth/verify', { data: { email, code } });
    await q.post('/api/consent', { data: { ai: true } });
    const city = (await (await q.get('/api/cities?q=New York')).json())[0].id;
    await q.post('/api/onboard', { data: { name: 'Ana', date: '1993-03-14', city } });
    const id = (await (await q.post('/api/connections', { data: { name: 'Theo', date: '1995-04-11', city, time: '10:20' } })).json()).id;

    let asked = 0;
    await page.route(`**/api/connections/${id}/deep`, async r => {
      const d = await (await r.fetch()).json();
      const done = works && asked;
      await r.fulfill({ json: { ...d, fun: fun(done ? 'New words.' : 'Old words.'), ...(done ? {} : { fun_old: true }) } });
    });
    await page.route(`**/api/connections/${id}/reading*`, async r => {
      asked++;
      await new Promise(ok => setTimeout(ok, 400));
      return works ? r.fulfill({ json: { reading: 'New words.', fun: fun('New words.') } }) : r.fulfill({ status: 500, json: {} });
    });

    await page.goto('/app');
    await go(page, 'people');
    const box = page.locator(`#deep-${id} [data-fun]`);
    const open = () => page.locator(`.conn[data-id="${id}"] .conn-hd`).click();
    await open();
    await expect(box).toContainText(works ? 'New words.' : 'Old words.');
    if (works) await expect(box).not.toContainText('Old words.');
    await expectNoHorizontalOverflow(page);

    await page.reload();
    await go(page, 'people');
    await open();
    await expect(box).toContainText(works ? 'New words.' : 'Old words.');
    expect(asked).toBe(works ? 1 : 2);           // once each time the app is opened
  });
}

test('without a birth time the Moon page says its links are left out', async ({ page }) => {
  const q = page.context().request, email = newEmail('moonlinks');
  const code = (await (await q.post('/api/auth/request', { data: { email } })).json()).dev_code;
  await q.post('/api/auth/verify', { data: { email, code } });
  await q.post('/api/consent', { data: { ai: true } });
  const city = (await (await q.get('/api/cities?q=New York')).json())[0].id;
  await q.post('/api/onboard', { data: { name: 'Ana', date: '1993-03-14', city } });
  await page.goto('/app');
  await go(page, 'chart');
  await expect(page.locator('#vReading')).toContainText("left out the Moon's links to other planets");
  await page.locator('#rdBig3 .b3').nth(1).click();
  const note = page.getByText('Your Moon moves too far in a day to say which planets it links to');
  await expect(note).toHaveCount(1);
  await note.evaluate(el => { for (let d = el.closest('details'); d; d = d.parentElement.closest('details')) d.open = true; });
  await expect(page.locator('.pl-chain').first()).not.toContainText(/\d(st|nd|rd|th)/);
  await note.scrollIntoViewIfNeeded();
  await expect(note).toBeVisible();
  await expectNoHorizontalOverflow(page);
  if (process.env.SHOTS) await page.screenshot({ path: `${process.env.SHOTS}/links-${test.info().project.name}.png` });
});
