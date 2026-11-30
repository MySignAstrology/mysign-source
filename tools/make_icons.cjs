// Render every My Sign icon from the master SVGs in brand/. Run once; the PNGs are committed.
//
//   npm install && node tools/make_icons.cjs
//
// The logo is "Conjunction" (chosen 2026-11-30): our four-point star at the centre
// of an orbit, with two planets on it, you and them. brand/mark-conjunction.svg is
// the bare mark (headers, favicons); brand/appicon-conjunction.svg is the full-bleed
// icon (iOS rounds the corners itself); the -maskable one keeps the mark inside
// Android's 80% safe circle.
const fs = require('fs');
const path = require('path');
let chromium;
try { ({ chromium } = require('@playwright/test')); } catch { ({ chromium } = require('playwright')); }

const ROOT = path.join(__dirname, '..');
const brand = f => fs.readFileSync(path.join(ROOT, 'brand', f), 'utf8');
const ICON = brand('appicon-conjunction.svg'), MASKABLE = brand('appicon-conjunction-maskable.svg');

const OUT = [
  [ICON, 1024, 'native/ios/App/App/Assets.xcassets/AppIcon.appiconset/AppIcon-512@2x.png'],
  [ICON, 1024, 'brand/appicon-1024.png'],
  [ICON, 1024, 'brand/avatar-1024.png'],
  [ICON, 180, 'brand/appicon-180.png'],
  [ICON, 180, 'app/static/icons/apple-touch-icon.png'],
  [ICON, 192, 'app/static/icons/icon-192.png'],
  [ICON, 512, 'app/static/icons/icon-512.png'],
  [MASKABLE, 512, 'app/static/icons/maskable-512.png'],
];

(async () => {
  const browser = await chromium.launch({ channel: process.env.PW_CHANNEL || undefined });
  for (const [svg, size, out] of OUT) {
    // Chrome won't lay out a window much under 500px, so draw at 1024 and scale the pixels.
    const page = await browser.newPage({ viewport: { width: 1024, height: 1024 }, deviceScaleFactor: size / 1024 });
    const sized = svg.replace(/width="\d+" height="\d+"/, 'width="1024" height="1024"');
    await page.setContent(`<html><body style="margin:0">${sized}</body></html>`);
    await page.screenshot({ path: path.join(ROOT, out), clip: { x: 0, y: 0, width: 1024, height: 1024 } });
    await page.close();
    console.log(size, out);
  }
  await browser.close();
})().catch(e => { console.error(e); process.exit(1); });
