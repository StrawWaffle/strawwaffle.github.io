"""Per 10 s of stream: emote uses in chat, and the transcript line said then (as word ids). By stream, wall-clock aligned like DGG DVR (start + fixes)."""
from common import *
import numpy as np,re
k,n=int(sys.argv[1]),int(sys.argv[2]); t0=time.time()
D=WS+'dgg-dvr/'
V=[v for v in json.load(open(D+'site/data/vods.json',encoding='utf8')) if v.get('start')]
V.sort(key=lambda v:v['start']); V=V[k::n]
c=con(tag=f't{k}',mem='1200MB',th=5)
def fix(v,t):
    f=v.get('fixes') or []
    if not f: return np.zeros_like(t)
    y=np.array([b for _,b in f],float); y=np.array([np.median(y[max(0,i-1):i+2]) for i in range(len(y))]); s=np.interp(t,[a for a,_ in f],y)
    for a,g in v.get('joins') or []: s=s+(t>=a)*g
    return s
out=[];lines=[];chap=[];rows=0
for v in V:
    T=np.arange(0,int(v['duration'])+10,10); w=v['start']+T+fix(v,T.astype(float))
    ms=sorted({time.strftime('%Y-%m',time.gmtime(x)) for x in (w[0],w[-1]+300)})
    fs=[f'{W}/work/emsg/{m}.parquet' for m in ms if os.path.exists(f'{W}/work/emsg/{m}.parquet')]
    if not fs: continue
    r=c.execute(f"select epoch(ts)::DOUBLE t,unnest(es) e,unnest(ns) k,len(es) m from read_parquet({fs}) where ts between to_timestamp({w[0]}) and to_timestamp({w[-1]+300})").fetchnumpy()
    b=np.searchsorted(w,r['t'],'right')-1   # chat's 10 s bin on the video's clock; lag is left for later
    q,cnt=np.unique(b.astype('i8')*4096+r['e'],return_counts=True); rows+=len(b)   # counted stream by stream, all at once took gigabytes
    out.append(np.stack([np.full(len(q),v['start']),q//4096*10,q%4096,cnt],1).astype('i4'))
    p=D+f"data/transcripts/{v['id']}.txt"
    if os.path.exists(p):
        for l in open(p,encoding='utf8'):
            a,_,s=l.rstrip('\n').partition('\t')
            if s: lines.append((v['start'],int(a)//10*10,s))
    for i,(a,s) in enumerate(v.get('chapters') or []):
        e=v['chapters'][i+1][0] if i+1<len(v['chapters']) else v['duration']; chap.append((v['start'],a,e,s))
import pandas as pd
o=np.concatenate(out); pd.DataFrame(o,columns=['s','t','e','n']).groupby(['s','t','e'],as_index=False).n.sum().to_parquet(f'{W}/work/out/tr/bins{k}.parquet')
pd.DataFrame(lines,columns=['s','t','x']).to_parquet(f'{W}/work/out/tr/lines{k}.parquet'); pd.DataFrame(chap,columns=['s','a','b','x']).to_parquet(f'{W}/work/out/tr/chap{k}.parquet')
print(k,len(V),rows,len(lines),len(chap),round(time.time()-t0),'s')
