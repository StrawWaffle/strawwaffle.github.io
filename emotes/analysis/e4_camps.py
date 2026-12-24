from common import *
import numpy as np,pandas as pd
t0=time.time(); c=con(tag='b3',th=4,mem='1200MB'); O=W+'/work/out/'
m=c.execute(f"select m::varchar m,e,msgs,uses,users,alone from '{O}month.parquet'").df(); b=c.execute(f"select m::varchar m,msgs from '{O}base.parquet' order by m").df().set_index('m').msgs; m['r']=m.uses/m.m.map(b)*1000; m['y']=m.m.str[:4].astype(int)
Y=m.groupby(['y','e']).uses.sum().reset_index(); 
for y,g in Y.groupby('y'): print(y,[EM[e] for e in g.sort_values('uses',ascending=False).e[:10]])
print('distinct used per year (>=500):',Y[Y.uses>=500].groupby('y').size().to_dict())
h=Y.copy(); h['p']=h.uses/h.groupby('y').uses.transform('sum'); print('effective number',{y:round(float(np.exp(-(g.p*np.log(g.p)).sum())),0) for y,g in h.groupby('y')}, 'top10 share',{y:round(float(g.p.nlargest(10).sum()),2) for y,g in h.groupby('y')})
# life curve of emotes added since Oct 2020
first={}; 
for t,e,a,z in N['rows']: first[e]=min(first.get(e,'9'),a)
end={}; 
for t,e,a,z in N['rows']: end[e]=max(end.get(e,'0'),z)
ms=sorted(b.index); pos={x:i for i,x in enumerate(ms)}; P=m.pivot(index='e',columns='m',values='r').reindex(columns=ms).fillna(0)
rows=[]
for e in P.index:
    f=first[e][:7]+'-01'
    if first[e]<'2020-11' or first[e]>'2026-05' or f not in pos: continue
    s=P.loc[e].values[pos[f]+1:]; 
    if s[:3].max()<.3: continue
    L_=pos.get(end[e][:7]+'-01',len(ms))-pos[f]-1; s=s[:max(L_,0)]; pk=s[0] if len(s) else 0
    if len(s)>=1 and pk>0: rows.append((e,s/pk,pk))
print('new emotes with a real start',len(rows))
for k in (1,2,3,6,12,18,24,36): q=[s[k] for _,s,_ in rows if len(s)>k]; print(k,len(q),np.percentile(q,[25,50,75]).round(2),end=' | ')
q=[(EM[e],round(s[12],1),round(pk,1)) for e,s,pk in rows if len(s)>12]; print('\ngrew',sorted(q,key=lambda x:-x[1])[:14]); print('faded',sorted(q,key=lambda x:x[1])[:14])
json.dump([[EM[e],s.round(3).tolist(),round(float(pk),2)] for e,s,pk in rows],open(O+'life.json','w'))
# concentration & YEE/PEPE camps, since 2024
w=c.execute(f"select who::varchar who,e,n from '{O}who.parquet'").df(); g=w.groupby('e').n; top=(w.sort_values('n',ascending=False).groupby('e').n.apply(lambda s:s.iloc[0]/s.sum())); tot=g.sum(); k=tot[tot>20000].index; print('one person',[(EM[e],round(top[e],2)) for e in top[k].sort_values(ascending=False).index[:12]]); top.rename('top').reset_index().to_parquet(O+'top1.parquet')
yp=json.load(open(WS+'emotegate/research/data/yee-pepe-sort.json',encoding='utf8')); fam={IX[k]:v for k,v in yp.items() if k in IX and v in('yee','pepe')}; print([k for k,v in yp.items() if v=='yee'])
def hist(ids_y,ids_p,mn): a=w[w.e.isin(ids_y)].groupby('who').n.sum(); q=w[w.e.isin(ids_p)].groupby('who').n.sum(); t=a.add(q,fill_value=0); t=t[t>=mn]; s=(a.reindex(t.index).fillna(0)/t); return len(t),np.histogram(s,20,(0,1))[0].tolist()
h1=hist([IX['YEE']],[IX['PEPE']],30); h2=hist([e for e,v in fam.items() if v=='yee'],[e for e,v in fam.items() if v=='pepe'],100); print(h1,h2); json.dump({'one':h1,'fam':h2},open(O+'camps.json','w'))
q=c.execute(f"select year(t0) y,count(*) FILTER (len>=5) n5,count(*) FILTER(len>=20) n20,max(len) mx from '{O}combos.parquet' group by 1 order by 1").df(); print(q.to_string())
q=c.execute(f"select e,len,ppl,strftime(t0,'%Y-%m-%d %H:%M:%S') t,date_diff('second',t0,t1) s from '{O}combos.parquet' where len>=60 order by len desc limit 60").df(); q['e']=[EM[e] for e in q.e]; print(q.head(40).to_string()); print(time.time()-t0)
