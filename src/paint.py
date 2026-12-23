"""Procedural painting of every atlas.  Input: per-texel position / normal / cm-coordinates from atlas.rasterise.
Output per texel: colour (sRGB 0..1), height (cm, for the normal map), roughness, cavity (darkening), specular level."""
import numpy as np
from lib.core import *
import skel as sk
hexc = lambda h: np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)]) / 255.
def mix(a, b, t): t = np.asarray(t, float)[..., None] if np.ndim(t) else t; return a * (1 - t) + b * t
def line(x, c, w, aa=.03):
    """anti-aliased line of width w (cm) around c"""
    return 1 - smooth01(np.abs(x - c), w / 2 - aa * .5, w / 2 + aa)
def hash2(i, j, s=0):
    v = np.sin(i * 127.1 + j * 311.7 + s * 74.7) * 43758.5453; return v - np.floor(v)
def vnoise(u, v, s=0):
    """value noise, one cell per unit"""
    i, j = np.floor(u), np.floor(v); f, g = u - i, v - j; f, g = f * f * (3 - 2 * f), g * g * (3 - 2 * g)
    return (hash2(i, j, s) * (1 - f) + hash2(i + 1, j, s) * f) * (1 - g) + (hash2(i, j + 1, s) * (1 - f) + hash2(i + 1, j + 1, s) * f) * g
def fbm(u, v, s=0, o=3): return sum(vnoise(u * 2 ** k, v * 2 ** k, s + k) * .5 ** k for k in range(o)) / sum(.5 ** k for k in range(o))
class Tex:
    def __init__(s, n): s.c = np.zeros((n, 3)); s.h = np.zeros(n); s.r = np.full(n, .8); s.ao = np.ones(n); s.sp = np.full(n, .25); s.m = np.zeros(n)
def polydist(P, Q):
    """distance of points P (n,2|3) to polyline Q and arc position"""
    best = np.full(len(P), 1e9); arc = np.zeros(len(P)); L = 0.
    for a, b in zip(Q[:-1], Q[1:]):
        d = b - a; l = np.linalg.norm(d); t = np.clip(((P - a) @ d) / max(l * l, 1e-12), 0, 1); r = np.linalg.norm(P - a - t[:, None] * d, axis=1); m = r < best; best[m] = r[m]; arc[m] = L + t[m] * l; L += l
    return best, arc
def stroke(X, pts, wl, wr, t0=.22, t1=.25, p=1.5):
    """brushed fold along a smooth curve: strength 0..1, soft width wl / wr (cm) on the left / right of its direction, fading at both ends"""
    Q = Curve(np.asarray(pts, float))(np.linspace(0, 1, 18)); m = np.all((X > Q.min(0) - 3 * max(wl, wr)) & (X < Q.max(0) + 3 * max(wl, wr)), axis=1); o = np.zeros(len(X)); Y = X[m]
    if not len(Y): return o
    d, arc = polydist(Y, Q); L = np.linalg.norm(np.diff(Q, axis=0), axis=1); c = np.r_[0, np.cumsum(L)]; j = np.clip(np.searchsorted(c, arc) - 1, 0, len(L) - 1); a, b = Q[j], Q[j + 1]; e = b - a; left = (e[:, 0] * (Y[:, 1] - a[:, 1]) - e[:, 1] * (Y[:, 0] - a[:, 0])) > 0; q = arc / c[-1]
    o[m] = np.exp(-(d / np.where(left, wl, wr)) ** p) * (smooth01(q, 0, t0) if t0 else 1.) * ((1 - smooth01(q, 1 - t1, 1.)) if t1 else 1.); return o
def shade(t, k, deep, h=0.):
    """darken towards the colour `deep` by k and press the surface in by h cm"""
    k = np.clip(k, 0, 1); t.c = t.c * (1 - k[:, None] * (1 - deep)); t.h -= h * k
def dashes(arc, on=.26, off=.14): f = np.mod(arc, on + off); return smooth01(f, 0, .05) * (1 - smooth01(f, on - .05, on))
def stitches(t, c, d, arc, w=.075, col=.82, lift=.02):
    """row of visible thread stitches at distance function d"""
    m = line(d, 0, w) * dashes(arc); g = line(d, 0, w * 2.6, .08); t.h += -.012 * g + lift * m; t.c = t.c * (1 - .16 * g[:, None]) * (1 - m[:, None]) + m[:, None] * t.c * col
# ------------------------------------------------------------------ knit
def knit(u, v, sw=.34, sh=.25):
    """stockinette: columns of V-shaped loops.  returns height 0..1 and stitch id noise"""
    x = u / sw; i = np.floor(x); fx = x - i - .5; ax = np.abs(fx); y = v / sh - ax * 1.15; j = np.floor(y); fy = y - j
    across = 1 - ((ax - .25) / .27) ** 2; along = 1 - (2 * fy - 1) ** 4 * .85; h = np.clip(across, 0, 1) ** .6 * np.clip(along, 0, 1) ** .7; return h, hash2(i * 2 + (fx > 0), j)
def ribs(u, p=.46): x = np.mod(u / p, 1.) - .5; return np.clip(1 - (np.abs(x) / .40) ** 2.6, 0, 1)
VEST, RIB, WHITE = hexc('#b1b0b6'), hexc('#adadb3'), hexc('#f0f0f4')
FOLD_W = hexc('#8f909c')                                               # how a fold tints grey wool
def wool(t, h, r, amp=.045): t.c = t.c * (.885 + .115 * h + (r - .5) * .040)[:, None]; t.h += h * amp; t.r[:] = .92; t.sp[:] = .10
_r = lambda *P: [((215 + x / 3 - 350) * .1163, (1387 - 280 - y / 3) * .1163) for x, y in P]           # points measured on the drawing (x3 crop of the vest)
FRONT = [  # points, soft width left / right of the direction, strength, depth
    (_r((172, 640), (138, 735), (102, 805), (70, 862)), .30, 1.00, .62, .10), (_r((262, 690), (205, 800), (130, 895), (44, 990)), 1.9, 1.5, .55, .16), (_r((330, 760), (300, 850), (215, 950), (120, 1010)), 1.6, 1.8, .22, .06),
    (_r((556, 640), (572, 760), (602, 852), (690, 912), (770, 962)), 1.9, .28, .56, .15), (_r((655, 630), (698, 735), (742, 825), (775, 880)), .32, .95, .62, .10), (_r((560, 1012), (640, 988), (705, 975), (778, 962)), .30, 1.0, .55, .08), (_r((380, 990), (470, 945), (560, 925), (660, 950)), 1.2, 1.9, .30, .07),
    (_r((482, 320), (474, 450), (452, 600), (415, 760), (360, 890)), 1.0, 1.7, .24, .05), (_r((285, 350), (280, 450), (300, 540)), 1.7, 1.5, .14, .03), (_r((92, 70), (108, 120), (116, 190)), .20, .55, .50, .05), (_r((706, 55), (692, 110), (682, 180)), .55, .20, .50, .05)]
BACK = [([(-13.5, 101), (-11.5, 96), (-7.5, 92.5), (-2., 91.)], .4, 1.6, .50, .12), ([(13.6, 103), (11., 97.5), (6., 93.5), (.5, 92.)], 1.7, .4, .52, .13), ([(-12.8, 110), (-10.5, 104), (-9.2, 97)], .5, 1.3, .36, .07), ([(12.9, 111), (10.8, 105), (9.0, 98.5)], 1.3, .5, .36, .07), ([(-3., 104), (-1.5, 98), (2., 93.5)], 1.4, 1.4, .22, .05), ([(-10.5, 126), (-10., 121), (-10.8, 115)], .8, .3, .34, .05), ([(10.4, 126), (10., 121), (10.7, 115)], .3, .8, .34, .05)]
def vest_folds(t, R, k=1.):
    p, n = R['pos'], R['nrm']; X = p[:, [0, 2]]; f, b = smooth01(-n[:, 1], -.05, .38), smooth01(n[:, 1], -.05, .38); w = np.zeros(len(X)); H = np.zeros(len(X))
    for S, m in ((FRONT, f), (BACK, b)):
        for pts, wl, wr, st, dp in S: g = stroke(X, pts, wl, wr) * m; w = 1 - (1 - w) * (1 - g * st); H += g * dp
    side = 1 - np.maximum(f, b); g = smooth01(X[:, 1], 121, 90); w = 1 - (1 - w) * (1 - .30 * side * smooth01(X[:, 1], 120, 108)); t.c = t.c * (1 - (1 - FOLD_W) * (w * 1.15)[:, None]) * (1.02 - .15 * g ** 1.2)[:, None]; t.h -= H * k
def vest(t, R):
    u, v = R['uv'].T; u = np.where(u > 26, u - 52, u); front = R['uv'][:, 0] < 26; h, r = knit(u, v); t.c[:] = VEST; t.c *= (1 + (fbm(u * .35, v * .35, 3) - .5) * .05)[:, None]; wool(t, h, r); vest_folds(t, R)
    
def trim(t, R, mid, edge=(.42, 3.2), hem=False, tip=False):
    """ribbed border: flat wool with thin dark grooves, as drawn, and one white stripe"""
    u, v = R['uv'].T; p = .74 if hem else .70; i = np.floor(u / p); x = np.abs(np.mod(u / p, 1.) - .5) * p; g = np.exp(-(x / .075) ** 1.6) * (.55 + .45 * hash2(i, i * 0 + 1)); soft = np.exp(-(x / .20) ** 2); y = R['pos'][:, 2] if hem else v; t.c[:] = RIB; w = line(y, mid, .42 if not hem else .34, .04); t.c = mix(t.c, WHITE, w); gx = np.mod(v / .25, 1.); k = .85 + .15 * np.abs(2 * gx - 1) ** 2
    t.c *= (1 - g * (.25 - .12 * w) - .05 * soft)[:, None] * (.97 + .03 * k)[:, None] * (1 + (hash2(np.floor(u / .35), np.floor(v / .25)) - .5) * .035)[:, None]; t.h -= g * .035 + soft * .014 + (1 - k) * .012; t.r[:] = .92; t.sp[:] = .08
    if hem: vest_folds(t, R, .5)
    if tip: k = np.exp(-(R['pos'][:, 0] / .05) ** 2) * (R['pos'][:, 1] < 0); t.h -= .05 * k; t.c *= (1 - .30 * k)[:, None]          # mitred corner at the point of the V
def trim_mid(R): return float(R['uv'][:, 1].max()) * .50
# ------------------------------------------------------------------ woven cloth
SHIRT, COLLAR = hexc('#f1f2f5'), hexc('#a6adbb')
def weave(t, u, v, p=.085, amp=.004, tint=.012): x, y = u / p, v / p; w = np.sin(x * np.pi * 2) * np.sin(y * np.pi * 2); t.h += w * amp; t.c *= (1 + w * tint)[:, None]
def shirt_front(t, R):
    u, v = R['uv'].T; x, z = R['pos'][:, 0], R['pos'][:, 2]; t.c[:] = SHIRT; weave(t, u, v); t.r[:] = .75
    for a, s in ((1.45, 1), (-1.45, 1)): stitches(t, None, x - a, z, w=.05, col=.90)
    e = line(x, 1.72, .06); t.c *= (1 - .22 * e)[:, None]; t.h -= .03 * e
def collar(t, R):
    import cloth as cl
    p = R['pos']; q = np.c_[np.abs(p[:, 0]), p[:, 1:]]; A, O, _ = cl.collar_lines(60); d, arc = polydist(q, np.r_[A[:1], O]); t.c[:] = COLLAR; u, v = R['uv'].T; weave(t, u, v); t.r[:] = .72
    stitches(t, None, d - .42, arc, w=.055, col=1.16); e = 1 - smooth01(d, 0, .13); t.c = mix(t.c, hexc('#c4cad6'), .55 * e)
def sleeve(t, R):
    u, v = R['uv'].T; low, v0, _ = R['pos'].T; out = v < 16.5          # low: 1 on the underside; v0: distance from the border as the cloth was draped, v: laid out flat from the hem upwards
    vm = v[out].max(); t.c[:] = SHIRT; weave(t, u, v); t.r[:] = .75; s = np.abs(v - (vm - 2.3)); stitches(t, None, np.where(out, v - (vm - 2.3), 9.), u, w=.055, col=.86); e = line(v, vm - 2.3 + .09, .05) * out; t.c *= (1 - .12 * e)[:, None]; t.h -= .012 * e
    import cloth as cl
    U = R['uv'][:, 0].max(); front = u > U / 2; a = np.where(front, (U - u), u) / (U / 2); X = np.c_[a * 15.6, v0]; cool = hexc('#c3c8d8'); w = np.zeros(len(u))              # a: 0 outer edge .. 1 armpit edge
    for pts, wl, wr, st, dp, fr in cl.SLEEVE_FOLDS: g = stroke(X, pts, wl, wr) * (front == bool(fr)) * out * (1 - .85 * low); w = 1 - (1 - w) * (1 - g * st); t.h -= g * dp
    t.c = t.c * (1 - (1 - cool) * w[:, None]); t.c = np.where(out[:, None], t.c, t.c * hexc('#d9dbe4'))
    seam = line(u, R['uv'][:, 0].max() * .5, .06) * out; t.c *= (1 - .10 * seam)[:, None]; t.h -= .02 * seam
    k = out * (1 - smooth01(v0, .80, 1.0)); t.c = mix(t.c, RIB * .80, k); t.r[:] = t.r * (1 - k) + .92 * k; t.sp[:] = t.sp * (1 - k) + .08 * k          # the first centimetre is the knit facing on the underside of the armhole border
NAVY = hexc('#34365a')
def tie(t, R, knot):
    x, y, z = R['pos'].T; u, v = R['uv'].T; t.c[:] = NAVY; tw = np.sin((u + v) / .07 * 2 * np.pi); t.h += tw * .003; t.c *= (1 + .03 * tw)[:, None]; t.r[:] = .45; t.sp[:] = .5; fr = R['nrm'][:, 1] < .25
    def stripe(a, b, w=.075, g=.15):
        a, b = np.array(a), np.array(b); d = (b - a) / np.linalg.norm(b - a); n = np.array([-d[1], d[0]]); s = (np.c_[x, z] - a) @ n; return np.maximum(line(s, g, w), line(s, -g, w)) * fr
    if knot: m = np.maximum(stripe((-1.34, 126.95), (.82, 128.36)) * (z > 126.4 + (x + 1.34) * .22), stripe((-1.25, 126.45), (.66, 125.45)) * (z < 126.9))
    else: m = np.maximum(stripe((-1.34, 121.72), (1.32, 123.70)), stripe((-1.34, 116.9), (1.32, 118.88)))
    t.c = mix(t.c, hexc('#e4e5f0'), m * .92); t.h += .006 * m
def button(t, R): u, v = R['uv'].T; t.c[:] = hexc('#b4bac8'); t.r[:] = .35; t.sp[:] = .6
# ------------------------------------------------------------------ plaid skirt
PH = (0., 1.75, -1.15, .55)
def plaid(x, v):
    """x: fabric coordinate across (cm), v: height above the hem"""
    P = 5.95; f = np.mod(x, P); col = smooth01(f, 1.83, 1.89) * (1 - smooth01(f, 4.12, 4.18)); hot = smooth01(f, 1.83, 1.89) * (1 - smooth01(f, 3.33, 3.39)); row = np.mod(v - 5.1, 9.1) < 4.55; row = row.astype(float); c = mix(hexc('#1c1e33'), hexc('#2c2e49'), col); d = mix(hexc('#30324c'), hexc('#474962'), col); d = mix(d, hexc('#585a72'), hot); c = mix(c, hexc('#33354f'), hot); o = mix(c, d, row)
    lh = line(np.mod(v - 2.75 + 2.275, 4.55), 2.275, .095, .035); l1 = line(f, 3.20, .13, .035); l2 = line(f, .45, .085, .035); return o, lh, l1, l2
def skirt(t, R, inner=False):
    u, v = R['uv'].T; k = np.clip(np.round(np.floor((u + 3.) / 12.)), 0, 3 if not inner else 15).astype(int); w = u - k * 12.; x = w + np.array(PH)[k % 4]; c, lh, l1, l2 = plaid(x, v)
    m = np.maximum.reduce([lh * .56, l1 * .74, l2 * .38]) * (.72 + .28 * vnoise(u * .22, v * .22, 5)); t.c = mix(c, hexc('#b9bace'), m); tw = np.sin((u * 1.0 + v * 1.0) / .115 * 2 * np.pi); t.h += .0035 * tw; t.c *= (1 + .045 * tw)[:, None]; t.r[:] = .82; t.sp[:] = .15
    t.c *= (.66 + .34 * smooth01(v, -1., 9.5))[:, None] * (1 + .05 * smooth01(v, 8., 14.) * (1 - smooth01(v, 19., 26.)))[:, None]; pl = np.mod(w, 12.); t.c *= (1 - .10 * smooth01(v, 30, 22) * 0)[:, None]; s = line(v, 1.55, .06, .05) * dashes(u, .10, .5); t.c *= (1 - .25 * s)[:, None]; t.h -= .012 * line(v, 1.55, .16, .1)
    up = smooth01(v, 7., 13.)          # height from which the skirt can fold over itself at the crease of the hip: what comes to light there must look like cloth, not like a black splinter
    if inner: t.c = mix(t.c * .42 + hexc('#16172a') * .3, t.c * 1.25, up); t.sp[:] = 0
    else: t.c *= (1 + .5 * up * smooth01(-w, .75, 1.3))[:, None]          # the hidden start of a pleat: takes back the shade that is baked over it
# ------------------------------------------------------------------ white jersey: sleeveless top and shorts for checking the body
JERSEY = hexc('#f6f6f9')
def jersey(t, R): u, v = R['uv'].T; r = np.abs(np.mod(u / .11, 1.) - .5) * 2; t.c[:] = JERSEY; t.c *= (.988 + .012 * r)[:, None]; t.h += .004 * r; t.r[:] = .86; t.sp[:] = .06
def tank(t, R):
    """fine ribbed cotton with a bound neckline, bound armholes and a double-stitched hem"""
    import cloth as cl, inner, body as bd
    jersey(t, R); P = R['pos']; z = P[:, 2]; p = inner.tank(); V = p.V
    for l in cl.loops(p.F):
        low = V[l, 2].max() < 95; Q = V[np.r_[l, l[:1]]]; m = np.nonzero(z < 88 if low else (z > 108) & (np.abs(P[:, 0] - V[l, 0].mean()) < np.abs(V[l, 0] - V[l, 0].mean()).max() + 2))[0]; d, arc = np.full(len(z), 9.), np.zeros(len(z)); q = polydist(P[m], Q); d[m], arc[m] = q
        for w in ((1.55, 1.85) if low else (.72,)): g = np.exp(-((d - w) / .10) ** 2); t.c *= (1 - .085 * g)[:, None]; t.h -= .012 * g
        if not low: b = 1 - smooth01(d, .62, .74); t.h += .018 * b; t.c *= (1 - .012 * b)[:, None]
    a = np.arctan2(P[:, 0], -(P[:, 1] - 1.)); k = (1 - smooth01(z, 85., 97.)); w = np.clip(np.sin(a * 15 + .6 * np.sin(a * 3 + 1.) + 3.1416), 0, 1) * k ** 1.5; t.c = t.c * (1 - (1 - hexc('#c9ccdb')) * (.34 * w)[:, None])          # hollows between the soft ripples of the hem
def boxers(t, R): jersey(t, R); z = R['pos'][:, 2]; g = np.exp(-((z - 66.3) / .085) ** 2); t.c *= (1 - .10 * g)[:, None]; t.h -= .014 * g
def shorts(t, R): t.c[:] = hexc('#1c1c20'); t.r[:] = .85; t.sp[:] = .05
# ------------------------------------------------------------------ socks, shoes
def sock(t, R):
    import lower as lw
    u, v = R['uv'].T; U = u.max(); h = ribs(u, U / round(U / .33)); t.c[:] = hexc('#f4f4f7'); t.c *= (.94 + .06 * h)[:, None]; t.h += .022 * h; t.r[:] = .9; t.sp[:] = .06; x, y, z = R['pos'].T; cx, hx, cy, hy = lw.sock_box(z)
    a = np.arctan2((x - cx) / (hx + .3), -(y - cy) / (hy + .3)); up, dn = lw.sock_fold(z, a); n = .55 + .45 * vnoise(2.1 * np.cos(a) + 7., 2.1 * np.sin(a) + z * 1.3, 5); inside = R['nrm'][:, 2] > .5
    k = np.clip((dn - .35 * up) / .15, 0, 1) * n; t.c = t.c * (1 - (1 - hexc('#b9bed0')) * (k * .95)[:, None]); t.h += .10 * up - .10 * dn; w = vnoise(1.7 * np.cos(a) + 3., 1.7 * np.sin(a) + z * .35, 9); t.c = t.c * (1 - (1 - hexc('#dcdfe9')) * (.75 * smooth01(w, .50, .85) * (1 - smooth01(z, 14.2, 14.8)))[:, None])
    e = line(z, 14.62, .06, .05) * ~inside; t.c *= (1 - .14 * e)[:, None]; t.h -= .02 * e
def leather(t, u, v, c='#131317'): t.c[:] = hexc(c); g = fbm(u * 7, v * 7, 5, 2); t.h += (g - .5) * .0015; t.c *= (1 + (g - .5) * .10)[:, None]; t.r[:] = .26; t.sp[:] = 1.
def loafer(t, R):
    import lower as lw
    u, v = R['uv'].T; leather(t, u, v); up, RR, s, _ = lw.loafer(); p = R['pos']; A = np.concatenate([RR[6], RR[6][:1]]); A = lw.f2w(A); d, arc = polydist(p, A); f = p[:, 1]; toe = smooth01(-(f - lw.f2w([0, 5.2, 4.])[1]), 0., .8)
    n = np.maximum(line(arc, 0, 0), dashes(arc, .30, .22)); m = line(d, 0, .30, .06) * toe; t.h += .05 * m * (n - .4); t.c = mix(t.c, hexc('#33333c'), m * n * .7); g = line(d, .0, .9, .3) * toe; t.c *= (1 - .12 * g)[:, None]
    B = lw.f2w(np.concatenate([RR[1], RR[1][:1]])); d2, a2 = polydist(p, B); t.c *= (1 - .35 * line(d2, 0, .35, .15))[:, None]; k_ = lw.KRIM; T = lw.f2w(np.concatenate([RR[k_], RR[k_][:1]])); d3, a3 = polydist(p, T); X_ = lw.f2w(RR); inside = v > np.linalg.norm(np.diff(X_, axis=0), axis=2).mean(1)[:k_ + 1].sum() + .06          # lining: from the inner side of the rim on
    st = line(d3, .38, .06) * dashes(a3, .16, .10) * ~inside; t.c = mix(t.c, hexc('#3c3c46'), st * .8); t.h += .01 * st; t.c = np.where(inside[:, None], hexc('#2b2a30'), t.c); t.r = np.where(inside, .7, t.r); t.sp = np.where(inside, .2, t.sp)
def strap(t, R):
    import lower as lw
    u, v = R['uv'].T; leather(t, u, v); V = lw.strap(); from body import loops
    p = R['pos']; F = [f for f in V.F]; top = np.unique([i for f in F for i in f]); L = loops([f for f in F if min(f) < len(V.V) // 2 and max(f) < len(V.V) // 2])
    for l in L:
        Q = V.V[np.r_[l, l[:1]]]; d, a = polydist(p, Q); s = line(d, .26, .06) * dashes(a, .16, .10) * (len(l) > 14); t.c = mix(t.c, hexc('#44444f'), s * .85); t.h += .01 * s; t.c *= (1 - .3 * (1 - smooth01(d, 0, .12)))[:, None]
def sole(t, R):
    u, v = R['uv'].T; t.c[:] = hexc('#2c2d36'); t.r[:] = .62; t.sp[:] = .35; side = u < 69; n = np.abs(R['nrm'][:, 2]); e = line(np.mod(v, 12), .55, .06) * side * 0; t.c *= (1 - .35 * e)[:, None]; b = ~side; g = np.maximum(line(np.mod(v, .7), .35, .22), 0) * b; t.h -= .03 * g; t.c *= (1 - .25 * g)[:, None]
    w = side & (v > -2) & (v < 9); layers = line(np.mod(R['pos'][:, 2], .55), .27, .05) * (R['pos'][:, 1] > lw_heel()) * side; t.c *= (1 - .22 * layers)[:, None]; t.h -= .01 * layers
def lw_heel():
    import lower as lw
    return float(lw.f2w([0, 1., 0])[1])
CLOTH = dict(vest=vest, trim_neck=lambda t, R: trim(t, R, trim_mid(R), tip=True), trim_arm=lambda t, R: trim(t, R, trim_mid(R)), hem_rib=lambda t, R: trim(t, R, 85.75, hem=True), shirt_front=shirt_front, collar=collar, sleeve=sleeve, tie_knot=lambda t, R: tie(t, R, True), tie_blade=lambda t, R: tie(t, R, False), button=button,
             skirt=skirt, skirt_in=lambda t, R: skirt(t, R, True), shorts=shorts, tank=tank, boxers=boxers, sock=sock, loafer=loafer, strap=strap, sole=sole)
# ------------------------------------------------------------------ skin
SKIN, WARM, DEEP = hexc('#fee7da'), hexc('#fbc4b4'), hexc('#f0a596')
def blob(P, c, r, p=2.): return np.exp(-(np.linalg.norm((P - np.asarray(c, float)) / np.asarray(r, float), axis=1)) ** p)
def skin(t, R, name):
    P, N = R['pos'], R['nrm']; t.c[:] = SKIN; t.r[:] = .55; t.sp[:] = .22; w = np.zeros(len(P))
    if name == 'leg':
        K = np.array([5.2, sk.KNEE[1], sk.KNEE[2] + .7]); w += .95 * blob(P, K + (0, -5.2, .1), (3.4, 3.2, 3.5)) * smooth01(-N[:, 1], -.1, .6) + .30 * blob(P, K + (0, 5., -.5), (3.6, 3.0, 3.)); w += .16 * smooth01(P[:, 2], 52, 66) + .28 * (1 - smooth01(P[:, 2], 12, 20))
        x_, z_ = P[:, 0] - K[0], P[:, 2] - K[2]; fr_ = smooth01(-N[:, 1], .15, .65); knee = [(-2.15, .20, 1.7, .50), (-1.35, .16, 1.1, .30), (2.35, -.13, 1.6, .30), (3.05, -.10, 1.1, .20)]          # soft creases under and above the kneecap
    elif name in ('neck', 'bust'): pass
    elif name == 'foot': w, t.nail = foot_tint(P, N)
    else:
        E = sk.EL; bk = -np.cross(normalize(sk.EL - sk.SH), normalize(sk.WR - sk.EL + 1e-6)); w += .60 * blob(P, E + (0, 2.6, 0), (2.6, 2.6, 2.6)) * smooth01(N[:, 1], -.2, .5) + .12 * blob(P, E, (3.5, 4, 3.)); H = sk.FING
        nail = np.zeros(len(P)); rim = np.zeros(len(P)); lun = np.zeros(len(P))
        for nm, J in finger_joints():
            J = np.asarray(J, float); tip = J[-1]; d = normalize(J[-1] - J[-2]); back = -sk.PALM if nm != 'thumb' else thumb_back(J); back = normalize(back - d * (back @ d)); sd = np.cross(back, d)
            w += .62 * blob(P, tip, (1.15,) * 3) + .30 * sum(blob(P, q + back * .35, (.75,) * 3) for q in J[1:-1]) + .38 * blob(P, J[0] + back * .5, (1.0,) * 3)
            q = P - tip; a, b, h = q @ d, q @ sd, q @ back; own = (np.abs(b) < .85) & (np.abs(h) < 1.) & (a > -1.1); end = a[own].max() if own.any() else 0.; m = own & (np.abs(a - end + .7) < .15); b = b - ((b[m].max() + b[m].min()) / 2 if m.any() else 0.); wd, ln = NAIL[nm]; cx = end - .10 - ln          # the nail lies on the back of the finger and ends just before its tip
            e = (np.abs(b / wd) ** 2.6 + np.abs((a - cx) / ln) ** 2.6) ** (1 / 2.6); up = (N @ back > .25) & (np.linalg.norm(q, axis=1) < 1.6); nail = np.maximum(nail, (1 - smooth01(e, .93, 1.02)) * up); rim = np.maximum(rim, line(e, 1.02, .14, .06) * up); lun = np.maximum(lun, smooth01((a - cx) / ln, .62, .80) * up * (e < 1))
        t.nail = (nail, rim, lun)
    t.c = mix(t.c, WARM, np.clip(w, 0, 1) * .85)
    if name in ('neck', 'bust'): shoulders(t, R)
    if name == 'leg':
        for z0, cv_, hw, k in knee: t.c = mix(t.c, hexc('#dd8d80'), np.exp(-((z_ - z0 - cv_ * x_ ** 2) / .15) ** 2) * (1 - smooth01(np.abs(x_), hw * .45, hw)) * fr_ * k)
        t.c = mix(t.c, hexc('#fff1ea'), blob(P, K + (.35, -5.4, .75), (.9, 2.5, .8), 2.) * fr_ * .55)
    if name in ('arm', 'foot'): nail, rim, lun = t.nail; t.c = mix(t.c, hexc('#fbd0c6'), nail); t.c = mix(t.c, hexc('#e9a99b'), rim * .55); t.c = mix(t.c, hexc('#fdeee8'), lun * nail * .8); t.h += nail * .02; t.sp = t.sp + nail * .6; t.r = t.r - nail * .25
    if name.startswith('leg'): z = R['pos'][:, 2]; k = smooth01(z, 66.45, 66.6); t.c = mix(t.c, hexc('#1c1c20'), k); t.r = t.r * (1 - k) + .85 * k; t.sp = t.sp * (1 - k); t.h += .05 * k          # hidden under the safety shorts
def foot_tint(P, N):
    """bare foot: a little warmer at heel, ankle bones, toes and sole; goes on from the tint of the leg.  returns the warm share and the masks of the toenails"""
    import foot; z = P[:, 2]; w = .28 * (1 - smooth01(z, 12, 20)) * (.35 + .65 * smooth01(z, 6., 12.)); down = smooth01(-N[:, 2], .35, .9); w += .45 * blob(P, (4.7, 9.0, 3.4), (3., 2., 2.4)) + .20 * (blob(P, (7.3, 5.6, 8.2), (1.2, 1.6, 1.5)) + blob(P, (2.2, 4.6, 8.9), (1.2, 1.6, 1.5))) + down * (.22 + .30 * blob(P, (4.8, -6.6, 1.3), (3.4, 1.8, 1.)))
    nail, rim, lun = np.zeros(len(P)), np.zeros(len(P)), np.zeros(len(P))
    for c, d, back, wd, ln in foot.piece()['nails']:
        q = P - c; a, b, h = q @ d, q @ np.cross(back, d), q @ back; w += .55 * blob(P, c + d * ln - back * .3, (wd * 1.7,) * 3) + .22 * blob(P, c - d * ln * 2.6, (wd * 1.4,) * 3) * smooth01(N @ back, 0., .5)
        e = (np.abs(b / wd) ** 2.6 + np.abs(a / ln) ** 2.6) ** (1 / 2.6); up = (N @ back > .25) & (np.linalg.norm(q, axis=1) < 1.4); nail = np.maximum(nail, (1 - smooth01(e, .92, 1.02)) * up); rim = np.maximum(rim, line(e, 1.02, .15, .07) * up); lun = np.maximum(lun, smooth01(a / ln, .62, .85) * up * (e < 1))
    return w, (nail, rim, lun)
NAIL = dict(thumb=(.45, .58), f2=(.38, .52), f3=(.38, .54), f4=(.37, .52), f5=(.33, .45))          # half width, half length
def shoulders(t, R):
    """neck and collar bones: the shade of the head lies on the neck and dies out softly below its root; collar bones and the pit are a breath of warm shade"""
    P, N = R['pos'], R['nrm']; X = np.c_[np.abs(P[:, 0]), P[:, 1:]]; x, y, z = X.T; root = 125.3 + .17 * (np.clip(y, -2., 8.) + 1.5); st = np.maximum(root - z, (x - 4.) * 2)          # < 0 on the neck, > 0 on the shoulders (cm)
    t.c = mix(t.c, hexc('#fbdccf'), (1 - smooth01(st, -3., 1.)) * .6); t.m = 1 - smooth01(st, -1.7, 1.7); q, d, front = collarbone(X, N); on = smooth01(q, .0, .12) * (1 - smooth01(q, .45, .95)) * front
    lo = np.exp(-((d + .60) / np.where(d + .60 > 0, .30, .65)) ** 2) * on; hi = np.exp(-(d / .42) ** 2) * on; up = np.exp(-((d - 1.15) / .75) ** 2) * on * smooth01(q, .05, .25); pit = np.exp(-(np.linalg.norm((X - PIT) / (.75, 1.2, .75), axis=1)) ** 2); t.c = mix(t.c, hexc('#e9a596'), np.clip(.30 * lo + .22 * up + .30 * pit, 0, 1)); t.c = mix(t.c, hexc('#fff3ec'), hi * .40); t.h += .012 * hi - .010 * lo          # the bones themselves are modelled
PIT = np.array([0., -1.6, 124.0])
_CLA = []
def collarbone(X, N):
    """(left side) position along the collar bone, 0 at the pit .. 1 at the tip of the shoulder; distance from it, > 0 behind / above, < 0 in front / below; share of the skin that faces forward or up"""
    if not _CLA:
        import body as bd; xy = np.array([[1.25, -1.75], [2.7, -2.0], [4.4, -1.75], [6.2, -.95], [8.0, .15], [9.6, 1.15], [10.9, 1.75]]); zz = np.arange(128., 118., -.02); s = bd.sdf(); _CLA.append(Curve(np.c_[xy, [zz[np.nonzero(s(np.c_[np.full(len(zz), a), np.full(len(zz), b), zz]) < 0)[0][0]] for a, b in xy]], n=200))
    C = _CLA[0]; q, d = np.zeros(len(X)), np.full(len(X), 9.); m = np.nonzero((X[:, 2] > 117.) & (X[:, 0] < 13.5) & (X[:, 1] < 6.))[0]
    from scipy.spatial import cKDTree
    e, i = cKDTree(C.Q).query(X[m]); t = C.tan(C.t)[i]; r = X[m] - C.Q[i]; side = normalize(np.c_[-t[:, 1], t[:, 0], np.zeros(len(t))]); q[m] = C.t[i]; d[m] = e * np.where((r * side).sum(1) + .6 * r[:, 2] < 0, -1., 1.); return q, d, smooth01(-N[:, 1] + .35 * N[:, 2], .0, .45)
def finger_joints():
    F = sk.FING
    return [('thumb' if k == 1 else f'f{k}', F[k]) for k in sorted(F)]
def thumb_back(J): d = normalize(J[-1] - J[-2]); return normalize(np.cross(d, np.cross(sk.THUMB, d)))
# ------------------------------------------------------------------ face
def ink(x): c = mix(np.tile(hexc('#0e090b'), (len(x), 1)), hexc('#4a2a2b'), 1 - smooth01(x, 2.35, 2.95)); return mix(c, hexc('#7d4a47'), 1 - smooth01(x, 1.85, 2.45))          # colour of the lash line along the eye
def hem(ax, z):
    """strength of the shade that the fringe throws on the skin between the eyes (front view); it stops short of the lids, so nothing smears when they shut - the lash strip carries it on while they are open"""
    return .70 * smooth01(z, 8.95, 9.75) * (1 - smooth01(z, 9.9, 11.4)) * (1 - smooth01(ax, .9, 2.2))
# hairline of the left side on the finished head (head-local): corner of the forehead, temple, over and behind the ear, round to the middle of the nape
HL = np.array([[4.19, 1.91, 15.75], [4.72, 2.24, 15.59], [5.21, 2.65, 15.42], [5.55, 2.74, 14.95], [5.88, 2.78, 14.35], [6.38, 3.2, 13.72], [7.03, 4., 13.13], [7.51, 5.2, 12.3], [7.69, 6.3, 11.6], [7.73, 7.4, 11.02], [7.79, 8.3, 10.64], [7.86, 9.1, 10.45], [7.90, 9.8, 10.28], [7.87, 10.45, 9.95], [7.75, 10.9, 9.35], [7.54, 11.1, 8.6], [7.28, 11.02, 7.8], [7., 10.75, 7.], [6.73, 10.35, 6.3], [6.48, 10.05, 5.7], [6.16, 9.95, 5.1], [5.79, 10.15, 4.6], [5.24, 10.6, 4.15], [4.46, 11.3, 3.7], [3.8, 11.76, 3.3], [3., 12.61, 2.95], [2.2, 13.33, 2.65], [1.4, 13.81, 2.42], [.7, 14.03, 2.28], [0, 14.1, 2.22]])
JE = np.array([[4., 1.03], [5., 1.53], [6., 2.05], [6.9, 2.85], [7.55, 3.8], [8., 4.75], [8.3, 5.6], [8.55, 6.6], [8.85, 7.9], [9.1, 9.1], [9.3, 10.3], [9.4, 11.6]])          # front edge of the shade below the jaw and behind the ear, seen from the side (y, z)
TIE = np.array([0, 11.5, 15.])          # where combed-back hair is tied: every stroke of the hairline leans away from it
def tips(side, end):
    """strokes along one side of the hairline, by ones, twos and threes with quiet stretches between: position along the edge, length on the skin, half width, change of direction, bend"""
    g = np.random.RandomState(40 + side); x, o = .5, []; size = lambda x: np.interp(x / end, [0, .30, .42, 1.], [.72, .72, 1.15, 1.15])          # shorter at the temple than behind the ear and at the nape
    while x < end:
        n = g.choice([1, 2, 3], p=[.15, .45, .40]); top = g.uniform(.17, .32) if g.rand() < .62 else g.uniform(.38, .62); m = g.randint(0, n); a = g.normal(0, .07); b = g.uniform(.05, .17) * (1 if g.rand() < .75 else -.7)
        for k in range(n): f = 1. if k == m else g.uniform(.35, .75); o.append((x, float(np.clip(top * f * size(x), .13, .70)), (.013 + .017 * f) * (.85 + .5 * top), a + g.normal(0, .05) + (k - m) * .05, b * g.uniform(.7, 1.2))); x += g.uniform(.07, .15)
        x += g.uniform(.18, .95)
    return o
def hairline(P):
    """1 on the scalp, 0 on the skin (P: finished head, head-local): a crisp, slightly wavy edge with single fine strokes that taper out on the skin - the roots of hair that is combed back and up.  Drawn on the true surface, so it is equally sharp everywhere"""
    import ear as er; from scipy.spatial import cKDTree; from scipy.ndimage import gaussian_filter1d as gf
    C, N = er.onto(Curve(np.r_[HL, HL[-2:-6:-1] * (-1, 1, 1)], n=2400).Q); N = normalize(gf(N, 30, axis=0, mode='nearest')); T = normalize(gf(np.gradient(C, axis=0), 8, axis=0, mode='nearest')); B = normalize(np.cross(N, T)); l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]; end = l[np.argmin(np.abs(C[:, 0]))]          # T: along the edge, B: across it into the scalp
    wave = .030 * np.sin(l * 2.3 + 1.) + .022 * np.sin(l * 5.3 + 2.); Q = P * np.where(P[:, :1] < 0, (-1, 1, 1), (1, 1, 1)); r, j = cKDTree(C).query(Q, workers=2); d = ((Q - C[j]) * B[j]).sum(1); s = smooth01(d - wave[j], -.022, .022); near = np.nonzero((r < .9) & (d < .1))[0]; X = P[near]; tree = cKDTree(X); out = s[near]
    G = C - TIE; phi = np.clip(1.4 * np.arctan2(-(G * T).sum(1), -(G * B).sum(1)), -1.08, 1.08)
    for side in (1, -1):
        f = np.array([side, 1, 1.])
        for x, L, w, a, bend in tips(side, end):
            i = min(np.searchsorted(l, x), len(l) - 1); a += phi[i]; e = .05 / max(np.cos(a), .4); L += e; D = -(np.cos(a) * B[i] + np.sin(a) * T[i]); o = C[i] + B[i] * wave[i] - D * e; k = np.array(tree.query_ball_point((o + D * L / 2) * f, L / 2 + .12), int); q = X[k] * f - o; u = q @ D / L; v = q @ np.cross(N[i], D)
            h = w * np.clip(1 - u, 0, 1) ** .85 + .024 * np.clip(1 - np.maximum(u, 0) * 1.4, 0, 1) ** 3; out[k] = np.maximum(out[k], smooth01(h - np.abs(v - bend * np.sign(a) * L * u * np.abs(u)), -.018, .018) * smooth01(h, 0, .020) * (u > -.6))
    s[near] = out; return s
def face(t, R):
    """uses the unrolled (u, z) coordinates; head-local"""
    u, z = R['uv'].T; P = R['pos'] - sk.HEAD_OFF; x = P[:, 0]; ax = np.abs(x); au = np.abs(u); t.c[:] = SKIN; t.r[:] = .55; t.sp[:] = .18; front = smooth01(-P[:, 1], -6.5, -3.5)
    # blush: sampled from the drawing - it starts right under the lashes, is widest below the outer half of the eye and dies out above the mouth
    zc = 6.15 + .55 * smooth01(au, 5.2, 7.2); q = ((au - 5.15) / np.where(au < 5.15, 2.55, 4.4)) ** 2 + ((z - zc) / np.where(z < zc, 1.72, 2.25)) ** 2; b = np.exp(-q ** 1.05); t.c = mix(t.c, hexc('#fbc6b8'), b * front * .92)
    # nose: soft pink tip + small dot
    import face as fc
    q = (x / .78) ** 2 + ((z - 6.24) / .56) ** 2; t.c = mix(t.c, hexc('#fbd3c6'), np.exp(-q ** 1.6) * front * .90); q = (x / .075) ** 2 + ((z - 5.38) / .060) ** 2; t.c = mix(t.c, hexc('#b98a7d'), np.exp(-q ** 2) * front * .85)
    # lips: a breath of colour around the line
    q = (x / 1.30) ** 4 + ((z - fc.MZ + .23) / .15) ** 2; t.c = mix(t.c, hexc('#fff3ea'), np.exp(-q) * front * .38)
    # eyelids: warm shading hugging the lash line, below the eye only a trace
    U, L = fc.lids({}); su = np.linspace(0, 1, 60); cu, cl_ = Curve(U)(su), Curve(L)(su); q = np.c_[ax, z]; near = front > .2; past = np.where(near, 1., np.exp(-((P[:, 1] - 5.64) / .7) ** 2)); du = np.full(len(z), 9.); dl = du.copy(); inside = (ax < 7.6) & (z > 5) & (z < 12) & near; fade = smooth01(ax, .75, 2.05)
    du[inside], _ = polydist(q[inside], cu); dl[inside], _ = polydist(q[inside], cl_); above = smooth01(z - np.interp(ax, cu[:, 0], cu[:, 1]), -.10, .10) * fade; below = (1 - smooth01(z - np.interp(ax, cu[:, 0], cu[:, 1]), -.10, .10)) * fade; outer = smooth01(ax, 3.2, 6.0)
    t.c = mix(t.c, hexc('#eeb0a2'), np.exp(-(du / .60) ** 1.4) * above * (.10 + .20 * outer) * inside); t.c = mix(t.c, hexc('#f4b3a5'), np.exp(-(dl / .26) ** 1.3) * below * (.04 + .34 * outer) * inside); t.c = mix(t.c, hexc('#dc9486'), np.exp(-(np.hypot((ax - 6.35) / .62, (z - 8.05) / .50)) ** 2) * .26 * past)
    gl, _ = polydist(q[inside], np.array([[2.30, 9.02], [2.62, 9.27], [3.0, 9.45], [3.45, 9.55], [3.95, 9.57]])); g = np.zeros(len(z)); g[inside] = np.exp(-(gl / .085) ** 2) * smooth01(ax[inside], 2.25, 2.7) * (1 - smooth01(ax[inside], 3.6, 4.1)); t.c = mix(t.c, hexc('#fff5ee'), g * .28)          # light on the lid between lash line and fold
    b = hem(ax, z) * near; t.c = mix(t.c, hexc('#e4b0aa'), b * .75)          # shade under the hem of the fringe; the crisp part of it is a live shadow
    # inner wall of the upper lid (it lies inside the lid opening of the unrolled map): the ink of the lash runs into the shaded white, so from the side no bare skin shows between lash and eyeball
    ku, kl = np.c_[fc.u_of_x(cu[:, 0], cu[:, 1]), cu[:, 1]], np.c_[fc.u_of_x(cl_[:, 0], cl_[:, 1]), cl_[:, 1]]; wl = np.nonzero(near & (au > ku[0, 0]) & (au < ku[-1, 0]) & (z < np.interp(au, ku[:, 0], ku[:, 1])) & (z > np.interp(au, kl[:, 0], kl[:, 1])))[0]
    e, _ = polydist(np.c_[au, z][wl], ku); g, _ = polydist(np.c_[au, z][wl], kl); zw = z[wl]; t.c[wl] = mix(t.c[wl], mix(ink(ax[wl]), mix(hexc('#ecd2ca'), hexc('#d8cdd3'), smooth01(zw, 8.35, 8.80)), smooth01(e, .02, .13)), np.where(ax[wl] < 3.2, smooth01(zw, 8.10, 8.60), 1.) * smooth01(g - e, -.05, .12)); t.sp[wl] *= .3
    k = np.nonzero(near & (au > ku[0, 0]) & (au < ku[-1, 0]) & (z >= np.interp(au, ku[:, 0], ku[:, 1])) & (z < np.interp(au, ku[:, 0], ku[:, 1]) + .3))[0]; e, _ = polydist(np.c_[au, z][k], ku); t.c[k] = mix(t.c[k], ink(ax[k]), (1 - smooth01(e, .035, .065)) * smooth01(z[k], 8.22, 8.45))          # and the rounded rim itself, hidden under the lash from the front
    # jaw underside / neck slightly deeper; from the angle of the jaw the edge of this shade climbs in one curve to the lobe and on under the ear, so everything behind the ear and round the nape belongs to it
    import model as md, ear as er
    G = R['fit'] - sk.HEAD_OFF; dd = -P[:, 1]; jaw = np.interp(dd, [-13., -10.5, -8.5, -6., -3.5, -1.5, 0.], [2.6, 2.6, 2.2, 1.25, .25, -.25, -.45]); w = np.maximum(smooth01(jaw - P[:, 2], -.15, 1.0), smooth01(md.jawline(au) - z, -.10, .25))
    k = G[:, 1] > 5.3; d, _, g = er.dist(G[k, 1:], JE); q = smooth01(G[k, 1], 5.3, 6.5); w[k] = w[k] * (1 - q) + smooth01(-d * g, -.15, .15) * q; t.c = mix(t.c, hexc('#fbdccf'), w * .6)
    # scalp in the colour of the hair: over the forehead a soft edge, hidden under the fringe, from its corners on the drawn hairline
    hl = np.interp(au, [0, 4, 6.4, 7.6], [15.9, 15.9, 15.3, 13.4]); s = smooth01(z - hl, -.25, .35); k = au > 5.2; q = smooth01(au[k], 5.2, 6.3); s[k] = s[k] * (1 - q) + hairline(G[k]) * q; t.c = mix(t.c, hexc('#242326'), s); t.sp *= 1 - s; t.scalp = s; t.m = w * (1 - s)
    m = np.hypot(u - fc.MOUTH_PATCH[0], z - fc.MOUTH_PATCH[1]) < .55; t.c[m] = hexc('#7f3d3c'); t.r[m] = .8; t.sp[m] = 0; t.m[m] = 0        # mouth lining
def ear(t, R):
    """skin of the cheek; rim and lobe a little warmer, a soft shade under the roll, a hollow that is deepest behind the tragus and fades towards the back, one drawn line where the roll folds over.  The rear side lies in the shade of the head up to the rim.  The occlusion is drawn, too"""
    import ear as er
    a, b = R['uv'].T; rear = a > 10; f = ~rear; a = np.where(rear, a - 20, a); Q = np.c_[a, b]; t.c[:] = SKIN; t.r[:] = .55; t.sp[:] = .18; de, _, _ = er.dist(Q, er.EDGE, True); free = smooth01(a, .0, .9)
    t.c = mix(t.c, WARM, .34 * (1 - smooth01(de, .10, .60)) * free + .22 * blob(Q, (.95, -2.35), (.95, .75)))          # rim and lobe
    d, s, g = er.dist(Q, er.CREST); e = -d * g; on = smooth01(s, .05, .20) * (1 - smooth01(s, .74, .92)); under = np.exp(-(np.maximum(e - .24, 0) / .36) ** 1.5) * smooth01(e, .10, .26) * on * f; t.c = mix(t.c, hexc('#eeab9c'), .66 * under)          # shade of the roll
    d, s, g = er.dist(Q, er.BOWL, True); i = -d * g; q = np.interp(s, [0, .10, .22, .34, .50, .64, .78, .90, 1.], [.10, .08, .10, .30, .75, .80, .55, .20, .10]); k = smooth01(i, -.05, q) * f; deep = k * np.exp(-(np.hypot((a - .60) / .95, (b - .18) / 1.05)) ** 2.2); t.c = mix(mix(t.c, hexc('#f0b1a2'), .92 * k), hexc('#cf8071'), .86 * deep)          # hollow: a clear edge behind the tragus and below the crus, soft at the back
    d, s, _ = er.dist(Q, er.FOLD); t.c = mix(t.c, hexc('#fff3ec'), .40 * f * np.exp(-(d / .22) ** 2) * smooth01(s, 0, .3) * (1 - smooth01(s, .6, 1)))          # light on the fold
    w = .066 * smooth01(on, 0, .9) ** .7; ln = (1 - smooth01(np.abs(e - .245), w / 2 - .012, w / 2 + .014)) * f * (on > .02); t.c = mix(t.c, hexc('#7d4a47'), .92 * ln)
    d, _, _ = er.dist(Q, er.ROOT); t.m = smooth01(de, .27, .41) * rear; t.ao = np.where(rear, .40 + .55 * smooth01(d, .0, 1.1), 1 - .32 * deep - .10 * under)
# ------------------------------------------------------------------ shading helpers
def normal_map(H, px, mask, W):
    """height image (cm) and px/cm image -> tangent-space normal map, OpenGL convention (+Y up)"""
    import cv2
    gx = np.zeros_like(H); gy = np.zeros_like(H); gx[:, 1:-1] = (H[:, 2:] - H[:, :-2]) / 2; gy[1:-1] = (H[2:] - H[:-2]) / 2; m = np.zeros_like(mask); m[1:-1, 1:-1] = mask[1:-1, 2:] & mask[1:-1, :-2] & mask[2:, 1:-1] & mask[:-2, 1:-1]; gx *= m * px; gy *= m * px; n = np.stack([-gx, gy, np.ones_like(gx)], -1); return n / np.linalg.norm(n, axis=-1, keepdims=True)

# ------------------------------------------------------------------ eyes (uv: planar cm, iris -1..1)
def iris(t, R):
    """charcoal iris: melts into black under the lid, no hard pupil ring, lighter towards the bottom with one pale patch, heavy soft-edged rim"""
    x, y = R['uv'].T; r = np.hypot(x, y); a = np.arctan2(y, x); fib = fbm(a * 7 + 40, r * 1.6, 2, 3) * .6 + fbm(a * 19 + 90, r * 2.2, 7, 2) * .4
    g = pch([-1, -.84, -.64, -.50, -.28, .0, .36, 1.], [.17, .225, .290, .275, .215, .152, .118, .095])(np.clip(y - .10 * x * x, -1, 1)); c = np.stack([g * 1.0, g * .995, g * .995], -1) * (.90 + .20 * fib)[:, None]
    ga = lambda cx, cy, sx, sy, p=2.: np.exp(-np.hypot((x - cx) / sx, (y - cy) / sy) ** p)
    c = mix(c, hexc('#a09d9d'), ga(-.07, -.60, .30, .20, 2.4) * .80); c = mix(c, hexc('#3b3e3d'), ga(.48, .36, .32, .22) * .60); c = mix(c, hexc('#0c0c0e'), ga(-.04, .50, .52, .40) * .80)
    c = mix(c, hexc('#040405'), 1 - smooth01(np.hypot((x + .045) / .285, (y - .06) / .375), .72, 1.22)); c = mix(c, mix(hexc('#0b0a0c'), hexc('#2f2f32'), smooth01(-y, .50, .92) * .8), smooth01(r + .02 * np.sin(a * 2 + .5) - .05 * np.clip(-y, 0, 1) ** 2, .81, .94)); u_, v_ = (x - .665) * .78 + (y + .33) * .62, (y + .33) * .78 - (x - .665) * .62
    c = mix(c, hexc('#dfe0e3'), np.exp(-(np.hypot(u_ / .150, v_ / .055)) ** 2.4) * .62); t.c[:] = c; t.r[:] = .08; t.sp[:] = 1.
def sclera(t, R):
    """plain light gray white with the crisp cast shadow of the lid; towards the inner lower lid it melts into the skin, there is no line"""
    import face as fc, eyes as ey
    x, z = R['uv'][:, 0] + ey.IRIS['c'][0], R['uv'][:, 1] + ey.IRIS['c'][1]; U, L = (Curve(q)(np.linspace(0, 1, 80)) for q in fc.lids({})); du = np.interp(x, U[:, 0], U[:, 1]) - z; dl = z - np.interp(x, L[:, 0], L[:, 1]); t.c[:] = hexc('#ecedee'); sh = z - pch([1.8, 2.2, 2.7, 3.7, 4.6, 5.1, 5.7, 6.14, 6.5], [8.10, 8.36, 8.76, 8.98, 8.80, 8.56, 8.33, 8.12, 7.95])(x)          # the shade runs from the inner corner over the iris down to the outer corner
    t.c = mix(t.c, mix(hexc('#cdc3c8'), hexc('#baaeb5'), smooth01(x, 5.1, 6.1)), smooth01(sh, -.05, .05) * (.45 + .55 * smooth01(x, 3., 4.8))); t.c = mix(t.c, hexc('#a99aa2'), (1 - smooth01(du, .0, .16)) * .55 * smooth01(sh, -.05, .05))
    t.c = mix(t.c, hexc('#fbe3d8'), (1 - smooth01(dl, -.02, .17)) * (1 - smooth01(x, 2.7, 3.4)) * .85); t.c = mix(t.c, hexc('#f3d6cc'), (1 - smooth01(x, 1.9, 2.2)) * .7); t.r[:] = .15; t.sp[:] = .4
def eye_hl(t, R): x, y = R['uv'].T; t.c[:] = mix(hexc('#ffffff'), hexc('#77787c'), smooth01(np.hypot(x, y), .55, 1.)); t.r[:] = .1
def lash(t, R):
    """near-black line that turns russet towards the inner corner, where a soft shade runs out of its upper edge into the skin (sampled from the drawing: it keeps the eyes calm and level instead of round)"""
    import eyes as ey
    x, z = R['uv'].T; t.c[:] = ink(x); t.r[:] = .6; t.sp[:] = .1
    d, _ = polydist(np.c_[x, z], ey.LASH[:8]); e = np.clip((d - np.interp(x, ey.LASH[:, 0], ey.TH_O) + .02) / np.maximum(np.interp(x, ey.LASH[:, 0], ey.TH_S), .03), 0, 1) * (1 - smooth01(x, 2.75, 3.25)); skin_ = mix(hexc('#fee6d9'), hexc('#e4b0aa'), hem(x, z) * .75)          # what the shade has to meet at its outer edge
    sh = mix(mix(mix(t.c, hexc('#8e6061'), smooth01(e, 0, .16)), hexc('#c99a97'), smooth01(e, .10, .34)), hexc('#e6b8b0'), smooth01(e, .30, .60)); t.c = np.where((e > 0)[:, None], mix(sh, skin_, smooth01(e, .55, .98)), t.c)
def wedge(t, R):
    import eyes as ey
    x, z = R['uv'].T; d = np.interp(x, ey.LASH[:, 0], ey.LASH[:, 1]) - z; t.c[:] = hexc('#5f3537'); t.c = mix(t.c, hexc('#7d4844'), smooth01(d, .45, .95)); t.c = mix(t.c, hexc('#241113'), 1 - smooth01(d, .04, .36)); t.c = mix(t.c, hexc('#9a6358'), smooth01(7.95 - z, 0., .3) * .8); t.c = mix(t.c, hexc('#d99c8d'), smooth01(x - np.interp(z, [7.7, 7.93, 8.2, 8.54], [6.02, 6.21, 6.42, 6.62]), 0., .13) * smooth01(8.62 - z, .0, .25) * .75); t.r[:] = .6; t.sp[:] = .1          # the last term: soft outer edge
def lash_low(t, R): x, z = R['uv'].T; t.c[:] = mix(hexc('#a37f73'), hexc('#6e4841'), smooth01(x, 3.3, 5.0)); t.c = mix(t.c, hexc('#8a5a52'), smooth01(x, 5.4, 5.9)); t.r[:] = .6; t.sp[:] = 0
def crease(t, R): x, z = R['uv'].T; t.c[:] = mix(hexc('#b98379'), hexc('#6b433d'), smooth01(x, 2.0, 2.7) * (1 - smooth01(x, 3.7, 4.6))); t.r[:] = .6; t.sp[:] = 0
def mouth_line(t, R): x, z = R['uv'].T; t.c[:] = mix(hexc('#cf9c8a'), hexc('#8d5a4c'), smooth01(x, .02, .70)); t.c = mix(t.c, hexc('#57302a'), smooth01(x, .85, 1.30)); t.r[:] = .6; t.sp[:] = 0
def brow(t, R): t.c[:] = hexc('#262024'); t.r[:] = .7; t.sp[:] = 0
def mouth_in(t, R):
    x, y = R['uv'].T; c = mix(hexc('#7a3a3a'), hexc('#8f4a47'), smooth01(y, .1, .9)); th = mix(hexc('#fffaf6'), hexc('#ecdedb'), 1 - smooth01(y, .30, .62)); tg = mix(hexc('#e09a92'), hexc('#cf7f79'), smooth01(y, .35, .80)); tg = mix(tg, hexc('#c97772'), smooth01(x, 2.55, 2.95) * .7)
    t.c = np.where((x < 1)[:, None], c, np.where((x < 2)[:, None], th, tg)); t.r[:] = np.where(x < 1, .8, .3); t.sp[:] = np.where(x < 1, 0, .4)
EYE = dict(mouth_in=mouth_in, iris=iris, sclera=sclera, eye_hl=eye_hl, lash=lash, wedge=wedge, lash_low=lash_low, crease=crease, mouth_line=mouth_line, brow=brow)
