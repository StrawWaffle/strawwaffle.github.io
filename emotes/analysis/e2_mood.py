from common import *
import numpy as np,pandas as pd,torch
t0=time.time(); d=pd.read_parquet(W+'/work/out/txt.parquet'); pl=pd.read_parquet(W+'/work/out/plain.parquet'); s=np.load(W+'/work/out/sent.npy').astype('f4'); emo=np.load(W+'/work/out/emo.npy').astype('f4'); n=len(d)
LAB="admiration amusement anger annoyance approval caring confusion curiosity desire disappointment disapproval disgust embarrassment excitement fear gratitude grief joy love nervousness optimism pride realization relief remorse sadness surprise neutral".split()
v=s[:,2]-s[:,0]; d['v']=v[:n]; d['pos']=s[:n,2]; d['neg']=s[:n,0]; pl['v']=v[n:]
# each year of an emote counts once, against that year's average, so old and new emotes compare fairly
g=d.groupby('e').agg(n=('v','size'),v=('v','mean'),sd=('v','std'),pos=('pos','mean'),neg=('neg','mean')); g['se']=g.sd/np.sqrt(g.n)
E=pd.DataFrame(emo,columns=LAB); base=E.mean(); Em=E.groupby(d.e.values).mean(); lift=np.log2((Em+.004)/(base+.004)); g['emote']=[EM[i] for i in g.index]
g=g[g.n>=300]; print(len(g),'overall mean',v[:n].mean()); print('NEG',g.sort_values('v').head(16)[['emote','v','se']].round(2).values.tolist()); print('POS',g.sort_values('v').tail(20)[['emote','v','se']].round(2).values.tolist()); print('MIXED',g.sort_values('sd').tail(10)[['emote','v','sd']].round(2).values.tolist())
g.reset_index().to_parquet(W+'/work/out/mood.parquet'); Em.to_parquet(W+'/work/out/emo_mean.parquet'); lift.to_parquet(W+'/work/out/emo_lift.parquet')
for l in LAB[:-1]: print(l,[(EM[i],round(float(2**lift.loc[i,l]),1)) for i in lift.loc[g.index][l].sort_values(ascending=False).index[:5]],end='; ')
pl['q']=pl.m.str[:4]+'Q'+((pl.m.str[5:7].astype(int)+2)//3).astype(str); q=pl.groupby(['q','has']).v.agg(['mean','std','size']).reset_index(); q['se']=q['std']/np.sqrt(q['size']); q.to_parquet(W+'/work/out/chatmood.parquet'); print(pl.groupby([pl.m.str[:4],'has']).v.mean().unstack().round(3).T.to_string())
# guess the emote from the sentence
live={r[1] for r in N['rows'] if r[3]=='2027-01-01'}; tot=np.load(W+'/work/out/rel.npz')['tot']; k=d.y.values>=2023; X=np.load(W+'/work/out/emb.npy',mmap_mode='r'); ii=np.nonzero(k&np.array([e in live and tot[e]>10000 for e in d.e]))[0]
cl,y=np.unique(d.e.values[ii],return_inverse=True); X=torch.tensor(np.asarray(X[ii]),dtype=torch.float32).cuda(); y=torch.tensor(y).cuda(); torch.manual_seed(0); pr=torch.randperm(len(y)).cuda(); te=pr[:len(y)//5]; tr=pr[len(y)//5:]
m=torch.nn.Linear(768,len(cl)).cuda(); op=torch.optim.AdamW(m.parameters(),lr=.01,weight_decay=.05)
for ep in range(14):
    q_=tr[torch.randperm(len(tr)).cuda()]
    for a in range(0,len(q_),2048): b=q_[a:a+2048]; l=torch.nn.functional.cross_entropy(m(X[b]*8),y[b],label_smoothing=.05); op.zero_grad(); l.backward(); op.step()
with torch.no_grad(): o=m(X[te]*8); r=(o>o.gather(1,y[te,None])).sum(1)
yt=y[te]; acc=[(r<k_).float().mean().item() for k_ in (1,5,10)]; print('\nclassifier',len(cl),'emotes',len(te),'test; top1/5/10',acc,'chance',1/len(cl))
rec=[(r[yt==i]<5).float().mean().item() for i in range(len(cl))]; cnt=[(yt==i).sum().item() for i in range(len(cl))]; R=pd.DataFrame({'e':cl,'top5':rec,'n':cnt}); R.to_parquet(W+'/work/out/guess.parquet'); R['x']=[EM[e] for e in cl]; R=R.sort_values('top5'); print(R.tail(18)[['x','top5','n']].round(2).values.tolist()); print(R.head(14)[['x','top5','n']].round(2).values.tolist()); json.dump({'acc':acc,'n':len(te),'k':len(cl)},open(W+'/work/out/guess.json','w')); print(time.time()-t0)
