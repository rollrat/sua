"""Eye and mouth line work.  Everything is laid onto the finished face of the expression it belongs to, so lines never float or sink.  x >= 0 side (character's left), head-local cm: x lateral, -y forward, z up from the chin."""
import numpy as np
from scipy.interpolate import CubicSpline
from lib.core import *
import face as fc
R_EYE = 7.4
closed = lambda P: max(P.get('blink', 0.), P.get('joy', 0.))
class Skin:
    """front-view depth of a finished (subdivided) face"""
    def __init__(s, V, F):
        T = tris(F); Q = V[T]; m = (Q[:, :, 0].max(1) > -.2) & (Q[:, :, 0].min(1) < 8.) & (Q[:, :, 2].max(1) > .5) & (Q[:, :, 2].min(1) < 14.) & (Q[:, :, 1].min(1) < 8.); Q = Q[m]; s.a, s.b, s.c = Q[:, 0], Q[:, 1], Q[:, 2]; s.P = Q.reshape(-1, 3)
        s.ar = (s.b[:, 0] - s.a[:, 0]) * (s.c[:, 2] - s.a[:, 2]) - (s.b[:, 2] - s.a[:, 2]) * (s.c[:, 0] - s.a[:, 0]); k = np.abs(s.ar) > 1e-9; s.a, s.b, s.c, s.ar = s.a[k], s.b[k], s.c[k], s.ar[k]
    def __call__(s, x, z):
        x, z = np.atleast_1d(np.asarray(x, float)), np.atleast_1d(np.asarray(z, float)); X, Z = x[:, None], z[:, None]; a, b, c = s.a, s.b, s.c
        w0 = ((b[:, 0] - X) * (c[:, 2] - Z) - (b[:, 2] - Z) * (c[:, 0] - X)) / s.ar; w1 = ((c[:, 0] - X) * (a[:, 2] - Z) - (c[:, 2] - Z) * (a[:, 0] - X)) / s.ar; w2 = 1 - w0 - w1; ok = (w0 > -1e-6) & (w1 > -1e-6) & (w2 > -1e-6)
        y = np.where(ok, w0 * a[:, 1] + w1 * b[:, 1] + w2 * c[:, 1], 1e9).min(1); bad = np.nonzero(y > 1e8)[0]
        for i in bad: d = (s.P[:, 0] - x[i]) ** 2 + (s.P[:, 2] - z[i]) ** 2; j = np.argsort(d)[:12]; y[i] = s.P[j, 1].min()
        return y
def lid3d(V2, rim):
    """3D margins of the finished lids, inner -> outer canthus.  rim: vertex loop starting at the inner canthus, upper lid first"""
    R = V2[rim]; h = len(rim) // 2; return Curve(R[:h + 1], n=600), Curve(np.r_[R[:1], R[:h - 1:-1]], n=600)
TILT, GAP = (17., -6.), .10          # the iris looks almost straight ahead (degrees outward, up) instead of following the wrap of the face, so it keeps its size when the head turns
def frame(Vh0):
    """fixed eye frame from the neutral head: centre of the iris, centre of the large sphere it lies on, normal.  The sphere stays GAP behind the lid margin in front of the iris."""
    C = Vh0[fc.TP.E[4]]; a, e = np.radians(TILT); n = np.array([np.sin(a) * np.cos(e), -np.cos(a) * np.cos(e), np.sin(e)]); c = np.array([IRIS['c'][0], 0., IRIS['c'][1]]); o = c - n * R_EYE
    m = (C[:, 0] > 2.3) & (C[:, 0] < 5.05); y = on_sphere((c, o, n), C[m][:, [0, 2]])[:, 1]; d = np.array([0, float((C[m][:, 1] - y).max()) + GAP, 0]); return c + d, o + d, n
def on_sphere(fr, xz, off=0.):
    """project front-view points (x,z) onto the eye sphere (front side)."""
    _, o, _ = fr; R = R_EYE + off; dx, dz = xz[:, 0] - o[0], xz[:, 1] - o[2]; return np.c_[xz[:, 0], o[1] - np.sqrt(np.maximum(R * R - dx * dx - dz * dz, .01)), xz[:, 1]]
def disc(nr, ns):
    F = [(0, 1 + (k + 1) % ns, 1 + k) for k in range(ns)]
    for r in range(nr - 1):
        for k in range(ns): a, b = 1 + r * ns + k, 1 + r * ns + (k + 1) % ns; F.append((a, b, b + ns, a + ns))
    return F
IRIS = dict(c=(3.665, 8.355), rx=1.25, rz=1.13)
def sclera(P, UL, fr, UC, back=0.):
    """white of the eye: a shallow bowl that runs from the lid margin back behind the iris; back: how far an expression moves the iris in, the white keeps its distance"""
    def grow(a, b, sg):          # where an expression opens the lids wider than the neutral ones, the white follows, so nobody looks into the head
        def f(s): p, q = a(s), b(s); return p + (q - p) * smooth01(sg * (q - p)[..., 2:], 0., .06)
        return f
    U, L = grow(UL[0], UC[0], 1.), grow(UL[1], UC[1], -1.); s = np.array([0, .06, .135, .22, .31, .40, .49, .58, .665, .74, .805, .86, .905, .94, .968, .988, 1.]); C3 = np.r_[U(s), L(s[::-1][1:-1])]; C = C3[:, [0, 2]]; c = C.mean(0); n = len(C); rr = (0., .22, .44, .66, .84, 1., 1.22); out = [c[None]]
    ext = 1 - .92 * smooth01(C[:, 0], 4.6, 5.9)[:, None]                       # the ball must not surface at the temple
    for r in rr[1:]: out.append(c + (C - c) * (r if r <= 1 else 1 + (r - 1) * ext))
    X = np.concatenate(out); q = np.linspace(0, 1, 120); u, l = U(q), L(q); yu, zu = (np.interp(X[:, 0], u[:, 0], u[:, h]) for h in (1, 2)); yl, zl = (np.interp(X[:, 0], l[:, 0], l[:, h]) for h in (1, 2)); t = np.clip((X[:, 1] - zl) / np.maximum(zu - zl, .05), 0, 1)
    r = np.r_[0., np.repeat(rr[1:], n)]; lid = yl + (yu - yl) * t + .13 + .9 * np.maximum(r - 1, 0); ir = on_sphere(fr, X)[:, 1] + .05 + back; k = .06; y = np.logaddexp(lid / k, ir / k) * k
    k = np.r_[0., np.tile(smooth01(C[:, 0], 4.6, 5.9), len(rr) - 1)] * smooth01(r, .6, 1.); return np.c_[X[:, 0], y + .55 * k * closed(P), X[:, 1]], disc(len(rr) - 1, n)
def iris(fr, off=.025, sc=1.0, c=None, shift=(0, 0)):
    c = np.array(c or IRIS['c']) + shift; a = np.linspace(0, 2 * np.pi, 41)[:-1]; pts = [c[None]]; uv = [np.array([[.5, .5]])]
    for r in (.33, .66, 1.):
        q = np.c_[np.cos(a) * IRIS['rx'], np.sin(a) * IRIS['rz']] * r * sc; pts.append(c + q); uv.append(.5 + .5 * r * np.c_[np.cos(a), np.sin(a)])
    F = disc(3, 40); F = [f[::-1] for f in F]; UV = np.concatenate(uv); return on_sphere(fr, np.concatenate(pts), off), F, [UV[list(f)] for f in F]
# ------------------------------------------------------------------ upper lash line, traced from the drawing: hugs the lid over the iris, then leaves it and runs on outward, slightly falling, into one short flick
LASH = np.array([[1.80, 8.22], [2.10, 8.44], [2.42, 8.72], [2.80, 8.98], [3.22, 9.14], [3.72, 9.21], [4.26, 9.17], [4.80, 9.05], [5.38, 8.97], [5.93, 8.89], [6.38, 8.76], [6.74, 8.62], [7.05, 8.69]])
TH_O = [.02, .17, .21, .21, .24, .29, .36, .42, .45, .43, .33, .21, .0]; TH_B = [.02, .10, .16, .20, .24, .27, .29, .30, .30, .27, .21, .12, .0]; TH_J = [.03, .11, .17, .22, .26, .28, .29, .29, .27, .24, .18, .10, .0]          # half thickness is never lost: the shut line is as heavy as the open one
PR = [.01, .03, .06, .10, .15, .20, .24, .27, .29, .25, .14, .05, .0]
TH_S = [.16, .44, .48, .31, .12, .04, .012, .012, .012, .012, .012, .012, .0]              # soft shade above the line, only while the eye is open
NL = 8                                                                             # stations bound to the lid; the rest is bound to the outer corner
def lash_frame(U0):
    """offsets of the traced line from the neutral lid: (lid parameter, offset) for the bound part, offsets from the corner for the free part"""
    s = np.linspace(0, 1, 401); X = U0(s)[:, 0]; k = np.array([s[np.argmin(np.abs(X - x))] for x in LASH[:NL, 0]]); k[0] = 0.; q = U0(k)[:, [0, 2]]; c = U0(1.); return k, LASH[:NL] - q, LASH[NL:] - c[[0, 2]]
def lash_path(P, UL, UL0, skin):
    """13 stations of the lower edge of the lash line (3D), thickness and forward reach"""
    U, _ = UL; k, d1, d2 = lash_frame(UL0[0]); b, j = P.get('blink', 0.), P.get('joy', 0.); cb = b + j; c = U(1.); A = U(k) + np.c_[d1[:, 0], np.zeros(NL), d1[:, 1]]
    o = c + np.c_[d2[:, 0], np.zeros(5), d2[:, 1]]; o[:, 2] += fc.lid_shift(P, LASH[NL:, 0]) - fc.lid_shift(P, 6.14); o[:2, 1] = skin(o[:2, 0], o[:2, 1 + 1]) - .02; o[2:, 1] = c[1] + np.array([.16, .58, .98])
    fl = np.array([[.19, .14, .06], [.42, .40, .09], [.70, .80, .07]]) * (1 - j) + np.array([[.15, .12, -.11], [.33, .30, -.22], [.54, .56, -.30]]) * j; s = np.r_[U(np.linspace(0, .985, 10)), c + fl]
    Q = np.r_[A, o] * (1 - cb) + s * cb; th = np.array(TH_O) * (1 - cb) + np.array(TH_B) * b + np.array(TH_J) * j; pr = np.array(PR) * (1 - .45 * cb); return Q, th, pr
def upper_lash(P, UL, UL0, skin, n=46):
    Q, th, pr = lash_path(P, UL, UL0, skin); cb = closed(P); k = np.arange(13.); q = np.linspace(0, 12, n); R = CubicSpline(k, Q)(q); th = pch(k, th)(q); pr = pch(k, pr)(q); ts = pch(k, np.array(TH_S))(q) * (1 - cb); t = np.gradient(R[:, [0, 2]], axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True); up = np.c_[-t[:, 1], np.zeros(n), t[:, 0]]
    R = R - up * (th * .5 * cb)[:, None]; free = smooth01(q, 9.2, 10.4); T = R + up * th[:, None]; T[:, 1] = np.minimum(skin(T[:, 0], T[:, 2]) - .035, R[:, 1] + .30) * (1 - free) + (R[:, 1] + .02) * free
    S = R + up * (th + ts)[:, None]; S[:, 1] = np.minimum(skin(S[:, 0], S[:, 2]) - .03, R[:, 1] + .32) * (1 - free) + (R[:, 1] + .03) * free
    a = R + np.c_[np.zeros(n), np.full(n, .05), np.zeros(n)] - up * (.035 * np.minimum(q / 1.5, 1.) * (1 - q / 12))[:, None]; f = np.c_[np.zeros(n), -np.ones(n), np.zeros(n)]; bb = R + f * (pr + .02)[:, None] + up * (th * .08)[:, None]; mid = R + f * (pr * .74 + .03)[:, None] + up * (th * .60)[:, None]
    V = np.stack([a, bb, mid, T, S], 1); V[0] = V[0].mean(0); V[-1] = V[-1].mean(0); V = V.reshape(-1, 3); k = np.repeat(q, 5); k_ = k < 3.6; V[k_, 1] = np.minimum(V[k_, 1], skin(V[k_, 0], V[k_, 2]) - .03 * (1 - smooth01(k[k_], 2.4, 3.6)))          # the thin inner end lies on the skin
    F = [(i * 5 + h, (i + 1) * 5 + h, (i + 1) * 5 + h + 1, i * 5 + h + 1) for i in range(n - 1) for h in range(4)]
    return V, F
def wedge(P, UL, UL0, skin, n=19, k=8):
    """russet shade that fills the outer corner: from the rim of the white to the lash line above and to the falling line of the lower corner below"""
    U, L = UL; Q, th, _ = lash_path(P, UL, UL0, skin); o = 1 - closed(P); c = U(1.); c0 = UL0[0](1.); tk = np.array([0, .16, .32, .46, .58, .70, .84, 1.]); t = np.linspace(0, 1, n); up = lambda i, h: Q[i] + np.array([0, 0, h])
    I = np.array([U(.60), U(.79), U(.90), U(.97), c, L(.955), L(.915), L(.872)]); low = lambda x, z, q=None: (c - c0 if q is None else L(q) - UL0[1](q)) * (1, 0, 1) + np.array([x, c[1], z]); O = np.array([up(6, .09), up(8, .09), up(9, .10), up(11, .07), low(6.76, 8.50), low(6.52, 8.20, .955), low(6.27, 7.95, .915), low(6.05, 7.73, .872)])          # the lower end follows the lid itself, so it always runs out to a point
    O = I + (O - I) * o; I = CubicSpline(tk, I)(t); O = pch3(tk, O)(t); V = []; F = []
    for i in range(n):
        for j in range(k): v = (j / (k - 1)) ** 1.5; V.append(I[i] * (1 - v) + O[i] * v)
    V = np.array(V); v = np.tile(np.arange(k) / (k - 1), n); y = skin(V[:, 0], V[:, 2]) - .07 - .03 * smooth01(v, .35, .75); V[:, 1] = np.where(v == 0, V[:, 1] - .05, np.minimum(y, V[:, 1] + .6)); V[v == 0] -= normalize(O - I + 1e-9) * (1., .0, 1.) * (.12 + .16 * np.clip(P.get('turn', 0.) / .16, 0, 1) * smooth01(t, .45, .75))[:, None] * o
    for i in range(n - 1):
        for j in range(k - 1): F.append((i * k + j, i * k + j + 1, (i + 1) * k + j + 1, (i + 1) * k + j))
    m = len(V); b = V[::k] + np.array([0, .42, 0]); V = np.r_[V, b]; F += [(m + i, i * k, (i + 1) * k, m + i + 1) for i in range(n - 1)]
    return V, F
def pch3(x, Y): f = [pch(x, Y[:, h]) for h in range(3)]; return lambda t: np.stack([g(t) for g in f], -1)
def ribbon(X, Z, tu, td, skin, off=.03):
    """flat strip on the skin around a front-view line, tu above and td below it"""
    t = np.gradient(np.c_[X, Z], axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True) + 1e-9; n = np.c_[-t[:, 1], t[:, 0]]; A, B = np.c_[X, Z] + n * tu[:, None], np.c_[X, Z] - n * td[:, None]; V = np.stack([A, B], 1).reshape(-1, 2); y = skin(V[:, 0], V[:, 1]) - off; return np.c_[V[:, 0], y, V[:, 1]], [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(X) - 1)]
def lower_lash(P, UL, skin, n=30):
    """one fine line along the lower lid: a hair under the iris, a little stronger below the outer corner, gone before both ends"""
    _, L = UL; o = max(1 - 1.25 * closed(P), .02); s = np.linspace(.26, .95, n); R = L(s); h = pch([.26, .36, .50, .68, .80, .88, .95], [.0, .014, .024, .040, .044, .028, .0])(s) * (.25 + .75 * o); V, F = ribbon(R[:, 0], R[:, 2] - .016, np.full(n, .010), h, skin); V[::2, 1] = np.minimum(V[::2, 1], R[:, 1] - .02); return V, F
def mouth_line(P, V2, lip, skin, n=30):
    """ink line on the upper lip contact: pale in the middle, dark at the corners, with the short upward ticks of the drawing"""
    s = np.linspace(0, 1, n); R = Curve(V2[lip], n=500)(s); op = min(1., 3. * P.get('open', 0.)); up = pch([0, .08, .30, .60, .82, .93, 1.], [.026, .028, .036, .042, .046, .034, .004])(s) * (1 - .30 * op)
    R = R + np.array([0, 0, .018 * (1 - op)]) + np.array([.11 * (1 - op) + .05 * op, 0, .02 * op]) * (smooth01(s, .55, 1.) ** 1.5)[:, None]; V, F = ribbon(R[:, 0], R[:, 2], up, up, skin, .035); V[:, 1] = np.minimum(V[:, 1], np.repeat(R[:, 1], 2) - .035); return V, F
def crease(P, UL, UL0, skin, n=24):
    """fold above the lid: only its inner half is drawn; it stays on the brow bone and vanishes while the eye shuts"""
    x = np.linspace(1.96, 4.75, n); z = pch([1.96, 2.24, 2.48, 2.72, 3.0, 3.32, 3.66, 4.1, 4.75], [9.10, 9.24, 9.39, 9.51, 9.61, 9.67, 9.69, 9.67, 9.56])(x); o = 1 - closed(P); U, U0 = UL[0], UL0[0]; s = np.linspace(.03, .62, n); dz = (U(s) - U0(s))[:, 2]; z = z + dz * .30
    h = pch([1.96, 2.3, 2.8, 3.5, 4.1, 4.75], [.0, .034, .046, .042, .028, .0])(x) * (.02 + .98 * o ** 1.5); V, F = ribbon(x, z, h, h, skin, .055); V[:, 1] += .10 * (1 - o); return V, F
def head_depth(x, z):
    """depth of the neutral base surface (with features) at front-view points."""
    u = fc.u_of_x(np.asarray(x), np.asarray(z)); X, D = fc.surf(u, z); d = D + fc.features(X, z)
    upm = np.exp(-((np.asarray(z) - 9.7) / .7) ** 2) * np.exp(-((np.asarray(x) - 3.8) / 2.2) ** 4); return d + .16 * upm
def brow(P, skin, n=24):
    up, ang, sad = P.get('browup', 0), P.get('browang', 0), P.get('browsad', 0); x = np.linspace(1.85, 6.30, n); t = np.linspace(0, 1, n)
    z = pch([1.85, 2.6, 3.4, 4.0, 4.6, 5.2, 5.8, 6.3], [11.80, 11.84, 11.85, 11.78, 11.64, 11.47, 11.27, 11.06])(x); k = float(np.clip(ang, 0, 1.)); z = z + (10.22 + 1.20 * t + .16 * np.sin(np.pi * t) - z) * k + up * (.42 + .10 * np.sin(np.pi * t)) + sad * (.46 * (1 - t) ** 1.3 - .24 * t); x = x - k * .22 * (1 - t)          # angry: a nearly straight slash that comes down to the eye
    h = pch([0, .10, .45, .8, 1], [.030, .055, .062, .040, .006])(t) * (1 + P.get('browk', 0.) * (1 - .45 * t)); return ribbon(x, z, h, h, skin, .05)
def mirror(V, F): return V * (-1, 1, 1), [tuple(f[::-1]) for f in F]
