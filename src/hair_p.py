"""Hair P: ponytail.  Everything behind the fringe is combed back to a tie at the upper back of the head: an upper sheet from the fringe and the temples over the ears, a lower one from the nape, both made of strips that run together at the tie.
In front a full fringe with one open wedge and loose locks at the temples, behind a tail of closed locks with loosely curled ends and a wide ribbon.
Working axes: x to her left, y to the back, z up, origin of the head as in skel (cm).  build() hands everything over in the axes of hair_a (x, forward, z)."""
import numpy as np
from lib.core import *
import skel as sk, hair_a as ha

C0 = np.array([0., 9.4, 11.5]); EL = np.radians(33.); ET, EU, EX = np.array([0, np.cos(EL), np.sin(EL)]), np.array([0, -np.sin(EL), np.cos(EL)]), np.array([1., 0, 0])          # centre of the skull; ET points from it to the tie, EU at right angles to that towards the crown
def ray(th, rh):
    """unit vectors: th around the tie (0 crown, 90 her left, 180 nape), rh away from it, degrees"""
    a, b = np.broadcast_arrays(np.radians(th), np.radians(rh)); return np.cos(b)[..., None] * ET + np.sin(b)[..., None] * (np.cos(a)[..., None] * EU + np.sin(a)[..., None] * EX)
def polar(P): u = normalize(np.asarray(P, float) - C0); return np.degrees(np.arctan2(u @ EX, u @ EU)), np.degrees(np.arccos(np.clip(u @ ET, -1, 1)))
_C = {}
def skull(th, rh):
    """distance of the skin from C0"""
    if 'R' not in _C:
        def go():
            import model as md, bpy; from mathutils.bvhtree import BVHTree; from mathutils import Vector as Vec
            V = md.finished({})[2]; t = BVHTree.FromPolygons(V.tolist(), [tuple(int(i) for i in f) for f in md.head_topology()['F2']]); out = np.full((61, 51), np.nan)
            for i, a in enumerate(np.arange(0, 181, 3.)):
                for j, b in enumerate(np.arange(0, 151, 3.)):
                    u = ray(a, b); h = t.ray_cast(Vec(C0 + 30 * u), Vec(-u)); out[i, j] = 30 - h[3] if h[0] is not None else np.nan
            return out
        import model as md; R = cached('hair_p_skull', go, (np.round(md.finished({})[2], 3).tobytes(), C0.tobytes(), EL)); from scipy.ndimage import gaussian_filter; from scipy.interpolate import RectBivariateSpline
        for i in range(len(R)): m = np.isnan(R[i]); R[i, m] = np.interp(np.nonzero(m)[0], np.nonzero(~m)[0], R[i, ~m])
        _C['R'] = RectBivariateSpline(np.arange(0, 181, 3.), np.arange(0, 151, 3.), gaussian_filter(R, 1., mode='nearest'), kx=3, ky=3)
    a = np.abs((np.asarray(th, float) + 180) % 360 - 180); return _C['R'].ev(a, np.asarray(rh, float))

# ------------------------------------------------------------------ hair combed back
LINE = np.array([(0, .9, 17.4), (3.2, .6, 16.9), (5.05, 1.5, 15.6), (5.88, 2.6, 14.35), (6.38, 3.2, 13.72), (7.03, 4., 13.13), (7.51, 5.2, 12.3), (7.69, 6.3, 11.6), (7.73, 7.4, 11.02), (7.79, 8.3, 10.64), (7.9, 9.8, 10.28), (7.87, 10.45, 9.95), (7.75, 10.9, 9.35), (7.54, 11.1, 8.6), (7.28, 11.02, 7.8), (7., 10.75, 7.), (6.48, 10.05, 5.7), (6.16, 9.95, 5.1), (5.79, 10.15, 4.6), (5.24, 10.6, 4.15), (4.46, 11.3, 3.7), (3., 12.61, 2.95), (1.4, 13.81, 2.42), (0, 14.1, 2.22)])          # hairline as it is painted on the skin: from the middle of the front (under the fringe) over the ear and down behind it to the nape
_lt, _lr = polar(LINE); _lt = np.abs(_lt); edge = pch(_lt, _lr); TH1 = float(_lt[12]); RT = 12.          # TH1: strand that parts the hair above the ear from that of the nape; RT: where the sheets run into the band
SAG = 13.
def flow(th, q): """a strand hangs a little between hairline (q 0) and tie (q 1)"""; return th + SAG * np.sin(np.radians(th)) * np.sin(np.pi * np.clip(q, 0, 1) ** .85) ** 1.1
def rho(th, q): e = edge(np.abs((np.asarray(th, float) + 180) % 360 - 180)); return e + (RT - e) * q
def lift(th, q, low):
    """height of the hair over the skin"""
    a = np.abs((np.asarray(th, float) + 180) % 360 - 180); e = (edge(a) - RT) * q * .19; F = .05 + .95 * (1 - np.exp(-e / (2.1 if low else 1.7))); g = np.cos(np.radians(np.clip(a, 0, 120) * .75)) ** 2
    return F * ((.62 + .55 * smooth01(q, .45, 1.)) if low else (1.02 + .95 * g + .16 * smooth01(q, .55, 1.)))
def comb(th, q, low=False, up=0.):
    """points of the combed hair; q > 1 runs on into the band"""
    th, q = np.broadcast_arrays(np.asarray(th, float), np.asarray(q, float)); k = np.clip(q, 0, 1); f = flow(th, k); r = rho(th, k); h = lift(th, k, low) + up; h = h if low else np.maximum(h + crown(f, r), np.minimum(h, .12)); P = C0 + (skull(f, r) + h)[..., None] * ray(f, r)
    m = q > 1
    if m.any(): a = np.radians(th); c = np.cos(a)[..., None] * EU + np.sin(a)[..., None] * EX; t = np.interp(q, [1, 1.1, 1.2, 1.35], [1.05, 1.40, 1.75, 2.5]); R = np.interp(q, [1, 1.1, 1.2, 1.35], [2.4, 1.85, 1.55, 1.45]) - (.12 if low else 0.); P = np.where(m[..., None], TIE + t[..., None] * ET + R[..., None] * c, P)
    return P
def arch(th):
    """distance from the tie (degrees) at which the parting between fringe and combed hair crosses the direction th"""
    if 'A' not in _C: p = np.linspace(0, 1, 60); a, b = polar(np.concatenate([fan(p, start(p) + 2.5), fan(np.ones(30), start(1.) + 2.5 + np.linspace(2, 60, 30))])); i = np.argsort(a); a, b = a[i], b[i]; k = np.r_[True, np.diff(a) > .05]; _C['A'] = a[k], b[k]
    return np.interp(np.abs((np.asarray(th, float) + 180) % 360 - 180), *_C['A'])
def crown(th, r):
    """across the top the combed hair rolls down into the parting; the fringe comes out in front of it"""
    d = (np.asarray(r) - arch(th)) * .1963; w = 1 - smooth01(np.abs((np.asarray(th, float) + 180) % 360 - 180), 42., 72.); return w * (-.42 * smooth01(d, -.35, .75) + .13 * np.exp(-((d + 1.5) / 1.1) ** 2))
TIE = C0 + ET * 10.35          # on the skin of the skull, where the tail starts

# ------------------------------------------------------------------ texture sheet.  name: u0, u1, v0, v1 (v from the top), length in cm.  As in hair_a: outer sides above .735, linings below .745
CH = dict(cap=(.002, .575, .002, .392, 24.), fringe=(.580, .850, .002, .392, 21.), nape=(.855, .998, .002, .392, 24.), thin=(.700, .785, .400, .732, 20.), rib=(.790, .900, .400, .732, 23.), knot=(.905, .998, .400, .732, 6.), cap_in=(.002, .300, .748, .996, 24.), fringe_in=(.305, .575, .748, .996, 21.), tail_in=(.580, .998, .748, .996, 42.))
NT = 15
for _i in range(NT): CH[f'tail{_i}'] = (.002 + .046 * _i, .002 + .046 * _i + .0435, .400, .732, 42.)
HAIR = dict(main=(0., 1., 0., .735, 72.), inner=(0., 1., .745, 1., 72.))
def uv(name, a, s):
    """a: 0..1 across, s: cm along the strand -> u, v (v up)"""
    u0, u1, v0, v1, L = CH[name]; return np.stack(np.broadcast_arrays(u0 + (u1 - u0) * np.clip(a, .004, .996), 1 - (v0 + (v1 - v0) * np.clip(np.asarray(s, float) / L, .002, .998))), -1)

# ------------------------------------------------------------------ mesh
class Mesh:
    """parts with one normal per vertex and texture coordinates per corner.  K: kind of part, position along it, across it, its number"""
    def __init__(s): s.V, s.F, s.N, s.T, s.K, s.OW, s.A, s.n = [], [], [], [], [], [], [], 0
    def add(s, V, F, N, T, K, group='main', side='outer', ow=1.):
        n = len(V); s.V.append(np.asarray(V, float)); s.N.append(normalize(np.asarray(N, float))); s.F += [tuple(int(i) + s.n for i in f) for f in F]; s.T += [np.asarray(t, float) for t in T]; s.K.append(np.broadcast_to(np.asarray(K, float), (n, 6)).copy()); s.OW.append(np.broadcast_to(np.asarray(ow, float), (n,)).copy()); s.A.append(dict(group=group, side=side, start=s.n, count=n, faces=len(F))); s.n += n
def sheet(P): F = grid_faces(*P.shape[:2]); return P.reshape(-1, 3), F
def outward(V, F, N):
    """turn faces so that they look along N"""
    V, N = np.asarray(V), np.asarray(N); out = []
    for f in F: q = np.cross(V[f[1]] - V[f[0]], V[f[2]] - V[f[0]]) + (np.cross(V[f[2]] - V[f[0]], V[f[3]] - V[f[0]]) if len(f) > 3 else 0); out.append(f[::-1] if q @ N[list(f)].sum(0) < 0 else f)
    return out
def lock(M, P, N0, w, h, hi, name, inner, s, kind, no=7, ni=3, sharp=2.2, soft=.45, group='main', ow=1., base=None, tip=True):
    """closed lens-shaped lock along the path P.  N0: outward side, w: half width, h / hi: height of the outer / inner bulge, s: cm along the texture, kind: row(s) of K, base: normals of the whole mass, mixed in by soft"""
    n = len(P); T = normalize(np.gradient(P, axis=0)); B = normalize(np.cross(T, N0)); N = np.cross(B, T); a = np.linspace(-1, 1, no); b = np.linspace(1, -1, ni + 2)[1:-1]; m = no + ni; w, h, hi = (np.broadcast_to(np.asarray(x, float), (n,)) for x in (w, h, hi)); V = np.zeros((n, m, 3))
    for k, c in enumerate(a): V[:, k] = P + B * (c * w)[:, None] + N * (h * (1 - abs(c) ** sharp))[:, None]
    for k, c in enumerate(b): V[:, no + k] = P + B * (c * w * .94)[:, None] - N * (hi * (1 - abs(c) ** sharp))[:, None]
    F, U = [], []; ac = (a + 1) / 2; bc = np.r_[1., (b + 1) / 2, 0.]
    for j in range(n - 1):
        for k in range(m):
            q = (k + 1) % m; F.append((j * m + k, j * m + q, (j + 1) * m + q, (j + 1) * m + k)); o = k < no - 1; x0, x1 = (ac[k], ac[k + 1]) if o else (bc[k - no + 1], bc[k - no + 2]); U.append(uv(name if o else inner, np.array([x0, x1, x1, x0]), np.array([s[j], s[j], s[j + 1], s[j + 1]])))
    if tip: F.append(tuple((n - 1) * m + k for k in range(m))); U.append(uv(name, np.r_[ac, (b + 1) / 2], np.full(m, s[-1])))
    V = V.reshape(-1, 3); G = vnormals(V, F)
    if base is not None: out = np.tile(np.r_[np.ones(no), np.zeros(ni)], n)[:, None]; G = normalize(G * (1 - soft * out) + normalize(np.repeat(base, m, 0)) * soft * out)
    K = np.repeat(np.atleast_2d(kind) if np.ndim(kind) > 1 else np.tile(kind, (n, 1)), m, 0); M.add(V, F, G, U, K, group, 'outer', np.broadcast_to(np.repeat(np.broadcast_to(ow, (n,)), m), (n * m,)))
def curve(pts, n=200):
    """smooth curve through points, by arc length: function of 0..1, length"""
    P = np.asarray(pts, float); t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1) ** .6)]; from scipy.interpolate import CubicSpline; f = CubicSpline(t, P); x = f(np.linspace(0, t[-1], n * 4)); l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(x, axis=0), axis=1))]; return lambda q: np.stack([np.interp(np.asarray(q, float) * l[-1], l, x[:, k]) for k in range(3)], -1), l[-1]
# K[0]: 0 rigid, 1 fringe, 2 temple, 3 tail, 4 ribbon end, 5 bow
def strips(M, borders, low, seed, name, ql, amp=.16):
    """combed sheet as strips that bulge a little; neighbours share their border"""
    rng = np.random.default_rng(seed); q = np.asarray(ql); hv = rng.uniform(-.05, .12, len(borders) + 1) * (.5 if low else 1.); lo, hi = borders[0], borders[-1]; V, N, U, F, T = [], [], [], [], []; n = 0
    for i, (a, b) in enumerate(zip(borders[:-1], borders[1:])):
        nc = int(np.clip(round((b - a) / 3.6) + 1, 4, 9)); s = np.linspace(-1, 1, nc); th = a + (b - a) * (s + 1) / 2; Q, H = np.meshgrid(q, th, indexing='ij'); k = np.clip(Q, 0, 1); bul = 1 - np.abs(s) ** 2.2; e = smooth01(k, .02, .30) * (1 - .55 * smooth01(k, .75, 1.)); up = (amp + hv[i]) * bul[None] * e; P = comb(H, Q, low, up); B = comb(H, Q, low); d = lambda X: normalize(np.cross(np.gradient(X, axis=1), np.gradient(X, axis=0))); G = d(P); g = d(B); o = P - C0
        for x in (G, g): x[(x * o).sum(-1) < 0] *= -1
        G = normalize(.55 * G + .45 * g); f = grid_faces(len(q), nc); r = rho(H, k); u = uv(name, (H - CH_TH[name][0]) / (CH_TH[name][1] - CH_TH[name][0]), (118. - r) * .1963 + np.clip(Q - 1, 0, 1) * 6.); V.append(P.reshape(-1, 3)); N.append(G.reshape(-1, 3)); u = u.reshape(-1, 2); F += [tuple(j + n for j in x) for x in f]; T += [u[list(x)] for x in f]; n += P.shape[0] * nc
    V, N = np.concatenate(V), np.concatenate(N); keep, G = weld(V, F, 2e-3); N2 = np.zeros((len(keep), 3)); idx = np.zeros(len(V), int)
    for f, g in zip(F, G):
        for i, j in zip(f, g): idx[i] = j
    np.add.at(N2, idx, N); V, N = V[keep], normalize(N2); F = []
    X = []
    for f, t in zip(G, T): g = np.cross(V[f[1]] - V[f[0]], V[f[2]] - V[f[0]]) + np.cross(V[f[2]] - V[f[0]], V[f[3]] - V[f[0]]); fl = g @ N[list(f)].sum(0) < 0; F.append(f[::-1] if fl else f); X.append(t[::-1] if fl else t)
    M.add(V, F, N, X, (0, 0, 0, 0, 0, 0), 'main' if not low else 'main', 'outer')
CH_TH = dict(cap=(-TH1 - 4., TH1 + 4.), nape=(TH1 - 10., 370. - TH1))
CUT_U = [-TH1, -94., -79., -63., -48., -31., -13., 6., 24., 43., 59., 75., 91., TH1]; CUT_L = [TH1 - 9., 121., 135., 151., 168., 188., 207., 223., 237., 369. - TH1]
QS = np.r_[0., .012, .03, .055, .09, .13, .18, .24, .295, .335, .375, .415, .46, .51, .57, .63, .71, .79, .86, .92, .965, 1., 1.05, 1.1, 1.2, 1.35]
def rim(M):
    """lower edge of the upper sheet: rolled in, so it lies on the hair of the nape with some thickness"""
    for sg in (1, -1):
        q = QS; P0 = comb(sg * TH1, q); P1 = comb(sg * (TH1 + 1.3), q, up=-.10); P2 = comb(sg * (TH1 + 1.6), q, up=-.30); P3 = comb(sg * (TH1 - 1.5), q, up=-.52); P = np.stack([P0, P1, P2, P3], 1); N = np.stack([normalize(P0 - C0) * .6 + normalize(P1 - P3) * .5, normalize(P1 - P3) + normalize(P0 - C0) * .2, normalize(P1 - P3) - normalize(P0 - C0) * .4, -normalize(P0 - C0)], 1); V, F = sheet(P); s = (118. - rho(np.full(len(q), TH1), np.clip(q, 0, 1))) * .1963; U = np.stack([uv('cap', .982 if sg > 0 else .018, s), uv('cap', .994 if sg > 0 else .006, s), uv('cap', .996 if sg > 0 else .004, s), uv('cap', .996 if sg > 0 else .004, s)], 1).reshape(-1, 2); G = outward(V, F, N.reshape(-1, 3)); M.add(V, G, N.reshape(-1, 3), [U[list(f)] for f in G], (0, 0, 0, 0, 0, 0), 'main', 'outer', np.tile([1., 1., .5, 0.], len(q)))
# ------------------------------------------------------------------ fringe
PF = 63.; ZB = 9.4
# partings of the fringe: x at the height of the brow, height of the apex, half width of the gap at the tips to the left and to the right of it
CUTS = [(-7.6, 11.3, .05, .05), (-6.75, 12.9, .10, .10), (-4.15, 15.9, 1.50, 1.15), (-1.25, 12.6, .06, .06), (-.35, 10.8, .02, .02), (1.35, 12.2, .05, .05), (3.35, 13.4, .06, .06), (5.35, 12.0, .05, .05), (6.75, 13.2, .07, .07), (7.6, 11.6, .05, .05)]
LAM = pch([10., 22., 47., 65., 85., 100., 118.], [14., 17., 34., 47.5, 56.5, 59., 59.5]); CA = np.array([0., 9., 11.])          # sideways angle of the outermost strand over the way from the crown (0) to the front (90); centre of the volume of hair_a
def fan(p, psi, d=0.):
    """points of the fringe: strands start side by side along a short arc on the crown and spread a little on their way down.  p: -1..1 across, psi: degrees from the crown to the front"""
    p, psi = np.broadcast_arrays(np.asarray(p, float), np.asarray(psi, float)); l, a = np.radians(p * LAM(psi)), np.radians(psi); u = np.stack([np.sin(l), -np.cos(l) * np.sin(a), np.cos(l) * np.cos(a)], -1); X = ha._surf('bang', (CA + 12 * u) * (1, -1, 1)) * (1, -1, 1)
    th, r = polar(X); e = edge(np.abs(th)); q = np.clip((e - r) / (e - RT), 0, 1); t = psi - start(p); up = np.interp(t, [0, 3, 9, 22], [-.36, -.12, .08, .26]); Y = C0 + (skull(th, r) + lift(th, q, False) + up)[..., None] * ray(th, r); w = smooth01(t, 4., 42.)[..., None]; return Y * (1 - w) + X * w + d * u * smooth01(t, 0., 9.)[..., None]
def start(p): p = np.abs(np.asarray(p, float)); return 14. + 10. * p ** 2 + 15. * p ** 6          # where the strands start: a round arch across the crown
def comb_locks(out, inn, S, cuts, zend, rng, tau, thick=.36, tip=1.3, w1=.08, dip=.10, lift=.10, bulge=.13, var=.16, flick=None, lean=lambda p: 0.):
    """the sheet S cut into locks from the tips up: partings [(p, row of the apex, gap left, gap right, depth of the groove)], borders included.  Tips are rounded, every lock is a little longer or shorter than its neighbour"""
    fr = np.linspace(0, S.n - 1, 500); step = lambda r: float(np.interp(r, np.arange(S.n - 1) + .5, np.linalg.norm(np.diff(S.X[:, len(S.phi) // 2], axis=0), axis=1)))
    for i, ((c0, r0, _, g0, d0), (c1, r1, g1, _, d1)) in enumerate(zip(cuts[:-1], cuts[1:])):
        mid = (c0 + c1) / 2; end = float(S.row(zend(mid) + rng.normal(0, var), mid)); cme = np.interp(end, fr, S.cm); W = (c1 - c0) * cme; nc = int(np.clip(round(W / .42) + 2, 5, 10)); s = np.linspace(-1, 1, nc); lf, dx, sk_ = rng.uniform(-.3, 1.) * lift, rng.normal(0, .10), float(np.clip(lean(mid) + rng.uniform(-.12, .12), -1, 1)); P, N, I, U = [], [], [], []; small = min(W / 1.2, 1.); tq = min(tip, .95 * W + .15) / max(end * step(end), 1e-6)          # length of the rounded end
        for t in tau:
            Rm = end * t; cm = np.interp(Rm, fr, S.cm); a0, a1 = (np.clip((Rm - r) / max(end - r, 1e-6), 0, 1) ** .82 if r < end else 0. for r in (r0, r1)); l, r = c0 + g0 * a0 / cm, c1 - g1 * a1 / cm; k = np.clip((t - 1 + tq) / tq, 0, 1); f = max((1 - k ** 2.3) ** .56, w1); h = (r - l) / 2; p = (l + r) / 2 + sk_ * h * (1 - f) + dx * a0 * a1 * t ** 3 / cm + s * h * f
            R = Rm - dip * small * np.abs(s) ** 2.8 * (1 - .85 * sk_ * np.sign(s)) * smooth01(t, .74, 1.) ** 1.5 / step(end); X, n = S.at(R, p); bul = 1 - np.abs(s) ** 2.4; far = smooth01(Rm, 2., 9.); o = -far * (d0 * np.exp(-((s + 1) * h * cm / .38) ** 1.3) + d1 * np.exp(-((1 - s) * h * cm / .38) ** 1.3)) + far * (lf * min(a0, a1) + bulge * small * bul)
            X = X + (flick(p, t) if flick is not None else 0.); th = thick * small * bul * (.55 + .45 * smooth01(t, .3, .8)) * (1 - .55 * k ** 2) + .02; P.append(X + n * o[:, None]); N.append(n); I.append(X + n * (o - th)[:, None]); U.append(np.c_[p, R, S.fS.ev(np.clip(R, 0, S.n - 1), p), 0 * p, 0 * p + i, 0 * p])
        P, N, I, U = map(np.array, (P, N, I, U)); out.add(P, N, U); inn is None or inn.add(I, -N, U)
TAU = np.r_[0., .035, .08, .14, .20, .26, .32, .38, .44, .50, .56, .62, .68, .74, .79, .84, .88, .905, .928, .948, .965, .979, .990, .997, 1.]
def fringe(M, seed=5):
    rng = np.random.default_rng(seed); pg = np.linspace(-PF, PF, 55); q_ = np.r_[0., .03, .075, .13, .19, .25, .31, .37, .43, .49, .55, .61, .67, .73, .79, .85, .90, .95, 1.]; a0 = start(pg / PF); grid = lambda d: ha.Sheet(pg, np.stack([fan(pg / PF, a0 + (111. - a0) * t, d) for t in q_]) * (1, -1, 1)); S = grid(0.); zq = 10.3
    ph = lambda x, z: float(np.interp(x, S.at(np.full(200, S.row(z, 0.)), np.linspace(-PF, PF, 200))[0][:, 0], np.linspace(-PF, PF, 200))); xs = lambda p: float(S.at(np.array([S.row(zq, 0.)]), np.array([float(p)]))[0][0, 0])
    zend = lambda p: (lambda x: ZB + .22 * smooth01(x, -3.2, -1.8) * (1 - smooth01(x, -1.8, .5)) - 1.25 * smooth01(np.abs(x), 5.9, 8.1))(xs(p)); LN = pch([-9., -5., -3., 1., 3.2, 5., 7.5, 9.], [.2, .35, .9, .95, .6, -.35, -.8, -.8]); lean = lambda p: float(LN(np.clip(xs(p), -9, 9))); pt_ = np.linspace(-PF, PF, 41); lt_ = np.array([lean(a) for a in pt_]); sweep = lambda p, t: np.stack([np.interp(p, pt_, lt_) * (.34 * smooth01(t, .45, 1.) ** 1.5 + .62 * smooth01(t, .80, 1.) ** 2), 0 * p, 0 * p], -1); o, i, u = ha.Bag(), ha.Bag(), ha.Bag()
    C = [(-PF, 99., 0, 0, 0)] + [(ph(x, zq), float(S.row(z, ph(x, zq))), a, b, .15) for x, z, a, b in CUTS] + [(PF, 99., 0, 0, 0)]; comb_locks(o, i, S, C, zend, rng, TAU, flick=sweep, lean=lean, var=.11)
    Q = grid(-.30); X_ = [c[0] for c in CUTS]; mid = [(a + b) / 2 for a, b in zip(X_[:-1], X_[1:]) if -4.15 not in (a, b)]; under = sorted([(x, 11.4, .03, .03) for x in mid] + [(x, z + .3, a + .12, b + .12) for x, z, a, b in CUTS if a > 1])          # darker locks behind, their ends fill the notches between the front ones; only the wedge stays open
    C = [(-PF, 99., 0, 0, 0)] + [(ph(x, zq), float(Q.row(z, ph(x, zq))), a, b, .05) for x, z, a, b in under] + [(PF, 99., 0, 0, 0)]; comb_locks(u, None, Q, C, lambda p: zend(p) + .20, rng, TAU[[0, 4, 8, 11, 13, 15, 17, 19, 21, 22, 23, 24]], thick=0., lift=0., bulge=.05, var=.08, flick=sweep, lean=lean)
    m = ha.Mesh(); o.flush(m, group='bang', side='outer'); i.flush(m, group='bang', side='inner'); u.flush(m, group='bang', side='under'); H = m.get(); K = H['UV']; k = 0
    for a in H['A']:
        f = H['F'][k:k + a['faces']]; k += a['faces']; sl = slice(a['start'], a['start'] + a['count']); q = K[sl]; nm = 'fringe' if a['side'] == 'outer' else 'fringe_in'; T = [uv(nm, (K[list(x), 0] + PF) / (2 * PF), K[list(x), 2]) for x in f]; V = H['V'][sl] * (1, -1, 1); M.add(V, [tuple(j - a['start'] for j in x[::-1]) for x in f], H['NS'][sl] * (1, -1, 1), [t[::-1] for t in T], np.c_[np.ones(len(V)), V[:, 2], V[:, 0], q[:, 0], q[:, 1:3]], 'bang', a['side'], .8 * smooth01(q[:, 1], 1., 5.) if a['side'] == 'outer' else 0.)          # no outline where the strands begin
    return S
# ------------------------------------------------------------------ tail
AX = [TIE + ET * 1.2, TIE + ET * 2.6, (0, 21.25, 18.75), (.05, 22.45, 17.95), (.1, 23.1, 16.0), (.35, 23.3, 12.6), (.7, 22.9, 7.5), (.55, 22.4, 2.), (-.25, 22.4, -3.5), (-1.1, 22.7, -9.), (-1.3, 22.7, -14.), (-1.1, 22.4, -17.)]
_ax, LEN = curve(AX)
_s = [0, .05, .10, .18, .30, .46, .62, .76, .88, 1.]; _wa, _wb = pch(_s, [1.40, 1.45, 2.0, 2.9, 3.25, 3.5, 4.2, 4.3, 3.6, 2.6]), pch(_s, [1.40, 1.45, 1.8, 2.2, 2.35, 2.5, 3.0, 3.0, 2.6, 2.0])          # half width and half depth of the tail
def axis(t):
    """middle of the tail, its direction, the side that looks away from the back, for t 0..1"""
    t = np.asarray(t, float); P = _ax(np.clip(t, 0, 1)); T = normalize(_ax(np.clip(t + .01, 0, 1)) - _ax(np.clip(t - .01, 0, 1))); N = normalize(np.cross(np.broadcast_to(EX, T.shape), T)); return P, T, N, np.cross(T, N)
TT = np.r_[np.linspace(0, .20, 13), np.linspace(.20, .72, 17)[1:], np.linspace(.72, 1., 20)[1:]]
# four bundles into which the tail falls apart: share of the length, sideways and backwards position (cm from the middle of the tail) along the way, then where the end begins to roll, how far (degrees, + to her left) and how much it leans backwards
_q = [.36, .50, .62, .74, .86, 1.]
BUNDLE = [(.90, [1.6, 2.7, 3.5, 3.3, 2.3, 1.2], [.2, .2, .4, .8, 1.1, 1.2], .76, -165., .30), (1., [.5, 1.0, 2.0, 1.9, .7, -.7], [.9, 1.3, 1.0, .3, -.1, .1], .82, -120., .40), (.95, [-.6, -1.2, -.7, .3, .1, -.9], [-.3, -.6, -.5, .0, .6, .6], .78, -185., .05), (.86, [-1.7, -2.7, -3.2, -3.0, -2.9, -3.4], [.3, .2, .5, 1.0, 1.2, 1.2], .72, -215., .55)]
def bundle(k):
    """middle of a bundle for every TT with its frame: sideways and backwards"""
    te, bx, bn, t0, roll, lean = BUNDLE[k]; q = TT * te; P, T, N, B = axis(q); c = np.clip(TT, _q[0], 1.); X = P + B * pch(_q, bx)(c)[:, None] + N * pch(_q, bn)(c)[:, None]; T = normalize(np.gradient(X, axis=0)); j = int(np.searchsorted(TT, t0)); ds = np.linalg.norm(np.diff(X, axis=0), axis=1); t = T[j]; ax = normalize(np.cross(t, normalize(B[j] * np.sign(roll) + N[j] * lean))); Bk, Nk = B.copy(), N.copy()
    for i in range(j + 1, len(TT)):
        a = np.radians(abs(roll)) * ((TT[i] - TT[j]) / (1 - TT[j])) ** 1.45; r = lambda v: v * np.cos(a) + np.cross(ax, v) * np.sin(a) + ax * (ax @ v) * (1 - np.cos(a)); T[i] = r(t); X[i] = X[i - 1] + ds[i - 1] * T[i]; Bk[i], Nk[i] = r(B[j]), r(N[j])
    B2 = normalize(Bk - T * (Bk * T).sum(1, keepdims=True)); return X, T, np.cross(B2, T), B2, te
def tail(M, seed=3):
    """locks around a common middle: narrow in the band, wider below; from the middle on they gather into bundles that wave and end in loose curls of their own"""
    rng = np.random.default_rng(seed); n = len(TT); A0 = np.linspace(-180, 180, 12)[:-1] + 14; BK = [bundle(k) for k in range(4)]
    for i in range(NT):
        ring = i < 11; a0 = A0[i] + rng.uniform(-6, 6) if ring else [-110, 70, -10, 175][i - 11] + rng.uniform(-8, 8); out = [1., .86][i % 2] if ring else .42; k = 3 - int(np.clip(np.searchsorted([-.55, .02, .60], np.sin(np.radians(a0 + 20)) * out), 0, 3)); C, Tk, Nk, Bk, te = BK[k]; q = TT * te; P, T, N, B = axis(q)
        al = np.radians(a0 + 26 * q ** 1.3); g = smooth01(q, .12, .40); r = out * (1 - .08 * g) - .04 + .05 * np.sin(q * 5 + i) * g; lat, dep = _wa(q) * r * np.sin(al), _wb(q) * r * np.cos(al); E = P + B * lat[:, None] + N * dep[:, None]
        m = int(np.searchsorted(TT, .42)); l0, d0 = (E[m] - C[m]) @ B[m], (E[m] - C[m]) @ N[m]; f = np.interp(TT, [.42, .70, .86, 1.], [1., .72, .50, .10]); wv = .30 * np.sin(q * LEN / 2.2 + i * 1.7) * smooth01(TT, .4, .7) * (1 - smooth01(TT, .85, 1.)); S = C + Bk * (np.clip(l0, -1.5, 1.5) * f + wv)[:, None] + Nk * (np.clip(d0, -1.7, 1.7) * f)[:, None]; j = smooth01(TT, .30, .66)[:, None]; X = E * (1 - j) + S * j
        cut = rng.uniform(.93, 1.) if ring else rng.uniform(.88, .95); Y = np.stack([np.interp(TT * cut, TT, X[:, c]) for c in range(3)], -1); X = Y
        for _ in range(3): X[2:-2] = X[2:-2] * .5 + .25 * (X[1:-3] + X[3:-1])
        o = normalize(N * np.cos(al)[:, None] + B * np.sin(al)[:, None]); o2 = normalize(Nk * np.cos(al)[:, None] + Bk * np.sin(al)[:, None]); o = normalize(o * (1 - j) + o2 * j); w0 = rng.uniform(1.35, 1.65) if ring else rng.uniform(1.1, 1.35); w = w0 * np.interp(TT, [0, .05, .14, .35, .60, .74, .84, .93, 1.], [.50, .54, .82, 1., 1.02, .90, .62, .32, .02]); h = np.interp(TT, [0, .1, .4, .72, .9, 1.], [.35, .50, .66, .64, .42, .03]); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(X, axis=0), axis=1))]
        lock(M, X, o, w, h, h * .6, f'tail{i}', 'tail_in', s, np.c_[np.full(n, 3), q * cut, np.full(n, a0), np.full(n, i), s, np.full(n, k)], no=9, base=o, soft=.40)
# ------------------------------------------------------------------ ribbon
def strip(M, P, W, w, th, kind, s0=0., name='rib', ow=1., cup=0., skew=0.):
    """flat band with thickness along the path P; W: direction across it, cup: how far its edges bend over, skew: slant of the cut end"""
    n = len(P); T = normalize(np.gradient(P, axis=0)); W = normalize(W - T * (W * T).sum(-1, keepdims=True)); N = np.cross(W, T); w = np.broadcast_to(w, (n,)); cup = np.broadcast_to(cup, (n,)); s = s0 + np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; a = np.linspace(-1, 1, 7); V, F, U, G = [], [], [], []; z = smooth01(np.linspace(0, 1, n), .80, 1.) ** 2
    for j in range(n):
        for sg in (1, -1):
            for c in a * sg: V.append(P[j] + W[j] * c * w[j] + T[j] * c * skew * z[j] - N[j] * cup[j] * c * c + N[j] * sg * th / 2 * (1 - .35 * abs(c) ** 6)); G.append(N[j] * sg * (1 - .5 * abs(c) ** 8) + W[j] * c * (abs(c) ** 7 + sg * 2 * cup[j] / max(w[j], .1)))
    m = 2 * len(a); x = np.r_[(a + 1) / 2, (1 - a) / 2]
    for j in range(n - 1):
        for k in range(m): q = (k + 1) % m; F.append((j * m + k, j * m + q, (j + 1) * m + q, (j + 1) * m + k)); U.append(uv(name, x[[k, q, q, k]], s[[j, j, j + 1, j + 1]]))
    F.append(tuple(range(m))); U.append(uv(name, x, np.full(m, s[0]))); F.append(tuple((n - 1) * m + k for k in range(m))); U.append(uv(name, x, np.full(m, s[-1]))); V, G = np.array(V), np.array(G); H, X = [], []
    for f, u in zip(F, U): g = outward(V, [f], G)[0]; H.append(g); X.append(u if g == f else u[::-1])
    M.add(V, H, G, X, np.repeat(np.atleast_2d(kind) if np.ndim(kind) > 1 else np.tile(kind, (n, 1)), m, 0), 'ribbon', 'outer', ow)
KNOT = TIE + ET * 1.95 + EU * 1.95          # it sits on the upper side of the tail
def bow(sg):
    """middle line of a loop, from the knot and back to it; her right one stands out to the side, the left one droops"""
    P = [(-.2, 0, 0), (-1.5, -.1, .8), (-3.6, .1, 1.3), (-6.3, .35, 1.1), (-8.7, .55, 0.), (-10.1, .6, -2.), (-10., .5, -4.0), (-8.5, .35, -5.0), (-6.2, .2, -4.0), (-3.2, .1, -1.8), (-.4, 0, -.35)] if sg < 0 else [(.2, 0, 0), (1.5, -.1, .75), (3.4, .1, .95), (5.7, .35, 0.), (7.5, .55, -2.2), (8.1, .55, -4.9), (7.3, .4, -7.0), (5.8, .25, -6.9), (4.3, .15, -4.6), (2.4, .1, -1.9), (.4, 0, -.35)]
    P = np.array(P, float); P[1:-1, 1] += .35; return curve(KNOT + P)[0]
def ribbon_end(sg): K = KNOT; l = 1.6 * (sg > 0); return curve([K + EX * sg * .3 - EU * .1, K + (sg * 1.35, .35, .15), K + (sg * 2.75, .75, -1.2), K + (sg * 3.75, 1.1, -4.4), K + (sg * 3.85, 1.35, -8.6), K + (sg * 3.45, 1.2, -13.), K + (sg * 3.65, .7, -17. - l), K + (sg * 4.0, .55, -19.4 - l)])[0]
def ribbon(M):
    c = TIE + ET * 1.95; a = np.linspace(0, 2 * np.pi, 25); R = 1.66; P = c + np.cos(a)[:, None] * EU * R + np.sin(a)[:, None] * EX * R; strip(M, P, np.tile(ET, (25, 1)), .75, .16, (0, 0, 0, 0, 0, 0))
    K = KNOT
    for sg in (1, -1):
        f = bow(sg); n = 34; q = np.linspace(0, 1, n); P = f(q); w = np.interp(q, [0, .06, .2, .5, .8, 1.], [.5, .8, 1.5, 1.75, 1.5, .55]); m = KNOT + (4.4, .3, -1.6) if sg > 0 else KNOT + (-5.6, .3, -1.2); R = (P - m) * (1, 0, 1); R = normalize(R); fl = np.radians(38. - 12. * np.exp(-((q - .53) / .12) ** 2)) * smooth01(q, .02, .24) * (1 - smooth01(q, .80, .98)); Y = normalize(ET * .55 + np.array([0, .8, .1])); W = np.cos(fl)[:, None] * Y + np.sin(fl)[:, None] * R          # the loops open like a funnel towards the back
        strip(M, P, W, w, .13, np.c_[np.full(n, 5), q, np.full((n, 1), sg), np.zeros((n, 3))], cup=.22 * np.sin(np.pi * q))
        f = ribbon_end(sg); n = 32; q = np.linspace(0, 1, n); P = f(q) + np.stack([.22 * sg * np.sin(q * 9.), .25 * np.sin(q * 7.5 + 1.), 0 * q], -1) * smooth01(q, .1, .4)[:, None]; w = np.interp(q, [0, .08, .3, 1.], [.5, .72, 1.0, 1.15]); tw = np.radians(sg * (12 + 34 * q + 14 * np.sin(q * 8.))); W = np.stack([np.sin(tw), np.cos(tw), 0 * q], -1); strip(M, P, W, w, .12, np.c_[np.full(n, 4), q, np.full((n, 1), sg), np.zeros((n, 3))], cup=.10, skew=.55 * sg)
    # knot: a short pillow across the bow
    q = np.linspace(-1, 1, 9); P = K + EU * (.42 - .95 * np.abs(q) ** 2.2)[:, None] + ET * (q * .95)[:, None]; strip(M, P, np.tile(EX, (9, 1)), .78 - .12 * np.abs(q) ** 2, .75, (0, 0, 0, 0, 0, 0), name='knot')
# ------------------------------------------------------------------ loose locks
def onhead(p, d):
    """the point at the depth and height of p that lies d cm off the skin at the side of the head"""
    x = np.sign(p[0]) * 7.6; q = np.array([x, p[1], p[2]], float); th, r = polar(q); u = ray(th, r); return C0 + (skull(th, r) + d) * u
def temple(sg): """points of the short lock in front of the ear"""; d = .35 * (sg > 0); at = lambda sg, y, z, d: onhead((sg, y, z), d); return [at(sg, 1.7, 15.0, .15), at(sg, 3.2, 13.2, .95), at(sg, 4.3, 11.2, .75), at(sg, 4.75, 9.2, .50), at(sg, 4.55, 7.5 + d, .42), at(sg, 4.8, 6.3 + d, .55), at(sg, 5.7, 5.75 + d, .95)]
def loose(M, S):
    def put(pts, w, h, out, s0=0., n=20, e=.05, tag=0): f, L = curve(pts); q = np.linspace(0, 1, n); P = f(q); o = normalize(P - np.asarray(out, float)); lock(M, P, o, w * np.interp(q, [0, .15, .35, .6, .85, 1.], [.02, .20, .66, 1., .70, e]), h * np.interp(q, [0, .15, .4, .8, 1.], [.03, .22, .85, .9, .1]), h * .5 * np.interp(q, [0, .2, .8, 1.], [.5, 1., .9, .1]), 'thin', 'tail_in', s0 + q * L, np.c_[np.full(n, 2), q, np.full((n, 1), np.sign(P[-1, 0])), np.full((n, 1), tag), np.zeros((n, 2))], no=5, ni=1, base=o, soft=.4, group='accent', ow=.7)
    at = lambda sg, y, z, d: onhead((sg, y, z), d)
    for sg in (1, -1):
        d = .35 * (sg > 0); c = np.array([0, 7., 10.])
        put(temple(sg), .74, .28, c, tag=1)
        put([at(sg, 3.8, 14.1, .15), at(sg, 5.6, 12.3, .80), at(sg, 6.75, 10.6, .55), at(sg, 6.95, 8.9, .40), at(sg, 6.6, 7.5 - d, .42), at(sg, 6.75, 6.7 - d, .70)], .20, .14, c, tag=2)
        put([at(sg, 4.9, 14.1, .15), at(sg, 7.2, 12.3, .85), (sg * 9.05, 9.2, 11.2), (sg * 9.75, 10.9, 9.9), (sg * 10.0, 11.7, 8.2 + d), (sg * 10.45, 12.2, 6.9 + d)], .17, .12, np.array([0, 9., 10.]), tag=3)
def build(seed=11):
    M = Mesh(); strips(M, CUT_L, True, seed, 'nape', QS, .10); strips(M, CUT_U, False, seed + 1, 'cap', QS, .15); rim(M); S = fringe(M); tail(M); ribbon(M); loose(M, S)
    V, N = np.concatenate(M.V), np.concatenate(M.N); return dict(V=V * (1, -1, 1), F=[f[::-1] for f in M.F], NS=N * (1, -1, 1), T=[t[::-1] for t in M.T], K=np.concatenate(M.K), A=M.A, OW=np.concatenate(M.OW))

# ------------------------------------------------------------------ textures
RING_CAP = ([0, 20, 45, 70, 95, 120], [57., 58., 61., 66., 72., 80.])          # distance from the tie (degrees) at which the highlight crosses the combed hair
NAVY = '#282d4c'
def seam(th, r):
    """distance (cm, over the head) of a place on the combed hair from the outer edge of the fringe"""
    from scipy.spatial import cKDTree; t = np.linspace(0, 1, 160); L = []
    for p in (-1., 1.): a = start(p) + (111. - start(p)) * t; L.append(fan(np.full(160, p), a))
    p = np.linspace(-1, 1, 160); L.append(fan(p, start(p) + 2.5)); a, b = polar(np.concatenate(L)); d, _ = cKDTree(ray(a, b) * 11.24).query((ray(th, r) * 11.24).reshape(-1, 3), distance_upper_bound=3.); return np.minimum(d, 3.).reshape(np.shape(th))
def image(W=2048):
    """same black as hair A: quiet base, thin dark parting lines, thin light strands, one jagged highlight over crown, fringe and the bend of the tail; the ribbon is navy like the tie"""
    from paint import hexc, mix, vnoise, hash2
    C = np.zeros((W, W, 3)) + hexc('#1c1c1d'); H = np.zeros((W, W)); M = np.zeros((W, W, 3)); M[..., 0] = 1.; RG = np.full((W, W), .5); y_, x_ = np.mgrid[0:W, 0:W].astype(np.float32); pad = 5 / W
    def strands(ph, s, k): q = ph + .9 * np.sin(s * .11 + ph * .05) * smooth01(s, 5, 40); f = lambda m, sd, ls: vnoise(q * m + 777., s * ls + 3., sd + k); return f(.17, 3, .014), f(.62, 2, .018), f(2.1, 1, .022), f(4.4, 4, .03)
    def clumps(ph, s, k, w): q = (ph + 3.4 * (vnoise(ph * .045 + 40., s * .012 + k, 9 + k) - .5) + .45 * np.sin(s * .06 + ph * .11 + k)) / w; q = q + .33 * np.sin(q * 1.9 + k); i = np.floor(q); x = 2 * (q - i) - 1; return 1 - np.abs(x) ** 2.4, hash2(i, i * 0 + 3, 11 + k), np.exp(-((1 - np.abs(x)) * w / 1.25) ** 1.5) * smooth01(vnoise(i * .77 + 5., s * .06, 21 + k), .25, .6)
    for name, (u0, u1, v0, v1, L) in CH.items():
        sl = np.s_[max(int((v0 - pad) * W), 0):int(np.ceil((v1 + pad) * W)), max(int((u0 - pad) * W), 0):int(np.ceil((u1 + pad) * W))]; a = np.clip(((x_[sl] + .5) / W - u0) / (u1 - u0), 0, 1); s = np.clip(((y_[sl] + .5) / W - v0) / (v1 - v0), 0, 1) * L; x = 2 * a - 1; kind = name.rstrip('0123456789'); no = int(name[4:]) if kind == 'tail' else 0
        if kind in ('rib', 'knot'):
            rib = .5 + .5 * np.sin(s * 2 * np.pi / .16); e = smooth01(np.abs(x), .80, .84) * (1 - smooth01(np.abs(x), .87, .91)); n = vnoise(a * 3 + 5, s * .35, 4) - .5; c = mix(hexc(NAVY), hexc('#3b4268'), np.clip(.30 + .5 * n + .10 * rib, 0, 1)); c = mix(c, hexc('#191d36'), e * .55); c = c * (1 - .22 * smooth01(np.abs(x), .93, 1.))[..., None]; C[sl] = c; H[sl] = .012 * rib - .02 * e; RG[sl] = .56; M[sl][..., 2] = .3; continue
        k = dict(cap=0, fringe=0, nape=40, tail=60 + 3 * no, thin=90, cap_in=20, fringe_in=24, tail_in=28)[kind if kind in ('cap', 'fringe', 'nape', 'thin', 'tail') else name]; low = name.endswith('_in') or kind == 'nape'
        th = CH_TH[kind][0] + (CH_TH[kind][1] - CH_TH[kind][0]) * a if kind in CH_TH else None; ph = th if th is not None else (2 * a - 1) * PF if kind.startswith('fringe') else a * 13. + 41. * no if kind == 'tail' else a * 3.2 + 500. if kind == 'thin' else a * 60. + 300.
        wide, mid, fine, thin = strands(ph, s, k); b1, t1, e1 = clumps(ph, s, 1 + k, 13.5); b2, t2, e2 = clumps(ph + 31., s, 4 + k, 6.2); b3, t3, e3 = clumps(ph * 1.03 + 11., s, 7 + k, 2.9); edge = np.clip(.75 * e1 + .55 * e2 + .34 * e3, 0, 1)
        g = np.clip(.5 + .55 * (mid - .5) + .55 * (fine - .5) + .34 * (thin - .5) + .30 * (t2 - .5) + .22 * (wide - .5), 0, 1); lite = smooth01(thin * .55 + fine * .45, .60, .80); c = mix(hexc('#1a1a1b'), hexc('#303031'), g); c = mix(c, hexc('#454546'), lite * .40); jag = (np.abs(np.mod(ph / 5.1 + 1.3 * vnoise(ph * .09, s * 0 + 2., 31), 1.) * 2 - 1) - .5) * .50 + (fine - .5) * .55 + (mid - .5) * .8; ring = np.zeros_like(s)
        if kind in ('cap', 'fringe'):
            if kind == 'cap': r = 118. - s / .1963; j = np.clip(np.searchsorted(CUT_U, th) - 1, 0, len(CUT_U) - 2); lo, hi = np.array(CUT_U)[j], np.array(CUT_U)[j + 1]; b_ = 2 * (th - lo) / (hi - lo) - 1; edge = np.maximum(edge * .8, np.exp(-(np.clip(1 - np.abs(b_), 0, 1) * (hi - lo) / 2.2) ** 1.4) * .9); q = (np.interp(np.abs(th), *RING_CAP) - r + 5. * (hash2(j * 1., j * 0 + 1., 5) - .5) - 3. * b_ ** 2) * .1963 - jag * .7; sm = seam(th, r); far = smooth01(np.abs(th), 118, 84); top = smooth01(q, -.75, -.40); cap = np.exp(-(q / 3.2) ** 2) * .55 * (1 - top); fade = far * (1 - .45 * smooth01(np.abs(th), 35, 85))
            else: q = s - np.interp(np.abs(ph), [0, 15, 30, 45, 57, 65], [8.9, 8.9, 8.6, 8.0, 7.4, 7.0]) - jag * .62; top = smooth01(q, -.62, -.40); cap = (1 - top) * np.exp(-np.clip(-q, 0, None) / 1.7) * .62; fade = 1.
            if kind == 'fringe': c = c * (1 - .55 * np.exp(-(s / (.7 + 1.5 * fine + 1.1 * mid)) ** 1.6))[..., None]          # the strands come out from under the combed hair
            c = mix(c, mix(hexc('#525253'), hexc('#666667'), g), cap * fade); zone = top * (1 - smooth01(q, 1.4, 2.6)); edge = edge * (1 - zone) + np.clip(.80 * e1 + .14 * e2, 0, 1) * zone; ring = top * (1 - smooth01(q, .10 + .40 * mid, 1.25 + .75 * mid)) * (.86 + .14 * smooth01(fine, .3, .6)) * (1 - .75 * edge) * fade; c = mix(c, hexc('#a0a4b0'), ring * .72); down = top * np.exp(-np.clip(q - .7, 0, None) / 1.5) * fade; c = mix(c, mix(hexc('#333335'), hexc('#57575a'), smooth01(fine * .6 + mid * .4, .30, .75)), down * .42)
            if kind == 'cap': rl = np.exp(-((sm - .42) / .13) ** 2) * smooth01(np.abs(th), 6, 30); c = mix(c, hexc('#7d818b'), rl * .34); c = c * (1 - .45 * np.exp(-(np.clip(sm, 0, None) / .22) ** 1.5))[..., None]
        if kind == 'tail':
            q = s - 7.2 - .6 * np.sin(no * 2.4) - jag * 1.1; top = smooth01(q, -.9, -.4); ring = top * (1 - smooth01(q, .5 + .6 * mid, 1.9 + 1.2 * mid)) * (1 - np.abs(x) ** 3.) * (1 - .7 * edge); q2 = s - 25.5 - 1.6 * np.sin(no * 1.7 + 1) - jag * 1.6; r2 = smooth01(q2, -1.6, -.6) * (1 - smooth01(q2, .8, 3.4)) * (1 - np.abs(x) ** 2.4) * (1 - .7 * edge); far = 1. if no < 11 else .25; ring = ring * far; r2 = r2 * far; c = mix(c, mix(hexc('#525253'), hexc('#666667'), g), .26 * far * smooth01(s, 1.5, 5.) * (1 - top)); c = mix(c, hexc('#a0a4b0'), ring * .70); c = mix(c, hexc('#5a5c64'), r2 * .55); ring = np.maximum(ring, .35 * r2); edge = np.maximum(.45 * edge, smooth01(np.abs(x), .80, .97))
        if kind == 'thin': c = mix(c, hexc('#4a4a4d'), .45 * (1 - np.abs(x)))
        if low: c = c * (.80 if kind == 'nape' else .55 if name != 'tail_in' else .60)
        c = c * (1 - (.46 if kind == 'tail' else .62) * edge)[..., None]; C[sl] = c; H[sl] = (.20 * mid + .19 * fine + .10 * thin + .30 * wide) * (.05 if kind == 'tail' else .10) + (0. if kind == 'tail' else .085 * b1) + (.010 if kind == 'tail' else .032) * b2 + .010 * b3; RG[sl] = .40 + .18 * (1 - g); M[sl] = np.stack([np.clip(1 - .35 * edge - .16 * (1 - b1), 0, 1), ring, g], -1)
    return C, H, RG, M
# ------------------------------------------------------------------ what swings
# the tail: four bones in common, then every bundle has three of its own; its curl at the end moves with the last one
QJ = (.045, .14, .25, .355, .46); SJ = (.63, .77, .90); TIPS = ('L', 'CL', 'CR', 'R'); RJ = (.10, .40, .70, 1.); EJ = (.35, .65, 1.); BANG_Z = (14.5, 11.6, 8.9); BANG_X = dict(R=-5., C=0., L=5.)
SPRING = dict(HairTail=dict(stiffness=(.80, .50, .36, .28), drag=.30, gravity=(0., .06, .12, .15), radius=(.016, .020, .024, .026), groups=['PHead', 'PBack']), HairTip=dict(stiffness=(.28, .24, .22), drag=.25, gravity=(.14, .12, .07), radius=(.022, .018, .012), groups=['PHead', 'PBack']),
    HairRibbon=dict(stiffness=(1.5, .55, .35), drag=.35, gravity=(0., .10, .13), radius=(.008, .008, .008), groups=['PRib', 'PBack']), HairBow=dict(stiffness=(14.,), drag=.6, gravity=(0.,), radius=(.01,), groups=['PBow']),
    HairTemple=dict(stiffness=(3., 2.4), drag=.45, gravity=(.02, .03), radius=(.003, .003), groups=['PSide']), BangsP=dict(stiffness=(3.2, 2.8), drag=.45, gravity=(.05, .05), radius=(.008, .008), groups=['PFace']))
def _qj(k): te = BUNDLE[k][0]; return np.r_[QJ, np.array(SJ) * te]          # joints of a bundle in lengths of the tail
def _sheet():
    pg = np.linspace(-PF, PF, 55); a0 = start(pg / PF); return np.stack([fan(pg / PF, a0 + (111. - a0) * t) for t in np.linspace(0, 1, 40)])
def chains():
    """{name: (joints + 1, 3) points in the modelling pose, cm}"""
    import skel as sk; C = dict(HairTail=axis(np.array(QJ))[0])
    for k, n in enumerate(TIPS): X, te = bundle(k)[::4]; t = np.r_[QJ[-1] / te, SJ]; C['HairTip_' + n] = np.stack([np.interp(t, TT, X[:, c]) for c in range(3)], -1)
    for s, m in (('L', 1), ('R', -1)): f = ribbon_end(m); C['HairRibbon_' + s] = f(np.array(RJ)); f = bow(m); C['HairBow_' + s] = np.array([f(np.array([.03]))[0], f(np.array([.45]))[0]]); f = curve(temple(m))[0]; C['HairTemple_' + s] = f(np.array(EJ))
    X = _sheet()
    for n, x in BANG_X.items(): j = int(np.abs(X[-6, :, 0] - x).argmin()); z = X[:, j, 2]; i = int(z.argmax()); C['BangsP_' + n] = np.stack([np.interp(-np.array(BANG_Z), -z[i:], X[i:, j, c]) for c in range(3)], -1)
    return {n: np.array([sk.h2w(p) for p in P]) for n, P in C.items()}
def bones():
    """dicts name, parent, head, tail (modelling pose, cm) and spring (VRM: stiffness, drag, gravity, hit radius in metres, collider groups)"""
    out = []
    for c, P in chains().items():
        k = SPRING[c.split('_')[0]]; par = 'HairTail_4' if c.startswith('HairTip') else 'Head'
        for i in range(len(P) - 1): n = f'{c}_{i + 1}'; out.append(dict(name=n, parent=par, head=P[i].tolist(), tail=P[i + 1].tolist(), spring=dict(stiffness=k['stiffness'][i], drag=k['drag'], gravity=k['gravity'][i], radius=k['radius'][i], colliders=k['groups']))); par = n
    return out
def colliders():
    """[(group, bone, offset, tail or None, radius)], modelling pose, cm.  Tail, ribbon ends and bow each have a skull (and neck) of their own: _clear thins a body for the closest chain that uses it, and the ribbon lies much closer than the others"""
    import skel as sk; A = lambda *v: np.array(v, float); O = [('PFace', 'Head', A(0, .9, 142.2), None, 9.), ('PSide', 'Head', sk.h2w(A(0, 6.5, 9.5)), None, 8.)]
    for g in ('PHead', 'PRib', 'PBow'): O += [(g, 'Head', sk.h2w(C0), None, 13.), (g, 'Head', sk.h2w(A(0, 10.2, 6.)), None, 11.), (g, 'Neck', A(0, 3.9, 125.4), A(0, 3.4, 131.4), 6.)][:1 if g == 'PBow' else 3]
    O += [('PBack',) + o[1:] for o in ha.trunk() if o[0] == 'Back']
    for s, m in (('L', 1.), ('R', -1.)): q = A(m, 1, 1); S, E = sk.SH * q, sk.EL * q; O += [('PBack', 'Shoulder_' + s, A(4.6 * m, 3.4, 124.1), A(11.2 * m, 3.1, 122.9), 3.8), ('PBack', 'UpperArm_' + s, S + (E - S) * .06, S + (E - S) * .6, 4.8)]
    O.append(('PBack', 'UpperChest', A(-20., -4., 116.), A(20., -4., 116.), 14.))          # a wide wall keeps the tail behind the shoulders
    C = chains(); G = ('PFace', 'PSide', 'PHead', 'PRib', 'PBow', 'PBack'); return sorted([_clear(o, C) for o in O], key=lambda o: G.index(o[0]))
def _clear(o, C, gap=.05):
    """a body that would push something out of its modelled place gets thinner until it just does not touch it"""
    g, b, p, q, r = o
    for n, P in C.items():
        k = SPRING[n.split('_')[0]]
        if g not in k['groups']: continue
        t = P[1:]; e = np.zeros(3) if q is None else q - p; h = np.clip((t - p) @ e / max(e @ e, 1e-9), 0, 1)[:, None]; r = min(r, float((np.linalg.norm(t - p - h * e, axis=1) - 100 * np.array(k['radius'])).min()) - gap)
    return g, b, p, q, r
def weights(r, K, P):
    """skin weights in the order of r.names (r: rig.Names).  K: what build() notes for every vertex, first the kind of thing it belongs to"""
    W = np.zeros((len(P), len(r.names))); kind = np.round(K[:, 0]).astype(int); along = lambda x, J: ha.bones_along(-x, -np.asarray(J))
    def add(b, m, w): W[m, r.i(b)] += w
    add('Head', kind == 0, 1.); m = kind == 1; par, H = ha.bones_along(K[m, 1], BANG_Z); add('Head', m, par); C = ha.hats(K[m, 2], sorted(BANG_X.values()))
    for i in range(H.shape[1]):
        for c, n in zip(C.T, 'RCL'): add(f'BangsP_{n}_{i + 1}', m, c * H[:, i])
    for k, t in enumerate(TIPS):
        m = (kind == 3) & (np.round(K[:, 5]) == k); par, H = along(K[m, 1], _qj(k)); add('Head', m, par)
        for i in range(H.shape[1]): add(f'HairTail_{i + 1}' if i < 4 else f'HairTip_{t}_{i - 3}', m, H[:, i])
    for s, g in (('L', K[:, 2] > 0), ('R', K[:, 2] < 0)):
        for name, no, J in (('HairTemple_', 2, EJ), ('HairRibbon_', 4, RJ)):
            m = (kind == no) & g; par, H = along(K[m, 1], J); add('Head', m, par)
            for i in range(H.shape[1]): add(f'{name}{s}_{i + 1}', m, H[:, i])
        m = (kind == 5) & g; w = smooth01(np.minimum(K[m, 1], 1 - K[m, 1]), .03, .32); add('Head', m, 1 - w); add(f'HairBow_{s}_1', m, w)
    return W
def check(H=None): """clearances of the finished hair (cm), see hair_a.check"""; return ha.check(H or build())
