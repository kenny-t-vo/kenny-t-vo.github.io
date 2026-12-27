/* goes through a photographed book, one opening at a time. every photograph
   shares one frame, so a page turns in place; zoom happens in place too, and
   the book's own words lie clear over the print to be selected.
   no dependencies. book.js has the photographs, text.json the words. */

(() => {
  const B = window.BOOK, AR = B.frame[0] / B.frame[1];
  const $ = id => document.getElementById(id);
  const root = document.body, stage = $('stage'), photo = $('photo'), words = $('words'), table = photo.querySelector('.table');
  const front = $('front'), back = $('back'), index = $('index'), indexIn = $('index-in');
  const prev = $('prev'), next = $('next'), hint = $('hint'), folio = $('folio');
  const last = B.photos.length - 1;
  const reduced = matchMedia('(prefers-reduced-motion:reduce)').matches;
  const touch = matchMedia('(hover:none), (pointer:coarse)').matches;       // some samsung phones say they can hover
  document.documentElement.classList.add('js');

  /* ---------- views: the whole opening, or a page at a time when the window is tall ---------- */

  /* parts of the frame to fit, as fractions: left, top, right, foot */
  const BOX = { all: [.016, .084, .957, .914], left: [.046, .084, .521, .914], right: [.492, .084, .967, .914] };
  const whole = B.photos.map((_, k) => ({ k, at: 'all' }));
  const halves = B.photos.flatMap((p, k) => k === 0 ? [{ k, at: 'right' }, { k, at: 'left', text: true }]
    : k === last ? [{ k, at: 'left' }, { k, at: 'right', text: true }]
    : p.pages[0] === p.pages[1] ? [{ k, at: 'right', page: p.pages[1] }] : ['left', 'right'].map((at, i) => ({ k, at, page: p.pages[i] })));
  /* on a phone held upright the closed book stands and the open one lies on its side, for the phone to be turned */
  const lying = whole.flatMap(q => B.photos[q.k].pages ? { ...q, side: true } : halves.filter(h => h.k === q.k));
  const wide = () => innerWidth / innerHeight >= 1.05;
  const phone = () => touch && Math.min(screen.width, screen.height) < 600 && innerHeight / innerWidth > 1.3;
  let single = false;
  const pick = () => wide() ? whole : phone() && !single ? lying : halves;
  let views = pick(), v = 0;
  const one = () => views[v].at !== 'all', side = () => !!views[v].side;
  const W = () => side() ? innerHeight : innerWidth, H = () => side() ? innerWidth : innerHeight;
  const spot = e => side() ? [e.clientY, innerWidth - e.clientX] : [e.clientX, e.clientY];

  /* ---------- the camera: S is the frame's width on screen, x and y its corner ---------- */

  let S = 1, x = 0, y = 0, S0 = 0, fitS = 1, was_, settle;

  function fit() {
    const b = BOX[views[v].at];
    was_ = [W(), H()];
    const px = one() ? 0 : Math.max(8, W() * .01), py = one() ? 62 : Math.max(14, Math.min(60, H() * .07));
    S = fitS = Math.min((W() - px * 2) / (b[2] - b[0]), (H() - py * 2) * AR / (b[3] - b[1]));
    x = W() / 2 - (b[0] + b[2]) / 2 * S;
    y = H() / 2 - (b[1] + b[3]) / 2 * S / AR;
  }
  /* the photograph covers the window once it is large enough to, and keeps to the book's middle until then */
  function hold() {
    const b = BOX[views[v].at], h = S / AR, mx = (b[0] + b[2]) / 2, my = (b[1] + b[3]) / 2;
    const gx = Math.abs(.5 - mx) * W(), gy = Math.abs(.5 - my) * H();
    if (one() && S <= fitS * 1.001) return;
    x = S <= W() ? W() / 2 - mx * S : Math.min(gx, Math.max(W() - S - gx, x));
    y = h <= H() ? H() / 2 - my * h : Math.min(gy, Math.max(H() - h - gy, y));
  }
  /* inside the photograph none of the table past it shows, and a phone is spared drawing it */
  const within = () => x + .13 * S < 0 && x + .955 * S > W() && y + .07 * S / AR < 0 && y + .83 * S / AR > H();
  function place(ease) {
    hold();
    if (!within()) table.style.visibility = '';
    photo.style.transition = ease && !reduced ? 'transform 250ms cubic-bezier(.2,0,0,1)' : 'none';
    photo.style.transform = `translate(${x}px,${y}px) scale(${S / S0})`;
    clearTimeout(settle);
    settle = setTimeout(rest, ease && !reduced ? 270 : 130);
    const zoomed = S > fitS * 1.02;
    stage.classList.toggle('zoomed', zoomed);
    root.classList.toggle('zoomed-in', zoomed);
    $('zoom').setAttribute('aria-pressed', zoomed);
    beside(zoomed);
  }
  /* at rest the photograph is laid out at its real size, so it and the words are drawn sharp */
  function rest() {
    S0 = S;
    photo.style.transition = 'none';
    photo.style.width = S + 'px';
    photo.style.height = S / AR + 'px';
    photo.style.transform = `translate(${x}px,${y}px)`;
    table.style.visibility = within() ? 'hidden' : '';
    sharpen();
  }
  function home(ease) { fit(); if (!S0) rest(); place(ease); }
  function zoomAt(cx, cy, to, ease) {
    to = Math.max(fitS, Math.min(Math.max(fitS * 3.5, B.full / devicePixelRatio * 1.7), to));
    if (to <= fitS * 1.001) return home(ease);
    x = cx - (cx - x) * to / S; y = cy - (cy - y) * to / S; S = to;
    place(ease);
  }
  const zoomed = () => S > fitS * 1.02;
  const closer = (cx, cy, ease) => zoomed() ? home(ease) : zoomAt(cx, cy, fitS * (one() ? 2.2 : 2.5), ease);

  /* ---------- photographs ---------- */

  const pool = new Map();
  function get(k, tier, soon) {
    const key = tier + k;
    let im = pool.get(key);
    if (!im) {
      im = new Image();
      im.draggable = false; im.tier = tier;
      if ('fetchPriority' in im) im.fetchPriority = soon ? 'low' : 'high';
      im.src = `photos/${tier}/${B.photos[k].id}.avif`;
      /* one that fails is dropped, so it is asked for again the next time */
      im.ready = im.decode().then(() => { im.done = true; }, () => { if (pool.get(key) === im) pool.delete(key); });
      pool.set(key, im);
    } else { pool.delete(key); pool.set(key, im); }        // newest last
    return im;
  }
  function trim() {
    for (const [tier, keep] of [['full', 2], ['view', views === whole ? 9 : 5]]) {
      const keys = [...pool.keys()].filter(q => q.startsWith(tier));
      keys.slice(0, Math.max(0, keys.length - keep)).forEach(q => { const im = pool.get(q); if (!im.isConnected) { pool.delete(q); if (!im.done) im.src = ''; } });
    }
  }
  let shown = -1, rests;
  function sharp(k) {
    const im = get(k, 'view');
    if (im.done) lay(im, k); else im.ready.then(() => lay(im, k));
    im.ready.then(() => { if (shown === k) (views === whole ? [1, 2, -1, 3] : [1, -1]).forEach(d => { if (B.photos[k + d]) { get(k + d, 'thumb', true); get(k + d, 'view', true); } }); trim(); });
  }
  /* the sizes lie in order, so a smaller one that comes late goes under. the top one has the description */
  const ORDER = ['thumb', 'view', 'full'];
  function lay(im, k) {
    if (views[v].k !== k || (!im.done && im.tier !== 'thumb')) return;
    const on = () => [...photo.querySelectorAll('img')];
    if (!im.isConnected) photo.insertBefore(im, on().find(e => ORDER.indexOf(e.tier) > ORDER.indexOf(im.tier)) || words);
    on().forEach((e, i, all) => { e.alt = i === all.length - 1 ? B.photos[k].alt : ''; });
  }
  function show(k) {
    if (k !== shown) {
      shown = k;
      const small = get(k, 'thumb');
      photo.querySelectorAll('img').forEach(e => { if (e !== small) e.remove(); });
      lay(small, k);
      clearTimeout(rests);
      if (pool.get('view' + k)?.done) sharp(k); else rests = setTimeout(sharp, 100, k);    // not for a page passed over
      later(k);
    }
    sharpen();
  }
  let finer;
  function sharpen() {
    clearTimeout(finer);
    if (S * devicePixelRatio < B.view * 1.12) return;
    finer = setTimeout(k => { const im = get(k, 'full'); im.ready.then(() => lay(im, k)); }, 150, views[v].k);
  }

  /* ---------- words ---------- */

  let text = null;
  const FACE = ['400 100px "Long An"', 'italic 400 100px "Long An"', '600 100px "Long An"', '400 100px "Hiep Hoa 35"',
                '400 100px sans-serif', 'italic 400 100px sans-serif', '600 100px sans-serif'];
  const pen = document.createElement('canvas').getContext('2d');
  const stop = document.createElement('i');
  /* the words follow once the turning stops. until then the last page's stay in the document,
     out of sight: a scroll goes on being sent to the line it began over, and is lost if that line goes */
  let soon, scrolled = 0;
  function later(k) {
    words.style.visibility = 'hidden';
    clearTimeout(soon);
    soon = setTimeout(() => { if (performance.now() - scrolled < 250) return later(k); write(k); words.style.visibility = ''; }, 90);
  }
  function write(k) {
    const runs = text && text[B.photos[k].id] || [];
    words.replaceChildren(...runs.map(([rx, ry, w, size, lead, turn, face, s, after]) => {
      const el = document.createElement('span'), lh = lead / size;
      el.textContent = s; el.after_ = after;
      pen.font = FACE[face];
      const m = pen.measureText(s), up = m.fontBoundingBoxAscent / 100, down = m.fontBoundingBoxDescent / 100;
      const base = (lh - up - down) / 2 + up;
      /* a little room either side, so a drag that runs past a line's end still takes the line */
      el.style.cssText = `left:${rx / 1000}%;top:${ry * AR / 1000}%;margin:${-base}em 0 0 -1.5em;padding:0 3em 0 1.5em;font:${FACE[face].replace('100px', `${size / 1000}cqw/${lh}`)};`
        + `transform-origin:1.5em ${base}em;transform:rotate(${turn / 1e4}rad) scaleX(${w / size / (m.width / 100 || 1)})`;
      return el;
    }), stop);
  }
  /* a drag over bare paper takes the nearest line, to the pointer's side of it */
  function reach(cx, cy) {
    let best = null, least = Infinity;
    const fold = x + B.fold * S;
    for (const el of words.children) {
      if (el === stop) continue;
      const r = el.getBoundingClientRect(), e = parseFloat(getComputedStyle(el).fontSize), l = r.left + 1.5 * e, q = r.right - 3 * e;
      if ((l + q) / 2 < fold !== cx < fold) continue;                       // the page the pointer is on
      const far = 4 * Math.max(r.top - cy, 0, cy - r.bottom) + Math.max(l - cx, 0, cx - q);
      if (far < least) { least = far; best = [el, cx < l ? 0 : cx > q ? el.textContent.length : -1, Math.min(r.bottom - 1, Math.max(r.top + 1, cy))]; }
    }
    if (!best) return;
    let [el, at, ny] = best;
    if (at < 0) { const c = document.caretPositionFromPoint?.(cx, ny) || document.caretRangeFromPoint?.(cx, ny); at = c && (c.offsetNode || c.startContainer) === el.firstChild ? c.offset ?? c.startOffset : cy < ny ? 0 : el.textContent.length; }
    getSelection().extend(el.firstChild, at);
  }
  /* left to itself a drag across a gap runs to the end of the page. the clear block
     follows the end of the selection that is moving, so it stops at that line */
  let was = null;
  document.addEventListener('selectionchange', () => {
    const s = getSelection(), on = s.rangeCount && !s.isCollapsed && words.contains(s.anchorNode);
    words.classList.toggle('selecting', !!on);
    if (!on) { was = null; if (stop.parentNode === words && stop.nextSibling) words.append(stop); return; }
    const r = s.getRangeAt(0);
    const start = was && (r.compareBoundaryPoints(Range.END_TO_END, was) === 0 || r.compareBoundaryPoints(Range.START_TO_END, was) === 0);
    let el = start ? r.startContainer : r.endContainer;
    el = (el.nodeType === 3 ? el.parentNode : el);
    if (el.parentNode === words && el !== stop) words.insertBefore(stop, start ? el : el.nextSibling);
    was = r.cloneRange();
  });
  /* lines join back into paragraphs, and words broken at a line's end into words */
  document.addEventListener('copy', e => {
    const s = getSelection();
    if (!s.rangeCount || s.isCollapsed || !words.contains(s.anchorNode)) return;
    const r = s.getRangeAt(0); let out = '';
    for (const el of words.children) {
      if (el === stop || !r.intersectsNode(el)) continue;
      const t = el.textContent, a = r.startContainer.parentNode === el ? r.startOffset : 0, b = r.endContainer.parentNode === el ? r.endOffset : t.length;
      if (b > a) out += t.slice(a, b) + (b === t.length ? ['', ' ', '\n'][el.after_] : '');
    }
    e.clipboardData.setData('text/plain', out.replace(/\u00ad/g, '').trim());
    e.preventDefault();
  });

  /* ---------- the preface and the back cover's text ---------- */

  function beside(zoomed) {
    const { k, text: t } = views[v], apart = views !== whole;
    front.classList.toggle('away', zoomed || k !== 0 || (apart && !t));
    back.classList.toggle('away', zoomed || k !== last || (apart && !t));
  }
  function edges() {
    const st = root.style, at = (u, w) => [x + u * S, y + w * S / AR];
    const [l, t] = at(B.book[0], B.book[1]), [r, f] = at(B.book[2], B.book[3]);
    st.setProperty('--book-left', Math.max(l, 20) + 'px');
    st.setProperty('--book-right', r + 'px');
    st.setProperty('--fold', at(B.fold, 0)[0] + 'px');
    /* level with the window in the cover, or as much higher as the length needs */
    const window_ = at(0, B.window)[1], home_ = document.querySelector('.bar--top').lastElementChild.getBoundingClientRect(), tools = document.querySelector('.tools').getBoundingClientRect();
    const head = l < home_.right ? Math.max(t, home_.bottom + 14) : t, foot = l < tools.right ? Math.min(f, tools.top - 12) : f;
    st.setProperty('--foot', foot + 'px');
    for (const el of [front, back]) {
      el.style.setProperty('--top', Math.max(head, Math.min(window_, foot - el.scrollHeight + parseFloat(getComputedStyle(el).paddingTop))) + 'px');
      more(el);
    }
  }

  /* ---------- on its side ---------- */

  /* the opening shows small, the way up the phone is, then makes the quarter turn the phone has to make back */
  function lie() {
    const on = side();
    root.style.setProperty('--w', innerWidth + 'px'); root.style.setProperty('--h', innerHeight + 'px');
    if (root.classList.contains('turned') === on) return;
    root.classList.toggle('turned', on); root.classList.remove('swinging'); swing?.cancel();
    if (on && !told) { told = true; $('turn').classList.remove('away'); }
    if (reduced || wide()) return;
    const small = `rotate(${on ? 0 : 90}deg) scale(${innerWidth / innerHeight})`;
    const it = swing = root.animate([{ transform: small }, { transform: small, offset: .3, easing: 'cubic-bezier(.5,0,.1,1)' }, { transform: `rotate(${on ? 90 : 0}deg)` }], 1000);
    root.classList.add('swinging'); it.onfinish = () => root.classList.remove('swinging');
    /* it waits for a picture, but not for long */
    it.pause(); Promise.race([get(views[v].k, 'thumb').ready, new Promise(r => setTimeout(r, 400))]).then(() => { if (it.playState === 'paused') it.play(); });
  }
  let told = false, swing;

  /* ---------- turning ---------- */

  function go(i, ease) {
    i = Math.max(0, Math.min(views.length - 1, i));
    const same = views[i].k === views[v].k, p = B.photos[views[i].k];
    v = i;
    if (!same) getSelection()?.removeAllRanges();
    lie(); fit(); edges();
    if (!S0 || !same) { S0 = 0; }
    if (!S0) rest();
    place(ease && same && p.pages);
    show(views[v].k);
    folio.textContent = views[v].page || p.label;
    prev.disabled = v === 0; next.disabled = v === views.length - 1;
    $('one').hidden = !phone() || !p.pages;
    /* safari allows 100 of these in 30 seconds */
    clearTimeout(named); named = setTimeout(() => history.replaceState(null, '', v === 0 ? location.pathname : `#${views[v].page ? 'p' + views[v].page : p.hash}`), 200);
  }
  let named;
  const step = d => { moved(); go(v + d, true); };
  const open = (k, page) => go(Math.max(views.findIndex(q => q.page && q.page === page), views.findIndex(q => q.k === k)));
  prev.addEventListener('click', () => step(-1));
  next.addEventListener('click', () => step(1));
  document.querySelectorAll('[data-go]').forEach(a => a.addEventListener('click', e => {
    e.preventDefault(); moved(); open(a.dataset.go === 'last' ? last : Number(a.dataset.go));
  }));

  function use(now) {
    const k = views[v].k;
    if (now !== views) { views = now; v = views.findIndex(q => q.k === k); }
    root.classList.toggle('single', views !== whole);
  }
  addEventListener('resize', () => {
    const now = pick(), near = zoomed() && now === views && [S / fitS, (was_[0] / 2 - x) / S, (was_[1] / 2 - y) / S];
    use(now);
    go(v);
    if (near) { S = fitS * near[0]; x = W() / 2 - near[1] * S; y = H() / 2 - near[2] * S; place(); }
  });

  addEventListener('keydown', e => {
    if (e.metaKey || e.ctrlKey || e.altKey) return;
    if (!index.hidden) { if (e.key === 'Escape' || e.key === 'g') shut(); return; }
    const k = e.key, mid = [W() / 2, H() / 2];
    if (k === ' ' && e.target.closest?.('button')) return;
    if (k === 'ArrowRight' || k === 'PageDown' || (k === ' ' && !e.shiftKey)) { e.preventDefault(); moved(); go(v + 1); }
    else if (k === 'ArrowLeft' || k === 'PageUp' || k === ' ') { e.preventDefault(); moved(); go(v - 1); }
    else if (k === 'Home') go(0);
    else if (k === 'End') go(views.length - 1);
    else if (k === 'z') closer(...mid);
    else if (k === '+' || k === '=') zoomAt(...mid, S * 1.3);
    else if (k === '-') zoomAt(...mid, S / 1.3);
    else if (k === 'Escape' && zoomed()) home();
    else if (k === 'g') list();
    else if (k === 'f') full();
  });

  /* ---------- pointer: drag over words selects them, drag elsewhere moves, a click goes closer ---------- */

  const hands = new Map();
  let down = null, pinch = null;
  stage.addEventListener('pointerdown', e => {
    if (e.button) return;
    const word = e.target.parentNode === words && e.target !== stop;
    const [px, py] = spot(e);
    hands.set(e.pointerId, [px, py]);
    if (hands.size === 2) { const [a, b] = [...hands.values()]; pinch = { d: Math.hypot(a[0] - b[0], a[1] - b[1]), S }; down = null; return; }
    down = { x: px, y: py, t: e.timeStamp, word, touch: e.pointerType !== 'mouse', far: 0, cleared: !getSelection().isCollapsed };
    if (!word) getSelection()?.removeAllRanges();
    if (!word && !down.touch) { stage.setPointerCapture(e.pointerId); if (zoomed()) stage.classList.add('dragging'); }
  });
  stage.addEventListener('pointermove', e => {
    const p = hands.get(e.pointerId);
    if (!p) return;
    if (e.pointerType === 'mouse' && !e.buttons) return up({ type: 'pointercancel', pointerId: e.pointerId });      // let go outside the window
    const [px, py] = spot(e), dx = px - p[0], dy = py - p[1];
    hands.set(e.pointerId, [px, py]);
    if (pinch && hands.size === 2) {
      const [a, b] = [...hands.values()];
      x += dx / 2; y += dy / 2;
      zoomAt((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, pinch.S * Math.hypot(a[0] - b[0], a[1] - b[1]) / pinch.d);
    } else if (down) {
      down.far = Math.max(down.far, Math.hypot(px - down.x, py - down.y));
      const picking = down.word && (!down.touch || !getSelection().isCollapsed);
      if (picking && !down.touch && !(e.target.parentNode === words && e.target !== stop) && getSelection().anchorNode) reach(e.clientX, e.clientY);
      if (zoomed() && !picking) { x += dx; y += dy; place(); }
    }
  });
  function up(e) {
    const d = down;
    hands.delete(e.pointerId);
    stage.classList.remove('dragging');
    if (hands.size < 2 && pinch) { pinch = null; down = null; return; }
    down = null;
    if (!d || e.type === 'pointercancel' || !getSelection().isCollapsed) return;
    const [px, py] = spot(e);
    let dx = px - d.x, dy = py - d.y;
    if (side() && Math.abs(dy) > Math.abs(dx)) [dx, dy] = [-dy, dx];              // a swipe across a phone still held upright
    if (d.far < 8 && e.timeStamp - d.t < 400) {
      if (!d.cleared && !(zoomed() && d.word && !d.touch)) { moved(); closer(px, py, true); }
    } else if (!zoomed() && (d.touch || !d.word) && Math.abs(dx) > 40 && Math.abs(dx) > Math.abs(dy) * 1.3) step(dx < 0 ? 1 : -1);
  }
  addEventListener('pointerup', up);
  addEventListener('pointercancel', up);

  /* text that runs on past the foot fades there */
  const more = el => el.classList.toggle('more', el.scrollTop + el.clientHeight < el.scrollHeight - 2);
  for (const el of [front, back]) {
    let from = null;
    el.addEventListener('scroll', () => more(el), { passive: true });
    el.addEventListener('pointerdown', e => { from = e.pointerType === 'mouse' ? null : [e.clientX, e.clientY]; });
    el.addEventListener('pointercancel', () => { from = null; });
    el.addEventListener('pointerup', e => {
      if (!from || !getSelection().isCollapsed) return;
      const dx = e.clientX - from[0], dy = e.clientY - from[1]; from = null;
      if (Math.abs(dx) > 40 && Math.abs(dx) > Math.abs(dy) * 1.3) step(dx < 0 ? 1 : -1);
    });
  }

  /* a scroll turns one page. what follows from the same push is let go, unless it was a throw,
     which goes on turning. zoomed in, it moves the photograph */
  let sum = 0, since = 0, way = 0, still;
  addEventListener('wheel', e => {
    if (!index.hidden) return;
    const el = e.target.closest?.('.beside');
    if (el && !e.ctrlKey && (e.deltaY > 0 ? el.scrollTop + el.clientHeight < el.scrollHeight - 1 : el.scrollTop > 0)) return;
    e.preventDefault();
    scrolled = performance.now();
    const m = e.deltaMode ? 24 : 1;
    if (e.ctrlKey) return zoomAt(e.clientX, e.clientY, S * Math.exp(-e.deltaY * m * .01));
    if (zoomed()) { x -= e.deltaX * m; y -= e.deltaY * m; return place(); }
    const by = (Math.abs(e.deltaX) > Math.abs(e.deltaY) ? e.deltaX : e.deltaY) * m;
    clearTimeout(still); still = setTimeout(() => { sum = since = 0; }, 180);
    if (by * way < 0) sum = since = 0;
    way = Math.sign(by) || way;
    if (since && scrolled - since < 350) return;
    sum += by;
    if (Math.abs(sum) < (since ? 300 : 20)) return;
    sum = 0; since ||= scrolled;
    step(way);
  }, { passive: false });
  /* safari's trackpad pinch */
  let gs = 1;
  stage.addEventListener('gesturestart', e => { e.preventDefault(); gs = S; });
  stage.addEventListener('gesturechange', e => { e.preventDefault(); if (!hands.size) zoomAt(e.clientX, e.clientY, gs * e.scale); });

  /* ---------- index ---------- */

  let from;
  const behind = on => { for (const el of root.children) if (el !== index) el.inert = on; };
  function list(e) {
    from = e?.detail || document.activeElement === root ? null : document.activeElement;
    if (!indexIn.childElementCount) {
      const out = []; let c = 0;
      B.photos.forEach((p, k) => {
        while (B.chapters[c] && (p.pages ? p.pages[1] >= B.chapters[c][1] : false)) { const h = document.createElement('h2'); h.textContent = B.chapters[c++][0]; out.push(h); }
        const b = document.createElement('button'), im = new Image(), s = document.createElement('span');
        b.className = 'chip'; b.dataset.k = k; im.loading = 'lazy'; im.alt = p.alt; im.src = `photos/thumb/${p.id}.avif`; s.textContent = p.label;
        b.append(im, s); b.addEventListener('click', () => { shut(); moved(); open(k); });
        out.push(b);
      });
      indexIn.replaceChildren(...out);
    }
    indexIn.querySelectorAll('.chip').forEach(b => b.setAttribute('aria-current', Number(b.dataset.k) === views[v].k));
    index.hidden = false; root.classList.add('veiled'); behind(true);
    const here = indexIn.querySelector('[aria-current="true"]');
    here.scrollIntoView({ block: 'center' }); here.focus({ preventScroll: true });
  }
  function shut() { index.hidden = true; root.classList.remove('veiled'); behind(false); if (from) from.focus({ preventScroll: true }); else document.activeElement.blur(); }
  /* a click leaves no button holding the keyboard, so space goes on turning pages */
  addEventListener('click', e => { if (e.detail) e.target.closest?.('button')?.blur(); });
  $('list').addEventListener('click', list);
  $('shut').addEventListener('click', shut);

  /* ---------- the rest of the chrome ---------- */

  /* android turns the screen itself once it is full. an iphone can do neither */
  const full = () => document.fullscreenElement ? document.exitFullscreen() : document.documentElement.requestFullscreen?.().then(() => views === lying && screen.orientation.lock?.('landscape')).catch(() => {});
  $('zoom').addEventListener('click', () => closer(W() / 2, H() / 2, true));
  $('one').addEventListener('click', () => { single = !single; $('one').textContent = single ? 'both pages.' : 'one page.'; moved(); getSelection()?.removeAllRanges(); use(pick()); S0 = 0; go(v); });
  $('full').hidden = !document.fullscreenEnabled;
  $('full').addEventListener('click', full);
  document.addEventListener('fullscreenchange', () => $('full').setAttribute('aria-pressed', !!document.fullscreenElement));

  if (touch) hint.textContent = hint.dataset.touch;
  function moved() { hint.classList.add('away'); $('turn').classList.add('away'); }
  const idle = parseFloat(getComputedStyle(document.documentElement).getPropertyValue('--idle-after')) || 2600;
  let sleep;
  const wake = () => { root.classList.remove('idle'); clearTimeout(sleep); sleep = setTimeout(() => { if (!touch && views[v].k !== 0 && views[v].k !== last) root.classList.add('idle'); }, idle); };
  ['pointermove', 'pointerdown', 'keydown', 'wheel'].forEach(t => addEventListener(t, wake, { passive: true }));

  /* ---------- start ---------- */

  const at = () => { const h = location.hash.slice(1), n = Number((h.match(/^p(\d+)$/) || [])[1]);
    const k = B.photos.findIndex(p => p.hash === h || p.pages?.includes(n)); return [Math.max(k, 0), n]; };
  use(views);
  open(...at()); wake();
  addEventListener('hashchange', () => { if (!index.hidden) shut(); open(...at()); });
  Promise.all([fetch('text.json').then(r => r.json()), ...FACE.slice(0, 4).map(f => document.fonts.load(f))])
    .then(([t]) => { text = t; later(views[v].k); edges(); }).catch(() => {});
})();
