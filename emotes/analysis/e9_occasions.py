"""What time of day, on air or off, films and big days bring out. Each person counts once per emote per hour, so one spammer can't carry an emote.
Needs c9_hours.py, c10_regulars.py, c8_streams.py, DGG DVR's vods.json, and ext/movies.csv (https://dinkdonk.mov/history/export.csv)."""
from common import *
import numpy as np, pandas as pd, glob
t0 = time.time(); O = W + '/work/out/'; c = con(tag='e9', mem='1500MB', th=6); nE = len(EM)
d = c.execute(f"select epoch(h)::BIGINT//3600 h,e,u from '{O}hr/*.parquet' where e>=0").fetchnumpy(); h0 = int(d['h'].min()); h = d['h'] - h0; nH = int(h.max()) + 1
A = np.zeros((nH, nE), 'f4'); A[h, d['e']] = d['u']; T = A.sum(1).astype('f8')
ix = pd.to_datetime((np.arange(nH) + h0) * 3600, unit='s', utc=True).tz_convert('America/New_York'); hr = ix.hour.values; mo = (ix.year * 12 + ix.month).values
first = {}
for t, e, a, z in N['rows']: first[e] = min(first.get(e, '9'), a)
F = np.array([pd.Timestamp(first[e][:10], tz='UTC').timestamp() // 3600 - h0 for e in range(nE)])
rg = c.execute(f"select * from '{O}regulars.parquet'").df(); TOP = np.ones((nE, 8)); TOP[rg.e, rg.b] = rg.top; NB = np.zeros((nE, 8)); NB[rg.e, rg.b] = rg.n
one = (np.where(NB > 0, TOP, 0) * NB).sum(1) / np.maximum(NB.sum(1), 1); fair = one <= .12  # nobody supplies more than 12% of it
out = {}; show = lambda r: ', '.join(f'{n} {l}' for n, l, *_ in r)

# On air or not, hour of day, films: against the rest of the same month
VS = [v for v in json.load(open(WS + 'dgg-dvr/site/data/vods.json', encoding='utf8')) if v.get('start') and v['start'] > 1672531200]; live = np.zeros(nH); l0 = int(1672531200 // 3600 - h0)
for v in VS:
    a = v['start'] / 3600 - h0; b = a + v['duration'] / 3600
    for i in range(max(int(a), 0), min(int(b) + 1, nH)): live[i] += max(0, min(b, i + 1) - max(a, i))
def split(on, off, big=3000):
    o_ = np.zeros(nE); x_ = np.zeros(nE); v_ = np.zeros(nE); n = 0
    for m in np.unique(mo[l0:]):
        i = on & (mo == m); j = off & (mo == m); i[:l0] = False; j[:l0] = False
        if T[i].sum() < 500 or T[j].sum() < 500: continue
        # an emote added mid-month is only compared from the hour it went live
        sh = A[j].sum(0) / T[j].sum(); o = A[i].sum(0); x = T[i].sum() * sh; ok = F < np.nonzero(mo == m)[0][0]; o_ += o * ok; x_ += x * ok; v_ += ((o - x) * ok) ** 2; n += 1
    return (o_ + 50) / (x_ + 50), (o_ - x_) / np.sqrt(np.maximum(v_, 1)), o_ + x_ > big
top = lambda l, z, g, k, zm=3.5: [[EM[e], round(float(l[e]), 1), round(float(z[e]), 1)] for e in sorted(np.nonzero(g & (z > zm) & fair)[0], key=lambda e: -l[e])[:k]]
on, off = live > .9, live == 0
l, z, g = split(on, off); out['live'] = top(l, z, g, 12); l, z, g = split(off, on); out['off'] = top(l, z, g, 12); print('live', show(out['live'])); print('off', show(out['off'])); out['livehrs'] = round(float(live[l0:].sum())); out['onair'] = [round(float(live[l0:][hr[l0:] == q].mean()) * 100) for q in range(24)]
q3 = hr // 3; B = [split(q3 == b, q3 != b) for b in range(8)]; pick = []
for b in [2, 3, 4, 5, 6, 7, 0, 1]:  # two emotes for each three hours, from 6 am
    g = B[b][2] & (B[b][1] > 3.5) & (TOP[:, b] <= .12) & fair
    pick += [int(e) for e in sorted(np.nonzero(g)[0], key=lambda e: -B[b][0][e]) if e not in pick and B[b][0][e] >= 1.25 and max(range(8), key=lambda k: B[k][0][e]) == b][:2]
out['hours'] = {'e': [EM[e] for e in pick], 'v': [[round(float(B[b][0][e]), 2) for b in range(8)] for e in pick]}; print('hours', out['hours'])
for b in range(8): print(b * 3, show(top(*B[b], 9)))
night = (hr < 8); print('off-air night against off-air day', show(top(*split(night & off, ~night & off), 12)))
mv = pd.read_csv(W + '/ext/movies.csv'); s = pd.to_datetime(mv.watched_at_utc, utc=True); s = s[(mv.type == 'movie') & s.notna()]; hi = np.array([int(x.timestamp()) // 3600 - h0 for x in s]); hi = hi[(hi > l0) & (hi < nH - 3)]
film = np.zeros(nH, bool); film[hi] = True; film[hi + 1] = True; l, z, g = split(film & off, ~film & off); out['film'] = top(l, z, g, 10); out['films'] = len(hi); print('films, against other off-air hours', show(out['film']))

# Debates on stream, against the rest of the same stream (messages, from the 10-second counts)
R = O + 'tr/'; ch = pd.concat([pd.read_parquet(f) for f in glob.glob(R + 'chap*')]); ch = ch[ch.x.str.match(r'\s*(talking w|convo w|debate|event)', case=False) & ch.x.str.lower().str.contains('debat')]
bn = pd.concat([pd.read_parquet(f) for f in glob.glob(R + 'bins*')]); o_ = np.zeros(nE); x_ = np.zeros(nE); v_ = np.zeros(nE); n = 0
for s, b in bn[bn.s.isin(ch.s.unique())].groupby('s'):
    i = np.zeros(len(b), bool)
    for r in ch[ch.s == s].itertuples(): i |= ((b.t >= r.a + 15) & (b.t < r.b + 15)).values
    p, q = (np.bincount(b.e.values[k], b.n.values[k], nE) for k in (i, ~i))
    if p.sum() < 200 or q.sum() < 200: continue
    x = p.sum() * q / q.sum(); o_ += p; x_ += x; v_ += (p - x) ** 2; n += 1
out['debate'] = top((o_ + 50) / (x_ + 50), (o_ - x_) / np.sqrt(np.maximum(v_, 1)), o_ + x_ > 1500, 8, 3); out['debates'] = n; print('debates', n, show(out['debate']))

# Big days: against the same hours on the 14 days before and after. z is in units of how much the emote's share moves between those days.
def day(s, q):
    i = int(pd.Timestamp(s, tz='America/New_York').timestamp() // 3600 - h0); o = A[i:i + q].sum(0); t = T[i:i + q].sum(); step = max(24, -(-q // 24) * 24)
    C = [(A[j:j + q].sum(0), T[j:j + q].sum()) for k in range(-14 * 24 // step, 14 * 24 // step + 1) if k and (j := i + k * step) >= 0 and j + q <= nH]
    C = [x for x in C if x[1] > 200]; o2 = np.stack([x[0] for x in C]); t2 = np.array([x[1] for x in C]); s_ = o2.sum(0) / t2.sum(); x = t * s_
    v = np.log((o2 + 5) / (t2[:, None] * s_ + 5)); return o, x, np.log((o + 5) / (x + 5)) / np.sqrt(v.var(0) + 1 / (x + 5)), F < i - 336, t
def big(name, S, q, k=8, need=1, mino=40):
    R = [day(s, q) for s in S]; ok = np.stack([r[3] for r in R]); o = sum(r[0] * r[3] for r in R); x = sum(r[1] * r[3] for r in R); z = sum(r[2] * r[3] for r in R) / np.sqrt(np.maximum(ok.sum(0), 1))
    l = (o + 10) / (x + 10); g = (o >= mino) & (z > 3.5) & (l > 1.4) & (sum((r[2] > 1) & r[3] for r in R) >= need)
    r = [[EM[e], round(float(l[e]), 1), round(float(z[e]), 1), int(o[e])] for e in sorted(np.nonzero(g)[0], key=lambda e: -l[e])[:k]]; print(f'{name} [{len(S)}]:', ', '.join(f'{n} {a} (z{b}, {m})' for n, a, b, m in r)); return r
E = {'el16': ['2016-11-08 18:00'], 'el20': ['2020-11-03 18:00'], 'el24': ['2024-11-05 18:00'], 'mid18': ['2018-11-06 18:00'], 'mid22': ['2022-11-08 18:00'], 'mid26': ['2026-11-03 18:00']}
out['days'] = {k: big(k, v, 9) for k, v in E.items()}
out['days']['deb16'] = big('deb16', ['2016-09-26 21:00', '2016-10-09 21:00', '2016-10-19 21:00'], 2); out['days']['deb20'] = big('deb20', ['2020-09-29 21:00', '2020-10-22 21:00'], 2); out['days']['deb24j'] = big('deb24j', ['2024-06-27 21:00'], 2); out['days']['deb24s'] = big('deb24s', ['2024-09-10 21:00'], 2)
for k, s, q in [('jan6', '2021-01-06 13:00', 9), ('bidenout', '2024-07-21 14:00', 8), ('oly20', '2020-09-26 12:00', 72)]: out['days'][k] = big(k, [s], q)
Y = range(2014, 2027); ok = lambda L: [s for s in L if int(pd.Timestamp(s, tz='America/New_York').timestamp() // 3600 - h0) + 24 < nH]
for k, md, q in [('birthday', '12-12', 24), ('xmas', '12-25', 24), ('halloween', '10-31', 24), ('newyear', '01-01', 3)]: out['days'][k] = big(k, ok([f'{y}-{md} 00:00' for y in Y if not (y == 2014 and md == '01-01')]), q, need=3)
json.dump(out, open(O + 'occ.json', 'w')); print(round(time.time() - t0), 's')
