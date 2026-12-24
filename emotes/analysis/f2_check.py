"""Checks the numbers the page's text quotes."""
from common import *
import numpy as np
st = json.load(open(W + '/out_site/story.json', encoding='utf8'))
d = json.load(open(W + '/out_site/emotes.json', encoding='utf8'))['emotes']
n = [k for k in d if 'p' in d[k]]
xy = np.array([d[k]['p'][:2] for k in n]) * [960, 680]
D = np.linalg.norm(xy[:, None] - xy[None], axis=2)
np.fill_diagonal(D, 1e9)
near = np.argsort(D, 1)[:, :12]
print('of 6 nearest by words, within the 12 closest on the map:', np.mean([len({n[j] for j in near[i]} & set(d[k].get('nw', []))) / 6 for i, k in enumerate(n) if 'nw' in d[k]]), 'chance', 12 / len(n))
v = st['variety']
print('different emotes per person per month, by year', [round(np.mean(v[i:i + 12]), 1) for i in range(0, 156, 12)], 'uses per person per month', st['peruser'])
rc = {k: x['rc'] for k, x in d.items() if 'rc' in x}
print('widest', sorted(rc, key=lambda k: -rc[k][0])[:6], 'most each', sorted(rc, key=lambda k: -rc[k][1])[:6], len(rc))
print({k: rc.get(k) for k in ('OMEGALUL', 'KYEK', 'FeelsGoodMan', 'BUTTSTINY', 'CINEMA', 'RainbowPls', 'AngelThump')})
for a in ('LUL', 'PepeLaugh', 'LULW', 'OMEGALUL'):
    print(a, 'leads by people', [f'{2014 + i // 4}Q{i % 4 + 1}' for i in range(52) if max(st['laugh']['p'], key=lambda k: st['laugh']['p'][k][i]) == a][::8])
L = st['laugh']['e']
F = ('LUL', 'PepeLaugh', 'LULW', 'OMEGALUL')
for a in F:
    print(a, 'leads', [f'{2014 + i // 4}Q{i % 4 + 1}' for i in range(52) if max(F, key=lambda k: L[k][i]) == a])
print('share ends', st['share'][0][:3], st['share'][0][-3:], st['share'][1][:3], st['share'][1][-3:])
print('OverRustle ranks', [next((r + 1 for r, x in enumerate(t) if x[0] == 'OverRustle'), None) for t in st['top']], d['OverRustle'].get('r26'))
for u, x in st['life'].items():
    print('life of new emotes per 1,000', {'e': 'emotes', 'm': 'messages', 'p': '(share of people)'}[u], 'at 1 and 3 years', x['curve'][12], x['curve'][36], 'grew', x['up'], 'of', x['n12'])
print('emotes per 100 messages', st['permsg'], 'the four laughs, % of emotes', st['laughs'])
m, e = ({k: v for k, v, _ in st['mood'][h]} for h in '01')
print('gap by year', {y: round(np.mean([e[f'{y}Q{i}'] - m[f'{y}Q{i}'] for i in (1, 2, 3, 4) if f'{y}Q{i}' in e and f'{y}Q{i}' in m]), 3) for y in range(2014, 2027)})
mm = sorted((v['m'][0], k) for k, v in d.items() if 'm' in v)
ci = [v['m'][1] for v in d.values() if 'm' in v]
print(mm[:3], mm[-3:], 'ci', np.median(ci), np.percentile(ci, 90))
print(d['AngelThump']['np'], d['AngelThump']['nw'])
