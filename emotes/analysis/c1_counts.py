from common import *
t=time.time(); c=con(tag='p1')
c.execute(f"""copy (select date_trunc('month',ts)::DATE m,e,count(*) msgs,sum(k) uses,count(distinct who) users, sum((nw=nt)::INT) alone from (select ts,who,nw,nt,unnest(es) e,unnest(ns) k from {MSG}) group by 1,2) to '{W}/work/out/month.parquet'""")
c.execute(f"""copy (select date_trunc('month',ts)::DATE m,count(*) emsgs,sum(nt) uses,count(distinct who) eusers,sum((nw=nt)::INT) alone from {MSG} group by 1) to '{W}/work/out/month_all.parquet'""")
c.execute(f"""copy (select date_trunc('month',d)::DATE m,sum(n) msgs,sum(w) words from read_parquet('{W}/work/base/*.parquet') group by 1) to '{W}/work/out/base.parquet'""")
for r in c.execute(f"select year(b.m),sum(b.msgs),sum(emsgs),sum(uses),round(sum(emsgs)/sum(b.msgs),3),round(sum(alone)/sum(emsgs),2) from '{W}/work/out/base.parquet' b join '{W}/work/out/month_all.parquet' a using(m) group by 1 order by 1").fetchall(): print(r)
print([(EM[e],u,s) for e,u,s in c.execute(f"select e,sum(uses) u,round(sum(alone)/sum(msgs),2) from '{W}/work/out/month.parquet' group by 1 order by u desc limit 40").fetchall()]); print('p1',time.time()-t)
