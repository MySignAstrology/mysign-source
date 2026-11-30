// The sky band: the whole zodiac as one line under the header, with the Sun,
// the Moon and the planets drawn where they are right now (/api/sky/now, the
// same Swiss Ephemeris positions as the readings). The Sun sits in the middle.
// Tap it for the positions in words.
//
// Loaded after the app's main script and uses its helpers ($, esc, sheet,
// SIGN, PLANET, T). Purely an addition: if anything here fails, the band stays
// hidden and nothing else changes.
(() => {
  const band = document.getElementById('skyBand');
  if (!band) return;
  const SIGNS = Object.keys(SIGN);
  const W = 360, LINE = 42;
  let sky = null;

  const norm = d => ((d % 360) + 360) % 360;
  const signOf = lon => SIGNS[Math.floor(norm(lon) / 30)];
  const degOf = lon => Math.floor(norm(lon) % 30);
  const g = s => s + T;   // text-style glyph, never an emoji

  function draw(){
    const sun = sky.bodies.find(b => b.name === 'Sun');
    const moon = sky.bodies.find(b => b.name === 'Moon');
    const off = 180 - sun.lon;                  // the Sun at the centre
    const x = lon => norm(lon + off) * W / 360;
    let s = '';
    // the ecliptic, its 10° ticks, and the twelve signs
    s += `<line x1="0" y1="${LINE}" x2="${W}" y2="${LINE}" class="ecl"/>`;
    for (let d = 0; d < 360; d += 10) {
      const big = d % 30 === 0, xx = x(d);
      s += `<line x1="${xx.toFixed(1)}" y1="${LINE - (big ? 5 : 2)}" x2="${xx.toFixed(1)}" y2="${LINE + (big ? 5 : 2)}" class="${big ? 'tk big' : 'tk'}"/>`;
    }
    SIGNS.forEach((n, i) => {
      const xx = x(i * 30 + 15), here = signOf(moon.lon) === n ? ' moon' : signOf(sun.lon) === n ? ' sun' : '';
      s += `<text x="${xx.toFixed(1)}" y="${LINE + 17}" class="sg${here}">${g(SIGN[n])}</text>`;
    });
    // the bodies: a dot on the line, the glyph above it, lifted a row when two are close
    const rows = [];
    [...sky.bodies].sort((a, b) => x(a.lon) - x(b.lon)).forEach(b => {
      const xx = x(b.lon);
      let r = 0;
      while ((rows[r] || []).some(p => Math.abs(p - xx) < 12)) r++;
      (rows[r] = rows[r] || []).push(xx);
      const y = LINE - 10 - r * 13, cls = b.name.toLowerCase();
      if (b.name === 'Sun') s += `<circle cx="${xx.toFixed(1)}" cy="${LINE}" r="11" class="halo"/>`;
      s += `<circle cx="${xx.toFixed(1)}" cy="${LINE}" r="${b.name === 'Sun' ? 4.2 : b.name === 'Moon' ? 3.4 : 2.1}" class="pt ${cls}"/>`;
      s += `<text x="${xx.toFixed(1)}" y="${y}" class="pg ${cls}${b.retrograde ? ' rx' : ''}">${g(PLANET[b.name])}</text>`;
    });
    band.querySelector('svg').innerHTML = s;
    const rx = sky.bodies.filter(b => b.retrograde && ['Mercury', 'Venus', 'Mars'].includes(b.name)).map(b => b.name);
    band.querySelector('.cap').innerHTML =
      `<b>The sky now</b> · ${g(PLANET.Moon)} Moon ${degOf(moon.lon)}° ${esc(signOf(moon.lon))}` +
      (rx.length ? ` · <i>${esc(rx.join(' & '))} retrograde</i>` : ` · ${g(PLANET.Sun)} Sun ${degOf(sun.lon)}° ${esc(signOf(sun.lon))}`);
    band.setAttribute('aria-label', `The sky right now. Moon ${degOf(moon.lon)} degrees ${signOf(moon.lon)}, Sun ${degOf(sun.lon)} degrees ${signOf(sun.lon)}` +
      (rx.length ? `, ${rx.join(' and ')} retrograde` : '') + '. Tap for every planet.');
    band.hidden = false;
  }

  async function load(){
    try {
      const r = await fetch('/api/sky/now', {credentials: 'same-origin'});
      if (!r.ok) return;
      sky = await r.json();
      if (sky && (sky.bodies || []).some(b => b.name === 'Sun') && sky.bodies.some(b => b.name === 'Moon')) draw();
    } catch (e) { /* offline: the band simply stays as it was */ }
  }

  band.addEventListener('click', async () => {
    if (!sky) return;
    const body = sky.bodies.map(b => `${g(PLANET[b.name])}  ${b.name}  ${b.label}${b.retrograde ? '  (retrograde)' : ''}`).join('\n') +
      '\n\nThe same positions your readings use, checked against NASA JPL to within one arcsecond.';
    const chat = document.getElementById('tabChat');
    const signedIn = chat && chat.offsetParent !== null;
    const ok = await sheet({title: 'The sky right now', body, ok: signedIn ? 'What does it mean for me?' : 'Close', cancel: 'Close'});
    if (ok && signedIn) {
      chat.click();
      const box = document.getElementById('input');
      if (box) { box.value = 'What does the sky right now mean for me?'; box.dispatchEvent(new Event('input', {bubbles: true})); box.focus(); }
    }
  });

  load();
  setInterval(load, 10 * 60 * 1000);
  document.addEventListener('visibilitychange', () => { if (!document.hidden) load(); });
})();
