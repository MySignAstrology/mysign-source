// @ts-check
const { test, expect } = require('@playwright/test');
const { go, newEmail, expectNoHorizontalOverflow } = require('./helpers');

/**
 * Lune, her planet (Dec 2026), end to end, with the browser's microphone and
 * voice stood in for. Lune has her own chat, pinned first in Chats: she can
 * text it, or tap the planet and talk. Out loud, the question goes through the
 * same /api/message as the chat, into the chat that is open, and the reply is
 * shown and spoken in its speakable form.
 *
 * Two ways to talk: the planet in Lune's chat, and the Speak button beside
 * the composer of any chat. Both open the same room.
 */

// Speech recognition hears one sentence; speech synthesis records what it says.
const FAKE_SPEECH = () => {
  window.__said = [];
  window.__heard = 'why do i feel so restless this week';
  class FakeRecognition {
    start(){
      setTimeout(() => {
        this.onstart && this.onstart();
        // A test can have her speak once only, so hands-free's next listen hears silence.
        if (window.__heardOnce && window.__heardUsed) { this.onend && this.onend(); return; }
        window.__heardUsed = true;
        const r = [{0: {transcript: window.__heard}, isFinal: true, length: 1}];
        this.onresult && this.onresult({results: r});
        this.onend && this.onend();
      }, 50);
    }
    stop(){ this.onend && this.onend(); }
    abort(){}
  }
  window.SpeechRecognition = FakeRecognition;
  window.webkitSpeechRecognition = FakeRecognition;
  const voices = [{name: 'Samantha', lang: 'en-US', voiceURI: 'samantha'},
                  {name: 'Daniel', lang: 'en-GB', voiceURI: 'daniel'}];
  const synth = {
    speaking: false,
    getVoices: () => voices,
    cancel(){},
    speak(u){
      if (u.text) window.__said.push(u.text);
      setTimeout(() => { u.onstart && u.onstart(); setTimeout(() => u.onend && u.onend(), 20); }, 10);
    },
  };
  Object.defineProperty(window, 'speechSynthesis', {value: synth, configurable: true});
  window.SpeechSynthesisUtterance = function(text){ this.text = text; };
};

// Chats → Lune → tap the planet.
async function talkToLune(page){
  await go(page, 'chat');
  await page.click('#chatStrip');
  await page.click('#chatList .lunerow');
  await expect(page.locator('#chatHeadTitle')).toHaveText(/./);
  await page.click('.lunehero [data-talk]');
  await expect(page.locator('#room')).toBeVisible();
}

async function signedIn(page, name){
  const email = newEmail(name);
  const code = (await (await page.request.post('/api/auth/request', { data: { email } })).json()).dev_code;
  await page.request.post('/api/auth/verify', { data: { email, code } });
  await page.request.post('/api/consent', { data: { ai: true } });
  const city = (await (await page.request.get('/api/cities?q=Chicago')).json())[0].id;
  expect((await page.request.post('/api/onboard',
    { data: { name: 'Ava', date: '1994-03-12', time: '08:30', city } })).ok()).toBeTruthy();
}

test('talk to Lune out loud: her chat answers, she hears it, and keeps it', async ({ page }) => {
  await page.addInitScript(FAKE_SPEECH);
  await signedIn(page, 'orb');
  await page.goto('/app');

  await talkToLune(page);
  const room = page.locator('#room');
  await expect(page.locator('#rmName')).toHaveText('Lune');
  await expect(page.locator('#rmReply')).toContainText("I'm Lune, your planet");
  await expect(page.locator('#rmAi')).toContainText('AI');
  // Her planet, from her Pisces Sun: an ocean world with the sign on it.
  await expect(page.locator('#rmOrb .lp')).toHaveAttribute('data-surface', 'ocean');
  await expect(page.locator('#rmOrb .lp')).toHaveAttribute('style', /pisces\.svg/);
  await expectNoHorizontalOverflow(page);

  await page.click('#rmMic');
  await expect(page.locator('#rmYou')).toContainText('why do i feel so restless this week');
  await expect(page.locator('#rmReply')).toHaveText(/^(?!Hi, I'm).{20,}/s, { timeout: 20000 });

  // What she heard is the reply, made speakable.
  await expect.poll(() => page.evaluate(() => window.__said.length)).toBeGreaterThan(1);
  const said = (await page.evaluate(() => window.__said.slice(1).join(' ')));
  expect(said).not.toMatch(/TrueNode|°|\*\*/);

  await page.keyboard.press('Escape');
  await expect(room).toBeHidden();
  // Lune's chat keeps it; the daily conversation does not.
  await expect(page.locator('#thread .msg.user').last()).toHaveText('why do i feel so restless this week');
  await expect(page.locator('#thread .msg.bot').last()).not.toBeEmpty();
  await page.click('#chatBack'); await page.click('#chatsBack');
  await expect(page.locator('#thread')).not.toContainText('why do i feel so restless this week');
});

test('iOS speech results: what she said shows once, even when they repeat and arrive after the end', async ({ page }) => {
  // What the iPhone app's WebKit did: every result is the whole utterance so
  // far (not the next piece), and results keep coming after onend. Joining
  // them showed "Test Test Test…" under the ball.
  await page.addInitScript(FAKE_SPEECH);
  await page.addInitScript(() => {
    class IOSRecognition {
      start(){
        const said = window.__heard, results = [];
        const fire = () => { results.push({0: {transcript: said}, isFinal: false, length: 1});
                             this.onresult && this.onresult({results: [...results]}); };
        setTimeout(() => {
          this.onstart && this.onstart();
          fire(); fire(); fire();
          this.onend && this.onend();
          for (let i = 1; i <= 20; i++) setTimeout(fire, i * 15);   // late, after the end
        }, 50);
      }
      stop(){ this.onend && this.onend(); }
      abort(){}
    }
    window.SpeechRecognition = IOSRecognition;
    window.webkitSpeechRecognition = IOSRecognition;
  });
  await signedIn(page, 'orbios');
  const sent = [];
  page.on('request', r => { if (r.url().endsWith('/api/message') && r.method() === 'POST') sent.push(r.postDataJSON().text); });
  await page.goto('/app');
  await talkToLune(page);
  await page.click('#rmMic');
  await expect(page.locator('#rmReply')).toHaveText(/^(?!Hi, I'm).{20,}/s, { timeout: 20000 });
  await page.waitForTimeout(500);                                  // past every late result
  await expect(page.locator('#rmYou')).toHaveText('“why do i feel so restless this week”');
  expect(sent.length).toBeGreaterThan(0);
  for (const t of sent) expect(t).toBe('why do i feel so restless this week');
});

test('a personality changes how Lune talks and sounds, and is remembered', async ({ page }) => {
  await page.addInitScript(FAKE_SPEECH);
  const errors = [];
  page.on('pageerror', e => errors.push(e.message));
  await signedIn(page, 'orbreader');
  await page.goto('/app');
  await talkToLune(page);
  await page.click('#rmSetOpen');
  await expect(page.locator('#psReaders button')).toHaveCount(5);
  await page.click('#psReaders [data-k=silas]');
  await expect(page.locator('#psReaders [data-k=silas]')).toHaveAttribute('aria-pressed', 'true');
  // Picking one plays her a sample in the new voice.
  await expect.poll(() => page.evaluate(() => window.__said.join(' '))).toContain("your planet. I'm listening");
  expect(errors).toEqual([]);
  await expect(page.locator('#rmName')).toHaveText('Lune');          // a personality, not a new name
  await page.click('#psDone');
  await page.keyboard.press('Escape');

  await page.reload();
  await go(page, 'chat');
  await page.click('#orbOpen');                                    // the composer's Speak button
  await page.click('#rmSetOpen');
  await expect(page.locator('#psReaders [data-k=silas]')).toHaveAttribute('aria-pressed', 'true');
});

test('her personality decides how Lune talks, typed or out loud, and Lune is counted', async ({ page }) => {
  await page.addInitScript(FAKE_SPEECH);
  await page.addInitScript(() => { window.__heardOnce = true; });
  const asked = [], events = [];
  page.on('request', r => {
    const path = new URL(r.url()).pathname;
    if (path === '/api/message' && r.method() === 'POST') asked.push(r.postDataJSON());
    if (path === '/api/activity' || path === '/e') events.push(...((r.postDataJSON() || {}).events || []));
  });
  await signedIn(page, 'orbmanner');
  await page.goto('/app');
  await talkToLune(page);
  await page.click('#rmSetOpen');
  await page.click('#psReaders [data-k=silas]');
  await page.click('#psTabs [data-t=color]');
  await page.click('#psColor button >> nth=0');                    // a new colour: still Wise
  await expect(page.locator('#psReaders [data-k=silas]')).toHaveAttribute('aria-pressed', 'true');
  await page.click('#psDone');

  await page.click('#rmMic');
  await expect(page.locator('#rmReply')).toHaveText(/^(?!Hi, I'm).{20,}/s, { timeout: 20000 });
  expect(asked.at(-1)).toMatchObject({voice: true, reader: 'silas'});
  expect(asked.at(-1).chat).toBeTruthy();                           // into Lune's chat
  expect(JSON.stringify(asked.at(-1))).not.toContain('Wise');       // a key, never words
  await page.keyboard.press('Escape');

  // Typed in Lune's chat: the same manner.
  await page.fill('#input', 'and what about tomorrow');
  await page.click('#send');
  await expect.poll(() => asked.length).toBe(2);
  expect(asked[1]).toMatchObject({text: 'and what about tomorrow', reader: 'silas', chat: asked[0].chat});
  expect(asked[1].voice).toBeUndefined();

  // @ts-ignore: the page's own Track
  await page.evaluate(() => Track.flush());
  await expect.poll(() => events.map(e => e.name).filter(n => n.startsWith('lune_')).sort().join(' '))
    .toBe('lune_ask lune_chat lune_close lune_open lune_reader lune_voice');
  const by = n => events.find(e => e.name === n).props;
  expect(by('lune_open')).toMatchObject({from: 'chat', value: 'lune'});
  expect(by('lune_reader')).toMatchObject({value: 'silas'});
  expect(by('lune_ask')).toMatchObject({source: 'voice', value: 'silas'});
  expect(by('lune_voice')).toMatchObject({kind: 'device', value: 'silas'});
  expect(by('lune_close')).toMatchObject({count: '1', value: 'silas'});
  expect(JSON.stringify(events)).not.toMatch(/restless|tomorrow/);
});

test('without speech recognition she can type to Lune', async ({ page }) => {
  await page.addInitScript(FAKE_SPEECH);
  await page.addInitScript(() => { delete window.SpeechRecognition; delete window.webkitSpeechRecognition; });
  await signedIn(page, 'orbtype');
  await page.goto('/app');
  await go(page, 'chat');
  await page.click('#orbOpen');
  await expect(page.locator('#rmType')).toBeVisible();
  await page.fill('#rmText', 'what should i focus on today');
  await page.click('#rmType button[type=submit]');
  await expect(page.locator('#rmYou')).toContainText('what should i focus on today');
  await expect(page.locator('#rmReply')).toHaveText(/^(?!Hi, I'm).{20,}/s, { timeout: 20000 });
});

test('her planet: name, surface, colour, rings and moons, from Chats and Settings', async ({ page }) => {
  await page.addInitScript(FAKE_SPEECH);
  await signedIn(page, 'orbname');
  await page.goto('/app');
  await go(page, 'chat');
  await expect(page.locator('#chatQuickRow .qchat').first()).toContainText('Lune');   // first in the one-tap row

  // From the Lune chat's Customize: straight to the sheet, no greeting over it.
  await page.click('#chatQuickRow [data-lune]');
  await page.click('#chatTune');
  await expect(page.locator('#rmSet')).toBeVisible();
  expect(await page.evaluate(() => window.__said.filter(t => /your planet/.test(t)).length)).toBe(0);
  await page.fill('#psName', 'Selene');
  await expect(page.locator('#rmName')).toHaveText('Selene');
  // The planet stays in view above the sheet while it is changed.
  await expect(page.locator('#rmOrb .lp')).toBeInViewport();
  const lp = page.locator('#rmOrb .lp');
  await expect(lp).toHaveAttribute('data-surface', 'ocean');        // Pisces: water
  await expect(lp).toHaveAttribute('data-rings', 'none');
  await page.click('#psSurface [data-v=gas]');
  await expect(lp).toHaveAttribute('data-surface', 'gas');
  const tab = t => page.click(`#psTabs [data-t=${t}]`);
  await tab('rings');
  await expect(page.locator('#psRing')).toBeHidden();                  // no rings, no ring colour
  await page.click('#psRings [data-v=double]');
  await page.click('#psMoons [data-v="2"]');
  await expect(lp).toHaveAttribute('data-rings', 'double');
  await expect(lp).toHaveAttribute('data-moons', '2');
  await expect(page.locator('#rmOrb .lp-moon.m2')).toBeVisible();
  await page.click('#psRing [data-v="#C9A6FF"]');
  await page.fill('#psTilt', '20');
  await expect(lp).toHaveAttribute('style', /--tilt:20deg/);
  await expect(lp).toHaveAttribute('style', /--ring:#C9A6FF/);
  await tab('color');
  // A hue slider, not the system colour picker: that one never opens inside the iPhone app.
  await expect(page.locator('#psColorOwn')).toHaveAttribute('type', 'range');
  await page.fill('#psColorOwn', '170');
  await expect(lp).toHaveAttribute('style', /--h:170;/);
  await page.click('#psColor [data-v="40"]');
  await expect(lp).toHaveAttribute('style', /--h:40;/);
  // All four tabs are on screen at once.
  const tabs = await page.locator('#psTabs button').evaluateAll(bs => bs.map(b => b.getBoundingClientRect().right));
  expect(tabs).toHaveLength(4);
  expect(Math.max(...tabs)).toBeLessThanOrEqual(await page.evaluate(() => innerWidth));
  await expectNoHorizontalOverflow(page);
  await page.click('#psDone');                                     // back in her chat, not left in the room
  await expect(page.locator('#room')).toBeHidden();
  await expect(page.locator('#chatHeadTitle')).toHaveText('Selene');
  await expect(page.locator('#chatHeadStack .lp')).toHaveAttribute('data-rings', 'double');

  // Remembered; the composer names her; Settings has the same way in.
  await page.reload();
  await go(page, 'chat');
  await expect(page.locator('#orbOpen')).toHaveAttribute('aria-label', 'Talk to Selene out loud');
  await expect(page.locator('#chatQuickRow [data-lune]')).toContainText('Selene');
  await go(page, 'settings');
  await expect(page.locator('#psSum')).toContainText('Selene');
  await page.click('#psCustom');
  await expect(page.locator('#psName')).toHaveValue('Selene');
  await expect(page.locator('#rmOrb .lp')).toHaveAttribute('data-surface', 'gas');

  // Back to my sign: the look follows her Sun again; the name stays hers.
  await page.click('#psReset');
  await expect(page.locator('#rmOrb .lp')).toHaveAttribute('data-surface', 'ocean');
  await expect(page.locator('#rmOrb .lp')).toHaveAttribute('data-rings', 'none');
  await expect(page.locator('#psName')).toHaveValue('Selene');
  await page.click('#psDone');
  await expect(page.locator('#room')).toBeHidden();
  await expectNoHorizontalOverflow(page);
});

test('Lune is pinned first in Chats, with one chat however often she is opened', async ({ page }) => {
  await signedIn(page, 'orbpin');
  await page.goto('/app');
  await go(page, 'chat');
  await page.click('#chatStrip');
  await expect(page.locator('#chatList .chatrow').first()).toHaveClass(/lunerow/);
  await page.click('#chatList .lunerow');
  await expect(page.locator('.lunehero .ch-asks button')).toHaveCount(4);
  await expect(page.locator('#chatDel')).toBeHidden();
  await page.click('#chatBack');
  await page.click('#chatList .lunerow');
  await page.click('#chatBack');
  const r = await (await page.request.get('/api/chats')).json();
  expect(r.chats.filter(c => c.kind === 'lune')).toHaveLength(1);
});

test('words the glossary underlines stay in her answer, on screen and out loud', async ({ page }) => {
  // A reply that streams like the model's: the words first, "done" a moment
  // later, so the chat bubble has been through the glossary (which turns
  // "Pluto" and "Mars" into buttons) before the room reads its final text.
  await page.addInitScript(FAKE_SPEECH);
  await page.addInitScript(() => {
    const real = window.fetch;
    window.fetch = (url, init) => {
      if (!String(url).includes('/api/message')) return real(url, init);
      const enc = new TextEncoder();
      const sse = (ev, d) => enc.encode(`event: ${ev}\ndata: ${JSON.stringify(d)}\n\n`);
      const body = new ReadableStream({
        async start(c){
          c.enqueue(sse('meta', {band: 'mid', score: 50, tier: 'green'}));
          c.enqueue(sse('delta', {t: 'Pluto, the slow planet of big change, is sitting right on your Mars today. '}));
          c.enqueue(sse('delta', {t: 'Read it twice before you hit send.'}));
          await new Promise(r => setTimeout(r, 600));
          c.enqueue(sse('done', {tier: 'green', id: 'test1'}));
          c.close();
        },
      });
      return Promise.resolve(new Response(body, {headers: {'Content-Type': 'text/event-stream'}}));
    };
  });
  await signedIn(page, 'orbgloss');
  await page.goto('/app');
  await talkToLune(page);
  await page.click('#rmMic');
  await expect(page.locator('#rmReply')).toContainText('Read it twice', { timeout: 20000 });
  await page.waitForTimeout(1200);                                // past "done" and the glossary sweep
  await expect(page.locator('#rmReply')).toContainText('Pluto, the slow planet of big change, is sitting right on your Mars today.');
  // Every line she spoke that carries the sentence carries its planets too.
  const said = await page.evaluate(() => window.__said);
  const lines = said.filter(s => s.includes('slow planet'));
  expect(lines.length).toBeGreaterThan(0);
  for (const s of lines) { expect(s).toContain('Pluto'); expect(s).toContain('Mars'); }
});

/* ---- ElevenLabs, her studio voice: asked for by name, before the first word ---- */

// The server as it is with a studio key: it offers the voices, and remembers her answer.
async function studioServer(page){
  const s = { ok: null, spoken: [], refused: 0 };
  await page.route('**/api/psychic/voices', r => r.fulfill({ json: {
    available: true, enabled: s.ok === true, asked: s.ok !== null,
    voices: ['lune', 'oracle', 'juniper', 'silas', 'orion'].map(key => ({ key, label: key, blurb: 'a voice' })) } }));
  await page.route('**/api/psychic/consent', r => { s.ok = r.request().postDataJSON().ok;
    return r.fulfill({ json: { ok: true, enabled: s.ok } }); });
  await page.route('**/api/psychic/speak', r => {
    if (!s.ok) { s.refused++; return r.fulfill({ status: 403, json: { detail: 'no' } }); }
    s.spoken.push(r.request().postDataJSON().text);
    // 0.05 s of silence, 8 kHz mono WAV
    const n = 400, b = Buffer.alloc(44 + n, 128);
    b.write('RIFF', 0); b.writeUInt32LE(36 + n, 4); b.write('WAVEfmt ', 8); b.writeUInt32LE(16, 16); b.writeUInt16LE(1, 20);
    b.writeUInt16LE(1, 22); b.writeUInt32LE(8000, 24); b.writeUInt32LE(8000, 28); b.writeUInt16LE(1, 32); b.writeUInt16LE(8, 34);
    b.write('data', 36); b.writeUInt32LE(n, 40);
    return r.fulfill({ contentType: 'audio/wav', body: b });
  });
  return s;
}

test('the studio voice is asked for first; a no keeps every word on the device', async ({ page }) => {
  await page.addInitScript(FAKE_SPEECH);
  await page.addInitScript(() => { window.__heardOnce = true; });
  const s = await studioServer(page);
  await signedIn(page, 'orbno');
  await page.goto('/app');
  await talkToLune(page);
  await expect(page.locator('#rmAsk')).toBeVisible();
  await expect(page.locator('#rmAsk')).toContainText('ElevenLabs');
  await expect(page.locator('#rmReply')).toHaveText('');                 // not a word before the answer
  await expectNoHorizontalOverflow(page);
  for (const b of ['#rmAskYes', '#rmAskNo']) await expect(page.locator(b)).toBeInViewport();

  // Closed without answering: not an answer, so it is asked again.
  await page.keyboard.press('Escape');
  await expect(page.locator('#room')).toBeHidden();
  await page.click('.lunehero [data-talk]');
  await page.click('#rmAskNo');
  await expect(page.locator('#rmAsk')).toBeHidden();
  await expect(page.locator('#rmReply')).toContainText("I'm Lune, your planet");
  await page.click('#rmMic');
  await expect(page.locator('#rmReply')).toHaveText(/^(?!Hi, I'm).{20,}/s, { timeout: 20000 });
  await expect.poll(() => page.evaluate(() => window.__said.length)).toBeGreaterThan(1);
  expect(s.ok).toBe(false);
  expect(s.spoken.length + s.refused).toBe(0);
  await page.keyboard.press('Escape');
  await page.reload();
  await go(page, 'chat');
  await page.click('#orbOpen');
  await expect(page.locator('#rmReply')).toContainText("I'm Lune, your planet");   // asked once
  await expect(page.locator('#rmAsk')).toBeHidden();
});

test('a yes uses the studio voice, never for a crisis reply, and can be taken back', async ({ page }) => {
  await page.addInitScript(FAKE_SPEECH);
  await page.addInitScript(() => { window.__heardOnce = true; });
  const s = await studioServer(page);
  await signedIn(page, 'orbyes');
  await page.goto('/app');
  await talkToLune(page);
  await page.click('#rmAskYes');
  await expect.poll(() => s.spoken.join(' ')).toContain("Hi, I'm Lune, your planet.");

  // Out loud, a crisis reply: this device reads it, and none of it is sent.
  await page.click('#rmKeys');
  const before = s.spoken.length;
  await page.fill('#rmText', 'I want to kill myself');
  await page.click('#rmType button[type=submit]');
  await expect(page.locator('#rmReply')).toHaveClass(/crisis/, { timeout: 20000 });
  await expect.poll(() => page.evaluate(() => window.__said.join(' ').length)).toBeGreaterThan(20);
  expect(s.spoken.length).toBe(before);
  expect(s.refused).toBe(0);

  // Voice settings: off means off, at once.
  await page.click('#rmSetOpen');
  await page.click('#psTabs [data-t=voice]');
  await expect(page.locator('#psStudio')).toBeChecked();
  await page.uncheck('#psStudio');
  await expect.poll(() => s.ok).toBe(false);
  await expect(page.locator('#psVoice')).not.toContainText('a voice');
  await page.click('#psTest');
  await expect.poll(() => page.evaluate(() => window.__said.join(' '))).toContain("your planet. I'm listening");
  expect(s.spoken.length).toBe(before);
  expect(s.refused).toBe(0);
});
