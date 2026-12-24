import torch,numpy as np,pandas as pd,time,sys,os
from transformers import AutoTokenizer,AutoModel,AutoModelForSequenceClassification as S
from common import W as _W
W=_W+'/work/out/'
which=sys.argv[1]; t=time.time()
def run(name,cls,texts,f,ml=48,bs=512):
    tk=AutoTokenizer.from_pretrained(name); m=cls.from_pretrained(name,dtype=torch.float16).cuda().eval()
    o=np.argsort([len(x) for x in texts],kind='stable'); out=None
    with torch.inference_mode():
        for i in range(0,len(o),bs):
            b=tk([texts[j] for j in o[i:i+bs]],padding=True,truncation=True,max_length=ml,return_tensors='pt').to('cuda')
            r=f(m(**b),b).float().cpu().numpy().astype('f2')
            if out is None: out=np.zeros((len(o),r.shape[1]),'f2')
            out[o[i:i+bs]]=r
    print(name,len(o),round(time.time()-t),'s',getattr(m.config,'id2label',None) if cls is S else ''); return out
def pool(o,b):
    a=b['attention_mask'][...,None]; v=(o.last_hidden_state*a).sum(1)/a.sum(1); return torch.nn.functional.normalize(v.float(),dim=1)
a=pd.read_parquet(W+'txt.parquet').clean.tolist(); p=pd.read_parquet(W+'plain.parquet').clean.tolist()
if which=='emb': np.save(W+'emb.npy',run('sentence-transformers/all-mpnet-base-v2',AutoModel,a,pool))
if which=='sent': np.save(W+'sent.npy',run('cardiffnlp/twitter-roberta-base-sentiment-latest',S,a+p,lambda o,b:o.logits.float().softmax(-1)))
if which=='emo': np.save(W+'emo.npy',run('SamLowe/roberta-base-go_emotions',S,a,lambda o,b:o.logits.float().sigmoid()))
