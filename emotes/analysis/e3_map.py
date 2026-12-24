from common import *
import numpy as np,umap
from sklearn.cluster import AgglomerativeClustering
t0=time.time(); r=np.load(W+'/work/out/rel.npz'); ok=np.nonzero((r['tot']>8000)&(r['rel']>.45))[0]; S=r['S'][np.ix_(ok,ok)]; D=np.clip(1-S,0,2); np.fill_diagonal(D,0)
xy=umap.UMAP(n_neighbors=10,min_dist=.35,metric='precomputed',random_state=4).fit_transform(D)
nn=lambda M: np.argsort(M+np.eye(len(M))*9,1)[:,:8]; from scipy.spatial.distance import cdist; a=nn(D);b=nn(cdist(xy,xy)); print(len(ok),'map keeps',np.mean([len(set(p)&set(q))/8 for p,q in zip(a,b)]),'of 8 nearest')
for k in (14,18): 
    lab=AgglomerativeClustering(k,metric='precomputed',linkage='average').fit_predict(D); print(k,np.bincount(lab))
from scipy.cluster.hierarchy import linkage,fcluster
lab=AgglomerativeClustering(16,linkage='ward').fit_predict(np.linalg.svd(S)[0][:,:25]*np.sqrt(np.linalg.svd(S)[1][:25]))
for l in range(16): print(l,(lab==l).sum(),[EM[ok[i]] for i in sorted(np.nonzero(lab==l)[0],key=lambda i:-r['tot'][ok[i]])][:26])
np.savez(W+'/work/out/map.npz',ok=ok,xy=xy,lab=lab); print(time.time()-t0)
