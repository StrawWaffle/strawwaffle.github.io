"""A word-only guesser small enough for the page: one weight per (word, emote), learned on 2023-25, tested on 2026."""
from common import *
import numpy as np,pandas as pd,torch,re
from words import ok,BAD
from collections import Counter
t0=time.time(); d=pd.read_parquet(W+'/work/out/txt.parquet'); live={r[1] for r in N['rows'] if r[3]=='2027-01-01'}; tot=np.load(W+'/work/out/rel.npz')['tot']; nk={r[0] for r in con(tag='gd',mem='500MB',th=2).execute(f"select nick from '{W}/work/out/nicks.parquet'").fetchall()}
nm=d.clean.str.lower().str.replace(r'[^a-z ]','',regex=True).str.strip(); d=d[(d.y>=2021)&~nm.duplicated()&d.e.isin([e for e in live if tot[e]>60000])]
tk=lambda s:{w.strip("'") for w in re.findall(r"[a-z][a-z']*|\?",s.lower())}
T=[tk(s) for s in d.clean]; cn=Counter(w for s in T for w in s); voc=[w for w,n in cn.most_common() if n>=12 and (w=='?' or w in('i','a') or ok(w,nk))][:6000]; vi={w:i for i,w in enumerate(voc)}
cl,y=np.unique(d.e.values,return_inverse=True); yr=d.y.values; X=[[vi[w] for w in s if w in vi] for s in T]; k=np.array([len(x)>0 for x in X]); tr=np.nonzero(k&(yr<2026))[0]; te=np.nonzero(k&(yr==2026))[0]; y=torch.tensor(y)
def bag(ix): f=[X[i] for i in ix]; return torch.tensor([w for x in f for w in x]).cuda(),torch.tensor(np.cumsum([0]+[len(x) for x in f][:-1])).cuda()
torch.manual_seed(0); m=torch.nn.EmbeddingBag(len(voc),len(cl),mode='sum').cuda(); m.weight.data.zero_(); b=torch.nn.Parameter(torch.zeros(len(cl)).cuda()); op=torch.optim.Adam([m.weight,b],lr=.02)
def fwd(ix,w=None): a,o=bag(ix); return (torch.nn.functional.embedding_bag(a,m.weight if w is None else w,o,mode='sum')+b)
for ep in range(6):
    q=np.random.default_rng(ep).permutation(tr)
    for i in range(0,len(q),2048): j=q[i:i+2048]; l=torch.nn.functional.cross_entropy(fwd(j),y[j].cuda())+3e-6*m.weight.abs().sum()/1; op.zero_grad(); l.backward(); op.step()
def ev(w): 
    r=[]; 
    with torch.no_grad():
        for i in range(0,len(te),4096): j=te[i:i+4096]; o=fwd(j,w); r.append((o>o.gather(1,y[j].cuda()[:,None])).sum(1))
    r=torch.cat(r); return [round((r<k).float().mean().item(),4) for k in (1,5)]
w=m.weight.detach(); print(len(voc),len(cl),'full',ev(w)); th=w.abs().flatten().topk(60000).values[-1]; p=torch.where(w.abs()>=th,(w*10).round()/10,0*w); print('pruned',ev(p),'chance',round(1/len(cl),4),round(5/len(cl),4))
P=p.cpu().numpy(); out={'e':[EM[i] for i in cl],'b':[round(float(v),1) for v in b.detach().cpu()],'w':{voc[i]:[int(v) for j in np.nonzero(P[i])[0] for v in (j,round(P[i,j]*10))] for i in range(len(voc)) if P[i].any()},'test':{'n':len(te),'acc':ev(p),'k':len(cl)}}
s=json.dumps(out,ensure_ascii=False,separators=(',',':')); open(W+'/work/out/guess_words.json','w',encoding='utf8').write(s); import gzip; print(len(s),len(gzip.compress(s.encode())),time.time()-t0)
a={w:i for i,w in enumerate(voc)}
for s in ['happy birthday man','that was such a good movie','biden is so old','i am so sad today','wtf is that noise','china is great','is this true?','good night everyone love you','he is so right about this']:
    v=sum(P[a[w]] for w in tk(s) if w in a)+b.detach().cpu().numpy(); print(s,[EM[cl[i]] for i in np.argsort(-v)[:5]])
