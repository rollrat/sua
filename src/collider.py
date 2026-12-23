"""The clothed figure as a distance field: skin with head and ears, and over it the garments of the upper body.  The hair is draped on it.
python collider.py          rebuild from the finished garments (cloth.upper())
python collider.py standin  rebuild from a rough stand-in: the skin moved out by the thickness of the clothes, the vest hanging straight down from the shoulder blades"""
import paths
import numpy as np, os, sys, hashlib
import body as bd, skel as sk
from lib.core import *
from lib.cloth_sim import SDF
FILE = paths.ROOT + 'build/dressed_sdf.npz'; LO, HI, H = (-24., -17., 79.8), (24., 18.5, 158.), .48
SKIP = ('button', 'tie_knot', 'tie_blade', 'shirt_front')                 # lie in the opening of the vest, away from the hair
def grid(s): return np.stack(np.meshgrid(*[s.lo[k] + s.h * np.arange(s.D.shape[k]) for k in range(3)], indexing='ij'), -1)
def skin():
    B = bd.base(); V = B['V']; F = [f for f in B['F'] if V[list(f), 2].max() > LO[2] - 3.]; ids = np.unique(np.concatenate([np.array(f) for f in F])); q = np.full(len(V), -1); q[ids] = np.arange(len(ids)); return bd.band_sdf(V[ids], [tuple(int(q[v]) for v in f) for f in F], LO, HI, H, band=3.)
def garments():
    """outer faces of the finished garments in the modelling pose: (V, triangles, how far behind the faces counts as cloth)"""
    import cloth as cl; s = bd.sdf(); f = cl.form(); out = []
    for p in cl.upper():
        if p.name in SKIP: continue
        V, F = np.asarray(p.V, float), p.F; R = p.name.endswith('R')
        if p.name.startswith('sleeve'): V, F = cl._SL['outer'][:2]; V = V * (-1 if R else 1, 1, 1); T = tris(F)[:, ::-1 if R else 1]; m = f(V[T].mean(1)) > -.1          # without its lining and without what the vest covers
        else: T = tris(F); n = normalize(np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])); c = V[T].mean(1); m = s(c + .3 * n) > s(c - .3 * n)          # linings face the body
        T = T[m]; ids = np.unique(T); q = np.full(len(V), -1); q[ids] = np.arange(len(ids)); out.append((V[ids], q[T], .7 if p.name[:4] in ('trim', 'hem_') else 1.6 if p.name == 'collar' else 3.))
    return out
def shell(V, T, deep, lo, h, shape, band=3., dens=.3):
    """distance to an open, outward facing shell on a grid: negative behind its faces, positive in front of them and beyond its edges; `band` where it is further away"""
    from scipy.spatial import cKDTree
    keep, T = weld(V, [tuple(t) for t in T], 2e-3); V = V[keep]; T = np.array([t for t in T if len(set(t)) == 3]); N = vnormals(V, None, T); E = np.sort(np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), 1); u, c = np.unique(E, axis=0, return_counts=True); u = u[c == 1]; a, b, c = (V[T[:, k]] for k in range(3)); S, M, R = [], [], []; L = np.maximum(np.linalg.norm(b - a, axis=1), np.maximum(np.linalg.norm(c - a, axis=1), np.linalg.norm(c - b, axis=1))); k = np.clip(np.ceil(L / dens), 2, 24).astype(int)
    for n in np.unique(k):
        m = k == n; i, j = np.meshgrid(np.arange(n + 1), np.arange(n + 1), indexing='ij'); q = i + j <= n; w = np.stack([1 - (i[q] + j[q]) / n, i[q] / n, j[q] / n], 1); S.append(np.einsum('kc,tcx->tkx', w, V[T[m]]).reshape(-1, 3)); M.append(np.einsum('kc,tcx->tkx', w, N[T[m]]).reshape(-1, 3))
    S, M = np.concatenate(S), normalize(np.concatenate(M)); e = np.concatenate([V[u[:, 0]] * (1 - t) + V[u[:, 1]] * t for t in np.linspace(0, 1, 9)]); edge = cKDTree(e).query(S, distance_upper_bound=.06)[0] < .06; tr = cKDTree(S); D = np.full(shape, band, np.float32); i0 = np.maximum(np.floor((V.min(0) - band - lo) / h).astype(int), 0); i1 = np.minimum(np.ceil((V.max(0) + band - lo) / h).astype(int) + 1, shape); I = np.stack(np.meshgrid(*[np.arange(p, q) for p, q in zip(i0, i1)], indexing='ij'), -1).reshape(-1, 3); P = lo + h * I; d, i = tr.query(P, k=4, workers=2, distance_upper_bound=band); m = np.isfinite(d[:, 0]); I, P, d, i = I[m], P[m], d[m], i[m]; ok = np.isfinite(d); i = np.where(ok, i, 0); w = np.where(ok, 1 / (d + .05) ** 2, 0); sg = np.einsum('nkj,nkj->nk', P[:, None] - S[i], M[i]); D[tuple(I.T)] = np.where(((sg * w).sum(1) < 0) & ~edge[i[:, 0]] & (d[:, 0] < deep), -d[:, 0], d[:, 0]); return D
def stamp(G): return hashlib.md5(b''.join(np.round(v, 2).astype(np.float32).tobytes() for v, _, _ in G)).hexdigest()[:10]
def standin(s):
    """rough clothes: vest (.85 cm, loose below the shoulder blades), collar and sleeves (1.3 cm)"""
    G = grid(s); x, y, z = np.abs(G[..., 0]), G[..., 1], G[..., 2]; a = (G - sk.SH * (1, 1, 1)); a[..., 0] = x - sk.SH[0]; u = a @ sk._a; o = .85 + .45 * smooth01(u, 1., 4.); o = np.where(u > 15., 0., o); neck = (np.hypot(x, y - 3.4) < 7.2) & (z > 122.); o = np.where(neck, .85 + .4 * smooth01(z, 123.5, 126.), o); o = np.where(z > 129.6, 0., o); D = s.D - o
    zk = [83.9, 86.5, 89.3, 91.6, 94.5, 98.5, 103., 107., 110.6]; W, Fr, Bk = (pch(zk, v) for v in ([14.6, 14.45, 14.15, 14.75, 14.3, 13.6, 12.95, 12.4, 12.05], [-9.15, -9.05, -8.75, -9.25, -9.15, -9.1, -9.15, -9.2, -9.2], [10.55, 10.45, 9.95, 10.2, 9.65, 8.95, 8.4, 8.3, 8.4])); zc = np.minimum(z, 110.6); an = np.arctan2(x, 1.2 - y); r = np.hypot(x, y - 1.2); sn, c = np.sin(an), np.cos(an); d = np.where(c >= 0, 1.2 - Fr(zc), Bk(zc) - 1.2); g = (r - (np.abs(sn / W(zc)) ** 2.45 + np.abs(c / d) ** 2.45) ** (-1 / 2.45)) * .93 + .055 * np.maximum(z - 109.5, 0) ** 2
    g = np.where(z > 124., 9., g); k = .9; m = np.minimum(D, g) - k * .25 * np.maximum(1 - np.abs(D - g) / k, 0) ** 2; return np.where(z > 124., D, m).astype(np.float32)
def build(real=True):
    s = skin()
    if real:
        import cloth as cl; G = garments(); D = s.D; key = 'cloth ' + stamp(G); q = grid(s); f = cl.form(); z = q[..., 2]; f = f(q.reshape(-1, 3)).reshape(D.shape); D = np.where((z > 84.) & (z < 123.) & (np.abs(q[..., 0]) < 16.), np.minimum(D, f), D)          # the volume on which the vest is cut lies under it: nothing gets between vest and body
        for V, T, deep in G: D = np.minimum(D, shell(V, T, deep, s.lo, s.h, D.shape))
        from scipy.ndimage import gaussian_filter; D = np.minimum(s.D, (gaussian_filter(D, .8, truncate=3.) - .05) * (z < 131.5) + D * (z >= 131.5))          # hair slides over rounded edges
    else: D = standin(s); key = 'standin'
    f = FILE + f'.{os.getpid()}.npz'; np.savez(f, lo=s.lo, h=s.h, D=np.asarray(D, np.float32), key=key); os.replace(f, FILE); _S.clear(); return dressed()
_S = {}
def dressed():
    """the collider in use (build/dressed_sdf.npz); .key tells what it was made from"""
    if 's' not in _S:
        if not os.path.exists(FILE): build(False)
        d = np.load(FILE); s = SDF(d['lo'], d['h'], d['D']); s.key = str(d['key']); _S['s'] = s
    return _S['s']
def fresh():
    """does the collider belong to the present garments?"""
    return dressed().key == 'cloth ' + stamp(garments())
if __name__ == '__main__':
    import time; t = time.time(); s = build('standin' not in sys.argv); print(s.key, s.D.shape, 'time', round(time.time() - t, 1))
    for z in np.arange(130, 82, -4.):
        r = []
        for x in (0, 4, 8, 11.5):
            ys = np.arange(-16, 17, .05); i = ys[s(np.c_[np.full(len(ys), x), ys, np.full(len(ys), z)]) < 0]; r.append((float(i.min().round(1)), float(i.max().round(1))) if len(i) else None)
        print(int(z), 'front / back at x 0, 4, 8, 11.5:', r)
