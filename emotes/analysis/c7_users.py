from common import *
t0=time.time(); c=con(tag='c3',mem='2GB',th=8); O=W+'/work/out/'
c.execute(f"copy (select e,approx_count_distinct(who) u,min(ts)::varchar a,max(ts)::varchar b,sum((nw=nt)::INT) alone,count(*) msgs,sum(k) uses,approx_count_distinct(who) filter (ts>='2026-01-01') u26 from (select ts,who,nw,nt,unnest(es) e,unnest(ns) k from {MSG}) group by 1) to '{O}users.parquet'")
print(c.execute(f"select count(*),sum(n) from (select sum(n) n from read_parquet('{W}/work/base/*.parquet'))").fetchall(), time.time()-t0)
