from common import *
import glob
t=time.time(); k=int(sys.argv[1]); n=int(sys.argv[2]); c=con(tag=f'p4{k}',th=6,mem='1500MB')
RX="regexp_replace(lower(x),'^[^a-z]+|[^a-z]+$','','g')"
if k<0:
    c.execute("create table nm(tok varchar)"); c.executemany("insert into nm values(?)",[(x,) for x in {r[0].lower() for r in N['rows']}])
    c.execute(f"""copy (with w as (select unnest(list_distinct(list_transform(string_split(text,' '),lambda x: {RX}))) w from {MSG} where nw-nt>=3 and r%12=0)
     select w,count(*) n from w where regexp_matches(w,'^[a-z][a-z'']{{1,18}}$') and w not in (select tok from nm) group by 1 having count(*)>=60) to '{W}/work/out/vocab.parquet'"""); print(time.time()-t); sys.exit()
c.execute(f"create table v as select w from '{W}/work/out/vocab.parquet'")
for f in sorted(glob.glob(W+'/work/emsg/*.parquet'))[k::n]:
    m=os.path.basename(f)
    c.execute(f"""copy (with w as (select es[1] e,(r%2)::TINYINT half,unnest(list_distinct(list_transform(string_split(text,' '),lambda x: {RX}))) w from '{f}' where len(es)=1 and nw-nt>=3)
     select e,half,w,count(*)::INT n from w semi join v using(w) group by all) to '{W}/work/out/ew/{m}' (format parquet)""")
print('p4',k,time.time()-t)
