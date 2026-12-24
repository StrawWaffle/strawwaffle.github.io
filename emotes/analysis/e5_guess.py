from common import *
import numpy as np,pandas as pd,torch
t0=time.time(); d=pd.read_parquet(W+'/work/out/txt.parquet'); live={r[1] for r in N['rows'] if r[3]=='2027-01-01'}; tot=np.load(W+'/work/out/rel.npz')['tot']
norm=d.clean.str.lower().str.replace(r'[^a-z ]','',regex=True).str.strip(); keep=~norm.duplicated(keep='first')&(norm.str.len()>8); print('duplicates dropped',(~keep).mean())
ii=np.nonzero(keep.values&(d.y.values>=2023)&np.array([e in live and tot[e]>10000 for e in d.e]))[0]; cl,y=np.unique(d.e.values[ii],return_inverse=True); X=torch.tensor(np.load(W+'/work/out/emb.npy',mmap_mode='r')[ii].astype('f4')).cuda(); yr=d.y.values[ii]; y=torch.tensor(y).cuda()
def fit(tr,te):
    torch.manual_seed(0); m=torch.nn.Linear(768,len(cl)).cuda(); op=torch.optim.AdamW(m.parameters(),lr=.01,weight_decay=.05)
    for ep in range(14):
        q=tr[torch.randperm(len(tr)).cuda()]
        for a in range(0,len(q),2048): b=q[a:a+2048]; l=torch.nn.functional.cross_entropy(m(X[b]*8),y[b],label_smoothing=.05); op.zero_grad(); l.backward(); op.step()
    with torch.no_grad(): o=m(X[te]*8); r=(o>o.gather(1,y[te,None])).sum(1)
    return o,r
rng=np.random.default_rng(1); p=rng.permutation(len(ii)); f=lambda a: torch.tensor(a).cuda()
folds=np.array_split(p,5); R=np.zeros(len(ii),int); conf=torch.zeros(len(cl),len(cl)).cuda()
for k in range(5):
    te=f(folds[k]); o,r=fit(f(np.concatenate([folds[j] for j in range(5) if j!=k])),te); R[folds[k]]=r.cpu().numpy(); pr=o.softmax(1); conf.index_add_(0,y[te],pr)
print('5-fold, no duplicate sentences: n',len(ii),'k',len(cl),[(k,round(float((R<k).mean()),4)) for k in (1,5,10)])
a=np.nonzero(yr<2026)[0]; b=np.nonzero(yr==2026)[0]; seen=set(d.e.values[ii][a]); b=np.array([i for i in b if d.e.values[ii[i]] in seen]); o,r=fit(f(a),f(b)); print('train 2023-25, test 2026',len(b),[(k,round((r<k).float().mean().item(),4)) for k in (1,5,10)])
g=pd.DataFrame({'e':cl,'top5':[float((R[y.cpu().numpy()==i]<5).mean()) for i in range(len(cl))],'n':np.bincount(y.cpu().numpy())}); g['x']=[EM[e] for e in cl]; g=g[g.n>=200].sort_values('top5'); print('hard',g.head(14)[['x','top5']].round(2).values.tolist()); print('easy',g.tail(16)[['x','top5']].round(2).values.tolist()); g.to_parquet(W+'/work/out/guess.parquet')
json.dump({'n':len(ii),'n26':len(b),'k':len(cl),'acc':[float((R<k).mean()) for k in (1,5,10)],'acc26':[(r<k).float().mean().item() for k in (1,5,10)]},open(W+'/work/out/guess.json','w'))
conf=(conf/conf.sum(1,keepdim=True)).cpu().numpy(); conf=conf/conf.mean(0); np.fill_diagonal(conf,0)
s=(conf+conf.T)/2; q=[(s[i,j],EM[cl[i]],EM[cl[j]]) for i in range(len(cl)) for j in range(i) if tot[cl[i]]>50000 and tot[cl[j]]>50000]; print('confused',[(a,b,round(float(x),1)) for x,a,b in sorted(q,reverse=True)[:25]])
# drift: words early vs late, against what split-half noise alone would give
z=np.load(W+'/work/out/typed2.npz'); eo,ex=z['eo'],z['ex']; T=np.load(W+'/work/out/typed.npz',allow_pickle=True); voc=T['voc']
nk=json.load(open(W+'/work/out/okwords.json')) if os.path.exists(W+'/work/out/okwords.json') else None
v=lambda o,x: np.where((x<4)&(o<4),0,np.clip(np.log2((o+8)/(x+8)),-4,4)); cs=lambda a,b:(a*b).sum(0)/np.maximum(np.linalg.norm(a,axis=0)*np.linalg.norm(b,axis=0),1e-9)
E=[v(eo[k],ex[k]) for k in range(4)]; n=eo.sum(1); out=[]
for i in range(len(EM)):
    a=[k for k in range(4) if n[k,i]>60000]
    if len(a)<2: continue
    p_,q_=a[0],a[-1]; c=float(cs(E[p_][:,[i]],E[q_][:,[i]])[0]); dlt=E[q_][:,i]-E[p_][:,i]; okc=(eo[p_][:,i]+eo[q_][:,i]>60); s_=np.argsort(np.where(okc,dlt,0)); out.append((c,EM[i],p_,q_,[voc[j] for j in s_[:9]],[voc[j] for j in s_[::-1][:9]]))
out.sort(); print(len(out),'drift; most changed:'); [print(round(o[0],2),*o[1:]) for o in out[:16]]; print('least',[(o[1],round(o[0],2)) for o in out[-8:]]); json.dump(out,open(W+'/work/out/drift.json','w')); print(time.time()-t0)
