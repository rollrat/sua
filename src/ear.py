"""The ear, modelled from scratch: rings of vertices from the bottom of the hollow outwards, over the rolled rim and back along the rear side into the skull.
Everything is drawn in the plane of the ear: a runs from the front root to the back, b upwards, c away from the head (cm)."""
import numpy as np
from lib.core import *
OFF, LEAN, OUT = np.radians([27., 11., 6.]); O = np.array([7.30, 8.62, 8.03])          # how far the ear stands off the head, leans back and tilts outwards; middle of the front root, head-local
_a = np.array([np.sin(OFF), np.cos(OFF), 0.]); _b = np.array([np.sin(OUT), 0., np.cos(OUT)]); _b = normalize(_b - _a * (_a @ _b)); EC = np.cross(_a, _b); EA, EB = np.cos(LEAN) * _a - np.sin(LEAN) * _b, np.cos(LEAN) * _b + np.sin(LEAN) * _a; E = np.stack([EA, EB, EC])
to_ear = lambda P: (np.asarray(P, float) - O) @ E.T
to_head = lambda Q: O + np.asarray(Q, float) @ E
NC = 44                                                    # columns around
EDGE = np.array([[-.72, -.30], [-.70, .45], [-.60, 1.15], [-.28, 1.88], [.26, 2.48], [.98, 2.88], [1.83, 2.92], [2.67, 2.54], [3.26, 1.78], [3.47, .82], [3.31, -.12], [2.88, -1.00], [2.32, -1.77], [1.77, -2.40], [1.26, -2.84], [.75, -2.99], [.28, -2.82], [-.06, -2.40], [-.34, -1.80], [-.58, -1.08]])          # outline; in front it lies under the skin of the cheek
BOWL = np.array([[.51, -.36], [.53, .15], [.68, .58], [1.05, .82], [1.50, .74], [1.82, .36], [1.86, -.18], [1.67, -.76], [1.32, -1.24], [.96, -1.42], [.67, -1.24], [.54, -.82]])          # edge of the hollow
CREST = np.array([[.70, .22], [.39, .60], [.19, 1.05], [.15, 1.57], [.35, 2.10], [.79, 2.54], [1.33, 2.70], [1.87, 2.72], [2.53, 2.39], [3.06, 1.69], [3.26, .80], [3.12, -.08], [2.73, -.91], [2.23, -1.61], [1.75, -2.17]])          # crest of the rolled rim: it rises out of the hollow above the ear hole, runs round the top and dies out above the lobe
FOLD = np.array([[1.50, 1.90], [2.09, 1.55], [2.48, .88], [2.49, .10], [2.22, -.64], [1.80, -1.26], [1.36, -1.78]])          # soft ridge beside the hollow
ROOT = np.array([[.02, 1.62], [.40, 1.92], [.86, 2.00], [1.30, 1.78], [1.60, 1.30], [1.72, .66], [1.68, -.05], [1.45, -.74], [1.10, -1.32], [.70, -1.76], [.28, -2.00], [-.14, -1.98]])          # line in which the rear side meets the skull, from the top round the back to the lobe
def dist(Q, C, closed=False):
    """distance to a smooth curve, position along it (0..1), side (1: on the left of its direction)"""
    from scipy.spatial import cKDTree; c = Curve(np.r_[C, C[:1]] if closed else C, closed=closed, n=1200); d, i = cKDTree(c.Q).query(Q); e = np.roll(c.Q, -1, 0) - np.roll(c.Q, 1, 0); r = Q - c.Q[i]; return d, c.t[i], np.sign(e[i, 0] * r[:, 1] - e[i, 1] * r[:, 0])
def smax(x, y, k): h = np.maximum(k - np.abs(x - y), 0) / k; return np.maximum(x, y) + h * h * k * .25
_S = {}
def skull():
    """height of the head behind the plane of the ear: as the mesh has it, and as a smooth surface; head mesh as a tree of faces, its shading normals"""
    if not _S:
        import model as md, bpy; from scipy.interpolate import LinearNDInterpolator; from mathutils.bvhtree import BVHTree
        V, F, _, N = md.head({}); m = (V[:, 0] > 2) & (V[:, 1] > 3) & (V[:, 1] < 15) & (V[:, 2] > 1) & (V[:, 2] < 15); Q = to_ear(V[m]); k = (Q[:, 0] > -1.) & (Q[:, 0] < 3.2) & (np.abs(Q[:, 1]) < 3.3); mon = lambda q: np.stack([(q[:, 0] / 2 - .6) ** i * (q[:, 1] / 3) ** j for i in range(5) for j in range(5 - i)], 1); w = np.linalg.lstsq(mon(Q[k]), Q[k, 2], rcond=None)[0]; _S.update(raw=LinearNDInterpolator(Q[:, :2], Q[:, 2]), fit=lambda q: mon(q) @ w, tree=BVHTree.FromPolygons(V.tolist(), F), nrm=LinearNDInterpolator(Q[:, :2], N[m]))
    return _S
def onto(P):
    """nearest points on the skin of the head and the normals there"""
    s = skull()['tree']; from mathutils import Vector as Vec; h = [s.find_nearest(Vec(p)) for p in P]; return np.array([q[0] for q in h]), np.array([q[1] for q in h])
def above(P): q, n = onto(P); return np.linalg.norm(P - q, axis=1) * np.sign(((P - q) * n).sum(1))          # height over the skin of the head, < 0 inside (cm)
def relief(Q):
    """height of the front side over the plane of the ear"""
    S = skull(); a, b = Q.T; h = smax(S['fit'](Q), np.zeros(len(a)), .32); d, t, _ = dist(Q, CREST); h += .20 * smooth01(t, .02, .22) * (1 - smooth01(t, .72, .97)) * np.exp(-(d / .19) ** 2.4)
    d, t, _ = dist(Q, FOLD); h += .09 * np.exp(-(d / .30) ** 2) * smooth01(t, 0, .35) * (1 - smooth01(t, .65, 1.)); h += .22 * np.exp(-((a - .22) / .28) ** 2 - ((b + .42) / .52) ** 2); h += .10 * np.exp(-((a - .80) / .55) ** 2 - ((b + 2.25) / .55) ** 2)          # fold, tragus, lobe
    d, _, g = dist(Q, BOWL, True); fl = smax(S['fit'](Q) + .11, np.full(len(a), -.58), .3); k = smooth01(-d * g, -.10, .36 + .30 * smooth01(a, .6, 1.6)); return h + (fl - h) * k
def ear_piece():
    """left ear, head-local: dict V, F, N, uv (cm, for the layout of the texture), raw (what the painter gets: a, b; + 20 on the rear side), chart (0 front, 1 rear), OW (width of the outline)"""
    S = skull(); out = Curve(np.r_[EDGE, EDGE[:1]], closed=True, n=1600); q = np.linspace(0, 1, 1601); e = out(q); f = np.gradient(e, axis=0); g = np.gradient(normalize(f), axis=0); w = np.cumsum(np.sqrt(np.linalg.norm(g, axis=1) / np.linalg.norm(f, axis=1) + .22) * np.where((e[:, 0] < .1) & (e[:, 1] < 1.5) & (e[:, 1] > -2.1), .5, 1.)); s = np.interp(np.arange(NC) / NC, (w - w[0]) / (w[-1] - w[0]), q); P0 = out(s); T = np.array([out(np.mod(q + 2e-3, 1)) - out(np.mod(q - 2e-3, 1)) for q in s]); n = normalize(np.c_[T[:, 1], -T[:, 0]])          # n: inwards
    M = np.array([1.17, -.26]); bowl = Curve(np.r_[BOWL, BOWL[:1]], closed=True, n=1600).Q; ang = lambda Q: np.mod(np.arctan2(Q[:, 1] - M[1], Q[:, 0] - M[0]), 2 * np.pi); ab = ang(bowl); o = np.argsort(ab); K = np.stack([np.interp(ang(P0), ab[o], bowl[o, k], period=2 * np.pi) for k in (0, 1)], 1)          # the columns run from the outline to the edge of the hollow, straight in at first
    D = np.linalg.norm(K - P0, axis=1); b0 = P0[:, 1]; att = (1 - smooth01(b0, 1.15, 2.35)) * smooth01(b0, -2.75, -1.75) * (P0[:, 0] < .6)          # 1 where the ear grows out of the cheek
    def col(d): t = np.clip(d / D, 0, 1)[:, None]; m0, m1 = n * D[:, None], normalize(M - K) * D[:, None] * .8; return P0 * (2 * t ** 3 - 3 * t ** 2 + 1) + m0 * (t ** 3 - 2 * t ** 2 + t) + K * (-2 * t ** 3 + 3 * t ** 2) + m1 * (t ** 3 - t ** 2)
    c0 = .02 * (1 - att) + (S['raw'](P0) - .16) * att; ro = (.19 + .10 * smooth01(-b0, .6, 2.)) * (1 - att) + .50 * att; R = []
    def height(Q, d): x = np.minimum(d / ro, 1); return c0 + (relief(Q) - c0) * (np.sqrt(1 - (1 - x) ** 2) * (1 - att) + smooth01(x) * att)
    even = np.linspace(0, 1, 11)
    for i, d in enumerate((0, .03, .085, .17, .26, .35, .47)): d = d * (1 - att) + even[i] * D * att; Q = col(d); R.append(np.c_[Q, height(Q, d)])
    d6 = d
    for f in (.25, .5, .75, 1.): d = d6 + (D - d6) * f; Q = col(d); R.append(np.c_[Q, height(Q, d)])
    m = np.array([1.05, -.32])
    for f in (.78, .54, .28): Q = m + (K - m) * f; R.append(np.c_[Q, relief(Q)])
    # rear side: round the edge, along the back of the plate, then down into the skull
    j0, j1 = np.nonzero(b0 > 1.7)[0][0], np.nonzero(b0 < -2.4)[0][-1]; q = np.clip((s - s[j0]) / (s[j1] - s[j0]), 0, 1); rt = Curve(ROOT)(q); G = []
    for x, y in ((.03, -.07), (.10, -.15)): G.append(np.c_[col(np.full(NC, x)), c0 + y])
    p0 = np.c_[col(np.full(NC, .22)), c0 - .20]; p3 = np.c_[rt, S['fit'](rt) - .25]; dr = normalize(P0 - rt); p1 = p0 + (p3 - p0) * (.60, .60, 0) - (0, 0, .05); p2 = np.c_[rt + dr * .16, p3[:, 2] * .55 + p0[:, 2] * .45]
    for t in (0, .26, .52, .78, 1.): G.append(p0 * (1 - t) ** 3 + p1 * 3 * t * (1 - t) ** 2 + p2 * 3 * t * t * (1 - t) + p3 * t ** 3)
    ng = len(G); W = np.array(G[::-1] + R); nr = len(W); V = W.reshape(-1, 3); F = grid_faces(nr, NC, closed_c=True); k = (nr - 1) * NC; F += [(k + i, k + i + 1, k + NC - 2 - i, k + NC - 1 - i) for i in range(NC // 2 - 1)]; row = np.array([f[0] // NC for f in F])
    # texture: the front side lies as it is seen; from the crest outwards and on the rear side the columns are unrolled
    L = lambda A: np.r_[np.zeros((1, NC)), np.cumsum(np.linalg.norm(np.diff(A, axis=0), axis=2), 0)]; U0 = W[:, :, :2].copy(); kc = ng + 3; l = L(W[ng - 2:kc + 1][::-1])[::-1]; U0[ng - 2:kc + 1] = W[kc, :, :2] - n * l[..., None]; U1 = np.zeros_like(U0); l = L(W[:ng - 1]); U1[:ng - 1] = rt + dr * l[..., None]
    chart = (row < ng - 2).astype(int); uv = [((U1 if c else U0).reshape(-1, 2)[list(f)] * ((-.92, .92) if c else (1, 1))) for f, c in zip(F, chart)]; raw = [V[list(f), :2] + (20. * c, 0) for f, c in zip(F, chart)]
    X = to_head(V); N = vnormals(X, F)
    if N[NC * (ng + 9) + 14] @ EC < 0: F, uv, raw = [f[::-1] for f in F], [u[::-1] for u in uv], [u[::-1] for u in raw]; N = -N
    # the front grows out of the cheek: there it takes over its shading normals; what lies deep in the skull is left out.  Finer line on the outermost rim: long hair runs close over it
    h = above(X); front = np.repeat(np.arange(nr) >= ng, NC) & (V[:, 0] < .4); w = (1 - smooth01(h, .01, .13)) * front * (1 - smooth01(V[:, 0], -.35, .05)); nh = S['nrm'](V[:, :2]); N = normalize(N * (1 - w)[:, None] + np.nan_to_num(nh) * w[:, None])
    OW = .8 * smooth01(h, .06, .30) * (1 - np.tile(att, nr) * front) * (1 - .3 * smooth01(X[:, 0], 8.75, 9.05)); keep = [i for i, f in enumerate(F) if h[list(f)].max() > -.12 and not (row[i] < ng - 2 and np.tile(att, nr)[list(f)].min() > .5)]; ids = np.unique(np.concatenate([F[i] for i in keep])); q = np.full(len(V), -1); q[ids] = np.arange(len(ids))
    return dict(V=X[ids], F=[tuple(int(q[v]) for v in F[i]) for i in keep], N=N[ids], uv=[uv[i] for i in keep], raw=[raw[i] for i in keep], chart=chart[keep], OW=OW[ids], h=h[ids])
