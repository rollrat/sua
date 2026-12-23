"""Collects every generated piece into one list with atlas assignment, paint coordinates (cm) and shading normals.  World cm, Z up, -Y front."""
import numpy as np
from lib.core import *
import skel as sk, face as fc, eyes as ey, headfit, body as bd, ear

class Piece:
    """V, F, uv (per face corner, cm), atlas name, paint key, chart id per face, N optional custom vertex normals, src = name of the piece whose texture is reused (mirrored twin)."""
    def __init__(s, name, V, F, uv, atlas, paint, N=None, src=None, dens=1., chart=None, **k):
        s.name, s.V, s.F, s.uv, s.atlas, s.paint, s.N, s.src, s.dens, s.k = name, np.asarray(V, float), [tuple(int(i) for i in f) for f in F], [np.asarray(u, float)[:, :2] for u in uv], atlas, paint, N, src, dens, k
        s.chart = np.zeros(len(s.F), int) if chart is None else np.asarray(chart, int)
    def mirror(s, name): return Piece(name, s.V * (-1, 1, 1), [f[::-1] for f in s.F], [u[::-1] for u in s.uv], s.atlas, s.paint, None if s.N is None else s.N * (-1, 1, 1), s.name, s.dens, s.chart, **s.k)

# ------------------------------------------------------------------ outfits
INNER = ('tank', 'boxers', 'bust', 'foot')          # with the sleeveless top the feet are bare
def outfit(name):
    """'inner' only with the sleeveless top, 'uniform' only with the uniform, 'both' always"""
    b = name[:-1] if name.endswith('R') else name; return 'inner' if b in INNER else 'both' if b in ('neck', 'arm', 'leg', 'head', 'ear') or b.startswith('hair') or b in BOTH else 'uniform'
BOTH = ('sclera', 'iris', 'eye_hl', 'lash', 'wedge', 'lash_low', 'crease', 'mouth_line', 'brow', 'mouth_in')
PAIRS, LIMB = ('arm', 'leg', 'foot', 'sleeve', 'trim_arm', 'sock', 'loafer', 'strap', 'sole'), ('arm', 'sleeve', 'bust')          # bust: shoulders and neckline that show with the sleeveless top; they go on into the arm without a seam
def darkens(a, b):
    """does piece b throw contact shade on piece a?  Skin and the check outfit are baked without the uniform, the uniform without the check outfit.
    Pieces that move against each other do not darken each other: arm and sleeve against the trunk, left limbs against right ones.  Such a shade would stay behind as a dirty patch when the arm goes up"""
    x, y = [n[:-1] if n.endswith('R') and n[:-1] in PAIRS else n for n in (a, b)]; A, B = outfit(a), outfit(b)
    if x in PAIRS and y in PAIRS and (a == x) != (b == y): return False
    if (x in LIMB) != (y in LIMB) and 'trim_arm' not in (x, y): return False
    return B != 'uniform' if A == 'inner' or x in ('neck', 'arm', 'leg', 'head', 'ear') else B != 'inner'
# ------------------------------------------------------------------ head
UC, ZC = 8.6, 14.2                                                     # inside this window the face keeps full texel density; the rest is squeezed
BAND = np.array([[1.5, 8.6, 20.5], [3.6, 8.6, 21.], [4.3, 9., 20.5], [4.9, 9.8, 17.], [5.5, 10.4, 15.1], [6.3, 10.7, 14.5], [7.5, 11., 14.6], [9., 11.2, 14.8], [9.9, 11.1, 14.5], [10.5, 10.8, 13.9], [11.2, 10.1, 13.2], [12.2, 9.1, 12.1], [13.1, 8.6, 11.4], [14.2, 8.6, 11.]])          # height z, |u| from .. to: the strip along the hairline (temple, behind the ear, nape) gets most of the texels beside the face, the black scalp behind it next to none
def warp(uz, um):
    """unrolled coordinates -> chart; um: largest |u|, it stays where a plain squeeze by .20 puts it (the size of the chart, and with it the place of every texel of the face, hangs on it)"""
    u, z = uz[..., 0], uz[..., 1]; a = np.abs(u); lo, hi = [np.interp(z, BAND[:, 0], BAND[:, k]) for k in (1, 2)]; k = ((um - UC) * .20 - (lo - UC) * .16 - (um - hi) * .02) / (hi - lo)
    b = UC + (np.minimum(a, lo) - UC) * .16 + np.clip(a - lo, 0, hi - lo) * k + np.maximum(a - hi, 0) * .02; u2 = np.sign(u) * np.where(a > UC, np.where(a >= um, UC + (a - UC) * .20, b), a); z2 = np.where(z > ZC, ZC + (z - ZC) * .28, np.where(z < -.4, -.4 + (z + .4) * .55, z)); return np.stack([u2, z2], -1)
def turned(V, F, A, m=None):
    """quads (only those with m) turned so that they are split along the shorter diagonal by the painter, too, as the exporter does; otherwise lines get jagged where the chart is strongly sheared.  A: per-corner arrays that turn with them"""
    k = np.array([len(f) == 4 and (m is None or m[i]) and np.linalg.norm(V[f[0]] - V[f[2]]) > np.linalg.norm(V[f[1]] - V[f[3]]) * 1.0001 for i, f in enumerate(F)]); r = lambda x: np.roll(np.asarray(x), -1, 0); return [tuple(int(v) for v in r(f)) if q else f for f, q in zip(F, k)], [[r(x) if q else x for x, q in zip(a, k)] for a in A]
_HEAD = {}
def head_topology():
    if not _HEAD:
        V0, _ = fc.cage({}); V, F, mir = fc.full(V0); M, Fa, par = catmull_clark(F, len(V)); X = M @ V; c = np.array([X[list(f)].mean(0) for f in Fa]); a, z = np.abs(c[:, 0]), c[:, 2]
        bag = np.zeros(len(V)); q = np.array([int(v) for r in fc.TP.M[6:] for v in r]); bag[q] = bag[mir[q]] = 1; X = M @ bag; bag = np.array([X[list(f)].mean() for f in Fa]) > .3; S = ~bag & (c[:, 1] < 3.) & (((a < 1.5) & (z > 4.3) & (z < 7.2)) | ((a < 2.3) & (z > 2.0) & (z < 4.5)) | ((a < 3.6) & (z < 1.25) & (c[:, 1] < 2.9))); M2, F2, cuv = refine(M, Fa, S); _HEAD.update(M=M2, F2=F2, Fa=Fa, par=par, F=F, mir=mir, n=len(V0), cuv=cuv)          # nose and mouth get a finer mesh: their silhouettes are seen up close
    return _HEAD
def jawline(u):
    """unrolled height at which the face turns to the underside of the jaw, for every column u.  Everything below it lies in the shade of the head, in one piece down to the neck, and its shading normals are the true ones; above it those of the smooth face"""
    if 'jaw' not in _HEAD:
        from scipy.interpolate import LinearNDInterpolator; from scipy.ndimage import gaussian_filter1d
        T = head_topology(); Vh, uz, V = finished({}); N = vnormals(V, T['F2']); Vf, _, mir = fc.full(Vh); f = np.zeros((len(Vf), 2)); f[mir] = uz * (-1, 1); f[:len(uz)] = uz; X = T['M'] @ f; m = (X[:, 0] > -.6) & (X[:, 1] < 8) & (X[:, 0] < 16); I = LinearNDInterpolator(X[m], N[m] @ np.array([0, -.55, .83])); q, out = np.arange(0, 13.51, .1), []          # turned by so much against a light from the front and above; at the chin it starts below the mouth
        for a in q: zz = np.arange(2.4 if a < 5 else 6., -3., -.02); k = np.nonzero(I(np.c_[np.full(len(zz), a), zz]) < -.70 + .06 * smooth01(a, 7.5, 9.5))[0]; out.append(zz[k[0]] if len(k) else np.nan)
        out = np.array(out); ok = ~np.isnan(out); _HEAD['jaw'] = q, gaussian_filter1d(np.interp(np.r_[-q[:0:-1], q], np.r_[-q[ok][:0:-1], q[ok]], np.r_[out[ok][:0:-1], out[ok]]), 7, mode='nearest')[len(q) - 1:]
    return np.interp(np.abs(u), *_HEAD['jaw'])
def head(P=None):
    """subdivided head for an expression; returns V, F, per-corner unrolled coords, soft normals"""
    T = head_topology(); Vh, uz, V2 = finished(P); V, F, mir = fc.full(Vh); nh = len(fc.TP.F); uv = []
    bag = {int(v) for r in fc.TP.M[6:] for v in r}; sq = np.array([(-.2, -.2), (.2, -.2), (.2, .2), (-.2, .2)])
    for fi, f in enumerate(F):
        g = fc.TP.F[fi] if fi < nh else fc.TP.F[fi - nh][::-1]; w = [i for i in g if int(i) in bag]
        if w: uv.append(fc.MOUTH_PATCH + sq[:len(g)])                     # lining of the mouth: its own dark patch (a chart of its own, see build)
        else: uv.append(uz[list(g)] * ((1, 1) if fi < nh else (-1, 1)))
    uv2 = T['cuv'](subdiv_uv(F, uv, T['par'])); uvf = np.zeros((len(V), 2)); uvf[mir] = uz * (-1, 1); uvf[:len(uz)] = uz; uz2 = T['M'] @ uvf; N = fc.soft_normals(V2, T['F2'], uz2, V2, jawline(uz2[:, 0])); i, n = ring_normals(); N[i] = n; return V2, T['F2'], uv2, N
def outline_width(p):
    """per-vertex outline thickness: none inside the eyelids and lips, on linings or on inner hair"""
    n = len(p.V); base = p.name[:-1] if p.name.endswith('R') and p.src else p.name
    if p.name == 'head': T = head_topology(); h = np.ones(len(fc.cage({})[0])); a = np.ones(T['M'].shape[1]); E, M = fc.TP.E, fc.TP.M; [h.__setitem__(np.asarray(E[i]), v) for i, v in ((3, .75), (4, .15), (5, 0), (6, 0)) if i < len(E)]; [h.__setitem__(np.asarray(M[i]), v) for i, v in ((4, .6), (5, .10), (6, 0), (7, 0), (8, 0)) if i < len(M)]; a[T['mir']] = h; a[:len(h)] = h; a = np.clip(T['M'] @ a, 0, 1); q = p.V - sk.HEAD_OFF; nose = np.exp(-(np.abs(q[:, 0]) / 1.6) ** 4) * smooth01(q[:, 2], 3.8, 4.5) * (1 - smooth01(q[:, 2], 7.0, 8.4)) * smooth01(-q[:, 1], 6., 8.); tip = np.exp(-(np.abs(q[:, 0]) / .85) ** 4 - ((q[:, 2] - 5.45) / .75) ** 4); temple = smooth01(np.abs(q[:, 0]), 5.2, 6.) * smooth01(q[:, 1], 1.2, 2.4) * smooth01(q[:, 2], 10.4, 11.2); return a * smooth01(a, .12, .45) * (1 - nose * (.55 - .19 * tip)) * (1 - temple)          # the nose gets a finer line than the contour, the temples none: there it would flash through the gaps of the long hair
    if 'OW' in p.k: return p.k['OW']
    return np.full(n, dict(sleeve_in=0., skirt_in=0., shorts=0., button=.5, ear=.8, strap=.7, tie_knot=.8, tie_blade=.8).get(base, 0. if p.atlas == 'eye' else 1.))
def planar(V, F, c=(0, 0), k=1.): return [np.c_[V[list(f), 0] - c[0], V[list(f), 2] - c[1]] * k for f in F]
_CG = {}
def finished(P):
    """cage, unrolled coordinates and finished vertices of one expression: face.py makes them, headfit.py lays everything behind the face onto the skull of the base body"""
    Vh, uz, V = finished_old(P); return Vh, uz, V + headfit.move()
def finished_old(P):
    """cage and subdivided vertices of one expression as face.py makes them (cached)"""
    k = tuple(sorted((a, b) for a, b in (P or {}).items() if a not in ('look', 'shock')))
    if k not in _CG: T = head_topology(); Vh, uz = fc.cage(P or {}); V, F, mir = fc.full(Vh); _CG[k] = (Vh, uz, T['M'] @ V)
    return _CG[k]
def loops():
    """vertex loops of the finished mesh: lid margin (from the inner canthus, upper lid first), upper and lower lip contact (centre -> corner)"""
    T = head_topology()
    if 'rim' not in T:
        e = {}
        for (fi, k), f in zip(T['par'], T['Fa']): g = T['F'][fi]; e[frozenset((g[k], g[(k + 1) % len(g)]))] = f[1]
        walk = lambda R, shut: [v for i in range(len(R) if shut else len(R) - 1) for v in (R[i], e[frozenset((R[i], R[(i + 1) % len(R)]))])] + ([] if shut else [R[-1]]); T['rim'] = walk(list(fc.TP.E[4]), True); T['lip'] = walk(list(fc.TP.M[5][:7]), False); T['lipl'] = walk(list(fc.TP.M[5][6:]), False)[::-1]
    return T['rim'], T['lip'], T['lipl']
def eye_parts(P=None):
    """left eye: sclera, iris (painted disc incl. pupil), highlight, lashes, lid lines, brow, mouth line.  returns {name: (V, F, uv)}"""
    P = P or {}; out = dict(sclera=None); rim, lip, lipl = loops(); V0, _, W0 = finished({}); Vh, _, W = finished(P); F2 = head_topology()['F2']; fr = ey.frame(V0); UL0, UL = ey.lid3d(W0, rim), ey.lid3d(W, rim); skin = ey.Skin(W, F2); ic = ey.IRIS['c']; look = P.get('look', (0., 0.))
    sc = 1 - .22 * P.get('shock', 0.)
    v, f, u = ey.iris(fr, sc=sc, shift=look); zu, zl = (np.interp(v[:, 0], c(np.linspace(0, 1, 60))[:, 0], c(np.linspace(0, 1, 60))[:, 2]) for c in UL); cov = (v[:, 2] > zu - .05) | (v[:, 2] < zl + .05); gap = float((v[:, 1] - skin(v[:, 0], v[:, 2]))[cov].min()) if cov.any() else 1.; back = float(np.clip(.05 - gap, 0, .080)) if P and any(P.values()) else 0.; out['iris'] = (v + np.array([0, back, 0]), f, [(q - .5) * 2 for q in u]); v, f = ey.sclera(P, UL0, fr, UL, back); out['sclera'] = (v, f, planar(v, f, ic))
    v, f, u = ey.iris(fr, .09, .081, (3.60, 8.655), shift=look); out['eye_hl'] = (v, f, [(q - .5) * 2 for q in u])
    for nm, (v, f) in (('lash', ey.upper_lash(P, UL, UL0, skin)), ('wedge', ey.wedge(P, UL, UL0, skin)), ('lash_low', ey.lower_lash(P, UL, skin)), ('crease', ey.crease(P, UL, UL0, skin)), ('mouth_line', ey.mouth_line(P, W, lip, skin)), ('brow', ey.brow(P, skin))): out[nm] = (v, f, planar(v, f))
    out['mouth_in'] = mouth_inside(P, W, lip, lipl); return out
def mouth_inside(P, W, lip, lipl):
    """left half of the oral cavity, shaped after the opening itself: back wall, a soft strip of upper teeth that follows the upper lip, a rounded tongue.  uv x: 0..1 zone cavity, 1..2 teeth, 2..3 tongue"""
    U, L = Curve(W[lip], n=500), Curve(W[lipl], n=500); H = max(float(U(0.)[2] - L(0.)[2]), 0.); V, F, UV = [], [], []; n, k = 9, 5; ou = P.get('ou', 0.)
    def grid(rows, cols): b = len(V) - rows * cols; F.extend((b + i * cols + j, b + i * cols + j + 1, b + (i + 1) * cols + j + 1, b + (i + 1) * cols + j) for i in range(rows - 1) for j in range(cols - 1))
    for i, f in enumerate(np.linspace(0, 1, n)):
        u, l = U(f), L(f); d = 1.15 * (1 - f ** 2) ** .5 + .22
        for j, t in enumerate(np.linspace(0, 1, k)): p = u * (1 - t) + l * t; V.append((p[0], p[1] + d, p[2] + (.5 - t) * .5 * (1 - f ** 3))); UV.append((.05 + .9 * f, t))
    grid(n, k); ht = min(.17, .26 * H) * (1 - ou)
    for i, a in enumerate(np.linspace(0, 1, n)):
        f = a * .82; u = U(f); h = ht * max(1 - a ** 3, 0.) ** .7
        for j, (z, y) in enumerate(((.16, .12), (.02, .13), (-h * .8 - .001, .14), (-h - .002, .20))): V.append((u[0], u[1] + y, u[2] + z)); UV.append((1.05 + .9 * a, j / 3))
    grid(n, 4); wt = .74 * float(np.max(L(np.linspace(0, 1, 40))[:, 0])); hz = (.44 + .06 * ou) * H; l0 = L(0.)
    for i, a in enumerate(np.linspace(0, 1, n)):
        x = wt * np.sin(a * np.pi / 2); top = np.cos(a * np.pi / 2) ** .8; s = np.linspace(0, 1, 60); lz = float(np.interp(x, L(s)[:, 0], L(s)[:, 2]))
        for j, (t, y) in enumerate(((0., .30), (.55, .34), (.86, .42), (1., .62), (.9, .95))): zb = min(lz, l0[2] + hz * top) - .12; V.append((x, l0[1] + y + .25 * a * a, zb + (l0[2] + hz * top - .02 - zb) * t)); UV.append((2.05 + .9 * a, j / 4))
    grid(n, 5); V, UV = np.array(V), np.array(UV); G = []
    for f in F:                                                                    # everything faces the opening
        q = np.cross(V[f[1]] - V[f[0]], V[f[2]] - V[f[0]]) + np.cross(V[f[2]] - V[f[0]], V[f[3]] - V[f[0]]); G.append(f if q[1] <= 0 else f[::-1])
    return V, G, [UV[list(f)] for f in G]
def ring_normals():
    """shading normals where the head meets the neck: those of the whole skin, so no seam shows"""
    if 'rn' not in _HEAD:
        T = head_topology(); X = sk.h2w(finished({})[2]); b = bd.border(T['F2']); b = b[X[b, 2] < sk.HEAD_OFF[2] + .5]; P = bd.skin_pieces()['neck']; A = facesum(X, T['F2']); from scipy.spatial import cKDTree
        V = np.r_[P['V'], P['V'] * (-1, 1, 1)]; N = np.r_[P['N'], P['N'] * (-1, 1, 1)]; d, j = cKDTree(V).query(X[b]); assert d.max() < 1e-3, d.max(); _HEAD.update(ring=b, rn=N[j], rx=X[b])
    return _HEAD['ring'], _HEAD['rn']
def facesum(V, F):
    """area-weighted sum of the face normals around every vertex"""
    T = tris(F); c = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]); A = np.zeros_like(V); [np.add.at(A, T[:, k], c) for k in range(3)]; return A
def skin_parts():
    return [Piece(nm, p['V'], p['F'], p['uv'], 'skin', 'skin', N=p['N'], chart=p['chart'], W=p['W']) for nm, p in bd.skin_pieces().items()]
def hair_piece():
    from style import hr
    H = hr.build(); m = np.array([1, -1, 1.]); grp = np.repeat(np.arange(len(H['A'])), [a['faces'] for a in H['A']])          # the mirror (x, d, z) -> (x, -d, z) turns the faces inside out
    T = [t[::-1] for t in H['T']]; return Piece('hair', sk.h2w(H['V'] * m), [f[::-1] for f in H['F']], T, 'hair', 'hair', N=normalize(H['NS']) * m, grp=grp, A=H['A'], K=H['K'], OW=H['OW'])
def build(P=None, hair=True, clothes=True):
    L = []; V, F, uv, N = head(P); lin = np.array([u[0, 1] > 30 for u in uv]); um = max(np.abs(u[:, 0]).max() for u, l in zip(uv, lin) if not l); F, (uv,) = turned(V, F, [uv], [np.abs(u[:, 0]).max() > UC for u in uv]); L.append(Piece('head', sk.h2w(V), F, [u if l else warp(u, um) for u, l in zip(uv, lin)], 'face', 'face', N=N, raw=uv, chart=lin, P0=sk.h2w(finished_old(P or {})[2])))
    q = ear.ear_piece(); f, (u, r) = turned(q['V'], q['F'], [q['uv'], q['raw']]); e = Piece('ear', sk.h2w(q['V']), f, u, 'face', 'ear', N=q['N'], chart=q['chart'], raw=r, OW=q['OW']); L += [e, e.mirror('earR')]
    for nm, (v, f, u) in eye_parts(P).items(): p = Piece(nm, sk.h2w(v), f, u, 'eye', nm); L += [p, p.mirror(nm + 'R')]
    for p in skin_parts(): L += [p, p.mirror(p.name + 'R')]
    if clothes:
        import cloth as cl, lower as lw, inner; seen = {}
        for p in cl.upper() + lw.lower() + inner.parts():
            base = p.name[:-1] if p.name.endswith('R') and p.name[:-1] in seen else None
            if base: L.append(seen[base].mirror(p.name)); continue
            q = Piece(p.name, p.V, p.F, p.UV, 'cloth', p.name, **{k: v for k, v in p.k.items() if k in ('P0', 'W', 'WX', 'N', 'chart', 'OW')}); L.append(q); seen[p.name] = q
    if hair: L.append(hair_piece())
    return L
