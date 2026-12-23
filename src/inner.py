"""Second outfit: white sleeveless top and white mid-thigh shorts.  World cm, A pose.  Both are laid on the finished skin (body.sdf) and take its weights; the edges of the top follow the lines at which the skin below ends (body.NLF, NLB, AHX)."""
import paths
import numpy as np
from lib.core import *
import skel as sk, body as bd
from cloth import Part, loft, join
OFF, YC, ZH, ZS, ZC = .30, 1.0, 84.0, 110.0, 114.2                     # cloth above the skin, axis, hem, start of the upper part, underarm
_z = [84, 88, 92, 96, 100, 104, 109, 112, 114.2]
TW, TF, TB = pch(_z, [14.05, 13.0, 11.9, 10.85, 10.1, 9.75, 9.65, 9.75, 9.85]), pch(_z, [-8.75, -8.55, -8.45, -8.45, -8.5, -8.7, -8.95, -8.95, -8.8]), pch(_z, [10.25, 9.75, 8.75, 7.75, 6.9, 6.35, 6.2, 6.5, 6.9])      # loose contour: hangs straight from the chest, a little flare at the hem, clear of the shorts below it
body_sdf = lambda: bd.sdf()
def ray(o, d, off, out=True, L=22., n=440):
    """first point along the rays o + t d where the distance to the body rises above (out) / falls below `off`"""
    s = body_sdf(); t = np.linspace(0, L, n); P = o[:, None] + d[:, None] * t[None, :, None]; q = s(P.reshape(-1, 3)).reshape(len(o), n) - off; hit = q > 0 if out else q < 0; k = np.where(hit.any(1), hit.argmax(1), n - 1); k = np.maximum(k, 1); i = np.arange(len(o)); a, b = q[i, k - 1], q[i, k]; f = np.where(np.abs(b - a) > 1e-9, a / (a - b + 1e-12), 0.); tt = t[k - 1] + np.clip(f, 0, 1) * (t[1] - t[0]); return o + d * tt[:, None]
def onto(x, z, front, off=OFF): x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float)); sg = -1. if front else 1.; return ray(np.c_[x, np.full(len(x), sg * 14.), z], np.tile([0, -sg, 0.], (len(x), 1)), off, False, 26., 520)
def section(z, a, off=OFF):
    """horizontal section at height z: angle a from the front centre (0) over the side (pi/2) to the back (pi); body + off or the loose contour, whichever lies further out"""
    d = np.c_[np.sin(a), -np.cos(a), 0 * a]; B = ray(np.tile([0., YC, z], (len(a), 1)), d, off); r0 = np.linalg.norm(B[:, :2] - [0, YC], axis=1); w, f, b = float(TW(z)), float(YC - TF(z)), float(TB(z) - YC); m = np.where(np.cos(a) > 0, f, b); e = 2.35; r1 = (np.abs(np.sin(a) / w) ** e + np.abs(np.cos(a) / m) ** e) ** (-1 / e); k = .25; r = np.maximum(r0, r1) + k * np.exp(-np.abs(r0 - r1) / k) * .5; return np.c_[np.tile([0., YC], (len(a), 1)) + d[:, :2] * r[:, None], np.full(len(a), z)]
section_line = lambda zs: np.concatenate([section(z, np.array([np.pi / 2])) for z in zs])
NC, NK, NS, NU = 18, 8, 4, 17                                          # columns per quarter; rows of the upper part: up to the neckline on the centre line, below the underarm at the side, along the armhole
def settle(P, off=OFF, n=8):
    """pull points onto the surface that lies `off` above the skin"""
    s = body_sdf()
    for _ in range(n): P = P + s.grad(P, .5) * (off - s(P))[:, None] * .8
    return P
def edges():
    """border curves of the upper part (left half): underarm point, neckline and armhole over the shoulder, shoulder seam"""
    x0, x1 = 6.12, float(bd.AHX(126.)); xs = np.linspace(x0, x1, 9); ys = np.linspace(-1., 6.5, 76); down = np.tile([0, 0, -1.], (len(ys), 1)); top = []
    crest = lambda X: np.array([ray(np.c_[np.full(len(ys), x), ys, np.full(len(ys), 133.)], down, OFF, False, 14., 281)[:, 2].max() for x in X])          # height of the shoulder line
    for x in xs: h = ray(np.c_[np.full(len(ys), x), ys, np.full(len(ys), 133.)], down, OFF, False, 14., 281); k = int(np.argmax(h[:, 2])); top.append(h[k])
    top = np.array(top); y = np.polyval(np.polyfit(xs, top[:, 1], 1), xs); top = ray(np.c_[xs, y, np.full(9, 133.)], np.tile([0, 0, -1.], (9, 1)), OFF, False, 14., 561); U = section(ZC, np.array([np.pi / 2]))[0]; E = dict(seam=top, U=U); S1, S2 = top[0], top[-1]; ax = lambda z: float(bd.AHX(z))
    for fr, NL, low, zs in ((True, bd.NLF, [(9.88, -.7, 114.45), (9.84, -1.75, 115.2), (9.74, -2.45, 116.3)], (117.6, 119.2, 121., 122.6, 124., 125.2)), (False, bd.NLB, [(9.62, 2.5, 114.5), (9.42, 3.75, 115.4), (9.42, 4.7, 116.6)], (118., 119.6, 121.2, 122.8, 124.2, 125.3))):
        x = 6.05 * np.sin(np.linspace(0, np.pi / 2, 15))[:-1]; n = onto(x, np.minimum(NL(x), crest(x) - .10), fr); n = n[x < x0 - .22]; E['n' + 'bf'[fr]] = Curve(np.r_[n, S1[None]], n=600); A = np.r_[settle(np.array(low)), onto(np.array([ax(z) for z in zs]), np.array(zs), fr)]; E['a' + 'bf'[fr]] = Curve(np.r_[U[None], A, S2[None]], n=600)
    zt = lambda x: np.interp(x, top[:, 0], top[:, 2])
    for k in ('nf', 'nb', 'af', 'ab'):
        Q = E[k](np.linspace(0, 1, 70)); w = np.sin(np.linspace(0, np.pi, 70))[:, None] ** .3; q1 = settle(Q); q2 = onto(Q[:, 0], np.minimum(Q[:, 2], zt(Q[:, 0]) - .3), k[1] == 'f'); g = smooth01(Q[:, 2], 116.6, 118.) * (1 - smooth01(Q[:, 2], zt(Q[:, 0]) - 2., zt(Q[:, 0]) - .9)); Q = Q + (q1 * (1 - g[:, None]) + q2 * g[:, None] - Q) * w          # across the chest the edge keeps its place in the front view, elsewhere it slides along the skin
        for _ in range(12): Q[1:-1] = (Q[:-2] + 2 * Q[1:-1] + Q[2:]) / 4
        if k[0] == 'n': Q[0, 0] = 0
        E[k] = Q
    for j, (k, l) in ((0, ('nf', 'nb')), (-1, ('af', 'ab'))):          # front and back run over the shoulder in one line, without a corner at the seam
        n = len(E[k]); Q = np.r_[E[k], E[l][::-1][1:]]; w = np.exp(-((np.arange(len(Q)) - n + 1) / 9.) ** 2)[:, None]
        for _ in range(60): Q[1:-1] += w[1:-1] * .5 * ((Q[:-2] + Q[2:]) / 2 - Q[1:-1])
        Q = Q + (settle(Q) - Q) * w; E[k], E[l] = Q[:n], Q[n - 1:][::-1]; top[j] = Q[n - 1]
    E = {k: Curve(q, n=900) if k in ('nf', 'nb', 'af', 'ab') else q for k, q in E.items()}; E['seam'] = top; return E
def coons3(B, T, L, R):
    nc, nr = len(B), len(L); u = np.linspace(0, 1, nc)[None, :, None]; v = np.linspace(0, 1, nr)[:, None, None]; return (1 - v) * B[None] + v * T[None] + (1 - u) * L[:, None] + u * R[:, None] - ((1 - u) * (1 - v) * B[0] + u * (1 - v) * B[-1] + (1 - u) * v * T[0] + u * v * T[-1])
def tank_grid():
    """quads of the left half: V, F, uv (cm, front and back side by side), border loops"""
    E = edges(); a = np.linspace(0, np.pi / 2, NC); zl = np.r_[ZH + (ZS - ZH) * np.linspace(0, 1, 13) ** .95]; side = section_line(np.linspace(ZS, ZC, NS + 1)[:-1]); Vs, Fs, Us = [], [], []; o = 0
    for fr in (True, False):
        ang = a if fr else np.pi - a; lo = np.array([section(z, ang, OFF + .55 * (1 - smooth01(z, 86.5, 90.))) for z in zl]); lo[:, 0, 0] = 0; m = lo[-1]
        c = onto(np.zeros(NK + 1), np.linspace(ZS, float((bd.NLF if fr else bd.NLB)(0.)), NK + 1), fr)[:-1]; c[0] = m[0]; L = np.r_[c, E['n' + 'bf'[fr]](np.linspace(0, 1, NU + NS - NK))]; R = np.r_[side, E['a' + 'bf'[fr]](np.linspace(0, 1, NU))]; R[0] = m[-1]; T = Curve(E['seam'])(np.linspace(0, 1, NC)); up = coons3(m, T, L, R); G = np.concatenate([lo, up[1:]]); s = body_sdf(); fix = np.zeros(G.shape[:2], bool); fix[0] = fix[-1] = True; fix[:, -1] = True; fix[len(zl) - 1 + NK:, 0] = True; k0 = len(zl) - 1; e0 = k0 + NS          # e0: row of the underarm point, above it the right border is the armhole
        for col, far in ((-1, -4), (0, 3)):          # the first strip along armhole and neckline runs square to the edge, so nothing folds where the edge is hollow
            r0 = e0 if col else k0 + NK; Q = G[r0:, col]; n = normalize(s.grad(Q, .5)); t = normalize(np.gradient(Q, axis=0)); q = np.cross(t, n); q *= np.sign((q * (G[r0:, far] - Q)).sum(1))[:, None]; j = np.arange(len(Q)); k = (smooth01(j, .5, 3.5) if col else smooth01(j, -.5, 2.)) * (1 - smooth01(j, len(Q) - 4., len(Q) - 1.))
            P = Q + q * .5; P = P - s.grad(P, .5) * (s(P) - OFF)[:, None]; c1 = -2 if col else 1; G[r0:, c1] = G[r0:, c1] * (1 - k[:, None]) + P * k[:, None]; fix[r0:, c1] = k > .5
        for it in range(60):                                          # even out the upper part on the offset surface
            H = G.copy(); H[1:-1, 1:-1] = (G[:-2, 1:-1] + G[2:, 1:-1] + G[1:-1, :-2] + G[1:-1, 2:]) / 4; H[1:-1, 0] = (G[:-2, 0] + G[2:, 0] + 2 * G[1:-1, 1]) / 4; H[1:-1, 0, 0] = 0; w = np.where(fix, 0., .5) * smooth01(np.arange(len(G)), k0 - 3, k0 + 1)[:, None]; G = G + (H - G) * w[..., None]
            d = s(G.reshape(-1, 3)).reshape(G.shape[:2]) - OFF; n = s.grad(G.reshape(-1, 3), .5).reshape(G.shape); mv = np.where(d < 0, -d, np.where(np.arange(len(G))[:, None] > k0 + 2, -d * .5, 0.)) * ~fix; G = G + n * mv[..., None]; G[:k0 + NK, 0, 0] = 0
        nr = len(G); ul = np.concatenate([np.zeros((nr, 1)), np.cumsum(np.linalg.norm(np.diff(G, axis=1), axis=2), 1)], 1) + np.abs(G[:, :1, 0]); vl = np.concatenate([np.zeros((1, NC)), np.cumsum(np.linalg.norm(np.diff(G, axis=0), axis=2), 0)]); uv = np.stack([ul, vl], -1).reshape(-1, 2); Vs.append(G.reshape(-1, 3))
        for j in range(nr - 1):
            for i in range(NC - 1): q = (o + j * NC + i, o + j * NC + i + 1, o + (j + 1) * NC + i + 1, o + (j + 1) * NC + i); q = q if fr else q[::-1]; Fs.append(q); Us.append(uv[[x - o for x in q]] * ((1, 1) if fr else (-1, 1)) + ((0, 0) if fr else (40., 0)))
        o += nr * NC
    return np.concatenate(Vs), Fs, Us
_T = {}
def tank():
    if 't' in _T: return _T['t']
    V, F, U = tank_grid(); h = Part('tank', V, F, U, mat='tank'); m = h.mirrored(); m.UV = [np.where(True, u * (-1, 1), u) if u[:, 0].max() < 20 else (80 - u[:, 0])[:, None] * (1, 0) + u * (0, 1) for u in m.UV]; p = join('tank', [h, m], tol=2e-3, mat='tank'); V = p.V; A = bd.nbr_mat(p.F, len(V)); b = np.zeros(len(V), bool); b[bd.border(p.F)] = True
    a = np.arctan2(V[:, 0], -(V[:, 1] - YC)); t = 1 - smooth01(V[:, 2], 84., 92.5); wv = .55 * np.sin(a * 15 + .6 * np.sin(a * 3 + 1.)) + .45 * np.sin(a * 9 + 2.); r = normalize(np.c_[V[:, 0], V[:, 1] - YC, 0 * a]); p.V = V = V + r * (.20 * wv * t ** 1.6)[:, None] + np.c_[0 * a, 0 * a, .16 * np.sin(a * 15 + 1.2) * t ** 3]            # soft ripple of the loose hem
    s = body_sdf(); d = s(V) - OFF * .85; V = V + s.grad(V) * np.maximum(-d, 0)[:, None] * (V[:, 2] > 90)[:, None]; up = (~b) * smooth01(V[:, 2], 100., 112.); V = bd.taubin(V, A, 6, lam=.5, mu=-.51, mask=up); d = s(V) - OFF * .8; p.V = V + s.grad(V, .5) * np.maximum(-d, 0)[:, None] * (V[:, 2] > 90)[:, None]; _T['t'] = p; return p
def bound(p, w=.16, deep=1.1):
    """turned-in edges: every border gets a rounded lip and a strip of lining, so the cloth has thickness"""
    N = vnormals(p.V, p.F); ps = [p]
    top = max(u[:, 1].max() for u in p.UV) + 1.
    for k, l in enumerate(bd.loops(p.F)):
        P = p.V[l]; n = N[l]; T = normalize(np.roll(P, -1, 0) - np.roll(P, 1, 0)); o = normalize(np.cross(T, n)); c = P.mean(0)
        for _ in range(2): o = normalize(np.roll(o, 1, 0) + 2 * o + np.roll(o, -1, 0))
        A = [P, P + o * .05 - n * w * .35, P + o * .02 - n * w, P - o * deep - n * w * 1.1]
        if c[2] < 95: e = A[-1]; A.append(np.c_[c[:2] + (e[:, :2] - c[:2]) * .72, e[:, 2] + .45])          # from below one meets cloth between the top and the shorts, not the inside of the top
        q = loft('lip', A, closed=True, mat='tank'); f = q.F[len(l)]; g = np.cross(q.V[f[1]] - q.V[f[0]], q.V[f[2]] - q.V[f[0]])
        fo = np.cross(q.V[q.F[2 * len(l) + 1][1]] - q.V[q.F[2 * len(l) + 1][0]], q.V[q.F[2 * len(l) + 1][2]] - q.V[q.F[2 * len(l) + 1][0]])
        if fo @ n[1] > 0: q.flipped()
        lo = min(u[:, 1].min() for u in q.UV); hi = max(u[:, 1].max() for u in q.UV); q.UV = [u + (0, top - lo) for u in q.UV]; top += hi - lo + .8; q.k['lip'] = True; ps.append(q)
    return ps
_Q = {}
def parts():
    """[top (with its turned-in edges), shorts], both with weights"""
    if 'p' in _Q: return _Q['p']
    import cloth as cl, lower as lw, limit
    t = join('tank', bound(tank()), tol=1e-6, mat='tank'); t.k.pop('lip', None); cl.follow([t], cl.skin_faces('trunk'), 'trunk', 1.6, 1.); t.k['W'] = limit.four(t.V, t.k['W']); _Q['p'] = [t, lw.shorts('boxers', lw.HEM_B, True)]; return _Q['p']
if __name__ == '__main__':
    P = parts(); V = P[0].V; print([(q.name, len(q.V), sum(len(f) - 2 for f in q.F), q.k['W'].shape, (q.k['W'] > 0).sum(1).max()) for q in P])
    for z in (86, 94, 103.6, 110, 114.8, 117, 120, 124): m = np.abs(V[:, 2] - z) < 1.3; print(z, 'half', V[m, 0].max().round(2), 'front', V[m, 1].min().round(2), 'back', V[m, 1].max().round(2))
    q = tank().V; d = body_sdf()(q); print('distance to body min', d.min().round(3), 'share below .2', (d < .2).mean().round(4), 'above z 112: max', d[q[:, 2] > 112].max().round(2))
