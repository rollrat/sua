"""Lays hands and forearms on the clothes instead of in them, and shoes or bare feet on the floor instead of in it, separately for the uniform (thick vest, skirt) and for the sleeveless top (barefoot, and lower by the thickness of the soles; that is done by the viewer and is not in the poses).
python armfit.py [uniform|inner|both] [--poses a,b,...] [--dry] [--again]
--again: second pass, for poses whose legs had to be corrected (kneeling, some steps): legs and skirt as they stand after the first pass, so that the hands lie on the thighs where they really are.
Reads assets/poses.json (made for the bare body), writes viewer/poses.json: every pose may get  wear: {outfit: [{rot: {bone: q}, hips: [x, y, z]}, ...]}  (one entry per key, only what differs); clips.js picks it.
How: skirt and hair as the viewer settles them; then, for every key, the smallest turns of shoulder, elbow, wrist (and of ankle, toes, hips height) for which no point of hand and forearm lies inside clothes, body or other arm and no point of the soles below the floor (non-negative least squares, linearised a few times).  Loops are solved once more around the smoothed result, so nothing jumps.
A hand that lay on the bare body must also lie on the clothes: in a still the palm and every finger that touched are drawn to them again (Fit.resting), in a loop the hand stays as far from the clothes as it was from the body (Fit.drawn).  The fingers may bend for it."""
import sys, json, time, re, numpy as np, os
from numba import njit
import vrm, bvh, shot
from vrm import norm, V3, HERE
import pose as ps
BASE = V3 + 'assets/poses.json'; OUT = V3 + vrm.VIEW + '/poses.json'
# ------------------------------------------------------------------ fast kinematics
@njit(cache=True)
def _q2m(q, R):
    n = (q[0] * q[0] + q[1] * q[1] + q[2] * q[2] + q[3] * q[3]) ** .5; x, y, z, w = q[0] / n, q[1] / n, q[2] / n, q[3] / n
    R[0, 0] = 1 - 2 * (y * y + z * z); R[0, 1] = 2 * (x * y - z * w); R[0, 2] = 2 * (x * z + y * w); R[1, 0] = 2 * (x * y + z * w); R[1, 1] = 1 - 2 * (x * x + z * z); R[1, 2] = 2 * (y * z - x * w); R[2, 0] = 2 * (x * z - y * w); R[2, 1] = 2 * (y * z + x * w); R[2, 2] = 1 - 2 * (x * x + y * y)
@njit(cache=True)
def _part(q, w):
    """slerp from no turn to q"""
    x, y, z, c = q; s = (x * x + y * y + z * z) ** .5
    if c < 0: x, y, z, c = -x, -y, -z, -c
    if s < 1e-9: return np.array([0., 0., 0., 1.])
    a = np.arctan2(s, c) * w; k = np.sin(a) / s; return np.array([x * k, y * k, z * k, np.cos(a)])
@njit(cache=True)
def _fk(Q, hips, par, off, kind, src, wt, ax, R, P):
    L = np.zeros((3, 3))
    for i in range(len(Q)):
        q = Q[i]
        if kind[i] == 1: q = _part(Q[src[i]], wt[i])
        elif kind[i] == 2:          # the part of the turn about the axis (what is left after the shortest way to the turned axis)
            s = Q[src[i]]; _q2m(s, L); a = np.zeros(3); a[ax[i]] = 1.; b = L[:, ax[i]].copy(); c = np.cross(a, b); g = np.array([c[0], c[1], c[2], 1. + a @ b]); g /= (g * g).sum() ** .5 + 1e-12; gx, gy, gz, gw = -g[0], -g[1], -g[2], g[3]; x, y, z, w = s
            q = _part(np.array([gw * x + gx * w + gy * z - gz * y, gw * y - gx * z + gy * w + gz * x, gw * z + gx * y - gy * x + gz * w, gw * w - gx * x - gy * y - gz * z]), wt[i])
        _q2m(q, L); p = par[i]
        if p < 0: R[i] = L; P[i] = off[i] + hips
        else: R[i] = R[p] @ L; P[i] = P[p] + R[p] @ off[i]
class Rig:
    def __init__(s, model):
        B = ps.skeleton(); s.names = [b['name'] for b in B]; s.ix = {n: i for i, n in enumerate(s.names)}; assert model.names[:len(B)] == s.names; s.n = len(B); H = np.array([b['head'] for b in B]); s.par = np.array([-1 if b['parent'] is None else s.ix[b['parent']] for b in B]); s.off = np.array([H[i] - (H[p] if p >= 0 else 0) for i, p in enumerate(s.par)]); c = [b.get('con') for b in B]
        s.kind = np.array([0 if q is None else 1 if q['type'] == 'rotation' else 2 for q in c]); s.src = np.array([-1 if q is None else s.ix[q['source']] for q in c]); s.wt = np.array([0. if q is None else q['weight'] for q in c]); s.ax = np.array([0 if q is None or q['type'] == 'rotation' else 'XYZ'.index(q['axis']) for q in c]); s.H = H; s.con = c
        s.up = [[i] for i in range(s.n)]
        for i in range(s.n):
            while s.par[s.up[i][-1]] >= 0: s.up[i].append(int(s.par[s.up[i][-1]]))
    def quats(s, rot): Q = np.zeros((s.n, 4)); Q[:, 3] = 1; [Q.__setitem__(s.ix[k], v) for k, v in rot.items() if k in s.ix]; return Q
    def fk(s, Q, hips): R, P = np.zeros((s.n, 3, 3)), np.zeros((s.n, 3)); _fk(np.asarray(Q, float), np.asarray(hips, float), s.par, s.off, s.kind, s.src, s.wt, s.ax, R, P); return R, P
if __name__ == '__main__' and '--selftest' in sys.argv:
    m = vrm.Model(); r = Rig(m); t = 0
    for lab, p, h in ps.frames():
        R0, P0 = ps.fk(p, h); a = time.time(); R, P = r.fk(r.quats(p), h); t += time.time() - a; assert np.abs(R - R0).max() < 1e-6 and np.abs(P - P0).max() < 1e-6, lab
    print('fk agrees with pose.fk in', len(ps.frames()), 'frames', round(t / len(ps.frames()) * 1e6), 'us each'); sys.exit()
# ------------------------------------------------------------------ smallest correction that keeps points out of things
@njit(cache=True)
def _qp(G, h, soft, it):
    """min |y|^2 + sum soft_i s_i^2  with  G y + s >= h  (projected Gauss-Seidel on the dual)"""
    m, k = G.shape; u = np.zeros(m); y = np.zeros(k); d = np.array([(G[i] * G[i]).sum() for i in range(m)]) + 1. / soft
    for _ in range(it):
        c = 0.
        for i in range(m):
            v = max(0., u[i] + (h[i] - (G[i] * y).sum() - u[i] / soft[i]) / d[i]); e = v - u[i]
            if e != 0.:
                u[i] = v; y += G[i] * e; c = max(c, abs(e) * d[i])
        if c < 1e-5: break
    return y
class Dof:
    """a turn of a bone about one of its own axes"""
    def __init__(s, rig, bone, axis, cost): s.bone, s.axis, s.cost = rig.ix[bone], axis, cost; s.down = np.array([1. if s.bone in rig.up[i] else 0. for i in range(rig.n)]); [s.down.__setitem__(i, rig.wt[i]) for i in range(rig.n) if rig.src[i] == s.bone and not (rig.kind[i] == 2 and rig.ax[i] != axis)]
ARM = [('UpperArm', 0, .8), ('UpperArm', 1, 1.), ('UpperArm', 2, 1.), ('LowerArm', 1, .8), ('Hand', 0, 1.), ('Hand', 1, 1.4), ('Hand', 2, 1.4)]
TOUCH = .04          # cm: a hand that rests lies at most this far above the cloth
LEG = [('UpperLeg', 0, 1.), ('UpperLeg', 2, 2.), ('LowerLeg', 0, 1.), ('Foot', 0, 1.2), ('Foot', 2, 2.), ('Toes', 0, 1.)]; FLOOR, KNEE = -.03, .03          # cm: height of the soles, greatest height of a knee on the floor
CLEAR = -.10; NEAR = 1.6; TOL = .12          # cm: skin may press this far into cloth; points this close are watched; done when nothing lies deeper than this beyond the clearance
class Fit:
    """one outfit: the pieces, which points must stay out of what, and how they move with every degree of freedom"""
    def __init__(s, model, wear, fingers=False):
        import poke_vrm as pk
        s.m, s.wear, s.rig = model, wear, Rig(model); s.rig.off[0, 1] -= model.bare if wear == 'inner' else 0.; s.fingers = [n[:-2] for i, n in enumerate(s.rig.names) if n.endswith('_L') and s.rig.names[s.rig.par[i]] == 'Hand_L' and not n.startswith('Thumb')]; s.L = {l.name: l for l in pk.layers(model, wear) if l.p.mesh not in ('Eye', 'Hair', 'HairFront') and l.name != 'ear'}; s.D = [Dof(s.rig, f'{b}_{q}', a, c) for q in 'LR' for b, a, c in ARM + [(n, 2, .9) for n in s.fingers] * fingers]; K = len(s.D); s.cost = np.array([d.cost for d in s.D]); dn = np.zeros((len(model.names), K)); dn[:s.rig.n] = np.array([d.down for d in s.D]).T
        s.Wd = {n: (l.p.W[:, :, None] * dn[l.p.J]).sum(1) for n, l in s.L.items()}; hide = {'shorts', 'skirt_in', 'shirt_front'} if wear == 'uniform' else set(); s.solid = [l for n, l in s.L.items() if l.out and n not in hide and n not in ('sleeve_in',)]; s.pts = {}
        for a, f, h in pk.arms(model, list(s.L.values())):
            s.pts[a.name] = (a, np.r_[f, h], np.r_[spread(a.p.A, f, 130), spread(a.p.A, h, 260)])
        s.handpts = {n: spread(l.p.A, h, 40) for (l, f, h) in pk.arms(model, list(s.L.values())) for n in [l.name]}
        for n in ('sleeve', 'sleeveR'):          # the loose half of the sleeve must not hang inside the vest
            if n in s.L: l = s.L[n]; v = np.unique(l.T); x = np.abs(l.p.A[v]); w = (l.p.W[v] * np.isin(l.p.J[v], [s.rig.ix[b] for b in s.rig.names if b.startswith(('UpperArm', 'ElbowBend', 'LowerArm'))])).sum(1); v = v[w > .95]; s.pts[n] = (l, v, spread(l.p.A, v, 60))
        import body as bd          # the bare body (never drawn): it tells which way out is, up from a thigh, sideways from the waist
        B = bd.base(); W = B['W']; nm = list(B['names']); T = np.array([(q[0], q[i], q[i + 1]) for q in B['F'] for i in range(1, len(q) - 1)]); s.bV = ps.rest(B['V'], W); s.bJ = np.argsort(-W, 1)[:, :4]; s.bW = np.take_along_axis(W, s.bJ, 1); s.bW /= s.bW.sum(1, keepdims=True); s.bT = {}
        for q in 'LR': a = W[:, [i for i, x in enumerate(nm) if x.endswith('_' + q) and re.match('UpperArm|ShoulderHalf|LowerArm|ElbowBend|Forearm|Hand|Thumb|Index|Middle|Ring|Little', x)]].sum(1); t = T[(a[T] < .3).all(1)]; s.bT['arm' if q == 'L' else 'armR'] = (t, bvh.Tree(B['V'], t))
    def base(s, M):
        """positions with the matrices of the viewer; only what hangs on the arms is recomputed later"""
        s.M = M; s.X0 = {n: s.m.pose(l.p, M) * 100 for n, l in s.L.items()}; s.arm = {n: (s.Wd[n].sum(1) > 1e-6) for n in s.L}; [l.fit(s.X0[n]) for n, l in s.L.items()]
    def place(s, Q, hips):
        R, P = s.rig.fk(Q, hips); s.R, s.P = R, P; M = s.M.copy(); M[:s.rig.n, :, :3] = R; M[:s.rig.n, :, 3] = P
        for n, l in s.L.items():
            if s.arm[n].any(): l.fit(s.m.pose(l.p, M) * 100)
        r = np.ascontiguousarray(M[:s.rig.n, :, :3]); t = np.ascontiguousarray(M[:s.rig.n, :, 3] - np.einsum('bij,bj->bi', r, s.rig.H)); s.bX = np.empty_like(s.bV); vrm._skin(s.bV, s.bJ, s.bW, r, t, s.bX); s.bX *= 100; s.stale = set(s.bT)
    def out(s, n, P):
        """for points of an arm: the way out, straight away from the bare body"""
        t, tr = s.bT[n]
        if n in s.stale: tr.fit(s.bX); s.stale.discard(n)
        D, I, B = tr.nearest(P); T = t[I]; d = P - (s.bX[T] * B[:, :, None]).sum(1); m = np.cross(s.bX[T[:, 1]] - s.bX[T[:, 0]], s.bX[T[:, 2]] - s.bX[T[:, 0]]); m = norm(m); return norm(np.where(((d * m).sum(1) > .3)[:, None], d, m))
    def resting(s, reach=.5):
        """at the present pose, on the bare body: [(piece, points of the palm or of one finger, its distance from the body)] of what is nearer than `reach`"""
        o = []
        for n in ('arm', 'armR'):
            l = s.L[n]; t, tr = s.bT[n]; q = n[3:] or 'L'; fi = [[i for i in range(s.rig.n) if s.rig.ix[f'{f}_{q}'] in s.rig.up[i][1:]] for f in s.fingers]
            if n in s.stale: tr.fit(s.bX); s.stale.discard(n)
            for b in [[s.rig.ix['Hand_' + q]]] + fi:
                v = np.nonzero((l.p.W * np.isin(l.p.J, b)).sum(1) > .6)[0]; D, I, B = tr.nearest(l.X[v]); T = t[I]; m = np.cross(s.bX[T[:, 1]] - s.bX[T[:, 0]], s.bX[T[:, 2]] - s.bX[T[:, 0]]); d = l.X[v] - (s.bX[T] * B[:, :, None]).sum(1); g = 0. if ((d * m).sum(1) < 0).any() else float(D.min())
                if g < reach: o.append((n, v, g))
        return o
    def other(s, n, v):
        """distance of these points of an arm from the other arm and its sleeve"""
        return min([1e9, *s.rows(s.own(n) | {k for k in s.L if not k.startswith(('arm', 'sleeve'))}, s.L[n], np.unique(v))[0]])
    def drawn(s, rot, hips, reach=2.5):
        """loops: a hand on the body or on its way to it stays as far from the clothes as it was from the bare body, the firmer the nearer it is, so that nothing jumps: [(piece, points, allowed distance, weight)]"""
        s.place(s.rig.quats(rot), hips); R = s.resting(reach); o = []
        for n in {q[0] for q in R}:
            f = min(1., max(0., (s.other(n, np.concatenate([q[1] for q in R if q[0] == n])) - .8) / .7))
            for m, v, g in R:
                k = 1 - g / reach; k = f * k * k * (3 - 2 * k)
                if m == n and k > .02: o.append((n, v, max(TOUCH, g), k))
        return o
    def hold(s, rest):
        """of each resting part the point nearest to what is not an arm: [(how much too far off, derivative, weight)]"""
        o = []
        for n, v, t, k in rest:
            g, A, _, _ = s.rows({k for k in s.L if k.startswith(('arm', 'sleeve', 'trim_arm'))}, s.L[n], v, 11.)
            if len(g): i = int(np.argmin(g)); o.append((float(g[i]) - t, A[i], k))
        return o
    def rows(s, own, l, v, NEAR=NEAR):
        """constraints of the points v of a piece against everything else: (signed distance, derivative, name of the other)"""
        X = l.X[v]; lo, hi = X.min(0) - NEAR, X.max(0) + NEAR; g, A, who, idx = [], [], [], []; ax = [s.R[d.bone][:, d.axis] for d in s.D]; ce = [s.P[d.bone] * 100 for d in s.D]
        for o in s.solid:
            if o.name in own or (o.lo > hi).any() or (o.hi < lo).any(): continue
            b = np.nonzero(((X > o.lo - NEAR) & (X < o.hi + NEAR)).all(1))[0]
            if not len(b): continue
            D, I, B = o.tree.nearest(X[b], max(6., NEAR)); ok = I >= 0; b, D, I, B = b[ok], D[ok], I[ok], B[ok]
            if not len(b): continue
            T = o.T[I]; n = norm((o.N[T] * B[:, :, None]).sum(1)); q = (o.X[T] * B[:, :, None]).sum(1); d = X[b] - q; S = (d * n).sum(1); D = D.copy(); e = ((B < 1e-6) & o.bt[I]).any(1); flat = norm(np.cross(o.X[T[:, 1]] - o.X[T[:, 0]], o.X[T[:, 2]] - o.X[T[:, 0]])); ins = (S < -.7 * D) & ((d * flat).sum(1) < 0) & ((X[b] > o.lo) & (X[b] < o.hi)).all(1) & ~e; far = np.nonzero(ins & (D > 1.5))[0]; ins[far] = bvh.winding(X[b[far]], o.X, o.T) > .4 if len(far) else False; k = ins | (D < NEAR); b, D, T, B, n, q, d, ins = b[k], D[k], T[k], B[k], n[k], q[k], d[k], ins[k]
            if not len(b): continue
            sg = np.where(ins, -1., 1.); u = np.where(D[:, None] > .05, d * (sg / np.maximum(D, 1e-9))[:, None], n)
            if ins.any() and l.name in s.bT and not o.name.startswith(('arm', 'sleeve')): i = np.nonzero(ins)[0]; r = s.out(l.name, X[b[i]]); t, h = o.tree.ray(X[b[i]], r, 9., True); m = np.cross(o.X[o.T[h][:, 1]] - o.X[o.T[h][:, 0]], o.X[o.T[h][:, 2]] - o.X[o.T[h][:, 0]]); ok = (h >= 0) & ((m * r).sum(1) > 0) & (t < 1.6 * D[i] + .5); i, r, t = i[ok], r[ok], t[ok]; u[i] = r; D[i] = t
            Wx = s.Wd[l.name][v[b]]; Wq = (s.Wd[o.name][T] * B[:, :, None]).sum(1); x = X[b]; J = np.stack([((np.cross(a, x - c) * Wx[:, k:k + 1] - np.cross(a, q - c) * Wq[:, k:k + 1]) * u).sum(1) for k, (a, c) in enumerate(zip(ax, ce))], 1); g.append(D * sg); A.append(J); who += [o.name] * len(b); idx.append(v[b])
        return (np.concatenate(g), np.concatenate(A), who, np.concatenate(idx)) if g else (np.zeros(0), np.zeros((0, len(s.D))), [], np.zeros(0, int))
    def own(s, n): r = n.endswith('R'); return {'arm' + 'R' * r, 'sleeve' + 'R' * r, 'trim_arm' + 'R' * r} | ({'arm', 'armR', 'sleeve', 'sleeveR', 'leg', 'legR'} if n.startswith('sleeve') else set())
    def depth(s, every=True):
        """deepest point now: {piece: (cm, in what)}"""
        o = {}
        for n, (l, a, v) in s.pts.items(): g, _, who, _ = s.rows(s.own(n), l, a if every else v); o[n] = (float(-g.min()), who[int(np.argmin(g))]) if len(g) and g.min() < 0 else (0., '')
        return o
    def quats(s, w): return s.turned(s.Q0, s.D, w)
    def changed(s, rot, D, w):
        """{bone: new quaternion} of the bones that turned by more than a tenth of a degree"""
        Q = s.turned(s.rig.quats(rot), D, w); return {s.rig.names[b]: np.round(ps.qn(Q[b]), 5).tolist() for b in sorted({d.bone for d in D}) if max(abs(w[k]) for k, d in enumerate(D) if d.bone == b) > np.radians(.1)}
    def turned(s, Q, D, w):
        Q = Q.copy()
        for b in {d.bone for d in D}:
            r = np.zeros(3)
            for k, d in enumerate(D):
                if d.bone == b: r[d.axis] = w[k]
            a = np.linalg.norm(r)
            if a > 1e-9: Q[b] = ps.qmul(Q[b], np.r_[r / a * np.sin(a / 2), np.cos(a / 2)])
        return Q
    def solve(s, rot, hips, target=None, start=None, it=14, w_hands=.35, more=0., every=False, step=.22, rest=()):
        """turns (radians) of the degrees of freedom; target: where they would like to be (loops: the smoothed course); more: extra room in cm; every: once the watched points are free, look at all the others and watch those that still lie too deep"""
        s.Q0 = s.rig.quats(rot); K = len(s.D); wt = np.zeros(K) if target is None else target; w = wt.copy() if start is None else start.copy(); s.place(s.Q0, hips); H = np.diag(s.cost ** 2); a, b = s.L['arm'], s.L['armR']; ha, hb = s.handpts['arm'], s.handpts['armR']; dd = np.linalg.norm(a.X[ha][:, None] - b.X[hb][None], axis=2)
        if dd.min() < 3.:          # hands that touch each other stay together
            ax = [s.R[d.bone][:, d.axis] for d in s.D]; ce = [s.P[d.bone] * 100 for d in s.D]; i, j = np.unravel_index(np.argsort(dd.ravel())[:8], dd.shape)
            for p, q in zip(ha[i], hb[j]): r = np.stack([np.cross(x, a.X[p] - c) * s.Wd['arm'][p, k] - np.cross(x, b.X[q] - c) * s.Wd['armR'][q, k] for k, (x, c) in enumerate(zip(ax, ce))], 1); H += r.T @ r * w_hands ** 2 / 8
        U = np.linalg.cholesky(H).T; Ui = np.linalg.inv(U); fl = {q: s.Q0[s.rig.ix['LowerArm_' + q]] for q in 'LR'}; best = (1e9, w); watch = {nm: v for nm, (_, _, v) in s.pts.items()}; rounds = 6 if every else 0; n = -1; end = it; tried = []
        while n + 1 < end:
            n += 1
            s.place(s.quats(w), hips); G, h, so = [], [], []; worst = 0.
            for nm, (l, _, _) in s.pts.items():
                g, A, who, _ = s.rows(s.own(nm), l, watch[nm]); slack = nm.startswith('sleeve'); c = np.full(len(g), -2.4 if slack else CLEAR + more); f = np.array([x.startswith(('arm', 'sleeve')) for x in who], bool)
                if len(g): c[f & (not slack)] = -.15 + more; worst = max(worst, float((c - g).max()) * (.3 if slack else 1.)); k = np.argsort(g - c)[:140]; G.append(A[k]); h.append((c - g)[k] - A[k] @ (wt - w)); so.append(np.full(len(k), .01 if slack else 4.))
            for d, r, k in s.hold(rest): G.append(-r[None]); h.append(np.array([d - more + r @ (wt - w)])); so.append(np.array([k])); worst = max(worst, (d - more) * k)
            for i, d in enumerate(s.D):          # the elbow does not bend backwards
                if s.rig.names[d.bone].startswith('LowerArm'): q = fl[s.rig.names[d.bone][-1]]; sgn = -1. if s.rig.names[d.bone].endswith('_L') else 1.; f0 = 2 * np.arctan2(q[1], q[3]) * sgn; r = np.zeros((1, K)); r[0, i] = sgn * 30; G.append(r); h.append(np.array([(np.radians(2.) - f0) * 30 - r[0] @ wt])); so.append(np.array([4.]))
            if worst < best[0] - 1e-3: best = (worst, w.copy())
            if worst < TOL and (n or target is not None or not w.any()):
                new = 0
                if rounds:
                    rounds -= 1; deep = max([d * k for d, _, k in s.hold(rest)], default=0.)
                    for nm, (l, a, _) in s.pts.items():
                        if nm.startswith('sleeve'): continue
                        g, _, who, idx = s.rows(s.own(nm), l, a); c = np.where([x.startswith(('arm', 'sleeve')) for x in who], -.15, CLEAR) + more if len(g) else 0.; k = np.setdiff1d(idx[(c - g) > TOL], watch[nm]) if len(g) else np.zeros(0, int); deep = max(deep, float((c - g).max()) if len(g) else 0.); new += len(k); watch[nm] = np.r_[watch[nm], k]
                    tried.append((deep, w.copy()))
                if not new: break
                best = (1e9, w.copy()); end = n + 1 + it; continue
            if not G: break
            y = _qp(np.concatenate(G) @ Ui, np.concatenate(h), np.concatenate(so) * 400., 300); st = wt + Ui @ y - w; m = np.abs(st).max(); w = w + st * min(1., step / max(m, 1e-9))
        if tried:          # of all rounds the one in which the least of all points lies deep
            s.place(s.quats(best[1]), hips); deep = max([d * k for d, _, k in s.hold(rest)], default=0.)
            for nm, (l, a, _) in s.pts.items():
                if not nm.startswith('sleeve'): g, _, who, _ = s.rows(s.own(nm), l, a); deep = max(deep, float((np.where([x.startswith(('arm', 'sleeve')) for x in who], -.15, CLEAR) + more - g).max()) if len(g) else 0.)
            best = min(tried + [(deep, best[1])], key=lambda q: q[0])
        s.place(s.quats(best[1]), hips); return best[1], best[0]
    def still(s, rot, hips, raw):
        """as solve, over all points; where a hand is caught between two layers (crossed arms) the way out depends on where one starts: try several, the arms opened first or in smaller steps, and take the one that leaves the least inside with the smallest turns"""
        R = [s.solve(rot, hips, every=True)]
        if R[0][1] > .15:
            nm = [(s.rig.names[d.bone], d.axis) for d in s.D]; l, r = nm.index(('UpperArm_L', 2)), nm.index(('UpperArm_R', 2)); q = np.radians
            for a, b, st in ((0, 0, .08), (12, 12, .12), (22, 0, .12), (0, 22, .12), (22, 22, .1), (12, 0, .08), (0, 12, .08)): w = np.zeros(len(s.D)); w[l], w[r] = q(a), -q(b); R.append(s.solve(rot, hips, start=w, every=True, it=22, step=st))
            R.sort(key=lambda e: max(e[1], .05) + .12 * np.sqrt(((e[0] * s.cost) ** 2).sum())); s.place(s.quats(R[0][0]), hips)
        s.place(s.rig.quats(raw['rot']), raw['hips']); rest = s.resting(); s.place(s.quats(R[0][0]), hips); s.gaps = None; near = {n: s.other(n, np.concatenate([q[1] for q in rest if q[0] == n])) for n in {q[0] for q in rest}}; rest = [(n, v, TOUCH, 1.) for n, v, _ in rest if near[n] > 1.5]          # a hand on the other arm stays as it is
        if rest:
            a = max([d + TOUCH for d, _, _ in s.hold(rest)], default=0.); T = [s.solve(rot, hips, start=R[0][0], every=True, it=24, step=.1, rest=rest), s.solve(rot, hips, start=np.zeros(len(s.D)), every=True, it=24, step=.15, rest=rest)]; T.sort(key=lambda e: max(e[1], .1) + .12 * np.sqrt(((e[0] * s.cost) ** 2).sum())); R[0] = T[0]; s.place(s.quats(R[0][0]), hips); s.gaps = (a, max([d + TOUCH for d, _, _ in s.hold(rest)], default=0.))
        return R[0]
    def feet(s, rot, hips, target=None, it=12):
        """turns of hip, knee, ankle and a lift of the hips (only when she kneels) that bring shoes, socks, bare feet and knees out of the floor: (corrections, deepest point before, after)"""
        if not hasattr(s, 'DL'):
            s.DL = [Dof(s.rig, f'{b}_{q}', a, c) for q in 'LR' for b, a, c in LEG]; dn = np.zeros((len(s.m.names), len(s.DL))); dn[:s.rig.n] = np.array([d.down for d in s.DL]).T; s.low = [(l, np.unique(l.p.T), (l.p.W[:, :, None] * dn[l.p.J]).sum(1)) for n, l in s.L.items() if n.rstrip('R') in ('sole', 'loafer', 'strap', 'sock', 'leg', 'foot')]
        Q0 = s.rig.quats(rot); K = len(s.DL) + 1; wt = np.zeros(K) if target is None else target; w = wt.copy(); first = None; best = (1e9, w)
        for n in range(it):
            Q, h = s.turned(Q0, s.DL, w[:-1]), np.asarray(hips, float) + (0, w[-1], 0); R, P = s.rig.fk(Q, h); M = s.M.copy(); M[:s.rig.n, :, :3] = R; M[:s.rig.n, :, 3] = P; G, H = [], []; worst = 0.; knees = False
            for l, v, Wd in s.low:
                X = s.m.pose(l.p, M)[v] * 100; y = X[:, 1]; k = np.nonzero(y < .8)[0]
                turn = lambda q: np.stack([np.cross(R[d.bone][:, d.axis], X[q] - P[d.bone] * 100)[:, 1] * Wd[v[q], i] for i, d in enumerate(s.DL)] + [np.full(len(q), 100.)], 1)
                if l.name.startswith('leg') and y.min() < 2.2:          # she kneels: the knee rests on the floor, it neither sinks in nor hovers over it
                    knees = True; q = np.array([int(np.argmin(y))]); J = turn(q); G.append(-J); H.append(y[q] - KNEE + J @ (wt - w)); worst = max(worst, float(y[q[0]] - KNEE - .02))
                if not len(k): continue
                k = k[np.argsort(y[k])[:60]]; worst = max(worst, float(-y[k].min())); J = turn(k); G.append(J); H.append(-y[k] + FLOOR - J @ (wt - w))
            if first is None: first = worst; cost = np.r_[[d.cost for d in s.DL], 6. if knees else 200.]
            if worst < best[0] - 1e-3: best = (worst, w.copy())
            if worst < .06: break
            y = _qp(np.concatenate(G) / cost, np.concatenate(H), np.full(sum(len(q) for q in H), 2000.), 300); st = wt + y / cost - w; w = w + st * min(1., .2 / max(np.abs(st[:-1]).max(), 1e-9))
        return best[1], first, best[0]
def spread(V, ids, n):
    """n points of a set, evenly spread"""
    ids = np.asarray(ids)
    if len(ids) <= n: return ids
    X = V[ids]; k = [int(np.argmin(X[:, 2]))]; d = np.linalg.norm(X - X[k[0]], axis=1)
    while len(k) < n: j = int(np.argmax(d)); k.append(j); d = np.minimum(d, np.linalg.norm(X - X[j], axis=1))
    return ids[k]
# ------------------------------------------------------------------ all poses
def smooth(W, s, loop=True):
    """course of the corrections over the keys, periodic"""
    n = len(W); d = np.arange(n); d = np.minimum(d, n - d) if loop else d; k = np.exp(-.5 * (d / s) ** 2); k /= k.sum(); return np.stack([np.real(np.fft.ifft(np.fft.fft(W[:, i]) * np.fft.fft(k))) for i in range(W.shape[1])], 1)
def between(f, K, out, n, m=6):
    """on the way from one key to the next a shoe can dip a few millimetres into the floor although it stands on it at both keys: lift the hips there, in a smooth course over the keys.  Writes into out, returns the largest lift (m)"""
    Q = [f.rig.quats(dict(K[i]['rot'], **out[i].get('rot', {}))) for i in range(n)]; H = [np.array(out[i].get('hips', K[i]['hips']), float) for i in range(n)]; need = np.zeros(n)
    for i in range(n):
        a, b = Q[i], Q[(i + 1) % n]; c = (a * b).sum(1); b = b * np.where(c < 0, -1., 1.)[:, None]; w = np.arccos(np.clip(np.abs(c), 0, 1)); z = np.maximum(np.sin(w), 1e-9)
        for u in np.arange(m) / m:
            e0, e1 = np.where(w > 1e-4, np.sin((1 - u) * w) / z, 1 - u), np.where(w > 1e-4, np.sin(u * w) / z, u); R, P = f.rig.fk(ps.qn(a * e0[:, None] + b * e1[:, None]), H[i] * (1 - u) + H[(i + 1) % n] * u); M = f.M.copy(); M[:f.rig.n, :, :3] = R; M[:f.rig.n, :, 3] = P
            need[i] = max(need[i], *[-f.m.pose(l.p, M)[v][:, 1].min() for l, v, _ in f.low])
    if need.max() < 2e-4: return 0.
    L = np.maximum(need, np.roll(need, 1)); D = np.max([np.roll(L, k) for k in (-1, 0, 1)], 0); L = .25 * np.roll(D, 1) + .5 * D + .25 * np.roll(D, -1)
    for i in range(n):
        if L[i] > 2e-4: out[i]['hips'] = (H[i] + (0, L[i], 0)).round(5).tolist()
    return float(L.max())
def arms_of(f, clip, frames, say=True):
    """corrections for every key of a clip: [(rot, before, after)]"""
    K = clip['keys']; loop = len(K) > 1; n = len(K) - 1 if loop and K[-1]['t'] >= clip['dur'] - 1e-3 else len(K); W = []; before = []; after = []; left = []; Z = []; fb = []; fa = []
    for i in range(n): f.base(frames[i]); w, a, b = f.feet(K[i]['rot'], K[i]['hips']); Z.append(w); fb.append(a); fa.append(b)
    Z = np.array(Z)
    if loop and np.abs(Z).max() > 1e-4: T = smooth(Z, 1.6); Z = smooth(np.array([(f.base(frames[i]), f.feet(K[i]['rot'], K[i]['hips'], T[i])[0])[1] for i in range(n)]), .6)
    K0, K = K, [dict(k, rot=dict(k['rot'], **f.changed(k['rot'], f.DL, Z[i][:-1])), hips=(np.array(k['hips']) + (0, Z[i][-1], 0)).round(5).tolist() if abs(Z[i][-1]) > 2e-4 else k['hips']) for i, k in enumerate(K[:n])]
    some = list(range(0, n, 2 if n > 30 else 1)); rest = {}
    def draw(i):
        if i not in rest: rest[i] = f.drawn(K0[i]['rot'], K0[i]['hips'])
        return rest[i]
    for i in some:
        f.base(frames[i]); f.Q0 = f.rig.quats(K[i]['rot']); f.place(f.Q0, K[i]['hips']); before.append(f.depth(not loop)); w, r = f.solve(K[i]['rot'], K[i]['hips'], rest=draw(i)) if loop else f.still(K[i]['rot'], K[i]['hips'], K0[i]); W.append(w); left.append(r)
    W = np.array(W)
    if loop and np.abs(W).max() > 1e-3:
        T = smooth(np.stack([np.interp(np.arange(n), np.r_[some, some[0] + n], np.r_[W[:, k], W[0, k]]) for k in range(W.shape[1])], 1), 2.); more = np.zeros(n)          # the first pass took every other key; now all of them, close to the smoothed course, with more room where smoothing pushed something back in
        for q in range(3):
            N = []; lack = np.zeros(n)
            for i in range(n):
                if q and more[max(0, i - 3):i + 4].max() == 0: N.append(T[i]); continue
                f.base(frames[i]); N.append(f.solve(K[i]['rot'], K[i]['hips'], target=T[i], start=T[i], it=5, more=more[i], rest=draw(i))[0])
            T = smooth(np.array(N), 1.)
            for i in range(n): f.base(frames[i]); f.Q0 = f.rig.quats(K[i]['rot']); f.place(f.quats(T[i]), K[i]['hips']); lack[i] = max(d for p, (d, _) in f.depth(False).items() if p.startswith('arm'))
            if lack.max() < .25: break
            more += 1.3 * np.maximum(0, lack - .12)
        W = T
    elif loop: W = np.zeros((n, len(f.D)))
    out = []
    for i in range(n):
        f.base(frames[i]); f.Q0 = f.rig.quats(K[i]['rot']); Q = f.quats(W[i]); f.place(Q, K[i]['hips']); after.append(f.depth(not loop)); r = dict(f.changed(K[i]['rot'], f.D, W[i]), **{b: q for b, q in K[i]['rot'].items() if q is not K0[i]['rot'].get(b)}); e = dict(rot=r) if r else {}
        if K[i]['hips'] is not K0[i]['hips']: e['hips'] = K[i]['hips']
        out.append(e)
    up = between(f, K0, out, n) if loop else 0.
    if n < len(K0): out.append(out[0])
    if say:
        q = lambda L, a: max((d[p] for d in L for p in d if p.startswith(a)), default=(0., '')); b, a = q(before, 'arm'), q(after, 'arm'); sb, sa = q(before, 'sleeve'), q(after, 'sleeve'); m = np.degrees(np.abs(W)).max(0); j = int(np.argmax(m)); print(f"  {clip['id']:9s} hand/forearm in {b[0] * 10:5.1f} mm {b[1]:9s} -> {a[0] * 10:4.1f} {a[1]:9s} sleeve in vest {sb[0] * 10:5.1f} -> {sa[0] * 10:5.1f} mm   largest turn {m[j]:5.1f} deg {f.rig.names[f.D[j].bone]} {'xyz'[f.D[j].axis]}   in the floor {max(fb) * 10:4.1f} -> {max(fa) * 10:3.1f} mm" + (f", hips up {Z[:, -1].max() * 1000:.0f} mm" if Z[:, -1].max() > 2e-4 else '') + (f", between keys up {up * 1000:.1f} mm" if up else '') + (f", resting hand off by {f.gaps[0] * 10:.1f} -> {f.gaps[1] * 10:.1f} mm" if not loop and f.gaps else ''), flush=True)
    return out
def main(wears, ids=None, dry=False, again=False):
    t0 = time.time(); model = vrm.Model(); src = json.load(open(BASE)); new = {}; C = [p for p in src['poses'] if p['id'] != 'idle' and (ids is None or p['id'] in ids)]; pl = [(p['id'], [0.] if not p['dur'] else [round(k['t'], 5) for k in p['keys'] if k['t'] < p['dur'] - 1e-3], 1.5 if not p['dur'] else p['dur'] * np.ceil(1.5 / p['dur'])) for p in C]; F = vrm.dump(model, wears, pl, raw=not again); print('page', round(time.time() - t0), 's')
    for w in wears:
        f = Fit(model, w, True); M = [m for _, m in F[w]]; o = 0; print(w)
        for p, (_, at, _) in zip(C, pl):
            R = arms_of(f, p, M[o:o + len(at)]); o += len(at); new.setdefault(p['id'], {})[w] = R if any(R) else []
    if dry: return
    old = {p['id']: p.get('wear', {}) for p in json.load(open(OUT))['poses']} if os.path.exists(OUT) else {}          # another run may have written the rest in the meantime
    for p in src['poses']:
        q = {w: v for w, v in {**old.get(p['id'], {}), **new.get(p['id'], {})}.items() if v}
        if q: p['wear'] = q
    open(OUT + '.new', 'w').write(json.dumps(src, separators=(',', ':'), ensure_ascii=False)); os.replace(OUT + '.new', OUT); print(OUT, round(os.path.getsize(OUT) / 1e3), 'KB,', round(time.time() - t0), 's')
if __name__ == '__main__':
    a = sys.argv[1:]; opt = lambda k, d=None: a[a.index(k) + 1] if k in a else d; ids = opt('--poses'); main(tuple(w for w in ('uniform', 'inner') if a and a[0] == w) or ('uniform', 'inner'), ids.split(',') if ids else None, '--dry' in a, '--again' in a)
