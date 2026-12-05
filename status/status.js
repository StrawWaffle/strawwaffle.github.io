// Status page. The data comes from UptimeRobot's public status page, whose JSON
// endpoints are undocumented: anything unexpected is shown as "couldn't load"
// with a link to the UptimeRobot page itself.
'use strict';

const PAGE = 'https://stats.uptimerobot.com/aEbOR6lZr7';
const LIST = 'https://stats.uptimerobot.com/api/getMonitorList/aEbOR6lZr7';
const FEED = 'https://stats.uptimerobot.com/api/getEventFeed/aEbOR6lZr7';
const EVERY = 60 * 1000;

// Project pages and the order they appear in, matched on the monitor's name
const PROJECTS = [
  [/glorp/i, '/glorp/'],
  [/radio/i, '/dgg-radio/'],
  [/karaoke/i, '/dgg-karaoke/'],
  [/malaria/i, '/dgg-against-malaria/'],
];

const $ = sel => document.querySelector(sel);
const el = (tag, props = {}, ...kids) => {
  const e = Object.assign(document.createElement(tag), props);
  e.append(...kids);
  return e;
};
const link = (href, text) => el('a', { href, textContent: text });

const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
// "2026-11-30" -> "30 Nov 2026", without going through a timezone
const day = iso => {
  const [y, m, d] = String(iso).split('-').map(Number);
  return y && m && d ? `${d} ${MONTHS[m - 1]} ${y}` : String(iso);
};
// Rounded down, so 99.999 never shows as 100
const pct = r => {
  const n = Math.floor(parseFloat(r) * 100) / 100;
  return Number.isFinite(n) ? `${n}%` : null;
};
const clock = d => d.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });

const STATES = {
  success: ['up', 'UP'],
  danger: ['down', 'DOWN'],
  black: ['paused', 'PAUSED'],
  paused: ['paused', 'PAUSED'],
  notchecked: ['wait', 'NOT CHECKED YET'],
};
const stateOf = m => STATES[m.statusClass] || ['wait', 'NOT CHECKED YET'];

async function getJSON(url) {
  const ctl = new AbortController();
  const t = setTimeout(() => ctl.abort(), 15000);
  try {
    const res = await fetch(url, { cache: 'no-store', signal: ctl.signal });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    return await res.json();
  } finally {
    clearTimeout(t);
  }
}

const validMonitor = m => m && typeof m.name === 'string' && typeof m.statusClass === 'string' && Array.isArray(m.dailyRatios);

async function loadMonitors() {
  const first = await getJSON(`${LIST}?page=1`);
  if (!first || first.status !== 'ok' || !Array.isArray(first.data)) throw new Error('unexpected shape');
  let all = first.data;
  // More than one page of monitors (30 a page) is unlikely, but follow them if so
  const total = first.psp && first.psp.totalMonitors, per = first.psp && first.psp.perPage;
  for (let p = 2; total && per && p <= Math.min(5, Math.ceil(total / per)); p++) {
    const more = await getJSON(`${LIST}?page=${p}`);
    if (more && Array.isArray(more.data)) all = all.concat(more.data);
  }
  if (!all.length || !all.every(validMonitor)) throw new Error('unexpected shape');
  const tz = first.psp && first.psp.timezone;
  return { monitors: all, tz: typeof tz === 'string' ? tz : null };
}

async function loadEvents() {
  const from = Math.floor(Date.now() / 1000) - 30 * 86400;
  const j = await getJSON(`${FEED}?from_date=${from}`);
  if (!j || j.status !== true || !j.results || typeof j.results !== 'object') throw new Error('unexpected shape');
  return Object.values(j.results).filter(e => e && typeof e === 'object');
}

const projectOf = name => {
  const i = PROJECTS.findIndex(([re]) => re.test(name));
  return { order: i < 0 ? PROJECTS.length : i, href: i < 0 ? null : PROJECTS[i][1] };
};

// One day's square: its class and what the tooltip says
function dayInfo(d, m) {
  const created = typeof m.createdAt === 'string' ? m.createdAt.slice(0, 10) : '';
  const r = parseFloat(d && d.ratio);
  const none = !d || d.label === 'black' || m.statusClass === 'notchecked' || (created && d.date < created) || !Number.isFinite(r);
  if (none) return { cls: '', text: `${day(d && d.date)}: no records` };
  return { cls: r >= 99.9 ? 'ok' : r >= 95 ? 'dip' : 'bad', text: `${day(d.date)}: ${pct(r)} up` };
}

function bar(m) {
  const days = m.dailyRatios.slice(-90);
  const info = days.map(d => dayInfo(d, m));
  const tip = el('div', { className: 'tip', hidden: true });
  const wrap = el('div', {
    className: 'bar', tabIndex: 0, role: 'group',
    ariaLabel: `${m.name}, daily uptime for the last ${days.length} days. Use the arrow keys to read each day.`,
  });
  const cells = info.map(x => el('i', { className: x.cls }));
  wrap.append(...cells, tip);
  let sel = -1;
  const show = i => {
    if (sel >= 0) cells[sel].classList.remove('sel');
    sel = Math.max(0, Math.min(cells.length - 1, i));
    cells[sel].classList.add('sel');
    tip.textContent = info[sel].text;
    tip.hidden = false;
    // Keep the tooltip over its day but inside the bar
    const cell = cells[sel], w = wrap.clientWidth, tw = tip.offsetWidth;
    const x = cell.offsetLeft + cell.offsetWidth / 2 - tw / 2;
    tip.style.left = `${Math.max(0, Math.min(w - tw, x))}px`;
  };
  const hide = () => {
    if (sel >= 0) cells[sel].classList.remove('sel');
    sel = -1;
    tip.hidden = true;
  };
  const at = e => {
    const r = wrap.getBoundingClientRect();
    return Math.floor((e.clientX - r.left) / r.width * cells.length);
  };
  wrap.addEventListener('pointermove', e => show(at(e)));
  wrap.addEventListener('pointerdown', e => show(at(e)));
  wrap.addEventListener('pointerleave', () => { if (document.activeElement !== wrap) hide(); });
  wrap.addEventListener('focus', () => show(cells.length - 1));
  wrap.addEventListener('blur', hide);
  wrap.addEventListener('keydown', e => {
    const step = { ArrowLeft: -1, ArrowRight: 1, Home: -Infinity, End: Infinity }[e.key];
    if (step === undefined) return;
    e.preventDefault();
    show(Math.abs(step) === Infinity ? (step < 0 ? 0 : cells.length - 1) : (sel < 0 ? cells.length - 1 : sel + step));
  });
  return { wrap, count: days.length };
}

function uptimeLine(m) {
  if (m.statusClass === 'notchecked') return el('p', { className: 'uptime', textContent: 'No checks yet.' });
  // A monitor younger than the span only has data since it was created; say so
  const created = typeof m.createdAt === 'string' ? m.createdAt.slice(0, 10) : '';
  const age = created ? (Date.now() - Date.parse(created + 'T00:00:00Z')) / 86400000 : Infinity;
  const since = `since ${day(created)}`;
  let parts = [[30, m['30dRatio']], [90, m['90dRatio']]]
    .map(([n, r]) => [age < n ? since : `over ${n} days`, r && pct(r.ratio)])
    .filter(([, v]) => v);
  if (parts.length === 2 && parts[0][0] === parts[1][0]) parts = [parts[0]];
  if (!parts.length) return el('p', { className: 'uptime', textContent: 'Uptime not available.' });
  const p = el('p', { className: 'uptime' });
  parts.forEach(([span, v], i) => {
    if (i) p.append(' · ');
    p.append(el('b', { textContent: v }), ` ${span}`);
  });
  return p;
}

function renderMonitors(monitors) {
  const list = monitors
    .map(m => ({ m, p: projectOf(m.name) }))
    .sort((a, b) => a.p.order - b.p.order || a.m.name.localeCompare(b.m.name));
  const items = list.map(({ m, p }) => {
    const [cls, label] = stateOf(m);
    const { wrap, count } = bar(m);
    return el('li', { className: 'monitor' },
      el('div', { className: 'head' },
        el('h3', { className: 'name' }, p.href ? link(p.href, m.name) : m.name),
        el('span', { className: `state ${cls}`, textContent: label })),
      wrap,
      el('div', { className: 'scale', ariaHidden: 'true' },
        el('span', { textContent: `${count} days ago` }), el('span', { textContent: 'today' })),
      uptimeLine(m));
  });
  $('.monitors').replaceChildren(...items);

  const n = c => monitors.filter(m => stateOf(m)[0] === c).length;
  const down = n('down'), up = n('up'), wait = n('wait'), paused = n('paused');
  const overall = $('.overall');
  $('.monitors').classList.toggle('down', down > 0);
  if (down) {
    const names = monitors.filter(m => stateOf(m)[0] === 'down').map(m => m.name);
    overall.className = 'overall down';
    overall.textContent = down === 1 ? `${names[0]} is down` : `${down} down: ${names.join(', ')}`;
  } else if (wait) {
    overall.className = 'overall wait';
    overall.textContent = up ? `${up} up, ${wait} not checked yet` : 'Not checked yet';
  } else if (up) {
    overall.className = 'overall up';
    overall.textContent = paused ? `All systems up (${paused} paused)` : 'All systems up';
  } else {
    overall.className = 'overall wait';
    overall.textContent = 'All monitors are paused';
  }
}

function renderEvents(events, tz) {
  const box = $('.events');
  const zone = !tz || tz === '+00:00' ? 'UTC' : `UTC${tz}`;
  const items = events.slice(0, 15).map(e => {
    const when = [/^\d{4}-\d\d-\d\d$/.test(e.date) ? day(e.date) : e.date, e.time && `${e.time} ${zone}`].filter(Boolean).join(', ');
    if (e.eventType === 'alrt') {
      const what = `${e.monitor || 'A service'} was down${e.duration ? ` for ${e.duration}` : ''}`;
      const extra = Number(e.alertCount) > 1 ? ` (${e.alertCount} outages)` : '';
      return el('li', {}, el('span', { className: 'when', textContent: when }), `${what}${extra}.`);
    }
    // An announcement written on the UptimeRobot page
    const li = el('li', {}, el('span', { className: 'when', textContent: when }), String(e.title || 'Announcement'));
    if (e.content) li.append(el('p', { textContent: String(e.content).replace(/<[^>]*>/g, '') }));
    return li;
  });
  const h = box.querySelector('h2');
  box.replaceChildren(h, items.length
    ? el('ul', { className: 'incidents' }, ...items)
    : el('p', { className: 'quiet', textContent: 'No incidents in the last 30 days.' }));
}

function eventsFailed() {
  const box = $('.events');
  box.replaceChildren(box.querySelector('h2'),
    el('p', { className: 'quiet' }, 'Couldn’t load the incident history. ', link(`${PAGE}`, 'See it on UptimeRobot'), '.'));
}

let lastGood = null, timer = 0, busy = false;

function notice(...content) {
  const n = $('.notice');
  if (!content.length) { n.hidden = true; return; }
  n.firstElementChild.replaceChildren(...content);
  n.hidden = false;
}

async function refresh() {
  if (busy) return;
  busy = true;
  const [mon, ev] = await Promise.allSettled([loadMonitors(), loadEvents()]);
  busy = false;
  const now = new Date();
  if (mon.status === 'fulfilled') {
    renderMonitors(mon.value.monitors);
    $('.monitors').hidden = false;
    lastGood = now;
    notice();
    $('.updated').textContent = `Last updated ${clock(now)}.`;
  } else if (lastGood) {
    notice(`Couldn’t refresh at ${clock(now)}, so this is still the data from ${clock(lastGood)}. `,
      link(PAGE, 'Check UptimeRobot directly'), '.');
  } else {
    const o = $('.overall');
    o.className = 'overall wait';
    o.textContent = 'Status unavailable';
    $('.monitors').hidden = true; // not the empty room kept for them
    notice('Couldn’t load the status from UptimeRobot just now. ',
      link(PAGE, 'See the status on UptimeRobot'), ' instead. This page tries again every minute.');
  }
  if (ev.status === 'fulfilled') renderEvents(ev.value, mon.status === 'fulfilled' ? mon.value.tz : null);
  else if (!lastGood || mon.status === 'fulfilled') eventsFailed();
}

// Every minute while the tab is visible; straight away on coming back to a stale page
function schedule() {
  clearInterval(timer);
  if (document.hidden) return;
  if (!lastGood || Date.now() - lastGood > EVERY) refresh();
  timer = setInterval(refresh, EVERY);
}
document.addEventListener('visibilitychange', schedule);

// The same light switch as the home page, remembered under the same key
const lights = $('.lights');
const showLights = () => {
  const on = document.documentElement.classList.contains('lit');
  lights.textContent = on ? 'lights off' : 'lights on';
  lights.setAttribute('aria-pressed', String(on));
};
lights.addEventListener('click', () => {
  const on = document.documentElement.classList.toggle('lit');
  try { localStorage.setItem('sw-lights', on ? 'on' : 'off'); } catch (e) {}
  showLights();
});
showLights();

if (document.hidden) refresh();
schedule();
