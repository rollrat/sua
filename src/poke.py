"""How far does what lies underneath come out through what lies on top, in all poses?   layers = {name: dict(V (A pose, cm), F, W (weights in the order of the bones), N optional)}"""
import numpy as np
from lib.core import *
import pose as ps
def tree(V, F):
    import bpy; from mathutils.bvhtree import BVHTree
    T = tris(F); return BVHTree.FromPolygons(V.tolist(), T.tolist()), T
def covered(tr, P, N, reach=6., back=.05):
    """per point: is there cloth in front of it (along its normal)?"""
    import bpy; from mathutils import Vector as Vec
    return np.array([tr.ray_cast(Vec(p - n * back), Vec(n), reach)[0] is not None for p, n in zip(P, N)])
def near(tr, P):
    import bpy; from mathutils import Vector as Vec
    D = np.zeros(len(P)); S = np.zeros(len(P))
    for i, p in enumerate(P): q, n, j, d = tr.find_nearest(Vec(p)); D[i] = d; S[i] = np.dot(np.array(p) - np.array(q), np.array(n))
    return D, S
def through(under, over, frames=None, B=None, margin=.6, verbose=True, reach=6., top=6):
    """under / over: one layer dict or a list of them.  Points of `under` that are covered by `over` in the modelling pose, at least `margin` cm away from the edge of what is covered, must stay covered; returns {frame: (points that show, largest distance in mm to the cloth)}"""
    from scipy.spatial import cKDTree
    un = under if isinstance(under, list) else [under]; ov = over if isinstance(over, list) else [over]; prep = lambda L: [dict(l, N=l['N'] if l.get('N') is not None else vnormals(l['V'], l['F'])) for l in L]; un, ov = prep(un), prep(ov); R = lambda L: [(*ps.rest(l['V'], l['W'], B, l['N']), l) for l in L]
    FO = []; o = 0
    for l in ov: FO += [tuple(i + o for i in f) for f in l['F']]; o += len(l['V'])
    VO = np.concatenate([l['V'] for l in ov]); VU = np.concatenate([l['V'] for l in un]); NU = np.concatenate([l['N'] for l in un]); tr, _ = tree(VO, FO); c = covered(tr, VU, NU, reach); k = cKDTree(VU[~c]).query(VU)[0] if (~c).any() else np.full(len(VU), 99.); use = c & (k > margin); RO, RU = R(ov), R(un); out = {}
    for lab, p, h in frames or ps.frames():
        f = lambda Q: [np.concatenate(q) for q in zip(*[(lambda X, n: (ps.to_model(X), n @ ps.C))(*ps.lbs(v, l['W'], p, h, B, n)) for v, n, l in Q])]; X, _ = f(RO); Y, M = f(RU); tr, _ = tree(X, FO); g = np.nonzero(use)[0]; bad = g[~covered(tr, Y[g], M[g], reach)]; D, S = near(tr, Y[bad]) if len(bad) else (np.zeros(0),) * 2; bad, D = bad[S > .005], D[S > .005]; out[lab] = (len(bad), float(D.max() * 10) if len(bad) else 0., bad)          # a ray that slips through an edge is no hole: the point must also lie on the outer side of the cloth
    if verbose:
        w = sorted(out.items(), key=lambda q: -q[1][1])[:top]; print('points watched', int(use.sum()), '| frames', len(out), 'with something showing', sum(v[0] > 0 for v in out.values()), '| worst:', ', '.join('%s %d pts %.1f mm' % (n, v[0], v[1]) for n, v in w))
    return out
def inside(points, over, frames=None, B=None, verbose=True, top=6):
    """how deep do points (hands, forearms) dip into cloth they should only touch: {frame: mm}"""
    ov = over if isinstance(over, list) else [over]; FO = []; o = 0
    for l in ov: FO += [tuple(i + o for i in f) for f in l['F']]; o += len(l['V'])
    RO = [(ps.rest(l['V'], l['W'], B), l) for l in ov]; RU = ps.rest(points['V'], points['W'], B); out = {}
    for lab, p, h in frames or ps.frames():
        X = np.concatenate([ps.to_model(ps.lbs(v, l['W'], p, h, B)) for v, l in RO]); Y = ps.to_model(ps.lbs(RU, points['W'], p, h, B)); tr, _ = tree(X, FO); D, S = near(tr, Y); m = (S < 0) & (D < 6.); out[lab] = float(D[m].max() * 10) if m.any() else 0.
    if verbose: w = sorted(out.items(), key=lambda q: -q[1])[:top]; print('deepest:', ', '.join('%s %.0f mm' % q for q in w))
    return out
