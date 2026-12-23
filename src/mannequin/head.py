"""plain mannequin head, bald: today's face (untouched) on a new skull, a new nape and clean ears, one closed quad surface that ends on skn.ring(22).
model axes: cm, +X = character's left, -Y = front, +Z = up.   python head.py  ->  head.npz

1. the wanted skull is a smooth radial function around C0 (symmetric spherical harmonics fitted to a few profile lines), today's face is laid into it, the neck tube is joined on
2. a box-like quad net (belt, lid, floor with the neck hole) is spread evenly over that surface
3. the net is faired: the free vertices move along their normals until the mean curvature changes as little as possible; the face and the last rows of the neck are fixed, so the face runs on without a seam
4. each ear is a set of closed loops that grows out of a hole in the net"""
import sys, os
D = os.path.dirname(os.path.abspath(__file__)) + '/'; sys.path[:0] = [D, D + '..', D + '../base']
import numpy as np
from scipy import sparse
from scipy.sparse.linalg import splu
from scipy.sparse.csgraph import dijkstra
from scipy.interpolate import CloughTocher2DInterpolator, RectBivariateSpline, CubicSpline, RBFInterpolator
from lib.core import pch, smooth01, normalize, vnormals, catmull_clark, Curve, neighbours, relax_solve
import face as fc, skn, bpy
from mathutils import Vector as Vec; from mathutils.bvhtree import BVHTree
C0 = np.array([0, 1.5, 141.])                                                              # centre of the radial function
def S01(t): t = np.clip(t, 0, 1); return t * t * t * (t * (6 * t - 15) + 10)               # smooth step, second derivative 0 at both ends

# ------------------------------------------------------------------ today's face
_J = fc._js.Q; JAW = np.c_[_J[:, 0], -_J[:, 1] - 7.2, _J[:, 2] + 131.8]                    # its jaw line, chin to ear, world
def jaw_z(y): return np.interp(y, JAW[:, 1], JAW[:, 2])
def chart(d): d = normalize(d); a = np.arccos(np.clip(-d[:, 1], -1, 1)); s = np.hypot(d[:, 0], d[:, 2]) + 1e-12; return np.c_[d[:, 0] / s * a, d[:, 2] / s * a]          # directions around "straight ahead", flat
class Face:
    """distance from C0 to today's blank head: smooth, but never more than TOL away from its facets"""
    TOL = .012
    def __init__(s):
        from blank import blank_head, blank_cage
        s.V, s.T = blank_head(); V = s.V; Vh, F, U = blank_cage(); Vc, F, mir = fc.full(Vh, F); f = np.zeros(len(Vc)); f[:len(U)] = ~np.isnan(U[:, 0]); f[mir] = np.maximum(f[mir], f[:len(U)]); M, F2, _ = catmull_clark(F, len(Vc)); s.f = (M @ f)[np.unique(np.concatenate([np.array(q) for q in F2]))]
        d = V - C0; r = np.linalg.norm(d, axis=1); g = (vnormals(V, s.T) * d).sum(1) / r
        s.m = (g > .2) & (V[:, 1] < 9) & ((s.f > .35) | (V[:, 2] > 137)) & ~((V[:, 2] < jaw_z(V[:, 1]) - 1.3) & (V[:, 1] > -5.)) & ~((V[:, 1] > -1.6) & (V[:, 2] < 133.) & (np.abs(V[:, 0]) < 2.8)); s.I = CloughTocher2DInterpolator(chart(d[s.m]), r[s.m])
        s.B = BVHTree.FromPolygons((V - C0).tolist(), np.asarray(s.T)[:, :3].tolist(), all_triangles=True)
    def R(s, d):
        r = s.I(chart(d)); i = np.nonzero(~np.isnan(r))[0]; q = np.array([(lambda h: h if h is not None else np.nan)(s.B.ray_cast((0., 0., 0.), u)[3]) for u in normalize(d[i]).tolist()]); e = r[i] - q; ok = np.abs(e) < .3; r[i[ok]] = q[ok] + s.TOL * np.tanh(e[ok] / s.TOL); return r
EAR_Y = -.28                                                                               # the face is kept in front of this line (the ear begins at y = 1.1)
def hairline(x): return 142. + 5. * np.maximum(1 - (np.minimum(np.abs(x), 7.79) / 7.8) ** 2.6, 0) ** (1 / 2.2)          # 147 in the middle, 144.6 at x = 7, runs down to the top of the ear
def inside(P): return EAR_Y - P[:, 1], hairline(P[:, 0]) - P[:, 2], np.where(P[:, 1] < -5.1, 3., P[:, 2] - jaw_z(P[:, 1]))          # cm inside each border of the kept area

# ------------------------------------------------------------------ the new skull: profile lines
# middle line (y, z) from the hairline over the crown, the back of the head and the nape to the throat, before the neck is joined on
SAG = np.array([(-7.02, 147), (-6.50, 148), (-5.80, 149), (-4.90, 150), (-3.70, 151), (-2.28, 151.8), (-.42, 152.46), (1.3, 152.72), (3.0, 152.76), (4.8, 152.63), (6.65, 152.16), (8.32, 151.32), (9.68, 150.2), (10.7, 148.9), (11.45, 147.5), (11.95, 145.9), (12.13, 144.3),
                (12.05, 142.8), (11.87, 141.4), (11.47, 140.1), (10.92, 139.0), (10.2, 137.9), (9.38, 137.0), (8.32, 136.1), (7.05, 135.2), (5.7, 134.4), (4.0, 133.75), (2.0, 133.18), (0., 132.75), (-1., 132.54), (-2., 132.35), (-3, 132.17), (-4, 131.99)])
_i = SAG[:, 1].argmax(); _b = [i for i in range(len(SAG)) if SAG[i, 0] > 5.6 and i > _i]; f_back = pch(SAG[_b[::-1], 1], SAG[_b[::-1], 0])
f_w = pch([134.2, 135, 136, 137, 138, 139, 140, 141, 142, 143, 144, 145, 146, 147, 148, 149, 150, 151, 151.8, 152.3], [4.6, 5.40, 6.0, 6.42, 6.80, 7.14, 7.44, 7.72, 7.97, 8.18, 8.31, 8.36, 8.28, 8.07, 7.72, 7.20, 6.47, 5.42, 4.18, 2.85])          # half width
f_yw = pch([134.2, 136, 138, 140, 142, 144, 146, 149, 152.3], [.2, .7, 2.2, 3.6, 4.1, 4.0, 3.7, 3.3, 3.0])                                       # where that width lies
f_n = pch([134, 135, 136, 137, 138, 140, 143, 147, 150, 152.3], [1.6, 1.62, 1.75, 1.9, 2.02, 2.1, 2.15, 2.15, 2.1, 2.05])                        # how full the rounding from the side to the back is (2 = ellipse)
def under(x, y):
    """underside of the jaw: a soft plane between the jaw line and a slowly rising middle line"""
    zm = np.interp(y, *np.array([(-5.2, 131.62), (-4.5, 131.89), (-4, 131.99), (-3, 132.17), (-2, 132.35), (-1, 132.54), (0, 132.75), (2, 133.15), (4, 133.7), (6, 134.4)]).T); q = np.maximum(y - .74, 0); xj = np.interp(y, JAW[:, 1], JAW[:, 0]) - .10 * q ** 1.5; ze = jaw_z(y) + .25 * q; return zm + (ze - zm) * np.clip(np.abs(x) / xj, 0, 1.2) ** 1.8
def targets(face):
    D, W = [], []; add = lambda P, w: (D.append(np.asarray(P, float)), W.append(np.full(len(P), float(w)))); add(Curve(np.c_[np.zeros(len(SAG)), SAG], n=1200)(np.linspace(0, 1, 150)), 3.)
    for z in np.arange(135., 151.6, .5): t = np.linspace(0, np.pi / 2, 26); w, yw, n = f_w(z), f_yw(z), f_n(z); add(np.c_[w * np.cos(t) ** (2 / n), yw + (f_back(z) - yw) * np.sin(t) ** (2 / n), np.full(26, z)], 1.)
    P = face.V[face.m]; a = inside(P); add(P[(P[:, 0] > -1e-6) & (a[2] > .15) & (a[0] > 0) & (a[1] > 0)], 1.2)
    y, x = np.meshgrid(np.arange(-4.4, 3.1, .45), np.linspace(0, .9, 8), indexing='ij'); X = x * np.interp(y, JAW[:, 1], JAW[:, 0]); add(np.c_[X.ravel(), y.ravel(), under(X, y).ravel()], .6); return np.concatenate(D), np.concatenate(W)

# ------------------------------------------------------------------ one function for the whole surface
def legendre(x, L):
    """normalised associated Legendre functions, dict (l, m) -> values"""
    s = np.sqrt(np.maximum(1 - x * x, 0)); P = {(0, 0): np.full(len(x), np.sqrt(1 / (4 * np.pi)))}
    for m in range(1, L + 1): P[m, m] = -np.sqrt((2 * m + 1) / (2 * m)) * s * P[m - 1, m - 1]
    for m in range(L): P[m + 1, m] = np.sqrt(2 * m + 3) * x * P[m, m]
    for m in range(L + 1):
        for l in range(m + 2, L + 1): P[l, m] = np.sqrt((4 * l * l - 1) / (l * l - m * m)) * (x * P[l - 1, m] - np.sqrt(((l - 1) ** 2 - m * m) / (4 * (l - 1) ** 2 - 1)) * P[l - 2, m])
    return P
RP, RD = skn.ring(22); _q = RP[:, :2] - (0, 3.45); _al = np.arctan2(_q[:, 0], -_q[:, 1]); _al[0], _al[-1] = 0, np.pi; _r0 = np.hypot(_q[:, 0], _q[:, 1]); f_ring = CubicSpline(np.r_[-_al[:0:-1], _al], np.r_[_r0[:0:-1], _r0], bc_type='periodic')
def neck(p):
    """distance to the tube that runs through the ring along its directions, height above the ring, angle around the neck (0 = front)"""
    t = p[:, 2] - 130.75
    for _ in range(4): Y = (p[:, 1] - 3.45 + .24 * t) / (1 - .0179 * t); t = np.clip(p[:, 2] - 130.75 - .8 * np.clip(Y, -4, 4) / 3.35, -1.5, 8)
    X = p[:, 0] / (1 - .0533 * t); Y = (p[:, 1] - 3.45 + .24 * t) / (1 - .0179 * t); a = np.arctan2(X, -Y); return np.maximum((np.hypot(X, Y) - f_ring(a)) * (1 - .035 * t), p[:, 2] - 138.), t, np.abs(a)
def smin(a, b, k): h = np.maximum(k - np.abs(a - b), 0) / k; return np.minimum(a, b) - h ** 3 * k / 6
class Shape:
    L, REG = 22, 2e-9
    SOFT = ([0, 50, 100, 150, 180], [1.6, 1.8, 2.6, 5.5, 5.5])                              # softness of the join with the neck: under the chin, side, nape
    def __init__(s, face, band=(1.6, 1.6, .7)):
        P, w = targets(face); d = P - C0; r = np.linalg.norm(d, axis=1); n = normalize(d); L = s.L; le = legendre(n[:, 2], L); ph = np.arctan2(n[:, 0], -n[:, 1]); key = [(l, m) for l in range(L + 1) for m in range(l + 1)]
        B = np.stack([le[k] * np.cos(k[1] * ph) for k in key], 1); l = np.array([k[0] for k in key]); a = np.linalg.solve(B.T @ (B * w[:, None]) + np.diag(s.REG * len(P) * (l * (l + 1.)) ** 3 * np.where([k[1] for k in key], .5, 1.)), B.T @ (w * r))
        th = np.linspace(0, np.pi, 541); ph = np.linspace(-np.pi - .1, np.pi + .1, 1101); le = legendre(np.cos(th), L); R = np.zeros((541, 1101))
        for m in range(L + 1): R += np.outer(sum(a[i] * le[k] for i, k in enumerate(key) if k[1] == m), np.cos(m * ph))
        T, H = np.meshgrid(th, ph, indexing='ij'); d = np.stack([np.sin(T) * np.sin(H), -np.sin(T) * np.cos(H), np.cos(T)], -1); f = d[..., 1] < .25; q = d[f]; o = face.R(q); P = C0 + q * np.nan_to_num(o, nan=1.)[:, None]; k = np.ones(len(q))
        for i, b in zip(inside(P), band): k = k * S01(1 + i / b)
        k[np.isnan(o)] = 0; R[f] += k * (np.nan_to_num(o) - R[f]) * (k > 0); K = np.zeros_like(R); K[f] = k; s.I = RectBivariateSpline(th, ph, R, s=0); s.K = RectBivariateSpline(th, ph, K, kx=1, ky=1, s=0)
    def polar(s, p): d = p - C0; r = np.linalg.norm(d, axis=1); return r, np.arccos(np.clip(d[:, 2] / r, -1, 1)), np.arctan2(d[:, 0], -d[:, 1])
    def skull(s, p): r, a, b = s.polar(p); return r - s.I.ev(a, b)
    def kept(s, p): r, a, b = s.polar(p); return s.K.ev(a, b)
    def __call__(s, p): n, t, a = neck(p); return smin(s.skull(p), n, np.interp(np.degrees(a), *s.SOFT) * (.08 + .92 * S01((t + .1) / 2.6)))
    def project(s, p, it=3, mx=.6, e=1e-3):
        for _ in range(it): f = s(p); g = np.stack([(s(p + e * u) - f) / e for u in np.eye(3)], 1); p = p - g * np.clip(f / np.maximum((g * g).sum(1), .05), -mx, mx)[:, None]
        return p

# ------------------------------------------------------------------ the net
class Net:
    """half net: belt of 2a+b columns and C rows, lid and floor of a x b cells, a hole of 2p+q cells for the neck with T rows of tube, and (ear > 0) a hole of m x r cells from which `ear` loops grow; mirrored to the full net"""
    def __init__(t, ear, a=15, b=36, C=39, p=5, q=11, f=13, T=4, m=11, r=14, e0=9, r0=5):
        t.a, t.b, t.T = a, b, T; ids = t.ids = {}; F = []; v = lambda *k: ids.setdefault(k, len(ids)); N = t.N = 2 * a + b; i0, i1, j0, j1 = a + e0, a + e0 + m, r0, r0 + r; B = lambda i, j: v('B', i, j)
        top = lambda i, k: B(i, C) if k == 0 else B(a + k, C) if i == a else B(N - i, C) if k == b else v('T', i, k)
        bot = lambda i, k: B(i, 0) if k == 0 else B(a + k, 0) if i == a else B(N - i, 0) if k == b else v('D', i, k)
        F += [(B(i, j), B(i + 1, j), B(i + 1, j + 1), B(i, j + 1)) for i in range(N) for j in range(C) if not (ear and i0 <= i < i1 and j0 <= j < j1)]
        for i in range(a):
            for k in range(b):
                F.append((top(i, k), top(i + 1, k), top(i + 1, k + 1), top(i, k + 1)))
                if not (i < p and f <= k < f + q): F.append((bot(i, k), bot(i, k + 1), bot(i + 1, k + 1), bot(i + 1, k)))
        t.tube = [[bot(i, f) for i in range(p + 1)] + [bot(p, f + k) for k in range(1, q + 1)] + [bot(i, f + q) for i in range(p - 1, -1, -1)]]
        for s in range(1, T + 1): L, M = t.tube[-1], [v('N', s, k) for k in range(2 * p + q + 1)]; F += [(L[k], M[k], M[k + 1], L[k + 1]) for k in range(len(L) - 1)]; t.tube.append(M)
        t.ear, t.cap = [], []
        if ear:
            per = [(i, j0) for i in range(i0, i1)] + [(i1, j) for j in range(j0, j1)] + [(i, j1) for i in range(i1, i0, -1)] + [(i0, j) for j in range(j1, j0, -1)]; n = len(per); t.ear = [[B(*x) for x in per]]
            for s in range(1, ear + 1): L, M = t.ear[-1], [v('E', s, k) for k in range(n)]; F += [(L[k], L[(k + 1) % n], M[(k + 1) % n], M[k]) for k in range(n)]; t.ear.append(M)
            edge = dict(zip(per, t.ear[-1])); c = lambda i, j: edge[i, j] if (i, j) in edge else v('C', i, j); F += [(c(i, j), c(i + 1, j), c(i + 1, j + 1), c(i, j + 1)) for i in range(i0, i1) for j in range(j0, j1)]; t.cap = [ids[k] for k in ids if k[0] == 'C']
        t.low, t.high = [B(i, 0) for i in range(N + 1)], [B(i, C) for i in range(N + 1)]; t.n = n = len(ids); t.F = np.array(F)
        t.mid = np.unique([B(0, j) for j in range(C + 1)] + [B(N, j) for j in range(C + 1)] + [top(0, k) for k in range(1, b)] + [bot(0, k) for k in range(1, b) if not f < k < f + q] + [l[i] for l in t.tube for i in (0, -1)])
        on = np.zeros(n, bool); on[t.mid] = True; mir = np.arange(n); mir[~on] = n + np.arange((~on).sum()); t.nf = n + int((~on).sum()); t.mir = np.arange(t.nf); t.mir[:n] = mir; t.mir[mir] = np.arange(n); t.FF = np.concatenate([t.F, mir[t.F][:, ::-1]])
        F = t.FF; e = np.concatenate([np.c_[F[:, i], F[:, (i + 1) % 4]] for i in range(4)]); t.E = np.unique(np.sort(e, 1), axis=0)
    def both(t, i): i = np.asarray(i, int).ravel(); return np.r_[i, t.mir[i]]
    def full(t, Vh): V = np.zeros((t.nf, 3)); V[t.mir[:t.n]] = Vh * (-1, 1, 1); V[:t.n] = Vh; V[t.mid, 0] = 0; return V
    def sym(t, V): return t.full((V[:t.n] + V[t.mir[:t.n]] * (-1, 1, 1)) / 2)
    def mean(t, rho=None):
        """matrix: mean of the neighbours, long edges allowed where rho is small"""
        E = t.E; w = np.ones(len(E)) if rho is None else rho[E].sum(1) / 2; A = sparse.csr_matrix((np.r_[w, w], (np.r_[E[:, 0], E[:, 1]], np.r_[E[:, 1], E[:, 0]])), shape=(t.nf,) * 2); return sparse.diags(1 / np.asarray(A.sum(1)).ravel()) @ A
    def dist(t, V, src):
        F = t.FF; e = np.concatenate([np.c_[F[:, i], F[:, j]] for i, j in ((0, 1), (1, 2), (2, 3), (3, 0), (0, 2), (1, 3))]); G = sparse.coo_matrix((np.linalg.norm(V[e[:, 0]] - V[e[:, 1]], axis=1), (e[:, 0], e[:, 1])), shape=(t.nf,) * 2).tocsr(); d = dijkstra(G, directed=False, indices=np.asarray(src), min_only=True); return (d + d[t.mir]) / 2
def density(P):
    """how much finer than elsewhere the net should be: the chin is small and round, the muzzle and the middle of the face are narrow"""
    g = lambda c, r: np.exp(-((P - c) ** 2 / (2 * np.array(r) ** 2)).sum(1)); return 1 + 5. * g((0, -5.8, 131.9), (1.5, 1.1, .9)) + 2. * g((0, -7.4, 135.2), (1.8, 1.7, 1.4)) + .5 * g((0, -7.2, 139.5), (1.4, 1.6, 4.)) - .25 * S01((P[:, 1] - 2) / 4)
CHIN = np.array([(0, -6.003, 131.775), (.3, -5.944, 131.808), (.584, -5.842, 131.877), (.863, -5.683, 131.947), (1.116, -5.493, 132.022), (1.342, -5.304, 132.105), (1.556, -5.112, 132.194), (1.763, -4.904, 132.287), (1.963, -4.686, 132.384), (2.155, -4.463, 132.484), (2.34, -4.237, 132.586), (2.522, -4.01, 132.688)])          # today's sharpest line under the chin: one row of the net runs along it
def spread(t, H, it=240):
    """lays the net evenly on the surface"""
    a, b, N = t.a, t.b, t.N; pins = {}; k = a + 6
    for i, x in enumerate(Curve(JAW, kind='lin', n=3000)(np.linspace(0, 1, k + 1))): pins[t.low[i]] = x
    for i, x in enumerate(Curve(np.array([JAW[-1], (5.75, 2.6, 135.95), (5.2, 4.9, 136.5), (4.1, 7.2, 136.9), (2.3, 9.1, 137.1), (0, 9.8, 137.1)]), n=2000)(np.linspace(0, 1, N - k + 1))): pins[t.low[k + i]] = x
    for i, x in enumerate(Curve(np.array([(0, -7.02, 147.), (2.2, -6.5, 147.3), (4.3, -4.9, 147.8), (6.1, -2., 148.5), (6.9, 1.5, 149.), (6.7, 5.0, 149.), (5.4, 8.2, 149.), (3.0, 10.1, 149.), (0, 10.8, 149.)]), n=2000)(np.linspace(0, 1, N + 1))): pins[t.high[i]] = x
    for s, l in enumerate(t.tube): pins.update({v: RP[j] - RD[j] * (t.T - s) * .47 for j, v in enumerate(l)})
    V = relax_solve(t.n, neighbours([tuple(f) for f in t.F], t.n), pins); up = np.ones(t.n, bool); up[np.concatenate(t.tube)] = False; V[up] = H.project(C0 + normalize(V[up] - C0) * 9., 6, 3.); V = t.full(V)
    hard = np.concatenate(t.tube[-2:]); hv = np.array([pins[v] for v in hard]); fr = np.ones(t.n, bool); fr[hard] = False; ff = np.r_[fr, np.ones(t.nf - t.n, bool)]; ff[t.mir[hard]] = False
    for j in range(it):
        if j % 20 == 0: A = t.mean(density(V))
        V = V + .7 * (A @ V - V) * ff[:, None]; Vh = V[:t.n]; Vh[t.mid, 0] = 0
        if j == it - 90: k = min(range(10), key=lambda r: np.linalg.norm(Vh[t.ids['B', 0, r]] - CHIN[0])); row = [t.ids['B', i, k] for i in range(11)]; line = Curve(CHIN, kind='lin', n=1500)(np.linspace(0, 1, 800))
        if j >= it - 90: q = Vh[row]; c = line[((q[:, None] - line[None]) ** 2).sum(2).argmin(1)]; c[0] = CHIN[0]; Vh[row] = q + S01((2.9 - q[:, 0]) / 2.4)[:, None] ** 2 * (c - q)
        Vh[fr] = H.project(Vh[fr], 1 if j < it - 1 else 4); Vh[hard] = hv; V = t.full(Vh)
    return V

# ------------------------------------------------------------------ fairing
def cut4(F): a, b, c, d = F.T; return np.r_[np.c_[a, b, c], np.c_[a, c, d], np.c_[a, b, d], np.c_[b, c, d]]          # every quad cut both ways, half weight each
def curvature(V, F):
    """normals, cotangent matrix, areas, k1 + k2 (positive on a ball), k1 * k2"""
    T = cut4(F); n = len(V); N = vnormals(V, None, T); I, J, W = [], [], []; ar = np.zeros(n); an = np.zeros(n)
    for k in range(3): i, j, l = T[:, k], T[:, (k + 1) % 3], T[:, (k + 2) % 3]; u, v = V[i] - V[l], V[j] - V[l]; cr = np.linalg.norm(np.cross(u, v), axis=1) + 1e-12; dt = (u * v).sum(1); c = np.clip(dt / cr, -20, 20) * .25; I += [i, j]; J += [j, i]; W += [c, c]; np.add.at(ar, l, cr / 12); np.add.at(an, l, .5 * np.arctan2(cr, dt))
    L = sparse.coo_matrix((np.concatenate(W), (np.concatenate(I), np.concatenate(J))), shape=(n, n)).tocsr(); L = L - sparse.diags(np.asarray(L.sum(1)).ravel()); return N, L, ar, -((L @ V) * N).sum(1) / ar, (2 * np.pi - an) / ar
def fair(t, V, fixed, reach, it=4, log=False):
    """moves the free vertices along their normals until the mean curvature varies as little as possible; `reach` (cm) is the size of the irregularities that are ironed out, everything larger stays with the design"""
    Tg = V.copy(); F = t.FF; n = t.nf; fr = np.nonzero(~fixed)[0]; P = sparse.csr_matrix((np.ones(len(fr)), (fr, np.arange(len(fr)))), shape=(n, len(fr))); ok = np.ones(n); ok[t.both(t.tube[-1])] = 0; w = reach ** -6. + 1e-5
    for k in range(it):
        N, L, m, H, K = curvature(V, F); B = -(sparse.diags(1 / m) @ L + sparse.diags(np.clip(H * H - 2 * K, 0, 8.))) @ P; Q = sparse.diags(ok) @ (L - sparse.diags(L.diagonal())) @ sparse.diags(ok); Q.data = np.maximum(Q.data, 1e-3); S = sparse.diags(np.asarray(Q.sum(1)).ravel()) - Q
        h = splu((B.T @ S @ B + P.T @ sparse.diags(m * w) @ P).tocsc()).solve(-B.T @ (S @ H) + P.T @ (m * w * ((Tg - V) * N).sum(1))); d = np.zeros(n); d[fr] = np.clip(h, -.4, .4); V = t.sym(V + N * d[:, None])
        if log: print('   fair %d: largest move %.3f cm, variation of curvature %.1f' % (k, np.abs(h).max(), H @ (S @ H)))
    return V

# ------------------------------------------------------------------ the ear
# side view (y, z), from the lower front corner over the lobe, the back and the top to the front: outline, line of attachment on the skull, edge of the hollow
EO = np.array([(1.50, 137.70), (1.76, 137.06), (2.36, 136.80), (3.04, 137.12), (3.52, 137.98), (4.36, 139.10), (4.93, 140.21), (4.92, 141.33), (4.34, 142.13), (3.48, 142.40), (2.55, 142.10), (1.90, 141.40), (1.60, 140.42), (1.47, 139.36), (1.44, 138.48)])
EB = np.array([(1.23, 137.61), (1.72, 137.09), (2.30, 137.18), (2.68, 137.56), (2.98, 138.34), (3.34, 139.28), (3.57, 140.16), (3.71, 140.90), (3.71, 141.47), (3.34, 141.88), (2.64, 141.94), (1.88, 141.42), (1.40, 140.46), (1.17, 139.38), (1.14, 138.49)])          # square to the outline everywhere: outside it at the cheek, inside it where the ear stands free
EH = np.array([(2.32, 138.50), (2.46, 138.34), (2.66, 138.28), (2.92, 138.36), (3.32, 138.68), (3.84, 139.37), (4.30, 140.24), (4.27, 141.03), (3.86, 141.55), (3.31, 141.72), (2.77, 141.50), (2.40, 141.00), (2.23, 140.33), (2.15, 139.52), (2.19, 138.90)])
RIM = np.array([.35, .80, 1., 1., 1., 1., 1., 1., 1., 1., .90, .52, .12, 0., .05])          # height of the rim: none where the cheek runs into the hollow
EC = np.array([3.22, 140.08]); LEAN = 22.5; EAR_LOOPS = 15                                 # middle of the hollow; angle between ear and head
def build_ear(t, Vh, side):
    """fills the loops of the left ear; side(yz) = x of the skull there"""
    u = np.linspace(0, 1, len(EO) + 1); per = lambda P: CubicSpline(u, np.r_[P, P[:1]], bc_type='periodic'); n = len(t.ear[0]); c = per(EO); f = np.linspace(-.5, 1.5, 6001); d1, d2 = c(f, 1), c(f, 2); sp = np.hypot(*d1.T); L = sp + .45 * np.abs(d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0]) / sp ** 2; L = np.r_[0, np.cumsum((L[1:] + L[:-1]) / 2)]; L = (L - L[1500]) / (L[4500] - L[1500])          # columns closer together where the outline is tightly curved
    m = EB.mean(0); an = lambda p: np.unwrap(np.arctan2(p[:, 1] - m[1], p[:, 0] - m[0])); w, e = an(per(EB)(f)), an(Vh[t.ear[0]][:, 1:]); e += 2 * np.pi * np.round((w[1500:4500].mean() - e.mean()) / (2 * np.pi)); g = np.interp(np.interp(e, w, f), f, L) - np.arange(n) / n          # and pointing straight at the hole in the net
    for _ in range(6): g = .5 * g + .25 * (np.roll(g, 1) + np.roll(g, -1))
    g = np.interp(np.arange(n) / n + g.mean() + .6 * (g - g.mean()), L, f); O, B, H = per(EO)(g), per(EB)(g), per(EH)(g)
    lift = lambda p: .06 + np.tan(np.radians(LEAN)) * .35 * np.log1p(np.exp((p[:, 0] - 1.95 - .10 * (p[:, 1] - 139.5)) / .35)) * (1 - .24 * S01((p[:, 1] - 140.2) / 2.2)); rim = per(RIM)(g); lo = lift(O) * (.25 + .75 * rim); bowl = lambda r: .02 - .45 * (1 - np.clip(r, 0, 1) ** 2.4)
    put = lambda s, p, l: Vh.__setitem__(t.ear[s], np.c_[side(p) + l, p]); h = Vh[t.ear[0]][:, 1:] - B; q = np.hypot(*h.T)[:, None]; e = h / q; put(1, B + .6 * h, 0.); put(2, B + e * np.minimum(.40, .4 * q), 0.); put(3, B + e * np.minimum(.17, .2 * q), 0.)          # on the skull
    for s, f, k in ((4, 0., 0.), (5, .30, .26), (6, .64, .56), (7, .89, .81)): put(s, B + f * (O - B), k * lo)          # back of the ear
    put(8, O, lo); put(9, O + .07 * (H - O), lo + .13 * rim)            # edge
    for s, f, k in ((10, .28, .19), (11, .62, .14)): p = O + f * (H - O); put(s, p, lift(p) + k * rim)          # rim
    for s, r in ((12, 1.), (13, .88), (14, .74), (15, .60)): p = EC + (H - EC) * r; put(s, p, lift(p) + bowl(r))          # hollow
    Q = np.stack([Vh[t.ear[s]] for s in range(3, 9)]); a = np.r_[np.zeros((1, n)), np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=2), 0)]; b = a + .4 * S01((1.3 - a[-1]) / 1.) * (a[-1] * np.linspace(0, 1, 6)[:, None] - a)          # where the step to the cheek is low its loops share the way evenly
    for k in range(n): q = np.stack([np.interp(b[:, k], a[:, k], Q[:, k, i]) for i in range(3)], 1); [Vh.__setitem__(t.ear[3 + s][k], q[s]) for s in range(1, 5)]
    nb = neighbours([tuple(f) for f in t.F], t.n); sub = [set()] * t.n
    for v in t.cap: sub[v] = nb[v]
    p = relax_solve(t.n, sub, {v: Vh[v][1:] for v in t.ear[-1]})[t.cap]; a = np.arctan2(*(H - EC).T); o = np.argsort(a); r = np.interp(np.arctan2(*(p - EC).T), a[o], np.hypot(*(H - EC).T)[o], period=2 * np.pi); Vh[t.cap] = np.c_[side(p) + lift(p) + bowl(np.hypot(*(p - EC).T) / r), p]
    return Vh

# ------------------------------------------------------------------
def level(t, V, face, keep, tol=.015, it=80):
    """kept face: today's surface has flat facets, coarse ones at the chin. The kept part is faired once more, gently, but its faces (corners, edges, diagonals) may never be further than `tol` from today's surface"""
    F = t.FF; T = cut4(F); A = t.mean(); q = F[keep[F].all(1)]; e = np.unique(np.sort(np.concatenate([q[:, [i, j]] for i, j in ((0, 1), (1, 2), (2, 3), (3, 0), (0, 2), (1, 3))]), 1), axis=0); v = np.unique(q)
    near = lambda P: np.array([(lambda h: (h[0] - q).dot(h[1]))(face.B.find_nearest(q)) for q in map(Vec, (P - C0).tolist())])          # + = today's surface lies outside
    w = np.exp(-(((V - (0, -5.5, 131.8)) / (2.6, 1.6, 1.1)) ** 2).sum(1)); w = np.maximum(S01((w - .02) / .4), .3 * keep)
    for j in range(it + 25):
        N = vnormals(V, None, T); L = A @ V - V; V = t.sym(V - N * ((.45 if j < it else .05) * w * ((A @ L - L) * N).sum(1))[:, None]); lo, hi = np.zeros(len(V)), np.zeros(len(V)); lo[v] = hi[v] = near(V[v]); b = near((V[e[:, 0]] + V[e[:, 1]]) / 2)
        for k in (0, 1): np.minimum.at(lo, e[:, k], b); np.maximum.at(hi, e[:, k], b)
        V = t.sym(V + N * (.7 * (np.maximum(hi - tol, 0) + np.minimum(lo + tol, 0)))[:, None])
    k = np.nonzero(keep)[0]; keep = keep.copy(); keep[k[np.abs(near(V[k])) > .02]] = False; return V, keep & keep[t.mir]
def skull(log=False):
    face = Face(); H = Shape(face); t = Net(0); V = spread(t, H); k = H.kept(V); keep = (k > .9999) & (np.abs(H(V) - H.skull(V)) < 1e-6) & (V[:, 2] > 131.4); fixed = keep.copy(); fixed[t.both(t.tube[-2:])] = True
    d = t.dist(V, np.nonzero(keep)[0]); up = S01((V[:, 2] - 134.3) / 2.5); reach = (.55 + .5 * S01((V[:, 1] + 5) / 6.) + .3 * S01((V[:, 1] - 3) / 3.)) * (1 - up) + (2.6 - 1.3 * S01((d - 1.2) / 3.)) * up; return (t, *level(t, fair(t, V, fixed, reach, log=log), face, keep))
def build(log=False, _skull=None):
    t0, S, keep0 = _skull or skull(log); t = Net(EAR_LOOPS); Vh = np.zeros((t.n, 3)); keep = np.zeros(t.nf, bool)
    for k, i in t.ids.items():
        if k in t0.ids: Vh[i] = S[t0.ids[k]]; keep[t.both(i)] = keep0[t0.ids[k]]
    P = S[:t0.n]; P = P[(P[:, 0] > 4.3) & (P[:, 1] > -3.) & (P[:, 1] < 9) & (P[:, 2] > 135.) & (P[:, 2] < 147.)]; side = RBFInterpolator(P[:, 1:], P[:, 0], kernel='cubic', neighbors=60); V = t.full(build_ear(t, Vh, side))
    q = V[:, 1:]; w = S01((q[:, 0] + .4) / 1.2) * S01((7. - q[:, 0]) / 2.) * S01((q[:, 1] - 135.6) / 1.2) * S01((145.6 - q[:, 1]) / 2.) * (V[:, 0] > 4.8) * ~keep; w[np.concatenate(t.ear[2:])] = 0; w[t.cap] = 0; w[t.n:] = 0; A = t.mean(); q = q.copy()          # the net around the ear is evened out in side view, on the same surface
    for _ in range(80): q += .5 * w[:, None] * (A @ q - q)
    i = np.nonzero(w > 0)[0]; V[i] = np.c_[side(q[i]), q[i]]; V = t.full(V[:t.n])
    ear = np.zeros(t.nf, bool); ear[t.both(np.r_[np.concatenate(t.ear[4:]), t.cap])] = True
    for _ in range(3):                                                                     # soft crease where the ear leaves the head
        for s, k in ((4, .45), (5, .25)): a, b, c = (t.both(t.ear[s + i]) for i in (-1, 0, 1)); V[b] += k * ((V[a] + V[c]) / 2 - V[b])
    w = ear.astype(float); w[t.both(t.ear[4])] = 0
    for l in (.5, -.52) * 6: V = V + (A @ V - V) * (l * w)[:, None]
    V = t.sym(V); ring = np.r_[t.tube[-1], t.mir[t.tube[-1][-2:0:-1]]].astype(np.int32); h = .5 + .5 * smooth01(t.dist(V, ring), 0, 3.5); h[ring] = .5
    return dict(V=V, F=t.FF.astype(np.int32), ring=ring, mir=t.mir.astype(np.int32), keep=keep.astype(np.int8), ear=ear.astype(np.int8), W=np.c_[h, 1 - h])
if __name__ == '__main__':
    import time; t0 = time.time(); d = build(log=True); np.savez(D + 'head_tmp.npz', **d); os.replace(D + 'head_tmp.npz', D + 'head.npz'); V = d['V']          # swapped in one step, nobody reads half a file; print('head.npz', V.shape, d['F'].shape, V.min(0).round(2), V.max(0).round(2), '%.0f s' % (time.time() - t0))
