"""One WebP with a still of every emote: newest normal picture from the history, or the site repo's file for emotes gone before 2020."""
from common import *
import subprocess,io,numpy as np
from PIL import Image
V=json.load(open(WS+'strawwaffle.github.io/emotes/versions.json',encoding='utf8'))['emotes']; H=WS+'dgg-dvr/site/data/emote-history/img/'; low={k.lower():k for k in V}
tot=np.load(W+'/work/out/rel.npz')['tot']; month=con(tag='c1',mem='300MB',th=2).execute(f"select e,sum(uses) from '{W}/work/out/month.parquet' group by 1").fetchall(); U=dict(month)
G=W+'/dgg-src/'; ls={}
for r in ('web2','gui2'):
    for c in subprocess.run(['git','-C',G+r,'log','--format=%H','--diff-filter=AM','--name-only','--','*.png'],capture_output=True,text=True).stdout.split('\n\n'):
        pass
    cur=None
    for l in subprocess.run(['git','-C',G+r,'log','--format=@%H','--diff-filter=AM','--name-only','--','*.png'],capture_output=True,text=True).stdout.splitlines():
        if l.startswith('@'): cur=l[1:]
        elif 'emot' in l: ls.setdefault(os.path.basename(l)[:-4].lower(),(r,cur,l))
S=48; pics={}; miss=[]
for e,name in enumerate(EM):
    if U.get(e,0)<500: continue
    im=None; v=V.get(low.get(name.lower(),''))
    if v:
        n=[x for x in v if x['t']==1] or v; x=max(n,key=lambda x:(x['spans'][-1][1] or '9999',x['spans'][-1][0]))
        try: im=Image.open(H+x['img']); im.seek(0); im=im.convert('RGBA').crop((0,0,x.get('fw') or x['w'],x['h']))
        except Exception as q: im=None
    if im is None and name.lower() in ls:
        r,cm,p=ls[name.lower()]; b=subprocess.run(['git','-C',G+r,'show',f'{cm}:{p}'],capture_output=True).stdout
        try: im=Image.open(io.BytesIO(b)).convert('RGBA')
        except Exception: im=None
    if im is None: miss.append((name,U[e])); continue
    bb=im.getbbox(); im=im.crop(bb) if bb else im; k=min(S/im.width,S/im.height); im=im.resize((max(1,round(im.width*k)),max(1,round(im.height*k))),Image.LANCZOS); pics[e]=im
cols=24; rows=-(-len(pics)//cols); A=Image.new('RGBA',(cols*S,rows*S)); pos={}
for i,(e,im) in enumerate(sorted(pics.items(),key=lambda k:-U[k[0]])): x,y=i%cols*S,i//cols*S; A.alpha_composite(im,(x+(S-im.width)//2,y+(S-im.height)//2)); pos[EM[e]]=i
A.save(W+'/out_site/atlas.webp',quality=58,alpha_quality=80,method=6); json.dump({'cols':cols,'rows':rows,'size':S,'pos':pos},open(W+'/work/out/atlas.json','w')); print(len(pics),A.size,os.path.getsize(W+'/out_site/atlas.webp'),'missing',miss)
