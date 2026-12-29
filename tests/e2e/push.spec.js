// @ts-check
// Notifications inside the iPhone app. The shell is imitated the way
// iap.spec.js does it (a Capacitor global), plus the MySignPush that
// native/bridge.js provides there, faked: iOS itself is tested in
// native/ios/App/AppTests, the bridge and the server in tests/test_apns.py.
const { test, expect } = require('@playwright/test');
const { go, signIn, onboard } = require('./helpers');

async function toSettings(page) {
  await go(page, 'settings');
  await expect(page.locator('#vSettings')).toHaveClass(/on/);
}

/** The shell, with the phone in a given state. `allow` is her answer to iOS's sheet. */
async function shell(page, { available = true, permission = 'prompt', on = false, allow = true, token = true } = {}) {
  await page.addInitScript(({ available, permission, on, allow, token }) => {
    window.Capacitor = { isNativePlatform: () => true };
    // aWeekLater(): the time passes between two openings, never under an open app.
    if (sessionStorage.getItem('__later')) {
      sessionStorage.removeItem('__later');
      const a = JSON.parse(localStorage.getItem('ms_push_ask'));
      a.at -= 8 * 864e5;
      localStorage.setItem('ms_push_ask', JSON.stringify(a));
    }
    const w = /** @type {any} */ (window);
    // Like a real iPhone, it remembers its answer across reloads.
    const saved = JSON.parse(sessionStorage.getItem('__push') || 'null');
    w.__push = saved || { calls: [], permission, on };
    w.__push.open = null;
    const keep = () => sessionStorage.setItem('__push', JSON.stringify({ ...w.__push, open: null }));
    w.MySignPush = {
      available: () => available,
      state: async () => ({ permission: w.__push.permission, on: w.__push.permission === 'granted' && w.__push.on, today: null }),
      enable: async () => {
        w.__push.calls.push('enable');
        w.__push.permission = allow ? 'granted' : 'denied';
        keep();
        if (!allow) return { ok: false, permission: 'denied' };
        if (!token) return { ok: false, permission: 'granted', message: '' };
        w.__push.on = true; keep();
        return { ok: true, permission: 'granted' };
      },
      disable: async () => { w.__push.calls.push('disable'); w.__push.on = false; keep(); return { ok: true }; },
      openSettings: async () => { w.__push.calls.push('openSettings'); keep(); },
      onOpen: cb => { w.__push.open = cb; },
    };
  }, { available, permission, on, allow, token });
}

const calls = page => page.evaluate(() => /** @type {any} */ (window).__push.calls);

test.describe('Notifications in the iPhone app', () => {
  test('no switch at all until the server can send', async ({ page }) => {
    await shell(page, { available: false });
    await signIn(page, 'push-unavailable');
    await onboard(page);
    await toSettings(page);
    await expect(page.locator('#pushRow')).toBeHidden();
    await expect(page.locator('#pushPeopleRow')).toBeHidden();
    await expect(page.locator('#nTime')).toBeHidden();
    await expect(page.locator('#vSettings')).not.toContainText(/coming soon|app update|arrive in/i);
  });

  test('nothing asks for permission until she turns them on', async ({ page }) => {
    await shell(page);
    await signIn(page, 'push-quiet');
    await onboard(page);
    await toSettings(page);
    await expect(page.locator('#pushBtn')).toHaveText('Turn on');
    expect(await calls(page)).toEqual([]);
  });

  test('Turn on asks iOS, sends a test, and the switch reads Turn off', async ({ page }) => {
    await shell(page);
    await signIn(page, 'push-on');
    await onboard(page);
    await toSettings(page);
    const row = page.locator('#pushRow');
    await expect(row).toBeVisible();
    await expect(page.locator('#pushBtn')).toHaveText('Turn on');
    await expect(page.locator('#pushSub')).toHaveText('7:30am, your time.');
    await expect(row).not.toContainText(/Safari|Home Screen|Share/);
    const tested = page.waitForRequest(r => r.url().endsWith('/api/push/test') && r.method() === 'POST');
    await page.click('#pushBtn');
    await tested;
    await expect(page.locator('#pushBtn')).toHaveText('Turn off');
    expect(await calls(page)).toEqual(['enable']);
    // The same settings the web has: when, and what it says.
    await expect(page.locator('#nTime')).toBeVisible();
    await expect(page.locator('#nStyle')).toBeVisible();
    await expect(page.locator('#pushPeopleRow')).toBeVisible();
    await page.selectOption('#nTime', '09:00');
    await expect(page.locator('#pushSub')).toHaveText('9:00am, your time.');
  });

  test('Turn off takes this phone off', async ({ page }) => {
    await shell(page, { permission: 'granted', on: true });
    await signIn(page, 'push-off');
    await onboard(page);
    await toSettings(page);
    await expect(page.locator('#pushBtn')).toHaveText('Turn off');
    await page.click('#pushBtn');
    await expect(page.locator('#pushBtn')).toHaveText('Turn on');
    expect(await calls(page)).toEqual(['disable']);
  });

  test('saying no to iOS shows Blocked, with a way to the iPhone’s Settings', async ({ page }) => {
    await shell(page, { allow: false });
    await signIn(page, 'push-denied');
    await onboard(page);
    await toSettings(page);
    await page.click('#pushBtn');
    await expect(page.locator('#pushBtn')).toHaveText('Blocked');
    await expect(page.locator('#pushBtn')).toBeEnabled();
    await expect(page.locator('#pushSub')).toContainText('turned off in this iPhone’s Settings');
    await expect(page.locator('#nTime')).toBeHidden();
    await page.click('#pushBtn');
    await expect(page.locator('#sheetTitle')).toHaveText('Notifications are off for My Sign');
    await expect(page.locator('#sheetOk')).toHaveText('Open Settings');
    await expect(page.locator('#sheetBody')).not.toContainText(/Safari|browser|Home Screen/);
    await page.click('#sheetOk');
    await expect.poll(() => calls(page)).toEqual(['enable', 'openSettings']);
    // She allowed them there and came back: the switch catches up by itself.
    await page.evaluate(() => {
      /** @type {any} */ (window).__push.permission = 'granted';
      document.dispatchEvent(new Event('visibilitychange'));
    });
    await expect(page.locator('#pushBtn')).toHaveText('Turn on');
  });

  test('a phone that gives no token says so and stays off', async ({ page }) => {
    await shell(page, { token: false });
    await signIn(page, 'push-notoken');
    await onboard(page);
    await toSettings(page);
    await page.click('#pushBtn');
    await expect(page.locator('#toast')).toContainText('couldn’t turn notifications on');
    await expect(page.locator('#pushBtn')).toHaveText('Turn on');
  });

  test('tapping a notification lands where it points', async ({ page }) => {
    await shell(page, { permission: 'granted', on: true });
    await signIn(page, 'push-tap');
    await onboard(page);
    await toSettings(page);
    await expect.poll(() => page.evaluate(() => typeof /** @type {any} */ (window).__push.open)).toBe('function');
    // The morning note: Today.
    await page.evaluate(() => /** @type {any} */ (window).__push.open('/app?from=push&pk=morning'));
    await expect(page.locator('#vMain')).toHaveClass(/on/);
    // A person who isn't hers (or is gone): still Today, never an error.
    await toSettings(page);
    await page.evaluate(() => /** @type {any} */ (window).__push.open('/app?p=nobody&from=push&pk=person'));
    await expect(page.locator('#vMain')).toHaveClass(/on/);
    // The sky heads-up: the events list.
    await toSettings(page);
    await page.evaluate(() => /** @type {any} */ (window).__push.open('/app?sky=events&from=push&pk=sky'));
    await expect(page.locator('#vReading')).toHaveClass(/on/);
    await expect(page.locator('#skyEventsHead')).toBeVisible();
  });

  test('tapping the Home Screen widget lands on the line, or on the person, and is counted', async ({ page }) => {
    // The widget opens mysign://open?to=<path>&from=widget; SceneDelegate hands
    // the path over the same way as a tapped notification (docs/widget.md).
    const sent = [];
    page.on('request', r => {
      if (new URL(r.url()).pathname === '/api/activity') sent.push(...((r.postDataJSON() || {}).events || []));
    });
    await shell(page, { permission: 'granted', on: true });
    await signIn(page, 'widget-tap');
    await onboard(page);
    await toSettings(page);
    await expect.poll(() => page.evaluate(() => typeof /** @type {any} */ (window).__push.open)).toBe('function');
    await page.evaluate(() => /** @type {any} */ (window).__push.open('/app?from=widget'));
    await expect(page.locator('#vMain')).toHaveClass(/on/);
    // A person who isn't hers (or is gone): still the line, never an error.
    await toSettings(page);
    await page.evaluate(() => /** @type {any} */ (window).__push.open('/app?p=nobody&from=widget'));
    await expect(page.locator('#vMain')).toHaveClass(/on/);
    // @ts-ignore: the page's own Track
    await page.evaluate(() => Track.flush());
    await expect.poll(() => sent.filter(e => e.name === 'widget_open').length).toBe(2);
    // A widget tap is not a notification tap.
    expect(sent.filter(e => e.name === 'push_opened')).toEqual([]);
  });

  test('in a browser nothing changes: the web’s own switch', async ({ page, isMobile }) => {
    test.skip(!isMobile, 'an iPhone or iPad browser: a desktop one is never offered the Home Screen');
    await signIn(page, 'push-web');
    await onboard(page);
    await toSettings(page);
    await expect(page.locator('#pushRow')).toBeVisible();
    // An iPhone browser tab, not installed: the Home Screen instruction, as before.
    await expect(page.locator('#pushBtn')).toHaveText('Add to Home Screen');
  });
});

// The one-time invitation after the first check-in reply. In a browser it
// offers "add to Home Screen"; in the app it offers the notification itself,
// through the same sheet and the same "seen" record (ms_install_seen).
test.describe('The invitation to turn notifications on, in the iPhone app', () => {
  /** Her first check-in, answered: the other moment the first ask can come. */
  async function firstCheckIn(page) {
    await go(page, 'chat');
    await page.click('#moods button[data-m="6"]');
    await page.click('#ciGo');
    await expect(page.locator('.msg.bot').last()).toContainText('?', { timeout: 20_000 });
  }
  const asked = page => page.evaluate(() => JSON.parse(localStorage.getItem('ms_push_ask') || 'null'));
  /** Ask for the invitation again, as a later check-in would. */
  const again = page => page.evaluate(() => /** @type {any} */ (window).installNudge());
  /** Wind her last answer back eight days, then open the app again. */
  async function aWeekLater(page) {
    await page.evaluate(() => sessionStorage.setItem('__later', '1'));
    await page.reload();
  }
  const firstAsk = 'Get your line every morning.';

  test('asked as soon as her first chart is on screen; Turn on is what asks iOS', async ({ page }) => {
    await shell(page);
    await signIn(page, 'push-invite', { installOffer: true });
    await onboard(page);
    await expect(page.locator('#sheetTitle')).toHaveText(firstAsk, { timeout: 10_000 });
    await expect(page.locator('#sheetBody')).toHaveText(
      'The line of the day from your real sky, as a notification at 7:30am, your time. You can change the time or turn it off in Settings.');
    await expect(page.locator('#sheetBody')).not.toContainText(/Safari|Home Screen|Install|Share/);
    await expect(page.locator('#sheetOk')).toHaveText('Turn on');
    await expect(page.locator('#sheetCancel')).toHaveText('Not now');
    expect(await calls(page)).toEqual([]);                           // iOS has not been asked yet
    const tested = page.waitForRequest(r => r.url().endsWith('/api/push/test') && r.method() === 'POST');
    await page.click('#sheetOk');
    await tested;
    expect(await calls(page)).toEqual(['enable']);
    await expect(page.locator('#sheet')).toBeHidden();
    // Settings agrees, and neither the check-in nor a week later asks again.
    await toSettings(page);
    await expect(page.locator('#pushBtn')).toHaveText('Turn off');
    await firstCheckIn(page);
    await again(page);
    await expect(page.locator('#sheet')).toBeHidden();
    await aWeekLater(page);
    await expect(page.locator('#greet')).not.toBeEmpty({ timeout: 15_000 });
    await expect(page.locator('#sheet')).toBeHidden();
    expect(await calls(page)).toEqual(['enable']);
  });

  test('Not now: iOS is not asked; once more a week later when she opens the app, then never', async ({ page }) => {
    await shell(page);
    await signIn(page, 'push-invite-no', { installOffer: true });
    await onboard(page);
    await expect(page.locator('#sheetTitle')).toHaveText(firstAsk, { timeout: 10_000 });
    await page.click('#sheetCancel');
    await expect(page.locator('#sheet')).toBeHidden();
    expect(await calls(page)).toEqual([]);
    expect((await asked(page)).n).toBe(1);
    // Not again the same week: not after the check-in, not on reopening.
    await firstCheckIn(page);
    await again(page);
    await expect(page.locator('#sheet')).toBeHidden();
    await page.reload();
    await expect(page.locator('#greet')).not.toBeEmpty({ timeout: 15_000 });
    await expect(page.locator('#sheet')).toBeHidden();
    // A week on, opening the app asks the second and last time.
    await aWeekLater(page);
    await expect(page.locator('#sheetTitle')).toHaveText(firstAsk, { timeout: 15_000 });
    await page.click('#sheetCancel');
    expect((await asked(page)).n).toBe(2);
    await aWeekLater(page);
    await expect(page.locator('#greet')).not.toBeEmpty({ timeout: 15_000 });
    await again(page);
    await expect(page.locator('#sheet')).toBeHidden();
    await toSettings(page);
    await expect(page.locator('#pushBtn')).toHaveText('Turn on');      // Settings is still the way in
    expect(await calls(page)).toEqual([]);
  });

  test('closed before the ask is on screen: it was not asked, so it comes next time', async ({ page }) => {
    await shell(page);
    await signIn(page, 'push-invite-closed', { installOffer: true });
    await onboard(page);
    await expect(page.locator('#sheetTitle')).toHaveText(firstAsk, { timeout: 10_000 });
    await page.click('#sheetCancel');
    // The server is slow to say what time her line comes, and she leaves.
    let slow = true, waiting;
    const reached = new Promise(ok => { waiting = ok; });
    await page.route('**/api/notify', async r => {
      if (!slow) return r.continue();
      if (await page.evaluate(() => Date.now() - JSON.parse(localStorage.getItem('ms_push_ask')).at > 7 * 864e5
          || JSON.parse(localStorage.getItem('ms_push_ask')).n > 1).catch(() => false)) waiting();
      // never answered
    });
    await aWeekLater(page);
    await reached;
    await page.waitForTimeout(500);
    await expect(page.locator('#sheet')).toBeHidden();
    expect((await asked(page)).n).toBe(1);
    slow = false;
    await page.reload();
    await expect(page.locator('#sheetTitle')).toHaveText(firstAsk, { timeout: 15_000 });
    expect((await asked(page)).n).toBe(2);
  });

  test('two moments at once make one ask', async ({ page }) => {
    await shell(page);
    await signIn(page, 'push-invite-twice', { installOffer: true });
    await onboard(page);
    await page.evaluate(() => { const w = /** @type {any} */ (window); w.installNudge(); w.installNudge(); });
    await expect(page.locator('#sheetTitle')).toHaveText(firstAsk, { timeout: 10_000 });
    expect((await asked(page)).n).toBe(1);
    await page.click('#sheetCancel');
    await page.waitForTimeout(3000);                                  // past the moment the chart asks
    await expect(page.locator('#sheet')).toBeHidden();
    expect((await asked(page)).n).toBe(1);
  });

  test('Don’t Allow on iOS: a week later the one more ask offers the iPhone’s Settings', async ({ page }) => {
    await shell(page, { allow: false });
    await signIn(page, 'push-invite-deny', { installOffer: true });
    await onboard(page);
    await expect(page.locator('#sheetTitle')).toHaveText(firstAsk, { timeout: 10_000 });
    await page.click('#sheetOk');
    await expect(page.locator('#sheet')).toBeHidden();
    expect(await calls(page)).toEqual(['enable']);
    await aWeekLater(page);
    await expect(page.locator('#sheetTitle')).toHaveText('Your line, every morning?', { timeout: 15_000 });
    await expect(page.locator('#sheetBody')).toContainText('off in the iPhone’s Settings');
    await expect(page.locator('#sheetOk')).toHaveText('Open Settings');
    await page.click('#sheetOk');
    await expect.poll(() => calls(page)).toEqual(['enable', 'openSettings']);
    await aWeekLater(page);                                           // the second was the last
    await expect(page.locator('#tabMe')).toBeVisible({ timeout: 15_000 });
    await page.waitForTimeout(1500);
    await expect(page.locator('#sheet')).toBeHidden();
  });

  test('someone who met the old one-time offer: nothing on updating, one more ask a week on', async ({ page }) => {
    await shell(page);
    await signIn(page, 'push-invite-legacy');                         // the offer marked as seen
    await onboard(page);
    await page.waitForTimeout(3500);                                  // past the moment the chart asks
    await expect(page.locator('#sheet')).toBeHidden();
    expect((await asked(page)).n).toBe(1);
    await aWeekLater(page);
    await expect(page.locator('#sheetTitle')).toHaveText(firstAsk, { timeout: 15_000 });
  });

  for (const [name, state] of /** @type {[string, object][]} */ ([
    ['notifications are already on', { permission: 'granted', on: true }],
    ['the iPhone has already been told no', { permission: 'denied' }],
    ['she allowed them once and turned them off herself', { permission: 'granted', on: false }],
  ])) {
    test(`not shown when ${name}`, async ({ page }) => {
      await shell(page, state);
      await signIn(page, 'push-invite-skip', { installOffer: true });
      await onboard(page);
      await page.waitForTimeout(3500);
      await expect(page.locator('#sheet')).toBeHidden();
      await firstCheckIn(page);
      await again(page);
      await expect(page.locator('#sheet')).toBeHidden();
      expect(await calls(page)).toEqual([]);
      expect(await asked(page)).toBeNull();
    });
  }

  test('not shown while the server can’t send, and kept for when it can', async ({ page }) => {
    await shell(page, { available: false });
    await signIn(page, 'push-invite-off', { installOffer: true });
    await onboard(page);
    await page.waitForTimeout(3500);
    await firstCheckIn(page);
    await again(page);
    await expect(page.locator('#sheet')).toBeHidden();
    expect(await calls(page)).toEqual([]);
    expect(await asked(page)).toBeNull();                            // not spent on nothing
    expect(await page.evaluate(() => localStorage.getItem('ms_install_seen'))).toBeNull();
  });

  test('in a browser it is still the Home Screen offer, after the check-in', async ({ page, isMobile }) => {
    test.skip(!isMobile, 'an iPhone or iPad browser: a desktop one is never offered the Home Screen');
    await signIn(page, 'push-invite-web', { installOffer: true });
    await onboard(page);
    await page.waitForTimeout(3500);
    await expect(page.locator('#sheet')).toBeHidden();               // the chart asks only in the app
    await firstCheckIn(page);
    await expect(page.locator('#sheetTitle')).toHaveText('Get your morning note as a notification.');
    await expect(page.locator('#sheetBody')).toHaveText('Add My Sign to your Home Screen and your note arrives as a notification.');
    await expect(page.locator('#sheetOk')).toHaveText('Show me how');
    await page.click('#sheetOk');
    await expect(page.locator('#sheetTitle')).toHaveText('Add to Home Screen');
  });
});
