from common import *
import re,pandas as pd
from wordfreq import zipf_frequency as Z
t=time.time(); c=con(tag='prep',mem='1500MB',th=5)
nicks={r[0] for r in c.execute(f"select nick from '{W}/work/out/nicks.parquet'").fetchall()}
toks={r[0] for r in N['rows']}; from functools import lru_cache
@lru_cache(300000)
def kind(w):
    b=w.split(':')[0]
    if b in toks: return ''
    k=w.strip('@,.:!?()"\'').lower()
    if w.startswith('@') or (k in nicks and (Z(k,'en')<2.6 or (w[0].isupper() and Z(k,'en')<3.6))): return '@user'
    return w
def clean(s):
    o=[kind(w) for w in s.split(' ') if w]; o=[w for w in o if w]
    while o and o[0]=='@user': o=o[1:]
    return ' '.join(o)
d=c.execute(f"select e,y,ts,text from (select *,make_timestamptz(y::int,1,1,0,0,0) ts,row_number() over(partition by e,y order by hash(text,who)) k from '{W}/work/out/sample.parquet') where k<=150").df()
d['clean']=[clean(s) for s in d.text]; d=d[d.clean.str.count(' ')>=2]
d[['e','y','clean']].reset_index(drop=True).to_parquet(W+'/work/out/txt.parquet'); print(len(d),time.time()-t); print(d.sample(12,random_state=2)[['text','clean']].to_string())
import glob
P=[]
for f in sorted(glob.glob(W+'/messages/*.parquet'))[1:]:
    P.append(c.execute(f"select '{os.path.basename(f)[:7]}' m,text from read_parquet('{f}') where len(text) between 15 and 200 and text not like '%http%' and text not like '!%' and lower(nick) not in ('@moderation','@system','bot','subscriber','broadcast') and text like '% % % %' using sample 1500 rows (reservoir, 7)").df())
p=pd.concat(P); p['has']=[any(w.split(':')[0] in toks for w in s.split(' ')) for s in p.text]; p['clean']=[clean(s) for s in p.text]; p=p[p.clean.str.count(' ')>=2]
p[['m','has','clean']].reset_index(drop=True).to_parquet(W+'/work/out/plain.parquet'); print(len(p),time.time()-t)
