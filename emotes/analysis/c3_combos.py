from common import *
t=time.time(); c=con(tag='p3')
c.execute(f"""copy (with s as (select date_trunc('month',ts)::DATE m,r,ts,who,es[1] e from {MSG} where nw=1 and nt=1),
 g as (select *, r-row_number() over(partition by m,e order by r) g from s)
 select m,e,min(ts) t0,max(ts) t1,count(*) len,count(distinct who) ppl from g group by m,e,g having count(*)>=2) to '{W}/work/out/combos.parquet'""")
print([(EM[r[0]],*map(str,r[1:])) for r in c.execute(f"select e,len,ppl,t0,t1 from '{W}/work/out/combos.parquet' order by len desc limit 15").fetchall()],'p3',time.time()-t)
