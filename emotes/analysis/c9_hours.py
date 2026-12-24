"""Messages with each emote, by hour (UTC), and all messages with an emote by hour. Args: worker, workers."""
from common import *
import glob
k, n = int(sys.argv[1]), int(sys.argv[2]); t0 = time.time(); os.makedirs(W + '/work/out/hr', exist_ok=True)
c = con(tag=f'h{k}', mem='1200MB', th=4)
for f in sorted(glob.glob(W + '/work/emsg/*.parquet'))[k::n]:
    m = os.path.basename(f)[:7]
    c.execute(f"copy (select date_trunc('hour',ts) h,e::SMALLINT e,count(*)::INT n,count(distinct who)::INT u from (select ts,who,unnest(es) e from '{f}') group by 1,2 union all select date_trunc('hour',ts),-1,count(*),count(distinct who) from '{f}' group by 1) to '{W}/work/out/hr/{m}.parquet'")
print(k, round(time.time() - t0), 's')
