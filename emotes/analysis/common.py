import duckdb,json,os,sys,time
# Everything heavy lives in EMOTE_STATS (default: the local app data folder); WS is the folder the project repos sit in.
W=os.environ.get('EMOTE_STATS',os.environ.get('LOCALAPPDATA','')+'/strawwaffle/emote-stats').replace('\\','/')
WS=os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','..')).replace('\\','/')+'/'
REPO=os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..')).replace('\\','/')+'/'   # this checkout
if os.path.exists(W+'/work/names.json'):
    N=json.load(open(W+'/work/names.json',encoding='utf8')); EM=N['emotes']; IX={e:i for i,e in enumerate(EM)}
def con(mem='3GB',th=8,tag='x'):
    c=duckdb.connect(); c.execute(f"SET TimeZone='UTC'; SET memory_limit='{mem}'; SET threads={th}; SET preserve_insertion_order=false; SET temp_directory='{W}/tmp/{tag}'"); return c
MSG=f"read_parquet('{W}/work/emsg/*.parquet')"
