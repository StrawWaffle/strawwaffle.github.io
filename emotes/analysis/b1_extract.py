from common import *
import duckdb,json,os,sys,time
tag=sys.argv[1]; globs=sys.argv[2:]
t=time.time(); N=json.load(open(W+'/work/names.json',encoding='utf8'))
c=duckdb.connect(); c.execute(f"SET TimeZone='UTC'; SET memory_limit='2GB'; SET threads=6; SET preserve_insertion_order=false; SET temp_directory='{W}/tmp/{tag}'")
c.execute("create table nm(tok varchar,e smallint,a timestamptz,b timestamptz)"); c.executemany("insert into nm values(?,?,?,?)",N['rows'])
c.execute("create table toks as select distinct tok from nm")
for f in sorted(sum((__import__('glob').glob(f'{W}/messages/{g}') for g in globs),[])):
    m=os.path.basename(f)[:7]
    # who is a salted-free hash used only to count people; nothing with a nick leaves this folder
    c.execute(f"""create or replace temp table b as select file_row_number::INT r, ts, hash(lower(nick)) who, text, len(string_split(trim(text),' ')) nw
       from read_parquet('{f}',file_row_number=true) where lower(nick) not in ('@moderation','@system','bot','subscriber','broadcast','hackerbot','discoursebot') and text is not null""")
    c.execute(f"""copy (with t as (select r,ts,split_part(unnest(string_split(text,' ')),':',1) tok from b), h as (select t.r,nm.e,count(distinct 1) o, count(*) n from t join nm on nm.tok=t.tok and t.ts>=nm.a and t.ts<nm.b group by 1,2),
        g as (select r,list(e order by n desc,e) es,list(n order by n desc,e) ns,sum(n)::INT nt from h group by r)
       select b.r,b.ts,b.who,b.nw,g.es,g.ns,g.nt,b.text from b join g using(r)) to '{W}/work/emsg/{m}.parquet' (format parquet,compression zstd)""")
    c.execute(f"""copy (select date_trunc('day',ts)::DATE d, hour(ts) h, count(*) n, sum(nw) w, count(distinct who) u from b group by all) to '{W}/work/base/{m}.parquet' (format parquet)""")
print(tag,round(time.time()-t),'s')
