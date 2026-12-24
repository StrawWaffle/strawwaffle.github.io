"""Typed words with a month-clustered z, kept to words many months agree on."""
from common import *
import numpy as np,pandas as pd,glob,scipy.sparse as sp
t0=time.time(); d0=np.load(W+'/work/out/typed.npz',allow_pickle=True); voc=d0['voc']; vi=pd.Index(voc); S2=np.zeros((len(voc),len(EM)),'f4'); ER=np.zeros((4,len(voc),len(EM)),'f4'); EX=np.zeros_like(ER)
for f in sorted(glob.glob(W+'/work/out/ew/*.parquet')):
    d=pd.read_parquet(f); w=vi.get_indexer(d.w); y=int(os.path.basename(f)[:4]); er=0 if y<2018 else 1 if y<2021 else 2 if y<2024 else 3
    o=np.asarray(sp.csr_matrix((d.n.values.astype('f4'),(w,d.e.values)),S2.shape).todense()); cw=o.sum(1); ce=o.sum(0); a=np.nonzero(cw)[0]; b=np.nonzero(ce)[0]; ix=np.ix_(a,b)
    x=np.outer(cw[a],ce[b]/ce.sum()); oo=o[ix]; S2[ix]+=(oo-x)**2; ER[er][ix]+=oo; EX[er][ix]+=x
O=d0['o'].sum(0);X=d0['x'].sum(0); np.savez(W+'/work/out/typed2.npz',z=((O-X)/np.sqrt(np.maximum(S2,1))).astype('f4'),eo=ER,ex=EX); print('a2',time.time()-t0)
