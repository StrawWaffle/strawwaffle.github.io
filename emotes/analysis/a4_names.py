"""names.json: every spelling, the dates it was a live emote, and the emote it belongs to."""
from common import *
import json,os,duckdb,datetime as dt
from collections import defaultdict

L=lambda p: json.load(open(p,encoding='utf8'))
clean=L(WS+'emotegate/research/data/emotes_clean.json'); hist=L(WS+'dgg-dvr/site/data/emote-history/emote-names.json')
ver=L(REPO+'emotes/versions.json'); git=L(W+'/dgg-src/git-names.json'); gui=L(W+'/dgg-src/gui-names.json')
SKIP={'list','F','Cheeks','Jewstiny'}
git={k:v for k,v in git.items() if k not in SKIP and v[1]!='2013-07-15' and v[1]!='2013-08-21'}
for d,ns in gui:
    for n in ns:
        if n in git: git[n][1]=None
        else: git[n]=[d,None]
    for n in list(git):
        if n not in ns and git[n][1] is None: git[n][1]=d
END=gui[-1][0]  # 2018-10-24
canon={}
for e in clean:
    for a in [e['name'],*e['aliases']]: canon.setdefault(a.lower(),e['name'])
for n in ver['emotes']: canon[n.lower()]=n
for e in clean:
    live=next((canon[a.lower()] for a in [e['name'],*e['aliases']] if canon[a.lower()] in ver['emotes']),e['name'])
    for a in [e['name'],*e['aliases']]: canon[a.lower()]=live
canon.update({'tmpmonkas':'monkaS','katerinomilk':'MILKERINO','hmmstiny':canon['hmmstiny'],'yee':'YEE'})
C=lambda n: canon.get(n.lower(),n)
added={}; seen={}
for e in clean: added[C(e['name'])]=e['added']; seen[C(e['name'])]=e['seen']
con=duckdb.connect()
def monthly(tok): return con.execute(f"select m,n from '{W}/work/tok.parquet' where tok=? order by m",[tok]).fetchall()
def dstart(tok,lo='2017-10-01'):   # usage-dated start: first month at 5% of its best early year
    r=[(str(m),n) for m,n in monthly(tok) if str(m)>=lo and str(m)<'2021-10']
    if not r: return None
    th=max(60,.05*max(n for _,n in r)); return next((m for m,n in r if n>=th),None)
def dend(tok):
    r=[(str(m),n) for m,n in monthly(tok) if str(m)<'2020-11']
    if not r: return END
    pk=max(n for _,n in r if True); g=[(m,n) for m,n in r if n>=max(40,.05*pk)]
    last=(g or r)[-1][0]; y,mo=int(last[:4]),int(last[5:7]); return f'{y+mo//12}-{mo%12+1:02d}-01'
rows=[]; how=defaultdict(set)
FIRST='2020-10-16'; brief=set()
hours=lambda a,b: (dt.datetime.fromisoformat(b.replace('Z','+00:00'))-dt.datetime.fromisoformat(a.replace('Z','+00:00'))).total_seconds()/3600
for tok,spans in hist.items():
    c=C(tok); spans=[s for s in spans if not s[1] or hours(*s)>=12]   # up for less: a test, and often a plain word (TDS, pp)
    for i,(a,b) in enumerate(spans):
        a=a[:10]; b=b[:10] if b else None; src='history'
        if a<=FIRST:   # there before our history began
            old=[t for t in git if C(t)==c and git[t][1] is None]
            if tok in git and git[tok][1] is None: a=git[tok][0]; src='repo'
            elif old: a=FIRST if tok not in old else a; a=dstart(tok,'2018-10-01') or FIRST; src='usage'
            else: a=dstart(tok) or FIRST; src='usage'
        elif i==0 and seen.get(c)==a and added.get(c,a)<a: a=added[c]; src='upload'
        if spans[i][1] and hours(*spans[i])<96 and src=='history': brief.add((tok,a,b))
        rows.append([tok,c,a,b]); how[c].add(src)
have={(r[0]) for r in rows}
for tok,(a,b) in git.items():
    if tok in have: 
        if b: rows.append([tok,C(tok),a,b]); how[C(tok)].add('repo')
        continue
    rows.append([tok,C(tok),a,b or dend(tok)]); how[C(tok)].add('repo')
for tok,a,b in [('TmpMonkaS','2018-10-24','2019-04-01'),('KaterinoMilk','2019-08-01','2019-09-01')]: rows.append([tok,C(tok),a,b])
# a day's grace each side: the snapshots are when we saw the change, not when it happened. Not for emotes up a few
# days (April Fools): many are plain words (blue, woman), which the extra days would count.
f=lambda s,n: (dt.date.fromisoformat(s)+dt.timedelta(n)).isoformat()
rows=[[t,c,a,max(b,f(a,1))] if (t,a,b) in brief else [t,c,f(a,-1),f(b,1) if b else '2027-01-01'] for t,c,a,b in rows]
# The stats end with 2026, so an emote removed after that still counts as live. Move both dates on for a later year.
STILL='2027-01-01'; rows=[[t,c,x,min(y,STILL)] for t,c,x,y in rows if x<STILL]
em=sorted({r[1] for r in rows},key=str.lower); ix={e:i for i,e in enumerate(em)}
json.dump({'emotes':em,'rows':[[t,ix[c],a,b] for t,c,a,b in rows],'src':{c:sorted(s) for c,s in how.items()}},open(W+'/work/names.json','w'),ensure_ascii=False)
print(len(em),'emotes',len(rows),'spans')
u=sorted((r[2],r[1]) for r in rows if how[r[1]]=={'usage'}); print(u)
print('gone before 2020:',[(r[0],r[2],r[3]) for r in rows if r[1] not in ver['emotes']])
