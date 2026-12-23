"""Uniform, upper half: knit vest with ribbed borders, shirt (collar, front, sleeves), tie.  Every piece is cut on the finished body (body.sdf) in the modelling pose, runs along its lines - level rows around the trunk, rings around the armholes,
rings along the arm - and hangs on it by a cloth simulation.  World cm."""
import paths
import numpy as np
from lib.core import *
import skel as sk, body as bd, limit, armhole as ah

class Part:
    """V, F and per-corner UV in centimetres (packed into the atlas later)."""
    def __init__(s, name, V, F, UV, **k): s.name, s.V, s.F, s.UV = name, np.asarray(V, float), [tuple(int(i) for i in f) for f in F], [np.asarray(u, float) for u in UV]; s.k = k
    def flipped(s): s.F = [f[::-1] for f in s.F]; s.UV = [u[::-1] for u in s.UV]; return s
    def mirrored(s, name=None):
        F = [f[::-1] for f in s.F]; UV = [u[::-1] for u in s.UV]; return Part(name or s.name + 'R', s.V * (-1, 1, 1), F, UV, **s.k)
def loft(name, R, closed=False, vlen=None, ulen=None, outward=None, **k):
    """R: (rows, cols, 3). UV: arc length in both directions."""
    R = np.asarray(R, float); nr, nc = R.shape[:2]; V = R.reshape(-1, 3); F, UV = [], []
    Rc = np.concatenate([R, R[:, :1]], 1) if closed else R; du = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Rc, axis=1), axis=2).mean(0))]; dv = np.r_[0, np.cumsum(np.linalg.norm(np.diff(R, axis=0), axis=2).mean(1))]
    if ulen: du = du / du[-1] * ulen
    if vlen: dv = dv / dv[-1] * vlen
    for j in range(nr - 1):
        for i in range(nc if closed else nc - 1):
            a, b = j * nc + i, j * nc + (i + 1) % nc; F.append((a, b, b + nc, a + nc)); UV.append([(du[i], dv[j]), (du[i + 1], dv[j]), (du[i + 1], dv[j + 1]), (du[i], dv[j + 1])])
    p = Part(name, V, F, UV, **k)
    if outward is not None and orientation(p, outward) < 0: p.flipped()
    return p
def orientation(p, c):
    s = 0.
    for f in p.F:
        a, b, d = p.V[f[0]], p.V[f[1]], p.V[f[2]]; m = p.V[list(f)].mean(0); o = np.asarray(c(m)) if callable(c) else np.asarray(c); s += np.dot(np.cross(b - a, d - a), m - o)
    return s
def join(name, ps, tol=1e-3, **k):
    V = np.concatenate([p.V for p in ps]); F, UV, o = [], [], 0
    for p in ps: F += [tuple(i + o for i in f) for f in p.F]; UV += p.UV; o += len(p.V)
    keep, F2 = weld(V, F, tol); F3, U3 = [], []
    for f, u in zip(F2, UV):
        if len(set(f)) == len(f): F3.append(f); U3.append(u)
        elif len(set(f)) == 3: q = [i for i in range(4) if f[i] != f[i - 1]]; F3.append(tuple(f[i] for i in q)); U3.append(np.asarray(u)[q])
    return Part(name, V[keep], F3, U3, **dict(ps[0].k, **k))

def coons(B, T, L, R):
    """2D transfinite patch from boundary polylines sampled (nc), (nc), (nr), (nr)"""
    nc, nr = len(B), len(L); u = np.linspace(0, 1, nc)[None, :, None]; v = np.linspace(0, 1, nr)[:, None, None]
    return (1 - v) * B[None] + v * T[None] + (1 - u) * L[:, None] + u * R[:, None] - ((1 - u) * (1 - v) * B[0] + u * (1 - v) * B[-1] + (1 - u) * v * T[0] + u * v * T[-1])
def refine(p, sharp=()):
    """one Catmull-Clark step on a Part (borders stay on their curves)."""
    n = len(p.V); sv = [int(np.linalg.norm(p.V - np.asarray(q), axis=1).argmin()) for q in sharp]; M_, F2, par = catmull_clark(p.F, n, sharp_verts=sv); return Part(p.name, M_ @ p.V, F2, subdiv_uv(p.F, p.UV, par), **p.k)
def border(F):
    from collections import Counter
    c = Counter((min(a, b), max(a, b)) for f in F for a, b in zip(f, f[1:] + f[:1])); return np.unique([v for e, k in c.items() if k == 1 for v in e])
def loops(F):
    E = {}
    for f in F:
        for a, b in zip(f, f[1:] + f[:1]): E.setdefault((min(a, b), max(a, b)), []).append((a, b))
    nx = {v[0][0]: v[0][1] for v in E.values() if len(v) == 1}; out = []
    while nx:
        a = next(iter(nx)); l = [a]; b = nx.pop(a)
        while b != a: l.append(b); b = nx.pop(b)
        out.append(np.array(l))
    return out
def strip(name, P, Q, N, prof, mat, closed=False, cap=False, mitre=False, **k):
    """ribbon between edge curves P (outer) and Q (inner) with normals N. prof: [(t across, lift)...]"""
    R = np.stack([P + (Q - P) * t + N * h for t, h in prof], 0); p = loft(name, R, closed=closed, mat=mat, **k); return p

# ------------------------------------------------------------------ the form on which the vest is cut: skin + shirt + knit, and below the arms the loose outline of the drawing
YC = 1.2
_Z = [83.9, 86.5, 89.3, 91.6, 94.5, 98.5, 103., 107., 110.6]
VW = pch(_Z, [14.6, 14.45, 14.15, 14.75, 14.3, 13.6, 12.95, 12.4, 12.05]); VF = pch(_Z, [-9.15, -9.05, -8.75, -9.25, -9.15, -9.1, -9.15, -9.2, -9.2]); VB = pch(_Z, [10.55, 10.45, 9.95, 10.2, 9.65, 8.95, 8.4, 8.25, 8.35])
OFF = .62                                                               # knit over shirt over skin
def outline(z, a, e=2.45):
    """loose outline at height z: distance from the axis (0, YC) in direction a (0 = front, pi/2 = side, pi = back)"""
    s, c = np.sin(a), np.cos(a); D = np.where(c >= 0, YC - VF(z), VB(z) - YC); return (np.abs(s / VW(z)) ** e + np.abs(c / D) ** e) ** (-1 / e)
_F = {}
def form():
    """distance to the form, on a grid: union of the skin (moved out by OFF) and the loose outline, soft where they meet and over hollows, which cloth bridges"""
    from lib.cloth_sim import SDF
    if 'f' not in _F:
        def go():
            from scipy.ndimage import gaussian_filter
            s = bd.sdf(); h = s.h; i0 = np.round((np.array([-19.6, -13., 80.]) - s.lo) / h).astype(int); i1 = np.round((np.array([19.6, 14., 131.]) - s.lo) / h).astype(int); i0, i1 = np.maximum(i0, 0), np.minimum(i1, np.array(s.D.shape) - 1); B = s.D[i0[0]:i1[0] + 1, i0[1]:i1[1] + 1, i0[2]:i1[2] + 1].astype(float); lo = s.lo + h * i0; G = np.stack(np.meshgrid(*[lo[k] + h * np.arange(B.shape[k]) for k in range(3)], indexing='ij'), -1)
            x, y, z = G[..., 0], G[..., 1] - YC, G[..., 2]; a = np.arctan2(np.abs(x), -y); r = np.hypot(x, y); bk = smooth01(y, -.5, 3.); zc = np.minimum(z, 110.6); cap = np.maximum(z - 109.5 - 9. * bk, 0); g = (r - outline(zc, a)) * .93 + .055 * cap ** 2; b = B - OFF; k = .9; m = np.minimum(b, g) - k * .25 * np.maximum(1 - np.abs(b - g) / k, 0) ** 2; near = smooth01(z, 112, 117); sm = gaussian_filter(m, 1.3 / h); q = m * (1 - .75 * near) + .75 * near * np.minimum(m, sm + .12); return lo, h, q          # over the chest and shoulders the cloth cuts across hollows, at the back it hangs straight down from the shoulder blades
        _F['f'] = SDF(*cached('vest_form', go, (inspect_src(outline), OFF, YC, [f(np.array(_Z)).tolist() for f in (VW, VF, VB)], round(float(bd.sdf().D.sum()), 1), 'v3')))
    return _F['f']
def inspect_src(*f): import inspect; return ''.join(inspect.getsource(q) for q in f)
def land(P, off=0., n=10, s=None):
    """slide points along the gradient onto the surface that lies `off` outside the form"""
    s = s or form(); P = np.asarray(P, float).copy()
    for _ in range(n): P = P + s.grad(P, .45) * np.clip(off - s(P), -1.2, 1.2)[:, None] * .85
    return P
def shine(x, z, front=True, off=0., s=None):
    """points of the form seen from the front / the back at (x, z)"""
    s = s or form(); x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float)); x, z = np.atleast_1d(x).ravel(), np.atleast_1d(z).ravel(); y = np.linspace(-12.8, 13.8, 380); y = y if front else y[::-1]; P = np.stack([np.repeat(x[:, None], 380, 1), np.repeat(y[None], len(x), 0), np.repeat(z[:, None], 380, 1)], -1); d = s(P.reshape(-1, 3)).reshape(len(x), 380) - off; k = np.maximum((d < 0).argmax(1), 1); hit = (d < 0).any(1); i = np.arange(len(x)); t = d[i, k - 1] / (d[i, k - 1] - d[i, k] + 1e-12); q = y[k - 1] + (y[k] - y[k - 1]) * np.clip(t, 0, 1); return np.c_[x, np.where(hit, q, np.nan), z]
def ridge(x, off=0., s=None):
    """highest points of the form over the shoulder at the given x"""
    s = s or form(); y = np.linspace(-2, 8, 101); z = np.linspace(131, 118, 261); o = []
    for a in np.atleast_1d(x):
        P = np.stack(np.meshgrid([a], y, z, indexing='ij'), -1).reshape(-1, 3); d = s(P).reshape(101, 261) - off; k = np.where((d < 0).any(1), (d < 0).argmax(1), 260); h = z[k]; j = int(np.argmax(h)); m = h > h[j] - .06; o.append((a, y[m].mean(), h[j]))
    return np.array(o)

# ------------------------------------------------------------------ the pattern of the vest.  Per half: level rows around the trunk up to the underarm, two rings around the armhole that open into the front and the back panel, lines along the V of the neck.
ZU, ZH = 108.2, 89.3                                                   # level of the underarm, seam between body and ribbed hem
NTR, NFC, NUA, NBC, NRG = 12, 6, 4, 7, 2                               # rows of the trunk; columns front middle - front corner - side - back corner - back middle; rings
E_ = (3, 1, 6, 2, 5)                                                    # front panel: five patches around one point with five edges; cells between that point and bottom, armhole, shoulder, V, centre line
NRB = 10
SXN, SXO, SXA = 6.9, 9.75, 12.1                                        # on the shoulder: neckline, outer ring, armhole
VTIP = 115.4
VXZ = np.array([[0, VTIP], [2.05, 119.0], [4.3, 122.7], [5.75, 125.2]])     # V of the neck, front view
EDGE = np.array([[11.85, -.6, 123.6], [11.25, -3.0, 119.6], [10.95, -4.0, 115.2], [11.35, -2.7, 111.9], [11.95, 1.2, 110.5], [11.45, 4.4, 111.7], [11.1, 6.0, 114.9], [11.35, 6.3, 119.4], [11.9, 5.6, 123.2]])          # armhole, from the front of the shoulder down and up again at the back
OUTF = np.array([[8.55, 112.0], [8.5, 116.0], [8.75, 120.0], [9.3, 123.6]]); OUTB = np.array([[8.8, 112.0], [8.7, 116.0], [8.85, 120.0], [9.35, 123.4]])          # outer ring between the corner and the shoulder, front / back view
NBZ = np.array([[5.4, 126.0], [3.2, 125.4], [0., 125.05]])             # neckline at the back, back view
def resample(P, n): P = np.asarray(P, float); return Curve(P, n=1500)(np.linspace(0, 1, n + 1)) if len(P) > 2 else P[0] + np.linspace(0, 1, n + 1)[:, None] * (P[1] - P[0])
def trunk_row(z, fr=(.545, .56)):
    """one level row, half circle front -> back: points at equal steps between the lines that run down from the corners"""
    a = np.linspace(0, np.pi, 721); r = outline(np.full(721, min(z, 110.6)), a); P = np.c_[r * np.sin(a), YC - r * np.cos(a), np.full(721, z)]; P = land_level(P); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; sd = np.interp(np.pi / 2, a, d); L = d[-1] - sd
    t = np.r_[np.linspace(0, fr[0] * sd, NFC + 1)[:-1], np.linspace(fr[0] * sd, sd, NUA + 1)[:-1], np.linspace(sd, sd + (1 - fr[1]) * L, NUA + 1)[:-1], np.linspace(sd + (1 - fr[1]) * L, d[-1], NBC + 1)]; return np.stack([np.interp(t, d, P[:, k]) for k in range(3)], 1)
def land_level(P, n=6):
    s = form(); P = P.copy()
    for _ in range(n): g = s.grad(P, .45) * (1, 1, 0); g = g / np.maximum(np.linalg.norm(g, axis=1, keepdims=True), .3); P = P - g * np.clip(s(P), -1.2, 1.2)[:, None] * .85
    P[[0, -1], 0] = 0; return P
def patch(A, B, C, D):
    """Coons patch.  A bottom, B right, C top, D left; bottom and top run left -> right, the sides upwards; the corners are those of bottom and top"""
    A, B, C, D = (np.array(q, float) for q in (A, B, C, D)); D[0], B[0], D[-1], B[-1] = A[0], A[-1], C[0], C[-1]; return coons(A, C, D, B)
def vest_cage():
    """left half of the vest: V, quads, names of the lines on it"""
    rows = np.stack([trunk_row(z) for z in np.linspace(ZH, ZU, NTR + 1)]); top = rows[-1]; iF, iS, iB = NFC, NFC + NUA, NFC + 2 * NUA; rg = lambda x: ridge([x])[0]; rN, rO, rA = rg(SXN), rg(SXO), rg(SXA)
    of = lambda C, fr: shine(C[:, 0], C[:, 1], fr); RF = resample(np.r_[top[iF][None], of(OUTF, True), rO[None]], E_[0] + E_[2]); RB = resample(np.r_[top[iB][None], of(OUTB, False), rO[None]], NRB)
    Vc = resample(np.r_[of(VXZ, True), rN[None]], E_[2] + E_[4])[::-1]; Nb = resample(np.r_[rN[None], of(NBZ, False)], NBC - (E_[1] + E_[3])); cl = lambda z0, z1, n, fr: land(np.c_[np.zeros(n + 1), np.full(n + 1, -9.3 if fr else 8.6), np.linspace(z0, z1, n + 1)]) * (0, 1, 1); CF_ = cl(VTIP, ZU, E_[3] + E_[0], True); CF_[0], CF_[-1] = Vc[-1], top[0]; seam = np.array([rg(x) for x in np.linspace(SXO, SXN, E_[1] + E_[3] + 1)])
    # armhole: starts at the shoulder, runs down the front and up the back; every ring point of the outer line has its partner on the edge
    nF, nB = E_[0] + E_[2], NRB; ec = Curve(np.r_[rA[None], EDGE, rA[None]], n=2400); outer = np.r_[RF[::-1], top[iF + 1:iB], RB][:-1]; no = len(outer); d = np.linalg.norm(np.diff(np.r_[outer, outer[:1]], axis=0), axis=1); so = np.r_[0, np.cumsum(d)] / d.sum()
    ang = lambda P, c: np.unwrap(np.arctan2(P[:, 2] - c[2], P[:, 1] - c[1])); c0 = np.array([0, 1.7, 117.6]); q = ec(np.linspace(0, 1, 2400)); aq = ang(q, c0); ao = ang(outer, c0); ao = ao - ao[0] + aq[0]; te = np.interp(-ao, -aq, np.linspace(0, 1, 2400)) if aq[-1] < aq[0] else np.interp(ao, aq, np.linspace(0, 1, 2400)); te = .5 * te + .5 * so[:-1]; te[0] = 0; edge = ec(te)
    # patches
    PP, TG = [rows], [lambda j, i: i < iS]; e1, e2, e3, e4, e5 = E_; bot, right, shoulder, vee, mid = top[:iF + 1], RF, seam, Vc, CF_; C = land(np.array([(right[e1] * .52 + vee[e3] * .48)]))[0]; ln = lambda a, b, n: np.r_[a[None], land(a + np.linspace(0, 1, n + 1)[1:-1, None] * (b - a)), b[None]]; s1, s2, s3, s4, s5 = bot[e5], right[e1], shoulder[e2], vee[e3], mid[e4]; c1, c2, c3, c4, c5 = ln(s1, C, e1), ln(C, s2, e2), ln(C, s3, e3), ln(C, s4, e4), ln(C, s5, e5)
    PP.append(patch(bot[e5:], right[:e1 + 1], c2, c1)); PP.append(patch(c2, right[e1:], s3 + (shoulder[0] - s3) * np.linspace(0, 1, e2 + 1)[:, None] if e2 == 1 else shoulder[:e2 + 1][::-1], c3)); PP.append(patch(c4[::-1], c3, shoulder[e2:][::-1], vee[:e3 + 1][::-1])); PP.append(patch(c5[::-1], c4, vee[e3:][::-1], mid[:e4 + 1][::-1])); PP.append(patch(bot[:e5 + 1], c1, c5[::-1], mid[e4:][::-1]))
    TG += [lambda j, i: True] * 5 + [lambda j, i: False, lambda j, i: i < nF + NUA]; PP.append(patch(top[iB:], cl(ZU, NBZ[-1, 1], NRB, False), np.r_[seam, Nb[1:]], RB)); PP.append(np.stack([outer + (edge - outer) * t for t in np.linspace(0, 1, NRG + 1)]))
    V, F, fr = [], [], []; o = 0
    for k, G in enumerate(PP): r, c = G.shape[:2]; V.append(G.reshape(-1, 3)); cl_ = k == len(PP) - 1; F += [(o + j * c + i, o + j * c + (i + 1) % c, o + (j + 1) * c + (i + 1) % c, o + (j + 1) * c + i) for j in range(r - 1) for i in range(c if cl_ else c - 1)]; fr += [TG[k](j, i) for j in range(r - 1) for i in range(c if cl_ else c - 1)]; o += r * c
    V = np.concatenate(V); keep, F = weld(V, F, .02); V = V[keep]; F = orient(V, [tuple(int(v) for v in f) for f in F]); return V, F, dict(edge=edge, vee=np.r_[Vc[::-1], Nb[1:]], seam=np.r_[seam[::-1], [rO, rA]], pole=C, front=np.array(fr))
def orient(V, F, s=None):
    """all faces turned the same way round (neighbour by neighbour), outwards on the form"""
    E = {}
    for i, f in enumerate(F):
        for a, b in zip(f, f[1:] + f[:1]): E.setdefault((min(a, b), max(a, b)), []).append(i)
    F = list(F); done = np.zeros(len(F), bool)
    for r in range(len(F)):
        if done[r]: continue
        done[r] = True; q = [r]; g = [r]
        while q:
            i = q.pop(); f = F[i]
            for a, b in zip(f, f[1:] + f[:1]):
                for j in E[min(a, b), max(a, b)]:
                    if not done[j]:
                        h = F[j]
                        if (a, b) in set(zip(h, h[1:] + h[:1])): F[j] = h[::-1]
                        done[j] = True; q.append(j); g.append(j)
        c = np.array([V[list(F[i])].mean(0) for i in g]); n = np.array([np.cross(V[F[i][2]] - V[F[i][0]], V[F[i][-1]] - V[F[i][1]]) for i in g])
        if (n * (s or form()).grad(c, .6)).sum() < 0:
            for i in g: F[i] = F[i][::-1]
    return F



def evened(V, F, fix, it=40, lam=.5, s=None, off=0.):
    """spread the vertices evenly over the form without leaving it; fix: 1 = stays"""
    A_ = bd.nbr_mat(F, len(V)); m = (1 - np.asarray(fix, float))[:, None]; s = s or form()
    for k in range(it): D = (A_ @ V - V) * lam; g = s.grad(V, .45); D -= g * (D * g).sum(1, keepdims=True); V = V + D * m; V = V - g * np.clip(s(V) - off, -.6, .6)[:, None] * m * .8
    return V
def flat(V, F, uv, fix=(), it=40, soft=None):
    """as-rigid-as-possible flattening (cm stay cm).  uv: first guess per vertex; fix: [(vertices, axis, values, weight)]"""
    from scipy import sparse; from scipy.sparse.linalg import splu
    T = tris(F); n = len(V); a, b, c = V[T[:, 0]], V[T[:, 1]], V[T[:, 2]]; e1 = b - a; l = np.linalg.norm(e1, axis=1); x = e1 / l[:, None]; nn = normalize(np.cross(e1, c - a)); y = np.cross(nn, x); P = np.stack([np.zeros((len(T), 2)), np.c_[l, 0 * l], np.c_[((c - a) * x).sum(1), ((c - a) * y).sum(1)]], 1)
    cot = np.zeros((len(T), 3))
    for k in range(3): u, v = P[:, (k + 1) % 3] - P[:, k], P[:, (k + 2) % 3] - P[:, k]; cot[:, k] = np.clip((u * v).sum(1) / np.maximum(np.abs(u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0]), 1e-9), .02, 20)
    I, J, W = [], [], []
    for k in range(3): i, j = T[:, (k + 1) % 3], T[:, (k + 2) % 3]; I += [i, j]; J += [j, i]; W += [cot[:, k] / 2] * 2
    L = sparse.csr_matrix((np.concatenate(W), (np.concatenate(I), np.concatenate(J))), shape=(n, n)); L = sparse.diags(np.asarray(L.sum(1)).ravel()) - L; S = []
    for ax in (0, 1):
        d, r = np.full(n, 1e-7), np.zeros(n)
        for vs, k, val, w in fix:
            if k == ax: d[vs] += w; r[vs] += w * np.asarray(val)
        r += 1e-7 * uv[:, ax]; S.append((splu((L + sparse.diags(d)).tocsc()), r))
    U = np.asarray(uv, float).copy()
    for _ in range(it):
        R = np.zeros((len(T), 2, 2)); M = np.zeros((len(T), 2, 2))
        for k in range(3): i, j = (k + 1) % 3, (k + 2) % 3; M += cot[:, k][:, None, None] * np.einsum('ni,nj->nij', U[T[:, i]] - U[T[:, j]], P[:, i] - P[:, j])
        u, s_, vt = np.linalg.svd(M); det = np.sign(np.linalg.det(u @ vt)); u[:, :, 1] *= det[:, None]; R = u @ vt; B = np.zeros((n, 2))
        for k in range(3): i, j = (k + 1) % 3, (k + 2) % 3; d = np.einsum('nij,nj->ni', R, P[:, i] - P[:, j]) * (cot[:, k] / 2)[:, None]; np.add.at(B, T[:, i], d); np.add.at(B, T[:, j], -d)
        U = np.stack([S[ax][0].solve(B[:, ax] + S[ax][1]) for ax in (0, 1)], 1)
    q = np.stack([U[T[:, 1]] - U[T[:, 0]], U[T[:, 2]] - U[T[:, 0]]], 2); q = q @ np.linalg.inv(np.stack([P[:, 1], P[:, 2]], 2)); sv = np.linalg.svd(q, compute_uv=False); return U, dict(flipped=int((np.linalg.det(q) < 0).sum()), stretch=np.percentile(sv, (1, 50, 99)).round(3))
_VE = {}
def vest_cut():
    """whole vest before draping: V, quads, uv per corner, border loops"""
    if 'c' in _VE: return _VE['c']
    def go():
        V, F, L = vest_cage(); fx = np.zeros(len(V)); fx[bd.border(F)] = 1; fx[V[:, 2] < ZU - 3.] = 1; V = evened(V, F, fx, 30); V[np.abs(V[:, 0]) < .02, 0] = 0; n = len(V); keep, F2 = weld(np.r_[V, V * (-1, 1, 1)], F + [tuple(i + n for i in f[::-1]) for f in F], 1e-3); V = np.r_[V, V * (-1, 1, 1)][keep]; F = [tuple(int(i) for i in f) for f in F2]; fr = np.r_[L['front'], L['front']]
        tip = int(np.linalg.norm(V - [0, V[np.abs(V[:, 0]) < .01][:, 1].min(), VTIP], axis=1).argmin()); M_, F2, par = catmull_clark(F, len(V), sharp_verts=[tip]); V = M_ @ V; F = [tuple(int(i) for i in f) for f in F2]; fr = fr[[p[0] for p in par]]; b = bd.border(F); fx = np.zeros(len(V)); fx[b] = 1; V = evened(V, F, fx, 12); lo = {}
        for l in bd.loops(F):
            nm = 'hem' if V[l, 2].max() < 95 else 'neck' if tip in l else 'armL' if V[l, 0].mean() > 0 else 'armR'; w = smooth01(np.linalg.norm(V[l] - V[tip], axis=1), .5, 5.)[:, None] if nm == 'neck' else (0. if nm == 'hem' else 1.)
            for _ in range(10):
                for lam in (.5, -.52): X = V[l]; V[l] = X + ((np.roll(X, 1, 0) + np.roll(X, -1, 0)) / 2 - X) * lam * w
            lo[nm] = l
        V = evened(V, F, fx, 12); N = vnormals(V, F); ch = [None, None]; UV = [None] * len(F); info = []
        for k in (0, 1):          # front, back
            q = np.nonzero(fr == (k == 0))[0]; ids = np.unique(np.concatenate([np.array(F[i]) for i in q])); m = np.full(len(V), -1); m[ids] = np.arange(len(ids)); G = [tuple(int(m[i]) for i in F[j]) for j in q]; X = V[ids]; x, y, z = X[:, 0], X[:, 1] - YC, X[:, 2]; a = np.arctan2(np.abs(x), -y if k == 0 else y); t = np.linspace(0, np.pi / 2 + .5, 200); r = outline(np.full(200, 104.), t if k == 0 else np.pi - t); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.c_[r * np.sin(t), r * np.cos(t)], axis=0), axis=1))]; up = smooth01(z, 109, 115); u = np.sign(x) * (1 if k == 0 else -1) * (np.interp(a, t, d) * (1 - up) + np.abs(x) * 1.1 * up); v = z + up * .8 * np.maximum((y if k == 0 else -y) + 3., 0); mid = np.nonzero(np.abs(x) < .01)[0]; low = np.nonzero(z < 106)[0]
            U, st = flat(X, G, np.c_[u, v], [(mid, 0, 0., 5.), (low, 1, z[low], .02)]); info.append(st); U = U + ((0, 0) if k == 0 else (52, 0))
            for j, g in zip(q, G): UV[j] = U[list(g)]
        return dict(V=V, F=F, UV=UV, front=fr, loops=lo, tip=tip, info=info)
    _VE['c'] = cached('vest_cut', go, (inspect_src(vest_cage, trunk_row, patch, evened, flat, vest_cut, outline), ZU, ZH, NTR, NFC, NUA, NBC, NRG, E_, NRB, SXN, SXO, SXA, VTIP, [q.tolist() for q in (VXZ, EDGE, OUTF, OUTB, NBZ)], round(float(form().D.sum()), 1))); return _VE['c']

def drawn(P): return np.asarray(P, float) + np.outer(2.9 * smooth01(np.asarray(P)[:, 2], 105, 126), (0, 0, 1.))          # where a point of the vest lies in the drawing, whose shoulders are higher; the painted folds are placed there
_VB = {}
SHIRT_T = .30                                                           # the shirt lies this far off the skin, the vest VEST_T
VEST_T = .56
tuck = lambda V: .42 * np.exp(-(V[:, 0] / 3.2) ** 2) * smooth01(V[:, 2], 111.5, 115.) * (1 - smooth01(V[:, 2], 119.5, 123.)) * (V[:, 1] < 0)          # room for the end of the tie under the point of the V
def vest():
    """loose knit: a little extra length sags and blouses over the rib; neck, armholes and hem are held"""
    if 'p' in _VB: return _VB['p']
    from lib.cloth_sim import simulate
    c = vest_cut(); V, F = c['V'] + form().grad(c['V'], .5) * tuck(c['V'])[:, None], c['F']; b = bd.border(F); fr = np.ones(len(V)); fr[b] = 0; A_ = bd.nbr_mat(F, len(V))
    def go():
        ph = V[:, 0] * .55 + V[:, 2] * .33; wind = np.c_[60 * np.sin(ph), 90 * np.sin(ph * 1.3 + 1.), 0 * ph]
        sc = lambda m, d: 1 + np.abs(d[:, 2]) * (.0035 * (1 - smooth01(m[:, 2], 104, 115))) + (1 - np.abs(d[:, 2])) * .001 * smooth01(m[:, 2], 89.5, 92) * (1 - smooth01(m[:, 2], 104, 115))
        return simulate(V, F, bd.sdf(), pin=b, soft=np.full(len(V), .0006), thick=VEST_T + tuck(V), frames=110, sub=12, fric=.18, wind=wind, stretch=2e-7, shear=4e-6, bend=1.2e-6, bend4=2.5e-6, bcomp=.8, scale=sc)
    X = cached('vest', go, (np.round(V, 3).tobytes(), inspect_src(vest, tuck), VEST_T)); X = bd.taubin(X, A_, 4, mask=fr); p = Part('vest', X, F, c['UV'], mat='vest', P0=drawn(X), chart=np.where(c['front'], 0, 1)); _VB.update(p=p, V=X, F=F, N=vnormals(X, F), **c['loops'], tip=c['tip']); return p

# ------------------------------------------------------------------ ribbed borders
TRIM = [(0., 0.), (-.02, .07), (.05, .16), (.28, .21), (.70, .21), (.94, .16), (1.02, .03), (.97, -.12)]
def shirt_form():
    """surface of the shirt: skin + SHIRT_T, bridging hollows"""
    from lib.cloth_sim import SDF
    if 's' not in _F:
        def go():
            from scipy.ndimage import gaussian_filter
            s = bd.sdf(); h = s.h; D = s.D.astype(float) - SHIRT_T; z = s.lo[2] + h * np.arange(D.shape[2]); g = np.minimum(D, gaussian_filter(D, .9 / h) + .10); k = smooth01(z, 104, 110)[None, None]; return s.lo, h, D * (1 - k) + g * k
        _F['s'] = SDF(*cached('shirt_form', go, (SHIRT_T, round(float(bd.sdf().D.sum()), 1), 'v1')))
    return _F['s']
class Union:
    """several distance functions taken together, each moved by an offset"""
    def __init__(s, *q): s.q = q
    def __call__(s, P): return np.min([f(P) + o for f, o in s.q], 0)
    def grad(s, P, e=.35): return normalize(np.stack([s(P + np.eye(3)[k] * e) - s(P - np.eye(3)[k] * e) for k in range(3)], 1))
GAP = .30
def under_vest(): return Union((shirt_form(), 0.), (form(), GAP))          # the shirt fills the loose vest: it runs close under the knit, so that nobody looks into a hollow below a raised arm
def half_loop(l, start):
    """border loop of the vest from the vertex nearest to `start` over the character's left side; closed loops of the middle: only the left half"""
    V = _VB['V']; i0 = int(np.linalg.norm(V[l] - start, axis=1).argmin()); l = np.roll(l, -i0); return l if V[l[4], 0] > 0 else np.r_[l[:1], l[1:][::-1]]
VQZ = np.array([[0, 119.05], [1.62, 121.7], [3.2, 124.3]]); QTOP = 4.75; QBZ = np.array([[3.9, 127.35], [2.1, 127.0], [0, 126.95]])          # inner edge of the ribbed neck: front view, on the shoulder, back view
def relaxed(N, it=4, closed=False):
    for _ in range(it): N = normalize((np.roll(N, 1, 0) + 2 * N + np.roll(N, -1, 0))) if closed else np.r_[N[:1], normalize(N[:-2] + 2 * N[1:-1] + N[2:]), N[-1:]]
    return N
def neck_trim():
    vest(); l = half_loop(_VB['neck'], _VB['V'][_VB['tip']]); n = len(l) // 2 + 1; l = l[:n]; P = _VB['V'][l].copy(); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; ks = int(np.argmax(P[:, 0])); s = d / d[ks]; sf = shirt_form(); o = .10
    q = np.r_[shine(VQZ[:, 0], VQZ[:, 1], True, o, sf), ridge([QTOP], o, sf), shine(QBZ[:, 0], QBZ[:, 1], False, o, sf)]; C = Curve(q, n=900); kq = C.t[np.argmax(C.Q[:, 0])]; t = np.where(s <= 1, s * kq, kq + (s - 1) / (s[-1] - 1) * (1 - kq)); Q = C(t); Q[1:-1] = land(Q[1:-1], o, 6, sf); Q = Q + sf.grad(Q, .5) * (tuck(Q) + .20 * np.exp(-(Q[:, 0] / 2.6) ** 2) * (Q[:, 1] < 0))[:, None]
    T = np.gradient(P, axis=0); N = normalize(np.cross(T, Q - P)); N = np.where(((N * form().grad((P + Q) / 2, .5)).sum(1) < 0)[:, None], -N, N); N = relaxed(N); N[[0, -1], 0] = 0; N = normalize(N); P[[0, -1], 0] = 0; Q[[0, -1], 0] = 0; h = strip('trim_neck', P, Q, N, TRIM, 'rib', outward=lambda c: (0, 3., c[2] - 3)); _VB['Q'] = Q; return join('trim_neck', [h, h.mirrored()], mat='rib')
AT = np.array([[14.5, 2.7, 124.6], [14.4, -.1, 122.9], [13.6, -2.1, 119.2], [12.85, -1.9, 115.6], [12.45, 1.6, 113.2], [12.75, 5.1, 115.4], [13.55, 6.4, 119.2], [14.35, 5.4, 122.7]])          # outer edge of the ribbed armhole
def arm_trim():
    vest(); l = _VB['armL']; P = _VB['V'][l]; c0 = np.array([0, 1.8, 118.4]); ang = lambda X: np.arctan2(X[:, 1] - c0[1], X[:, 2] - c0[2]); i0 = int(np.abs(ang(P)).argmin()); l = np.roll(l, -i0); P = _VB['V'][l]
    if ang(P)[4] > 0: l = np.r_[l[:1], l[1:][::-1]]; P = _VB['V'][l]
    c = Curve(np.r_[AT, AT[:1]], closed=True, n=1200); pa = -np.unwrap(ang(P)); qa = -np.unwrap(ang(c.Q)); Q = np.stack([np.interp(pa, qa, c.Q[:, k], period=2 * np.pi) for k in range(3)], 1)
    for _ in range(3): Q = (np.roll(Q, 1, 0) + 2 * Q + np.roll(Q, -1, 0)) / 4
    Q = snap(Q); T = np.roll(P, -1, 0) - np.roll(P, 1, 0); N = normalize(np.cross(T, Q - P)); o = P - np.array([4., 1.8, 118.]); N = np.where(((N * o).sum(1) < 0)[:, None], -N, N); N = relaxed(N, 4, True); _VB['AQ'] = Q
    p = strip('trim_arm', P, Q, N, TRIM, 'rib', closed=True, outward=lambda c: (6., 1.8, 119.)); r = np.arange(len(p.V)) // len(P); X, Fo, _ = _SL['outer']; p.V = above(p.V, p.F, X, Fo, np.array([-9, -9, -9, .16, .16, .12, .05, -9])[r], np.isin(r, (0, 1, 2, 7))); return p
HEM = ((89.2, .10), (88.8, .19), (87.6, .21), (86.2, .22), (84.9, .22), (84.1, .12), (83.75, -.12), (84.0, -.42), (85.2, -.55), (86.75, -.75), (87.0, -2.6))          # height, distance from the outline; the last ring reaches in over the skirt: no gap to look up through
def hem_rib():
    vest(); l = _VB['hem']; P = _VB['V'][l]; a = np.unwrap(np.arctan2(P[:, 0], YC - P[:, 1])); R = [P]
    for z, g in HEM: r = outline(np.full(len(a), z), np.abs(np.arctan2(np.sin(a), np.cos(a)))) + g; R.append(np.c_[r * np.sin(a), YC - r * np.cos(a), np.full(len(a), z)])
    return loft('hem_rib', R, closed=True, mat='rib', outward=lambda m: (0, YC, m[2]))
# ------------------------------------------------------------------ shirt: one tube along the arm whose upper end opens into the part of the shirt that lies on the body under the vest
LINE = 11          # the sleeve is lined from the hem up to this row; further up the cloth folds and the lining would show through it
BACK = 8           # rows up to this one have an inner side of their own, seen where the cloth turns over in a fold
SNC, SNR, SNB, SLEN = 48, 22, 5, 15.2                                  # columns, rows on the arm, rows on the body, length from the shoulder joint
SLEEVE_FOLDS = [  # path in (0 outer edge .. 15.6 armpit, distance from the shoulder), soft width left / right, paint strength, relief, front?
    ([(8.0, .5), (8.9, 4.5), (10.4, 9.), (12.9, 12.6), (15.2, 14.6)], .28, .85, .95, .10, 1), ([(13.2, 1.5), (14.2, 5.), (14.4, 8.5), (13.2, 11.5)], .75, .3, .80, .08, 1), ([(4.9, 1.), (5.6, 5.5), (5.2, 10.5), (4.2, 14.8)], .35, 1.25, .80, .13, 1), ([(2.2, 3.5), (2.9, 7.5), (2.3, 12.), (1.2, 15.)], .9, .35, .62, .10, 1), ([(7.2, 8.), (7.6, 11.5), (7.0, 15.3)], .8, .4, .50, .07, 1), ([(10.9, .4), (10.6, 2.8), (11.4, 5.2)], .3, .6, .45, .04, 1),
    ([(7.4, .5), (8.6, 5.), (10.6, 9.6), (13.6, 13.4)], .9, .28, .80, .10, 0), ([(12.4, 2.), (13.6, 5.6), (13.4, 9.)], .3, .8, .62, .07, 0), ([(4.4, .8), (5.3, 5.), (4.9, 10.), (3.6, 14.6)], 1.2, .35, .78, .13, 0), ([(1.4, 5.), (2.0, 9.), (1.5, 13.)], .4, .9, .52, .08, 0), ([(6.9, 8.5), (7.2, 12.), (6.4, 15.3)], .4, .8, .48, .07, 0), ([(2.6, .3), (2.9, 2.4), (2.5, 4.4)], .3, .5, .38, .04, 0)]
def sleeve_relief(uv, U):
    """the same folds as real relief, so that they also show in the outline"""
    from paint import stroke
    u, v = uv.T; front = u > U / 2; a = np.where(front, U - u, u) / (U / 2); X = np.c_[a * 15.6, v]; h = np.zeros(len(u))
    for pts, wl, wr, st, dp, fr in SLEEVE_FOLDS: h -= stroke(X, pts, max(wl, .7), max(wr, .7)) * (front == bool(fr)) * dp * 3.2
    return h
ARMSCYE = np.array([[13.1, 2.7, 125.55], [13.0, -.3, 123.6], [12.35, -2.2, 119.6], [12.15, -2.0, 115.6], [12.45, 1.7, 113.1], [12.2, 5.1, 115.2], [12.35, 6.4, 119.4], [12.95, 5.8, 123.2]])          # seam between sleeve and body of the shirt: top, down the front, armpit, up the back
def sleeve_rows():
    """rings of the left sleeve, armhole -> hem, then the rings on the body, armhole -> inwards.  Columns start on top of the arm and run over the back (u grows) to the front"""
    a = sk._a; ph = np.linspace(0, 2 * np.pi, SNC, endpoint=False); yv = np.array([0, 1., 0]); c, s = np.cos(ph), np.sin(ph); C = Curve(np.r_[ARMSCYE, ARMSCYE[:1]][::-1], closed=True, n=1600); c0 = ARMSCYE.mean(0); n0 = normalize(np.array([.955, 0, -.295])); u0 = np.array([-n0[2], 0, n0[0]]); an = lambda P: np.unwrap(np.arctan2((P - c0) @ yv / 4.4, (P - c0) @ u0 / 6.3)); q = C.Q; aq = an(q); o = np.argsort(np.mod(aq, 2 * np.pi)); R0 = np.stack([np.interp(ph, np.mod(aq, 2 * np.pi)[o], q[o, k], period=2 * np.pi) for k in range(3)], 1)
    n1 = normalize(np.array([np.sin(sk.A_UP - .10), 0, -np.cos(sk.A_UP - .10)])); u1 = np.array([-n1[2], 0, n1[0]]); c1 = sk.SH + a * SLEN + np.array([.25, .1, -.45]); rw = lambda ru, rd, ry: np.where(c >= 0, ru, rd)[:, None] * (np.sign(c) * np.abs(c) ** .94)[:, None] * u1 + ry * (np.sign(s) * np.abs(s) ** .94)[:, None] * yv; R1 = c1 + rw(4.55, 5.1, 4.95); rows = []; sf = shirt_form()
    for t in np.linspace(0, 1, SNR):
        k = t; m = c0 * (1 - t) + c1 * t + np.array([.35, .1, 1.2]) * np.sin(np.pi * t) * .55; X = (R0 - c0) * (1 - k) + (R1 - c1) * k + m; d = sf(X); g = sf.grad(X, .4); X = X + g * np.maximum(.06 - d, 0)[:, None]; rows.append(X)
    d = sf(R0); R0 = R0 - sf.grad(R0, .5) * (d * (1 - smooth01(d, .9, 1.8)))[:, None]
    for _ in range(2): R0 = (np.roll(R0, 1, 0) + 2 * R0 + np.roll(R0, -1, 0)) / 4
    rows[0] = R0; body = []; X = R0.copy(); prev = rows[1]
    sf = under_vest()
    for k in range(SNB):          # over the shoulder and down the flank, at right angles to the seam
        T = np.roll(X, -1, 0) - np.roll(X, 1, 0); g = sf.grad(X, .5); D = normalize(np.cross(T, g)); D = np.where(((D * (prev - X)).sum(1) > 0)[:, None], -D, D); D = relaxed(D, 3, True); prev = X; X = X + D * (1.15 if k else .8); X = land(X, .0 if k else .1, 5, sf)
        for _ in range(3): X = .5 * X + .25 * (np.roll(X, 1, 0) + np.roll(X, -1, 0))
        X = land(X, 0., 3, sf); body.append(X)
    return np.array(rows), np.array(body)
def firm_hem(G, n=4):
    """the stitched hem is stiff: its rows run straight on from the cloth above, instead of curling out like a trumpet"""
    G = G.copy(); b = len(G) - 1 - n; d = normalize(G[b] - G[b - 3]); l = np.cumsum(np.linalg.norm(np.diff(G[b:], axis=0), axis=2), axis=0)
    for _ in range(6): d = .5 * d + .25 * (np.roll(d, 1, 0) + np.roll(d, -1, 0))
    d = normalize(d)
    for k in range(n): G[b + 1 + k] += (G[b] + d * l[k][:, None] - G[b + 1 + k]) * smooth01(k + 1., 0, 2)
    return G
_SL = {}
def sleeve():
    """left sleeve: draped cloth, rolled hem and lining, and the part under the vest"""
    if 's' in _SL: return _SL['s']
    from lib.cloth_sim import simulate
    rows, body = sleeve_rows(); G0 = np.concatenate([body[::-1], rows]); nb = len(body); p = loft('sleeve', G0, closed=True, mat='shirt', outward=lambda m: sk.SH + sk._a * ((m - sk.SH) @ sk._a)); V = p.V.copy(); row = np.arange(len(V)) // SNC - nb
    def go():
        soft = np.full(len(V), .0004); soft[row == SNR - 1] = .004; ph = V @ np.array([.6, .5, .4]); wind = np.c_[70 * np.sin(ph), 70 * np.sin(ph * 1.7 + 2), 0 * ph]
        sc = lambda m, d: 1 + .022 * np.abs(d @ sk._a) + .008 * (1 - np.abs(d @ sk._a)) * (1 - smooth01((m - sk.SH) @ sk._a, 11.5, 14))
        return simulate(V, p.F, bd.sdf(), pin=row <= 0, soft=soft, thick=SHIRT_T + .02, frames=90, sub=12, fric=.15, wind=wind, stretch=2e-7, shear=5e-6, bend=2.5e-6, bend4=9e-6, bcomp=.75, scale=sc)
    X = cached('sleeve', go, (np.round(V, 3).tobytes(), inspect_src(sleeve), SHIRT_T, 'u1')); X = bd.taubin(X, bd.nbr_mat(p.F, len(X)), 4, mask=((row > 0) & (row < SNR - 1)).astype(float)); du = np.linalg.norm(np.diff(np.concatenate([rows, rows[:, :1]], 1), axis=1), axis=2).mean(0); uu = np.r_[0, np.cumsum(du)]; dv = np.linalg.norm(np.diff(G0, axis=0), axis=2).mean(1); vv = np.r_[0, np.cumsum(dv)]; vv -= vv[nb]; U = uu[-1]
    uv = np.c_[np.tile(uu[:-1], len(G0)), np.repeat(vv, SNC)]; F0 = p.F; X = X + vnormals(X, p.F) * (sleeve_relief(uv, U) * smooth01(row, 1, 5))[:, None]; X = firm_hem(X.reshape(-1, SNC, 3)).reshape(-1, 3); N = vnormals(X, p.F); _SL.update(outer=(X, F0, N), uu=uu, vv=vv[SNB:]); _SL['s'] = tube(X.reshape(-1, SNC, 3)[SNB:], N.reshape(-1, SNC, 3)[SNB:], sk.SH, sk._a); return _SL['s']          # the draped rows inside the vest are left out: the shirt ends on the underside of the armhole border
def tube(G, N, c, a, vv=None):
    """outer rows G (rows, columns, 3) with normals N around the axis (c, a) -> sleeve with rolled hem, lining, and a ring to the inside of the arm: one cannot look up through the sleeve into the vest.  vv: distance from the border, per row or per row and column"""
    uu, vv = _SL['uu'], _SL['vv'] if vv is None else vv; out = lambda m: c + a * ((m - c) @ a); p = uvgrid('sleeve', G, uu, vv, mat='shirt', outward=out); ax = normalize(G[-1] - G[-2]); R = [G[-1], G[-1] + ax * .06 - N[-1] * .09, G[-1] - N[-1] * .22] + [G[k] - N[k] * .24 for k in range(SNR - 2, LINE - 1, -1)]; g = R[-1]; m = g.mean(0); R.append(m + (g - m) * .42)
    dv = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.array(R), axis=0), axis=2).mean(1))]; lin = uvgrid('lining', np.array(R), uu, 17. + dv, mat='shirt', outward=out).flipped(); q = slice(2, BACK); bk = uvgrid('backing', G[q] - N[q] * .05, uu, np.broadcast_to(np.asarray(vv, float).reshape(SNR, -1), (SNR, SNC))[q], mat='shirt', outward=out).flipped(); s = join('sleeve', [p, lin, bk], mat='shirt'); n = len(bk.F); s.F, s.UV = s.F[-n:] + s.F[:-n], s.UV[-n:] + s.UV[:-n]          # backing: the unlined rows seen from inside, for folds in which the cloth turns over; same texture, painted first so that the outer side wins
    s.k['OW'] = np.interp(np.arange(len(s.V)) // SNC, [2, 4, SNR, SNR + 2], [0, 1., 1., 0]);          # no outline under the border and on the lining
    s.k['chart'] = (np.array([u[:, 1].max() for u in s.UV]) > 16.9).astype(int); return s
def uvgrid(name, G, uu, vv, outward=None, **k):
    """closed rings with given texture coordinates (cm): uu has one entry more than there are columns, vv one per row or one per row and column"""
    nr, nc = G.shape[:2]; F, UV = [], []; vv = np.broadcast_to(np.asarray(vv, float).reshape(nr, -1), (nr, nc))
    for j in range(nr - 1):
        for i in range(nc): a, b = j * nc + i, j * nc + (i + 1) % nc; F.append((a, b, b + nc, a + nc)); h = (i + 1) % nc; UV.append([(uu[i], vv[j, i]), (uu[i + 1], vv[j, h]), (uu[i + 1], vv[j + 1, h]), (uu[i], vv[j + 1, i])])
    p = Part(name, G.reshape(-1, 3), F, UV, **k); return p.flipped() if outward is not None and orientation(p, outward) < 0 else p
def snap(Q, off=.08):
    """pull an edge onto the draped sleeve"""
    from scipy.spatial import cKDTree
    sleeve(); X, F, N = _SL['outer']; d, i = cKDTree(X).query(Q, k=6); w = 1 / (d + .05) ** 2; w /= w.sum(1, keepdims=True); c = (X[i] * w[..., None]).sum(1); n = normalize((N[i] * w[..., None]).sum(1)); return Q - n * ((Q - c) * n).sum(1, keepdims=True) + n * off

# ------------------------------------------------------------------ collar, front of the shirt, tie.  Angles run around the neck: 0 = front, 90 = left side, 180 = back
NC_ = np.array([0, 3.4])
CZB = pch([0, 25, 50, 90, 130, 180], [125.25, 125.6, 126.7, 128.0, 128.35, 128.3]); CZA = pch([0, 20, 45, 70, 90, 130, 180], [126.55, 126.85, 127.85, 129.0, 129.55, 130.05, 130.2])          # foot and fold of the collar: height over the angle
CT = np.array([[3.75, 124.05], [4.75, 125.35], [5.65, 126.45]])          # tip of the collar leaf and its outer edge up to the shoulder, front view
CS = np.array([[6.35, 1.9], [6.6, 3.7], [6.3, 5.4]]); CK = np.array([[136, 126.75], [152, 126.35], [168, 126.12], [180, 126.05]])          # on the shoulder seen from above; at the back: angle, height
def around(a, z, d, s=None):
    """points at angle a (degrees) and height z, at distance d from the skin of the neck"""
    s = s or bd.sdf(); a, z, d = (np.atleast_1d(np.asarray(q, float)) for q in (a, z, d)); a, z, d = np.broadcast_arrays(a, z, d); r = np.linspace(.5, 9, 341); D = np.stack([np.sin(np.radians(a)), -np.cos(np.radians(a))], 1); P = np.concatenate([NC_ + D[:, None] * r[None, :, None], np.repeat(z[:, None, None], 341, 1)], 2); v = s(P.reshape(-1, 3)).reshape(len(a), 341) - d[:, None]; k = 341 - (v[:, ::-1] < 0).argmax(1); k = np.where((v < 0).any(1), np.minimum(k, 340), 1)
    near = np.array([next((j for j in range(1, 341) if w[j] >= 0 and w[j - 1] < 0), 340) for w in v]); i = np.arange(len(a)); t = v[i, near - 1] / (v[i, near - 1] - v[i, near] + 1e-12); q = r[near - 1] + (r[near] - r[near - 1]) * np.clip(t, 0, 1); return np.c_[NC_ + D * q[:, None], z]
def collar_lines(n):
    """fold, outer edge and foot of the left half, tip -> middle of the back"""
    t = np.linspace(0, 1, n); a = 180 * t; A_ = around(a, CZA(a), np.interp(a, [0, 60, 180], [.62, .50, .42])); B = around(a, CZB(a), np.interp(a, [0, 60, 180], [.40, .32, .28]))
    for q in (A_, B):
        for _ in range(3): q[1:-1] = (q[:-2] + 2 * q[1:-1] + q[2:]) / 4
    f = form(); up = np.array([(x, y, 126.) for x, y in CS]); up[:, 2] = [next((z for z in np.arange(129.5, 118, -.02) if f(np.array([[x, y, z]]))[0] < .40), 120.) for x, y in CS]; O = np.r_[shine(CT[:, 0], CT[:, 1], True, .42), up, around(CK[:, 0], CK[:, 1], .42, f)]; O = Curve(O, n=900)(t ** 1.06); O[-1, 0] = 0; return A_, O, B
def collar():
    n = 19; A_, O, B = collar_lines(n); c0 = np.array([0, 3.4, 128.]); f = form(); out = normalize((A_ - c0) * (1, 1, .15)); mid = (A_ + O) / 2 + out * .34 + np.array([0, 0, .30]); nr = normalize(np.cross(np.gradient(A_, axis=0), O - A_)); nr = np.where((nr * out).sum(1)[:, None] < 0, -nr, nr); th = .16
    def q(t):
        P = (1 - t) ** 2 * A_ + 2 * t * (1 - t) * (2 * mid - (A_ + O) / 2) + t * t * O; w = .36 * smooth01(t, .2, .6)
        for _ in range(3): P = P + f.grad(P, .5) * np.maximum(w - f(P), 0)[:, None]
        return P
    rows = [B, B * .45 + A_ * .55 - out * .05, A_ - out * .04 + (0, 0, .02), A_ + (0, 0, .15) + out * .10] + [q(t) + nr * th for t in (.2, .42, .64, .84, .98)] + [O - nr * .02 + (O - mid) * .02] + [q(t) - nr * th * .4 for t in (.92, .6, .2)] + [B * .5 + A_ * .5 + out * .07, B + out * .10, B]; rows = [np.array(r, float) for r in rows]
    for r in rows: r[-1, 0] = 0.
    rows[0][0, 0] = rows[2][0, 0] = 0; h = loft('collar', rows, mat='collar', outward=lambda m: (0, 3.4, m[2] - 1.0)); return join('collar', [h, h.mirrored()], mat='collar')
def shirt_front():
    """front of the shirt: rings around the neck from inside the collar down under the vest"""
    sf = shirt_form(); a = np.linspace(-108, 108, 25); b = np.abs(a); T = around(a, CZB(b) + .55, np.full(25, .26)); T0 = around(a, CZB(b) - .25, np.full(25, .30)); E = np.interp(b, [0, 14, 28, 42, 60, 78, 93, 108], [0, 1.9, 3.9, 5.7, 7.1, 7.9, 8.1, 7.7]), np.interp(b, [0, 28, 42, 60, 78, 93], [111., 111., 112.2, 116., 121., 125.2]); X = shine(E[0] * np.sign(a), E[1], True, 0., sf)
    for i in np.nonzero(b > 88)[0]: r = ridge([E[0][i]], 0., sf)[0]; k = (b[i] - 88) / 20; X[i] = r * (np.sign(a[i]), 1, 1) + np.array([0, -2.2 + 3.2 * k, -.8 * (1 - k)])
    X = land(X, 0., 6, sf); R = [T]
    for t in np.linspace(0, 1, 10): R.append(land(T0 * (1 - t) + X * t, 0., 8, sf))
    return loft('shirt_front', R, mat='shirt', outward=(0, 6., 120.))
def button(c, n, r=.42, h=.14):
    n = normalize(np.asarray(n, float)); u = normalize(np.cross(n, [1., 0, 0])); w = np.cross(n, u); a = np.linspace(0, 2 * np.pi, 12, endpoint=False); ring = lambda q, d: np.asarray(c) + np.outer(np.cos(a) * q, u) + np.outer(np.sin(a) * q, w) + n * d
    return loft('button', [ring(r, 0), ring(r, h * .8), ring(r * .86, h), ring(r * .62, h * .72), ring(.02, h * .70)], closed=True, mat='button', outward=np.asarray(c) - n * .5)
TZ = 2.75                                                               # the tie hangs this much lower than in the drawing, whose neck is longer
def tie():
    ps = []; prof = lambda w, h, n=10: np.c_[w * np.sign(np.cos(np.linspace(0, 2 * np.pi, n * 2, endpoint=False))) * np.abs(np.cos(np.linspace(0, 2 * np.pi, n * 2, endpoint=False))) ** .75, -h * np.sign(np.sin(np.linspace(0, 2 * np.pi, n * 2, endpoint=False))) * np.abs(np.sin(np.linspace(0, 2 * np.pi, n * 2, endpoint=False))) ** .8]; sf = shirt_form(); zz = np.linspace(108, 127, 96); yy = shine(0 * zz, zz, True, 0., sf)[:, 1]
    for _ in range(4): yy[1:-1] = (yy[:-2] + 2 * yy[1:-1] + yy[2:]) / 4
    ys = lambda z: float(np.interp(z, zz, yy)); R = []; P0 = []
    for z, w, h, o in ((128.95, 1.50, .38, .42), (128.75, 1.92, .68, .50), (128.2, 1.98, .84, .58), (127.2, 1.72, .90, .70), (126.2, 1.36, .84, .80), (125.45, 1.12, .66, .82), (125.2, .92, .42, .78)):
        q = prof(w, h); r = np.c_[q[:, 0], ys(z - TZ) - o + q[:, 1] * np.where(q[:, 1] < 0, 1., .5), np.full(len(q), z - TZ)]; R.append(r)
    ps.append(loft('tie_knot', R, closed=True, mat='tie', outward=lambda m: (0, ys(m[2]) - .5, m[2]))); R = []
    for z, w, h, o in ((126.1, .78, .30, .50), (125.3, .92, .34, .55), (124.5, 1.22, .34, .48), (123.5, 1.58, .30, .34), (122.4, 1.84, .24, .24), (120.8, 2.0, .17, .16), (119.4, 1.75, .13, .10), (118.7, 1.2, .10, .06)):
        x = np.linspace(-1, 1, 9); f = -h * (1 - np.abs(x) ** 2.4); dm = .16 * np.exp(-(x / .20) ** 2) * np.exp(-((z - 124.6) / 1.0) ** 2); X = np.r_[x, x[::-1][1:-1]] * w; Y = np.interp(np.full(16, z - TZ), zz, yy); Yx = shine(X, np.full(16, z - TZ), True, 0., sf)[:, 1]; Y = np.minimum(Y, Yx + .0) - o + np.r_[f + dm, np.full(7, .06)]; R.append(np.c_[X, Y, np.full(16, z - TZ)])
    ps.append(loft('tie_blade', R, closed=True, mat='tie', outward=lambda m: (0, ys(m[2]) - .22, m[2])))
    for p in ps: p.k['P0'] = p.V + (0, 0, TZ)
    return ps

def above(V, F, U, FU, gap, fix=None, it=5, deep=9.):
    """push a layer out of the one below it (U, FU) until it lies `gap` above; the push spreads softly"""
    import bpy; from mathutils.bvhtree import BVHTree; from mathutils import Vector as Vec
    T = tris(FU); tr = BVHTree.FromPolygons(U.tolist(), T.tolist()); A_ = bd.nbr_mat(F, len(V)); m = np.ones(len(V)) if fix is None else 1. - np.asarray(fix, float); gap = np.broadcast_to(gap, (len(V),))
    for k in range(it):
        h, n = np.zeros(len(V)), np.zeros_like(V)
        for i, p in enumerate(V):
            q, nn, j, d = tr.find_nearest(Vec(p), 2.5)
            if q is None: continue
            c = float(np.dot(p - np.array(q), nn))
            if d * d - c * c < .04 and c > -deep: n[i] = nn; h[i] = max(gap[i] - c, 0.)          # only where the layer really lies below the point, not beside its edge
        if h.max() < .01: break
        D = n * h[:, None]
        for _ in range(2): D = np.maximum(np.linalg.norm(D, axis=1, keepdims=True), 1e-9) ** 0 * np.where((np.linalg.norm(A_ @ D, axis=1) > np.linalg.norm(D, axis=1))[:, None], A_ @ D, D)
        V = V + D * m[:, None]
    return V

# ------------------------------------------------------------------ weights: every garment follows the skin it lies on, down to the helper bones; where it hangs free, the weights run smoothly from one support to the next
def follow(parts, faces=None, key=None, reach=1.1, smooth=4., low=.004, extra=None):
    """weights for parts that belong together (joined where they share vertices).  extra(V, W): last say over the wanted weights"""
    from scipy import sparse; from scipy.sparse.linalg import splu
    V = np.concatenate([p.V for p in parts]); F, o = [], 0
    for p in parts: F += [tuple(i + o for i in f) for f in p.F]; o += len(p.V)
    keep, F2 = weld(V, F, 2e-3); from scipy.spatial import cKDTree; to = cKDTree(V[keep]).query(V)[1]; X = V[keep]; S, D, _ = bd.on_skin(X, faces, key); c = np.exp(-(np.maximum(D - .35, 0) / reach) ** 2) + low
    if extra is not None: S, c = extra(X, S, c, D)
    G = [tuple(dict.fromkeys(int(i) for i in f)) for f in F2]; G = [f for f in G if len(f) > 2]; A_ = bd.nbr_mat(G, len(X)); L = sparse.identity(len(X)) - A_; M = (sparse.diags(c) + smooth * (L.T @ L)).tocsc(); use = np.nonzero(S.max(0) > 1e-5)[0]; W = np.zeros_like(S); lu = splu(M)
    for j in use: W[:, j] = lu.solve(c * S[:, j])
    W = np.maximum(W, 0); W[W < .002] = 0; W /= W.sum(1, keepdims=True); W = W[to]; o = 0
    for p in parts: p.k['W'] = W[o:o + len(p.V)]; o += len(p.V)
    return parts
TOP_ = ('UpperArm', 'LowerArm', 'Hand', 'ElbowBend', 'ForearmTwist', 'Thumb', 'Index', 'Middle', 'Ring', 'Little')
def skin_faces(which):
    """faces of the skin on which a garment may rest"""
    B = bd.base(); V, F = B['V'], B['F']; c = np.array([V[list(f)].mean(0) for f in F]); aw = np.array([B['aw'][list(f)].mean() for f in F]); hd = np.array(B['head']); s = (bd.half(c) - sk.SH) @ sk._a
    if which == 'trunk': return ~hd & ((aw < .5) | (s < 5.)) & (c[:, 2] > 70)
    if which == 'arm': return ~hd & (aw > .02) & (c[:, 2] > 85)
    if which == 'flank': return ~hd & (aw < .22) & (c[:, 2] > 70)
    return ~hd
def under_arm(X): x = np.abs(X[:, 0]); return (1 - smooth01(X[:, 2], 114.5, 119.5)) * smooth01(x, 8., 10.2)
def on_flank(X, S, c, D):
    """below the arm the knit belongs to the trunk, not to the arm that happens to be near"""
    u = under_arm(X); T, _, _ = bd.on_skin(X, skin_faces('flank'), 'flank'); return S * (1 - u)[:, None] + T * u[:, None], np.maximum(c, .10 * u)
SEW = ((.50, .24), (.80, .22))          # the first two rows of the sleeve: share of the border's width, depth below it
def sewn(sl, ta):
    """the shirt ends on the underside of the armhole border: its first two rows run along the border's loop, right below it.  Returns the sleeve and, for these rows, the border's vertices and their shares"""
    n = len(ta.V) // len(TRIM); R = ta.V.reshape(-1, n, 3); N = vnormals(ta.V, ta.F).reshape(-1, n, 3); f = np.array([q[0] for q in TRIM]); X = sl.V[2 * SNC:3 * SNC]; t = np.arange(n * 40) / 40; i = t.astype(int); w = (t - i)[:, None]; Q = R[6][i] * (1 - w) + R[6][(i + 1) % n] * w; u = t[np.linalg.norm(X[:, None] - Q[None], axis=2).argmin(1)]
    d = np.mod(np.roll(u, -1) - u + n / 2, n) - n / 2; g = np.sign(np.median(d)); d = np.clip(d * g, .3, 3.)
    for _ in range(4): d = (np.roll(d, 1) + 2 * d + np.roll(d, -1)) / 4
    d *= n / d.sum(); c = np.r_[0, np.cumsum(d)[:-1]] * g; u = c + u[0] + np.mean(np.mod(u - u[0] - c + n / 2, n) - n / 2); i = np.floor(u).astype(int); w = u - i; q = Part(sl.name, sl.V.copy(), sl.F, sl.UV, **dict(sl.k)); I, C = [], []
    for r, (a, gap) in enumerate(SEW):
        j = 2 + int(np.searchsorted(f[2:6], a) - 1); e = (a - f[j]) / (f[j + 1] - f[j]); ix = np.stack([j * n + i % n, j * n + (i + 1) % n, (j + 1) * n + i % n, (j + 1) * n + (i + 1) % n], 1); co = np.stack([(1 - e) * (1 - w), (1 - e) * w, e * (1 - w), e * w], 1); P = (ta.V[ix] * co[:, :, None]).sum(1); q.V[r * SNC:(r + 1) * SNC] = P - normalize((N.reshape(-1, 3)[ix] * co[:, :, None]).sum(1)) * gap; I.append(ix); C.append(co)
    return q, np.concatenate(I), np.concatenate(C)
def armhole(v, ta, sl, I, C, sw):
    """vest, armhole border and sleeve move as one where they lie on each other (armhole.py).  returns the sleeve in its final shape: the part below the arm is cut anew, hem and top stay as they were draped"""
    ah.edge(v, ta, len(TRIM), vest_cut()['V'], sw); k = SNR * SNC; V0 = sl.V[:k].reshape(SNR, SNC, 3); WB = np.einsum('ij,ijk->ik', C, ta.k['W'][I]).reshape(2, SNC, -1); q = Part(sl.name, sl.V, sl.F, sl.UV); follow([q], skin_faces('arm'), 'arm'); WA = q.k['W'][:k].reshape(SNR, SNC, -1)
    X, W, kap = cached('armhole', lambda: ah.sleeve(V0, WB, WA), (inspect_src(ah), *[np.round(q, 6).tobytes() for q in (V0, WB, WA, *limit.matrices())])); import pose as ps
    T = ps.to_model(X / 100); N = np.cross(np.roll(T, -1, 1) - np.roll(T, 1, 1), np.gradient(T, axis=0)); c = ps.to_model(ps.rest(sk.SH[None], np.eye(W.shape[-1])[[bd.base()['names'].index('UpperArm_L')]]))[0]; N = normalize(N); N *= np.sign((N * (T - c) * (0, 1, 1)).sum()); l = np.linalg.norm(np.diff(T, axis=0), axis=2); vv = _SL['vv'][-1] - np.r_[np.cumsum(l[::-1], 0)[::-1], np.zeros((1, SNC))]          # laid out from the hem upwards, as long as the cloth is with the arm stretched out
    s = tube(T, N, c, np.array([1., 0, 0]), vv); b = np.arange(2, BACK); n = len(s.V) // SNC - SNR - len(b); r = np.r_[np.arange(SNR), np.clip(np.r_[[SNR - 1] * 2, SNR - 2 - np.arange(n - 2)], LINE, None), b]; s.k['W'] = W[r].reshape(len(s.V), -1); NT = vnormals(s.V, s.F); V, NA = ps.lbs(ps.to_view(s.V), s.k['W'], ps.apose(), N=NT @ ps.C.T); s.k['VT'] = s.V; s.V = ps.to_model(V)          # the lining goes exactly with the row it lies under
    w = np.tile(kap, len(s.V) // SNC)[:, None]; s.k['N'] = normalize(w * (NA @ ps.C) + (1 - w) * vnormals(s.V, s.F)); s.k['P0'] = np.c_[w[:, 0], np.r_[np.repeat(_SL['vv'], SNC), np.full(n * SNC, 99.), np.repeat(_SL['vv'][b], SNC)], np.repeat(np.r_[np.arange(SNR + n), b], SNC)]; return s          # shading below the arm: from the pose in which it is seen.  P0: for the painter - share of the underside, distance from the border as draped, row
def merge(p, a, b, w):
    """bone a hands the share w of its weight to bone b"""
    nm = bd.base()['names']; i, j = nm.index(a), nm.index(b); W = p.k['W']; W[:, j] += W[:, i] * w; W[:, i] *= 1 - w
def even_sides(p, sw, X=None):
    """the same weights left and right of the middle; X: positions in which the piece is an exact mirror image of itself (the vest before it was draped)"""
    from scipy.spatial import cKDTree
    X = p.V if X is None else X; d, j = cKDTree(X).query(X * (-1, 1, 1)); m = d < 1e-3; W = p.k['W']; p.k['W'] = np.where(m[:, None], (W + W[j][:, sw]) / 2, W); return float(m.mean())
_U = {}
def upper():
    if 'p' in _U: return _U['p']
    v, tn, hr = vest(), neck_trim(), hem_rib(); sl, ta = sleeve(), arm_trim(); sl, sI, sC = sewn(sl, ta); co, sf, ti = collar(), shirt_front(), tie(); taR = ta.mirrored(); follow([v, tn, hr, ta, taR], skin_faces('trunk'), 'trunk', extra=on_flank); B = bd.base(); nm = B['names']; sw = [nm.index(n[:-2] + '_R') if n.endswith('_L') else nm.index(n[:-2] + '_L') if n.endswith('_R') else i for i, n in enumerate(nm)]; [even_sides(q, sw, X) for q, X in ((v, vest_cut()['V']), (tn, None), (hr, None))]; [merge(q, 'Spine', 'Chest', smooth01(q.V[:, 2], 107, 112.5)) for q in (v, tn)]; import lower; [q.k.__setitem__('W', lower.vest_hem(q.V, q.k['W'])) for q in (v, hr)]; sl = armhole(v, ta, sl, sI, sC, sw); slR = sl.mirrored(); taR.k['W'], slR.k['W'] = ta.k['W'][:, sw], sl.k['W'][:, sw]
    follow([co], skin_faces('trunk'), 'trunk', 1.6); follow([sf], skin_faces('trunk'), 'trunk'); kn, bl = ti; follow([bl], skin_faces('trunk'), 'trunk'); W, _, _ = bd.on_skin(np.array([[0., kn.V[:, 1].max(), 124.]]), skin_faces('trunk'), 'trunk'); kn.k['W'] = np.repeat((W + W[:, sw]) / 2, len(kn.V), 0); y = float(around(0., CZA(0.) - .35, .62)[0, 1]); bu = button((0, y - .12, CZA(0.) - .30), (0, -1, .1), .36); bu.k['W'] = np.repeat(kn.k['W'][:1], len(bu.V), 0); _U['p'] = [v, tn, hr, sf, kn, bl, ta, taR, sl, slR, bu, co]
    for q in (sf, co, bl): even_sides(q, sw)
    for q in (tn, hr, sf, kn, bl, bu, co): q.k['W'] = limit.four(q.V, q.k['W'])          # never more than four bones per vertex
    return _U['p']
COL = dict(vest=((.60, .60, .62), (.70, .71, .78)), rib=((.64, .64, .66), (.70, .71, .78)), shirt=((.95, .955, .97), (.78, .80, .88)), collar=((.66, .70, .77), (.74, .77, .86)), tie=((.15, .155, .28), (.6, .6, .7)), button=((.72, .76, .82), (.8, .8, .9)))
def as_parts(P): return [dict(name=p.name, V=p.V, F=p.F, color=COL.get(p.k.get('mat'), ((.6, .6, .6), (.7, .7, .8)))[0], shade=COL.get(p.k.get('mat'), ((.6, .6, .6), (.7, .7, .8)))[1]) for p in P]
