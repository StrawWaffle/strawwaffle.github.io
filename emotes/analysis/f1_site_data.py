from common import *
import numpy as np,pandas as pd,gzip
from words import ok
t0=time.time(); O=W+'/work/out/'; c=con(tag='d1',mem='800MB',th=4); nk={r[0] for r in c.execute(f"select nick from '{O}nicks.parquet'").fetchall()}; OUT=W+'/out_site/'
q=lambda s:c.execute(s).df()
b=q(f"select strftime(m,'%Y-%m') m,msgs from '{O}base.parquet' order by 1"); b=b[b.m>='2014-01']; ms=b.m.tolist(); mp={m:i for i,m in enumerate(ms)}; al=q(f"select strftime(m,'%Y-%m') m,emsgs,uses,alone from '{O}month_all.parquet' order by 1").set_index('m').loc[ms]; bm=b.msgs.values
mo=q(f"select strftime(m,'%Y-%m') m,e,uses,msgs from '{O}month.parquet'"); mo=mo[mo.m.isin(mp)]; P=np.zeros((len(EM),len(ms))); P[mo.e,mo.m.map(mp)]=mo.uses; R=P/bm*1000
# messages carry about twice the emotes they did in 2014, so popularity is also counted per 1,000 emotes typed
ue=P.sum(0); RE=P/ue*1000
# reach: how many of the month's emote users typed it, in %
mu=q(f"select strftime(m,'%Y-%m') m,e,users from '{O}month.parquet'"); mu=mu[mu.m.isin(mp)]; eu=q(f"select strftime(m,'%Y-%m') m,eusers from '{O}month_all.parquet'").set_index('m').loc[ms].eusers.values; PU=np.zeros_like(P); PU[mu.e,mu.m.map(mp)]=mu.users; RP=PU/eu*100
us=q(f"select * from '{O}users.parquet'").set_index('e'); atlas=json.load(open(O+'atlas.json')); at=atlas['pos']
first={};last={}
for t,e,a,z in N['rows']: first[e]=min(first.get(e,'9'),a); last[e]=max(last.get(e,'0'),z)
yrs=list(range(2014,2027)); yi=np.array([int(m[:4]) for m in ms]); YU=np.stack([P[:,yi==y].sum(1) for y in yrs]); ym=np.array([bm[yi==y].sum() for y in yrs]); yu=YU.sum(1)
st={'months':[ms[0],ms[-1]],'n':{'msgs':int(q(f"select sum(msgs) s from '{O}base.parquet'").s[0]),'uses':int(us.uses.sum()),'emotes':int((us.uses>=500).sum())}}
st['share']=[(al.emsgs.values/bm*100).round(1).tolist(),(al.alone.values/bm*100).round(1).tolist()]
qi=np.array([(int(m[:4])-2014)*4+(int(m[5:])-1)//3 for m in ms]); Q=lambda e,den:[round(float(P[e][qi==k].sum()/den[qi==k].sum()*1000),1) for k in range(qi.max()+1)]
LF=['LUL','PepeLaugh','LULW','OMEGALUL']; st['laugh']={u:{n:Q(IX[n],den) for n in LF} for u,den in (('e',ue),('m',bm))}; st['laugh']['p']={n:[round(float(RP[IX[n]][qi==k].mean()),1) for k in range(qi.max()+1)] for n in LF}; st['variety']=(PU.sum(0)/eu).round(1).tolist(); st['peruser']=[round(float((ue/eu)[yi==y].mean())) for y in yrs]; st['laughs']=[round(float(sum(YU[k,IX[n]] for n in LF)/yu[k]*100),1) for k in range(len(yrs))]
st['top']=[[ [EM[e],round(float(YU[k,e]/yu[k]*1000),1),round(float(YU[k,e]/ym[k]*1000),1)] for e in np.argsort(-YU[k])[:10]] for k in range(len(yrs))]
st['top10']=[round(float(np.sort(YU[k])[::-1][:10].sum()/YU[k].sum()*100),1) for k in range(len(yrs))]; st['permsg']=[round(float(yu[k]/ym[k]*100)) for k in range(len(yrs))]; st['regular']=[int((YU[k]/yu[k]*20000>=1).sum()) for k in range(len(yrs))]
# life of new emotes
def life_of(R_):
  rows=[]
  for e in range(len(EM)):
    f=first[e][:7]
    if first[e]<'2020-11' or f not in mp or f>'2025-12' or f in('2021-08','2021-10'): continue
    L_=max(mp.get(last[e][:7],len(ms))-mp[f]-1,0); s=R_[e][mp[f]+1:][:L_]; p0=R[e][mp[f]+1:][:3].mean() if L_ else 0
    if len(s)<4: continue
    p=s[:3].mean()
    if p0>=.4: rows.append((e,s/p,p))
  life=[]
  for k in range(0,37): v=[s[k] for _,s,_ in rows if len(s)>k]; life.append([len(v)]+np.percentile(v,[25,50,75]).round(2).tolist())
  r12=[(EM[e],round(float(s[11:14].mean()),2),round(float(p),1)) for e,s,p in rows if len(s)>=14]; up=sum(x[1]>1 for x in r12)
  return {'n':len(rows),'curve':life,'n12':len(r12),'up':up,'grew':sorted(r12,key=lambda x:-x[1])[:6],'fell':sorted([x for x in r12 if x[2]>5],key=lambda x:x[1])[:6]}
st['life']={'e':life_of(RE),'m':life_of(R),'p':life_of(RP)}; st['occ']=json.load(open(O+'occ.json')); print('life',st['life'])
cm=pd.read_parquet(O+'chatmood.parquet'); st['mood']={str(int(h)):[[r.q,round(r['mean'],3),round(1.96*r.se,3)] for _,r in cm[cm.has==h].iterrows()] for h in (False,True)}
S=dict(np.load(O+'tr/spoken.npz',allow_pickle=True)); lag=np.load(O+'spoken.npz',allow_pickle=True)['lag']; st['lag']=[[int(a),round(float(v),2)] for a,v in lag]
def words(o,x,z,voc,e,k,zm,th,n=5):
    l=np.log2((o[:,e]+30)/(x[:,e]+30)); g=np.where((z[:,e]>zm)&(o[:,e]>=20),l,-9); r=[]
    for j in np.argsort(-g)[:200]:
        if g[j]<th or len(r)>=k: break
        if ok(str(voc[j]),nk,3.0 if n==5 else 3.4): r.append([{'msad':'mossad','apac':'aipac','skitso':'schizo'}.get(str(voc[j]),str(voc[j])),round(float(2**l[j]),1)])
    return r
T=np.load(O+'typed.npz',allow_pickle=True); tz=np.load(O+'typed2.npz')['z']; to,tx=T['o'].sum(0),T['x'].sum(0)
sp_o=np.where(S['ns'][:,None]>=20,S['o'],0); typed={e:words(to,tx,tz,T['voc'],e,9,3,.5) for e in range(len(EM))}; spoken={e:words(sp_o,S['x'],S['z'],S['voc'],e,7,3.5,.5,4) for e in range(len(EM))}
K=np.load(O+'tr/kinds.npz',allow_pickle=True); kn=[str(x) for x in K['names']]; kl=(K['o']+50)/(K['x']+50); kz=K['z']; keep=[i for i,n in enumerate(kn) if n!='Drama']; big=np.nonzero(K['o'].sum(0)>40000)[0]; pick=[]
for i in keep:
    for e in sorted(big,key=lambda e:-kl[i,e]):
        if kz[i,e]>3 and e not in pick: pick.append(int(e)); 
        if sum(1 for p in pick if max(keep,key=lambda k:kl[k,p])==i)>=3 or kl[i,e]<1.05: break
st['kinds']={'k':[kn[i] for i in keep],'h':[round(float(K['hrs'][i])) for i in keep],'s':[int(K['ns'][i]) for i in keep],'e':[EM[e] for e in pick],'v':[[round(float(kl[i,e]),2) for i in keep] for e in pick]}; print(st['kinds']['e'])
st['camps']=json.load(open(O+'camps.json')); er=json.load(open(O+'eras.json')); st['eras']={e:[[w for w in (x or []) if ok(w,nk)][:5] if x is not None else None for x in er[e]] for e in ['YEE','PEPE','DuckerZ','OverRustle','hhhehhehe','SOY','TRUMPED']}
cb=q(f"select e,len,strftime(t0,'%Y-%m-%d') d,date_diff('second',t0,t1) s from '{O}combos.parquet' where len>=20 order by len desc"); cb['e']=[EM[e] for e in cb.e]; cb['dt']=pd.to_datetime(cb.d); keep_=[]
for r in cb.itertuples():
    if len(keep_)<12 and all(abs((r.dt-k.dt).days)>1 for k in keep_): keep_.append(r)
day=pd.DataFrame(keep_); st['combos']=[[r.e,int(r.len),r.d,int(r.s)] for r in day.itertuples()]; st['guess']=json.load(open(O+'guess.json')); gw=json.load(open(O+'guess_words.json',encoding='utf8')); gw['w']={w:v for w,v in gw['w'].items() if w in('?','i','a') or ok(w,nk)}; st['guessw']=gw['test']
g=pd.read_parquet(O+'guess.parquet').set_index('x').top5; st['gbest']=[[x,round(float(v)*100)] for x,v in g.sort_values(ascending=False).head(10).items()]; st['gworst']=[[x,round(float(v)*100)] for x,v in g.sort_values().head(10).items()]
# one record per emote
rel=dict(np.load(O+'rel.npz')); mood=pd.read_parquet(O+'mood.parquet').set_index('e'); lift=pd.read_parquet(O+'emo_lift.parquet'); M=dict(np.load(O+'map.npz')); xy=(M['xy']-M['xy'].min(0))/np.ptp(M['xy'],axis=0); mi={int(e):k for k,e in enumerate(M['ok'])}
rkk=np.argsort(np.argsort(xy,0),0)/(len(xy)-1); xy=.35*xy+.65*rkk; pos=xy*[960,680]
# each named group gets its label at its densest spot, and pictures move out from under labels
# The groups' numbers change with every run, so each name hangs on one typical emote.
CL={'widepeepoHappy':'Pleased','REE':'Annoyed','MMMM':'Thinking','pepeSmug':'Smug and sarcastic','FeelsWeirdMan':'Judging','Susge':'Surprised and suspicious','PepeHands':'Sad','OMEGALUL':'Laughing','ComfyCat':'Comfy','COOMER':'Thirsty','Pog':'Hype','monkaS':'Tense','catJAM':'Music'}
CL={int(M['lab'][mi[IX[e]]]):n for e,n in CL.items()}; assert len(CL)==13,'two names on one group: read what e3 printed'
labs=[]
for k,nm_ in CL.items():
    g_=pos[M['lab']==k]; dm=np.linalg.norm(g_[:,None]-g_[None],axis=2); near_=np.sort(dm,1)[:,:max(4,len(g_)//2)].mean(1); core=g_[near_.argmin()]; print(nm_,len(g_),'spread',round(float(near_.min()))); labs.append([nm_,float(core[0]),float(core[1])-22,9.2*len(nm_)/2+20,26])
L_=np.array([[l[1],l[2]] for l in labs]); LW=np.array([[l[3],l[4]] for l in labs])
for _ in range(200):
    dd=L_[:,None]-L_[None]; ov=(np.abs(dd[...,0])<LW[:,None,0]+LW[None,:,0]-20)&(np.abs(dd[...,1])<30); np.fill_diagonal(ov,False)
    if not ov.any(): break
    L_[:,1]+=(np.where(dd[...,1]>=0,1,-1)*ov*(1-np.eye(len(L_)))).sum(1)*1.5
L_=np.clip(L_,[LW[:,0].max(),14],[960-LW[:,0].max(),666]) if False else np.stack([np.clip(L_[:,0],LW[:,0]-14,974-LW[:,0]),np.clip(L_[:,1],8,672)],1)
for _ in range(900):
    dd=pos[:,None]-pos[None]; ax=np.abs(dd); ov=(ax[...,0]<30)&(ax[...,1]<30); np.fill_diagonal(ov,False); dl=pos[:,None]-L_[None]; ol=(np.abs(dl[...,0])<LW[None,:,0])&(np.abs(dl[...,1])<LW[None,:,1])
    if not ov.any() and not ol.any(): break
    ds=np.maximum(np.linalg.norm(dd,axis=2,keepdims=True),1e-3); pos+=(dd/ds*ov[...,None]).sum(1)*1.1; pos[:,1]+=(np.where((dl[...,1]>=0)|(L_[None,:,1]<40),1,-1)*ol).sum(1)*2; pos=np.clip(pos,0,[960,680])
print('overlaps left',int(ov.sum()/2),'under labels',int(ol.sum())); st['maplabs']=[[l[0],round(float(p[0]/960),3),round(float(p[1]/680),3)] for l,p in zip(labs,L_)]; xy=pos/[960,680]
cand=np.array([e for e in range(len(EM)) if rel['tot'][e]>20000 and EM[e] in at]); Lm=np.log2((rel['co']+20)/(rel['ex']+20)); rk=us.uses.rank(ascending=False).astype(int); y26=YU[-1]; r26=pd.Series(y26).rank(ascending=False).astype(int); top1=pd.read_parquet(O+'top1.parquet').set_index('e').top
def nb(R_,e,ok_,k=6): c_=[j for j in cand if j!=e and ok_(j)]; return [EM[j] for j in sorted(c_,key=lambda j:-R_[e,j])[:k]]
D={}
for e in range(len(EM)):
    if e not in us.index or us.uses[e]<500: continue
    u=us.loc[e]; s=R[e]; nz=np.nonzero(P[e])[0]; a=int(nz[0]) if len(nz) else 0; z_=int(nz[-1]) if len(nz) else 0; pk=int(s.argmax()); d={'n':int(u.uses),'u':int(round(u.u,-1 if u.u>100 else 0)),'r':int(rk[e]),'f':first[e][:7],'src':N['src'].get(EM[e],[]),'pk':ms[pk],'pe':ms[int(RE[e].argmax())],'pp':ms[int(RP[e].argmax())],'q':[float(f'{v:.2g}') for v in RP[e][a:z_+1]],'al':round(u.alone/u.msgs*100),'s':[a,[float(f'{v:.2g}') for v in s[a:z_+1]]]}
    if last[e]<'2026-12': d['x']=last[e][:7]
    if y26[e]>0: d['r26']=int(r26[e]); d['n26']=int(y26[e])
    y=yi==2026
    if P[e][y].sum()>3000 and (PU[e][y]>0).all(): d['rc']=[round(float(RP[e][y].mean()),1),round(float(P[e][y].sum()/PU[e][y].sum()),1)]
    if e in mood.index: d['m']=[round(float(mood.v[e]),2),round(float(1.96*mood.se[e]),2)]; l=lift.loc[e].drop('neutral').sort_values(ascending=False); d['em']=[[k,round(float(2**v),1)] for k,v in l.head(3).items() if v>.55]
    if typed[e]: d['t']=typed[e]
    if spoken[e]: d['sp']=spoken[e]
    if rel['tot'][e]>20000 and rel['rel'][e]>.5: d['nw']=nb(rel['S'],e,lambda j:rel['rel'][j]>.5)
    if rel['co'][e].sum()>2000: d['nm']=nb(Lm,e,lambda j:rel['co'][e,j]>100)
    if y26[e]>3000: d['np']=nb(rel['P'],e,lambda j:y26[j]>3000); d['nt']=nb(rel['Mo'],e,lambda j:y26[j]>3000)
    if e in mi: d['p']=[round(float(xy[mi[e],0]),3),round(float(xy[mi[e],1]),3),int(M['lab'][mi[e]])]
    if e in top1.index and top1[e]>=.12 and us.uses[e]>20000: d['one']=round(float(top1[e])*100)
    D[EM[e]]=d
sm=pd.DataFrame({'S':rel['S'][np.ix_(cand,cand)][np.triu_indices(len(cand),1)],'M':Lm[np.ix_(cand,cand)][np.triu_indices(len(cand),1)],'P':rel['P'][np.ix_(cand,cand)][np.triu_indices(len(cand),1)],'T':rel['Mo'][np.ix_(cand,cand)][np.triu_indices(len(cand),1)]}).corr('spearman'); st['relcorr']=sm.round(2).values.tolist(); print(sm.round(2))
import glob; st['streams']=int(pd.concat([pd.read_parquet(f,columns=['s']) for f in glob.glob(O+'tr/lines*')]).s.nunique())
J=lambda o:json.dumps(o,ensure_ascii=False,separators=(',',':'),default=lambda v:v.item())
for n,o in [('story.json',st),('emotes.json',{'months':[ms[0],len(ms)],'per':(ue/bm).round(3).tolist(),'atlas':atlas,'emotes':D})]: s=J(o); open(OUT+n,'w',encoding='utf8',newline='\n').write(s); print(n,len(s),len(gzip.compress(s.encode())))
open(OUT+'guess.json','w',encoding='utf8',newline='\n').write(J(gw)); print(json.dumps(D['PEPE'])[-900:]); print(st['n'],st['share'][0][::12],st['share'][1][::12],st['top10'],st['regular'],st['lag'],st['combos'],st['camps'],st['gbest'],st['mood']['0'][-3:]); print(time.time()-t0)
