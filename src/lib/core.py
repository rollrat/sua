"""Shared geometry helpers. Units: cm. Axes: +X character's left, -Y front, +Z up (Blender convention)."""
import paths
import numpy as np, pickle, os
from scipy import sparse
from scipy.sparse.linalg import spsolve
from scipy.interpolate import PchipInterpolator, CubicSpline, Akima1DInterpolator

def pch(xs, ys):
    f = PchipInterpolator(np.asarray(xs, float), np.asarray(ys, float), extrapolate=False)
    x0, x1, y0, y1 = xs[0], xs[-1], np.asarray(ys, float)[0], np.asarray(ys, float)[-1]
    def g(x):
        x = np.asarray(x, float); return f(np.clip(x, x0, x1))
    return g

def cub(xs, ys, bc='natural'):
    f = CubicSpline(np.asarray(xs, float), np.asarray(ys, float), bc_type=bc)
    def g(x): return f(np.clip(np.asarray(x, float), xs[0], xs[-1]))
    return g

def smooth01(x, a=0., b=1.):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)

def gauss(x, s): return np.exp(-0.5 * (np.asarray(x) / s) ** 2)

class Curve:
    """Smooth 3D/2D curve through points, parameterised by normalised arc length."""
    def __init__(s, P, closed=False, n=400, kind='cubic'):
        P = np.asarray(P, float); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1) ** .5)]
        d /= d[-1]; t = np.linspace(0, 1, n)
        if kind == 'cubic' and len(P) > 2: Q = CubicSpline(d, P, bc_type='periodic' if closed else 'natural')(t)
        elif kind == 'pchip': Q = PchipInterpolator(d, P)(t)
        else: Q = np.stack([np.interp(t, d, P[:, k]) for k in range(P.shape[1])], 1)
        s.Q = Q; L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]; s.len = L[-1]; s.t = L / L[-1]
    def __call__(s, t):
        t = np.asarray(t, float); return np.stack([np.interp(t, s.t, s.Q[:, k]) for k in range(s.Q.shape[1])], -1)
    def tan(s, t, e=2e-3):
        a = s(np.clip(np.asarray(t) + e, 0, 1)) - s(np.clip(np.asarray(t) - e, 0, 1)); return a / (np.linalg.norm(a, axis=-1, keepdims=True) + 1e-12)

def normalize(v, ax=-1): return v / (np.linalg.norm(v, axis=ax, keepdims=True) + 1e-12)

def tris(F):
    T = []
    for f in F:
        for k in range(1, len(f) - 1): T.append((f[0], f[k], f[k + 1]))
    return np.array(T, int).reshape(-1, 3)

def vnormals(V, F, T=None):
    T = tris(F) if T is None else T
    a, b, c = V[T[:, 0]], V[T[:, 1]], V[T[:, 2]]; n = np.cross(b - a, c - a); N = np.zeros_like(V)
    # angle weighted
    def ang(p, q, r):
        u = normalize(q - p); v = normalize(r - p); return np.arccos(np.clip((u * v).sum(1), -1, 1))
    fn = normalize(n)
    for i, w in ((0, ang(a, b, c)), (1, ang(b, c, a)), (2, ang(c, a, b))): np.add.at(N, T[:, i], fn * w[:, None])
    return normalize(N)

def catmull_clark(F, nV, crease=None, sharp_verts=()):
    """Returns (M, F2, parent) where V2 = M @ V. Boundary edges and `crease` edges use the sharp rule.
    parent[k] = (old face, corner) for each new quad, used for bilinear UV refinement."""
    F = [tuple(f) for f in F]; edges = {}; ef = []
    for fi, f in enumerate(F):
        for a, b in zip(f, f[1:] + f[:1]):
            k = (a, b) if a < b else (b, a)
            if k not in edges: edges[k] = len(edges); ef.append([])
            ef[edges[k]].append(fi)
    nE, nF = len(edges), len(F); cr = set()
    for e in (crease or ()): cr.add((min(e), max(e)))
    r, c, v = [], [], []
    def add(i, js, ws):
        for j, w in zip(js, ws): r.append(i); c.append(j); v.append(w)
    fp = nV + nE
    for fi, f in enumerate(F): add(fp + fi, f, [1 / len(f)] * len(f))
    sharp = {}
    vf = [[] for _ in range(nV)]; ve = [[] for _ in range(nV)]
    for fi, f in enumerate(F):
        for a in f: vf[a].append(fi)
    for (a, b), ei in edges.items():
        ve[a].append(b); ve[b].append(a)
        s = len(ef[ei]) != 2 or (a, b) in cr
        if s:
            add(nV + ei, (a, b), (.5, .5)); sharp.setdefault(a, []).append(b); sharp.setdefault(b, []).append(a)
        else:
            w = {a: .25, b: .25}
            for fi in ef[ei]:
                for q in F[fi]: w[q] = w.get(q, 0) + .25 / len(F[fi])
            add(nV + ei, w.keys(), w.values())
    sv = set(sharp_verts)
    for i in range(nV):
        s = sharp.get(i, [])
        if i in sv or len(s) > 2 or len(s) == 1 and False or not vf[i]: add(i, (i,), (1.,)); continue
        if len(s) == 2: add(i, (i, s[0], s[1]), (.75, .125, .125)); continue
        n = len(vf[i]); w = {i: (n - 2) / n if n > 2 else 0.}
        if n < 3: w = {i: 1.}
        else:
            for j in ve[i]: w[j] = w.get(j, 0) + 1 / n ** 2
            for fi in vf[i]:
                for q in F[fi]: w[q] = w.get(q, 0) + 1 / n ** 2 / len(F[fi])
        add(i, w.keys(), w.values())
    M = sparse.csr_matrix((v, (r, c)), shape=(nV + nE + nF, nV))
    F2, par = [], []
    for fi, f in enumerate(F):
        m = len(f)
        for k in range(m):
            a, b, p = f[k], f[(k + 1) % m], f[k - 1]
            e1 = nV + edges[(min(a, b), max(a, b))]; e0 = nV + edges[(min(a, p), max(a, p))]
            F2.append((a, e1, fp + fi, e0)); par.append((fi, k))
    return M, F2, par

def subdiv_uv(F, UV, par):
    """UV: list of per-face corner arrays -> refined list (bilinear)."""
    out = []
    for fi, k in par:
        u = np.asarray(UV[fi]); m = len(u); out.append(np.array([u[k], (u[k] + u[(k + 1) % m]) / 2, u.mean(0), (u[k] + u[k - 1]) / 2]))
    return out

def refine(M, F2, S):
    """second subdivision of the faces S only; neighbours take the new edge points in as extra corners, so there are no cracks.  returns (matrix from the cage, faces, function for the corner uvs)"""
    n = M.shape[0]; M2, F3, par = catmull_clark(F2, n); M2 = sparse.csr_matrix(M2); ed = {}; k = n
    for f in F2:
        for a, b in zip(f, f[1:] + f[:1]):
            e = (min(a, b), max(a, b))
            if e not in ed: ed[e] = k; k += 1
    nin = np.zeros(n, int); nal = np.zeros(n, int); ein = {}
    for fi, f in enumerate(F2):
        for a, b in zip(f, f[1:] + f[:1]): nal[a] += 1; nin[a] += S[fi]; e = (min(a, b), max(a, b)); ein.setdefault(e, []).append(bool(S[fi]))
    use = [i for i, (e, s) in enumerate(ein.items()) if any(s)]; El = list(ed.items()); keep = np.r_[np.arange(n), [El[i][1] for i in use], [n + len(ed) + fi for fi in np.nonzero(S)[0]]].astype(int); new = np.full(M2.shape[0], -1); new[keep] = np.arange(len(keep)); B = M2[keep].tolil()
    for i in range(n):
        if nal[i] == 0 or nin[i] < nal[i]: B.rows[i] = [i]; B.data[i] = [1.]
    for i in use:
        e, q = El[i]
        if not all(ein[e]): r = new[q]; B.rows[r] = sorted(e); B.data[r] = [.5, .5]
    F, src = [], []
    for c, (fi, _) in zip(range(len(F3)), par):
        if S[fi]: F.append(tuple(int(new[v]) for v in F3[c])); src.append((c, None))
    for fi, f in enumerate(F2):
        if S[fi]: continue
        P, w = [], []
        for j, (a, b) in enumerate(zip(f, f[1:] + f[:1])):
            P.append(a); w.append((j, j)); q = new[ed[(min(a, b), max(a, b))]]
            if q >= 0: P.append(int(q)); w.append((j, (j + 1) % len(f)))
        r = next((i for i, (x, y) in enumerate(w) if x != y), 0); F.append(tuple(P[r:] + P[:r])); src.append((fi, w[r:] + w[:r]))          # a fan from an edge point never leaves it dangling
    def corner_uv(uv): C = subdiv_uv(F2, uv, par); return [C[i] if w is None else np.array([(uv[i][a] + uv[i][b]) / 2 for a, b in w]) for i, w in src]
    corner_uv.parent = np.array([par[i][0] if w is None else i for i, w in src])
    return sparse.csr_matrix(B) @ M, F, corner_uv

def relax_solve(n, nbr, pins, w=None):
    """Harmonic layout: every free vertex is the (weighted) average of its neighbours. pins: {idx: vec}."""
    k = len(next(iter(pins.values()))); free = [i for i in range(n) if i not in pins and nbr[i]]; idx = {v: a for a, v in enumerate(free)}
    r, c, v = [], [], []; B = np.zeros((len(free), k))
    for a, i in enumerate(free):
        ws = {j: (w(i, j) if w else 1.) for j in nbr[i]}; s = sum(ws.values()); r.append(a); c.append(a); v.append(s)
        for j, wj in ws.items():
            if j in pins: B[a] += wj * np.asarray(pins[j])
            else: r.append(a); c.append(idx[j]); v.append(-wj)
    A = sparse.csc_matrix((v, (r, c)), shape=(len(free),) * 2); X = spsolve(A, B).reshape(len(free), k)
    out = np.zeros((n, k))
    for i, p in pins.items(): out[i] = p
    for a, i in enumerate(free): out[i] = X[a]
    return out

def neighbours(F, n):
    N = [set() for _ in range(n)]
    for f in F:
        for a, b in zip(f, tuple(f[1:]) + (f[0],)): N[a].add(b); N[b].add(a)
    return N

def weld(V, F, tol=1e-5, attrs=None):
    q = np.round(V / tol).astype(np.int64); _, first, inv = np.unique(q, axis=0, return_index=True, return_inverse=True); inv = inv.ravel()
    order = np.argsort(first); rank = np.empty_like(order); rank[order] = np.arange(len(order))
    return first[order], [tuple(int(rank[inv[i]]) for i in f) for f in F]

def grid_faces(nr, nc, off=0, closed_c=False, flip=False):
    F = []; cc = nc if closed_c else nc - 1
    for j in range(nr - 1):
        for i in range(cc):
            a, b = off + j * nc + i, off + j * nc + (i + 1) % nc; f = (a, b, b + nc, a + nc); F.append(f[::-1] if flip else f)
    return F

def save(name, d, root=paths.ROOT + 'build'):
    os.makedirs(root, exist_ok=True)
    with open(f'{root}/{name}.pkl', 'wb') as f: pickle.dump(d, f)
def load(name, root=paths.ROOT + 'build'):
    with open(f'{root}/{name}.pkl', 'rb') as f: return pickle.load(f)

def cached(name, fn, key, root=paths.ROOT + 'build'):
    """result of a slow step, kept on disk as long as its input (key) stays the same"""
    import hashlib
    os.makedirs(root, exist_ok=True); h = hashlib.md5(repr(key).encode()).hexdigest()[:10]; f = f'{root}/{name}_{h}.pkl'
    if os.path.exists(f):
        with open(f, 'rb') as q: return pickle.load(q)
    r = fn(); t = f + f'.{os.getpid()}'
    with open(t, 'wb') as q: pickle.dump(r, q)
    os.replace(t, f); return r
