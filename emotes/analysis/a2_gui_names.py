import os
from common import W
os.chdir(W + "/dgg-src/web2")
import subprocess,json
g=lambda *a: subprocess.run(['git','-C','../gui2',*a],capture_output=True).stdout.decode('utf8','replace')
out=[]
for l in g('log','--reverse','--format=%H %ad','--date=short','--','assets/emotes.json').splitlines():
    h,d=l.split(); s=g('show',f'{h}:assets/emotes.json')
    if s: out.append([d,sorted({x for v in json.loads(s).values() for x in v})])
json.dump(out,open('../gui-names.json','w'))
a=set(out[0][1])
for d,n in out[1:]: print(d,'+',set(n)-a,'-',a-set(n)); a=set(n)
print(len(a),out[-1][0])
