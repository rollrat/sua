"""plain mannequin head on the character's own head cage: same skull, jaw and neck ring, without eyes, nose or mouth"""
import sys, numpy as np; sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)) + '/..'); import skel as sk, face as fc
from lib.core import *
def blank_cage():
    """left half cage in head space (x, -d, z), faces, unrolled coordinates of the face region (nan elsewhere)"""
    V,U=fc.cage({}); T=fc.TP; g=T.g; fs=set(g[p] for p in g if p[0]<=fc.R17 and p[1]<=fc.NF)|set(sum(T.E[:5],[]))|set(sum(T.M[:6],[])); i=np.array(sorted(fs)); x,d=fc.surf(U[i,0],U[i,1]); V=V.copy(); V[i]=np.c_[x,-d,U[i,1]]
    gone=set(sum(T.E[5:],[]))|set(sum(T.M[6:],[])); F=[f for f in T.F if not (set(f)&gone)]
    def zipup(L,n,wrap):
        Q=[]
        if wrap: Q=[(L[k],L[n-k],L[n-k-1],L[k+1]) for k in range(1,n//2-1)]+[(L[0],L[n-1],L[1]),(L[n//2-1],L[n//2+1],L[n//2])]
        else: Q=[(L[k],L[n-1-k],L[n-2-k],L[k+1]) for k in range(n//2-1)]+[(L[n//2-1],L[n//2+1],L[n//2])]
        return Q
    F+=zipup(T.E[4],24,True)+zipup(T.M[5],13,False); W=np.full((len(V),2),np.nan); W[i]=U[i]; return V,F,W
def blank_head(levels=1):
    Vh,F,U=blank_cage(); u=np.unique(np.concatenate([np.array(f) for f in F])); V,F,mir=fc.full(Vh,F); front=np.zeros(len(V)); front[:len(U)]=~np.isnan(U[:,0]); front[mir]=np.maximum(front[mir],front[:len(U)]); UV=np.zeros((len(V),2)); q=np.nan_to_num(U); UV[:len(U)]=q; UV[mir]=q*(-1,1); UV[:len(U)]=q; c=np.array([np.mean([V[v] for v in f],0) for f in F])
    M=None
    for _ in range(levels): m,F,_=catmull_clark(F,len(V) if M is None else M.shape[0]); M=m if M is None else m@M
    X=M@V; f=M@front; uv=M@UV; k=f>.999; x,d=fc.surf(np.abs(uv[k,0]),np.clip(uv[k,1],-.2,20.6)); P=np.c_[x*np.sign(uv[k,0]),-d,np.clip(uv[k,1],-.2,20.6)]; X[k]=P; used=np.zeros(len(X),bool); used[np.unique(np.concatenate([np.array(q) for q in F]))]=True
    w=smooth01(f,.2,.999); 
    from body import nbr_mat,taubin; A=nbr_mat(F,len(X)); wz=smooth01(X[:,2],.4,2.4); X=taubin(X,A,10,mask=wz); soft=wz*smooth01(-X[:,1],-9.5,-5.); mid=abs(X[:,0])<1e-6
    for _ in range(16): dl=(A@X-X)*(.5*soft)[:,None]; dl[mid,0]=0; X=X+dl
    X[:,1]-=.05*soft; m=np.full(len(X),-1); ids=np.nonzero(used)[0]; m[ids]=np.arange(len(ids)); V=sk.h2w(X[ids]); T=tris([tuple(int(m[v]) for v in q) for q in F]); N=vnormals(V,T)
    if (N*(V-V.mean(0))).sum(1).mean()<0: T=T[:,::-1]
    return V,T
