const { test, expect } = require('@playwright/test');
const { newEmail, go } = require('./helpers');

// A reading is shown as it is written (server: _as_written). What is already on
// screen stays put, and a dropped connection says so and offers another go.
const page_ = (n, done) => ({ name: 'Theo', time_known: false, minor: false, generated: true,
  signs: [{ label: 'Sun', sign: 'Aries' }, { label: 'Moon', sign: null }, { label: 'Rising', sign: null }],
  tagline: 'All in.', vibe: 'You go first.', green_flags: [], red_flags: [],
  sections: Array.from({ length: n }, (_, i) => ({ key: 'k' + i, title: 'Part ' + i, text: 'You stay ' + i, because: 'Sun in Aries' })) });
const ev = (kind, d) => `event: ${kind}\ndata: ${JSON.stringify(d)}\n\n`;

async function start(page, frames) {
  const q = page.context().request, email = newEmail('live');
  const code = (await (await q.post('/api/auth/request', { data: { email } })).json()).dev_code;
  await q.post('/api/auth/verify', { data: { email, code } });
  await q.post('/api/consent', { data: { ai: true } });
  const city = (await (await q.get('/api/cities?q=New York')).json())[0].id;
  await q.post('/api/onboard', { data: { name: 'Ana', date: '1993-03-14', city } });
  const id = (await (await q.post('/api/connections', { data: { name: 'Theo', date: '1995-04-11' } })).json()).id;
  await page.goto('/app');
  await go(page, 'people');              // start-up is over: it can't draw over us
  // A real stream, fed by the test: page.route can only answer all at once.
  await page.evaluate(() => {
    const send = window.fetch;
    window.fetch = (url, o) => {
      if (!String(url).includes('/solo?live=1')) return send(url, o);
      const body = new ReadableStream({ start(c) { window.feed = t => c.enqueue(new TextEncoder().encode(t)); window.drop = () => c.close(); } });
      return Promise.resolve(new Response(body, { headers: { 'content-type': 'text/event-stream; charset=utf-8' } }));
    };
  });
  await page.evaluate(id => { openSolo(id); }, id);
  await page.waitForFunction(() => window.feed);
  return page.locator('#soBody');
}

test('a reading grows on screen without redrawing what is there', async ({ page }) => {
  const box = await start(page);
  await expect(box).toContainText('as it’s written');
  const one = ev('part', page_(1));
  await page.evaluate(t => feed(t), ': writing\n\n' + one.slice(0, 40));        // cut mid-frame
  await expect(box.locator('.item')).toHaveCount(0);
  await page.evaluate(t => feed(t), one.slice(40));
  await expect(box.locator('.item')).toHaveCount(1);
  await expect(box.locator('[data-writing]')).toBeVisible();
  await page.evaluate(() => { document.querySelector('#soBody h2').dataset.mark = 'same'; });
  await page.evaluate(t => feed(t), ev('part', page_(4)));
  await expect(box.locator('.item')).toHaveCount(4);
  await page.evaluate(t => feed(t), ev('done', page_(7)));
  await expect(box.locator('.item')).toHaveCount(7);
  await expect(box.locator('[data-writing]')).toHaveCount(0);
  await expect(box.locator('h2')).toHaveAttribute('data-mark', 'same');
});

test('a dropped connection offers another go', async ({ page }) => {
  const box = await start(page);
  await page.evaluate(t => { feed(t); drop(); }, ev('part', page_(2)));
  await expect(box).toContainText('connection dropped');
  await expect(box.locator('#soAgain')).toBeVisible();
});
