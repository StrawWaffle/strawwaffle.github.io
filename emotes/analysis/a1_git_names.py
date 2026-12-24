import os
from common import W
os.chdir(W + "/dgg-src/web2")
import subprocess,re,json,collections
g=lambda *a: subprocess.run(['git',*a],capture_output=True).stdout.decode('utf8','replace')
paths=['static/chat/css/emoticons.css','assets/emotes.json','assets/emotes/emoticons.scss','assets/emotes/emoticons.css','static/chat/css/style.min.css']
rows=[l.split() for l in g('log','--reverse','--format=%H %ad','--date=short','--first-parent','--',*paths).splitlines()]
span={}; prev=None; vers=[]
for h,d in rows:
    names=set()
    for p in paths:
        s=g('show',f'{h}:{p}')
        if not s: continue
        if p.endswith('.json'):
            try: j=json.loads(s); names|={x for v in j.values() for x in v}
            except Exception as e: print('bad',h,d)
        else: names|=set(re.findall(r'chat-emote-([A-Za-z0-9_]+)',s)) 
    if names: vers.append((d,names))
first={};last={};
for d,n in vers:
    for x in n: first.setdefault(x,d); last[x]=d
lastd=vers[-1][0]
print(len(vers),vers[0][0],lastd,[len(n) for _,n in vers])
out={x:[first[x], None if last[x]==lastd else min(d for d,n in vers if d>=last[x] and x not in n)] for x in first}
for x,s in sorted(out.items(),key=lambda k:(k[1][0],k[1][1] or "9")): print(x,s,end='; ')
json.dump(out,open('../git-names.json','w'))
