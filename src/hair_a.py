"""Hair A: hime cut as one smooth curtain.  A smooth dome radiating from the whorl continues into curtains that are draped over the clothed body with the cloth solver
and only then cut into locks from the bottom up.  Head-local axes: x lateral, d forward, z up (world y = -d)."""
import numpy as np, inspect
from scipy.interpolate import RectBivariateSpline
from lib.core import *
import skel as sk

DW, ZT = -6.9, 23.45                       # axis depth of the lower rows / crown height
D0, ZC, BH = -9.0, 11.0, ZT - 11.0         # centre of the crown ellipse
_z  = [-42., -30., -12., 0., 5., 8.5, 12., 14.]
_t = {k: pch(_z, v) for k, v in dict(Wm=[11.0, 11.0, 11.0, 10.85, 10.75, 10.6, 10.4, 10.2], Wb=[8.8, 8.8, 8.8, 8.8, 8.8, 8.8, 8.9, 9.0], Fm=[-1.7, -1.7, -1.7, -1.6, -1.35, -.9, .05, .72], Bk=[-19.0, -19.0, -19.0, -19.2, -19.8, -20.3, -20.55, -20.4]).items()}; _t['Fb'] = pch([5., 8.5, 9.35, 10., 12., 14.], [1.1, 1.36, 1.5, 1.64, 2.02, 2.24])
_se = lambda z, n: (1 - np.clip((np.asarray(z, float) - ZC) / BH, 0, 1) ** n) ** (1 / n)
def _bl(k, f): return lambda z: _t[k](np.minimum(z, 14.)) * (1 - smooth01(z, 12., 15.5)) + f(np.asarray(z, float)) * smooth01(z, 12., 15.5)
fWm = _bl('Wm', lambda z: 10.45 * _se(z, 2.08)); fWb = _bl('Wb', lambda z: 10.45 * _se(z, 2.08) - 1.2 * (1 - smooth01(z, 13.5, 19.5)))          # front silhouette, measured; the bangs hug the forehead
_ff = lambda z: D0 + 11.45 * _se(z, 2.25)
fFb = _bl('Fb', _ff); fFm = _bl('Fm', lambda z: _ff(z) - np.interp(z, [12., 14.1, 15.3, 16.4, 17.6, 18.8, 19.9, 21.1, 22.2], [1.97, 1.49, 1.09, .70, .37, .18, .08, .03, 0.])); fBk = _bl('Bk', lambda z: D0 - 11.6 * _se(z, 2.1))
DC = -8.6
axis = lambda z: DW + (D0 - DW) * smooth01(z, 13.5, 21.)              # the pole axis drifts back to the centre of the crown
PHI = np.arange(-180., 181., 1.)
def _ring(z, g):
    """plan curve radius around the pole axis for every PHI at height z."""
    W = float((fWb if g == 'bang' else fWm)(z)); f = float((fFb if g == 'bang' else fFm)(z)); b = float(fBk(z)); dc = min(DC + (D0 - DC) * float(smooth01(z, 12., 17.)), f - .02); ax = float(axis(z))
    a = np.linspace(0, np.pi, 721); s, c = np.sin(a), np.cos(a); nF, nB = 2.25 - .2 * float(smooth01(z, 15., 21.)), 2.12 - .08 * float(smooth01(z, 15., 21.))
    x = W * np.where(c >= 0, np.abs(s) ** (2 / nF), np.abs(s) ** (2 / nB)); d = np.where(c >= 0, dc + (f - dc) * np.abs(c) ** (2 / nF), dc - (dc - b) * np.abs(c) ** (2 / nB))
    an = np.degrees(np.arctan2(x, d - ax)); r = np.hypot(x, d - ax); an = np.maximum.accumulate(an); return np.interp(np.abs(PHI), an, r)
ZR = np.r_[ZT - 3e-5, 23.41, 23.30, 23.08, 22.72, 22.2, 21.5, 20.6, 19.5, 18.2, 16.8, 15.3, 13.8, 12.3, 10.8, 9.4, 8.0]                 # dome rows
TILT = np.radians(23.); WN = np.array([0, np.sin(TILT), np.cos(TILT)])      # the whorl sits forward of the highest point
_tz = ZT - (ZT - 4.) * np.linspace(1, 0, 160) ** 2; _RT = {}
def _surf(g, P):
    """slide points radially (from the crown centre) onto the hair volume"""
    from scipy.ndimage import map_coordinates
    if g not in _RT: _RT[g] = np.stack([_ring(min(z, ZT - 1e-6), g) for z in _tz])
    C = np.array([0, D0, ZC]); u = normalize(P - C); lo, hi = np.full(u.shape[:-1], 4.), np.full(u.shape[:-1], 18.)
    for _ in range(34):
        m = (lo + hi) / 2; q = C + u * m[..., None]; ax = axis(q[..., 2]); an = np.degrees(np.arctan2(q[..., 0], q[..., 1] - ax)); t = np.sqrt(np.clip((ZT - q[..., 2]) / (ZT - 4.), 0, 1)); R = map_coordinates(_RT[g], [(1 - t) * 159, an + 180.], order=1, mode='nearest'); i = (np.hypot(q[..., 0], q[..., 1] - ax) < R) & (q[..., 2] < ZT); lo, hi = np.where(i, m, lo), np.where(i, hi, m)
    return C + u * ((lo + hi) / 2)[..., None]
def dome(g, phi, z):
    """(len(z), len(phi), 3) positions on the hair volume"""
    z = np.atleast_1d(np.asarray(z, float)); R = np.stack([np.interp(phi, PHI, _ring(q, g)) for q in z]); a = np.radians(phi)[None]; P = np.stack([R * np.sin(a), axis(z)[:, None] + R * np.cos(a), np.repeat(z[:, None], len(phi), 1)], -1); al = TILT * smooth01(z, 14.5, ZT) ** .9
    if al.max() > 0: d, h = P[..., 1] - D0, P[..., 2] - ZC; c_, s_ = np.cos(al)[:, None], np.sin(al)[:, None]; Q = np.stack([P[..., 0], D0 + d * c_ + h * s_, ZC + h * c_ - d * s_], -1); P = np.where((al > 0)[:, None, None], _surf(g, Q), P)
    return P

# ------------------------------------------------------------------ draped curtain (side locks + back)
_LFT = pch([80, 90, 97, 104, 112, 118, 123, 127, 140], [0, 0, .25, .70, 1., .85, .40, 0, 0])
def _fw(z):
    """the head sits back over the shoulders: below the cheek the side locks swing forward, so that they fall in front of the shoulder and lie on the chest"""
    return 2.8 * (1 - float(smooth01(z, -7., 7.))) + 1.1 * float(_LFT(np.clip(z + sk.HEAD_OFF[2], 80, 140)))
def collider_stamp():
    import collider, hashlib; return hashlib.md5(np.round(collider.dressed().D, 2).tobytes()).hexdigest()[:8]
PF0, PS = 56.4, 97.                          # front edge of the side locks / parting between front and back
ZEND_F, ZEND_B = -28.2, -34.0
LOW = np.arange(6.8, -36.9, -1.2); APEX = -4.6          # below APEX the curtain parts over the shoulder
def _pt(z, phi): return -1.5 * float(smooth01(-z, -7., 2.5)) * np.exp(-((phi - PS) / 17.) ** 2)          # from the ear down the parting runs back towards the ridge of the shoulder
xi = pch([-40, -30, -28, -22.5, -15.5, -6, 0, 8], [5.6, 5.6, 5.7, 5.9, 6.15, 6.55, 6.72, 6.78]); xo = pch([-40, -28, -22, -15, -6, 0, 8], [10.3, 10.2, 10.25, 10.15, 10.35, 10.6, 10.65])
def drape():
    """rows x columns grid for the left half: front lock columns + back columns (duplicated parting column)"""
    pf = np.linspace(PF0, PS, 15); pb = np.linspace(PS, 180., 25); Z = np.r_[ZR, LOW]; nr = len(Z); k0 = len(ZR); Gf = np.zeros((nr, len(pf), 3)); Gb = np.zeros((nr, len(pb), 3)); Gf[:k0] = dome('main', pf, ZR); Gb[:k0] = dome('main', pb, ZR)
    base_f, base_b = Gf[k0 - 1], Gb[k0 - 1]; q = np.linspace(0, 1, len(pf))
    for j, z in enumerate(LOW):
        a = float(1 - smooth01(z, APEX - 7.5, APEX)); xt = xi(z) + (xo(z) - xi(z)) * q; x0 = xi(8.) + (xo(8.) - xi(8.)) * q; dome_f = dome('main', pf, [max(z, 0)])[0]; dome_f[:, 1] += _pt(z, pf)
        Gf[k0 + j] = np.c_[base_f[:, 0] * (1 - smooth01(-z, -8, -2)) + (xt + (base_f[:, 0] - x0) * (1 - smooth01(-z, -8, 6))) * smooth01(-z, -8, -2), dome_f[:, 1] * (1 - a) + (-.6 - .9 * q) * a + _fw(z), np.full(len(pf), z)]
        ab = float(1 - smooth01(z, APEX - 5., APEX + 1.5)); sp = 1 + .235 * float(1 - smooth01(z, -27, -3)); dome_b = dome('main', pb, [max(z, 0)])[0]; dome_b[:, 1] += _pt(z, pb); back = np.minimum(dome_b[:, 1], -18.2 - 2.6 * np.sin(np.radians(pb - 90)) ** 1.); Gb[k0 + j] = np.c_[dome_b[:, 0] * sp, dome_b[:, 1] * (1 - ab) + back * ab, np.full(len(pb), z)]
    # chest side: keep rows an equal arc length apart
    def go():
        from lib.cloth_sim import run, cloth_constraints; import collider
        s = collider.dressed(); nf, nb = len(pf), len(pb); V = np.concatenate([Gf.reshape(-1, 3), Gb.reshape(-1, 3)]); V = sk.h2w(V * (1, -1, 1)); F = grid_faces(nr, nf) + [tuple(i + nr * nf for i in f) for f in grid_faces(nr, nb)]
        I, J, L, C, cp = cloth_constraints(V, F, stretch=1e-7, shear=3e-5, bend=6e-7, bend4=4e-7, bcomp=1.)
        lat = np.abs(V[I, 2] - V[J, 2]) < 1e-6; C = np.where(lat, 2e-5, C)                          # weak sideways, stiff lengthways
        j = np.arange(nr); up = j[np.r_[ZR, LOW] > APEX]; a_, b_ = up * nf + nf - 1, nr * nf + up * nb; I, J, L, C, cp = np.r_[I, a_], np.r_[J, b_], np.r_[L, np.zeros(len(up))], np.r_[C, np.zeros(len(up))], np.r_[cp, np.ones(len(up))]
        zl = V[:, 2] - sk.HEAD_OFF[2]; n = len(V); w = np.where(zl > 11.5, 0., 1.); w[(np.abs(V[:, 0]) < 1e-6) & (zl > 11.5)] = 0; front = np.arange(n) < nr * nf; kT = np.zeros((n, 3)); T = V.copy()
        kT[:, 0] = np.where(front, .012, .004) * smooth01(-zl, -7, 2); kT[~front & (np.abs(V[:, 0]) < 1e-6), 0] = 1.; lead = np.r_[np.zeros(nr * nf), np.tile(np.clip(1 - np.arange(nb) / 9., 0, 1), nr)]; kT[:, 0] += .016 * lead * smooth01(-zl, 0, 6); kT[:, 1] += .010 * lead * smooth01(-zl, 4.5, 8) * (1 - smooth01(-zl, 14, 22)); kT[zl > 5, :] += .01 * smooth01(zl, 5, 11)[zl > 5, None]
        wind = np.zeros((n, 3)); wind[:, 1] = np.where(front, 95., -70.) * smooth01(-zl, 2, 12); qf = np.r_[np.tile(np.linspace(0, 1, nf), nr), np.zeros(nr * nb)]; th = np.where(front, 1.05 + .95 * np.sin(np.pi * qf) ** .8, 1.15) * np.interp(-zl, [-8, 2, 10], [.4, .8, 1.])
        X = run(V.copy(), w, I, J, L, C, cp, T, kT, s.D, s.lo, s.h, th, .06, 150 * 12, 1 / 720, np.array([0, 0, -981.]), .994, wind); return X
    key = (np.round(np.r_[Gf.ravel(), Gb.ravel()], 3).tobytes(), inspect.getsource(drape), collider_stamp()); X = cached('hair_a_drape', go, key); X = (X - sk.HEAD_OFF) * (1, -1, 1); nf = len(pf) * nr; Xf, Xb = X[:nf].reshape(nr, -1, 3), X[nf:].reshape(nr, -1, 3)
    for A in (Xf, Xb):
        for _ in range(10): A[k0 - 3:-1] = A[k0 - 3:-1] * .5 + .25 * (A[k0 - 4:-2] + A[k0 - 2:])
        for _ in range(4): A[k0:, 1:-1] = A[k0:, 1:-1] * .5 + .25 * (A[k0:, :-2] + A[k0:, 2:])
    m = np.r_[ZR, LOW] > APEX + 2; Xb[m, 0] = Xf[m, -1] = (Xb[m, 0] + Xf[m, -1]) / 2; Xb[:, -1, 0] = 0
    return pf, Xf, pb, Xb
_FL = pch([-12., -9.5, -7., -4., -1., 2., 5., 9.5, 13.], [0, .06, .30, .56, .58, .58, .30, .04, 0])
def curtain():
    """the draped sheets with the outline of the drawing: between cheek and shoulder the contour swings out by half a centimetre, the edge along the face stays"""
    pf, Xf, pb, Xb = drape(); f = lambda X: X + np.stack([_FL(np.clip(X[..., 2], -12, 13)) * smooth01(X[..., 0], 6.6, 10.2), 0 * X[..., 0], 0 * X[..., 0]], -1); return pf, f(Xf), pb, f(Xb)
class Sheet:
    """bicubic surface over (row R, phi) with normals.  fam: 0 fringe, 1 side locks, 2 back; it tells the weights which chains a lock follows"""
    def __init__(s, phi, X, fam=0):
        s.phi, s.X, s.n, s.fam = phi, X, len(X), fam; r = np.arange(s.n); s.f = [RectBivariateSpline(r, phi, X[..., k], kx=3, ky=3) for k in range(3)]
        fr = np.linspace(0, s.n - 1, 500); s.fr = fr; P = s.at(fr[:, None] * np.ones(len(phi)), np.ones(500)[:, None] * phi)[0]; s.S = np.r_[np.zeros((1, len(phi))), np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=-1), 0)]; s.fS = RectBivariateSpline(fr, phi, s.S, kx=1, ky=1); s.cm = np.linalg.norm(np.diff(P, axis=1), axis=-1).sum(1) / (phi[-1] - phi[0])     # cm per degree at each row
    def at(s, r, p):
        r = np.clip(r, 0, s.n - 1); P = np.stack([f.ev(r, p) for f in s.f], -1); a = np.stack([f.ev(r, p, dx=1) for f in s.f], -1); b = np.stack([f.ev(r, p, dy=1) for f in s.f], -1); N = np.cross(b, a); o = P - np.array([0, DC, 0]); N = np.where(((N * o).sum(-1) < 0)[..., None], -N, N); N[..., 0] *= smooth01(180. - np.abs(p), 0., 6.); top = (1 - smooth01(r, .3, 2.4))[..., None]; return P, normalize(normalize(N) * (1 - top) + WN * top)
    def row(s, zend, p):
        """row index where the meridian p reaches height zend"""
        j = np.interp(p, s.phi, np.arange(len(s.phi))); i0 = np.clip(np.floor(j).astype(int), 0, len(s.phi) - 2); a = j - i0; f = lambda i: np.interp(-zend, -s.X[8:, i, 2], np.arange(8, s.n)); return f(i0) * (1 - a) + f(i0 + 1) * a
    def offset(s, d): R, P_ = np.meshgrid(np.arange(s.n), s.phi, indexing='ij'); X, N = s.at(R, P_); return Sheet(s.phi, X - N * np.broadcast_to(d, R.shape)[..., None], s.fam)

# ------------------------------------------------------------------ cutting a sheet into locks
class Mesh:
    def __init__(s): s.V, s.F, s.N, s.UV, s.A = [], [], [], [], []; s.n = 0
    def add(s, V, F, N, UV, **a): s.V.append(V); s.N.append(N); s.UV.append(UV); s.F += [tuple(int(i) + s.n for i in f) for f in F]; s.A.append(dict(a, start=s.n, count=len(V), faces=len(F))); s.n += len(V)
    def get(s): return dict(V=np.concatenate(s.V), F=s.F, NS=np.concatenate(s.N), UV=np.concatenate(s.UV), A=s.A)
class Bag:
    """collects grids, welds coincident borders, orients them, and hands one clean surface to the mesh"""
    def __init__(s): s.G = []
    def add(s, P, N, U, m=(1, 1, 1)): m = np.array(m, float); s.G.append((P * m, N * m, U))
    def flush(s, M, **a):
        V = np.concatenate([g[0].reshape(-1, 3) for g in s.G]); N = np.concatenate([g[1].reshape(-1, 3) for g in s.G]); U = np.concatenate([g[2].reshape(-1, g[2].shape[-1]) for g in s.G]); F = []; n = 0
        for g in s.G:
            r, c = g[0].shape[:2]; f = grid_faces(r, c); m = f[(r // 2) * (c - 1) + (c - 1) // 2]; p = g[0].reshape(-1, 3); q = np.cross(p[m[1]] - p[m[0]], p[m[2]] - p[m[0]]) @ g[1].reshape(-1, 3)[m[0]]; f = [k[::-1] for k in f] if q < 0 else f; F += [tuple(i + n for i in k) for k in f]; n += r * c
        keep, F = weld(V + U[:, 5:6] * (0, 100., 0), F, 2e-3); F2 = []          # open borders of strands are never joined, even where two of them cross
        for f in F:
            g = tuple(v for i, v in enumerate(f) if v != f[i - 1])
            if len(set(g)) >= 3: F2.append(g)
        M.add(V[keep], F2, N[keep], U[keep], **a)
R_AP = len(ZR) + (LOW[0] - APEX) / 1.2 - .05                         # last row shared by front and back
TIPS = .9          # the curtain of the back hair is one closed surface; only its ends are separate strands, and there every strand moves with (this share of) its own middle.  Where an arm pushes part of the hair aside, the ends come apart like strands then, instead of being stretched into a torn edge
def _own(p, R, cuts, j, re, open_):
    """angle that the weights use for points of the strand between the cuts j and j + 1"""
    (c0, r0), (c1, r1) = cuts[j][:2], cuts[j + 1][:2]; a = [smooth01(R, r, min(r + open_, re)) if r < re else 0. for r in (r0, r1)]; w = np.clip((p - c0) / (c1 - c0), 0, 1); return p + ((c0 + c1) / 2 - p) * TIPS * (a[0] * (1 - w) + a[1] * w)
def rows_main(sh, zend):
    pg = np.linspace(sh.phi[0], sh.phi[-1], 61); re = np.array([sh.row(zend(q), q) for q in pg]); hd = np.r_[.0, np.arange(.75, 12.1, .75), 13., 14., 15., 16., 17.4, 18.8, 20.2, 21.6, 23., 24.4, R_AP]; tau = np.r_[.10, .20, .30, .40, .50, .59, .67, .75, .82, .87, .905, .935, .96, .982, 1.]
    return len(hd) + len(tau), lambda p, j: np.full(np.shape(p), hd[j]) if j < len(hd) else R_AP + (np.interp(p, pg, re) - R_AP) * tau[j - len(hd)], lambda p: np.interp(p, pg, re)
def rows_bang(sh, zend):
    pg = np.linspace(sh.phi[0], sh.phi[-1], 61); re = np.array([sh.row(zend(q), q) for q in pg]); tau = np.r_[0., np.arange(.75, 10.6, .75) / 15.03, .715, .765, .81, .85, .885, .92, .95, .975, 1.]
    return len(tau), lambda p, j: np.interp(p, pg, re) * tau[j], lambda p: np.interp(p, pg, re)
def cut_sheet(out, inn, sh, cuts, rows, rng, mirror=1, thick=.34, rin=14., wend=(.5, .8), tip=.10, lift=0., bulge=.10, sway=0., flick=None, dl=.012, open_=9., le=1.):
    """cuts: [(phi, Rs, gL, gR, groove)] sorted, borders included. Below row Rs the sheet opens by gL / gR cm on either side."""
    n, Rf, Re = rows; m = (mirror, 1, 1)
    def groove(p, R):
        o = np.zeros_like(p); cm = np.interp(R, np.arange(500) * (sh.n - 1) / 499, sh.cm); e = smooth01(np.minimum(p - cuts[0][0], cuts[-1][0] - p) * cm, 0., .6)      # inner grooves die out at the borders, so neighbouring sheets meet exactly
        for i, (c, rs, _, _, g) in enumerate(cuts): o -= g * (.30 * smooth01(R, 4., 13.) + .70 * smooth01(R, max(rs - 15, 3.), rs + 2)) * np.exp(-np.abs((p - c) * cm / .42) ** 1.3) * (e if 0 < i < len(cuts) - 1 else 1.)
        return o
    for i, ((c0, r0, _, g0, _), (c1, r1, g1, _, _)) in enumerate(zip(cuts[:-1], cuts[1:])):
        mid = (c0 + c1) / 2; re = float(Re(mid)); cme = np.interp(re, sh.fr, sh.cm); Wcm = (c1 - c0) * cme; nc = int(np.clip(round(Wcm / .55) + 2, 3, 8)); s = np.linspace(-1, 1, nc); w1, tk, ln = wend(rng, mid) if callable(wend) else (rng.uniform(*wend), 1., 0.); lf = rng.uniform(-.4, 1.) * lift; wv = rng.uniform(0, 6.28); d_ = rng.normal(0, 1.); sk_ = rng.uniform(-.4, .4); P, N, I, U = [], [], [], []
        for j in range(n):
            Rm = float(Rf(np.array(mid), j)); cm = np.interp(Rm, sh.fr, sh.cm); a0 = float(smooth01(Rm, r0, min(r0 + open_, re))) if r0 < re else 0.; a1 = float(smooth01(Rm, r1, min(r1 + open_, re))) if r1 < re else 0.; sep = min(a0, a1); tt = Rm / re; tp = float(smooth01(tt, 1 - tip * tk, 1.)) ** 1.4
            l, r = c0 + g0 * a0 / cm, c1 - g1 * a1 / cm; h = (r - l) / 2; cc = (l + r) / 2 + sk_ * h * tp * .6; cl_ = 1 - (1 - w1) * tp; h_ = h * cl_
            cc += sway * np.sin(Rm * .23 + wv) * sep * .16 / cm; p = cc + s * h_; R = R0 = Rf(p, j); R = R * (1 + (dl * d_ + ln + (.0035 * sk_ * s if w1 > .5 else 0.)) * sep * tt ** 4); X, n_ = sh.at(R, p); bul = 1 - np.abs(s) ** 2.4; o = groove(p, R0) + sep * (lf * (le + (1 - le) * bul) + bulge * bul)
            if flick is not None: X = X + flick(p, tt)
            th = thick * bul * (.6 + .4 * sep) * (1 - .6 * tp); P.append(X + n_ * o[:, None]); N.append(n_); back = .045 * np.where(s < 0, 1 - a0, 1 - a1) * np.abs(s) ** 3 if inn is not out else 0.; I.append(X + n_ * (o - th - back)[:, None]); free = sh.fam == 2; U.append(np.c_[p * mirror, R, sh.fS.ev(np.clip(R, 0, sh.n - 1), p), 0 * p + sh.fam, (_own(p, Rm, cuts, i, re, open_) if free else p) * mirror, free * np.where((s == -1) & (a0 > 0), 2 * i + 1, np.where((s == 1) & (a1 > 0), 2 * i + 2, 0))])          # as long as neighbours are joined, the lining stays clear of the seam, or it flickers through
        P, N, I, U = map(np.array, (P, N, I, U)); out.add(P, N, U, m)
        if inn is not None: q = [j for j in range(n) if float(Rf(np.array(mid), j)) >= rin]; inn.add(I[q], -N[q], U[q], m)
def strand(M, sh, p0, R0, R1, w, lift, dp=0., mirror=1, n=16, th=.5, wave=0., ph=0., bend=0., group='accent', on=None):
    """thin free lock: emerges from below the surface, rides on it and tapers to a point"""
    t = np.linspace(0, 1, n); V, N, U = [], [], []; prof = np.array([[-1, 0], [-.45, .75], [.45, .75], [1, 0], [0, -.5]])
    if on is not None: cuts, Re = on; pe = p0 + dp / np.interp(min(R1, sh.n - 1), sh.fr, sh.cm); j = int(np.clip(np.searchsorted([c[0] for c in cuts], pe) - 1, 0, len(cuts) - 2)); re = float(Re((cuts[j][0] + cuts[j + 1][0]) / 2))          # moves with the strand it lies on
    for q in t:
        R = R0 + (R1 - R0) * q; cm = np.interp(min(R, sh.n - 1), sh.fr, sh.cm); p = p0 + (dp * q ** 1.6 + wave * np.sin(q * 5 + ph) * q) / cm; X, n_ = sh.at(np.array([R]), np.array([p])); X, n_ = X[0], n_[0]; Xb, _ = sh.at(np.array([R]), np.array([p + .5])); lat = normalize(Xb[0] - X); ww = w * float(smooth01(q, -.05, .5)) * (1 - .93 * smooth01(q, .66, 1.)); up = -.09 + (lift + .09) * float(smooth01(q, .0, .62)) + bend * q ** 3
        for a, b in prof: V.append(X + lat * a * ww / 2 + n_ * (up + b * ww * th / 2)); N.append(normalize(n_ * (b + 1.3) + lat * a * .7)); U.append((p * mirror, R, float(np.ravel(sh.fS.ev(np.array([min(R, sh.n - 1.)]), np.array([p])))[0]), sh.fam, float(p if on is None else _own(p, R, cuts, j, re, 4.)) * mirror, 0.))
    F = []; k = len(prof)
    for j in range(n - 1):
        for i in range(k): F.append((j * k + i, j * k + (i + 1) % k, (j + 1) * k + (i + 1) % k, (j + 1) * k + i))
    F.append(tuple(range((n - 1) * k, n * k))); V = np.array(V); m = np.array([mirror, 1, 1.]); T_ = tris(F); vol = np.einsum('ij,ij->i', V[T_[:, 0]], np.cross(V[T_[:, 1]], V[T_[:, 2]])).sum() - 0
    c = V.mean(0); vol = np.einsum('ij,ij->i', V[T_[:, 0]] - c, np.cross(V[T_[:, 1]] - c, V[T_[:, 2]] - c)).sum(); fl = (vol < 0) != (mirror < 0); M.add(V * m, [f[::-1] for f in F] if fl else F, np.array(N) * m, np.array(U, float), group=group, side='outer')
def spread(rng, a, b, n, jit=.42): w = np.exp(rng.normal(0, jit, n)); c = np.r_[0, np.cumsum(w)]; return a + (b - a) * c / c[-1]
def make_cuts(rng, bounds, first, last, main, minor, ends, gap, groove):
    """bounds: phi of the main cuts; main / minor: ranges of rows (counted up from the tips) where they open"""
    C = [first]
    for q in bounds[1:-1]: C.append((q, ends(q) - rng.uniform(*main), gap * rng.uniform(.6, 1.3), gap * rng.uniform(.6, 1.3), groove * rng.uniform(.75, 1.2)))
    for p, q in zip(bounds[:-1], bounds[1:]):
        k = 2 if q - p > 1.25 * np.mean(np.diff(bounds)) else 1
        for i in range(k): e = p + (q - p) * ((i + 1) / (k + 1) + rng.uniform(-.12, .12)); C.append((e, ends(e) - rng.uniform(*minor), gap * rng.uniform(.3, .7), gap * rng.uniform(.3, .7), groove * rng.uniform(.3, .55)))
    C.append(last); return sorted(C)
# bangs: (left edge x, right edge x at the cut line, apex height)
BGAPS = [(-5.06, -4.83, 13.2), (-4.07, -2.97, 14.93), (-1.74, -1.57, 11.1), (-.70, -.35, 11.), (1.34, 1.51, 10.6), (2.27, 3.55, 15.3), (3.72, 4.0, 11.4), (4.71, 5.18, 13.8)]
FLICK = .45          # how far the outer strands of the side locks curve out at their ends; 1. = as in the first version, where the ends opened like a small broom
def build(seed=11, layers=True):
    M = Mesh(); pf, Xf, pb, Xb = curtain(); out, inn, low = Bag(), Bag(), Bag(); par = (PS, R_AP, .10, .10, .12); mid = (180., 44., .0, .0, .10)
    Sf, Sb = Sheet(pf, Xf, 1), Sheet(pb, Xb, 2); zf = lambda p: ZEND_F; zb = lambda p: ZEND_B + 1.4 * np.sin(np.radians(np.clip(p, 90, 180) - 90)) ** 2
    for sg in (1, -1):
        rng = np.random.default_rng(seed + (sg < 0)); rf, rb = rows_main(Sf, zf), rows_main(Sb, zb); q = lambda p: (p - PF0) / (PS - PF0) * 2 - 1
        fk = lambda p, t: np.stack([FLICK * np.where(q(p) < 0, 1.5, 1.0) * np.sign(q(p)) * np.abs(q(p)) ** 2.6 * smooth01(t, .885, 1.) ** 1.6, .25 * smooth01(t, .86, 1.) ** 1.5 + 0 * p, 0 * p], -1)
        tf = lambda r_, p: (r_.uniform(.03, .10), r_.uniform(1.5, 2.1), r_.uniform(-.004, .010)) if abs(q(p)) > .62 or r_.random() < .16 else (r_.uniform(.80, .97), .8, 0.)      # ends: a blunt block in the middle, outer locks taper and curve out
        tb = lambda r_, p: (r_.uniform(.03, .12), r_.uniform(1.2, 2.0), r_.uniform(-.006, .008)) if r_.random() < .30 or p < PS + 9 else (r_.uniform(.78, .97), .8, 0.)
        cut_sheet(out, inn, Sf, make_cuts(rng, spread(rng, PF0, PS, 5), (PF0, 5., .0, .0, .0), par, (2.6, 6), (1.2, 3.0), rf[2], .022, .15), rf, rng, sg, thick=.42, lift=.10, sway=.5, flick=fk, tip=.050, wend=tf, dl=.004, open_=4.)
        cb = make_cuts(rng, spread(rng, PS, 180., 8), par, mid, (5, 9), (3., 7.), rb[2], .024, .16); cut_sheet(out, inn, Sb, cb, rb, rng, sg, thick=.42, lift=.12, sway=.6, tip=.052, wend=tb, dl=.006, open_=4.)
        if layers:           # inner layers: seen through the gaps, behind the neck and from below
            f2, b2 = Sf.offset(.62), Sb.offset(np.interp(np.arange(Sb.n), [10, 18, 30], [.55, 1.0, .72])[:, None]); r2 = rows_main(f2, lambda p: ZEND_F + 1.0), rows_main(b2, lambda p: ZEND_B + 2.2)
            cut_sheet(low, low, f2, make_cuts(rng, spread(rng, PF0 + 2.5, PS - 2.5, 4), (PF0 + 2.5, 5., 0, 0, 0), (PS - 2.5, R_AP - 3, .2, .2, .05), (4, 8), (1.2, 3.2), r2[0][2], .07, .10), r2[0], rng, sg, thick=.25, rin=15., tip=.05, wend=(.72, .95), lift=.08, dl=.006, open_=5.)
            cut_sheet(low, low, b2, make_cuts(rng, spread(rng, PS + 2, 180., 5), (PS + 2, R_AP - 3, .2, .2, .05), (180., 44., .0, .0, .08), (5, 9), (3., 7.), r2[1][2], .07, .10), r2[1], rng, sg, thick=.25, rin=15., tip=.05, wend=(.72, .95), lift=.08, dl=.006, open_=5.)
            for S_, d, ze, B in ((Sf, .46, lambda p: ZEND_F + 3.4, np.linspace(PF0 + 1.8, PS - 1.2, 3)), (Sb, .48, lambda p: ZEND_B + 4.2, np.array([1.5, 17., 29., 44., 57., 71., 83.]) + PS)):      # a closed sheet behind the locks, so no light shows through the slits; at the back it ends in strands too
                Q = S_.offset(d); n_, R_, E_ = rows_main(Q, ze); r3 = np.random.default_rng(3); bk = S_ is Sb; ed = [(b, 99., 0., 0., 0.) for b in B]; cut_sheet(low, None, Q, make_cuts(r3, B, ed[0], ed[-1], (4, 7), (3., 6.), E_, .03, 0.) if bk else ed, (n_ - 17, lambda p, j, f=R_: f(p, j + 17), E_), r3, sg, thick=.0, rin=99., wend=(.45, .9) if bk else (1., 1.), tip=.05, bulge=0., dl=.010 if bk else 0., open_=4.)
        for k in range(5): p = rng.uniform(PF0 + 3, PS - 3); strand(M, Sf, p, rng.uniform(13, 24), float(rf[2](p)) + rng.uniform(-1.2, .25), rng.uniform(.26, .42), rng.uniform(.06, .14), dp=.9 * q(p), mirror=sg, wave=.12, ph=rng.uniform(0, 6))
        for k in range(7): p = rng.uniform(PS + 3, 176); strand(M, Sb, p, rng.uniform(13, 26), float(rb[2](p)) + rng.uniform(-1.6, .35), rng.uniform(.28, .5), rng.uniform(.06, .15), dp=rng.uniform(-.8, .8), mirror=sg, wave=.18, ph=rng.uniform(0, 6), on=(cb, rb[2]))
    # ---- bangs
    pg = np.linspace(-58, 58, 45); zr = np.r_[ZR[:-1], 8.6]; Xg = dome('bang', pg, zr); Sg = Sheet(pg, Xg); rng = np.random.default_rng(seed + 5); ph = lambda x, z: float(np.interp(x, Sg.at(np.full(200, Sg.row(z, 0.)), np.linspace(-58, 58, 200))[0][:, 0], np.linspace(-58, 58, 200)))
    PB = (-58., 58.); eg = [abs(float(Sg.at(np.array([Sg.row(9.4, q)]), np.array([q]))[0][0, 0])) - 6.50 for q in PB]; Rg_ = np.arange(len(zr))[:, None]; ed = np.clip((np.abs(pg) - 42.) / 14., 0, 1)[None] ** 2; Xg = Xg + Sg.at(*np.meshgrid(np.arange(len(zr)), pg, indexing='ij'))[1] * (.012 + .16 * smooth01(Rg_, .5, 7) * (1 - .8 * ed))[..., None]; Sg = Sheet(pg, Xg); xg = lambda p: np.abs(Sg.at(np.array([Sg.row(9.4, float(p))]), np.array([float(p)]))[0][0, 0]); zg = lambda p: 9.32 + .10 * np.sin(p * .21) + .22 * smooth01(abs(p), 40, 62) + .20 * smooth01(xg(p), 2.1, 2.9) * (1 - smooth01(xg(p), 4.2, 4.9)) - .13 * smooth01(xg(p), 4.2, 4.9) * (1 - smooth01(xg(p), 6.0, 6.8)); rg = rows_bang(Sg, zg)          # over the iris the hem stops at the lash line, over the outer half of the eye it overlaps the lash as in the drawing
    C = [(PB[0], float(Sg.row(14.2, -52.)), 0, eg[0], 0)] + [(ph((a + b) / 2, 9.4), float(Sg.row(z, ph((a + b) / 2, 9.4))), (b - a) / 2, (b - a) / 2, .13) for a, b, z in BGAPS] + [(PB[1], float(Sg.row(14.2, 52.)), eg[1], 0, 0)]
    for x in (-5.75, .55, 5.75): C.append((ph(x, 9.4), rg[2](0.) - rng.uniform(.7, 1.3), .03, .03, .07))
    cut_sheet(out_b := Bag(), inn_b := Bag(), Sg, sorted(C), rg, rng, 1, thick=.30, rin=6., wend=(.90, .98), tip=.04, lift=.10, bulge=.09, sway=.0, dl=.010, open_=3.9, le=0.)
    if layers:           # dark sheet behind the fringe closes the hairline cracks between its locks; only the wide gaps stay open
        Su = Sg.offset(.27); ru = rows_bang(Su, lambda p: zg(p) + 1.3); Cu = [(PB[0], float(Su.row(14.4, -52.)), 0, eg[0] + .12, 0)] + [(ph((a + b) / 2, 9.4), float(Su.row(z + .35, ph((a + b) / 2, 9.4))), (b - a) / 2 + .22, (b - a) / 2 + .22, 0.) for a, b, z in BGAPS if z > 13] + [(PB[1], float(Su.row(14.4, 52.)), eg[1] + .12, 0, 0)]
        cut_sheet(low, None, Su, sorted(Cu), ru, rng, 1, thick=.08, rin=99., wend=(.94, .99), tip=.05, dl=0., open_=3.9, le=0.)
    for x, w, d in ((-3.75, .16, -.12), (-3.1, .13, .15), (2.75, .16, .10), (3.62, .20, .05), (.1, .22, .1), (-5.4, .2, -.1), (5.5, .22, .1)): strand(M, Sg, ph(x, 9.4) * .9, 7.5, Sg.row(9.3 + (.34 if 2.2 < abs(x) < 6 else 0.), ph(x, 9.4)) + .1, w, .09, dp=d, n=12, group='bang_accent')
    out.flush(M, group='main', side='outer'); inn.flush(M, group='main', side='inner'); out_b.flush(M, group='bang', side='outer'); inn_b.flush(M, group='bang', side='inner')
    if layers: low.flush(M, group='under', side='both')
    H = M.get(); return dict(H, NS=normalize(H['NS']), K=H['UV'], T=corner_uv(H), OW=np.concatenate([np.full(a['count'], dict(main=1., bang=.8, accent=.35, bang_accent=.3).get(a['group'], 0.) if a['side'] == 'outer' else 0.) for a in H['A']]))

# ------------------------------------------------------------------ texture sheet: phi in degrees across, arc length from the whorl in cm downwards
HAIR = dict(main=(0., 1., 0., .735, 72.), inner=(0., 1., .745, 1., 72.))                      # u0,u1,v0,v1 (v measured downwards), arc length covered.  phi -180..180 = one full wrap (texture repeats in u)
def corner_uv(H):
    """per-corner texture coordinates (v up)"""
    out = []; A, UV3 = H['A'], H['UV']; grp = np.repeat(np.arange(len(A)), [a['faces'] for a in A])
    for f, g in zip(H['F'], grp):
        a = A[g]; q = UV3[list(f)]; ph, s = q[:, 0].copy(), q[:, 2]; k = 'inner' if (a['side'] == 'inner' or a['group'] == 'under') else 'main'; u0, u1, v0, v1, Ls = HAIR[k]
        ap = s < 1e-6
        if ap.sum() == 1 or (ap.any() and ap.sum() == 1): ph[ap] = ph[~ap].mean() if np.ptp(ph[~ap]) < 180 else 180.
        if len(f) == 3 and ap.all(): ph[:] = ph.max()
        if np.ptp(ph) > 180: ph[ph < 0] += 360.
        out.append(np.c_[u0 + (u1 - u0) * (ph / 360. + .5), 1 - (v0 + (v1 - v0) * np.clip(s / Ls, .001, .999))])
    return out
RING = ([0, 15, 30, 45, 57, 65, 75, 90, 98, 120, 150, 180], [8.9, 8.9, 8.6, 8.0, 7.4, 7.0, 7.1, 8.0, 8.6, 10.3, 12.4, 13.4])          # arc length from the whorl at which the highlight ring runs (from the drawing)
def image(W=2048):
    """near-black hair: quiet base, thin dark parting lines, thin light strands, a lighter crown that ends in a jagged highlight ring"""
    from paint import hexc, mix, vnoise, hash2
    v, u = np.mgrid[0:W, 0:W].astype(np.float32); u = (u + .5) / W; v = (v + .5) / W; C = np.zeros((W, W, 3)); H = np.zeros((W, W)); M = np.zeros((W, W, 3)); RG = np.full((W, W), .42); A = np.ones((W, W))
    def strands(ph, s, seed):
        q = ph + .9 * np.sin(s * .11 + ph * .05) * smooth01(s, 5, 40); f = lambda k, sd, ls: vnoise(q * k + 777., s * ls + 3., sd + seed); return f(.17, 3, .014), f(.62, 2, .018), f(2.1, 1, .022), f(4.4, 4, .03)
    def clumps(ph, s, seed, w):
        """bundles of strands: 0 at the border, 1 in the middle, plus a random tone per bundle; borders wander and vanish"""
        q = (ph + 3.4 * (vnoise(ph * .045 + 40., s * .012 + seed, 9 + seed) - .5) + .45 * np.sin(s * .06 + ph * .11 + seed)) / w; q = q + .33 * np.sin(q * 1.9 + seed); i = np.floor(q); x = 2 * (q - i) - 1; return 1 - np.abs(x) ** 2.4, hash2(i, i * 0 + 3, 11 + seed), np.exp(-((1 - np.abs(x)) * w / 1.25) ** 1.5) * smooth01(vnoise(i * .77 + 5., s * .06, 21 + seed), .25, .6)
    for name in ('main', 'inner'):
        u0, u1, v0, v1, Ls = HAIR[name]; m = (v >= v0 - .004) & (v < v1 + .004); y = np.nonzero(m[:, 0])[0]; sl = slice(y[0], y[-1] + 1); ph = (u[sl] - .5) * 360.; s = np.clip((v[sl] - v0) / (v1 - v0), 0, 1) * Ls; k = 0 if name == 'main' else 20; wide, mid, fine, thin = strands(ph, s, k); fr = 1 - smooth01(np.abs(ph), 54, 60)       # fr: fringe region
        b1, t1, e1 = clumps(ph, s, 1 + k, 13.5); b2, t2, e2 = clumps(ph + 31., s, 4 + k, 6.2); b3, t3, e3 = clumps(ph * 1.03 + 11., s, 7 + k, 2.9); far = smooth01(s, 1.5, 7.); edge = np.clip(.85 * e1 + .60 * e2 + .34 * e3, 0, 1) * far
        g = np.clip(.5 + .55 * (mid - .5) + .75 * (fine - .5) + .55 * (thin - .5) + .30 * (t2 - .5) + .22 * (wide - .5), 0, 1); lite = smooth01(thin * .55 + fine * .45, .60, .80); c = mix(hexc('#1a1a1b'), hexc('#303031'), g); c = mix(c, hexc('#454546'), lite * .55); s0 = np.interp(np.abs(ph), *RING)
        if name == 'main':
            jag = (np.abs(np.mod(ph / 5.1 + 1.3 * vnoise(ph * .09, s * 0 + 2., 31), 1.) * 2 - 1) - .5) * .50 + (fine - .5) * .55 + (mid - .5) * .8                                     # teeth of the ring's upper rim
            q = s - s0 - jag * .62; top = smooth01(q, -.62, -.40); cap = (1 - top) * smooth01(s, .15, 1.6); c = mix(c, mix(hexc('#525253'), hexc('#666667'), g), cap * .86)
            zone = top * (1 - smooth01(q, 1.4, 2.6)); edge = edge * (1 - zone) + np.clip(.80 * e1 + .14 * e2, 0, 1) * far * zone          # only the main partings cross the ring
            ring = top * (1 - smooth01(q, .10 + .40 * mid, 1.25 + .75 * mid)) * (.86 + .14 * smooth01(fine, .3, .6)) * (1 - .75 * edge); c = mix(c, mix(hexc('#8d93a3'), hexc('#a3a6b2'), fr), ring * .74)
            down = top * np.exp(-np.clip(q - .7, 0, None) / 1.5); c = mix(c, mix(hexc('#333335'), hexc('#57575a'), smooth01(fine * .6 + mid * .4, .30, .75)), down * .42)                                                                    # streaks running out of the ring
            end = smooth01(s, 10.8, 16.4) * fr; c = mix(c, mix(hexc('#2a2627'), hexc('#4a3f3f'), g), end * .70); M[sl][..., 1] = ring
        else:
            c = mix(c, mix(hexc('#262a2f'), hexc('#3b4147'), g), .85 * smooth01(s, 10, 22)); c = mix(c, mix(hexc('#474f56'), hexc('#626c74'), g), smooth01(np.abs(ph), 132, 156) * smooth01(s, 13, 20) * (1 - smooth01(s, 34, 44))); c = c * np.where(s < 12, .55 + .45 * s / 12, 1.)[..., None]
        c = c * (1 - .62 * edge)[..., None]; M[sl][..., 2] = g; C[sl] = c; H[sl] = (.20 * mid + .19 * fine + .10 * thin + .30 * wide) * .10 + (.085 * b1 + .032 * b2 + .010 * b3) * far; RG[sl] = .40 + .18 * (1 - g); A[sl] = np.clip(1 - .35 * edge - .16 * (1 - b1) * far, 0, 1)
    M[..., 0] = A
    return C, H, RG, M
# ------------------------------------------------------------------ rig: chains of spring bones, the bodies they rest on, skin weights
SIDE_PHI = 77.; SIDE_Z, BACK_Z, BANG_Z = (6., -2.8, -12., -20.6, -28.5), (6., -3.3, -13., -22.6, -32.), (14.5, 11.6, 8.9)          # heights of the joints, head-local
BACK_PHI = dict(L2=114., L1=147., C=180., R1=-147., R2=-114.); BANG_PHI = dict(L=33., C=0., R=-33.)
SPRING = dict(HairSide=dict(stiffness=1.1, drag=.42, gravity=.35, radius=.022, fall=.18, grow=.3, groups=['Upper', 'Front']), HairBack=dict(stiffness=1.0, drag=.42, gravity=.35, radius=.018, fall=.23, grow=.6, groups=['Upper', 'Back']), Bangs=dict(stiffness=3.2, drag=.45, gravity=.05, radius=.008, fall=.12, groups=['Head']))
def _on(X, phi, p, z):
    """point of the sheet X at angle p and height z"""
    c = np.array([[np.interp(p, phi, X[j, :, k]) for k in range(3)] for j in range(len(X))]); return np.array([np.interp(-z, -c[:, 2], c[:, k]) for k in range(3)])
def chains():
    """{name: (joints + 1, 3) points in the modelling pose, cm}"""
    pf, Xf, pb, Xb = curtain(); w = lambda p, m: sk.h2w(p * (m, -1, 1)); C = {}
    for s, m in (('L', 1.), ('R', -1.)): C['HairSide_' + s] = np.array([w(_on(Xf, pf, SIDE_PHI, z), m) for z in SIDE_Z])
    for n, p in BACK_PHI.items(): C['HairBack_' + n] = np.array([w(_on(Xb, pb, abs(p), z), np.sign(p)) for z in BACK_Z])
    for n, p in BANG_PHI.items(): C['Bangs_' + n] = np.array([w(dome('bang', np.array([p]), [z])[0, 0], 1.) for z in BANG_Z])
    return C
def bones():
    """dicts name, parent, head, tail (modelling pose, cm) and spring (VRM: stiffness, drag, gravity, hit radius in metres, collider groups)"""
    out = []
    for c, P in chains().items():
        k = dict(SPRING[c.split('_')[0]]); fall, grow = k.pop('fall'), k.pop('grow', 0.); par = 'Head'          # fall, grow: the lower a joint, the softer it is and the more it hangs plumb
        for i in range(len(P) - 1): n = f'{c}_{i + 1}'; out.append(dict(name=n, parent=par, head=P[i].tolist(), tail=P[i + 1].tolist(), spring=dict(k, colliders=k['groups'], stiffness=round(k['stiffness'] * (1 - fall * i), 3), gravity=round(k['gravity'] * (1 + grow * i), 3)))); par = n
    return out
ARM = .50; OUTW = (0., .35, .35)          # gravity draws the side locks back and a little outwards; what they lean on at the chest stands against that, so they do not slide off to the side.  The uppermost stays straight: with a tilt it throws the lock across the chest when the head turns far
def trunk():
    """upright rows whose surfaces are the back (y) and the chest of the vest"""
    A = lambda *v: np.array(v, float); O = []
    T = (('UpperChest', 120.5, 113.), ('Chest', 112., 103.5), ('Spine', 103., 94.5)); BK = {0: (8.4, 7.8, 7.8, 8.4, 8.5, 9.6), 6: (8.4, 7.4, 7.5, 7.9, 8.0, 9.2)}; FR = {0: (-5.8, -9.1, -9.3, -9.2, -9.2, -9.2), 6: (-5.3, -8.5, -8.6, -8.4, -8.4, -8.5)}
    for x in (-6., 0., 6.):
        for k, (b, z0, z1) in enumerate(T): y = BK[abs(x)][2 * k:2 * k + 2]; f = FR[abs(x)][2 * k:2 * k + 2]; O += [('Back', b, A(x, y[0] - 6, z0), A(x, y[1] - 6, z1), 6.), ('Front', b, A(x, f[0] + 6, z0), A(x, f[1] + 6, z1), 5.9)]
        O.append(('Back', 'Hips', A(x, 4.4 - abs(x) * .06, 91.), A(x, 4.8 - abs(x) * .06, 82.), 6.1))
    return O
def colliders():
    """[(group, bone, offset, tail or None, radius)], modelling pose, cm"""
    A = lambda *v: np.array(v, float); O = [('Head', 'Head', A(0, .9, 142.2), None, 8.0), ('Upper', 'Head', A(0, 3.2, 142.), None, 8.5), ('Upper', 'Neck', A(0, 3.7, 125.6), A(0, 3.4, 131.4), 4.2), ('Front', 'Head', A(0, 1.5, 131.5), None, 7.)]          # the last one: chin and throat, so that a raised arm does not push a side lock under the chin
    O += trunk()
    for s, m in (('L', 1.), ('R', -1.)): q = A(m, 1, 1); S, E, W = sk.SH * q, sk.EL * q, sk.WR * q; O += [('Upper', 'Shoulder_' + s, A(4.6 * m, 3.4, 124.1), A(11.2 * m, 3.1, 122.9), 3.5), ('Upper', 'UpperArm_' + s, S + (E - S) * .06, S + (E - S) * ARM, 4.6), ('Front', 'Shoulder_' + s, A(9. * m, 2.5, 122.5), A(11.5 * m, 2.5, 122.5), 4.6)]          # only the upper half of the arm: a swinging arm passes through the tips and does not throw the locks over to the other side.  The last one is thicker than the shoulder: the joints run through the middle of a side lock, its rear strands lie 4 cm further back, and a raised shoulder must not come up through them; any thicker, it holds the locks away from the chest
    C = chains(); O = [_clear(o, C) for o in O]
    for s, m in (('L', 1.), ('R', -1.)):          # where locks lean on the clothes, a body whose surface runs exactly along the draped lock keeps its shape against gravity
        P = C['HairSide_' + s]
        for b, i in (('UpperChest', 1), ('UpperChest', 2), ('Chest', 3)): O.append(('Front', b, *_lean(P[i], P[i + 1], A(OUTW[i - 1] * m, 1, 0), 4.5 + 100 * SPRING['HairSide']['radius']), 4.5))
        P = C[f'HairBack_{s}2']; O.append(('Back', 'UpperChest', *_lean(P[1], P[2], A(0, -1, 0), 4.5 + 100 * SPRING['HairBack']['radius']), 4.5))
    O += [_clear(o, C) for o in [('Back', 'UpperChest', A(-20., -4., 116.), A(20., -4., 116.), 14.), ('Front', 'UpperChest', A(-7., 5.6, 119.), A(7., 5.6, 119.), 7.)]]          # a wide wall keeps the back hair behind the shoulders, a short one keeps the side locks in front of the neck; where the head turns far, a side lock may slide over the shoulder
    return sorted(O, key=lambda o: ('Head', 'Upper', 'Front', 'Back').index(o[0]))          # what comes last has the last word: the bars
def _clear(o, C, gap=.05):
    """a body that would push a lock out of its modelled place gets thinner until it just does not touch it"""
    g, b, p, q, r = o
    for n, P in C.items():
        k = SPRING[n.split('_')[0]]
        if g not in k['groups']: continue
        t = P[1:]; e = np.zeros(3) if q is None else q - p; h = np.clip((t - p) @ e / max(e @ e, 1e-9), 0, 1)[:, None]; r = min(r, float(np.linalg.norm(t - p - h * e, axis=1).min()) - 100 * k['radius'] - gap)
    return g, b, p, q, r
def _lean(p, q, d, r): t = normalize(q - p); n = normalize(d - t * (d @ t)) * r; return p + n, q + n
def hats(x, nodes):
    """partition of unity: smooth hats on ascending nodes, clamped outside -> (n, len(nodes))"""
    nodes = np.asarray(nodes, float); W = np.zeros((len(x), len(nodes))); j = np.clip(np.searchsorted(nodes, x) - 1, 0, len(nodes) - 2); t = np.clip((x - nodes[j]) / (nodes[j + 1] - nodes[j]), 0, 1); t = t * t * (3 - 2 * t); i = np.arange(len(x)); W[i, j] = 1 - t; W[i, j + 1] += t; return W
def bones_along(x, joints):
    """x descending through joints: share of the parent above the root, weights of the bones"""
    j = np.asarray(joints, float); H = hats(-np.asarray(x, float), -np.r_[j[0] + (j[0] - j[1]) * .5, (j[:-1] + j[1:]) / 2]); return H[:, 0], H[:, 1:]
def weights(r, UV3, P):
    """skin weights in the order of r.names (r: rig.Names): fringe, side locks and back each follow their own chains"""
    W = np.zeros((len(P), len(r.names))); q = P - sk.HEAD_OFF; ph = (UV3[:, 0] + 180.) % 360. - 180.; ph = np.where(np.abs(UV3[:, 0]) == 180, 180., ph); z = q[:, 2]; a = np.abs(ph)
    def add(b, w): W[:, r.i(b)] += w
    fam = UV3[:, 3]; fr = 1 - smooth01(a, PF0 - 6 * smooth01(z, 11., 14.5), PF0 + .01 + 6 * smooth01(z, 11., 14.5)); fr = np.where(z < 11, fam == 0, fr).astype(float)
    hw = np.interp(z, [APEX - 1.5, APEX + .5, 4.], [1., 4., 16.]); sd = 1 - smooth01(a, PS - hw, PS + hw); c = smooth01(z, APEX - 1.6, APEX - .2); sd = sd * c + (fam < 2) * (1 - c); sd = sd * (1 - fr); bk = 1 - fr - sd          # above the parting neighbours move alike, below it every lock follows its own side
    par, H = bones_along(z, BANG_Z); add('Head', fr * par); C = hats(ph, [-33., 0., 33.])
    for i in range(H.shape[1]):
        for c, n in zip(C.T, 'RCL'): add(f'Bangs_{n}_{i + 1}', fr * c * H[:, i])
    par, H = bones_along(z, SIDE_Z); add('Head', sd * par)
    for i in range(H.shape[1]):
        for s, g in (('L', ph > 0), ('R', ph < 0)): add(f'HairSide_{s}_{i + 1}', sd * H[:, i] * g)
    par, H = bones_along(z, BACK_Z); add('Head', bk * par); e = np.where(np.abs(UV3[:, 4]) == 180, 180., UV3[:, 4]); C = hats(np.where(e < 0, e + 360, e), [114., 147., 180., 213., 246.])
    for i in range(H.shape[1]):
        for c, n in zip(C.T, ('L2', 'L1', 'C', 'R1', 'R2')): add(f'HairBack_{n}_{i + 1}', bk * c * H[:, i])
    return W
def check(H=None):
    """clearances of the finished hair (cm): to skin and clothes in the collider, and exactly to skull and ears"""
    import collider, body as bd, bpy; from mathutils.bvhtree import BVHTree; from mathutils import Vector as Vec
    H = H or build(); P = sk.h2w(H['V'] * (1, -1, 1)); s = collider.dressed(); d = s(P); lo = P[:, 2] < 128.; r = dict(collider=s.key, vertices=len(P), clothes=round(float(d[lo].min()), 2), inside=int((d < 0).sum())); B = bd.base(); T = tris([f for f, k in zip(B['F'], B['head']) if k]); tr = BVHTree.FromPolygons(B['V'].tolist(), T.tolist()); D = {'skull': [], 'ears': []}
    for p in P[P[:, 2] > 128.5]: c, n, j, e = tr.find_nearest(Vec(p)); D['ears' if B['ear'][T[j]].any() else 'skull'].append(e if (Vec(p) - c) @ n > 0 else -e)
    return dict(r, **{k: round(min(v), 2) for k, v in D.items()})
if __name__ == '__main__':          # the final re-drape: collider from the garments as they are now, curtain draped on it, clearances
    import time, collider; t = time.time(); f = collider.fresh(); f or collider.build(); print('collider', 'is up to date' if f else 'rebuilt', collider.dressed().key, '%.0f s' % (time.time() - t)); H = build(); print('draped, %.0f s' % (time.time() - t)); print(check(H)); print('colliders of the springs', len(colliders()), 'bones', len(bones()))
