"""UV packing, uv-space rasterisation and ambient-occlusion baking."""
import numpy as np, math
from numba import njit, prange
from lib.core import *
from lib.ras import _raster
SIZE = dict(cloth=4096, skin=2048, face=2048, hair=2048, eye=1024)
PAD = dict(cloth=10, skin=10, face=8)
DENS = dict(ear=.90, sleeve_in=.35, skirt_in=.33, shorts=.30, tank=.52, boxers=.42, sole=.75, vest=.95, button=1.6, sock=1., loafer=1.25, strap=1.5, collar=1.1, tie_knot=1.4, tie_blade=1.4, trim_neck=1.15, trim_arm=1.1)
SPOT = dict(ear=((0, 1), (1, 1)), head=(None, (.5, 1)))          # face atlas: charts with a fixed place in the free strip (share of the way from the left / from the top): front and rear side of the ear, lining of the mouth.  The viewer goes by it: hair throws live shadows only on what lies near the left and right edge, the shade of the fringe falls only on the middle

def pack(rects, W, pad):
    """largest uniform scale at which all (w, h) rectangles fit on shelves; returns scale and [(x, y, rotated)] in pixels"""
    def tryit(s):
        R = []
        for i, (w, h) in enumerate(rects):
            a, b = w * s + 2 * pad, h * s + 2 * pad; rot = a < b and b <= W - 1; R.append((i, (b, a) if rot else (a, b), rot))
        R.sort(key=lambda r: -r[1][1]); shelves = []; out = [None] * len(rects); y = 0
        for i, (a, b), rot in R:
            if a > W: return None
            best = None
            for sh in shelves:                                        # shelf: [y, height, [free x-intervals as columns (x, width, used height)]]
                for c in sh[2]:
                    if c[1] >= a and sh[1] - c[2] >= b:
                        k = sh[1] - c[2] - b + (c[1] - a) * .01
                        if best is None or k < best[0]: best = (k, sh, c)
            if best is None:
                if y + b > W: return None
                shelves.append([y, b, [[a, W - a, 0.]]]); out[i] = (0, y, rot); y += b
            else:
                _, sh, c = best; out[i] = (c[0], sh[0] + c[2], rot)
                if c[2] == 0. : sh[2].append([c[0] + a, c[1] - a, 0.]); c[1] = a
                c[2] += b
        return out
    lo, hi = 1., 400.
    for _ in range(26):
        m = (lo + hi) / 2
        if tryit(m): lo = m
        else: hi = m
    return lo, tryit(lo)
def layout(L):
    """adds p.UV (per-corner atlas coordinates, 0..1, v up) to every piece; mirrored twins copy the original."""
    info = {}
    for at in ('cloth', 'skin', 'face'):
        ch = []; W = SIZE[at]; pad = PAD[at]
        for p in L:
            if p.atlas != at or p.src: continue
            for c in range(p.chart.max() + 1):
                m = np.nonzero(p.chart == c)[0]
                if not len(m): continue
                U = np.concatenate([p.uv[i] for i in m]); d = DENS.get(p.name, 1.) * p.dens; ch.append((p, m, U.min(0), (U.max(0) - U.min(0)) * d, d))
        spot = [SPOT[c[0].name][int(c[0].chart[c[1][0]])] if c[0].name in SPOT else None for c in ch]; s, q = pack([c[3] for c, f in zip(ch, spot) if f is None], W, pad); info[at] = s; it = iter(q); low = max((y + (c[3][0] if r else c[3][1]) * s + 2 * pad for c, (x, y, r) in zip([c for c, f in zip(ch, spot) if f is None], q)), default=0)
        pos = [next(it) if f is None else ((W - 2 * pad - c[3][0] * s) * f[0], (W - 2 * pad - c[3][1] * s) * f[1], False) for c, f in zip(ch, spot)]; assert all(f is None or p[1] >= low for f, p in zip(spot, pos)), 'no room for the charts with a fixed place'
        for p in L:
            if p.atlas == at and not p.src: p.UV = [None] * len(p.F); p.px = np.zeros(len(p.F))
        for (p, m, o, sz, d), (x, y, rot) in zip(ch, pos):
            for i in m:
                q = (p.uv[i] - o) * d * s
                if rot: q = np.c_[sz[1] * s - q[:, 1], q[:, 0]]
                q = q + (x + pad, y + pad); p.UV[i] = np.c_[q[:, 0] / W, 1 - q[:, 1] / W]; p.px[i] = d * s
            p.k.setdefault('rot', {})[int(p.chart[m[0]])] = rot
    for p in L:
        if p.atlas == 'hair': p.UV = p.uv; p.px = np.full(len(p.F), 28.)
        if p.atlas == 'eye' and not p.src: p.UV = eye_uv(p); p.px = np.full(len(p.F), 100.)
    by = {p.name: p for p in L}
    for p in L:
        if p.src: q = by[p.src]; p.UV = [u[::-1] for u in q.UV]; p.px = q.px
    return info
# ---- hand-made layouts
EYE = dict(iris=(.02, .52, .46), sclera=(.52, .52, .46), lash=(.02, .28, .20), wedge=(.26, .28, .20), lash_low=(.50, .28, .20), crease=(.74, .28, .20), mouth_line=(.02, .04, .20), brow=(.26, .04, .20), eye_hl=(.50, .04, .20), mouth_in=(.72, .04, .26))
def eye_uv(p):
    x, y, s = EYE[p.name]; U = np.concatenate(p.uv); lo, hi = U.min(0), U.max(0)
    if p.name in ('iris', 'eye_hl'): lo, hi = np.array([-1., -1]), np.array([1., 1])
    m = .02 * s; return [np.c_[x, y] + m + (u - lo) / np.maximum((hi - lo).max(), 1e-6) * (s - 2 * m) for u in p.uv]

@njit(cache=True, parallel=False)
def _uvras(T, W, idx, bar):
    for t in range(len(T)):
        ax, ay, bx, by, cx, cy = T[t, 0, 0], T[t, 0, 1], T[t, 1, 0], T[t, 1, 1], T[t, 2, 0], T[t, 2, 1]; ar = (bx - ax) * (cy - ay) - (by - ay) * (cx - ax)
        if abs(ar) < 1e-9: continue
        x0, x1 = max(0, int(math.floor(min(ax, bx, cx) - 1))), min(W - 1, int(math.ceil(max(ax, bx, cx) + 1))); y0, y1 = max(0, int(math.floor(min(ay, by, cy) - 1))), min(W - 1, int(math.ceil(max(ay, by, cy) + 1)))
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                px, py = x + .5, y + .5; w0 = ((bx - px) * (cy - py) - (by - py) * (cx - px)) / ar; w1 = ((cx - px) * (ay - py) - (cy - py) * (ax - px)) / ar; w2 = 1 - w0 - w1
                if w0 >= -1e-4 and w1 >= -1e-4 and w2 >= -1e-4: idx[y, x] = t; bar[y, x, 0] = w0; bar[y, x, 1] = w1; bar[y, x, 2] = w2
def rasterise(L, at):
    """per-texel piece / position / normal / paint coordinates for one atlas (unmirrored pieces only)"""
    W = SIZE[at]; TU, TP_, TN, TQ, TI, PX = [], [], [], [], [], []; ps = [p for p in L if p.atlas == at and not p.src]
    for k, p in enumerate(ps):
        N = p.N if p.N is not None else vnormals(p.V, p.F); raw = p.k.get('raw', p.uv)
        for fi, f in enumerate(p.F):
            for i in range(1, len(f) - 1): c = (0, i, i + 1); TU.append(p.UV[fi][list(c)]); TP_.append((f[0], f[i], f[i + 1])); TQ.append(raw[fi][list(c)]); TI.append(k); PX.append(p.px[fi])
        n = len(TP_) - len(TN); TN.append((k, n)) if False else None
    TU = np.array(TU) * [W, -W] + [0, W]; TP_ = np.array(TP_); TI = np.array(TI); TQ = np.array(TQ); idx = np.full((W, W), -1, np.int32); bar = np.zeros((W, W, 3), np.float32); _uvras(TU, W, idx, bar); y, x = np.nonzero(idx >= 0); t = idx[y, x]; b = bar[y, x][:, :, None]
    VV = np.concatenate([p.V for p in ps]); V0 = np.concatenate([p.k.get('P0', p.V) for p in ps]); NN = np.concatenate([p.N if p.N is not None else vnormals(p.V, p.F) for p in ps]); off = np.r_[0, np.cumsum([len(p.V) for p in ps])]; gi = TP_ + off[TI][:, None]
    return dict(W=W, y=y, x=x, tri=TP_[t], bar=bar[y, x], piece=TI[t], names=[p.name for p in ps], pos=(VV[gi[t]] * b).sum(1).astype(np.float32), pat=(V0[gi[t]] * b).sum(1).astype(np.float32), nrm=normalize((NN[gi[t]] * b).sum(1)).astype(np.float32), uv=(TQ[t] * b).sum(1).astype(np.float32), px=np.array(PX)[t].astype(np.float32), TU=TU, TI=TI, ps=ps)
def fill(img, mask, it=None):
    """extend colours outside the charts (no seams when mip-mapped)"""
    from scipy.ndimage import distance_transform_edt
    i = distance_transform_edt(~mask, return_distances=False, return_indices=True); return img[i[0], i[1]]
def ao(L, P, N, n=96, res=1400, bias=.22, skip=('hair', 'eye'), far=None):
    """cosine-weighted visibility of points P (normal N) against the whole figure, from n shadow maps. far: ignore occluders further than this (cm)"""
    V, T, o = [], [], 0
    for p in L:
        if p.atlas in skip: continue
        V.append(p.V); T.append(tris(p.F) + o); o += len(p.V)
    V, T = np.concatenate(V), np.concatenate(T).astype(np.int64); c = (V.min(0) + V.max(0)) / 2; R = np.linalg.norm(V - c, axis=1).max() * 1.01; g = (1 + 5 ** .5) / 2; acc = np.zeros(len(P), np.float32); wt = np.zeros(len(P), np.float32); P = P.astype(np.float32); N = N.astype(np.float32)
    for k in range(n):
        z = 1 - 2 * (k + .5) / n; r = (1 - z * z) ** .5; a = 2 * np.pi * k / g; D = np.array([r * np.cos(a), r * np.sin(a), z]); u = normalize(np.cross(D, [0, 0, 1.] if abs(z) < .95 else [1., 0, 0])); w = np.cross(D, u); S = res; zb = np.zeros((S, S)); q = V - c; _raster(np.c_[(q @ u / R * .5 + .5) * S, (q @ w / R * .5 + .5) * S, 1000 + q @ D], T, S, S, zb, np.zeros((S, S), np.int64), np.zeros((S, S, 3)), 0)
        nd = N @ D.astype(np.float32); m = nd > .02; p = P[m] + N[m] * bias * .8 - c.astype(np.float32); xi = np.clip((p @ u / R * .5 + .5) * S, 0, S - 1).astype(np.int32); yi = np.clip((p @ w / R * .5 + .5) * S, 0, S - 1).astype(np.int32); d = zb[yi, xi] - (1000 + p @ D); vis = (d < bias).astype(np.float32)
        if far: vis = np.maximum(vis, np.clip((d - far * .5) / (far * .5), 0, 1))
        acc[m] += vis * nd[m]; wt[m] += nd[m]
    return acc / np.maximum(wt, 1e-6)
def ao_image(L, R, step=3, who=None, **k):
    """AO evaluated on every step-th texel and interpolated.  who(piece name, name of an occluder): does the second one darken the first?"""
    import cv2
    W = R['W']; w = -(-W // step); m = (R['y'] % step == step // 2) & (R['x'] % step == step // 2); P, N = R['pos'][m], R['nrm'][m]; g = R['piece'][m]; a = np.ones(len(P), np.float32); sets = {}
    for i, n in enumerate(R['names']): sets.setdefault(tuple(q for q, p in enumerate(L) if who is None or who(n, p.name)), []).append(i)
    for occ, ps in sets.items(): j = np.isin(g, ps); a[j] = ao([L[q] for q in occ], P[j], N[j], **k) if j.any() else a[j]
    low = np.zeros((w, w), np.float32); mk = np.zeros((w, w), bool); yy, xx = np.minimum(R['y'][m] // step, w - 1), np.minimum(R['x'][m] // step, w - 1); low[yy, xx] = a; mk[yy, xx] = True
    low = fill(low, mk); low = cv2.GaussianBlur(low, (0, 0), 1.1); return cv2.resize(low, (w * step, w * step), interpolation=cv2.INTER_LINEAR)[:W, :W][R['y'], R['x']]
def ao_rest(L, R, name, who, **k):
    """occlusion of one piece in the T pose instead of the modelled one: the armpit is folded up there, and its shade would stay behind on a raised arm.  Only pieces that darken it are looked at"""
    import copy, pose as ps
    def T(p): q = copy.copy(p); V, N = ps.rest(p.V, p.k['W'] if getattr(p, 'W', None) is None else p.W, None, p.N if p.N is not None else vnormals(p.V, p.F)); q.V, q.N = ps.to_model(V), N @ ps.C; return q
    i = list(R['names']).index(name); m = R['piece'] == i; Q = {p.name: T(p) for p in L if p.name == name or (who(name, p.name) and not p.name.endswith('R'))}; p = Q[name]; idx = R['tri'][m]; b = R['bar'][m][:, :, None]; S = dict(R, y=R['y'][m], x=R['x'][m], piece=np.zeros(m.sum(), int), names=[name], pos=(p.V[idx] * b).sum(1).astype(np.float32), nrm=normalize((p.N[idx] * b).sum(1)).astype(np.float32)); return m, ao_image(list(Q.values()), S, who=who, **k)
