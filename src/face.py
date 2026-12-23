"""Parametric anime head. Local coords: x lateral, d forward, z up from the chin (cm).  World: (x, -d, z)."""
import paths
import numpy as np
from lib.core import *

# ------------------------------------------------------------------ base surface: stacked plan curves
# Every height has one plan curve from the middle of the face to the middle of the nape, made of two cubic Beziers that meet with a sagittal tangent at the
# widest point (W, DJ).  The front one leaves the centre line at a slope, so the face is a soft prow and not a dish: this is what keeps the far cheek, the far
# eye and the forehead inside a clean contour when the head is seen from three quarters.
ED = 7.65                                                        # eye height above the chin: the unit in which the proportions were compared
TIP = 1.45                                                       # nose tip in front of the head origin
_zW = [-.24, -.21, -.13, .07, .30, 1.2, 2.36, 3.6, 5.3, 6.9, 8.5, 10.5, 12.5, 14.4, 16.2, 17.6, 18.8, 19.7, 20.35, 20.7]
_W  = [0, .33, .68, 1.13, 1.58, 3.22, 4.82, 5.86, 6.60, 6.98, 7.20, 7.62, 7.92, 7.86, 7.22, 6.24, 4.88, 3.36, 1.75, .0]
fW = pch(_zW, _W)
fDJ = pch([-.24, -.12, .30, 1.2, 2.36, 3.5, 4.6, 6.5, 12.5, 16.5, 20.7], [-2.05, -2.25, -3.0, -4.9, -6.75, -7.9, -8.15, -8.1, -8.1, -8.3, -8.5])
# centre-line base profile (no nose, no lips): full forehead, scooped nasion at eye height, a nearly straight line from the nose to a small chin
fDC = cub([-.24, -.15, .01, .26, .63, 1.15, 1.8, 2.6, 3.3, 4.0, 4.6, 5.5, 6.2, 7.0, 7.65, 8.4, 9.2, 9.95, 10.7, 11.5, 12.3, 13.4, 14.5, 15.5, 16.6, 17.7, 18.7, 19.6, 20.3, 20.7],
          [-1.95, -1.48, -1.16, -.92, -.73, -.58, -.38, .03, .27, .37, .34, .19, .02, -.15, -.26, -.27, -.16, .00, .18, .33, .42, .41, .24, -.07, -.68, -1.62, -2.86, -4.45, -6.35, -8.5])
_e = lambda k, v: pch(np.array(k) * ED, v)
fS0 = _e([-.03, .08, .2, .35, .5, .62, .8, .95, 1.1, 1.25, 1.45, 1.65, 1.9, 2.2, 2.5, 2.7], [.30, .40, .50, .56, .55, .50, .47, .52, .52, .49, .45, .43, .37, .28, .12, .0])          # slope beside the centre line
fH0 = _e([-.03, .1, .2, .3, .4, .5, .62, .8, 1.0, 1.2, 1.4, 1.6, 1.8, 2.0, 2.3, 2.7], [.62, .95, .98, .92, .80, .76, .73, .69, .66, .58, .58, .60, .58, .55, .53, .55])               # how far (of W) the front runs before it turns
fH1 = _e([-.03, .1, .2, .3, .4, .5, .62, .8, 1.0, 1.2, 1.4, 1.6, 1.8, 2.0, 2.2, 2.5, 2.7], [.50, .30, .38, .58, .70, .75, .78, .80, .82, .78, .73, .74, .67, .62, .58, .54, .5])       # how straight the side of the face is
fRV = _e([-.03, .15, .35, .5, .72, .95, 1.15, 1.35, 1.6, 2.0, 2.4, 2.7], [.5, .7, .8, .55, .45, .60, 1.3, 2.3, 3.0, 3.0, 2.6, 2.0])     # radius that rounds the prow on the centre line: tight under the nose, wide on the forehead
# back: occiput, then in to the nape; low down the sides run inwards at once, so jaw, nape and neck are one form
fBK = cub([.2, .77, 1.9, 3.06, 4.2, 5.74, 7.27, 9.2, 11.5, 13.77, 16.07, 18.0, 19.4, 20.25, 20.7], [-12.35, -12.4, -12.75, -13.35, -14.25, -15.7, -17.05, -18.25, -18.85, -18.8, -18.0, -16.3, -13.9, -11.4, -8.5])
fA0 = pch([.0, 3.6, 4.8, 6.4, 8.2, 10.], [.95, .90, .62, .24, .05, 0.]); fK0 = pch([.0, 3.6, 5., 7.5, 10., 14., 17., 20.7], [.50, .50, .50, .52, .55, .56, .56, .55]); fK1 = pch([.0, 3.6, 5., 7.5, 10., 14., 20.7], [.40, .40, .44, .52, .58, .60, .58])
_S = 400
_tb = np.linspace(0, 1, _S); _B = np.stack([(1 - _tb) ** 3, 3 * _tb * (1 - _tb) ** 2, 3 * _tb ** 2 * (1 - _tb), _tb ** 3])
def plan(z):
    """arc-length table of the plan curve(s): returns u,x,d arrays (len(z), 2S-1) and the index of the ear line."""
    z = np.atleast_1d(z).astype(float); W = fW(z); dj = np.minimum(fDJ(z), fDC(z) - .02); dc = fDC(z); D = dc - dj; s0 = fS0(z); h0 = np.minimum(fH0(z) * W, .92 * D / np.maximum(s0, .05)); O = np.zeros_like(W)
    x1 = np.stack([O, h0, W, W], 1) @ _B; d1 = np.stack([dc, dc - s0 * h0, dj + fH1(z) * D, dj], 1) @ _B; r = (fRV(z) * smooth01(W, .2, 2.2))[:, None]; d1 = d1 + s0[:, None] * (x1 - np.sqrt(x1 ** 2 + r ** 2) + r) * (1 - _tb) ** 2
    db = np.minimum(fBK(z), dj - .02); L = dj - db; k0 = fK0(z) * L; x2 = np.stack([W, W - np.minimum(fA0(z) * k0, .6 * W), fK1(z) * W, O], 1) @ _B; d2 = np.stack([dj, dj - k0, db, db], 1) @ _B
    x = np.c_[x1, x2[:, 1:]]; d = np.c_[d1, d2[:, 1:]]
    u = np.c_[np.zeros(len(x)), np.cumsum(np.hypot(np.diff(x, axis=1), np.diff(d, axis=1)), 1)]
    return u, x, d
def u_ear(z): u, x, d = plan(z); return u[:, _S - 1]
def u_back(z): u, x, d = plan(z); return u[:, -1]
def u_of_x(x, z):
    u, X, d = plan(z); x = np.broadcast_to(np.asarray(x, float), (len(u),)); return np.array([np.interp(x[i], X[i, :_S], u[i, :_S]) for i in range(len(u))])
def surf(u, z):
    U, X, D = plan(z); u = np.broadcast_to(np.asarray(u, float), (len(U),))
    return np.array([np.interp(u[i], U[i], X[i]) for i in range(len(U))]), np.array([np.interp(u[i], U[i], D[i]) for i in range(len(U))])

# ------------------------------------------------------------------ feature curves (front view, x>=0)
LID_UP = np.array([[1.86, 8.22], [2.12, 8.44], [2.42, 8.71], [2.79, 8.98], [3.21, 9.15], [3.71, 9.22], [4.26, 9.18], [4.81, 9.03], [5.36, 8.86], [5.80, 8.67], [6.06, 8.44], [6.14, 8.16]])          # traced from the mean of both drawn eyes
LID_LO = np.array([[1.86, 8.22], [1.97, 7.97], [2.19, 7.67], [2.50, 7.36], [2.90, 7.07], [3.40, 6.88], [3.95, 6.79], [4.50, 6.85], [5.05, 7.07], [5.55, 7.37], [5.94, 7.71], [6.14, 8.16]])
LID_CL = np.array([[1.92, 7.78], [2.15, 7.61], [2.45, 7.44], [2.82, 7.28], [3.24, 7.16], [3.74, 7.08], [4.28, 7.06], [4.82, 7.11], [5.34, 7.21], [5.76, 7.33], [6.02, 7.42], [6.14, 7.46]])          # shut, calm
LID_JO = np.array([[1.94, 7.40], [2.16, 7.66], [2.46, 7.91], [2.84, 8.12], [3.28, 8.26], [3.78, 8.32], [4.30, 8.29], [4.82, 8.18], [5.31, 7.99], [5.72, 7.77], [5.99, 7.60], [6.12, 7.51]])          # shut, smiling
XP, HW = 3.95, 2.15                                 # middle and half width of the eye
def lid_shift(P, x):
    """what a mood does to the upper lid and its lash line: one shift and a small turn (lid: cm down, turn: > 0 outer end lower, < 0 inner end lower).  The corners give way less than the lid between them"""
    x = np.asarray(x, float); t = (x - 1.86) / 4.28; rise = smooth01(t, -.08, .34); e = (.24 + .76 * rise) * (1 - .52 * smooth01(t, .55, 1.04)); return (.26 * P.get('wide', 0.) - P.get('lid', 0.)) * e - P.get('turn', 0.) * (x - XP) / HW * (.45 + .55 * rise)
def lids(P):
    """front-view upper / lower lid curves (inner->outer canthus) for expression params P."""
    up, lo = LID_UP, LID_LO; b, j, w, q = (P.get(k, 0.) for k in ('blink', 'joy', 'wide', 'squint')); tu = (up[:, 0] - up[0, 0]) / np.ptp(up[:, 0]); tl = (lo[:, 0] - lo[0, 0]) / np.ptp(lo[:, 0]); sl = np.sin(np.pi * tl)
    d = lid_shift(P, up[:, 0]); zu = up[:, 1] + d; zl = lo[:, 1] - w * .14 * sl + q * .46 * sl ** .8 * (1 - b) * (1 - j) + d[0] * (1 - smooth01(tl, 0, .22)) + d[-1] * smooth01(tl, .72, 1.)
    mixl = lambda x, z: (np.c_[x, z] * (1 - b) + LID_CL * b) * (1 - j) + LID_JO * j
    return mixl(up[:, 0], zu), mixl(lo[:, 0], zl)
MZ = 3.32          # height of the closed mouth line
def mouth_lines(P):
    """upper and lower lip contact lines from centre to corner."""
    sm, op, ou, up = (P.get(k, 0.) for k in ('smile', 'open', 'ou', 'mup')); w = 1.62 + P.get('mw', 0.) + .10 * max(sm, 0.); f = np.array([0, .25, .5, .72, .88, 1.]); fl = 1 - min(1., abs(sm) * .75 + op * 3)
    wv = P.get('wave', 0.); fl *= 1 - min(1., abs(wv)); z = MZ + up + .14 * smooth01(f, .74, 1.) * fl + sm * (.36 * f ** 2.1 - .06) + wv * (.13 * np.cos(2 * np.pi * np.minimum(f / .92, 1.)) * (1 - .5 * f) - .03);          # wave: < 0 cat mouth, > 0 wobbling line
    H = 1.40 * op; bowl = np.clip(1 - f ** 2.5, 0, 1) ** .60; rnd = np.clip(1 - f ** 2, 0, 1) ** .5; zc = MZ + up - .10 * op
    zu = (z + op * .20 * (1 - f ** 2)) * (1 - ou) + (zc + .46 * H * rnd) * ou; zl = (z - H * bowl) * (1 - ou) + (zc - .54 * H * rnd) * ou; zl[-1] = zu[-1]
    return np.c_[f * w, zu], np.c_[f * w, zl]

# ------------------------------------------------------------------ topology (half, x>=0)
CN, CE, CS, CB = 4, 8, 4, 5                 # columns: centre->eye, eye, eye->ear, ear->back; together as many as the edge loop at the root of the neck in body.py
RF, RE, RM, RMO, RC = 4, 4, 4, 2, 4         # rows: forehead, eye, mid-face, mouth, chin
NF = CN + CE + CS; NC = NF + CB
R4, R8, R12, R14, R17 = RF, RF + RE, RF + RE + RM, RF + RE + RM + RMO, RF + RE + RM + RMO + RC
UNDER = 4                                   # rows under the jaw line; the last one is the ring, hidden in the shade of the chin, where the skin of the body takes over (body.skin_cage)
CROWN = 3
MC = 5                                      # mouth hole columns

class Topo: pass
def topology():
    T = Topo(); nid = 0; T.g = {}
    for j in range(R17 + 1 + UNDER):
        for i in range(NC + 1):
            if R4 < j < R8 and CN < i < CN + CE: continue
            if R12 < j < R14 and i < MC: continue
            T.g[j, i] = nid; nid += 1
    T.crown = np.zeros((CROWN, NC + 1), int)
    for k in range(CROWN):
        for i in range(NC + 1): T.crown[k, i] = nid; nid += 1
    T.pole = nid; nid += 1
    g = T.g
    c0, c1 = CN, CN + CE; rm = (R4 + R8) // 2
    ring = [(rm - k, c0) for k in range(0, rm - R4)] + [(R4, i) for i in range(c0, c1)] + [(j, c1) for j in range(R4, R8)] + [(R8, i) for i in range(c1, c0, -1)] + [(j, c0) for j in range(R8, rm, -1)]
    T.E = [[g[p] for p in ring]]; n = len(ring); assert n == 24
    T.NE = 6                                  # inner rings: E3', E2, E1, E0, E0i, E0ii
    for k in range(T.NE): T.E.append(list(range(nid, nid + n))); nid += n
    mring = [(R12, i) for i in range(0, MC + 1)] + [(j, MC) for j in range(R12 + 1, R14)] + [(R14, i) for i in range(MC, -1, -1)]
    T.M = [[g[p] for p in mring]]; m = len(mring); T.m = m; assert m == 13
    T.NM = 8                                  # M2, M1b, M1, M05, M0, M0i, bag1, bag2
    for k in range(T.NM): T.M.append(list(range(nid, nid + m))); nid += m
    T.bagc = list(range(nid, nid + 3)); nid += 0
    F = []
    for (j, i) in g:
        if all(p in g for p in ((j, i + 1), (j + 1, i), (j + 1, i + 1))):
            if R4 <= j < R8 and c0 <= i < c1: continue
            if R12 <= j < R14 and i < MC: continue
            F.append((g[j, i], g[j + 1, i], g[j + 1, i + 1], g[j, i + 1]))
    up = [T.crown[0, i] for i in range(NC + 1)]
    for i in range(NC): F.append((up[i], g[0, i], g[0, i + 1], up[i + 1]))
    for k in range(CROWN - 1):
        for i in range(NC): F.append((T.crown[k + 1, i], T.crown[k, i], T.crown[k, i + 1], T.crown[k + 1, i + 1]))
    for i in range(NC): F.append((T.pole, T.crown[-1, i], T.crown[-1, i + 1]))
    for a, b in zip(T.E[:-1], T.E[1:]):
        for k in range(n): F.append((a[k], b[k], b[(k + 1) % n], a[(k + 1) % n]))
    for a, b in zip(T.M[:-1], T.M[1:]):
        for k in range(m - 1): F.append((a[k], b[k], b[k + 1], a[k + 1]))
    # close mouth bag: last ring zipped top to bottom
    L = T.M[-1]
    for k in range(m // 2 - 1): F.append((L[k], L[m - 1 - k], L[m - 2 - k], L[k + 1]))
    F.append((L[m // 2 - 1], L[m // 2 + 1], L[m // 2]))
    T.n = nid; T.F = F
    T.center = [g[j, 0] for j in range(R17 + 1 + UNDER) if (j, 0) in g] + [int(T.crown[k, 0]) for k in range(CROWN)] + [T.pole] + [r[0] for r in T.M[1:]] + [r[-1] for r in T.M[1:]]
    T.back = [g[j, NC] for j in range(R17 + 1 + UNDER)] + [int(T.crown[k, NC]) for k in range(CROWN)]
    return T
TP = topology()

# ------------------------------------------------------------------ jaw line
_zj = np.r_[np.linspace(0, .5, 60) ** 2, np.linspace(.26, 3.84, 120)] - .24
_js = Curve(np.c_[fW(_zj), fDJ(_zj), _zj], kind='lin', n=2000)
JAW_T = np.linspace(0, 1, NF + 1) ** 1.12

PRM = dict(nose=1., socket=.27, cheek=.20, lip=.72)
fNA = cub([3.5, 4.0, 4.4, 4.7, 5.0, 5.25, 5.5, 5.78, 6.1, 6.5, 7.0, 7.6, 8.3, 9.0], [0, .10, .20, .36, .70, 1.10, 1.30, 1.10, .70, .38, .19, .10, .03, 0], bc='clamped')          # button tip with a short underside; a faint ridge runs on to the upper lip
fNS = pch([3.5, 4.4, 4.8, 5.3, 6.0, 6.9, 7.8, 9.0], [.55, .55, .60, .60, .52, .50, .60, .8])
def nose(x, z): return fNA(z) * np.exp(-np.abs(np.abs(x) / fNS(z)) ** 1.55)
fSZ = pch([4.6, 5.3, 6.0, 6.8, 7.6, 8.4, 9.3, 10.2, 11.3], [0, .06, .28, .66, .94, 1., .62, .22, 0])      # long, soft hand-over from socket to cheek
fCK = pch([1.2, 2.0, 2.9, 3.8, 4.6, 5.6, 6.6, 7.8], [0, .26, .72, 1., .96, .66, .28, 0])                          # cheek flesh: fullest low on the face
def features(x, z):
    a = PRM
    sx = np.where(x < 3.85, np.exp(-np.abs((x - 3.85) / 2.72) ** 4.5), np.exp(-np.abs((x - 3.85) / 3.15) ** 3.2))
    s = sx * fSZ(z)
    sulc = np.exp(-np.abs(x / 1.25) ** 2.4 - ((z - MZ + .78) / .42) ** 2)
    ck = fCK(z) * np.exp(-np.abs((x - 3.7) / 2.75) ** 2.4)
    muz = np.exp(-(np.abs(x) / 1.72) ** 2.8 - ((z - MZ - .32) / .82) ** 2)
    return a['nose'] * nose(x, z) - a['socket'] * s + a['cheek'] * ck + .15 * muz - .07 * sulc

def ring_offset(C, dist):
    """offset closed 2D polyline C outward by dist (array or scalar) using smoothed normals.
    C runs clockwise in the front view, so the left side of the path is outside, also when the eye is shut and the loop has no area."""
    n = len(C); t = np.roll(C, -1, 0) - np.roll(C, 1, 0); t = normalize(t); N = np.c_[-t[:, 1], t[:, 0]]
    for _ in range(2): N = normalize(.5 * N + .25 * np.roll(N, 1, 0) + .25 * np.roll(N, -1, 0))
    return C + N * np.reshape(dist, (-1, 1))

# ------------------------------------------------------------------ neck, head-local (the lower half belongs to the body)
def ring_phi(): return np.r_[np.linspace(0, 1, NF + 1) ** .95 * np.radians(100), np.radians(100) + np.linspace(0, 1, CB + 1)[1:] * np.radians(80)]
def neck(z, ph):
    """slim oval section leaning forward a little towards the jaw"""
    rx = np.interp(z, [-3, -1, 0, 1.5, 3], [2.56, 2.54, 2.54, 2.60, 2.78]); ry = np.interp(z, [-3, -1, 0, 1.5, 3], [2.80, 2.80, 2.82, 2.95, 3.15]); cd = np.interp(z, [-3, -1, 1, 3], [-8.72, -8.50, -8.35, -8.35]); sx, cy = np.sin(ph), np.cos(ph); return np.stack([rx * np.sign(sx) * np.abs(sx) ** .95, cd + ry * cy, z], -1)
def neck_ring():
    """cage points of the ring (left half, front to back) and of the row above it, for the body"""
    V, _ = cage({}); g = TP.g; return V[[g[R17 + UNDER, i] for i in range(NC + 1)]], V[[g[R17 + UNDER - 1, i] for i in range(NC + 1)]]

def cage(P=None):
    P = P or {}; T = TP; g = T.g; uz = {}; add = np.zeros(T.n); jd = P.get('jaw', 0.)
    # ---- eye rings, front view
    ring0 = lambda Q: (lambda U, L, s: np.r_[Curve(U)(s), Curve(L)(s[::-1][1:-1])])(*lids(Q), np.linspace(0, 1, 13))
    s = np.linspace(0, 1, 13); C0 = ring0(P); Cn = ring0({}); k = np.arange(24); upm = np.r_[np.sin(np.pi * s), -np.sin(np.pi * s[1:-1])]
    upw = np.clip(upm, 0, 1); low = np.clip(-upm, 0, 1); inn = np.exp(-(np.minimum(k, 24 - k) / 2.6) ** 2); isl = (k > 12)[:, None];
    lap = max(P.get('blink', 0.), P.get('joy', 0.)); C0 = C0 + np.c_[np.zeros(24), (-.085 * upw ** .5 + .055 * low ** .5) * lap]          # shut lids overlap, or the subdivision leaves a slit
    un = lambda C: np.c_[u_of_x(np.clip(C[:, 0], 0, 7.0), C[:, 1]), C[:, 1]]; N_, S_ = un(Cn), un(C0); fol = lambda C, u, l: C + (S_ - N_) * np.where(isl, l, u)
    rings = {4: S_, 3: fol(ring_offset(N_, (.19 + .07 * upw) * (1 - .22 * inn)), .95, .50), 2: fol(ring_offset(N_, (.50 + .12 * upw) * (1 - .36 * inn)), .66, .14), 1: fol(ring_offset(N_, (.92 + .16 * upw) * (1 - .45 * inn)), .26, .0)}
    for r, C in rings.items():
        for a, idx in enumerate(T.E[r]): uz[idx] = (C[a, 0], C[a, 1])
    eyec = C0.mean(0)
    # ---- mouth rings
    U, L = mouth_lines(P); ku = Curve(U)(np.linspace(0, 1, 7)); kl = Curve(L)(np.linspace(0, 1, 7)); M0 = np.r_[ku, kl[::-1][1:]]; f = np.r_[np.linspace(0, 1, 7), np.linspace(0, 1, 7)[::-1][1:]]
    sg = np.r_[np.ones(6), 0, -np.ones(6)]; fc = 1 - f ** 2.4
    upd = lambda a, b: np.where(sg > 0, a, b)
    shut = 1 - np.clip(P.get('open', 0.) * 6, 0, 1); M0 = M0 - np.c_[np.zeros(13), np.where(sg > 0, .085, -.035) * shut * (1 - f ** 6) * (sg != 0)]
    M1 = M0 + np.c_[.10 * f ** 3, sg * fc * upd(.24, .30)]; M1[0, 1] -= .035
    M05 = M0 + np.c_[.04 * f ** 3, sg * fc * upd(.13, .16)]
    op = P.get('open', 0.); M1b = M0 + np.c_[.22 * f ** 2, sg * fc * upd(.46, .56 - .14 * op)]
    M2 = M0 + np.c_[.52 * f ** 1.6, sg * upd(.78, .90 - .34 * op) * (1 - f ** 3.) ** .8]
    for r, C in ((1, M2), (2, M1b), (3, M1), (4, M05), (5, M0)):
        u = u_of_x(np.clip(C[:, 0], 0, 6), C[:, 1])
        for a, idx in enumerate(T.M[r]): uz[idx] = (u[a], C[a, 1])
    # ---- centre line, nose patch, boundaries
    zc = np.r_[np.linspace(16.8, 10.85, 5), 9.9, 8.95, 8.0, 7.0, 6.12, 5.46, 4.92, 4.42]
    for j, z in enumerate(zc): uz[g[j, 0]] = (0., z)
    zb = M2[-1, 1] - .11
    for q, t in enumerate((0, .30, .58, .86, 1.)): uz[g[R14 + q, 0]] = (0., zb + (-.24 - zb) * t)
    for (j, xs, zs) in ((R8, (.30, .62, .98), (6.97, 6.90, 6.76)), (R8 + 1, (.27, .58, .98), (6.07, 5.97, 5.82)), (R8 + 2, (.24, .55, .98), (5.40, 5.27, 5.10)), (R8 + 3, (.27, .60, 1.0), (4.90, 4.86, 4.74))):
        for i, (x, z) in enumerate(zip(xs, zs)): uz[g[j, i + 1]] = (float(u_of_x(x, z)[0]), z)
    # nose-bridge columns between the centre line and the inner canthus: 8 even cells, no pinched loops
    for j, x4, z4 in ((R4, 1.36, 10.72), (R4 + 1, 1.10, 9.72), (R4 + 2, .90, 8.34), (R4 + 3, 1.02, 7.22), (R8, 1.30, 6.36)):
        for i in range(1, CN + 1):
            if (R8 == j) and i < CN: continue
            t = i / CN; uz[g[j, i]] = (float(u_of_x(x4 * t, zc[j] + (z4 - zc[j]) * t ** 2)[0]), zc[j] + (z4 - zc[j]) * t ** 2)
    J = _js(JAW_T); 
    for i in range(1, NF + 1): uz[g[R17, i]] = (float(u_ear(J[i, 2])[0]), J[i, 2])
    zs = np.interp(np.arange(R17 + 1), [0, R4, R8, R12, R14, R17], [16.8, 11.6, 7.9, 5.4, 4.6, 3.6])
    for j in range(R17): uz[g[j, NF]] = (float(u_ear(zs[j])[0]), zs[j])
    for i in range(1, NF): t = i / NF; uz[g[0, i]] = (float(u_ear(16.8)[0]) * t, 16.8)
    # ---- relax everything else in the unrolled (u,z) domain
    front = [g[p] for p in g if p[0] <= R17 and p[1] <= NF]; fs = set(front) | set(sum(T.E[:5], [])) | set(sum(T.M[:6], []))
    Fsub = [f for f in T.F if all(v in fs for v in f)]
    nbr = neighbours(Fsub, T.n); lay = relax_solve(T.n, nbr, uz)
    idx = np.array(sorted(fs)); u, z = lay[idx, 0], lay[idx, 1]
    X = np.zeros(T.n); D = np.zeros(T.n); Z = np.zeros(T.n)
    x, d = surf(u, z); X[idx], D[idx], Z[idx] = x, d, z; D[idx] += features(x, z)
    tip = g[R8 + 2, 0]; D[tip] += .20; Z[tip] += .05; D[g[R8 + 2, 1]] += .05            # tip pre-compensation (subdivision shaves it off)
    UVP = lay.copy(); Z[idx] -= jd * (1 - smooth01(z, .9, 3.3)) * smooth01(d, -8.5, -4.5)          # the jaw opens: chin and lower lip sink together
    # ---- ring depth sculpting
    E = T.E
    b = max(P.get('blink', 0.), P.get('joy', 0.))
    bul = b * np.abs(upm) ** .5; D[E[4]] += .16 * upw - .03 * low + .17 * bul; D[E[3]] += .17 * upw + .16 * bul; D[E[2]] += .06 * upw + .08 * bul          # the eyeball shows as a soft bulge under shut lids
    ce = np.array([X[E[4]].mean(), Z[E[4]].mean()])
    for r, back, out in ((5, .20, .03), (6, .62, .30)):
        C = ring_offset(np.c_[X[E[4]], Z[E[4]]], out * (1 - .6 * b)); X[E[r]] = C[:, 0]; Z[E[r]] = C[:, 1]; D[E[r]] = D[E[4]] - back
        UVP[E[r], 0] = UVP[E[4], 0].mean() + (UVP[E[4], 0] - UVP[E[4], 0].mean()) * (1 - .10 * (r - 4)); UVP[E[r], 1] = UVP[E[4], 1].mean() + (UVP[E[4], 1] - UVP[E[4], 1].mean()) * (1 - .12 * (r - 4))
    M = T.M; lp = PRM['lip']; A = np.array
    D[M[5]] += lp * (upd(.14, -.10) * fc - .07 * f ** 4); D[M[4]] += lp * fc * upd(.29, .10); D[M[3]] += lp * fc * upd(.25, .22); D[M[2]] += lp * fc * upd(.10, .12) - .05 * f ** 6; D[M[1]] += lp * fc * upd(.0, -.05)
    for r, dz, back, xs in ((6, .05, .34, .98), (7, .45, 1.1, 1.05), (8, .55, 2.6, .92)):
        X[M[r]] = X[M[5]] * xs; Z[M[r]] = Z[M[5]] + sg * dz * (1 - f ** 4 * .7) * (1 if r > 6 else P.get('open', 0.) * .0 - .3); D[M[r]] = D[M[5]] - back
        UVP[M[r], 0] = UVP[M[5], 0] * (1 - .05 * (r - 5)); UVP[M[r], 1] = UVP[M[5], 1] - sg * .0
    # ---- back of head
    for j in range(R17 + 1):
        z0 = Z[g[j, NF]]
        for a in range(1, CB + 1):
            t = a / CB; zz = z0; ua, ub = u_ear(zz)[0], u_back(zz)[0]; uu = ua + (ub - ua) * t; xx, dd = surf(uu, zz); q = g[j, NF + a]; X[q], D[q], Z[q] = xx[0], dd[0], zz; UVP[q] = (uu, zz)
    # ---- crown
    for k in range(CROWN):
        zz = [18.1, 19.5, 20.35][k]; ua, ub = u_ear(zz)[0], u_back(zz)[0]
        for i in range(NC + 1):
            uu = ua * i / NF if i <= NF else ua + (ub - ua) * (i - NF) / CB
            xx, dd = surf(uu, zz); q = T.crown[k, i]; X[q], D[q], Z[q] = xx[0], dd[0], zz; UVP[q] = (uu * u_ear(16.8)[0] / ua, zz)
    X[T.pole], D[T.pole], Z[T.pole] = 0, -8.5, 20.7; UVP[T.pole] = (0, 20.7)
    # ---- under the jaw: loft from the jaw / nape line to the ring at the top of the neck
    phi = ring_phi(); ph_ = np.degrees(phi); zt = np.interp(ph_, [0, 40, 100, 140, 180], [1.45, 1.6, 2.1, 2.4, 2.5]); zr = np.interp(ph_, [0, 45, 100, 140, 180], [-1.15, -.95, -.35, -.25, -.25]); at = lambda q: np.array([X[q], D[q], Z[q]])
    for i in range(NC + 1):
        p0 = at(g[R17, i]); ph = phi[i]; n1 = neck(zt[i] - .75, ph); e = neck(zr[i], ph); inn = neck(zt[i], ph); w = float(smooth01(i, NF - 3.5, NF + 1.5)); Q = 0
        if w < 1:           # travel inward first, then roll down into the neck
            k = min(i / NF, 1.); p1 = p0 + (inn - p0) * .30 + np.array([0, 0, .06 * (1 - k) - .24 * np.sin(np.pi * k)]); p2 = p0 + (inn - p0) * .80 + np.array([0, 0, -.04]); cv = Curve(np.array([p0, p1, p2, n1 + (0, 0, .1), e]), kind='pchip'); Q = Q + (1 - w) * cv(np.array([0, .215, .47, .775, 1.]))
        if w > 0:           # behind the ear: leave the skull in the direction it already has and flow into the neck
            t0 = p0 - at(g[R17 - 1, i]); t0 = t0 / max(-t0[2], .2); L = np.linalg.norm(e - p0); q = np.linspace(0, 1, 9)[:, None]; m0, m1 = normalize(t0) * L * 1.15, np.array([0, 0, -1.]) * L * .95; H = p0 * (2 * q ** 3 - 3 * q ** 2 + 1) + m0 * (q ** 3 - 2 * q ** 2 + q) + e * (-2 * q ** 3 + 3 * q ** 2) + m1 * (q ** 3 - q ** 2); cv = Curve(H, kind='pchip'); Q = Q + w * cv(np.linspace(0, 1, UNDER + 1))
        for q in range(1, UNDER + 1):
            v = g[R17 + q, i]; X[v], D[v], Z[v] = Q[q]; UVP[v] = (UVP[g[R17, i], 0] * (1 - .30 * q / UNDER), Z[g[R17, i]] * (1 - q / UNDER) - q / UNDER * cv.len * .8)
    G = np.array([[g[j, i] for i in range(NF + 1, NC + 1)] for j in range(R12, R17 + UNDER)]); m = np.zeros((len(G), 1)); m[1:-1, 0] = np.sin(np.linspace(0, np.pi, len(G)))[1:-1]
    for _ in range(12):          # no shelf where the skull rows end and the neck rows begin
        for A_ in (X, D, Z): v = A_[G]; v[1:-1] += .5 * m[1:-1] * (.5 * (v[:-2] + v[2:]) - v[1:-1]); A_[G] = v
    G = np.array([[g[R17 + q, i] for i in range(NC + 1)] for q in range(1, UNDER)]); wi = np.exp(-((np.arange(NC + 1) - NF - .5) / 3.6) ** 4)[None] * np.interp(np.arange(1, UNDER), [1, 2, 3], [.35, .8, 1.])[:, None]
    def hull(x, d):          # outer hull of one half ring as seen from the neck axis: the hollow behind the jaw becomes a flat, soft transition
        c = d.mean(); an = np.arctan2(x, d - c); r = np.hypot(x, d - c); o = np.argsort(an); an, r = an[o], r[o]; px, pd = r * np.sin(an), r * np.cos(an); H = []
        for p in zip(px, pd):
            while len(H) > 1 and (H[-1][0] - H[-2][0]) * (p[1] - H[-2][1]) - (H[-1][1] - H[-2][1]) * (p[0] - H[-2][0]) > 0: H.pop()
            H.append(p)
        H = np.array(H); ha, hr = np.arctan2(H[:, 0], H[:, 1]), 0; out = np.zeros(len(x)); a0 = np.arctan2(x, d - c)
        for k, a in enumerate(a0): j = int(np.clip(np.searchsorted(ha, a) - 1, 0, len(H) - 2)); p, q = H[j], H[j + 1]; e = q - p; u = np.array([np.sin(a), np.cos(a)]); den = u[0] * e[1] - u[1] * e[0]; out[k] = (p[0] * e[1] - p[1] * e[0]) / den if abs(den) > 1e-9 else np.hypot(*p)
        return c, a0, out
    for r_ in range(len(G)):
        v = G[r_]; c, an, R_ = hull(X[v], D[v]); r0 = np.hypot(X[v], D[v] - c); r1 = r0 + (np.maximum(R_, r0) - r0) * .85 * wi[r_]; X[v] = r1 * np.sin(an); D[v] = c + r1 * np.cos(an)
    for _ in range(26):
        for A_ in (X, D, Z): v = A_[G]; e = v.copy(); e[:, 1:-1] += .5 * wi[:, 1:-1] * (.5 * (v[:, :-2] + v[:, 2:]) - v[:, 1:-1]); u = np.vstack([A_[[g[R17, i] for i in range(NC + 1)]][None], e, A_[[g[R17 + UNDER, i] for i in range(NC + 1)]][None]]); e += .30 * wi * (.5 * (u[:-2] + u[2:]) - e); A_[G] = e
    pf = P.get('puff', 0.); w = pf * np.exp(-((X - 5.2) / 2.3) ** 2 - ((Z - 3.75) / 1.6) ** 2) * smooth01(D, .5, 3.5); X += .46 * w; D += .26 * w          # blown-up cheeks
    X[T.center] = 0; X[T.back] = 0; X[X < 1e-4] = 0
    return np.c_[X, -D, Z], UVP

MOUTH_PATCH = np.array([0., 40.])           # (u, z) of the texture patch used by the mouth lining: far above the crown (20.7), so the painter meets it nowhere on the head
def soft_normals(P2, F2, uz2, V2, jaw):
    """P2: vertices, uz2: unrolled coords (u signed), returns custom normals: face front from the smooth base volume, blended back to the true surface at ears, neck and below the jaw line (jaw: its unrolled height per vertex)."""
    u, z = np.abs(uz2[:, 0]), uz2[:, 1]; x, d = surf(u, np.clip(z, -.05, 20.6)); B = np.c_[x * np.sign(uz2[:, 0] + 1e-9), -d, np.clip(z, -.05, 20.6)]; N = vnormals(P2, F2); S = np.c_[P2[:, 0] / 8.4 ** 2, (P2[:, 1] - 7.6) / 9.6 ** 2, (P2[:, 2] - 9.6) / 12.5 ** 2]; S = normalize(S)
    from scipy import sparse
    nb = neighbours(F2, len(P2)); r = np.repeat(np.arange(len(P2)), [len(q) for q in nb]); c = np.concatenate([np.fromiter(q, int) for q in nb]); A = sparse.csr_matrix((np.ones(len(r)), (r, c)), shape=(len(P2),) * 2); A = sparse.diags(1 / np.maximum(np.asarray(A.sum(1)).ravel(), 1)) @ A
    G = normalize(S * .75 + N * .25)
    for _ in range(40): G = normalize(.5 * G + .5 * (A @ G))
    k = (1 - smooth01(z - jaw, .4, 3.2))[:, None] * smooth01(np.abs(uz2[:, :1]), .5, 3.); G = normalize(G + k * np.array([0, -.35, .40]))          # just above the jaw line the smooth face does not turn down yet: light and shade part at the line, not in a blurred zone beside it
    w = smooth01(z - jaw, -1.3, -.45) * smooth01(-P2[:, 1], -9.0, -5.5) * (1 - smooth01(z, 18.8, 20.3)); tip = np.exp(-(P2[:, 0] / .75) ** 2 - ((z - 5.45) / .75) ** 2) * .35; lip = 0.
    mo = np.exp(-(P2[:, 0] / 2.2) ** 4 - ((z - MZ - .02) / .95) ** 4)          # the closed mouth is a drawn line: no lip shading
    w = (w * (1 - tip - lip) * (.94 + .06 * mo))[:, None]; return normalize(G * w + N * (1 - w))

def full(Vh, F=None):
    """mirror half cage -> full; returns V, F, map arrays"""
    T = TP; F = F or T.F; n = len(Vh); onc = np.zeros(n, bool); onc[T.center] = True; onc[T.back] = True
    mir = np.arange(n); c = n
    for i in range(n):
        if not onc[i]: mir[i] = c; c += 1
    V = np.zeros((c, 3)); V[:n] = Vh; V[mir] = Vh * (-1, 1, 1); V[:n] = Vh
    F2 = list(F) + [tuple(int(mir[v]) for v in f[::-1]) for f in F]
    return V, F2, mir

if __name__ == '__main__':
    import sys
    from lib.show import show
    Vh, uv = cage({}); V, F, mir = full(Vh); M, F2, par = catmull_clark(F, len(V)); V2 = M @ V
    print('cage', len(V), len(F), 'L1', len(V2), len(F2), 'tris', sum(len(f) - 2 for f in F2))
    from lib.ras import sheet
    SP = paths.out(); A = [dict(name='head', V=V2, F=F2)]; ct = (0, 3, 9.5)
    sheet(A, [(0, 0), (35, 0), (60, 0), (90, 0), (30, 25), (30, -25)], SP + 'face_a.png', cols=3, w=520, h=600, center=ct, size=30)
    if 'w' in sys.argv: sheet(A, [(0, 0), (45, 0), (85, 0)], SP + 'face_w.png', w=620, h=720, center=(0, -3, 7), size=20, wireparts=[dict(V=V2, F=F2)])
