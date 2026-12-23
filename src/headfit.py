"""The face mesh (face.py: eyes, lids, mouth, expressions) on the head of the base body: the front of the face stays exactly where it is, everything behind it - skull, nape, underside of the jaw - is laid onto the skull of the base,
and the mesh ends on the ring where the neck of the base begins.   python headfit.py -> assets/head_fit.npz (one displacement per vertex of the finished mesh; it is added to every expression)"""
import sys, os, numpy as np
import paths, skel as sk
from lib.core import *
A = paths.ROOT + 'assets/'
def base():
    z = np.load(A + 'base_body.npz'); F = z['F'].astype(int); nb = int(z['nbody']); return z['V'].astype(float), F, nb, z['ring'].astype(int), z['ear'] > .5
def ring_curve():
    """closed curve through the ring of the base, by angle around the neck (0 = front, counted to the character's left)"""
    from scipy.interpolate import CubicSpline
    V, F, nb, ring, ear = base(); R = V[ring]; c = np.array([0, (R[:, 1].min() + R[:, 1].max()) / 2]); a = np.arctan2(R[:, 0], -(R[:, 1] - c[1])); o = np.argsort(a); a, R = a[o], R[o]; k = np.abs(a) < np.pi - 1e-6; back = R[np.argmax(R[:, 1])]; a, R = a[k], R[k]; f = CubicSpline(np.r_[-np.pi, a, np.pi], np.r_[back[None], R, back[None]], bc_type='periodic'); return f, c
def fit(log=True):
    import model as md, face as fc, body as bd
    sys.path.insert(1, os.path.dirname(os.path.abspath(__file__)) + '/mannequin')
    import bpy, head as hd; from mathutils import Vector as Vec; from mathutils.bvhtree import BVHTree
    H = hd.Shape(hd.Face()); T = md.head_topology(); V0 = sk.h2w(md.finished_old({})[2]); F2 = T['F2']; n = len(V0); b = bd.border(F2); ring = b[V0[b, 2] < sk.HEAD_OFF[2] + .5]; assert len(ring) == 84, len(ring)
    front = (V0[:, 1] < -5.1) & (V0[:, 2] > 131.4); keep = (H.kept(V0) > .9999) & (V0[:, 2] > 131.4); keep |= front & (V0[:, 2] > hd.jaw_z(V0[:, 1]) + .7); nb = neighbours(F2, n)
    VB, FB, nbody, rb, ear = base(); G = [tuple(int(v) for v in dict.fromkeys(f)) for f in FB if not ear[f].any()]; tree = BVHTree.FromPolygons(VB.tolist(), G); eb = VB[ear]; eb = eb[eb[:, 0] > 0]; from scipy.spatial import cKDTree; kd = cKDTree(eb)
    def project(P):
        P = H.project(P, 2); d, _ = kd.query(P * np.where(P[:, :1] < 0, [-1, 1, 1], 1)); far = smooth01(d, .5, 1.6); Q = P.copy()
        for i in np.nonzero(far > 0)[0]:
            q = tree.find_nearest(Vec(P[i]), 1.2)
            if q[0] is not None: Q[i] = P[i] + (np.array(q[0]) - P[i]) * far[i]
        return Q
    f, c = ring_curve(); old = V0[ring]; co = np.array([0, (old[:, 1].min() + old[:, 1].max()) / 2]); t = np.arctan2(old[:, 0], -(old[:, 1] - co[1])); mid = np.abs(old[:, 0]) < 1e-6
    # ring: every second point is a point of the ring of the base, the others lie half way between on the curve
    RB = VB[rb]; ab = np.arctan2(RB[:, 0], -(RB[:, 1] - c[1])); ab = np.where(np.abs(np.abs(ab) - np.pi) < 1e-6, np.pi, ab); ab = np.sort(ab); assert len(ab) == 42; o = np.argsort(np.where(np.abs(np.abs(t) - np.pi) < 1e-6, np.pi, t)); k0 = int(np.nonzero(np.abs(t[o]) < 1e-6)[0][0]); b0 = int(np.nonzero(np.abs(ab) < 1e-6)[0][0]); tg = np.zeros(84)
    for j, i in enumerate(o):
        q, r = divmod(j - k0, 2); a0 = ab[(b0 + q) % 42]
        if r: a1 = ab[(b0 + q + 1) % 42]; a0 = a0 + (np.angle(np.exp(1j * (a1 - a0)))) / 2
        tg[i] = np.angle(np.exp(1j * a0))
    P1 = f(np.where(tg <= -np.pi + 1e-9, np.pi, tg)); P1[mid, 0] = 0; pins = {int(i): np.zeros(3) for i in np.nonzero(keep)[0]}; pins.update({int(i): P1[k] - V0[i] for k, i in enumerate(ring)})
    D = relax_solve(n, nb, pins); V = V0 + D; fr = ~keep; fr[ring] = False; M = bd.nbr_mat(F2, n); m0 = np.abs(V0[:, 0]) < 1e-6; on = np.nonzero(fr)[0]
    mir = cKDTree(V0).query(V0 * (-1, 1, 1))[1]
    for k in range(160):
        V[on] += .6 * ((M @ V)[on] - V[on]); V[m0, 0] = 0
        if k % 4 == 3 or k > 150: V[on] = project(V[on])
        V = (V + V[mir] * (-1, 1, 1)) / 2; V[ring] = P1
    # the seam between the untouched face and the new skull: a band of a few rows bends evenly from one into the other
    hop = bd.cage_rows(F2, n, np.nonzero(keep)[0]); band = fr & (hop < 9); w = (1 - smooth01(hop, 5., 9.)) * band; w[ring] = 0; X = V.copy()
    for _ in range(60):
        L = M @ X - X; X = X - (M @ L - L) * .35 * w[:, None]; X[m0, 0] = 0          # least bending, not least stretch: no flat spot
    V = (X + X[mir] * (-1, 1, 1)) / 2; V[ring] = P1; e = cKDTree(V[ring]).query(RB)[0]; assert e.max() < 1e-4, e.max()
    if log:
        e = np.array([(a, q) for a in range(n) for q in nb[a] if a < q]); L0, L1 = (np.linalg.norm(X[e[:, 0]] - X[e[:, 1]], axis=1) for X in (V0, V)); m = fr[e].any(1); print('free vertices', int(fr.sum()), 'edge length ratio new / old: 1%%, median, 99%%  %.2f %.2f %.2f' % tuple(np.percentile((L1 / L0)[m], (1, 50, 99)))); N = vnormals(V, F2)
        T3 = tris(F2); g = np.cross(V[T3[:, 1]] - V[T3[:, 0]], V[T3[:, 2]] - V[T3[:, 0]]); s = (g * N[T3[:, 0]]).sum(1); print('faces turned over', int(((s < 0) & fr[T3].all(1)).sum()), 'of', int(fr[T3].all(1).sum()), '| largest move %.2f cm, kept vertices moved %.4f' % (np.linalg.norm(V - V0, axis=1).max(), np.abs((V - V0)[keep]).max()))
    np.savez_compressed(A + 'head_fit.npz', D=(V - V0).astype(np.float32), ring=ring.astype(np.int32), keep=keep); return V, V0, F2
_M = {}
def move():
    if 'D' not in _M: _M['D'] = np.load(A + 'head_fit.npz')['D'].astype(float)
    return _M['D']
if __name__ == '__main__':
    V, V0, F2 = fit(); from lib.ras import sheet; O = paths.out(); mk = lambda X: [dict(name='h', V=X, F=F2)]; VB, FB, nb, ring, ear = base(); B = [dict(name='b', V=VB, F=[tuple(int(v) for v in dict.fromkeys(f)) for f in FB[nb:]])]
    v = [(0, 0), (45, 0), (90, 0), (135, 0), (180, 0), (40, -30), (90, -25)]; sheet(mk(V0), v, O + 'hf0.png', cols=7, w=300, h=360, center=(0, 1.5, 141), size=26); sheet(mk(V), v, O + 'hf1.png', cols=7, w=300, h=360, center=(0, 1.5, 141), size=26); sheet(B, v, O + 'hf2.png', cols=7, w=300, h=360, center=(0, 1.5, 141), size=26)
    import cv2; cv2.imwrite(O + 'hf.png', np.vstack([cv2.imread(O + f'hf{i}.png') for i in range(3)]))
