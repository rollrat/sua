"""Small-step XPBD cloth solver (numba) with a voxel signed-distance collider. Used to drape garments and hair curtains."""
import numpy as np
from numba import njit
from scipy.spatial import cKDTree
from lib.core import tris, vnormals, normalize

class SDF:
    def __init__(s, lo, h, D): s.lo, s.h, s.D = np.asarray(lo, float), float(h), D.astype(np.float32)
    def __call__(s, P):
        from scipy.ndimage import map_coordinates
        return map_coordinates(s.D, ((np.asarray(P, float) - s.lo) / s.h).T, order=1, mode='nearest')
    def grad(s, P, e=.35):
        G = np.stack([s(P + np.eye(3)[k] * e) - s(P - np.eye(3)[k] * e) for k in range(3)], 1); return normalize(G)
def mesh_sdf(parts, lo, hi, h=.6, dens=.38, smooth=.0):
    """parts: [(V,F)...] roughly closed, outward oriented."""
    S, N = [], []
    for V, F in parts:
        T = tris(F); a, b, c = V[T[:, 0]], V[T[:, 1]], V[T[:, 2]]; vn = vnormals(V, F, T); L = np.maximum(np.linalg.norm(b - a, axis=1), np.maximum(np.linalg.norm(c - a, axis=1), np.linalg.norm(c - b, axis=1))); k = np.clip(np.ceil(L / dens), 1, 40).astype(int)
        for n in np.unique(k):
            m = k == n; i, j = np.meshgrid(np.arange(n + 1), np.arange(n + 1), indexing='ij'); q = i + j <= n; u, v = i[q] / n, j[q] / n; w = 1 - u - v
            for A, B in ((S, (a[m], b[m], c[m])), (N, (vn[T[m, 0]], vn[T[m, 1]], vn[T[m, 2]]))): A.append((B[0][:, None] * w[None, :, None] + B[1][:, None] * u[None, :, None] + B[2][:, None] * v[None, :, None]).reshape(-1, 3))
    S, N = np.concatenate(S), normalize(np.concatenate(N)); lo, hi = np.asarray(lo, float), np.asarray(hi, float); n = np.ceil((hi - lo) / h).astype(int) + 1; G = np.stack(np.meshgrid(*[lo[k] + h * np.arange(n[k]) for k in range(3)], indexing='ij'), -1).reshape(-1, 3)
    d, i = cKDTree(S).query(G, k=4, workers=-1); v = G[:, None] - S[i]; sg = np.einsum('nkj,nkj->nk', v, N[i]); w = 1 / (d + .05) ** 2; side = (sg * w).sum(1); D = np.where(side >= 0, d[:, 0], -d[:, 0]).reshape(n)
    if smooth:
        from scipy.ndimage import gaussian_filter
        D = gaussian_filter(D, smooth / h)
    return SDF(lo, h, D)

@njit(cache=True, fastmath=True)
def _samp(D, lo, h, x, y, z):
    fx, fy, fz = (x - lo[0]) / h, (y - lo[1]) / h, (z - lo[2]) / h; nx, ny, nz = D.shape
    if fx < 0 or fy < 0 or fz < 0 or fx >= nx - 1 or fy >= ny - 1 or fz >= nz - 1: return 99.
    i, j, k = int(fx), int(fy), int(fz); a, b, c = fx - i, fy - j, fz - k
    return ((D[i, j, k] * (1 - a) + D[i + 1, j, k] * a) * (1 - b) + (D[i, j + 1, k] * (1 - a) + D[i + 1, j + 1, k] * a) * b) * (1 - c) + ((D[i, j, k + 1] * (1 - a) + D[i + 1, j, k + 1] * a) * (1 - b) + (D[i, j + 1, k + 1] * (1 - a) + D[i + 1, j + 1, k + 1] * a) * b) * c

@njit(cache=True, fastmath=True)
def run(X, w, I, J, L, C, comp, T, kT, D, lo, h, thick, fric, steps, dt, g, damp, wind):
    """X positions, w inverse mass, constraints (I,J,L, compliance C, comp = resistance to compression 0..1), soft targets T with per-vertex rate kT."""
    n = len(X); V = np.zeros_like(X); P = X.copy()
    for st in range(steps):
        for i in range(n):
            if w[i] == 0: 
                for k in range(3): P[i, k] = X[i, k]
                continue
            for k in range(3): V[i, k] = (V[i, k] + (g[k] + wind[i, k]) * dt) * damp; P[i, k] = X[i, k] + V[i, k] * dt
        for q in range(len(I)):
            i, j = I[q], J[q]; dx, dy, dz = P[i, 0] - P[j, 0], P[i, 1] - P[j, 1], P[i, 2] - P[j, 2]; l = (dx * dx + dy * dy + dz * dz) ** .5; ws = w[i] + w[j]
            if ws == 0 or l < 1e-9: continue
            c = l - L[q]
            if c < 0: c *= comp[q]
            s = c / (ws + C[q] / (dt * dt)) / l
            P[i, 0] -= w[i] * s * dx; P[i, 1] -= w[i] * s * dy; P[i, 2] -= w[i] * s * dz; P[j, 0] += w[j] * s * dx; P[j, 1] += w[j] * s * dy; P[j, 2] += w[j] * s * dz
        for i in range(n):
            if w[i] == 0: continue
            for k in range(3): P[i, k] += (T[i, k] - P[i, k]) * kT[i, k]
            x, y, z = P[i, 0], P[i, 1], P[i, 2]; d = _samp(D, lo, h, x, y, z)
            if d < thick[i]:
                e = .5 * h; nx = _samp(D, lo, h, x + e, y, z) - _samp(D, lo, h, x - e, y, z); ny = _samp(D, lo, h, x, y + e, z) - _samp(D, lo, h, x, y - e, z); nz = _samp(D, lo, h, x, y, z + e) - _samp(D, lo, h, x, y, z - e); m = (nx * nx + ny * ny + nz * nz) ** .5 + 1e-9; nx /= m; ny /= m; nz /= m; p = min(thick[i] - d, .6)
                P[i, 0] += nx * p; P[i, 1] += ny * p; P[i, 2] += nz * p
                tx, ty, tz = P[i, 0] - X[i, 0], P[i, 1] - X[i, 1], P[i, 2] - X[i, 2]; dn = tx * nx + ty * ny + tz * nz; P[i, 0] -= fric * (tx - dn * nx); P[i, 1] -= fric * (ty - dn * ny); P[i, 2] -= fric * (tz - dn * nz)
        for i in range(n):
            for k in range(3): V[i, k] = (P[i, k] - X[i, k]) / dt; X[i, k] = P[i, k]
    return X

def cloth_constraints(V, F, stretch=1e-7, shear=2e-6, bend=2e-5, bend4=None, scale=None, bcomp=1.):
    """distance constraints for a quad mesh. bend4: extra stiffness over four edges (thick knit). scale: fn(edge midpoints, directions) -> rest-length factor."""
    E = {}; S = {}; ef = {}
    for fi, f in enumerate(F):
        m = len(f)
        for k in range(m): a, b = f[k], f[(k + 1) % m]; key = (min(a, b), max(a, b)); E[key] = 1; ef.setdefault(key, []).append(fi)
        if m == 4: S[(min(f[0], f[2]), max(f[0], f[2]))] = 1; S[(min(f[1], f[3]), max(f[1], f[3]))] = 1
    def opp(f, v, o): i = f.index(v); c0, c1 = f[i - 1], f[(i + 1) % len(f)]; return c0 if c0 != o else c1
    nxt = {}                                           # straight continuation: (p -> v) goes on to q
    for (a, b), fs in ef.items():
        if len(fs) == 2:
            for v, o in ((a, b), (b, a)):
                p, q = opp(tuple(F[fs[0]]), v, o), opp(tuple(F[fs[1]]), v, o)
                if p != q: nxt[p, v] = q; nxt[q, v] = p
    B = {(min(p, q), max(p, q)): 1 for (p, v), q in nxt.items()}; B4 = {}
    if bend4 is not None:
        for (p, v), q in nxt.items():
            a, b, c = p, v, q
            for _ in range(2):
                d = nxt.get((b, c))
                if d is None: break
                b, c = c, d
            else:
                if a != c: B4[(min(a, c), max(a, c))] = 1
    out = []
    for D_, c_, cp in ((E, stretch, 1.), (S, shear, .9), (B, bend, bcomp), (B4, bend4, bcomp)):
        if not D_: continue
        K = np.array([k for k in D_ if k[0] != k[1]], int); d = V[K[:, 0]] - V[K[:, 1]]; L = np.linalg.norm(d, axis=1)
        if scale is not None: L = L * scale((V[K[:, 0]] + V[K[:, 1]]) / 2, d / np.maximum(L, 1e-9)[:, None])
        out.append((K, L, np.full(len(K), c_), np.full(len(K), cp)))
    K = np.concatenate([o[0] for o in out]); r = np.random.RandomState(0).permutation(len(K)); return K[r, 0], K[r, 1], np.concatenate([o[1] for o in out])[r], np.concatenate([o[2] for o in out])[r], np.concatenate([o[3] for o in out])[r]
def simulate(V, F, sdf, pin=None, soft=None, thick=.3, frames=90, sub=12, fric=.25, g=(0, 0, -981.), damp=.9965, wind=None, target=None, **k):
    I, J, L, C, cp = cloth_constraints(V, F, **k); n = len(V); w = np.ones(n)
    if pin is not None: w[pin] = 0
    return run(V.astype(float).copy(), w, I, J, L, C, cp, (V if target is None else target).astype(float), np.zeros((n, 3)) if soft is None else (np.repeat(np.asarray(soft, float)[:, None], 3, 1) if np.ndim(soft) == 1 else np.asarray(soft, float)).copy(), sdf.D, sdf.lo, sdf.h, np.broadcast_to(np.asarray(thick, float), (n,)).copy(), fric, frames * sub, 1 / 60 / sub, np.array(g, float), damp, np.zeros((n, 3)) if wind is None else wind.astype(float))
