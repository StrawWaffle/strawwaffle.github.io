from common import *
import numpy as np,pandas as pd,glob,scipy.sparse as sp
from words import ok
t0=time.time(); nk={r[0] for r in con(tag='c2',mem='300MB',th=2).execute(f"select nick from '{W}/work/out/nicks.parquet'").fetchall()}
T=np.load(W+'/work/out/typed.npz',allow_pickle=True); voc=T['voc']; vi=pd.Index(voc); good=np.array([ok(w,nk) for w in voc]); z=np.load(W+'/work/out/typed2.npz'); eo,ex=z['eo'],z['ex']; S2=np.zeros_like(eo)
for f in sorted(glob.glob(W+'/work/out/ew/*.parquet')):
    d=pd.read_parquet(f); y=int(os.path.basename(f)[:4]); er=0 if y<2018 else 1 if y<2021 else 2 if y<2024 else 3
    o=np.asarray(sp.csr_matrix((d.n.values.astype('f4'),(vi.get_indexer(d.w),d.e.values)),S2.shape[1:]).todense()); cw=o.sum(1);ce=o.sum(0);a=np.nonzero(cw)[0];b=np.nonzero(ce)[0];ix=np.ix_(a,b); S2[er][ix]+=(o[ix]-np.outer(cw[a],ce[b]/ce.sum()))**2
out={}
for i in range(len(EM)):
    r=[]
    for k in range(4):
        if eo[k][:,i].sum()<40000: r.append(None); continue
        zz=(eo[k][:,i]-ex[k][:,i])/np.sqrt(np.maximum(S2[k][:,i],1)); l=np.log2((eo[k][:,i]+15)/(ex[k][:,i]+15)); g=np.where(good&(zz>2.5)&(eo[k][:,i]>=25),l,-9); r.append([str(voc[j]) for j in np.argsort(-g)[:7] if g[j]>.6])
    if sum(x is not None for x in r)>=2: out[EM[i]]=r
json.dump(out,open(W+'/work/out/eras.json','w'))
for e in ['YEE','PEPE','OverRustle','LeRuse','NoTears','SOY','BibleThump','Abathur','LUL','MLADY','DuckerZ','SWEATSTINY','DANKMEMES','WORTH','hhhehhehe','GODSTINY','FeedNathan','INFESTINY','SOTRIGGERED','BERN','TRUMPED','Klappa','DaFeels','KING','GRUG']: print(e,out.get(e))
print(time.time()-t0)
