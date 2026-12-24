from common import *
t=time.time(); c=con(tag='p2')
c.execute(f"""copy (select a,b,y,count(*) n from (select year(ts) y,unnest(es) a,es from {MSG} where len(es) between 2 and 8), lateral (select unnest(es) b) where a<b group by all) to '{W}/work/out/cooc.parquet'""")
c.execute(f"""copy (select who,e,sum(k)::INT n from (select who,unnest(es) e,unnest(ns) k from {MSG} where ts>='2024-01-01') group by 1,2) to '{W}/work/out/who.parquet'""")
print(c.execute(f"select sum(n) from '{W}/work/out/cooc.parquet'").fetchall(),'p2',time.time()-t)
