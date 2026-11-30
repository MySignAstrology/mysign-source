// Sparkles on the writing: tiny four-point stars (the star from our logo) that
// twinkle in and out around the emphasised word of each headline ("Maya",
// "Alex", "them"), and one that glints at the end of today's line.
//
// Decoration only: the stars are aria-hidden, each lit for under a second, and
// none are added for anyone who asked for reduced motion.
// The app redraws its headlines often, so a MutationObserver dresses new ones.
(() => {
  if (matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  const STAR = 'M12 0C12.5 9.2 14.8 11.5 24 12C14.8 12.5 12.5 14.8 12 24C11.5 14.8 9.2 12.5 0 12C9.2 11.5 11.5 9.2 12 0Z';
  const WORDS = '.hero em,.greet h1 em,.mhead em,.rd-name em,.pl-hero h2 em,h1 em,h2 em';
  const LINE = '.oneline blockquote';
  const TONES = ['#FFFFFF', '#F6E8CC', '#CFE1F8'];
    // Glints catch the tops of the letters, the way light catches engraved type,
  // plus one just past the end of the word. Nothing goes above the word, where a
  // multi-line headline has the line before it.
  const SPOTS = [[0.1, 0.16], [0.42, 0.1], [0.74, 0.14], [0.96, 0.08], [1.1, 0.48], [0.3, 0.8]];

  const star = (size, tone, x, y, dur, delay) =>
    `<svg class="spk" viewBox="0 0 24 24" aria-hidden="true" focusable="false" style="--s:${size}px;--x:${x};--y:${y};--d:${dur}s;--w:${delay}s;color:${tone}"><path d="${STAR}"/></svg>`;

  function dressWord(el){
    if (el.dataset.spk) return;
    el.dataset.spk = '1';
    el.classList.add('sparkly');
    const n = 4;
    const spots = [...SPOTS].sort(() => Math.random() - 0.5).slice(0, n);
    // one holder, laid over the word and placed first, so the stars can never
    // start a line of their own (loose absolute stars at the end of a word did)
    el.insertAdjacentHTML('afterbegin', '<span class="spk-box" aria-hidden="true">' + spots.map(([x, y], i) =>
      star(11 + Math.round(Math.random() * 8), TONES[i % TONES.length], x, y,
           (2.8 + Math.random() * 2).toFixed(2), (Math.random() * 2.4 + i * 0.55).toFixed(2))).join('') + '</span>');
  }

  function dressLine(el){
    if (el.dataset.spk || !el.textContent.trim()) return;
    el.dataset.spk = '1';
    el.insertAdjacentHTML('beforeend', `<span class="spk-end" aria-hidden="true">${star(17, '#FFFFFF', 0, 0, 4.2, 1.2)}</span>`);
  }

  function scan(root){
    if (!root.querySelectorAll) return;
    root.querySelectorAll(WORDS).forEach(dressWord);
    root.querySelectorAll(LINE).forEach(dressLine);
  }

  scan(document);
  new MutationObserver(list => {
    for (const m of list) for (const n of m.addedNodes) {
      if (n.nodeType !== 1 || (n.classList && (n.classList.contains('spk') || n.classList.contains('spk-end') || n.classList.contains('spk-box')))) continue;
      if (n.matches && n.matches(WORDS)) dressWord(n);
      else if (n.matches && n.matches(LINE)) dressLine(n);
      scan(n);
      // headlines filled by innerHTML/textContent arrive as text nodes under the heading
      const h = n.closest && n.closest(LINE); if (h) dressLine(h);
    }
    // a line filled (or refilled) with text after load: give it its star
    document.querySelectorAll(LINE).forEach(el => { if (!el.querySelector('.spk-end')) { delete el.dataset.spk; dressLine(el); } });
    document.querySelectorAll(WORDS).forEach(el => { if (el.dataset.spk && !el.querySelector('.spk')) { delete el.dataset.spk; dressWord(el); } });
  }).observe(document.body, {childList: true, subtree: true});
})();
