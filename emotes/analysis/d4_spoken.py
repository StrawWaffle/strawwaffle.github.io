"""Spoken words per emote with a stream-clustered z: lots of streams must agree. Also emote rate per LWOD segment kind."""
from common import *
import numpy as np,pandas as pd,re,glob,scipy.sparse as sp
from collections import Counter
t0=time.time(); R=W+'/work/out/tr/'; LAG=10
B=pd.concat([pd.read_parquet(f) for f in glob.glob(R+'bins*')]); L=pd.concat([pd.read_parquet(f) for f in glob.glob(R+'lines*')]).sort_values(['s','t'])
cn=Counter(); toks={}
for s,g in L.groupby('s'):
    q=[(t,set(re.findall(r"[a-z][a-z']+",x.lower()))) for t,x in zip(g.t,g.x)]; toks[s]=q
    for _,z in q: cn.update(z)
voc=[w for w,n in cn.items() if n>=150]; vi={w:i for i,w in enumerate(voc)}; nE=len(EM)
O=np.zeros((len(voc),nE),'f4');XX=O.copy();S2=O.copy();ns=np.zeros(len(voc)); G=dict(tuple(B.groupby('s')))
for s,q in toks.items():
    if s not in G: continue
    b=G[s]; tm=max(q[-1][0],b.t.max())//10+8; Y=np.zeros((tm,nE),'f4'); k=b.t.values//10; ok=k>=0; np.add.at(Y,(k[ok],b.e.values[ok]),b.n.values[ok])
    Y=Y[1:-1]+Y[2:]   # lag 10..30 s after the line starts
    idx=[(i,vi[w]) for i,(t,z) in enumerate(q) for w in z if w in vi]
    if not idx: continue
    r,c=map(np.array,zip(*idx)); u,ci=np.unique(c,return_inverse=True); X=sp.csr_matrix((np.ones(len(r),'f4'),(ci,r)),(len(u),len(q)))
    y=Y[np.minimum([t//10 for t,_ in q],len(Y)-1)]; tot=y.sum(1); e=np.nonzero(y.sum(0))[0]; y=y[:,e]; sh=y.sum(0)/max(y.sum(),1)
    o=X@y; x=np.outer(X@tot,sh); ix=np.ix_(u,e); O[ix]+=o; XX[ix]+=x; S2[ix]+=(o-x)**2; ns[u]+=1
z=(O-XX)/np.sqrt(np.maximum(S2,1)); l=np.log2((O+30)/(XX+30)); np.savez_compressed(R+'spoken.npz',o=O,x=XX,z=z.astype('f4'),ns=ns,voc=np.array(voc)); print('t3',time.time()-t0)
for e in ['OMEGALUL','monkaS','CINEMA','PAINSTINY','PEPE','YEE','hesRight','GIGACHAD','AngelThump','SOY','CORNPOP','TRUMPED','pepeW','WICKED','BLICKY','glorp','DuckerZ','KING']:
    i=IX[e]; g=np.where((z[:,i]>3.5)&(ns>=20),l[:,i],-9); print(e,[(voc[j],round(float(2**l[j,i]),1)) for j in np.argsort(-g)[:14] if g[j]>0])
K=[("Watching",r"^(watching|ipad|meme|media)"),("Links",r"^(clicking links|links|r/lsf|reddit)"),("Talking",r"^(talking w|convo w|call-ins|call ins)"),("Event",r"^(events?|debate)"),("Gaming",r'^"?gaming'),("Reading",r"^(research|reading)"),("Slop",r"slop"),("Drama",r"drama"),("Chatting",r"^(chatting|tangent|\?\?\?)")]
H=pd.concat([pd.read_parquet(f) for f in glob.glob(R+'chap*')]); ko=np.zeros((len(K),nE));kx=ko.copy();ks=ko.copy();hrs=np.zeros(len(K));nst=np.zeros(len(K)); lab=Counter()
for s,g in H.groupby('s'):
    if s not in G: continue
    b=G[s]; tot=b.groupby('e').n.sum(); sh=np.zeros(nE); sh[tot.index]=tot.values/tot.sum(); po=np.zeros((len(K),nE))
    for a,z_,x in zip(g.a,g.b,g.x):
        m=re.match(r'^([^:]{1,30}):',x)
        if not m: continue
        k=next((i for i,(n,p) in enumerate(K) if re.search(p,m[1].strip(),re.I)),None)
        if k is None: lab[m[1].strip()]+=1; continue
        q=b[(b.t>=a+10)&(b.t<z_+10)]; np.add.at(po[k],q.e.values,q.n.values); hrs[k]+=(z_-a)/3600
    for k in range(len(K)):
        if po[k].sum()>0: x=po[k].sum()*sh; ko[k]+=po[k]; kx[k]+=x; ks[k]+=(po[k]-x)**2; nst[k]+=1
print(dict(zip([k for k,_ in K],zip(hrs.round(),nst))),lab.most_common(12)); np.savez(R+'kinds.npz',o=ko,x=kx,z=(ko-kx)/np.sqrt(np.maximum(ks,1)),hrs=hrs,ns=nst,names=[k for k,_ in K])
big=np.array(ko.sum(0)>30000)
for k,(n,_) in enumerate(K):
    l=np.where(big,np.log2((ko[k]+50)/(kx[k]+50)),0); print(n,[(EM[j],round(2**l[j],2)) for j in np.argsort(-l)[:9]]); 
print(time.time()-t0)
