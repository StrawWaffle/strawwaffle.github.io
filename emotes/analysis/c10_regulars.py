"""Since 2023, how much of an emote's use in each three hours of the day (New York time) comes from its most frequent user, counted in hours they typed it."""
from common import *
import glob
t0 = time.time(); c = con(tag='c10', mem='2500MB', th=6); fs = [f for f in sorted(glob.glob(W + '/work/emsg/*.parquet')) if os.path.basename(f) >= '2023']
c.execute("create temp table p(e smallint,who ubigint,b tinyint,n int)")
for f in fs: c.execute(f"insert into p select e,who,(hour(ts at time zone 'America/New_York')//3)::tinyint b,count(distinct date_trunc('hour',ts))::int from (select ts,who,unnest(es) e from '{f}') group by 1,2,3")
c.execute(f"copy (with q as (select e,b,who,sum(n) n from p group by 1,2,3) select e,b,max(n)/sum(n) top,count(*) people,sum(n) n from q group by 1,2) to '{W}/work/out/regulars.parquet'")
print(round(time.time() - t0), 's'); print([(EM[e], b, round(t, 2), p) for e, b, t, p in c.execute(f"select e,b,top,people from '{W}/work/out/regulars.parquet' where n>300 order by top desc limit 40").fetchall()])
for n in ('PepoTurkey', 'ComfYEE', 'nathanTiny2', 'GatoPls', 'RainbowPls', 'PepoThink', 'TeddYEE', 'TeddyPepe', 'OhKrappa', 'HEIMERDONGER', 'DinkDonk', 'OneGuy'): print(n, c.execute(f"select b,round(top,2),people from '{W}/work/out/regulars.parquet' where e={IX[n]} order by b").fetchall())
