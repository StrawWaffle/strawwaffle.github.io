// One emote's numbers, drawn the same way on /emotes/ and /emotes/stats/.
// Data: /emotes/stats/emotes.json (built by emotes/analysis/, see its README).
window.EmoteStats = (() => {
  const BASE = '/emotes/stats/';
  const MONTHS = ['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];
  let p = null;
  // Popularity is uses per 1,000 emotes typed ('e'), uses per 1,000 messages ('m'), or the share of the month's emote users who typed it ('p').
  // One choice for the whole page.
  let unit = 'e';
  const UNIT = { e: 'emotes', m: 'messages', p: 'people' }, CAP = { e: 'Uses per 1,000 emotes typed', m: 'Uses per 1,000 messages', p: 'Share of the people using emotes who typed it' };
  // An emote's monthly numbers in that unit, from its first month on, and its best month.
  const series = (d, e) => unit === 'p' ? e.q : unit === 'm' ? e.s[1] : e.s[1].map((x, i) => x / d.per[e.s[0] + i]);
  const peak = (e) => month({ e: e.pe, m: e.pk, p: e.pp }[unit]);
  document.addEventListener('click', (ev) => {
    const b = ev.target.closest('.unit [data-u]'); if (b) setUnit(b.dataset.u);
  });
  function setUnit(u) {
    if (u === unit || !Object.hasOwn(UNIT, u)) return;
    unit = u;
    document.querySelectorAll('.unit [data-u]').forEach((x) => x.setAttribute('aria-pressed', x.dataset.u === unit));
    document.querySelectorAll('[data-cap]').forEach((x) => { x.textContent = CAP[unit]; });
    document.dispatchEvent(new Event('es-unit'));
  }
  function unitSwitch() {
    const s = el('span', 'unit'); s.setAttribute('role', 'group'); s.setAttribute('aria-label', 'Out of all');
    for (const u in UNIT) { const b = el('button', null, UNIT[u]); b.type = 'button'; b.dataset.u = u; b.setAttribute('aria-pressed', u === unit); s.append(b); }
    return s;
  }
  const load = () => p || (p = fetch(BASE + 'emotes.json').then((r) => { if (!r.ok) throw new Error(r.status); return r.json(); }).catch((e) => { p = null; throw e; }));
  const el = (tag, cls, text) => { const x = document.createElement(tag); if (cls) x.className = cls; if (text != null) x.textContent = text; return x; };
  const num = (n) => n >= 1e6 ? (n / 1e6).toFixed(n >= 1e7 ? 0 : 1) + ' million' : n.toLocaleString('en-US');
  const month = (m) => `${MONTHS[+m.slice(5, 7) - 1]} ${m.slice(0, 4)}`;
  const at = (d, i) => { const k = +d.months[0].slice(5, 7) - 1 + i, y = +d.months[0].slice(0, 4) + Math.floor(k / 12); return `${MONTHS[k % 12]} ${y}`; };
  const short = (n) => n.length > 22 ? n.slice(0, 20) + '…' : n;

  // A still from the atlas, size px square.
  function pic(d, name, size) {
    const s = el('span', 'spr'), i = d.atlas.pos[name];
    s.style.cssText = `display:inline-block;flex:none;width:${size}px;height:${size}px;vertical-align:middle;`;
    s.setAttribute('aria-hidden', 'true');
    if (i != null) s.style.cssText += `background:url(${BASE}atlas.webp) ${-(i % d.atlas.cols) * size}px ${-Math.floor(i / d.atlas.cols) * size}px/${d.atlas.cols * size}px ${d.atlas.rows * size}px no-repeat;`;
    return s;
  }

  function spark(d, e) {
    const box = el('div', 'es-spark'), head = el('p', 'es-cap'), body = el('div');
    const c = el('span', null, CAP[unit]); c.dataset.cap = ''; head.append('Out of all ', unitSwitch()); const h2 = el('p', 'es-cap'); h2.append(c, ', by month'); box.append(head, h2, body); body.append(...sparkIn(d, e));
    document.addEventListener('es-unit', function f() { if (box.isConnected) body.replaceChildren(...sparkIn(d, e)); else document.removeEventListener('es-unit', f); });
    return box;
  }
  function sparkIn(d, e) {
    const NS = 'http://www.w3.org/2000/svg', W = 640, H = 120, n = d.months[1], a = e.s[0], v = series(d, e), r2 = (x) => +x.toPrecision(2) + (unit === 'p' ? '%' : ''), pk = peak(e);
    const mk = (t, o) => { const x = document.createElementNS(NS, t); for (const k in o) x.setAttribute(k, o[k]); return x; };
    const top = Math.max(...v) || 1, X = (i) => i / (n - 1) * W, Y = (y) => H - y / top * (H - 6);
    const svg = mk('svg', { viewBox: `0 0 ${W} ${H}`, preserveAspectRatio: 'none', role: 'img', 'aria-label': `${CAP[unit]} by month, from ${at(d, a)}, highest ${r2(top)} in ${pk}` });
    const pts = v.map((y, i) => `${X(a + i).toFixed(1)},${Y(y).toFixed(1)}`);
    svg.append(mk('path', { d: `M${X(a).toFixed(1)},${H}L${pts.join('L')}L${X(a + v.length - 1).toFixed(1)},${H}Z`, fill: 'var(--s1)', opacity: .15 }));
    svg.append(mk('path', { d: 'M' + pts.join('L'), fill: 'none', stroke: 'var(--s1)', 'stroke-width': 2, 'stroke-linejoin': 'round', 'vector-effect': 'non-scaling-stroke' }));
    const line = mk('line', { y1: 0, y2: H, stroke: 'var(--soft)', 'vector-effect': 'non-scaling-stroke', visibility: 'hidden' });
    svg.append(line);
    const cap = el('p', 'es-cap'), still = `Highest ${r2(top)} in ${pk}.`;
    cap.textContent = still;
    svg.addEventListener('pointermove', (ev) => {
      const r = svg.getBoundingClientRect(), i = Math.round((ev.clientX - r.left) / r.width * (n - 1));
      line.setAttribute('x1', X(i)); line.setAttribute('x2', X(i)); line.setAttribute('visibility', 'visible');
      cap.textContent = `${at(d, i)}: ${r2(v[i - a] ?? 0)}.`;
    });
    svg.addEventListener('pointerleave', () => { line.setAttribute('visibility', 'hidden'); cap.textContent = still; });
    const ax = el('div', 'es-ax'); for (let y = 2014; y <= 2026; y += 4) { const s = el('span', null, y); s.style.left = X((y - 2014) * 12) / W * 100 + '%'; ax.append(s); }
    return [svg, ax, cap];
  }

  function card(d, name, go) {
    const e = d.emotes[name], box = el('div', 'es-card');
    if (!e) { box.append(el('p', null, 'Used fewer than 500 times, or too new, so there are no numbers yet.')); return box; }
    const bits = [`Typed ${num(e.n)} times by about ${num(e.u)} people. That's #${e.r} of ${Object.keys(d.emotes).length} since 2014`];
    bits[0] += e.r26 ? `, and #${e.r26} this year.` : '.';
    bits.push(`${e.al}% of the messages it appears in are nothing but emotes.`);
    if (e.x) bits.push(`Removed around ${month(e.x)}.`);
    if (e.one) bits.push(`One person typed ${e.one}% of the uses since 2024.`);
    if (e.rc) bits.splice(1, 0, `In a typical month this year ${e.rc[0]}% of the people using emotes typed it, about ${Math.round(e.rc[1])} times each.`);
    box.append(el('p', null, bits.join(' ')), spark(d, e));
    const dl = el('dl', 'es-dl');
    const row = (t, v) => { dl.append(el('dt', null, t)); const dd = el('dd'); dd.append(...[].concat(v)); dl.append(dd); };
    const wl = (w) => w.map((x) => x[0]).join(', ');
    if (e.t) row('Typed with it', wl(e.t));
    if (e.sp) row('Said on stream before it', wl(e.sp));
    if (e.m) row('Mood of the words', `${e.m[0] > 0 ? '+' : e.m[0] < 0 ? '−' : ''}${Math.abs(e.m[0]).toFixed(2)} (average −0.12, scale −1 to +1)` + (e.em && e.em.length ? `, more ${e.em.map((x) => x[0]).join(', ')} than usual` : ''));
    const list = (ns) => ns.map((n) => { const b = el(go ? 'button' : 'span', 'es-n'); if (go) { b.type = 'button'; b.addEventListener('click', () => go(n)); } b.title = n; b.append(pic(d, n, 24), el('span', null, short(n))); return b; });
    if (e.nw) row('Used with the same words', list(e.nw));
    if (e.nm) row('Typed in the same message', list(e.nm));
    if (e.np) row('Used by the same people', list(e.np));
    if (e.nt) row('Used at the same moments', list(e.nt));
    box.append(dl); return box;
  }
  return { unit: () => unit, setUnit, series, load, card, pic, el, num, month, at, short };
})();
