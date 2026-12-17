
(() => {
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const store = {
    get(k) { try { return localStorage.getItem(k); } catch (e) { return null; } },
    set(k, v) { try { localStorage.setItem(k, v); } catch (e) {} }
  };
  const root = document.documentElement;
  const deckName = root.dataset.deck;
  const words = JSON.parse($('#words').textContent);
  const reduced = matchMedia('(prefers-reduced-motion: reduce)').matches;
  // Two decks: the talk and its references, swapped by the References button (D).
  const decks = { main: $$('[data-deck="main"] > .slide'), refs: $$('[data-deck="refs"] > .slide') };
  const at = { main: 0, refs: 0 };
  let deck = 'main';
  const lang = () => root.dataset.lang === 'pt' ? 'pt' : 'en';
  const W = k => words[lang()][k];
  const cur = () => decks[deck][at[deck]];
  // A follower (#1760, the portal's /p/<code>): the step comes only from the page that hosts the deck (a `nereus-goto`
  // event); the controls that change it are hidden and its keys do nothing. A−/A+, the theme, the language and the
  // motion stay, each kept on this device.
  const follow = root.dataset.mode === 'follow';
  // A hosted deck (#1761): a follower, or the speaker's deck in the portal's Present tab (data-mode="drive", every control
  // kept). The page that hosts it sets the step: it never starts from the hash or this browser's memory, nor writes them.
  const hosted = follow || root.dataset.mode === 'drive';
  // Motion: on, a terminal types and its output runs; off (an older phone), each unit appears at once, in the same order.
  // `jumping` is a move to a step that is not the next one: it never animates.
  let motion = store.get('deck.motion') ? store.get('deck.motion') === 'on' : !reduced;
  let jumping = false;
  const animate = () => motion && !jumping;
  // The steps of the main deck: each slide at its start and after each of its units (`data-units`, see the renderer).
  const units = s => Number(s.dataset.units) || 0;
  const bases = [];
  let steps = 0;
  decks.main.forEach(s => { bases.push(steps); steps += units(s) + 1; });

  function show() {
    Object.values(decks).flat().forEach(s => s.classList.remove('on'));
    const s = cur();
    s.classList.add('on');
    window.scrollTo(0, 0);
    $('#num').textContent = (deck === 'refs' ? 'R' : '') + (at[deck] + 1) + '/' + decks[deck].length;
    $('#dk').textContent = deck === 'refs' ? W('referenceDeck') : W('title');
    $('#refsBtn').textContent = deck === 'refs' ? W('back') : W('references');
    $('#notesBtn').textContent = W('notes');
    if (!hosted) {
      store.set('deck.' + deckName + '.slide', s.id);
      try { history.replaceState(null, '', '#' + s.id); } catch (e) {}
    }
    if ($('#np').classList.contains('open')) fillNotes();
    if ($('#ix').classList.contains('open')) fillIndex();
    keepRoom();
    report();
  }
  function go(d) {
    const o = at[deck];
    at[deck] = Math.max(0, Math.min(decks[deck].length - 1, o + d));
    if (at[deck] !== o) restart();
    show();
  }
  // The deck on screen first: a slide may share its name with one of the other deck (a `references` slide).
  function find(id) {
    for (const k of [deck, ...Object.keys(decks).filter(k => k !== deck)]) { const i = decks[k].findIndex(s => s.id === id); if (i >= 0) return [k, i]; }
    return null;
  }
  function goTo(id) {
    const f = find(id);
    if (!f) return;
    [deck, at[f[0]]] = [f[0], f[1]];
    restart();
    show();
  }
  function swapDeck() { if (!decks.refs.length) return; deck = deck === 'main' ? 'refs' : 'main'; restart(); show(); }
  function home() { deck = 'main'; at.main = 0; restart(); show(); }

  // Language: every slide has <div lang="en"> and <div lang="pt">; the deck opens in English.
  // The slide keeps its place: the units revealed in one language are revealed in the other.
  function setLang(l) {
    const done = root.dataset.lang ? position() : 0;
    root.dataset.lang = l;
    root.lang = l === 'pt' ? 'pt-BR' : 'en';
    $('#langBtn').setAttribute('aria-label', l === 'pt' ? 'Idioma: português' : 'Language: English');
    store.set('deck.lang', l);
    replay(done);
    show();
  }

  // Theme: auto follows the system until the button is used; then it swaps light and dark,
  // from the theme on screen. The state lives in memory, since storage may be blocked.
  const dark = matchMedia('(prefers-color-scheme: dark)');
  let theme = 'auto';
  const shown = () => theme === 'auto' ? (dark.matches ? 'dark' : 'light') : theme;
  function setTheme(t) {
    theme = t;
    if (t === 'auto') delete root.dataset.theme; else root.dataset.theme = t;
    $('#themeBtn').textContent = { auto: '◐', light: '☼', dark: '☾' }[t];
    $('#themeBtn').title = 'Theme: ' + t;
    store.set('deck.theme', t);
  }

  // Steps: the items of the language on screen, revealed in turn; the previous one dims.
  const inLang = el => { const l = el.closest('[lang]'); return !l || l === root || l.lang === lang(); };
  const items = s => $$('.st', s).filter(inLang);
  function keepInView(el) {
    if (el.getBoundingClientRect().bottom > innerHeight - 70) el.scrollIntoView({ block: 'nearest', behavior: reduced ? 'auto' : 'smooth' });
  }
  function fwd() { forward(); report(); }
  function back() { backward(); report(); }
  // One step: the next item, else the next terminal step, else the next diagram part, else the next slide.
  function forward() {
    const s = cur();
    const list = items(s);
    const next = list.find(x => !x.classList.contains('on'));
    if (next) { list.forEach(x => x.classList.remove('cur')); next.classList.add('on', 'cur'); keepInView(next); return; }
    for (const t of $$('.term', s).filter(inLang)) if (termStep(t)) { keepInView(t); return; }
    for (const d of $$('.diagram', s).filter(inLang)) if (revealPart(d)) return;
    go(1);
  }
  // The units revealed on the slide on screen; the step is the slide's first step plus them (none on the reference deck).
  function position() {
    const s = cur();
    return items(s).filter(x => x.classList.contains('on')).length
      + $$('.term', s).filter(inLang).reduce((n, t) => n + (t._u || 0), 0)
      + $$('.diagram', s).filter(inLang).reduce((n, d) => n + (d._next || 0), 0);
  }
  const stepNow = () => deck === 'main' ? bases[at.main] + position() : null;
  // Every move of the deck tells the page that hosts it (#1761, the speaker's screen drives the Session): `nereus-step`.
  let told = null;
  function report() {
    if (jumping) return;
    const n = stepNow();
    if (n === null || n === told) return;
    told = n;
    document.dispatchEvent(new CustomEvent('nereus-step', { detail: { step: n, steps } }));
  }
  // Ends what still animates on the slide (a command typing, an output running), as a press during it does.
  function settle() {
    for (const t of $$('.term', cur())) if (t._phase === 'typing' || t._phase === 'output') termStep(t);
  }
  // The slide from its start, its first `done` units revealed at once.
  function replay(done) {
    jumping = true;
    restart();
    for (let i = 0; i < done; i++) fwd();
    jumping = false;
  }
  // To step n of the main deck: the next one animates as a press would; any other is reached at once.
  function goStep(n) {
    if (!Number.isInteger(n) || n < 0 || n >= steps) return;
    const now = stepNow();
    if (n === now) return;
    if (n === now + 1) { settle(); fwd(); report(); return; }
    let i = bases.length - 1;
    while (bases[i] > n) i--;
    deck = 'main';
    at.main = i;
    replay(n - bases[i]);
    show();
  }
  document.addEventListener('nereus-goto', e => goStep(e.detail && e.detail.step));
  // A slide at its start: no item on, every terminal before its first command, every diagram before its first part.
  const atStart = s => !items(s).some(x => x.classList.contains('on'))
    && $$('.term', s).every(t => t._i === 0 && t._phase === 'idle')
    && $$('.diagram', s).every(d => !d._next);
  // One step back: the last item, else the slide to its start, else the previous slide.
  function backward() {
    const s = cur();
    if (atStart(s)) { go(-1); return; }
    const on = items(s).filter(x => x.classList.contains('on'));
    if (!on.length) { restart(); return; }
    on[on.length - 1].classList.remove('on', 'cur');
    if (on.length > 1) on[on.length - 2].classList.add('cur');
  }
  function restart() {
    const s = cur();
    s.classList.remove('clr');
    $$('.st', s).forEach(x => x.classList.remove('on', 'cur'));
    $$('.term', s).forEach(resetTerm);
    $$('.diagram', s).forEach(resetDiagram);
    report();
  }
  function clearAll() { cur().classList.add('clr'); }

  // Terminal: blinking prompt, the command typed, the ⏎ key, then the output line by line.
  const SKIP = '.t-ps, .t-c';
  function prepCmd(t, g) {
    g.classList.remove('wait');
    const walker = document.createTreeWalker(g, NodeFilter.SHOW_TEXT);
    const nodes = [];
    while (walker.nextNode()) {
      const n = walker.currentNode;
      if (n.parentElement.closest(SKIP)) continue;
      nodes.push([n, n.data]);
      n.data = '';
    }
    t._nodes = nodes;
    const caret = document.createElement('span');
    caret.className = 'caret'; caret.textContent = '▌';
    const ps = g.querySelector('.t-ps');
    ps.parentNode.insertBefore(caret, ps.nextSibling);
    t._caret = caret;
    t._phase = 'idle';
  }
  function finishTyping(t) {
    t._run++;
    t._nodes.forEach(([n, s]) => { n.data = s; });
    const last = t._nodes[t._nodes.length - 1];
    if (last) last[0].parentNode.insertBefore(t._caret, last[0].nextSibling);
    const key = document.createElement('button');
    key.type = 'button'; key.className = 'key'; key.textContent = '⏎'; key.setAttribute('aria-label', 'Run');
    key.addEventListener('click', e => { e.stopPropagation(); termStep(t); report(); });
    t._caret.after(key);
    t._key = key;
    t._phase = 'typed';
  }
  function type(t) {
    t._phase = 'typing';
    if (!animate()) { finishTyping(t); return; }
    const run = ++t._run;
    let i = 0, j = 0;
    const tick = () => {
      if (run !== t._run) return;
      while (i < t._nodes.length && j >= t._nodes[i][1].length) { i++; j = 0; }
      if (i >= t._nodes.length) { finishTyping(t); return; }
      const [n, s] = t._nodes[i];
      n.data = s.slice(0, ++j);
      n.parentNode.insertBefore(t._caret, n.nextSibling);
      setTimeout(tick, 28);
    };
    tick();
  }
  // `stepwise` (#1456): one output line per step; a blank line goes with the next one.
  function outputLine(t) {
    while (t._k < t._lines.length) {
      const l = t._lines[t._k++];
      l.classList.remove('wait'); l.classList.add('fresh');
      if (l.textContent.trim()) break;
    }
    // Only blank lines left (the gap before the next command): they go with the last line.
    if (t._lines.slice(t._k).every(l => !l.textContent.trim())) {
      t._lines.slice(t._k).forEach(l => l.classList.remove('wait'));
      t._k = t._lines.length;
    }
    if (t._k >= t._lines.length) nextCmd(t);
  }
  function showOutput(t, g) {
    if (g.dataset.stepwise) { t._phase = 'lines'; g.classList.remove('wait'); t._lines = $$('.ln', g); t._k = 0; outputLine(t); return; }
    t._phase = 'output';
    g.classList.remove('wait');
    const lines = $$('.ln', g);
    if (!animate()) { lines.forEach(l => l.classList.remove('wait')); nextCmd(t); return; }
    const run = ++t._run;
    let k = 0;
    const tick = () => {
      if (run !== t._run) return;
      if (k >= lines.length) { nextCmd(t); return; }
      lines[k].classList.remove('wait');
      lines[k].classList.add('fresh');
      k++;
      setTimeout(tick, 160);
    };
    tick();
  }
  function nextCmd(t) {
    t._i++;
    const g = t._groups[t._i];
    if (g && g.classList.contains('cmd')) prepCmd(t, g);
    else t._phase = 'done';
  }
  function termStep(t) {
    switch (t._phase) {
      case 'idle': t._u++; type(t); return true;
      case 'lines': t._u++; outputLine(t); return true;
      case 'typing': finishTyping(t); return true;
      case 'typed': {
        t._u++;
        t._key.remove(); t._caret.remove();
        t._i++;
        const g = t._groups[t._i];
        if (g && g.classList.contains('out')) showOutput(t, g); else { t._i--; nextCmd(t); }
        return true;
      }
      case 'output': {
        t._run++;
        $$('.ln.wait', t._groups[t._i]).forEach(l => { l.classList.remove('wait'); l.classList.add('fresh'); });
        nextCmd(t);
        return true;
      }
      default: return false;
    }
  }
  function resetTerm(t) {
    const pre = $('pre', t);
    if (t._orig === undefined) t._orig = pre.innerHTML;
    t._run = (t._run || 0) + 1;
    pre.innerHTML = t._orig;
    t._groups = $$(':scope > .grp', pre);
    t._groups.forEach(g => g.classList.add('wait'));
    $$('.out .ln', pre).forEach(l => l.classList.add('wait'));
    t._i = 0;
    t._u = 0;
    prepCmd(t, t._groups[0]);
  }

  // Diagram: `reveal` parts appear one per step; earlier ones dim unless `accumulate`.
  function partsOf(d, name) { return $$('g[data-part]', d).filter(g => g.dataset.part === name || g.dataset.part.startsWith(name + '.')); }
  function resetDiagram(d) {
    d._next = 0;
    JSON.parse(d.dataset.reveal || '[]').forEach(p => partsOf(d, p).forEach(g => { g.classList.add('part-hidden'); g.classList.remove('part-dim'); }));
  }
  function revealPart(d) {
    const order = JSON.parse(d.dataset.reveal || '[]');
    if (d._next >= order.length) return false;
    if (!d.dataset.accumulate && d._next > 0) partsOf(d, order[d._next - 1]).forEach(g => g.classList.add('part-dim'));
    partsOf(d, order[d._next]).forEach(g => g.classList.remove('part-hidden'));
    d._next++;
    return true;
  }

  // Show a reference to the room (#1875): on the speaker's deck in the portal, each source's slide has a button under its QR
  // code. A press asks the host (`nereus-share` {url, on}); the host answers with `nereus-shared` {url} (the source on the
  // projector now, or null), which sets the label and aria-pressed. The ask is dropped, and the host told, when the slide
  // of the source leaves the screen: the speaker moved on or left the references.
  let shared = null;
  const roomBtns = $$('.room button');
  function room(url, on) {
    shared = on ? url : null;
    marked();
  }
  function marked() {
    roomBtns.forEach(b => {
      const on = b.dataset.share === shared;
      b.setAttribute('aria-pressed', String(on));
      b.textContent = W(on ? 'hideRoom' : 'showRoom');
    });
  }
  roomBtns.forEach(b => b.addEventListener('click', () => {
    const on = shared !== b.dataset.share;
    room(b.dataset.share, on);
    document.dispatchEvent(new CustomEvent('nereus-share', { detail: { url: b.dataset.share, on } }));
  }));
  document.addEventListener('nereus-shared', e => {
    const u = e.detail && typeof e.detail.url === 'string' ? e.detail.url : null;
    shared = roomBtns.some(b => b.dataset.share === u) ? u : null;
    marked();
  });
  // Called by show(): drops the ask when the slide on screen is not the shared source's.
  function keepRoom() {
    if (shared !== null && !$$('.room button', cur()).some(b => b.dataset.share === shared)) {
      const url = shared;
      room(url, false);
      document.dispatchEvent(new CustomEvent('nereus-share', { detail: { url, on: false } }));
    }
    marked();
  }

  // QR codes: each lives once, on its reference's slide; every other button copies it.
  const qrOf = u => { const b = $$('.qb').find(x => x.dataset.u === u && x.firstElementChild); return b ? b.innerHTML : ''; };
  $$('.qb').forEach(b => { if (!b.firstElementChild) b.innerHTML = qrOf(b.dataset.u); });
  function openQR(u) {
    $('#qvi').innerHTML = qrOf(u);
    const a = $('#qvu');
    a.textContent = u; a.href = u;
    $('#qv').classList.add('open');
  }
  function closeQR() { $('#qv').classList.remove('open'); }

  // A diagram part with details: a tip under the mouse, the details in an overlay on a click, a tap or Enter.
  const detailOf = g => g.closest('.diagram').querySelector(`template[data-detail="${g.dataset.part}"][data-lang="${lang()}"]`);
  $$('.diagram template[data-detail]').forEach(t => {
    const g = $$('g[data-part]', t.closest('.diagram')).find(part => part.dataset.part === t.dataset.detail);
    if (g) { g.classList.add('part-detail'); g.tabIndex = 0; g.setAttribute('role', 'button'); }
  });
  function openDetail(g) {
    $('#tipv').classList.remove('open');
    $('#pvb').innerHTML = detailOf(g).innerHTML;
    $('#pv').classList.add('open');
  }
  // Blurred, so the Enter that steps the deck next does not open the part again.
  function closeDetail() { $('#pv').classList.remove('open'); if (document.activeElement) document.activeElement.blur(); }
  document.addEventListener('mousemove', e => {
    const tip = $('#tipv');
    const g = e.target.closest && !e.target.closest('a') ? e.target.closest('g.part-detail') : null;
    if (!g) { tip.classList.remove('open'); return; }
    tip.textContent = detailOf(g).dataset.tip;
    tip.classList.add('open');
    tip.style.left = Math.min(e.clientX + 14, innerWidth - tip.offsetWidth - 8) + 'px';
    tip.style.top = Math.min(e.clientY + 18, innerHeight - tip.offsetHeight - 8) + 'px';
  });

  // Notes: rendered at build time, one <template> per language in each slide.
  let nfs = 18;
  function fillNotes() {
    $('#npt').textContent = W('notes') + ' · ' + $('#num').textContent;
    const tpl = cur().querySelector('template[data-notes="' + lang() + '"]');
    const body = $('#npb');
    if (tpl) body.replaceChildren(tpl.content.cloneNode(true));
    else { const i = document.createElement('i'); i.textContent = W('noNotes'); body.replaceChildren(i); }
    $$('a[data-go]', body).forEach(a => {
      const f = find(a.dataset.go);
      const src = f && $('.url .qb', decks[f[0]][f[1]]);
      if (src) { const b = src.cloneNode(true); b.title = 'QR code'; a.after(b); }
    });
  }
  function toggleNotes(force) {
    const np = $('#np');
    const open = typeof force === 'boolean' ? force : !np.classList.contains('open');
    np.classList.toggle('open', open);
    $('#notesBtn').setAttribute('aria-pressed', String(open));
    if (open) fillNotes();
  }
  // The slide index: the counter (or I) opens it on the deck on screen, scrolled to the current slide (#1450).
  const indexLinks = () => $$('#ix ol[data-ix="' + deck + '"] a[data-go]');
  function fillIndex() {
    $('#ixt').textContent = W('index') + ' · ' + $('#num').textContent;
    $$('#ix ol').forEach(ol => { ol.hidden = ol.dataset.ix !== deck; });
    $$('#ix a[aria-current]').forEach(a => a.removeAttribute('aria-current'));
    const a = indexLinks().find(x => x.dataset.go === cur().id);
    if (a) a.setAttribute('aria-current', 'true');
    return a;
  }
  // Opened from the keyboard, the current entry takes the focus, so ↑ ↓ and Enter work at once; a tap leaves no focus ring.
  function toggleIndex(force, keyboard) {
    const ix = $('#ix');
    const open = typeof force === 'boolean' ? force : !ix.classList.contains('open');
    ix.classList.toggle('open', open);
    $('#num').setAttribute('aria-expanded', String(open));
    if (!open) { if (ix.contains(document.activeElement)) document.activeElement.blur(); return; }
    toggleNotes(false);
    const a = fillIndex();
    if (a) { a.scrollIntoView({ block: 'center' }); if (keyboard) a.focus({ preventScroll: true }); }
  }
  function zoomNotes(d) { nfs = Math.max(12, Math.min(32, nfs + d)); $('#np').style.setProperty('--nfs', nfs + 'px'); }

  // The terminal's toolbar (#2361): ⋯ shows copy, A−/A+ and narrow/widen; one toolbar open at a time, folded back on a
  // tap outside, Esc, a slide change or 4 s with no tap on it. The font and the width are one setting for every terminal
  // of the deck, kept on this device per deck.
  const TERM_SCALE = [.7, .8, .9, 1, 1.1, 1.25, 1.4, 1.6], TERM_STEP = 80, TERM_NARROW = -4, TERM_WIDE = 12;
  const termKey = 'deck.' + deckName + '.term';
  const term = { s: 3, w: 0 };
  try {
    const v = JSON.parse(store.get(termKey));
    if (v && Number.isInteger(v.s) && Number.isInteger(v.w)) Object.assign(term, v);
  } catch (e) {}
  term.s = Math.max(0, Math.min(TERM_SCALE.length - 1, term.s));
  term.w = Math.max(TERM_NARROW, Math.min(TERM_WIDE, term.w));
  let termOpen = null, termTimer = 0;
  function termWidest() {
    const t = $('.slide.on .term');
    return !!t && t.getBoundingClientRect().width >= window.innerWidth - 33;
  }
  function termApply() {
    root.style.setProperty('--term-scale', String(TERM_SCALE[term.s]));
    root.style.setProperty('--term-extra', term.w * TERM_STEP + 'px');
    $$('.term .tt button').forEach(b => {
      const a = b.dataset.act, t = W(b.dataset.w);
      b.title = t; b.setAttribute('aria-label', t);
      const off = (a === 'smaller' && term.s === 0) || (a === 'larger' && term.s === TERM_SCALE.length - 1)
        || (a === 'narrow' && term.w === TERM_NARROW) || (a === 'wide' && (term.w === TERM_WIDE || termWidest()));
      b.setAttribute('aria-disabled', off ? 'true' : 'false');
    });
  }
  function termArm() { clearTimeout(termTimer); if (termOpen) termTimer = setTimeout(() => termFold(null), 4000); }
  function termFold(tt) {
    if (termOpen && termOpen !== tt) { termOpen.classList.remove('open'); $('.more', termOpen).setAttribute('aria-expanded', 'false'); }
    termOpen = tt;
    if (tt) { tt.classList.add('open'); $('.more', tt).setAttribute('aria-expanded', 'true'); }
    termArm();
    requestAnimationFrame(termApply);
  }
  function termCopy(text) {
    if (navigator.clipboard && window.isSecureContext) return navigator.clipboard.writeText(text);
    const ta = document.createElement('textarea');
    ta.value = text; ta.setAttribute('readonly', ''); ta.style.position = 'fixed'; ta.style.opacity = '0';
    document.body.append(ta); ta.select();
    try { document.execCommand('copy'); } catch (e) {}
    ta.remove();
    return Promise.resolve();
  }
  document.addEventListener('click', e => {
    const b = e.target.closest('.term .tt button');
    if (!b) { if (termOpen) termFold(null); return; }
    e.stopPropagation(); e.preventDefault();
    const a = b.dataset.act, tt = b.closest('.tt');
    if (a === 'more') { termFold(termOpen === tt ? null : tt); return; }
    termArm();
    if (a === 'copy') {
      termCopy(b.dataset.copy).then(() => {
        b.classList.add('done'); b.title = W('copied');
        setTimeout(() => { b.classList.remove('done'); termApply(); }, 1200);
      }).catch(() => {});
      return;
    }
    if (b.getAttribute('aria-disabled') === 'true') return;
    if (a === 'smaller') term.s--; else if (a === 'larger') term.s++;
    else if (a === 'narrow') term.w--; else if (a === 'wide') term.w++;
    store.set(termKey, JSON.stringify(term));
    termApply();
    requestAnimationFrame(termApply);
  }, true);
  document.addEventListener('keydown', e => { if (e.key === 'Escape' && termOpen) termFold(null); });
  // A slide change folds an open toolbar; the width check runs once a frame at most (the typing changes classes too).
  let termQueued = false;
  new MutationObserver(() => {
    if (termOpen && !termOpen.closest('.slide.on')) termFold(null);
    if (!termQueued) { termQueued = true; requestAnimationFrame(() => { termQueued = false; termApply(); }); }
  }).observe(root, { attributes: true, subtree: true, attributeFilter: ['class', 'data-lang'] });
  addEventListener('resize', termApply);
  termApply();
  // Each terminal's own width, which the open toolbar's rules read (#3046): the widths it passes, "300 560" for a wide one.
  if (window.ResizeObserver) {
    const termWidths = new ResizeObserver(es => es.forEach(e => { e.target.dataset.width = [300, 560].filter(w => e.target.clientWidth > w).join(' '); }));
    $$('.term').forEach(t => termWidths.observe(t));
  }

  // A−/A+: the whole slide, terminals included (12 to 26 px), kept on this device (#1760: each follower has its own).
  const kept = Number(store.get('deck.fs'));
  let fs = kept >= 12 && kept <= 26 ? kept : matchMedia('(min-width: 900px)').matches ? 19 : 16;
  function zoom(d) { fs = Math.max(12, Math.min(26, fs + d)); root.style.setProperty('--fs', fs + 'px'); store.set('deck.fs', String(fs)); }
  if (kept >= 12 && kept <= 26) root.style.setProperty('--fs', fs + 'px');

  document.addEventListener('click', e => {
    // A link inside a part (an issue on the board) stays a link.
    const part = e.target.closest('a') ? null : e.target.closest('g.part-detail');
    if (part) { openDetail(part); return; }
    const qb = e.target.closest('.qb');
    if (qb) { e.preventDefault(); openQR(qb.dataset.u); return; }
    // Links to another slide (the references) move the deck instead of the page.
    const a = e.target.closest('a[data-go]');
    if (a) { e.preventDefault(); toggleNotes(false); toggleIndex(false); goTo(a.dataset.go); return; }
    // A click outside the notes, or the index, closes them.
    const np = $('#np');
    if (np.classList.contains('open') && !np.contains(e.target) && !e.target.closest('#notesBtn, #qv')) toggleNotes(false);
    const ix = $('#ix');
    if (ix.classList.contains('open') && !ix.contains(e.target) && !e.target.closest('#num, #qv')) toggleIndex(false);
  });
  $('#qv').addEventListener('click', e => { if (e.target === e.currentTarget) closeQR(); });
  $('#pv').addEventListener('click', e => { if (e.target === e.currentTarget) closeDetail(); });
  $('#pvx').addEventListener('click', closeDetail);
  const on = (id, f) => $(id).addEventListener('click', f);
  on('#qvx', closeQR);
  on('#homeBtn', home);
  on('#prevBtn', () => go(-1));
  on('#nextBtn', () => go(1));
  on('#restartBtn', restart);
  on('#clearBtn', clearAll);
  on('#zoomOut', () => zoom(-1));
  on('#zoomIn', () => zoom(1));
  on('#notesBtn', () => toggleNotes());
  on('#num', () => { if (!follow) toggleIndex(); });
  on('#motionBtn', () => setMotion(!motion));
  on('#ixx', () => toggleIndex(false));
  on('#refsBtn', swapDeck);
  on('#nzOut', () => zoomNotes(-2));
  on('#nzIn', () => zoomNotes(2));
  on('#npx', () => toggleNotes(false));
  on('#langBtn', () => setLang(lang() === 'en' ? 'pt' : 'en'));
  on('#themeBtn', () => setTheme(shown() === 'dark' ? 'light' : 'dark'));
  on('#joyUp', back);
  on('#joyDown', fwd);
  on('#joyLeft', () => go(-1));
  on('#joyRight', () => go(1));
  on('#joyRestart', restart);
  on('#joyClear', clearAll);
  // Buttons never keep the focus, so Enter and Space keep stepping the deck.
  $$('nav button, .joy button, .np button, .ix button, .topbar button').forEach(b => {
    b.addEventListener('mousedown', e => e.preventDefault());
    b.addEventListener('click', () => b.blur());
  });

  // The navigation pad: dims when idle, moves when dragged by its edge, a double tap puts it back.
  const joy = $('#joy');
  let joyT;
  function wake() { joy.classList.remove('dim'); clearTimeout(joyT); joyT = setTimeout(() => joy.classList.add('dim'), 2000); }
  ['pointerdown', 'keydown', 'touchstart'].forEach(ev => document.addEventListener(ev, wake, { passive: true }));
  (() => {
    let sx, sy, ox, oy, moving = false;
    const clamp = (x, y) => [Math.max(0, Math.min(innerWidth - joy.offsetWidth, x)), Math.max(0, Math.min(innerHeight - joy.offsetHeight, y))];
    const place = (x, y) => { [x, y] = clamp(x, y); joy.style.left = x + 'px'; joy.style.top = y + 'px'; joy.style.right = 'auto'; joy.style.bottom = 'auto'; };
    try { const p = JSON.parse(store.get('deck.joy') || 'null'); if (p) place(p.x * innerWidth, p.y * innerHeight); } catch (e) {}
    const end = () => {
      if (!moving) return;
      moving = false; joy.classList.remove('drag');
      const r = joy.getBoundingClientRect();
      store.set('deck.joy', JSON.stringify({ x: r.left / innerWidth, y: r.top / innerHeight }));
    };
    joy.addEventListener('pointerdown', e => {
      if (e.target.closest('button')) return;
      e.preventDefault();
      const r = joy.getBoundingClientRect();
      sx = e.clientX; sy = e.clientY; ox = r.left; oy = r.top; moving = true;
      joy.classList.add('drag');
      try { joy.setPointerCapture(e.pointerId); } catch (_) {}
    });
    joy.addEventListener('pointermove', e => { if (moving) { place(ox + e.clientX - sx, oy + e.clientY - sy); wake(); } });
    joy.addEventListener('pointerup', end);
    joy.addEventListener('pointercancel', end);
    joy.addEventListener('dblclick', e => { if (!e.target.closest('button')) { joy.removeAttribute('style'); store.set('deck.joy', ''); } });
  })();

  // A swipe: to the left is the next step, to the right the previous slide.
  let tx = null, ty = 0;
  document.addEventListener('touchstart', e => {
    tx = e.target.closest('.joy, nav, .np, .ix, .qv, pre') ? null : e.touches[0].clientX;
    ty = e.touches[0].clientY;
  }, { passive: true });
  document.addEventListener('touchend', e => {
    if (tx === null || follow) return;
    const dx = e.changedTouches[0].clientX - tx, dy = e.changedTouches[0].clientY - ty;
    tx = null;
    if (Math.abs(dx) > 50 && Math.abs(dx) > 1.5 * Math.abs(dy)) { if (dx < 0) fwd(); else go(-1); }
  }, { passive: true });

  // Keys: ↓ Enter Space step, ↑ back one step, ← → slides, Home, I index, N notes, L language, R restart, C clear, D references, O the room's turn (#1882), + − size, Esc close.
  document.addEventListener('keydown', e => {
    const k = e.key;
    if (e.ctrlKey || e.metaKey || e.altKey) return;
    if (k === 'm' || k === 'M') { setMotion(!motion); return; }
    // A follower keeps only its own view: the size and the language.
    if (follow) {
      if (k === '+' || k === '=') zoom(1);
      else if (k === '-') zoom(-1);
      else if (k === 'l' || k === 'L') setLang(lang() === 'en' ? 'pt' : 'en');
      return;
    }
    if ($('#pv').classList.contains('open')) { if (k === 'Escape') closeDetail(); return; }
    // The index open: ↑ ↓ walk its entries, Enter goes to one (a link), I or Esc closes it.
    if ($('#ix').classList.contains('open') && !$('#qv').classList.contains('open')) {
      const links = indexLinks();
      const focused = links.indexOf(document.activeElement);
      const i = focused >= 0 ? focused : links.findIndex(a => a.hasAttribute('aria-current'));
      if (k === 'Escape' || k === 'i' || k === 'I') { e.preventDefault(); toggleIndex(false); }
      else if (k === 'ArrowDown' || k === 'ArrowUp') {
        e.preventDefault();
        const n = links[Math.max(0, Math.min(links.length - 1, focused < 0 && i >= 0 ? i : i + (k === 'ArrowDown' ? 1 : -1)))];
        if (n) { n.focus(); n.scrollIntoView({ block: 'nearest' }); }
      }
      return;
    }
    if (k === 'Enter' && e.target.closest && e.target.closest('g.part-detail')) { openDetail(e.target.closest('g.part-detail')); return; }
    if ((k === 'Enter' || k === ' ') && e.target.closest && e.target.closest('button, a')) return;
    if (['ArrowDown', 'Enter', ' ', 'PageDown'].includes(k)) { e.preventDefault(); fwd(); }
    else if (k === 'ArrowUp') { e.preventDefault(); back(); }
    else if (['ArrowLeft', 'PageUp'].includes(k)) { e.preventDefault(); go(-1); }
    else if (k === 'ArrowRight') { e.preventDefault(); go(1); }
    else if (k === 'Home') { e.preventDefault(); home(); }
    else if (k === 'i' || k === 'I') toggleIndex(undefined, true);
    else if (k === 'n' || k === 'N') toggleNotes();
    else if (k === 'l' || k === 'L') setLang(lang() === 'en' ? 'pt' : 'en');
    else if (k === 'r' || k === 'R') restart();
    else if (k === 'c' || k === 'C') clearAll();
    else if (k === 'd' || k === 'D') swapDeck();
    else if ((k === 'o' || k === 'O') && !$('#turnBtn').hidden) $('#turnBtn').click();
    else if (k === '+' || k === '=') zoom(1);
    else if (k === '-') zoom(-1);
    else if (k === 'Escape') { if ($('#qv').classList.contains('open')) closeQR(); else toggleNotes(false); }
  });

  function setMotion(on) {
    motion = on;
    root.classList.toggle('still', !on);
    $('#motionBtn').setAttribute('aria-pressed', String(on));
    store.set('deck.motion', on ? 'on' : 'off');
  }
  // The time of the talk (#1761): the page that hosts the deck sends it ({text, over, short, pace}) and the bottom bar shows
  // the short time and the pace's mark (#1712); the whole line is the clock's title and label.
  document.addEventListener('nereus-clock', e => {
    const d = e.detail || {};
    const c = $('#clock'), p = $('#pace');
    const text = String(d.text || '');
    $('#clockTime').textContent = String(d.short || text);
    c.title = text;
    c.setAttribute('aria-label', text);
    c.classList.toggle('over', Boolean(d.over));
    const pace = d.pace && ['behind', 'ahead', 'even'].includes(d.pace.kind) ? d.pace : null;
    p.textContent = pace ? String(pace.text) : '';
    p.className = pace ? 'pace ' + pace.kind : 'pace';
    p.hidden = !pace;
    clockShown();
  });
  // End (#1712): in full screen the host's own bar is not on screen, so on the last step the host asks the bar to offer
  // End ({show, label}, in the host's language); a press tells the host, which ends the Session.
  document.addEventListener('nereus-ending', e => {
    const d = e.detail || {};
    const b = $('#endBtn');
    if (d.label) { b.title = String(d.label); b.setAttribute('aria-label', String(d.label)); }
    b.hidden = !d.show;
  });
  $('#endBtn').addEventListener('click', () => document.dispatchEvent(new CustomEvent('nereus-end')));
  // The room's turn (#1882): in full screen the host offers the poll of the slide on screen, or the rating on the last
  // step ({show, label, part}, in the host's language); a press, or the key O, tells the host, which opens it.
  document.addEventListener('nereus-turn', e => {
    const d = e.detail || {};
    const b = $('#turnBtn');
    if (d.label) { b.title = String(d.label) + ' (O)'; b.setAttribute('aria-label', String(d.label)); }
    b.textContent = d.part === 'rating' ? '★' : '?';
    b.dataset.part = d.part === 'rating' ? 'rating' : 'poll';
    b.hidden = !d.show;
  });
  $('#turnBtn').addEventListener('click', () => document.dispatchEvent(new CustomEvent('nereus-turn-press', { detail: { part: $('#turnBtn').dataset.part } })));
  // The room's pace thermometer (#1922): in full screen, while it is on, the host sends its counts ({show, text, label}, in
  // its language) and the clock's row shows them short after the pace's mark; the row shows while either has something.
  const clockShown = () => {
    const on = Boolean($('#clock').title) || !$('#gauge').hidden;
    $('#clock').hidden = !on;
    root.classList.toggle('timed', on);
  };
  document.addEventListener('nereus-pace', e => {
    const d = e.detail || {};
    const g = $('#gauge');
    const text = String(d.text || '');
    g.textContent = text;
    g.title = String(d.label || text);
    g.setAttribute('aria-label', String(d.label || text));
    g.hidden = !(d.show && text);
    clockShown();
  });
  setMotion(motion);
  if (!decks.refs.length) $('#refsBtn').hidden = true;
  setTheme(['light', 'dark'].includes(store.get('deck.theme')) ? store.get('deck.theme') : 'auto');
  // A link to one slide (#<name>) wins over the slide remembered by this browser.
  let hash = '';
  try { hash = decodeURIComponent(location.hash.slice(1)); } catch (e) {}
  // A hosted deck starts on the deck's first step and waits for the page that hosts it.
  const start = hosted ? null : find(hash) || find(store.get('deck.' + deckName + '.slide') || '');
  if (start) [deck, at[start[0]]] = start;
  wake();
  setLang(store.get('deck.lang') === 'pt' ? 'pt' : 'en');
})();
