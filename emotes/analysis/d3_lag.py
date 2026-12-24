from common import *
import numpy as np,pandas as pd,re,glob,scipy.sparse as sp
t0=time.time(); R=W+'/work/out/tr/'
B=pd.concat([pd.read_parquet(f) for f in glob.glob(R+'bins*')]); L=pd.concat([pd.read_parquet(f) for f in glob.glob(R+'lines*')])
L=L.sort_values(['s','t']).reset_index(drop=True); base=L.s.values.astype('i8')*100000//1
key=lambda s,t: (s.astype('i8')<<17)+t
LK=key(L.s.values,L.t.values)
from collections import Counter
tok=[set(re.findall(r"[a-z][a-z']+",x.lower())) for x in L.x]; cn=Counter(w for s in tok for w in s); voc=[w for w,n in cn.items() if n>=150]; vi={w:i for i,w in enumerate(voc)}
r,cc=zip(*[(i,vi[w]) for i,s in enumerate(tok) for w in s if w in vi]); X=sp.csr_matrix((np.ones(len(r),'f4'),(r,cc)),(len(L),len(voc))); print('lines',len(L),'vocab',len(voc),time.time()-t0)
su,si=np.unique(L.s.values,return_inverse=True); ns=len(su); SX=sp.csr_matrix((np.ones(len(L),'f4'),(si,np.arange(len(L)))),(ns,len(L)))
B=B[B.s.isin(set(su))]
def Y(lag):
    k=key(B.s.values,B.t.values-lag); j=np.searchsorted(LK,k); ok=(j<len(LK)); ok[ok]&=LK[j[ok]]==k[ok]
    return sp.csr_matrix((B.n.values[ok].astype('f4'),(j[ok],B.e.values[ok])),(len(L),len(EM)))
def assoc(y):
    tot=np.asarray(y.sum(1)).ravel(); sh=(SX@y).toarray(); sh/=np.maximum(sh.sum(1,keepdims=True),1)
    o=(X.T@y).toarray(); XT=(SX@sp.diags(tot)@X).T   # words x streams, weighted by how busy chat was
    return o,XT@sh
res={}
for lag in range(-30,61,10):
    o,x=assoc(Y(lag)); m=x>20; res[lag]=float((((o-x)**2/np.maximum(x,1))[m]).sum()/m.sum()); print(lag,round(res[lag],3),end=' | ')
best=max(res,key=res.get); print('best',best,time.time()-t0)
o,x=assoc(Y(best)); o2,x2=assoc(Y(min(best+10,60))); o+=o2; x+=x2
np.savez_compressed(W+'/work/out/spoken.npz',o=o.astype('f4'),x=x.astype('f4'),voc=np.array(voc),lag=np.array([[k,v] for k,v in res.items()]))
for e in ['OMEGALUL','monkaS','CINEMA','NAHH','hesRight','MMMM','JAMSTINY','GIGACHAD','PAINSTINY','PEPE','NoTears','DuckerZ','Klappa','BINGQILIN','SCHIZO','COOMER','dggL','AngelThump','catJAM','MALARKEY']:
    i=IX.get(e); 
    if i is None: print('no',e); continue
    z=(o[:,i]-x[:,i])/np.sqrt(np.maximum(x[:,i],1)); l=np.log2((o[:,i]+30)/(x[:,i]+30)); g=np.where(z>5,l,-9); print(e,int(o[:,i].sum()),[(voc[j],round(2**l[j],1)) for j in np.argsort(-g)[:14]])
print(time.time()-t0)
