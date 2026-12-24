from common import *
t=time.time(); c=con(tag='p6',th=4,mem='2GB')
c.execute(f"""copy (select lower(nick) nick,count(*) n from read_parquet('{W}/messages/*.parquet') group by 1 having count(*)>=10) to '{W}/work/out/nicks.parquet'"""); print('p6',time.time()-t)
