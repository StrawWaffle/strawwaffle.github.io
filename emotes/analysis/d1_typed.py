from common import *
import numpy as np,pandas as pd,glob,scipy.sparse as sp
t0=time.time(); voc=con().execute(f"select w from '{W}/work/out/vocab.parquet' order by n desc").fetchnumpy()['w']; vi=pd.Index(voc)
O=np.zeros((2,len(voc),len(EM)),'f4'); X=np.zeros_like(O)
for f in sorted(glob.glob(W+'/work/out/ew/*.parquet')):
    d=pd.read_parquet(f); w=vi.get_indexer(d.w)
    for h in (0,1):
        m=(d.half==h).values; o=sp.csr_matrix((d.n.values[m].astype('f4'),(w[m],d.e.values[m])),O.shape[1:]); 
        if not o.nnz: continue
        cw=np.asarray(o.sum(1)).ravel(); ce=np.asarray(o.sum(0)).ravel(); a=np.nonzero(cw)[0]; b=np.nonzero(ce)[0]
        X[h][np.ix_(a,b)]+=np.outer(cw[a],ce[b]/ce.sum()); q=o.tocoo(); O[h][q.row,q.col]+=q.data
np.savez(W+'/work/out/typed.npz',o=O,x=X,voc=voc); print('a1',time.time()-t0)
o=O.sum(0);x=X.sum(0)
for e in ['OMEGALUL','monkaS','CINEMA','NAHH','hesRight','MMMM','JAMSTINY','GIGACHAD','PAINSTINY','PEPE','NoTears','DuckerZ','Klappa','BINGQILIN','SCHIZO','COOMER','dggL','AngelThump','DANKMEMES','MALARKEY','OverRustle','Abathur','ASLAN']:
    i=IX[e]; z=(o[:,i]-x[:,i])/np.sqrt(np.maximum(x[:,i],1)); l=np.log2((o[:,i]+30)/(x[:,i]+30)); g=np.where(z>5,l,-9); print(e,int(o[:,i].sum()),[(voc[j],round(2**l[j],1)) for j in np.argsort(-g)[:16]])
