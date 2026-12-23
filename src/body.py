"""The base body: one skin from the neck to the toes (assets/base_body.npz, made by mannequin/), its weights, the pieces of it that are ever shown, and the distance function on which all clothes are laid.  Modelling pose, cm."""
import paths
import numpy as np
from scipy import sparse
from lib.core import *
import skel as sk
A = paths.ROOT + 'assets/'
# ------------------------------------------------------------------ small mesh tools
def nbr_mat(F, n):
    N = neighbours(F, n); r = [i for i in range(n) for _ in N[i]]; c = [j for i in range(n) for j in N[i]]; M = sparse.csr_matrix((np.ones(len(r)), (r, c)), shape=(n, n)); return sparse.diags(1 / np.maximum(np.asarray(M.sum(1)).ravel(), 1)) @ M
def taubin(V, M, it=4, lam=.5, mu=-.53, mask=1.):
    m = np.broadcast_to(mask, (len(V),))[:, None]
    for _ in range(it):
        for l in (lam, mu): V = V + (M @ V - V) * l * m
    return V
def sub(V, F, keep):
    F2 = [f for f in F if all(keep[v] for v in f)]; ids = np.unique(np.concatenate([np.array(f) for f in F2])); m = -np.ones(len(V), int); m[ids] = np.arange(len(ids)); return ids, [tuple(int(m[v]) for v in f) for f in F2]
def border(F):
    from collections import Counter
    c = Counter((min(a, b), max(a, b)) for f in F for a, b in zip(f, f[1:] + f[:1])); return np.unique([v for e, k in c.items() if k == 1 for v in e])
def loops(F):
    """closed border loops, in the direction of the faces"""
    E = {}
    for f in F:
        for a, b in zip(f, f[1:] + f[:1]): E.setdefault((min(a, b), max(a, b)), []).append((a, b))
    nx = {v[0][0]: v[0][1] for v in E.values() if len(v) == 1}; out = []
    while nx:
        a = next(iter(nx)); l = [a]; b = nx.pop(a)
        while b != a: l.append(b); b = nx.pop(b)
        out.append(np.array(l))
    return out

def cage_rows(F, n, start):
    """number of edges from the vertices `start`"""
    N = neighbours(F, n); d = np.full(n, 99.); d[start] = 0; q = list(start); k = 0
    while k < len(q):
        a = q[k]; k += 1
        for b in N[a]:
            if d[b] > d[a] + 1: d[b] = d[a] + 1; q.append(b)
    return d
# ------------------------------------------------------------------ the base
_B, _P = {}, {}
FN = {1: 'Thumb', 2: 'Index', 3: 'Middle', 4: 'Ring', 5: 'Little'}
def base():
    """dict: V, F, N (normals of the whole skin, head included), W + names (70 bones), left (faces of the character's left half of the body), head (faces of the head), mir, ring, ear"""
    if not _B:
        z = np.load(A + 'base_body.npz'); V = z['V'].astype(float); F = [tuple(int(v) for v in dict.fromkeys(f)) for f in z['F']]; nb = int(z['nbody']); i = np.arange(len(F)); _B.update(V=V, F=F, N=vnormals(V, F), W=z['W'].astype(float), names=[str(n) for n in z['names']], left=i < nb // 2, head=i >= nb, mir=z['mir'].astype(int), ring=z['ring'].astype(int), ear=z['ear'] > .5, hand=z['hand'].astype(float))
        n = _B['names']; ar = [k for k, b in enumerate(n) if b.startswith(('UpperArm', 'LowerArm', 'Hand', 'Elbow', 'Forearm', *FN.values()))]; _B['aw'] = _B['W'][:, ar].sum(1)
    return _B
def half(P): return np.asarray(P, float) * np.where(np.asarray(P)[:, :1] < 0, [-1., 1, 1], 1.)
# edges of the sleeveless top, front view: neckline height over x, armhole over z.  The skin runs on for 2 cm under the cloth and ends there
NLF = pch([0, 1.2, 2.25, 3.9, 5.0, 5.7, 6.05, 6.6], [120.6, 120.75, 121.15, 122.7, 124.4, 125.9, 127.0, 130.]); NLB = pch([0, 1.5, 3.2, 4.7, 5.6, 6.05, 6.6], [122.6, 122.8, 123.5, 124.9, 126.2, 127.2, 130.])
AHX = pch([109.5, 111.0, 112.2, 114.0, 116.0, 118.5, 121., 123., 125.5, 127.5], [12.6, 10.6, 10.15, 9.95, 9.75, 9.5, 9.35, 9.3, 9.35, 9.4])
def bare(X, yc=3.2):
    """> 0 where the sleeveless top leaves the skin free, < 0 under the cloth (cm, measured in the front view)"""
    x, y, z = np.abs(X[:, 0]), X[:, 1], X[:, 2]; n = z - np.where(y < yc, NLF(x), NLB(x)); n = np.where(x > 6.6, -9., n); return np.maximum(n * np.where(x > 2.8, .75, 1.), np.where(z > 109.5, x - AHX(z), -9.))
ARM0, LEG1, LEG0 = 7.8, 67.3, 13.6                          # cm down the upper arm where the arm piece starts (inside the sleeve); upper and lower end of the leg piece (under the shorts, in the sock)
def parts_of():
    """which piece of skin every face of the left half belongs to: neck, bust (shoulders, only seen with the sleeveless top), arm (with the hand), leg, foot (bare, only with the sleeveless top), or '' - covered by clothes in both outfits and therefore not there at all"""
    B = base(); V, F = B['V'], B['F']; L = np.nonzero(B['left'])[0]; c = np.array([V[list(F[i])].mean(0) for i in L]); hi = np.array([V[list(F[i])].max(0) for i in L]); lo = np.array([V[list(F[i])].min(0) for i in L]); aw = np.array([B['aw'][list(F[i])].mean() for i in L]); s = (c - sk.SH) @ sk._a; s = s - .75 * ((c - sk.SH) @ np.array([-np.cos(sk.A_UP), 0, -np.sin(sk.A_UP)])); q = np.full(len(L), '', dtype=object)          # the cut across the arm leans: further down on the inner side, where the sleeve is short
    arm = (s > ARM0) & (aw > .5); neck = ~arm & (c[:, 2] > 118) & (np.abs(c[:, 0]) < 6.6) & (c[:, 2] > 124.3 + (np.clip(c[:, 1], -2., 8.) + 1.5) * .22 + .05 * c[:, 0]); leg = ~arm & (hi[:, 2] < LEG1) & (lo[:, 2] > LEG0) & (aw < .5); b = bare(c); bust = ~arm & ~neck & ~leg & (b > -2.) & (c[:, 2] > 104.); q[bust] = 'bust'; q[neck] = 'neck'; q[leg] = 'leg'; q[arm] = 'arm'; q[(hi[:, 2] < 20.) & ~leg & (aw < .5)] = 'foot'; return L, q
def palm_side():
    """per vertex of the hand: > 0 on the palm side, measured against the direction in which the finger next to it bends"""
    B = base(); n = B['names']; W = B['W']; N = B['N']; nt = normalize(sk.PALM * .72 - sk.THUMB * .55); th = W[:, [n.index(f'Thumb{k}_L') for k in (1, 2, 3)]].sum(1)[:, None]; return (N * (sk.PALM * (1 - th) + nt * th)).sum(1)
def skin_pieces():
    """left half: {name: dict(V, F, N, ids (vertices of the base), uv per corner in cm, chart)}"""
    if not _P: import inspect; _P.update(cached('skin', _skin_pieces, ''.join(inspect.getsource(f) for f in (_skin_pieces, parts_of, split_ring, palm_side)) + repr((ARM0, LEG1, LEG0, round(float(base()['V'].sum()), 2))))); import foot; _P['foot'] = foot.piece()
    return _P
def _skin_pieces():
    _P = {}; import uvcut; B = base(); L, q = parts_of(); V, N = B['V'], B['N']; g = palm_side(); inside = normalize(np.cross(sk._a, [0, 1., 0])); inside *= np.sign(-inside[0]); ring = set(int(v) for v in B['ring'])
    for nm in ('neck', 'bust', 'arm', 'leg'):
        fi = L[q == nm]; F = [B['F'][i] for i in fi]
        if nm == 'neck': F, V, N, extra = split_ring(F, V, N)
        ids = np.unique(np.concatenate([np.array(f) for f in F])); m = np.full(len(V), -1); m[ids] = np.arange(len(ids)); Fl = [tuple(int(m[v]) for v in f) for f in F]; X, NX = V[ids], N[ids]; c = np.array([X[list(f)].mean(0) for f in Fl]); ch = np.zeros(len(Fl), int); cut = []
        if nm == 'arm':
            hand = np.array([B['hand'][list(f)].mean() for f in F]) > .5; pal = np.array([g[list(f)].mean() for f in F]) > 0; ch = np.where(hand, 1 + pal, 0); ch = uvcut.tidy(Fl, ch); d = normalize(inside * .8 + np.array([0, .6, 0.])); T = [i for i in range(len(Fl)) if ch[i] == 0]; ax = lambda P: axis_arm(P); cut = uvcut.tube_cut(X, [Fl[i] for i in T], ax, d)
        elif nm == 'leg': ax = lambda P: axis_leg(P); cut = uvcut.tube_cut(X, Fl, ax, normalize(np.array([-.75, .66, 0.])))
        elif nm == 'bust': cut = uvcut.tube_cut(X, Fl, lambda P: np.tile(sk.SH + sk._a * 3., (len(P), 1)), normalize(np.array([-.2, .1, -1.])))
        uv, ch = uvcut.unwrap(X, Fl, ch, cut); _P[nm] = dict(V=X, F=Fl, N=NX, ids=ids, uv=uv, chart=ch, W=(B['W'] if nm != 'neck' else np.r_[B['W'], extra])[ids]); V, N = B['V'], B['N']
    return _P
def axis_arm(P): a = sk.EL - sk.SH; f = sk.WR - sk.EL; s = np.clip((P - sk.SH) @ a / (a @ a), 0, 1)[:, None]; t = np.clip((P - sk.EL) @ f / (f @ f), 0, 1)[:, None]; A1, A2 = sk.SH + a * s, sk.EL + f * t; return np.where((np.linalg.norm(P - A1, axis=1) < np.linalg.norm(P - A2, axis=1))[:, None], A1, A2)
def axis_leg(P): z = P[:, 2]; return np.stack([np.interp(z, [sk.ANK[2], sk.KNEE[2], 80.], [q0, q1, q2]) for q0, q1, q2 in zip(sk.ANK, sk.KNEE, (6.9, .4, 80.))], 1) * (1, 1, 0) + np.c_[0 * z, 0 * z, z]
def split_ring(F, V, N):
    """the faces along the ring of the neck take in the points half way between, where the finer mesh of the face has its vertices.  returns faces, vertices and normals with the new points appended, their weights"""
    import headfit; f, c = headfit.ring_curve(); B = base(); rs = set(int(v) for v in B['ring']); an = lambda P: np.arctan2(P[0], -(P[1] - c[1])); new = {}; X, NN, WW, G = [], [], [], []; n = len(V)
    for q in F:
        g = []
        for a, b in zip(q, q[1:] + q[:1]):
            g.append(a)
            if a in rs and b in rs:
                k = (min(a, b), max(a, b))
                if k not in new: a0, a1 = an(V[k[0]]), an(V[k[1]]); d = np.angle(np.exp(1j * (a1 - a0))); m = np.angle(np.exp(1j * (a0 + d / 2))); new[k] = n + len(X); X.append(f(m)); NN.append(normalize(N[k[0]] + N[k[1]])); WW.append((B['W'][k[0]] + B['W'][k[1]]) / 2)
                g.append(new[k])
        G.append(tuple(g))
    return G, np.r_[V, np.array(X)], np.r_[N, np.array(NN)], np.array(WW)
# ------------------------------------------------------------------ distance to the skin
_S = {}
def sdf():
    """distance to the skin of the whole figure (both sides), cm; the clothes are laid and draped on it"""
    from lib.cloth_sim import SDF; import os
    if 's' not in _S:
        f = paths.ROOT + 'build/skin_sdf.npz'
        if not os.path.exists(f):
            os.makedirs(paths.ROOT + 'build', exist_ok=True); B = base(); s = band_sdf(B['V'], B['F'], (-31.15, -13, 0), (31, 14, 136), .35); np.savez(f + f'.{os.getpid()}.npz', lo=s.lo, h=s.h, D=s.D); os.replace(f + f'.{os.getpid()}.npz', f)
        d = np.load(f); _S['s'] = SDF(d['lo'], d['h'], d['D'])
    return _S['s']
def band_sdf(V, F, lo, hi, h, band=2.2, sym=True, dens=.3):
    """signed distance on a grid, exact near the surface, interpolated from a coarse grid further away.  sym: figure and grid are mirror symmetric in x, only the left half is computed"""
    from scipy.spatial import cKDTree; from scipy.ndimage import map_coordinates; from lib.cloth_sim import SDF
    T = tris(F); N = vnormals(V, None, T); a, b, c = V[T[:, 0]], V[T[:, 1]], V[T[:, 2]]; S, M = [V], [N]; L = np.maximum(np.linalg.norm(b - a, axis=1), np.maximum(np.linalg.norm(c - a, axis=1), np.linalg.norm(c - b, axis=1))); k = np.clip(np.ceil(L / dens), 1, 24).astype(int)
    for n in np.unique(k):
        if n == 1: continue
        m = k == n; i, j = np.meshgrid(np.arange(n + 1), np.arange(n + 1), indexing='ij'); q = (i + j <= n) & ~(((i == 0) & (j == 0)) | (i == n) | (j == n)); u, v = i[q] / n, j[q] / n; w = 1 - u - v
        for A_, X in ((S, V), (M, N)): A_.append((X[T[m, 0]][:, None] * w[None, :, None] + X[T[m, 1]][:, None] * u[None, :, None] + X[T[m, 2]][:, None] * v[None, :, None]).reshape(-1, 3))
    S, M = np.concatenate(S), normalize(np.concatenate(M)); lo, hi = np.asarray(lo, float), np.asarray(hi, float); n = np.ceil((hi - lo) / h).astype(int) + 1
    if sym: n[0] = 2 * int(round(-lo[0] / h)) + 1; lo[0] = -(n[0] // 2) * h; m = S[:, 0] > -3.; S, M = S[m], M[m]
    tr = cKDTree(S)
    def dist(P): d, i = tr.query(P, k=4, workers=-1); sg = np.einsum('nkj,nkj->nk', P[:, None] - S[i], M[i]); w = 1 / (d + .05) ** 2; return np.where((sg * w).sum(1) >= 0, d[:, 0], -d[:, 0])
    x0 = n[0] // 2 if sym else 0; f = 5; gx = [np.arange(s0, n[q] + f, f) for q, s0 in enumerate((x0, 0, 0))]; G = np.stack(np.meshgrid(*[lo[q] + h * gx[q] for q in range(3)], indexing='ij'), -1); Dc = dist(G.reshape(-1, 3)).reshape(G.shape[:3]).astype(np.float32); I = np.stack(np.meshgrid(np.arange(x0, n[0]), np.arange(n[1]), np.arange(n[2]), indexing='ij'), -1).reshape(-1, 3).astype(np.int32); D = map_coordinates(Dc, ((I - (x0, 0, 0)) / f).T, order=1).astype(np.float32); m = np.abs(D) < band + f * h * .5; D[m] = dist(lo + h * I[m]); D = D.reshape(n[0] - x0, n[1], n[2])
    if sym: D = np.concatenate([D[1:][::-1], D], 0)
    return SDF(lo, h, D)
def on_skin(P, faces=None, key=None):
    """weights of the closest points of the skin.  faces: mask of the faces that count.  returns weights (n, 70), distances, closest points"""
    import bpy; from mathutils.bvhtree import BVHTree; from mathutils import Vector as Vec
    B = base(); k = key or 'all'
    if k not in _S:
        T, src = [], []
        for i, f in enumerate(B['F']):
            if faces is None or faces[i]: T += [(f[0], f[j], f[j + 1]) for j in range(1, len(f) - 1)]
        _S[k] = (np.array(T), BVHTree.FromPolygons(B['V'].tolist(), T))
    T, tr = _S[k]; P = np.asarray(P, float); W = np.zeros((len(P), B['W'].shape[1])); D = np.zeros(len(P)); Q = np.zeros_like(P)
    for i, p in enumerate(P):
        q, _, j, d = tr.find_nearest(Vec(p)); q = np.array(q); a, b, c = B['V'][T[j]]; v0, v1, v2 = b - a, c - a, q - a; d00, d01, d11, d20, d21 = v0 @ v0, v0 @ v1, v1 @ v1, v2 @ v0, v2 @ v1; e = d00 * d11 - d01 * d01; v = (d11 * d20 - d01 * d21) / e if e > 1e-14 else 0.; w = (d00 * d21 - d01 * d20) / e if e > 1e-14 else 0.; W[i] = B['W'][T[j]].T @ np.clip([1 - v - w, v, w], 0, 1); D[i] = d; Q[i] = q
    return W / np.maximum(W.sum(1, keepdims=True), 1e-9), D, Q
