(() => {
  const S = JSON.parse(document.getElementById('data').textContent), ES = window.EmoteStats, { el, pic, short } = ES;
  const $ = (i) => document.getElementById(i), NS = 'http://www.w3.org/2000/svg';
  const mk = (t, o, txt) => { const x = document.createElementNS(NS, t); for (const k in o) x.setAttribute(k, o[k]); if (txt != null) x.textContent = txt; return x; };
  const MON = ['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];
  const tip = $('tip');
  const showTip = (x, y, t) => { tip.textContent = t; tip.hidden = false; const r = tip.getBoundingClientRect(); tip.style.left = Math.max(4, Math.min(x + 14, innerWidth - r.width - 6)) + 'px'; tip.style.top = (y + r.height + 20 > innerHeight ? y - r.height - 12 : y + 16) + 'px'; };
  const hideTip = () => { tip.hidden = true; };

  // Every chart also comes as numbers.
  function table(after, heads, rows, label = 'Show the numbers') {
    const d = el('details'), s = el('summary', null, label); d.append(s);
    d.addEventListener('toggle', () => { if (d.children.length > 1) return; const w = el('div', 'scroll'), t = el('table'), h = el('tr'); w.tabIndex = 0; heads.forEach((x) => { const c = el('th', null, x); c.scope = 'col'; h.append(c); }); const th = el('thead'); th.append(h); const b = el('tbody'); rows.forEach((r) => { const tr = el('tr'); r.forEach((c, i) => { const q = el(i ? 'td' : 'th', null, c); if (!i) q.scope = 'row'; tr.append(q); }); b.append(tr); }); t.append(th, b); w.append(t); d.append(w); });
    after.after(d); return d;
  }

  // Line chart. series: [{name, v:[y|null], color, lo, hi, at, dy}]. xl(i) names a point, ticks: [[i, text]].
  // Pass a function instead of options when the chart depends on the per-emotes / per-messages switch.
  function lines(id, src) {
    const box = $(id), get = typeof src === 'function' ? src : () => src; let o = get();
    const draw = () => {
      const W = box.clientWidth, H = o.h, L = 38, R = o.r ?? 14, T = 14, B = 24, n = o.n; if (!W) return;
      const X = (i) => L + (i - (o.x0 || 0)) / (n - 1) * (W - L - R), Y = (v) => T + (o.max - v) / (o.max - o.min) * (H - T - B);
      const svg = mk('svg', { viewBox: `0 0 ${W} ${H}`, height: H, role: 'img', 'aria-label': o.label, tabindex: 0 });
      for (const t of o.yt) { svg.append(mk('line', { x1: L, x2: W - R, y1: Y(t), y2: Y(t), stroke: 'var(--rule)' }), mk('text', { x: L - 6, y: Y(t) + 4, 'text-anchor': 'end' }, (o.yf || String)(t))); }
      let last = -99; for (const [i, t] of o.ticks) { if (X(i) - last < 42) continue; last = X(i); svg.append(mk('text', { x: X(i) > W - 24 ? W : X(i), y: H - 6, 'text-anchor': X(i) > W - 24 ? 'end' : 'middle' }, t)); }
      if (o.ref != null) svg.append(mk('line', { x1: L, x2: W - R, y1: Y(o.ref), y2: Y(o.ref), stroke: 'var(--soft)', 'stroke-width': 1.5, 'stroke-dasharray': '6 4' }));
      const path = (v) => { let s = '', on = false; v.forEach((y, i) => { if (y == null) { on = false; return; } s += (on ? 'L' : 'M') + X(i + (o.x0 || 0)).toFixed(1) + ',' + Y(y).toFixed(1); on = true; }); return s; };
      for (const s of o.series) if (s.lo) svg.append(mk('path', { d: path(s.hi) + 'L' + s.lo.map((y, i) => X(i + (o.x0 || 0)).toFixed(1) + ',' + Y(y).toFixed(1)).reverse().join('L') + 'Z', fill: s.color, opacity: .2 }));
      for (const s of o.series) svg.append(mk('path', { d: path(s.v), fill: 'none', stroke: s.color, 'stroke-width': 2, 'stroke-linejoin': 'round', 'stroke-linecap': 'round' }));
      for (const s of o.series) if (s.at != null) { const t = mk('text', { class: 'lab', x: X(s.at), y: Y(s.v[s.at - (o.x0 || 0)]) + (s.dy ?? -10), 'text-anchor': s.an || 'middle', style: 'paint-order:stroke;stroke:var(--page);stroke-width:4px' }, s.name); svg.append(t); }
      const cur = mk('line', { y1: T, y2: H - B, stroke: 'var(--soft)', visibility: 'hidden' }), dots = o.series.map((s) => mk('circle', { r: 4.5, fill: s.color, stroke: 'var(--page)', 'stroke-width': 2, visibility: 'hidden' }));
      svg.append(cur, ...dots); let k = n - 1;
      const at = (i, cx, cy) => { k = i; cur.setAttribute('x1', X(i + (o.x0 || 0))); cur.setAttribute('x2', X(i + (o.x0 || 0))); cur.setAttribute('visibility', 'visible'); o.series.forEach((s, j) => { const y = s.v[i]; dots[j].setAttribute('visibility', y == null ? 'hidden' : 'visible'); if (y != null) { dots[j].setAttribute('cx', X(i + (o.x0 || 0))); dots[j].setAttribute('cy', Y(y)); } }); const r = svg.getBoundingClientRect(); showTip(cx ?? r.left + X(i + (o.x0 || 0)), cy ?? r.top + 30, o.xl(i) + '\n' + o.series.filter((s) => s.v[i] != null).map((s) => (o.series.length > 1 ? s.name + ' ' : '') + (o.vf || o.yf || String)(s.v[i], s, i)).join('\n')); };
      const off = () => { cur.setAttribute('visibility', 'hidden'); dots.forEach((d) => d.setAttribute('visibility', 'hidden')); hideTip(); };
      svg.addEventListener('pointermove', (e) => { const r = svg.getBoundingClientRect(); at(Math.max(0, Math.min(n - 1, Math.round((e.clientX - r.left - L) / (W - L - R) * (n - 1)))), e.clientX, e.clientY); });
      svg.addEventListener('pointerleave', off); svg.addEventListener('blur', off); svg.addEventListener('focus', () => { if (svg.matches(':focus-visible')) at(k); });
      svg.addEventListener('keydown', (e) => { const d = { ArrowLeft: -1, ArrowRight: 1 }[e.key]; if (d) { e.preventDefault(); at(Math.max(0, Math.min(n - 1, k + d))); } });
      box.replaceChildren(svg);
    };
    const nums = () => table(box, [o.xh || 'When', ...o.series.map((s) => s.name)], Array.from({ length: n_(o) }, (_, i) => [o.xl(i), ...o.series.map((s) => s.v[i] == null ? '' : (o.vf || o.yf || String)(s.v[i], s, i))]));
    redraws.push(draw); draw(); let t = nums();
    const again = () => { o = get(); draw(); const was = t.open; t.remove(); t = nums(); t.open = was; };
    if (get === src) document.addEventListener('es-unit', again);
    return again;
  }
  const n_ = (o) => o.n, redraws = [];
  let rw = innerWidth, rt; addEventListener('resize', () => { if (innerWidth === rw) return; rw = innerWidth; clearTimeout(rt); rt = setTimeout(() => redraws.forEach((f) => f()), 120); });

  const pc = (v) => v + '%', mname = (i) => `${MON[i % 12]} ${2014 + Math.floor(i / 12)}`, qname = (i) => `${MON[i % 4 * 3]} to ${MON[i % 4 * 3 + 2]} ${2014 + Math.floor(i / 4)}`;
  const yearsBy = (n) => Array.from({ length: 13 }, (_, i) => [i * n, String(2014 + i)]);
  lines('share', { h: 300, n: S.share[0].length, min: 0, max: 100, yt: [0, 25, 50, 75, 100], yf: pc, ticks: yearsBy(12), xl: mname, label: 'Share of messages with an emote rose from 29% to 78%, emote-only messages from 15% to 40%', series: [{ name: 'Any emote', v: S.share[0], color: 'var(--s1)', at: 100, dy: -14 }, { name: 'Nothing but emotes', v: S.share[1], color: 'var(--s2)', at: 100, dy: 42 }] });
  lines('laugh', () => { const lg = S.laugh[ES.unit()], lmax = Math.ceil(Math.max(...['LUL', 'PepeLaugh', 'LULW', 'OMEGALUL'].flatMap((k) => lg[k])) / 20) * 20; return { h: 340, n: lg.LUL.length, min: 0, max: lmax, yf: ES.unit() === 'p' ? pc : String, yt: Array.from({ length: lmax / 40 + 1 | 0 }, (_, i) => i * 40), ticks: yearsBy(4), xl: qname, label: 'LUL led until 2019, then PepeLaugh and LULW, then OMEGALUL from 2020', series: [['LUL', 'var(--s4)'], ['PepeLaugh', 'var(--s2)'], ['LULW', 'var(--s3)'], ['OMEGALUL', 'var(--s1)']].map(([k, c]) => ({ name: k, v: lg[k], color: c, at: { LUL: 14, PepeLaugh: 21, LULW: 38, OMEGALUL: 34 }[k], dy: { LULW: -12, PepeLaugh: -8 }[k] ?? -10, an: k === 'PepeLaugh' ? 'start' : 'middle' })) }; });
  lines('top10', { h: 200, n: 13, min: 0, max: 80, yt: [0, 20, 40, 60, 80], yf: pc, ticks: yearsBy(1), xl: (i) => String(2014 + i), xh: 'Year', label: 'The top ten fell from 67% of emotes typed in 2014 to 27% in 2026', series: [{ name: 'Top ten', v: S.top10, color: 'var(--s1)' }] });
  lines('life', () => { const lc = S.life[ES.unit()].curve; return { h: 300, n: lc.length, min: 0, max: 1.6, ref: 1, yt: [0, .5, 1, 1.5], ticks: [0, 6, 12, 18, 24, 30, 36].map((m) => [m, m ? `${m} mo` : 'new']), xh: 'Month', xl: (i) => `${i + 1} month${i ? 's' : ''} in, ${lc[i][0]} emotes`, vf: (v, s, i) => `${v}× (middle half ${lc[i][1]} to ${lc[i][3]})`, label: ES.unit() === 'p' ? 'By people, the middle emote holds at about 1 for a year and 0.9 after three' : 'Middle emote falls to about 0.7 after a year and 0.4 after three', series: [{ name: 'Middle emote', v: lc.map((r) => r[2]), lo: lc.map((r) => r[1]), hi: lc.map((r) => r[3]), color: 'var(--s1)' }] }; });
  lines('variety', { h: 240, n: S.variety.length, min: 0, max: 60, yt: [0, 20, 40, 60], ticks: yearsBy(12), xl: mname, label: 'Different emotes per person per month rose from 7 in January 2014 to over 50 in 2026', series: [{ name: 'Different emotes', v: S.variety, color: 'var(--s2)' }] });
  const lifen = () => { const L = S.life[ES.unit()]; $('lifen').textContent = `${L.up} of the ${L.n12} that are over a year old are ${ES.unit() === 'p' ? 'typed by more people' : 'used more'} than when they were new. ${L.grew.slice(0, 3).map((x) => x[0]).join(', ')} grew most. Of the big arrivals, ${L.fell.slice(0, 3).map((x) => x[0]).join(', ')} fell furthest. The right side of the chart has fewer emotes in it (${L.curve[36][0]} at three years).`; }; lifen(); document.addEventListener('es-unit', lifen);
  const mm = S.mood, qi = (q) => (q.slice(0, 4) - 2014) * 4 + +q[5] - 1, ser = (k) => { const v = Array(52).fill(null), e = Array(52).fill(0); mm[k].forEach(([q, a, b]) => { if (qi(q) >= 0) { v[qi(q)] = a; e[qi(q)] = b; } }); return { v, lo: v.map((x, i) => x - e[i]), hi: v.map((x, i) => x + e[i]) }; };
  lines('mood', { h: 280, n: 52, min: -.35, max: -.05, yt: [-.3, -.2, -.1], yf: (v) => String(v.toFixed(1)).replace('-', '−'), vf: (v) => v.toFixed(2).replace('-', '−'), ticks: yearsBy(4), xl: qname, label: 'Messages without an emote are more negative, and the gap is wider since 2020', series: [{ name: 'With an emote', ...ser(1), color: 'var(--s1)', at: 32, dy: -26 }, { name: 'No emote', ...ser(0), color: 'var(--s4)', at: 34, dy: 34 }] });
  lines('lag', { h: 220, n: S.lag.length, min: 0, max: 24, yt: [0, 8, 16, 24], ticks: S.lag.map(([s], i) => [i, s < 0 ? `${-s} s before` : s ? `${s} s` : 'same time']).filter((_, i) => [0, 3, 4, 5, 7, 9].includes(i)), xh: 'Emote came', xl: (i) => S.lag[i][0] < 0 ? `${-S.lag[i][0]} s before the words` : `${S.lag[i][0]} s after the words`, label: 'The link peaks 10 seconds after the words', series: [{ name: 'Strength', v: S.lag.map((x) => x[1]), color: 'var(--s2)' }] });

  // YEE and PEPE: a histogram
  (() => {
    const box = $('camps'), v = S.camps.one[1], draw = () => {
      const W = box.clientWidth, H = 280, L = 44, B = 40, T = 16, max = 3000, w = (W - L) / 20, svg = mk('svg', { viewBox: `0 0 ${W} ${H}`, height: H, role: 'img', 'aria-label': `${v[0]} people type under 5% YEE, ${v[19]} over 95%, and between 50 and 290 in each step between` }), Y = (n) => T + (max - n) / max * (H - T - B);
      for (const t of [0, 1000, 2000, 3000]) svg.append(mk('line', { x1: L, x2: W, y1: Y(t), y2: Y(t), stroke: 'var(--rule)' }), mk('text', { x: L - 6, y: Y(t) + 4, 'text-anchor': 'end' }, t.toLocaleString('en-US')));
      v.forEach((n, i) => { const y = Y(n), h = Y(0) - y, bw = Math.min(24, w - 2), x = L + i * w + (w - bw) / 2, r = Math.min(4, h); svg.append(mk('path', { d: `M${x},${Y(0)}v${-(h - r)}q0,${-r} ${r},${-r}h${bw - 2 * r}q${r},0 ${r},${r}v${h - r}z`, fill: 'var(--s1)' })); const hit = mk('rect', { x: L + i * w, y: T, width: w, height: H - T - B, fill: 'transparent' }); hit.addEventListener('pointermove', (e) => showTip(e.clientX, e.clientY, `${i * 5} to ${i * 5 + 5}% YEE\n${n.toLocaleString('en-US')} people`)); hit.addEventListener('pointerleave', hideTip); svg.append(hit); });
      svg.append(mk('text', { class: 'lab', x: L + w + 6, y: Y(v[0]) + 12 }, v[0].toLocaleString('en-US')), mk('text', { class: 'lab', x: L + 19.5 * w, y: Y(v[19]) - 7, 'text-anchor': 'middle' }, v[19]), mk('text', { x: L, y: H - 20 }, 'All PEPE'), mk('text', { x: L + (W - L) / 2, y: H - 20, 'text-anchor': 'middle' }, 'Half and half'), mk('text', { x: W, y: H - 20, 'text-anchor': 'end' }, 'All YEE'));
      box.replaceChildren(svg);
    }; redraws.push(draw); draw(); table(box, ['Share YEE', 'People'], v.map((n, i) => [`${i * 5} to ${i * 5 + 5}%`, n]));
  })();

  // The rest needs the pictures and the per-emote file.
  // home is the address to go back to when a dialog closes: the comparison on screen, once someone has changed it.
  let D = null, home = '', dlg = $('dlg');
  const go = (n) => { $('dn').textContent = n; $('dp').replaceChildren(pic(D, n, 32)); $('db').replaceChildren(ES.card(D, n, go)); if (!dlg.open) dlg.showModal(); dlg.scrollTop = 0; hideTip(); history.replaceState(null, '', '#e=' + encodeURIComponent(n)); };
  $('dx').addEventListener('click', () => dlg.close()); dlg.addEventListener('click', (e) => { if (e.target === dlg) dlg.close(); }); dlg.addEventListener('close', () => history.replaceState(null, '', location.pathname + home));
  const em = (n, size = 24) => { const b = el('button', 'em'); b.type = 'button'; b.title = n; b.append(pic(D, n, size), el('span', null, short(n))); b.addEventListener('click', () => go(n)); return b; };
  const grid = (id, heads, rows, cls) => { const t = el('table', cls), h = el('tr'); heads.forEach((x) => { const c = el('th', null, x); c.scope = 'col'; h.append(c); }); const a = el('thead'); a.append(h); const b = el('tbody'); rows.forEach((r) => { const tr = el('tr'); r.forEach((c, i) => { const q = el(i ? 'td' : 'th'); if (!i) q.scope = 'row'; q.append(...[].concat(c)); tr.append(q); }); b.append(tr); }); t.append(a, b); $(id).replaceChildren(t); return t; };

  function bump() {
    const box = $('bump'), COL = { OMEGALUL: 'var(--s1)', LUL: 'var(--s4)', OverRustle: 'var(--s3)', CINEMA: 'var(--s2)' };
    const draw = () => {
      const W = box.clientWidth, H = 500, L = 26, T = 26, cw = (W - L) / 13, rh = (H - T) / 10, X = (k) => L + (k + .5) * cw, Y = (r) => T + (r + .5) * rh, svg = mk('svg', { viewBox: `0 0 ${W} ${H}`, height: H, 'aria-hidden': 'true' }); box.replaceChildren(svg); svg.style.position = 'absolute';
      for (let r = 0; r < 10; r++) svg.append(mk('text', { x: 4, y: Y(r) + 4 }, r + 1)); S.top.forEach((_, k) => svg.append(mk('text', { x: X(k), y: 14, 'text-anchor': 'middle' }, 2014 + k)));
      const pos = {}; S.top.forEach((t, k) => t.forEach(([n], r) => (pos[n] ||= []).push([k, r]))); const paths = {}, btn = {};
      for (const n in pos) { let d = ''; pos[n].forEach(([k, r], i) => { d += (i && pos[n][i - 1][0] === k - 1 ? 'L' : 'M') + X(k) + ',' + Y(r); }); paths[n] = mk('path', { d, fill: 'none', stroke: 'var(--soft)', 'stroke-width': 2, 'stroke-linejoin': 'round' }); svg.append(paths[n]); }
      const mark = (f) => { for (const n in paths) { const on = f ? n === f : COL[n]; paths[n].setAttribute('stroke', on ? COL[n] || 'var(--text)' : 'var(--rule)'); paths[n].setAttribute('stroke-width', on ? 4 : 1.5); btn[n]?.forEach((b) => { b.style.opacity = !f || on ? 1 : .25; }); } };
      S.top.forEach((t, k) => t.forEach(([n, v, w], r) => { const b = el('button', 'pt'); b.type = 'button'; b.setAttribute('aria-label', `${n}, number ${r + 1} in ${2014 + k}`); b.style.cssText = `left:${X(k) - 17}px;top:${Y(r) - 17}px;padding:2px;background:var(--page)`; b.append(pic(D, n, 30)); const say = (e) => { mark(n); const q = b.getBoundingClientRect(); showTip(e.clientX || q.left, e.clientY || q.top, `${n}, #${r + 1} in ${2014 + k}\n${v} per 1,000 emotes typed\n${w} per 1,000 messages`); }; b.addEventListener('pointerenter', say); b.addEventListener('focus', say); const o = () => { mark(); hideTip(); }; b.addEventListener('pointerleave', o); b.addEventListener('blur', o); b.addEventListener('click', () => go(n)); (btn[n] ||= []).push(b); box.append(b); }));
      mark();
    }; redraws.push(draw); draw(); table($('bumpt'), ['Year', ...Array.from({ length: 10 }, (_, i) => '#' + (i + 1))], S.top.map((t, k) => [2014 + k, ...t.map((x) => `${x[0]} (${x[1]})`)]), 'Show as a table (uses per 1,000 emotes typed)');
  }

  function map() {
    const box = $('map'), names = Object.keys(D.emotes).filter((n) => D.emotes[n].p && D.atlas.pos[n] != null), draw = () => {
      const W = box.clientWidth, H = box.clientHeight, X = (p) => 14 + p[0] * (W - 28), Y = (p) => 14 + p[1] * (H - 28), b = {}; box.replaceChildren(); box.classList.remove('dim');
      const off = () => { box.classList.remove('dim'); for (const k in b) b[k].classList.remove('on'); hideTip(); };
      for (const n of names) { const e = D.emotes[n], x = el('button', 'pt'); x.type = 'button'; x.setAttribute('aria-label', n); x.style.cssText = `left:${X(e.p) - 13}px;top:${Y(e.p) - 13}px`; x.append(pic(D, n, 26)); b[n] = x;
        const on = (ev) => { box.classList.add('dim'); [n, ...(e.nw || [])].forEach((k) => b[k]?.classList.add('on')); const q = x.getBoundingClientRect(); showTip(ev.clientX || q.left, ev.clientY || q.top, n + (e.nw ? '\nNearest: ' + e.nw.map(short).join(', ') : '')); };
        x.addEventListener('pointerenter', on); x.addEventListener('focus', on); x.addEventListener('pointerleave', off); x.addEventListener('blur', off); x.addEventListener('click', () => go(n)); box.append(x); }
      for (const [t, x, y] of S.maplabs) { const l = el('span', 'clab', t); l.style.left = X([x, 0]) + 'px'; l.style.top = Y([0, y]) + 'px'; box.append(l); }
    }; redraws.push(draw); draw();
  }

  // Right for on air, left for off air. The scale is logarithmic, so twice and half are the same length.
  function air(OC) {
    const box = $('air'), rows = [...OC.live.slice(0, 10).map((r) => [...r, 1]), ...OC.off.slice(0, 10).reverse().map((r) => [...r, 0])], rh = 30;
    const draw = () => {
      const W = box.clientWidth, lab = W < 600 ? 138 : 220, half = (W - lab) / 2, mid = lab + half, len = (v) => Math.log2(v) / Math.log2(3.1) * (half - 40); box.replaceChildren(); box.style.height = rows.length * rh + 24 + 'px';
      const put = (t, css, cls) => { const x = el('span', cls, t); x.style.cssText = 'position:absolute;white-space:nowrap;font-size:14px;' + css; box.append(x); return x; };
      put('← off air', `right:${W - mid + 8}px;top:0`, 'soft'); put('on air →', `left:${mid + 8}px;top:0`, 'soft');
      rows.forEach(([n, v, , on], i) => { const y = 24 + i * rh, b = em(n); b.style.cssText = `position:absolute;left:0;top:${y}px;height:${rh - 4}px;width:${lab - 8}px;overflow:hidden`; box.append(b);
        const w = len(v), bar = put('', `top:${y + 5}px;height:18px;width:${w}px;left:${on ? mid + 1 : mid - 1 - w}px;background:var(${on ? '--s1' : '--s4'});border-radius:${on ? '0 4px 4px 0' : '4px 0 0 4px'}`); put(v.toFixed(1) + '×', `top:${y + 3}px;` + (on ? `left:${mid + w + 7}px` : `right:${W - mid + w + 7}px`));
        bar.addEventListener('pointermove', (e) => showTip(e.clientX, e.clientY, `${n}: ${v}× as big a share of emotes while Destiny is ${on ? 'on' : 'off'} air`)); bar.addEventListener('pointerleave', hideTip); });
      put('', `left:${mid - .5}px;top:20px;width:1px;height:${rows.length * rh + 4}px;background:var(--soft)`);
    }; redraws.push(draw); draw(); table(box, ['Emote', 'More common', 'Times'], rows.map(([n, v, , on]) => [n, on ? 'on air' : 'off air', v.toFixed(1)]));
  }

  function occasions(OC) {
    const y = OC.days, R = [
      ['Films', `${OC.films.toLocaleString('en-US')} since 2023`, OC.film], ['Debates on stream', `${OC.debates} streams`, OC.debate],
      ['Election night', '5 Nov 2024', y.el24], ['Midterm night', '3 Nov 2026', y.mid26], ['Election night', '3 Nov 2020', y.el20], ['Election night', '8 Nov 2016', y.el16],
      ['Biden and Trump debate', '27 Jun 2024', y.deb24j], ['Harris and Trump debate', '10 Sep 2024', y.deb24s], ['Biden and Trump debates', '29 Sep and 22 Oct 2020', y.deb20], ['Clinton and Trump debates', '26 Sep, 9 and 19 Oct 2016', y.deb16],
      ['YEE vs PEPE Olympics', '26 to 28 Sep 2020', y.oly20], ['Destiny’s birthday', '12 Dec, every year', y.birthday], ['Halloween', '31 Oct, every year', y.halloween], ['Christmas', '25 Dec, every year', y.xmas], ['New Year', 'first three hours', y.newyear]];
    grid('occ', ['', 'Emotes, and how many times their usual share'], R.map(([t, d, r]) => { const w = el('div', 'ow'); r.slice(0, 6).forEach(([n, v]) => { const s = el('span', 'oe'); s.append(em(n), el('span', 'soft', `${v < 10 ? v.toFixed(1) : Math.round(v)}×`)); w.append(s); }); return [[t, el('small', null, d)], w]; }), 'occ');
  }

  // How many people type it against how often each does. Where two pictures would overlap, the more used one is drawn.
  function reach() {
    const box = $('reach'), all = Object.keys(D.emotes).filter((n) => D.emotes[n].rc && D.atlas.pos[n] != null).sort((a, b) => D.emotes[b].n26 - D.emotes[a].n26), named = ['OMEGALUL', 'KYEK', 'FeelsGoodMan', 'BUTTSTINY'];
    const draw = () => {
      const W = box.clientWidth, H = W < 600 ? 420 : 520, L = 34, B = 46, z = W < 600 ? 24 : 28, lg = (v, a, b) => Math.log(v / a) / Math.log(b / a), X = (v) => L + lg(v, 1.6, 85) * (W - L - 16), Y = (v) => H - B - lg(v, 1.4, 100) * (H - B - 16), svg = mk('svg', { viewBox: `0 0 ${W} ${H}`, height: H, 'aria-hidden': 'true' }); box.replaceChildren(svg);
      for (const t of [2, 5, 10, 20, 50]) svg.append(mk('line', { x1: X(t), x2: X(t), y1: 10, y2: H - B, stroke: 'var(--rule)' }), mk('text', { x: X(t), y: H - B + 16, 'text-anchor': 'middle' }, t + '%'), mk('line', { x1: L, x2: W, y1: Y(t), y2: Y(t), stroke: 'var(--rule)' }), mk('text', { x: L - 6, y: Y(t) + 4, 'text-anchor': 'end' }, t));
      svg.append(mk('text', { x: W, y: H - 6, 'text-anchor': 'end' }, 'typed by more people →'), mk('text', { x: 0, y: H - 6 }, '↑ more times each'));
      const put = []; for (const n of [...named, ...all.filter((n) => !named.includes(n))]) { const [r, p] = D.emotes[n].rc, x = X(r), y = Y(p); if (put.some((q) => Math.abs(q[0] - x) < 24 && Math.abs(q[1] - y) < 24)) continue; put.push([x, y]);
        const b = el('button', 'pt'); b.type = 'button'; b.setAttribute('aria-label', `${n}, ${r}% of people, ${p} times each`); b.style.cssText = `left:${x - z / 2}px;top:${y - z / 2}px`; b.append(pic(D, n, z)); const on = (e) => { const q = b.getBoundingClientRect(); showTip(e.clientX || q.left, e.clientY || q.top, `${n}\n${r}% of people typed it\n${p} times each`); }; b.addEventListener('pointerenter', on); b.addEventListener('focus', on); b.addEventListener('pointerleave', hideTip); b.addEventListener('blur', hideTip); b.addEventListener('click', () => go(n)); box.append(b);
        if (named.includes(n)) { const t = el('span', 'clab', n); t.style.cssText = `left:${Math.max(44, Math.min(x, W - 46))}px;top:${y + z * .5 + 9}px;font-size:13px`; box.append(t); } }
    }; redraws.push(draw); draw(); table(box, ['Emote', '% of people', 'Times each'], all.map((n) => [n, ...D.emotes[n].rc]), `Show all ${all.length}`);
  }

  function bees() {
    const box = $('bees'), all = Object.keys(D.emotes).filter((n) => D.emotes[n].m && D.atlas.pos[n] != null).sort((a, b) => D.emotes[b].n - D.emotes[a].n), draw = () => {
      const W = box.clientWidth, sm = W < 600, z = sm ? 25 : 28, keep = new Set(['FeelsBirthdayMan', 'PAINSTINY', 'CUTESTINY', 'TeddYEE', 'TeddyPepe', 'widepeepoHappy', 'dggL', 'DISGUSTINY', 'YIKESTINY']), use = all.filter((n, i) => i < (sm ? 80 : 190) || keep.has(n)), lo = -.56, hi = .5, X = (v) => 16 + (v - lo) / (hi - lo) * (W - 32), put = [];
      use.map((n) => [n, X(D.emotes[n].m[0])]).sort((a, b) => a[1] - b[1]).forEach(([n, x]) => { let y = 0, k = 0; const hit = (q) => put.some((p) => Math.abs(p[1] - x) < z - 1 && Math.abs(p[2] - q) < z - 1); while (hit(y)) { k++; y = (k % 2 ? 1 : -1) * Math.ceil(k / 2) * (z / 2); } put.push([n, x, y]); });
      const m = Math.max(...put.map((p) => Math.abs(p[2]))) + z, H = 2 * m + 44, svg = mk('svg', { viewBox: `0 0 ${W} ${H}`, height: H, 'aria-hidden': 'true' }); box.replaceChildren(svg);
      for (const t of [-.4, -.2, 0, .2, .4]) svg.append(mk('line', { x1: X(t), x2: X(t), y1: 0, y2: H - 40, stroke: 'var(--rule)' }), mk('text', { x: X(t), y: H - 24, 'text-anchor': 'middle' }, (t > 0 ? '+' : t < 0 ? '−' : '') + Math.abs(t))); svg.append(mk('text', { x: 0, y: H - 6 }, '← more negative words'), mk('text', { x: W, y: H - 6, 'text-anchor': 'end' }, 'more positive words →'));
      for (const [n, x, y] of put) { const e = D.emotes[n], b = el('button', 'pt'); b.type = 'button'; b.setAttribute('aria-label', `${n}, mood ${e.m[0]}`); b.style.cssText = `left:${x - z / 2}px;top:${m + y - z / 2}px`; b.append(pic(D, n, z - 1)); const on = (ev) => { const q = b.getBoundingClientRect(); showTip(ev.clientX || q.left, ev.clientY || q.top, `${n} ${e.m[0].toFixed(2).replace('-', '−')} (±${e.m[1].toFixed(2)})` + (e.em && e.em.length ? '\nMore ' + e.em.map((k) => k[0]).join(', ') + ' than usual' : '')); }; b.addEventListener('pointerenter', on); b.addEventListener('focus', on); b.addEventListener('pointerleave', hideTip); b.addEventListener('blur', hideTip); b.addEventListener('click', () => go(n)); box.append(b); }
    }; redraws.push(draw); draw(); const by = all.slice().sort((a, b) => D.emotes[a].m[0] - D.emotes[b].m[0]); table(box, ['Emote', 'Mood', '±'], by.map((n) => [n, D.emotes[n].m[0].toFixed(2), D.emotes[n].m[1].toFixed(2)]), `Show all ${by.length}`);
  }

  function words() {
    const w = (a, k) => (a || []).slice(0, k).map((x) => x[0]).join(', ');
    grid('trig', ['', 'Typed with it', 'Said on stream just before'], ['BINGQILIN', 'CINEMA', 'NoTears', 'MALARKEY', 'monkaS', 'Klappa', 'WICKED', 'BLICKY', 'JAMSTINY', 'PAINSTINY', 'SOY', 'OverRustle', 'dggL', 'DuckerZ'].map((n) => [em(n, 28), w(D.emotes[n].t, 7), w(D.emotes[n].sp, 6)]));
    grid('eras', ['', '2014 to 2017', '2018 to 2020', '2021 to 2023', '2024 to 2026'], Object.entries(S.eras).map(([n, r]) => [em(n, 28), ...r.map((x) => x && x.length ? x.join(', ') : 'too few')]));
  }

  function when() {
    // How much colour it takes before black reads better than white, worked out for each hue on each theme. The better one is always at least 4.5:1.
    const ink = document.documentElement.classList.contains('lit') ? [16, 18] : [70, 74];
    const heat = (id, K, sub, say) => { const t = grid(id, ['', ...K.k], K.e.map((n, i) => [em(n), ...K.v[i].map((v) => v >= 1.15 || v <= .7 ? v.toFixed(1) + '×' : '')]), 'heat');
    [...t.tHead.rows[0].cells].slice(1).forEach((c, i) => c.append(el('small', null, sub(i))));
    [...t.tBodies[0].rows].forEach((r, i) => K.v[i].forEach((v, j) => { const c = r.cells[j + 1], s = Math.max(-1, Math.min(1, Math.log2(v) / 1.2)), a = Math.max(0, Math.abs(s) - .12); c.style.background = `color-mix(in oklab, ${s > 0 ? 'var(--s1)' : 'var(--s4)'} ${Math.round(a * 88)}%, var(--mid))`; c.style.color = a * 88 >= ink[s > 0 ? 0 : 1] ? '#000' : '#fff'; c.addEventListener('pointermove', (e) => showTip(e.clientX, e.clientY, `${K.e[i]}, ${K.k[j]}: ${v}× ${say}`)); c.addEventListener('pointerleave', hideTip); })); };
    heat('kinds', S.kinds, (i) => S.kinds.h[i].toLocaleString('en-US') + ' h', 'its share in the same streams');
    const OC = S.occ, hs = [2, 3, 4, 5, 6, 7, 0, 1], ap = (h) => `${h % 12 || 12} ${h < 12 ? 'am' : 'pm'}`;
    heat('hours', { k: hs.map((b) => ap(b * 3)), e: OC.hours.e, v: OC.hours.v.map((r) => hs.map((b) => r[b])) }, (i) => 'to ' + ap((hs[i] * 3 + 3) % 24), 'its share of the rest of the day');
  }

  // Folded away, so it has no width until it's opened.
  function combos() {
    const box = $('combos'); { const draw = () => { const W = box.clientWidth, rh = 34, max = 220, C = S.combos; if (!W) return; box.replaceChildren(); const lab = W < 600 ? 150 : 240; box.style.height = C.length * rh + 'px'; C.forEach(([n, v, d, s], i) => { const b = em(n); b.style.cssText = `position:absolute;left:0;top:${i * rh}px;height:${rh - 4}px;width:${lab}px`; b.append(...(W < 600 ? [] : [el('span', 'sub', `${+d.slice(8)} ${MON[+d.slice(5, 7) - 1]} ${d.slice(0, 4)}`)])); if (W >= 600) b.lastChild.style.margin = '0'; const bar = el('div'); bar.style.cssText = `position:absolute;left:${lab + 8}px;top:${i * rh + 7}px;height:18px;width:${v / max * (W - lab - 60)}px;background:var(--s1);border-radius:0 4px 4px 0`; const t = el('span', null, v); t.style.cssText = `position:absolute;left:${lab + 14 + v / max * (W - lab - 60)}px;top:${i * rh + 4}px;font-size:14px`; bar.addEventListener('pointermove', (e) => showTip(e.clientX, e.clientY, `${n}, ${v} in a row in ${s < 1 ? 'under a second' : s + ' s'}\n${d}`)); bar.addEventListener('pointerleave', hideTip); box.append(b, bar, t); }); }; redraws.push(draw); draw(); $('cfold').addEventListener('toggle', draw); table(box, ['Emote', 'In a row', 'Date', 'Seconds'], S.combos); }
  }

  function lookup() {
    const byN = Object.keys(D.emotes).sort((a, b) => D.emotes[b].n - D.emotes[a].n), q = $('q'), find = () => { const s = q.value.trim().toLowerCase(), hit = byN.filter((n) => n.toLowerCase().includes(s)); $('found').classList.toggle('few', !s); $('found').replaceChildren(...(hit.length ? hit.slice(0, s ? 40 : 15).map((n) => em(n, 28)) : [el('p', 'sub', 'Nothing matches.')])); }; q.addEventListener('input', find); find();
  }

  let openChart = null;
  // Up to four emotes on one chart. A colour belongs to its emote until that emote is removed.
  function compare() {
    const COL = ['var(--s1)', 'var(--s2)', 'var(--s3)', 'var(--s4)'], slot = ['PEPE', 'YEE', null, null], names = Object.keys(D.emotes), N = D.months[1], r2 = (x) => +x.toPrecision(2);
    const on = () => slot.filter(Boolean), q = $('cq'), msg = $('cmsg'), BY = { m: 'messages', p: 'people' }; let avg = false, mine = false;
    const link = () => '#c=' + on().join(',') + (BY[ES.unit()] ? '&by=' + BY[ES.unit()] : '') + (avg ? '&avg' : '');
    const note = () => { $('clmsg').textContent = ''; if (!mine) return; home = link(); if (!dlg.open) history.replaceState(null, '', location.pathname + home); };
    $('cl').append(...names.slice().sort((a, b) => a.localeCompare(b)).map((n) => { const o = el('option'); o.value = n; return o; }));
    const vals = (n) => { const a = D.emotes[n].s[0], s = ES.series(D, D.emotes[n]), v = Array(N).fill(null); s.forEach((x, i) => { v[a + i] = x; }); if (!avg) return v; const m = v.reduce((t, x) => t + (x || 0), 0) / s.length; return v.map((x) => x == null ? null : x / m); };
    const again = lines('cmp', () => {
      const series = slot.map((n, i) => n && { name: n, v: vals(n), color: COL[i] }).filter(Boolean), top = Math.max(...series.flatMap((s) => s.v)), p = 10 ** Math.floor(Math.log10(top / 4)), step = [1, 2, 5, 10].map((k) => k * p).find((k) => top / k <= 5), yt = Array.from({ length: Math.ceil(top / step) + 1 }, (_, i) => +(i * step).toPrecision(3));
      return { h: 320, n: N, min: 0, max: yt.at(-1), yt, yf: (v) => v + (avg ? '×' : ES.unit() === 'p' ? '%' : ''), vf: (v) => r2(v) + (avg ? '× its average' : ES.unit() === 'p' ? '%' : ''), ref: avg ? 1 : null, ticks: yearsBy(12), xl: mname, label: `Monthly use of ${on().join(', ')} since 2014`, series };
    });
    const show = () => {
      again(); note(); msg.textContent = '';
      $('cpick').replaceChildren(...slot.flatMap((n, i) => { if (!n) return []; const s = el('span', 'cp'), k = el('i'), x = el('button', null, '×'); k.style.background = COL[i]; s.append(k, em(n)); if (on().length > 1) { x.type = 'button'; x.setAttribute('aria-label', 'Remove ' + n); x.addEventListener('click', () => { slot[i] = null; mine = true; show(); q.focus({ preventScroll: true }); }); s.append(x); } return [s]; }));
    };
    const add = () => {
      const t = q.value.trim(), l = t.toLowerCase(); if (!t) return;
      const n = names.find((k) => k === t) || names.find((k) => k.toLowerCase() === l), free = slot.indexOf(null);
      if (!n) { msg.textContent = `No emote called ${t}.`; return; }
      if (on().includes(n)) { msg.textContent = `${n} is already on the chart.`; return; }
      if (free < 0) { msg.textContent = 'Four is the most that fits. Remove one first.'; return; }
      slot[free] = n; q.value = ''; mine = true; show();
    };
    $('cform').addEventListener('submit', (e) => { e.preventDefault(); add(); });
    q.addEventListener('input', (e) => { msg.textContent = ''; if (!e.inputType || e.inputType === 'insertReplacementText') add(); });
    $('cavg').addEventListener('click', (e) => { const b = e.target.closest('button'); if (!b) return; mine = true; setAvg(b.dataset.a === '1'); again(); note(); });
    const setAvg = (v) => { avg = v; [...$('cavg').children].forEach((x) => x.setAttribute('aria-pressed', (x.dataset.a === '1') === v)); };
    $('compare').addEventListener('click', (e) => { if (e.target.closest('[data-u]')) mine = true; }); document.addEventListener('es-unit', note);
    $('clink').addEventListener('click', async () => { const u = location.origin + location.pathname + link(); try { await navigator.clipboard.writeText(u); $('clmsg').textContent = 'Copied.'; } catch (e) { $('clmsg').textContent = u; } });
    // #c=PEPE,YEE&by=people&avg
    openChart = (h) => {
      const [a, ...o] = h.slice(3).split('&'), want = decodeURIComponent(a).split(',').map((x) => x.trim()).filter(Boolean), got = [], no = [];
      for (const w of want) { const n = names.find((k) => k === w) || names.find((k) => k.toLowerCase() === w.toLowerCase()); if (!n) no.push(w); else if (!got.includes(n) && got.length < 4) got.push(n); }
      if (dlg.open) dlg.close();
      if (got.length) { mine = true; slot.fill(null); got.forEach((n, i) => { slot[i] = n; }); setAvg(o.includes('avg')); const by = (o.find((x) => x.startsWith('by=')) || '').slice(3); ES.setUnit(Object.keys(BY).find((k) => BY[k] === by) || 'e'); show(); }
      if (no.length) msg.textContent = `No emote called ${no.map(short).join(' or ')}.`;
      $('compare').scrollIntoView();
    };
    show();
  }

  // The word-only guesser: add up each word's weights, largest totals win.
  let G = null; const say = $('say'), out = $('guess');
  async function guess() {
    try { G ||= await fetch('guess.json').then((r) => { if (!r.ok) throw 0; return r.json(); }); await need(); } catch (e) { out.replaceChildren(el('span', 'sub', 'Couldn’t load the guesser.')); G = null; return; }
    const ws = new Set(((say.value || say.placeholder).toLowerCase().match(/[a-z][a-z']*|\?/g) || []).map((w) => w.replace(/^'+|'+$/g, ''))), v = G.b.slice(); let known = 0;
    for (const w of ws) { const a = Object.hasOwn(G.w, w) ? G.w[w] : null; if (!a) continue; known++; for (let i = 0; i < a.length; i += 2) v[a[i]] += a[i + 1] / 10; }
    out.replaceChildren(...(known ? v.map((x, i) => [x, i]).sort((a, b) => b[0] - a[0]).slice(0, 5).map(([, i]) => em(G.e[i], 40)) : [el('span', 'sub', 'It doesn’t know any of those words.')]));
  }
  say.addEventListener('input', guess);

  let P = null;
  // The two things at the top first, then the charts below one at a time so the page stays responsive.
  const below = async () => { let moved = false; ['wheel', 'touchstart', 'keydown', 'pointerdown'].forEach((k) => addEventListener(k, () => { moved = true; }, { once: true, passive: true }));
    for (const f of [bump, map, bees, words, reach, when, () => air(S.occ), () => occasions(S.occ), combos]) { await new Promise((r) => setTimeout(r)); f(); }
    const t = /^#[a-z]+$/.test(location.hash) && $(location.hash.slice(1)); if (t && !moved) t.scrollIntoView(); };
  const need = () => P || (P = ES.load().then((d) => { D = d; lookup(); compare(); below(); }).catch((e) => { P = null; $('found').replaceChildren(el('p', 'sub', 'Couldn’t load the emote numbers. Reload to try again.')); throw e; }));
  const open = () => { const h = location.hash; if (!/^#[ec]=./.test(h)) return; need().then(() => { if (h[1] === 'c') return openChart(h); const w = decodeURIComponent(h.slice(3)); if (D.emotes[w]) go(w); }).catch(() => {}); };
  const io = new IntersectionObserver((es) => { if (es.some((e) => e.isIntersecting)) { io.disconnect(); guess(); } }, { rootMargin: '200px 0px' }); io.observe($('try'));
  need().catch(() => {}); addEventListener('hashchange', open); open(); addEventListener('scroll', hideTip, { passive: true });
})();
