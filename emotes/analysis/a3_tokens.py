# every whitespace token that is ever common, by month: the raw material for dating emotes
from common import *
import duckdb,time,os,sys

t=time.time()
c=duckdb.connect(); c.execute("SET TimeZone='UTC'; SET memory_limit='28GB'; SET threads=22; SET preserve_insertion_order=false")
c.execute(f"SET temp_directory='{W}/tmp'")
c.execute(f"""COPY (
 WITH t AS (SELECT date_trunc('month',ts)::DATE m, unnest(list_distinct(list_transform(string_split(text,' '), lambda x: split_part(x,':',1)))) tok, (text NOT LIKE '% %') solo
   FROM read_parquet('{W}/messages/*.parquet') WHERE lower(nick) NOT IN ('@moderation','@system','bot','subscriber','broadcast'))
 SELECT m,tok,count(*) n,count(*) FILTER (WHERE solo) solo FROM t WHERE regexp_matches(tok,'^[A-Za-z][A-Za-z0-9_\\-]{{1,120}}$') AND (tok<>lower(tok) OR length(tok)<=12)
 GROUP BY ALL HAVING count(*)>=15) TO '{W}/work/tok.parquet' (FORMAT parquet)""")
print(c.execute(f"select count(*),count(distinct tok) from '{W}/work/tok.parquet'").fetchall(), time.time()-t)
