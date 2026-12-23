"""At most four bones per vertex, as game engines and glTF want it.  Simply cutting off the small weights makes cloth jump by up to 17 mm where many bones meet (armpit);
here the bones that are given up are chosen, and the remaining four weighted anew, so that the vertex stays where it was in all check poses and their mirror images."""
import numpy as np
import pose as ps

def mirrored(f):
    q, h = f[0], f[1]; sw = lambda n: n[:-2] + '_R' if n.endswith('_L') else n[:-2] + '_L' if n.endswith('_R') else n
    return {sw(n): np.asarray(v, float) * (1, -1, -1, 1) for n, v in q.items()}, np.asarray(h, float) * (-1, 1, 1)
_M = {}
def matrices(B=None):
    """rotation and translation of every bone in the 24 still poses and their mirror images"""
    k = 0 if B is None else len(B)
    if k not in _M:
        BB = B or ps.skeleton(); H = np.array([b['head'] for b in BB]); fr = ps.frames(loops=False); fr = [(v[0], v[1]) for v in (fr.values() if isinstance(fr, dict) else [f[1:] for f in fr])]; R, T = [], []
        for f in fr + [mirrored(f) for f in fr]: r, p = ps.fk(f[0], f[1], BB); R.append(r); T.append(p - np.einsum('bij,bj->bi', r, H))
        _M[k] = np.array(R), np.array(T)
    return _M[k]
def four(V, W, B=None, k=4, lam=2e-3, low=2e-3):
    """V: A pose in cm, W: dense weights (n, bones).  Returns weights with at most k bones per vertex"""
    W = np.where(W < low, 0, W); W = W / W.sum(1, keepdims=True); ids = np.nonzero((W > 0).sum(1) > k)[0]
    if not len(ids): return W
    X = ps.rest(V[ids], W[ids], B); X = X[0] if isinstance(X, tuple) else X; R, T = matrices(B); out = W.copy()
    for i, x in zip(ids, X):
        S = np.nonzero(W[i])[0]; Y = np.einsum('fbij,j->fbi', R[:, S], x) + T[:, S]; w0 = W[i, S]; t = np.einsum('fbi,b->fi', Y, w0); D = (Y - t[:, None]).transpose(0, 2, 1).reshape(-1, len(S)) * 10; G = D.T @ D / len(D); keep = np.arange(len(S)); w = w0
        while len(keep) > k:
            best = None
            for j in range(len(keep)):
                q = np.delete(keep, j); m = len(q); v0 = w0[q] / w0[q].sum(); K = np.zeros((m + 1, m + 1)); K[:m, :m] = G[np.ix_(q, q)] + lam * np.eye(m); K[m, :m] = K[:m, m] = 1; v = np.linalg.solve(K, np.r_[lam * v0, 1.])[:m]; v = np.maximum(v, 0); v /= v.sum(); c = v @ G[np.ix_(q, q)] @ v + lam * ((v - v0) ** 2).sum()
                if best is None or c < best[0]: best = c, q, v
            _, keep, w = best
        out[i] = 0; out[i, S[keep]] = w
    return out
