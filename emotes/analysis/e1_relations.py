"""How emotes relate: same words (typed), same people, same message, same moment."""
from common import *
import numpy as np,pandas as pd,glob,scipy.sparse as sp
t0=time.time(); c=con(tag='a4',th=4,mem='1GB'); nE=len(EM)
T=np.load(W+'/work/out/typed.npz',allow_pickle=True); z=np.load(W+'/work/out/typed2.npz')['z']
def vec(o,x): 
    v=np.log2((o+5)/(x+5)); v[(x<3)&(o<3)]=0; return np.sign(v)*np.minimum(np.abs(v),5)
tot=T['o'].sum((0,1)); 
def cos(a,b=None):
    n=lambda v: v/np.maximum(np.linalg.norm(v,axis=0),1e-9); a=n(a); b=a if b is None else n(b); return a.T@b
wt=np.sqrt(np.log1p(T['o'].sum((0,2))))[:,None]
V=vec(T['o'].sum(0),T['x'].sum(0))*wt; h=cos(vec(T['o'][0],T['x'][0])*wt,vec(T['o'][1],T['x'][1])*wt); rel=np.diag(h)
from sklearn.decomposition import TruncatedSVD
S=cos(V); 
# same message: observed over expected within year
q=c.execute(f"select a,b,y,n from '{W}/work/out/cooc.parquet'").fetchnumpy(); m=c.execute(f"select e,year(m) y,sum(msgs) n from '{W}/work/out/month.parquet' group by all").df(); M=np.zeros((14,nE)); M[m.y-2013,m.e]=m.n
A=c.execute(f"select year(m) y,sum(msgs) n from '{W}/work/out/base.parquet' group by 1 order by 1").df().n.values
Co=np.zeros((nE,nE)); np.add.at(Co,(q['a'],q['b']),q['n']); Co+=Co.T
# expected if emotes in multi-emote messages paired at random, year by year
Ex=np.zeros((nE,nE))
for y in range(14):
    k=q['y']==y+2013; C=np.zeros((nE,nE)); C[q['a'][k],q['b'][k]]=q['n'][k]; C+=C.T; d=C.sum(1); 
    if d.sum(): Ex+=np.outer(d,d)/d.sum()
# same people: 2024 on
p=c.execute(f"select dense_rank() over(order by who)-1 u,e,n from '{W}/work/out/who.parquet'").fetchnumpy(); U=sp.csr_matrix((np.ones(len(p['n']))*np.log1p(p['n']),(p['u'],p['e'])),(p['u'].max()+1,nE)); k=np.asarray((U>0).sum(1)).ravel()>=20; U=U[k].toarray(); U=U-U.mean(1,keepdims=True); P=np.corrcoef(U.T+1e-12*np.random.default_rng(0).normal(size=U.T.shape))
# same moment: 30 s bins of streams, share of chat, within stream
B=pd.concat([pd.read_parquet(f) for f in glob.glob(W+'/work/out/tr/bins*')]); B['b']=B.t//30; g=B.groupby(['s','b','e']).n.sum().reset_index(); bi=pd.factorize(g.s.astype('i8')*10000+g.b)[0]; si=pd.factorize(g.s)[0]
n=bi.max()+1; bt=np.bincount(bi,g.n); st=np.zeros(n,int); st[bi]=si; Y=sp.csr_matrix((g.n.values.astype('f4'),(bi,g.e)),(n,nE)); SS=sp.csr_matrix((np.ones(n),(st,np.arange(n)))); sh=(SS@Y).toarray(); sh/=sh.sum(1,keepdims=True)
Mo=np.zeros((nE,nE));Mv=np.zeros(nE)
for a in range(0,n,40000):
    i=np.arange(a,min(a+40000,n)); r=(Y[i].toarray()-bt[i,None]*sh[st[i]])/np.sqrt(np.maximum(bt[i,None],1)); Mo+=r.T@r
dg=np.sqrt(np.maximum(np.diag(Mo),1e-9)); Mo=Mo/dg/dg[:,None]
np.savez(W+'/work/out/rel.npz',S=S,rel=rel,co=Co,ex=Ex,P=P,Mo=Mo,tot=tot,nu=k.sum()); print('bins',n,'people',k.sum(),time.time()-t0)
big=np.nonzero((tot>30000)&(rel>.6))[0]; print('usable',len(big),'median split-half',np.median(rel[big]))
Lf=np.log2((Co+20)/(Ex+20))
for e in ['OMEGALUL','PEPE','YEE','monkaS','CINEMA','AngelThump','DuckerZ','MMMM','NoTears','SWEATSTINY','DaFeels','GIGACHAD','hesRight','PepoThink','BINGQILIN','Clap']:
    i=IX[e]; f=lambda R,mn=0:[EM[j] for j in sorted((j for j in big if j!=i),key=lambda j:-R[i,j])[:6]]; print(e,round(rel[i],2),'| words',f(S),'| msg',f(np.where(Co>200,Lf,-9)),'| ppl',f(P),'| moment',f(Mo))
iu=np.triu_indices(len(big),1); sub=lambda R:R[np.ix_(big,big)][iu]; D=pd.DataFrame({'words':sub(S),'msg':sub(Lf),'ppl':sub(P),'moment':sub(Mo)}); print(D.corr('spearman').round(2))
print(time.time()-t0)
