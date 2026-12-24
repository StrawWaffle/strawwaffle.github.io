from common import *
t=time.time(); c=con(tag='p5',th=6)
Q="regexp_replace(regexp_replace(text,'@?[A-Za-z0-9_]{3,20}[,:] ','','g'),' +',' ','g')"
c.execute(f"""copy (select es[1] e,year(ts) y,who,text from {MSG} where len(es)=1 and nw-nt between 4 and 40 and text not like '%http%' and text not like '!%'
 qualify row_number() over(partition by es[1],year(ts) order by hash(r,ts))<=300) to '{W}/work/out/sample.parquet'""")
print(c.execute(f"select count(*),count(distinct e) from '{W}/work/out/sample.parquet'").fetchall(),'p5',time.time()-t)
