"""Pleated skirt with its bones and colliders, safety shorts, crew socks and penny loafers.  Modelling pose, cm; everything lies on body.sdf() and carries its own weights.  Left side built and mirrored where symmetric."""
import paths
import numpy as np
from scipy.interpolate import RectBivariateSpline
from lib.core import *
import skel as sk, body as bd
from cloth import Part, loft, join

# ------------------------------------------------------------------ skirt: 16 one-way knife pleats
NP, YS, DEEP = 16, .9, 1.3                                            # pleats; middle of the section; depth of a pleat at the hem
_sz = [55.8, 59.1, 63.7, 68.4, 73., 77., 80., 83.7, 86.4]              # outer face; at the waistband .65 cm above the skin and under the hem of the vest
SW = pch(_sz, [17.6, 17.25, 16.8, 16.3, 15.65, 15.05, 14.5, 13.62, 13.12]); SF = pch(_sz, [-12.4, -12.05, -11.5, -10.9, -10.2, -9.55, -9.1, -8.42, -8.22]); SB = pch(_sz, [13.5, 13.2, 12.75, 12.25, 11.65, 11.05, 10.55, 9.86, 9.66])
SE = pch([58., 70., 77., 80., 83.4], [2.35, 2.5, 2.6, 2.55, 2.35])          # how square the section is: the hips need room at the corners
SROW = np.array([86.4, 85.0, 83.8, 82.6, 81.4, 80.2, 79.0, 77.6, 76.0, 74.2, 72.0, 69.4, 66.2, 63.0, 60.2, 58.0, 56.7])          # close together where the cloth bends at the hip
def _env(z, n=1440):
    """closed envelope curve at height z, uniform arc length, starting at the front centre and running to the character's left (+x)."""
    a = np.linspace(0, 2 * np.pi, n + 1); s, c = np.sin(a), np.cos(a); e = 2 / SE(z); W, f, b = SW(z), SF(z), SB(z); q = np.abs(c) ** e
    P = np.c_[W * np.sign(s) * np.abs(s) ** e, np.where(c >= 0, YS + (f - YS) * q, YS + (b - YS) * q)]; L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; return P, L
def _off(z, s, o):
    P, L = _env(z); s = np.mod(s, L[-1]); X = np.stack([np.interp(s, L, P[:, k]) for k in (0, 1)], -1); e = .4; T = np.stack([np.interp(np.mod(s + e, L[-1]), L, P[:, k]) - np.interp(np.mod(s - e, L[-1]), L, P[:, k]) for k in (0, 1)], -1); T = normalize(T); return X + np.stack([T[..., 1], -T[..., 0]], -1) * o[..., None], L[-1]
def skirt(seed=3):
    rng = np.random.RandomState(seed); nc = 7; zt, zb = SROW[0], SROW[-1]; G = np.zeros((len(SROW), NP * nc, 3)); U = np.zeros((len(SROW), NP, nc + 1)); sway = rng.uniform(-.8, .8, NP); puff = rng.uniform(-.45, .75, NP); dep = rng.uniform(.75, 1.30, NP); drop = rng.uniform(.55, 1.05, NP); wv = rng.uniform(0, 6.28, NP); lean = rng.uniform(-.35, .35, NP); phase = -5.6 / 360
    for j, z in enumerate(SROW):
        t = (zt - z) / (zt - zb); L = _env(z)[1][-1]; w = L / NP; k = np.arange(NP); shift = sway * t ** 1.5 + .28 * np.sin(t * 5.2 + wv) * t; E = (phase + k / NP) * L + shift; E0 = np.roll(E, 1); E0[0] -= L; E1 = E; u = 1.75 + .45 * t * smooth01(-z, -80., -66.); d = (.17 + DEEP * t ** 1.15) * (1 + (dep - 1) * smooth01(t, .05, .35)); po = puff * t ** 1.4 + .55 * np.sin(k * 2 * np.pi / NP * 3 + 1.) * t ** 1.8; po0 = np.roll(po, 1)
        # one pleat: hidden start under the previous edge -> face -> sharp edge -> fold back under
        s = np.stack([E0 - u, E0 + .10 * w, E0 + .40 * w, E0 + .74 * w, E1 - .22, E1, E1 - .16], 1); o = np.stack([po0 * .4 + po * .6 - d, po - .74 * d, po - .36 * d, po - .08 * d + .05 * t, po + .02, po - .05, po - .17 - .05 * t], 1)
        o[:, 2] += .10 * lean * t; X, _ = _off(z, s, o); G[j, :, :2] = X.reshape(-1, 2); sl = np.array([-.06, -.04, .02, .10, .20, .24, .22])[None] * drop[:, None] * t ** 6; G[j, :, 2] = (z - sl).ravel()
        Xc = np.concatenate([X, np.roll(X, -1, 0)[:, :1]], 1); U[j, :, 1:] = np.cumsum(np.linalg.norm(np.diff(Xc, axis=1), axis=2), 1); U[j] = U[j] - U[j][:, 1:2]           # u = 0 where the visible face starts
    return G, U
DIAG = lambda k: 1 <= k <= NP // 2                                     # pleats of the left half: their squares are cut along the other diagonal.  The side towards the raised thigh is drawn up, and the wrong cut would leave a row of teeth there
def skirt_parts():
    G, U = skirt(); nr, n = G.shape[:2]; nc = 7; V = G.reshape(-1, 3); F, UV = [], []; vv = np.r_[0, np.cumsum(np.linalg.norm(np.diff(G, axis=0), axis=2).mean(1))]; vv = vv - vv[-1]
    for j in range(nr - 1):
        for i in range(n):
            a, b = j * n + i, j * n + (i + 1) % n; k, c = divmod(i, nc); q = [(a, (U[j, k, c] + (k % 4) * 12., -vv[j])), (b, (U[j, k, c + 1] + (k % 4) * 12., -vv[j])), (b + n, (U[j + 1, k, c + 1] + (k % 4) * 12., -vv[j + 1])), (a + n, (U[j + 1, k, c] + (k % 4) * 12., -vv[j + 1]))]; q = q[1:] + q[:1] if DIAG(k) else q; F.append(tuple(v for v, _ in q)); UV.append([w for _, w in q])
    p = Part('skirt', V, F, UV, mat='skirt'); T = np.array(p.F); m = T[(5 * n + 3)]; q = np.cross(V[m[1]] - V[m[0]], V[m[2]] - V[m[0]]) @ (V[m[0]] - np.array([0, YS, V[m[0]][2]]))
    if q < 0: p.flipped()
    N = vnormals(V, p.F); Vi = V - N * (.09); Vi[-n:] = V[-n:] - N[-n:] * .09 + (0, 0, .02); ok = [i for i in range(len(p.F)) if i % n % nc < 5 or i // n == nr - 2]; use = np.unique([p.F[i] for i in ok]); to = np.zeros(len(V), int); to[use] = np.arange(len(use)); inn = Part('skirt_in', Vi[use], [tuple(int(to[p.F[i][q]]) for q in (0, 3, 2, 1)) for i in ok], [np.asarray(p.UV[i])[[0, 3, 2, 1]] for i in ok], mat='skirt_in');          # none on the part of a fold that lies between two layers: nobody sees it there, and it would come out along the edge of the pleat.          # same diagonal as the cloth, or the bent quads cut through it
    hem = loft('hem', np.stack([V[-n:], Vi[-n:]]), closed=True, mat='skirt_in', outward=lambda m_: (m_[0], m_[1], m_[2] + 5)); hem.UV = [np.array([(1., .10), (1.4, .10), (1.4, .16), (1., .16)]) for _ in hem.F]; top = Vi[:n]; k = np.arange(n); lid = Part('lid', np.r_[top, [[0, 1.4, top[0, 2]]]], [(int(i), int((i + 1) % n), n) for i in k], [np.array([(1., .10), (1.4, .10), (1.2, .16)]) for _ in k], mat='skirt_in')        # closes the waist, so nobody looks up into the vest
    if sum(np.cross(top[(i + 1) % n] - top[i], lid.V[n] - top[i])[2] for i in k) > 0: lid.flipped()
    from scipy.spatial import cKDTree; th = pleat_angle(G); W, X = skirt_w(V, th); j = join('skirt_in', [inn, hem, lid], mat='skirt_in'); i = cKDTree(np.r_[Vi, V]).query(j.V[:, :3])[1] % len(V); W2, X2 = W[i].copy(), {b: x[i].copy() for b, x in X.items()}; c = np.argmin(np.abs(j.V - lid.V[n]).sum(1)); W2[c] = 0; W2[c, bd.base()['names'].index('Hips')] = 1.
    for x in X2.values(): x[c] = 0
    p.k.update(W=W, WX=X); j.k.update(W=W2, WX=X2); return [p, j]
def pleat_angle(G):
    """angle at which every vertex of the skirt asks the chains for its weights, (rows * columns,)"""
    return np.unwrap(np.arctan2(G[..., 0], -(G[..., 1] - YS)), axis=1).reshape(-1)
# ---- bones of the skirt: 16 chains of three, each on a helper that takes over part of the turn of the thigh (front: all of it, so the skirt lies on the lap; back: a little)
JZ = (79.6, 72.2, 64.6, 56.6)
TH = [0, 10, 22, 38, 58, 80, 104, 130, 156, 180]                       # polar angles of the chains, front centre -> left side -> back centre (mirrored on the right): close together in front, where the cloth has to climb over a raised thigh
CON = [(.48, .48), (.62, .30), (.88, .06), (.94, 0), (.94, 0), (.88, 0), (.70, 0), (.50, 0), (.32, 0), (.15, .15)]      # their share of the turn of the left and right thigh
SOFT = [1., .6, .1, 0, 0, 0, 0, 0, 0, 0]                              # 1: hangs down like a curtain from where its root is carried, 0: keeps the direction of its helper
SOFTR = (.010, .012, .012)                                             # radius of a chain that is all curtain
EDGE = {1: .002, 2: .004, 3: .002}                                     # more room (m) for the chains that run along the inner edge of a raised thigh, where the cloth bends over it
NC = 2 * (len(TH) - 1)
NMID = 2                                                               # chains from the middle outwards on each side with a helper of their own at half the turn (SkirtMid_kk)
LAP = (0., 0.)                                                         # the front chains turn about a point a little in front of and below the hip joint: the cloth, which stands off the thigh when the leg is down, settles on it when the leg comes up
def spr(k, i):
    """spring of segment i of chain k"""
    q = SOFT[min(k, NC - k)]; return dict(stiffness=round((3.0, 2.6, 2.2)[i] * (1 - q) + .6 * q, 3), drag=.45, gravity=round(.25 * (1 - q) + 1.6 * q, 3), radius=round((.014, .0175, .021)[i] * (1 - q) + SOFTR[i] * q + EDGE.get(min(k, NC - k), 0.), 4))
def _th(): a = np.radians(TH); return np.r_[a, 2 * np.pi - a[-2:0:-1]]
def _at(th, z):
    """point of the envelope at the polar angle th (0 = front, + = left)"""
    P, _ = _env(z); a = np.unwrap(np.arctan2(P[:-1, 0], -(P[:-1, 1] - YS))); return np.array([*(np.interp(th % (2 * np.pi), np.r_[a, a[0] + 2 * np.pi], np.r_[P[:-1, k], P[:1, k]]) for k in (0, 1)), z])
def bones():
    """extra bones, parents first; A pose, cm"""
    B = []
    for k in range(NC):
        wl, wr = CON[k] if k <= NC // 2 else CON[NC - k][::-1]; p = 'Hips'; n = f'SkirtSwing_{k:02d}'
        for s, w in (('L', wl), ('R', wr)):
            if w: h = sk.HIP * (1 if s == 'L' else -1, 1, 1) + np.array([0, *LAP]) * [1, 1, 1, 1, 1, .5, 0, 0, 0, 0][min(k, NC - k)]; nm = n if p == 'Hips' else n + '_R'; B.append(dict(name=nm, parent=p, head=h.tolist(), tail=(h - (0, 0, 5.)).tolist(), con=dict(type='rotation', source=f'UpperLeg_{s}', weight=w))); p = nm
        if min(k, NC - k) < NMID:          # half way between the waist and the chain, for the rows at the crease of the hip
            q = 'Hips'
            for s, w in (('L', wl), ('R', wr)): h = sk.HIP * (1 if s == 'L' else -1, 1, 1); nm = f'SkirtMid_{k:02d}' + ('' if q == 'Hips' else '_R'); B.append(dict(name=nm, parent=q, head=h.tolist(), tail=(h - (0, 0, 5.)).tolist(), con=dict(type='rotation', source=f'UpperLeg_{s}', weight=w / 2))); q = nm
        J = [_at(_th()[k], z) for z in JZ]
        for i in range(3): nm = f'Skirt_{k:02d}_{i + 1}'; B.append(dict(name=nm, parent=p, head=J[i].tolist(), tail=J[i + 1].tolist(), spring=spr(k, i))); p = nm
    return B
def colliders():
    """(group, bone, offset, tail, radius); bone None = the root on the floor"""
    C = []
    for s, m in (('L', 1), ('R', -1)):
        for b, o, t, r in (('UpperLeg', (6.9, .1, 77), (6.3, .3, 65), 6.0), ('UpperLeg', (6.9, .8, 77), (6.3, 1.4, 65), 6.0), ('UpperLeg', (6.3, .2, 65), (5.25, 1.3, 51), 4.9), ('UpperLeg', (6.3, 1.7, 65), (5.25, 2.5, 51), 4.9), ('UpperLeg', (1.3, .6, 77), (1.5, 1.9, 52), 3.3), ('LowerLeg', (5.3, 2.4, 47), (5.3, 5.2, 30), 4.3), ('LowerLeg', (5.3, 5.2, 30), (4.7, 4.9, 11), 3.2), ('Foot', (4.9, 3.5, 5.5), (5.3, -5., 4.), 3.4)): C.append(('legs', f'{b}_{s}', tuple(np.array(o) * (m, 1, 1)), tuple(np.array(t) * (m, 1, 1)), r))
    return C + [('legs', None, (0, 0, -5000.), None, 5000.)]
_K = {}
def _field():
    """how much of the turn of the left thigh the skin under the skirt takes part in, over (angle, height)"""
    if 'f' not in _K:
        from scipy.ndimage import gaussian_filter
        def go():
            B = bd.base(); n = B['names']; ok = np.array([B['aw'][list(f)].max() < .2 for f in B['F']]); lv = np.zeros(len(n))
            for b, v in (('HipSwing1_L', .35), ('HipSwing2_L', .7), ('UpperLeg_L', 1.), ('KneeBend1_L', 1.), ('KneeBend2_L', 1.), ('LowerLeg_L', 1.)): lv[n.index(b)] = v
            zz = np.arange(73., 88.5, .75); th = np.linspace(0, 2 * np.pi, 97)[:-1]; P = np.array([_at(t, z) for z in zz for t in th]); W = bd.on_skin(P, ok, 'noarm')[0]; return zz, (W @ lv).reshape(len(zz), -1)
        import inspect; zz, f = cached('skirt_field', go, (inspect.getsource(go), [float(q(80.)) for q in (SW, SF, SB)], round(float(bd.base()['W'].sum()), 3), round(float(bd.base()['V'].sum()), 2))); f = gaussian_filter(f, (1.1, 1.6), mode=('nearest', 'wrap')); th = np.linspace(0, 2 * np.pi, 97)
        _K['f'] = RectBivariateSpline(zz, th, np.c_[f, f[:, :1]], kx=1, ky=1)
    return _K['f']
def hats(x, nodes):
    """partition of unity: linear hats on ascending nodes, clamped outside -> (n, len(nodes))"""
    nodes = np.asarray(nodes, float); W = np.zeros((len(x), len(nodes))); j = np.clip(np.searchsorted(nodes, x) - 1, 0, len(nodes) - 2); t = np.clip((x - nodes[j]) / (nodes[j + 1] - nodes[j]), 0, 1); i = np.arange(len(x)); W[i, j] = 1 - t; W[i, j + 1] += t; return W
def four(W):
    """at most four influences, without a jump where the weakest one changes"""
    if W.shape[1] <= 4: return W
    q = -np.sort(-W, axis=1)[:, 4:5]; W = np.maximum(W - q, 0); return W / W.sum(1, keepdims=True)
RAMP, ZC = (.055, 74.6), (81.5, 76.)                                           # steepest rise of that share per cm; the swinging starts between these heights
ZW = (81.8, 76.2)                                                      # above: the cloth goes with the skin; below: with the chains
def share(z, th):
    """how much of the turn of the thighs (left + right) the cloth takes over at the height z: near the waist what the skin under it does, further down what the chains do, and between them never faster than RAMP[0] per cm from the height RAMP[1] upwards, or the cloth would fold over itself at the crease of the hip"""
    if 'S' not in _K:
        f = _field(); zz = np.arange(73., 88.5, .5); t = np.linspace(0, 2 * np.pi, 145)[:-1]; c = _con(t).sum(1); g = lambda a: np.clip(f(np.clip(zz, 73., 88.), np.mod(a, 2 * np.pi) if a is t else np.sort(np.mod(a, 2 * np.pi)), grid=True), 0, 1); S = g(t); R = np.roll(S[:, ::-1], 1, 1); S = np.minimum(S + R, 1); b = smooth01(zz, ZW[1], ZW[0])[:, None]; lap = _lap(t); S = np.maximum(S * b + c * (1 - b), 0) * (1 - lap) + np.maximum(np.minimum(S, c), c - RAMP[0] * np.maximum(zz - RAMP[1], 0)[:, None]) * lap
        for i in range(1, len(zz)): S[i] = np.maximum(S[i], S[i - 1] - RAMP[0] * (zz[i] - zz[i - 1]) - (1 - lap))
        from scipy.ndimage import gaussian_filter; S = gaussian_filter(S, (1.2, 1.2), mode=('nearest', 'wrap')); _K['S'] = RectBivariateSpline(zz, np.r_[t, 2 * np.pi], np.c_[S, S[:, :1]], kx=1, ky=1)
    return _K['S'](np.clip(z, 73., 88.), np.mod(th, 2 * np.pi), grid=False)
def _lap(th): return 1 - smooth01(np.abs(np.angle(np.exp(1j * th))), 1.2, 1.9)          # 1 in front and at the sides, 0 at the back
def _con(th):
    """shares of the left and the right thigh in the turn of the chains, between them linear in the angle -> (n, 2)"""
    c = np.array([CON[k] if k <= NC // 2 else CON[NC - k][::-1] for k in range(NC)] + [CON[0]]); return np.stack([np.interp(np.mod(th, 2 * np.pi), np.r_[_th(), 2 * np.pi], c[:, i]) for i in (0, 1)], -1)
def skirt_w(P, th):
    """weights as functions of angle and height only, so the face of a pleat, its fold and the lining stay together"""
    names = bd.base()['names']; ex = [b['name'] for b in bones()]; nb = len(names); z = P[:, 2]; th = np.mod(th, 2 * np.pi); n = np.arange(len(P)); A = np.zeros((len(P), nb + len(ex))); at = lambda q: nb + ex.index(q); hip = names.index('Hips')
    S = share(z, th); C = _con(th).sum(1); mid = [(a + c) / 2 for a, c in zip(JZ, JZ[1:])]; H = hats(-z, [-m for m in mid]); u = np.interp(th, np.r_[_th(), 2 * np.pi], np.arange(NC + 1)); k0 = np.minimum(np.floor(u).astype(int), NC - 1); t = u - k0; ch = 1 - smooth01(z, ZC[1], ZC[0])          # ch: how much hangs on the swinging chains
    for kk, ww in ((k0 % NC, 1 - t), ((k0 + 1) % NC, t)):
        for k in np.unique(kk):
            m = kk == k; w = ww[m]; q = min(k, NC - k)
            if q < NMID: L = hats(S[m] / C[m], [0, .5, 1.]); A[m, hip] += w * L[:, 0]; A[m, at(f'SkirtMid_{k:02d}_R')] += w * L[:, 1]; c = w * L[:, 2]
            else:
                s_ = 'L' if k < NC // 2 else 'R'; L = hats(S[m], [0, .35, .7, 1.]); b = w * (1 - ch[m]); A[m, hip] += b * L[:, 0]; c = w * ch[m]
                for bn, h in zip(('HipSwing1', 'HipSwing2', 'UpperLeg'), L.T[1:]): A[m, names.index(f'{bn}_{s_}')] += b * h if k != NC // 2 else 0
                if k == NC // 2:          # the middle of the back: both sides alike
                    for s_ in 'LR':
                        for bn, h in zip(('HipSwing1', 'HipSwing2', 'UpperLeg'), L.T[1:]): A[m, names.index(f'{bn}_{s_}')] += b * h / 2
            for i in range(3): A[m, at(f'Skirt_{k:02d}_{i + 1}')] += c * H[m, i]
    A = four(A); return A[:, :nb], {b: A[:, nb + i] for i, b in enumerate(ex) if A[:, nb + i].any()}
def vest_hem(V, W):
    """weights W of the vest and its rib, changed so that the front hem rides on the lap: the part of the weight that lies on pelvis and thighs is dealt out anew, the share of the spine stays.
    f(angle, z) = share of the turn of the thigh; it is made of the two neighbouring steps of Hips 0 - HipSwing1 .35 - HipSwing2 .7 - UpperLeg 1.  In the middle both thighs count half, from 32 degrees outwards only the near one"""
    n = bd.base()['names']; w = np.degrees(np.arctan2(V[:, 0], 1.2 - V[:, 1])); a = np.abs(w); z = V[:, 2]; pel = [n.index('Hips')] + [n.index(f'{b}_{s}') for b in ('HipSwing1', 'HipSwing2', 'UpperLeg') for s in 'LR']
    f = np.interp(a, [0, 12, 25, 40, 55, 70, 85, 100], [.48, .48, .52, .62, .62, .58, .48, .42]) * np.interp(z, [84, 86, 88, 90, 92, 94, 96.5], [1, .8, .58, .38, .2, .08, 0]); H = hats(f, [0, .35, .7, 1.]); q = .5 + .5 * np.sign(w) * smooth01(a, 0, 32); T = np.zeros_like(W)
    for s, u in (('L', q), ('R', 1 - q)):
        for b, h in zip(('Hips', f'HipSwing1_{s}', f'HipSwing2_{s}', f'UpperLeg_{s}'), H.T): T[:, n.index(b)] += u * h
    k = ((1 - smooth01(a, 70, 105)) * (1 - smooth01(z, 94, 97.5)))[:, None]; o = W.copy(); o[:, pel] = 0; return W * (1 - k) + (o + T * W[:, pel].sum(1, keepdims=True)) * k
# ------------------------------------------------------------------ shorts: the plain black ones under the skirt, the white ones that go with the sleeveless top
HEM_Z, HEM_B = 63.5, 65.55                                             # lower edges
def clip_z(V, F, z0, up=True, A=None):
    """cut a polygon mesh along the plane z = z0 and keep the upper (or lower) side; the cut edge lies exactly in the plane.  A: one more array per vertex that is carried along"""
    s = 1. if up else -1.; d = (V[:, 2] - z0) * s; X, Y, new = list(V), None if A is None else list(A), {}; G = []
    def cut(a, b):
        k = (min(a, b), max(a, b))
        if k not in new:
            t = d[k[0]] / (d[k[0]] - d[k[1]]); new[k] = len(X); X.append(V[k[0]] * (1 - t) + V[k[1]] * t)
            if A is not None: Y.append(A[k[0]] * (1 - t) + A[k[1]] * t)
        return new[k]
    for f in F:
        g = []
        for a, b in zip(f, f[1:] + f[:1]):
            if d[a] >= 0: g.append(a)
            if (d[a] >= 0) != (d[b] >= 0): g.append(cut(a, b))
        g = list(dict.fromkeys(g))
        if len(g) >= 3: G.append(tuple(g))
    X = np.array(X); ids = np.unique(np.concatenate([np.array(g) for g in G])); m = -np.ones(len(X), int); m[ids] = np.arange(len(ids)); o = X[ids], [tuple(int(m[v]) for v in g) for g in G]; return o if A is None else (*o, np.array(Y)[ids])
def hips(off, z0, z1, it=70):
    """cloth stretched over hips and thighs, left half: the faces of the skin, pulled tight like a rubber sheet that keeps `off(z)` cm away from it, so hollows and the space between the legs are bridged smoothly.  returns V, F, W, mask of the centre line"""
    B = bd.base(); z = B['V'][:, 2]; keep = (z > z0 - 2.) & (z < z1 + 2.) & (B['aw'] < .2); ids, F = bd.sub(B['V'], [f for f, l in zip(B['F'], B['left']) if l], keep); X = B['V'][ids].copy(); W = B['W'][ids]; mid = np.abs(X[:, 0]) < 1e-4; A = bd.nbr_mat(F, len(X)); s = bd.sdf(); e = np.zeros(len(X), bool); e[bd.border(F)] = True; e &= ~mid; o = off(X[:, 2]); X = X + B['N'][ids] * o[:, None]; X[mid, 0] = 0
    for k in range(it):
        D = (A @ X - X) * .5; D[mid, 0] = 0; D[e] = 0; X = X + D; X = X + s.grad(X, .5) * np.maximum(off(X[:, 2]) - s(X), 0)[:, None]; X[mid, 0] = 0
    return X, F, W, mid
def tube_c(z): return np.stack([np.interp(z, [56, 64, 72, 80], [5.4, 6.2, 6.85, 7.2]), np.interp(z, [56, 64, 72, 80], [1.5, .85, .3, .2])], -1)          # axis of the thigh
def shorts(name='shorts', hem=HEM_Z, loose=False):
    """plain shorts, closed all round: they reach the waistband, sit on the thighs and turn in at the hem, so from below there is only cloth.  loose: wide cut, the legs are straight round tubes"""
    off = (lambda z: .16 + .16 * (1 - smooth01(z, 74., 82.))) if not loose else (lambda z: .30 + 0 * z); V, F, W, mid = hips(off, hem - 1., 86.); s = bd.sdf()
    if loose: V = loosen(V, F, mid, hem)
    V, F, W = clip_z(V, F, 86. if not loose else 85.6, False, W); V, F, W = clip_z(V, F, hem + .5, True, W); mid = np.abs(V[:, 0]) < 1e-4; V[~mid, 0] = np.maximum(V[~mid, 0], .04)
    c = tube_c(hem); uvs = lambda V, F: [(lambda q, t: np.c_[(t - 2 * np.pi * np.round(t.mean() / 2 / np.pi)) * 6.5, q[:, 2]])(q, np.unwrap(np.arctan2(q[:, 0] - c[0], -(q[:, 1] - c[1])))) for q in (V[list(f)] for f in F)]
    p = Part(name, V, F, uvs(V, F), mat='shorts'); rim = [l for l in bd.loops(F) if np.abs(V[l, 2] - hem - .5).max() < 1e-6]; assert len(rim) == 1, 'one leg opening expected'
    q = V[rim[0]]; d = q[:, :2] - c; r = np.hypot(d[:, 0], d[:, 1])[:, None]; u = d / r; P = np.c_[q[:, :2], np.full(len(q), hem)]; sk_ = s(P)[:, None]          # the edge: a rounded lip, then back towards the thigh
    ring = lambda dr, z: np.c_[q[:, :2] + u * dr, np.full(len(q), z)]
    H = [q, ring(.015, hem + .14), ring(-.05, hem + .02), ring(-.16, hem), ring(-.24, hem + .10), ring(-.26, hem + .5)] + ([ring(-np.maximum(sk_ * .6, .3), hem + .8), ring(-sk_ - .35, hem + 1.05)] if loose else [ring(-sk_ - .30, hem + .7)])
    h = loft('hem', H, closed=True, mat='shorts'); nn = np.cross(h.V[h.F[2 * len(q)][1]] - h.V[h.F[2 * len(q)][0]], h.V[h.F[2 * len(q)][2]] - h.V[h.F[2 * len(q)][0]])
    if nn[2] > 0: h.flipped()
    h.UV = uvs(h.V, h.F); g = np.concatenate([[0], np.cumsum([np.linalg.norm(b_ - a_, axis=1).mean() for a_, b_ in zip(H, H[1:])])]); h.UV = [np.c_[t[:, 0], hem + .5 - g[np.array(f) // len(q)]] for t, f in zip(h.UV, h.F)]          # its own strip under the leg
    n = len(p.V); V2 = np.r_[p.V, h.V]; W2 = np.r_[W, np.tile(W[rim[0]], (len(H), 1))]; j = join(name, [p, h], mat='shorts'); from scipy.spatial import cKDTree; W = W2[cKDTree(V2).query(j.V)[1]]; m = j.mirrored(); jj = join(name, [j, m], mat='shorts'); Wm = np.r_[W, bd_mir(W)]; i = cKDTree(np.r_[j.V, m.V]).query(jj.V, k=2); W = np.where((i[0][:, 1] < 1e-4)[:, None], (Wm[i[1][:, 0]] + Wm[i[1][:, 1]]) / 2, Wm[i[1][:, 0]]); jj.k['W'] = four(W); return jj
def bd_mir(W):
    """weights of the mirrored point"""
    n = bd.base()['names']; o = [n.index(b[:-1] + 'LR'[b.endswith('L')]) if b.endswith(('_L', '_R')) else i for i, b in enumerate(n)]; return W[:, o]
def loosen(V, F, mid, hem):
    """wide cut: front and back fall straight from their highest points to the hem, below the seat each leg is a round tube with room around the thigh"""
    s = bd.sdf(); A = bd.nbr_mat(F, len(V)); y0 = lambda z: np.interp(z, [hem, 82.], [-6.75, -7.35]); y1 = lambda z: np.interp(z, [hem, 74., 83.], [7.75, 8.75, 9.35])
    def tube(V, full=1.):
        z = V[:, 2]; c = np.array([6.62, .6]); d = V[:, :2] - c; r = np.maximum(np.hypot(d[:, 0], d[:, 1]), 1e-6); a = np.arctan2(d[:, 0], -d[:, 1]); ax = np.where(d[:, 0] > 0, 6.35, 6.22); by = np.where(d[:, 1] < 0, c[1] - y0(z), y1(z) - c[1]); T = ((np.abs(d[:, 0]) / r / ax) ** 2.25 + (np.abs(d[:, 1]) / r / by) ** 2.25) ** (-1 / 2.25)
        q = smooth01(d[:, 0], -3.6, .5); k = ((1 - smooth01(z, 71.5, 79.5)) * q + (1 - smooth01(z, 69., 76.5)) * (1 - q)) * full; fold = .10 * np.sin(5 * a + .7) + .08 * np.sin(8 * a + 2. + .05 * z); T = T + fold * (1 - smooth01(z, 66., 77.)); V = V.copy(); V[:, :2] = c + d * (1 + (T / r - 1) * k)[:, None]; V[mid, 0] = 0; return V
    for l in [0, .5, .5, .5, .5, .5, .5, 0, .5, .5, .5, 0, .5, -.52, .5, -.52]:
        if l == 0: V = tube(V); continue
        D = (A @ V - V) * l; D[mid, 0] = 0; V = V + D
        V = V + s.grad(V, .5) * np.maximum(.30 - s(V), 0)[:, None]; V[mid, 0] = 0
    for _ in range(2):
        V = hang(V, F, hem)
        for l in (.5, .5, .5): D = (A @ V - V) * l; D[mid, 0] = 0; V = V + D
        V = V + s.grad(V, .5) * np.maximum(.30 - s(V), 0)[:, None]; V[mid, 0] = 0
    return V
def hang(V, F, hem):
    """cloth falls from the seat to the hem without a hollow: over each x the back gets its hull over the height"""
    from scipy.interpolate import griddata, RegularGridInterpolator; from scipy.ndimage import gaussian_filter
    N = vnormals(V, F); b = N[:, 1] > .12; X, Z = np.linspace(1.6, 11.6, 21), np.linspace(hem, 85.5, 41); G = griddata(V[b][:, [0, 2]], V[b][:, 1], tuple(np.meshgrid(X, Z, indexing='ij'))); H = np.zeros_like(G)
    for i, y in enumerate(G):
        k = np.nonzero(np.isfinite(y))[0]; h = []
        for j in k:
            while len(h) > 1 and (y[h[-1]] - y[h[-2]]) * (Z[j] - Z[h[-1]]) <= (y[j] - y[h[-1]]) * (Z[h[-1]] - Z[h[-2]]): h.pop()
            h.append(j)
        if len(h) > 1: H[i, k] = np.interp(Z[k], Z[h], y[h]) - y[k]
    H = gaussian_filter(np.maximum(H, 0), (1.2, 1.2), mode='nearest'); f = RegularGridInterpolator((X, Z), H, bounds_error=False, fill_value=0.); V = V.copy(); V[b, 1] += f(V[b][:, [0, 2]]) * smooth01(V[b, 0], 2.0, 4.6) * smooth01(N[b, 1], .12, .45); return V
# ------------------------------------------------------------------ socks: short, white, a little crumpled; they lie on the finished ankle
ZSOCK = 15.6
_FT = {}
def ankle():
    """tables over the height: medial / lateral / front / back of the left ankle (body)"""
    if 'k' not in _FT:
        B = bd.base(); V = np.asarray(B['V']); T = np.array([(f[0], f[j], f[j + 1]) for i, f in enumerate(B['F']) if B['left'][i] and V[list(f), 2].max() < 24 for j in range(1, len(f) - 1)]); zs = np.arange(4.5, 17.1, .5); K = []
        for z in zs:
            P = []
            for a, b in ((0, 1), (1, 2), (2, 0)): p, q = V[T[:, a]], V[T[:, b]]; m = (p[:, 2] - z) * (q[:, 2] - z) < 0; t = ((z - p[m, 2]) / (q[m, 2] - p[m, 2]))[:, None]; P.append(p[m] + (q[m] - p[m]) * t)
            P = np.concatenate(P); K.append((P[:, 0].min(), P[:, 0].max(), P[:, 1].min(), P[:, 1].max()))
        _FT['k'] = [pch(zs, c) for c in np.array(K).T]
    return _FT['k']
def sock_box(z): x0, x1, y0, y1 = [f(np.clip(z, 4.5, 17.)) for f in ankle()]; return (x0 + x1) / 2, (x1 - x0) / 2, (y0 + y1) / 2, (y1 - y0) / 2          # middle and half width in x and y
def cast(o, d, off, L=9., n=181):
    """from inside the body along d: the point where the distance to the skin reaches `off`"""
    t = np.linspace(0, L, n); P = o[:, None] + d[:, None] * t[None, :, None]; q = bd.sdf()(P.reshape(-1, 3)).reshape(len(o), n) - np.broadcast_to(off, (len(o),))[:, None]; k = np.maximum(np.where((q > 0).any(1), (q > 0).argmax(1), n - 1), 1); i = np.arange(len(o)); a, b = q[i, k - 1], q[i, k]; return o + d * (t[k - 1] + np.clip(a / np.where(np.abs(a - b) > 1e-9, a - b, 1.), 0, 1) * t[1])[:, None]
def around(z, a, off):
    """points around the ankle at the heights z in the directions a (0 = front, + = lateral), `off` above the skin"""
    z = np.broadcast_to(np.asarray(z, float), a.shape); cx, hx, cy, hy = sock_box(z); return cast(np.c_[cx, cy, z], normalize(np.c_[hx * np.sin(a), -hy * np.cos(a), 0 * a]), off)
def sock_wrinkles(seed=11):
    """each wrinkle: height, tilt, direction, amplitude, thickness, half span; none runs all the way round"""
    r = np.random.RandomState(seed); return [(z0 + r.uniform(-.14, .14), r.uniform(-.30, .30), a0 + r.uniform(-.5, .5), r.uniform(.11, .24), r.uniform(.21, .33), r.uniform(1.0, 2.1)) for z0, a0 in zip((9.35, 9.95, 10.45, 11.0, 11.45, 12.0, 12.5, 12.95, 13.5, 14.0, 10.7, 12.3), (.3, 2.6, 5.2, 1.4, 3.6, 5.9, 2.2, 4.4, .6, 3.2, 3.9, .9))]
def sock_fold(z, a):
    """ridge and valley strength of the wrinkles at height z and angle a (0 = front, + lateral)"""
    up, dn = np.zeros(np.broadcast(z, a).shape), np.zeros(np.broadcast(z, a).shape)
    for z0, ti, a0, am, wd, sp in sock_wrinkles():
        d = np.angle(np.exp(1j * (a - a0))); w = np.clip(1 - (d / sp) ** 2, 0, 1) ** 1.2; q = (z - z0 - ti * np.sin(d)) / wd; up = up + w * am * np.exp(-q ** 2); dn = dn + w * am * np.exp(-((q - 1.55) / .85) ** 2)
    return up, dn
SOCK_OFF = lambda z: .22 + .05 * float(smooth01(z, 5.5, 7.5)) + .11 * float(smooth01(z, 10, 14))
def left_foot():
    if 'f' not in _FT: B = bd.base(); V = np.asarray(B['V']); _FT['f'] = np.array([bool(B['left'][i]) and V[list(f), 2].max() < 30 for i, f in enumerate(B['F'])])
    return _FT['f']
def sock():
    n = 32; a = np.linspace(0, 2 * np.pi, n, endpoint=False); R = []
    def ring(z, off, zz=None, w=1.): up, dn = sock_fold(z, a); P = around(z, a, off + w * (up - .6 * dn)); P[:, 2] = z if zz is None else zz; return P
    for z in np.r_[4.9, 5.7, 6.4, 7.0, 7.6, 8.1, 8.6, np.arange(9.0, ZSOCK - .32, .30)]: R.append(ring(z, SOCK_OFF(z), w=float(smooth01(z, 8.2, 9.3))))
    R += [ring(ZSOCK - .18, .44, w=0), ring(ZSOCK, .38, w=0), ring(ZSOCK, .24, ZSOCK + .05, 0), ring(ZSOCK - .1, .10, w=0), ring(ZSOCK - .9, .02, w=0)]; ax = lambda m: np.array([float(sock_box(m[2])[0]), float(sock_box(m[2])[2]), m[2]]); p = loft('sock', R, closed=True, mat='sock', outward=ax)
    p.k['W'] = four(bd.on_skin(p.V, left_foot(), 'left_foot')[0]); return p

# ------------------------------------------------------------------ loafers.  drawn in a frame of their own: l lateral, f forward, z up, origin under the ankle joint; f2w scales them to the foot and turns the toes out a little
BETA, SHL, SHF, X0 = np.radians(3.2), .93, .45, 4.76          # toe-out, size, shift towards the toes, x of the heel
def f2w(P):
    P = np.asarray(P, float); l, f, z = P[..., 0] * SHL, P[..., 1] * SHL + SHF, P[..., 2]; return np.stack([X0 + l * np.cos(BETA) + f * np.sin(BETA), sk.ANK[1] + l * np.sin(BETA) - f * np.cos(BETA), z], -1)
def w2f(P):
    P = np.asarray(P, float); x, y = P[..., 0] - X0, sk.ANK[1] - P[..., 1]; return np.stack([(x * np.cos(BETA) - y * np.sin(BETA)) / SHL, (x * np.sin(BETA) + y * np.cos(BETA) - SHF) / SHL, P[..., 2]], -1)
SOLE = np.array([(0, -6.45), (2.15, -5.75), (3.45, -3.3), (3.6, .6), (3.75, 4.4), (4.45, 8.4), (4.85, 11.8), (4.3, 15.2), (2.6, 17.55), (.1, 18.35), (-2.35, 17.75), (-4.15, 15.4), (-4.75, 12.0), (-4.25, 8.4), (-3.35, 4.6), (-3.15, .8), (-3.25, -3.2), (-2.05, -5.7)])   # plan outline, heel -> lateral -> toe -> medial
ZTOP = pch([-6.6, -2, 2, 6, 9, 12, 16, 18.6], [2.75, 2.65, 2.35, 1.85, 1.55, 1.45, 1.6, 1.85]); ZBOT = pch([-6.6, 1.2, 5, 9, 12, 15.5, 18.6], [1.75, 1.60, .55, .05, .0, .12, .5])
RIM = .62                                                              # the opening runs this far above the skin: sock .2, leather .3
ZRIM = pch(np.radians([0, 25, 50, 75, 100, 130, 155, 180]), [7.95, 7.75, 7.15, 6.55, 6.35, 6.7, 7.3, 7.55])          # its height over the direction from the ankle (0 = front): high in front and behind, low at the sides
def opening():
    a = np.linspace(-np.pi, np.pi, 240, endpoint=False); P = around(ZRIM(np.abs(a)) + .08 * np.sign(-a) * np.sin(np.abs(a)) ** 2, a, RIM); P = w2f(P); P = P[::-1] if P[60, 0] > 0 else P
    for _ in range(6): P = (np.roll(P, 1, 0) + 2 * P + np.roll(P, -1, 0)) / 4
    return P
APR = np.array([(0, -6.28, 5.0), (2.17, -5.52, 4.85), (3.33, -3.08, 4.6), (3.62, .4, 4.4), (3.62, 4.0, 4.55), (3.45, 7.6, 4.75), (3.2, 10.6, 4.55), (2.35, 13.4, 4.25), (0, 14.75, 4.12), (-2.3, 13.5, 4.25), (-3.15, 10.7, 4.6), (-3.3, 7.6, 4.9), (-3.35, 4.0, 4.7), (-3.3, .4, 4.55), (-3.11, -3.08, 4.65), (-2.04, -5.52, 4.85)])    # apron seam in front, quarter line behind
NSH, VAMP = 56, (.2, .4, .6, .8)                                      # columns; rows between the apron seam and the opening
KRIM = 8 + len(VAMP) + 1                                              # number of the ring at the rim of the opening
def _closed(P): P = np.asarray(P, float); return Curve(np.r_[P, P[:1]], closed=True, n=1500)
def shoe_rings():
    """matched rings: every curve is re-parameterised so that columns run straight from the welt to the opening."""
    So, Ap, To = _closed(SOLE), _closed(APR), _closed(opening()); th = np.linspace(0, 1, NSH, endpoint=False); s = So(th); la = np.where(s[:, 0] >= 0, 1, -1)
    def match(cv, fm):
        q = cv.Q; res = []
        for (l0, f0), sg in zip(s, la): i = np.nonzero(q[:, 0] * sg >= -1e-6)[0]; res.append(q[i[np.argmin(np.abs(q[i, 1] - fm(f0)) + (.0 if abs(l0) > .15 else np.abs(q[i, 0])))]])
        return np.array(res)
    k = [-6.45, -3, 0, 4, 8, 12, 15.5, 17.6, 18.35]; f0, f1 = To.Q[:, 1].min(), To.Q[:, 1].max(); fA = pch([-6.45, -3, 0, 6, 10, 13, 16, 17.6, 18.35], [-6.52, -3.15, -.2, 5.6, 9.4, 11.7, 13.6, 14.5, 14.75]); fT = pch(k, f0 + (f1 - f0) * (np.array([-6.42, -3.2, -.9, 1.4, 3.1, 4.4, 5.3, 5.75, 5.85]) + 6.42) / 12.27); A, T = match(Ap, fA), match(To, fT)
    def sm(X, k=3):
        for _ in range(k): X = (np.roll(X, 1, 0) + 2 * X + np.roll(X, -1, 0)) / 4
        return X
    return s, sm(A), sm(T), la
def shoe_w(V):
    """rigid on the foot, bending at the ball like the foot itself; towards the opening the leather goes along with the ankle, so it stays on the sock"""
    n = bd.base()['names']; W = np.zeros((len(V), len(n))); L = np.abs(V[:, 0]) * 0 + V[:, 1]; t = np.interp(-L, [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10], [0, .02, .07, .19, .37, .565, .755, .89, .955, .99, 1.]); W[:, n.index('Toes_L')] = t; W[:, n.index('Foot_L')] = 1 - t
    S = bd.on_skin(V, left_foot(), 'left_foot')[0]; k = (SOFT_RIM * smooth01(V[:, 2], 3.6, 6.4))[:, None]; return four(W * (1 - k) + S * k)
SOFT_RIM = 1.
def loafer():
    if 'l' in _FT: return _FT['l']
    s, A, T, la = shoe_rings(); n = NSH; zt = ZTOP(s[:, 1]); cen = np.c_[np.zeros(n), np.clip(s[:, 1], -3.2, 13.6)]; inw = normalize(cen - s); toe = smooth01(s[:, 1], 7., 12.)[:, None]; W3 = lambda q, z: np.c_[q, z]
    B0 = W3(s + inw * .62, zt - .12); B1 = W3(s + inw * .48, zt + .30); hA = (A[:, 2] - zt)[:, None]
    P1 = B1 * .66 + A * .34; P1[:, :2] = s + inw * (.24 + .20 * toe); P1[:, 2] = (zt[:, None] + hA * (.36 + .06 * toe)).ravel()
    P2 = B1 * .3 + A * .7; P2[:, :2] = (s + inw * (.17 + .45 * toe)) * (1 - .45 * toe) + A[:, :2] * .45 * toe; P2[:, 2] = (zt[:, None] + hA * (.70 + .10 * toe)).ravel()
    P3 = A.copy(); P3[:, :2] = A[:, :2] + (P2[:, :2] - A[:, :2]) * (.22 + .1 * toe); P3[:, 2] = A[:, 2] - .16 - .05 * toe.ravel()
    ups = normalize(np.cross(np.roll(A, -1, 0) - np.roll(A, 1, 0), T - A)); ups = np.where((ups[:, 2] < 0)[:, None], -ups, ups); ups = np.where(((ups[:, :2] * -inw).sum(1) < -.5)[:, None], -ups, ups); rid = smooth01(s[:, 1], 5.0, 8.5)[:, None]
    line_ = lambda t: A * (1 - t) + T * t; sd = bd.sdf(); dA, dT = sd(f2w(A)), sd(f2w(T))
    def vamp(t):
        """between seam and opening the leather runs along the foot, its distance goes evenly from one to the other"""
        P = f2w(line_(t)); c = dA * (1 - t) + dT * t
        for _ in range(8): P = P + sd.grad(P, .5) * (c - sd(P))[:, None] * .7
        P = w2f(P)
        for _ in range(2): P = (np.roll(P, 1, 0) + 2 * P + np.roll(P, -1, 0)) / 4
        return P
    A0 = A + ups * .16 * rid; A1 = A * .955 + T * .045 + ups * .17 * rid; A2 = A * .91 + T * .09 - ups * .05 * rid; mid = [vamp(t) for t in VAMP]; Tn = normalize(np.c_[T[:, 0], T[:, 1] - np.clip(T[:, 1], -3.0, 2.0), np.zeros(n)] + 1e-6)
    top = [vamp(.94), T + (0, 0, .06), T - Tn * .14 + (0, 0, .10), T - Tn * .28 - (0, 0, .05), T - Tn * .32 - (0, 0, .9), T - Tn * .25 - (0, 0, 2.2)]; R = np.array([B0, B1, P1, P2, P3, A0, A1, A2] + mid + top)
    up = loft('loafer', f2w(R), closed=True, mat='shoe', outward=None); f = up.F[2 * n + n // 4]; nn = np.cross(up.V[f[1]] - up.V[f[0]], up.V[f[2]] - up.V[f[0]]); up = up.flipped() if nn @ (up.V[f[0]] - f2w([0, s[n // 4, 1], 2.])) < 0 else up
    up.k['W'] = shoe_w(up.V); _FT['l'] = up, R, s, inw; return _FT['l']
def sole():
    s = _closed(SOLE)(np.linspace(0, 1, NSH, endpoint=False)); inw = normalize(np.c_[np.zeros(NSH), np.clip(s[:, 1], -3.2, 13.6)] - s); zt, zb = ZTOP(s[:, 1]), ZBOT(s[:, 1]); r = lambda q, z: np.c_[s + inw * q, z]
    R = [r(.75, zt - .04), r(.10, zt), r(0, zt - .10), r(-.04, (zt * .5 + zb * .5)), r(.02, zb + .10), r(.14, zb), r(1.2, zb)]; p = [loft('sole', f2w(np.array(R)), closed=True, mat='sole')]
    def cap(q, z, flip):
        P = f2w(r(q, z)); n = NSH; F = [(0, 1, n - 1)] + [(i, i + 1, n - i - 1, n - i) for i in range(1, n // 2 - 1)] + [(n // 2 - 1, n // 2, n // 2 + 1)]; return Part('cap', P, [f[::-1] for f in F] if flip else F, [P[list(f)][:, :2] for f in (F if not flip else [f[::-1] for f in F])], mat='sole')
    p.append(cap(1.2, zb, False)); p[-1].UV = [u + (70., 10.) for u in p[-1].UV]; fb = HEEL_F; q = _closed(SOLE).Q[:-1]; k = q[:, 1] < fb; k0 = np.nonzero(k & (q[:, 0] > 0))[0]; k1 = np.nonzero(k & (q[:, 0] < 0))[0]; front = np.linspace(0, 1, 40)[1:-1, None]; e0, e1 = q[k0[-1]], q[k1[0]]
    br = e0 * (1 - front) + e1 * front; br[:, 1] -= .35 * np.sin(np.pi * front[:, 0]); o = np.r_[q[k0], br, q[k1]]; m = _closed(o)(np.linspace(0, 1, NSH, endpoint=False)); i = np.argmin(np.abs(np.linalg.norm(m - e0, axis=1))); m[i] = e0; i = np.argmin(np.abs(np.linalg.norm(m - e1, axis=1))); m[i] = e1
    b = lambda q, z: np.c_[m + normalize(np.array([0, -2.6]) - m) * q, z]; zh = ZBOT(m[:, 1]); H = [b(.10, zh + .12), b(.08, zh * .5), b(.10, zh * 0 + .12), b(.20, zh * 0), b(.9, zh * 0)]; h = loft('heel', f2w(np.array(H)), closed=True, mat='sole'); h.UV = [u + (0., 12.) for u in h.UV]; p.append(h); P = f2w(np.r_[b(.9, zh * 0), [[0, -2.6, 0]]]); n = NSH; F = [(i, (i + 1) % n, n) for i in range(n)]; p.append(Part('cap', P, F, [P[list(f)][:, :2] + (70., 26.) for f in F], mat='sole'))
    for q in p[:1] + [h]:
        f = q.F[3 * NSH + NSH // 4] if q is not h else q.F[1 * NSH + 5]; nn = np.cross(q.V[f[1]] - q.V[f[0]], q.V[f[2]] - q.V[f[0]])
        if nn @ (q.V[f[0]] - f2w([0, -1., 1.])) < 0: q.flipped()
    for q in p:
        if q.name == 'cap':
            f = q.F[5]; nn = np.cross(q.V[f[1]] - q.V[f[0]], q.V[f[2]] - q.V[f[0]])
            if nn[2] > 0: q.flipped()
    p = join('sole', p, mat='sole'); p.k['W'] = shoe_w(p.V * (1, 1, 0)); return p
HEEL_F = 1.05                                                          # front edge of the heel
def strap():
    """saddle strap with the penny slot, laid over the vamp"""
    if 's' in _FT: return _FT['s']
    up, R, s, inw = loafer(); n = NSH; k = KRIM; Rr = R[:k + 1]; rr = np.arange(k + 1); cc = np.arange(-3, n + 4); Rx = np.concatenate([Rr[:, -3:], Rr, Rr[:, :4]], 1); sp = [RectBivariateSpline(rr, cc, Rx[..., j], kx=3, ky=3) for j in range(3)]; ru, cu = np.linspace(0, k, 8 * k + 1), np.linspace(0, n, n * 6 + 1); D = np.stack([q(ru, cu) for q in sp], -1); t0 = float(R[k, :, 1].max())          # f of the front end of the opening
    def section(f0):
        out = []
        for A_, B_ in ((D[:-1], D[1:]), (D[:, :-1], D[:, 1:])):
            a, b = A_.reshape(-1, 3), B_.reshape(-1, 3); m = (a[:, 1] - f0) * (b[:, 1] - f0) < 0; a, b = a[m], b[m]; t = ((f0 - a[:, 1]) / (b[:, 1] - a[:, 1]))[:, None]; out.append(a + (b - a) * t)
        return np.concatenate(out)
    ncol, xs = 21, np.linspace(-1, 1, 21); ff = lambda q: t0 + 4.85 - .42 * np.exp(-(q / .16) ** 2) + .5 * np.abs(q) ** 2; fb = lambda q: t0 + 1.10 + .25 * (1 - np.abs(q)) - .9 * np.abs(q) ** 3; G = np.zeros((6, ncol, 3)); N = np.zeros_like(G)
    fs = np.arange(t0 - .45, t0 + 6.4, .15); sec = []
    for f0 in fs:
        P = section(f0); top = P[P[:, 2] > ZTOP(f0) + .25]; an = np.arctan2(top[:, 0], top[:, 2] - 2.4); o_ = np.argsort(an); an, top = an[o_], top[o_]; ag = np.linspace(an[0], an[-1], 60); top = np.stack([np.interp(ag, an, top[:, k]) for k in range(3)], 1); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(top[:, [0, 2]], axis=0), axis=1))]; ic = np.interp(0, top[:, 0], L); u = np.where(L < ic, (L - ic) / ic, (L - ic) / (L[-1] - ic)); sec.append(np.c_[np.interp(xs, u, top[:, 0]), np.full(ncol, f0), np.interp(xs, u, top[:, 2])])
    sec = np.array(sec); S3 = [RectBivariateSpline(fs, xs, sec[..., k], kx=3, ky=3, s=.02) for k in range(3)]; sf = np.array([0, .27, .42, .60, .76, 1.])                                                     # rows: front edge, slot front, centre, slot back, back edge
    for j, t in enumerate(sf):
        q = xs; f_ = ff(q) * (1 - t) + fb(q) * t
        G[j] = np.stack([k.ev(f_, q) for k in S3], -1); du = np.stack([k.ev(f_, q, dx=1) for k in S3], -1); dv = np.stack([k.ev(f_, q, dy=1) for k in S3], -1); nn = normalize(np.cross(du, dv)); N[j] = np.where((nn * (G[j] - np.array([0, 0, 2.2]) - np.c_[np.zeros(ncol), f_, np.zeros(ncol)])).sum(1)[:, None] < 0, -nn, nn)
    th = .17; top = G + N * th; slot = [(j, i) for j in (1, 2) for i in range(8, 12)]; F = [f for k, f in enumerate(grid_faces(6, ncol)) if (k // (ncol - 1), k % (ncol - 1)) not in slot]; V = top.reshape(-1, 3)
    Vb = (G - N * .10).reshape(-1, 3); nv = len(V); out = list(F)
    for l in bd.loops(F):
        for a, b in zip(l, np.roll(l, -1)): out.append((int(b), int(a), int(a) + nv, int(b) + nv))
    VV = np.r_[V, Vb]; W = f2w(VV); p = Part('strap', W, out, [np.c_[VV[list(g), 0], VV[list(g), 1]] for g in out], mat='shoe'); f = p.F[0]; nn = np.cross(W[f[1]] - W[f[0]], W[f[2]] - W[f[0]]); Nw = f2w(G + N)[0, 0] - f2w(G)[0, 0]; p = p if nn @ Nw > 0 else p.flipped()
    from scipy.spatial import cKDTree; Y = f2w(D.reshape(-1, 3)); Wd = shoe_w(Y[cKDTree(Y).query(f2w(np.r_[G.reshape(-1, 3), G.reshape(-1, 3)]))[1]]); p.k['W'] = Wd; _FT['s'] = p; return p          # the strap moves with the leather below it
_L = {}
def lower():
    """[skirt, its lining, safety shorts, sock, loafer, sole, strap and their right twins], all with weights"""
    if 'p' in _L: return _L['p']
    P = skirt_parts() + [shorts()]
    for p in (sock(), loafer()[0], sole(), strap()): q = p.mirrored(); q.k['W'] = bd_mir(p.k['W']); P += [p, q]
    _L['p'] = P; return P
COL = dict(skirt=((.215, .22, .33), (.62, .62, .72)), skirt_in=((.12, .12, .19), (.7, .7, .8)), shorts=((.09, .09, .10), (.8, .8, .8)), sock=((.96, .96, .97), (.80, .81, .87)), shoe=((.10, .10, .12), (.55, .55, .6)), sole=((.23, .24, .30), (.7, .7, .75)))
def as_parts(P): return [dict(name=p.name, V=p.V, F=p.F, color=COL[p.k['mat']][0], shade=COL[p.k['mat']][1], **(dict(spec=.55, gloss=30) if p.k['mat'] == 'shoe' else {})) for p in P]
if __name__ == '__main__':
    P = lower(); print([(p.name, len(p.V), sum(len(f) - 2 for f in p.F), p.k['W'].shape[1], int((p.k['W'] > 0).sum(1).max())) for p in P])
