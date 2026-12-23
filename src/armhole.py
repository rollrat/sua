"""Armhole of the uniform: how border, vest and sleeve go with the arm.
edge()    the ribbed border keeps its width: it moves with the edge of the vest it is knitted to.  The edge is evened along its loop and the vest takes the change over within FALL cm, so no narrow strip is pulled apart.
sleeve()  below the arm the shirt runs up the flank to the armpit and from there out along the arm, as a sewn sleeve does.  Shape and weights of this part are solved together over all still poses and their mirror images: every column
          follows a wanted course, a bow that leaves the border upwards and meets the sleeve along the arm, in even steps.  So a raised arm neither blows the cloth up into a bag nor pulls its texture apart.
Coordinates of the solver: T pose, cm, x left, y up, z front."""
import numpy as np
from lib.core import *
import skel as sk, body as bd, pose as ps, limit

FALL, EVEN = 6., 14          # cm over which the vest takes over the change; how often the edge is evened along its loop
HEMROW = 17                  # from this row on the sleeve goes with the arm alone
LOW = 113.5, 119.5           # height of the border (modelled pose): below the first value the column belongs fully to the underside, above the second not at all
BOW = .38, .45, .9           # length of the bow's handles at border and arm, share of the straight distance in the T pose; never longer than this share of the distance in the pose itself
LEAN, HIDDEN = 20., .12      # degrees by which the cloth leans outwards where it leaves the border; weight of poses in which the arm covers the place
SMOOTH = .25, .15, 2.        # along the rows, around the arm, weights
LEAVE = 10., 12., 1.7        # rows over which the rest of the sleeve leaves the border on top of the arm / below it, power

def edge(v, ta, rings, cut, sw):
    """weights of vest v and left border ta (its rings one after the other).  cut: vest before draping, an exact mirror image of itself; sw: bone -> bone of the other side"""
    from scipy.spatial import cKDTree
    n = len(ta.V) // rings; E = ta.V[:n]; W = v.k['W']; d, j = cKDTree(v.V).query(E); assert d.max() < .02, d.max(); W0 = W[j]; We = W0.copy()
    for _ in range(EVEN): We = (np.roll(We, 1, 0) + 2 * We + np.roll(We, -1, 0)) / 4
    d, i = cKDTree(E).query(v.V, k=3); g = 1 / (d + .2); g /= g.sum(1, keepdims=True); D = ((We - W0)[i] * g[..., None]).sum(1) * (1 - smooth01(d[:, 0], 0, FALL))[:, None]; m = v.V[:, 0] > 0; W = W.copy(); W[m] = np.maximum(W[m] + D[m], 0); W /= W.sum(1, keepdims=True); W = limit.four(v.V, W)
    d, t = cKDTree(cut).query(cut * (-1, 1, 1)); r = cut[:, 0] < -1e-3; assert d.max() < 1e-2, d.max(); W[r] = W[t[r]][:, sw]; c = np.abs(cut[:, 0]) <= 1e-3; W[c] = limit.four(v.V[c], (W[c] + W[c][:, sw]) / 2); v.k['W'] = W; ta.k['W'] = np.tile(limit.four(E, W[j]), (rings, 1))

def sleeve(V0, WB, WA):
    """V0 (rows, columns, 3): modelled rows of the sleeve, the first two lie under the border; WB: weights there; WA: weights of a sleeve that only goes with the arm.  returns rest positions (T pose, cm), weights, share of the underside per column"""
    from scipy.optimize import minimize
    NR, C = V0.shape[:2]; nz = lambda a: a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-9); first = lambda q: q[0] if isinstance(q, tuple) else q; K = HEMROW
    H = bd.half(V0.reshape(-1, 3)) - sk.SH; u = ((H - (H @ sk._a)[:, None] * sk._a) @ np.array([-np.cos(sk.A_UP), 0, -np.sin(sk.A_UP)])).reshape(NR, C); low = smooth01(u[2:8].mean(0) / 4.5, -.6, .9); row = np.arange(NR)[:, None]; g = (1 - np.clip((row - 1) / (LEAVE[0] + (LEAVE[1] - LEAVE[0]) * low), 0, 1)) ** LEAVE[2]; g = np.where(row < 2, 1., g)[..., None]; W0 = g * WB[1] + (1 - g) * WA; W0[:2] = WB
    bones = np.nonzero(W0.reshape(-1, W0.shape[-1]).max(0) > .02)[0]; NB = len(bones); w0 = W0[..., bones]; w0 /= w0.sum(-1, keepdims=True); R, T = limit.matrices(); nb = R.shape[1]; RR = np.concatenate([np.repeat(np.eye(3)[None, None], nb, 1), R])[:, bones]; TT = np.concatenate([np.zeros((1, nb, 3)), T])[:, bones] * 100; NP = len(RR)          # the T pose first
    def full(w): A = np.zeros(w.shape[:-1] + (nb,)); A[..., bones] = w; return A
    pose = lambda X, w: np.einsum('rcb,pbij,rcj->prci', w, RR, X, optimize=True) + np.einsum('rcb,pbi->prci', w, TT); rest = lambda V, W: first(ps.rest(V.reshape(-1, 3), W.reshape(-1, nb))).reshape(NR, C, 3) * 100; X0 = rest(V0, full(w0)); Y0 = pose(X0, w0)
    # wanted course of every column in every pose
    kap = 1 - smooth01(V0[0, :, 2], *LOW)
    for _ in range(2): kap = (np.roll(kap, 1) + 2 * kap + np.roll(kap, -1)) / 4
    be = np.radians(LEAN); tg = nz(np.roll(X0[1], -1, 0) - np.roll(X0[1], 1, 0)); up = np.array([0, 1., 0]) - tg[:, 1:2] * tg; d0 = nz(kap[:, None] * (np.cos(be) * up + np.sin(be) * np.array([1., 0, 0])) + (1 - kap)[:, None] * nz(X0[K] - X0[1])); d1 = nz(X0[K] - X0[min(K + 3, NR - 1)]); turn = lambda w, d: nz(np.einsum('cb,pbij,cj->pci', w, RR, d, optimize=True)); D0, D1 = turn(w0[1], d0), turn(w0[K], d1)
    P0, P3 = Y0[:, 1], Y0[:, K]; L = np.linalg.norm(P3 - P0, axis=-1); h0, h1 = [np.minimum(b * L[0], BOW[2] * L)[..., None] for b in BOW[:2]]; s = np.linspace(0, 1, 81)[:, None, None, None]; B = (1 - s) ** 3 * P0 + 3 * (1 - s) ** 2 * s * (P0 + D0 * h0) + 3 * (1 - s) * s * s * (P3 + D1 * h1) + s ** 3 * P3; l = np.concatenate([np.zeros((1, NP, C)), np.cumsum(np.linalg.norm(np.diff(B, axis=0), axis=-1), 0)]); f = np.arange(K) / (K - 1); Bz = np.zeros((NP, K, C, 3))
    for p in range(NP):
        for c in range(C):
            for a in range(3): Bz[p, :, c, a] = np.interp(f * l[-1, p, c], l[:, p, c], B[:, p, c, a])
    k = kap[None, None, :, None]; G = Y0.copy(); G[:, 1:K + 1] = k * Bz + (1 - k) * Y0[:, 1:K + 1]; om = (1 - kap) + kap * (HIDDEN + (1 - HIDDEN) * smooth01(L / L[0], .45, .8)); om = om[:, None, :, None]; lap = np.roll(Y0, 1, 2) - 2 * Y0 + np.roll(Y0, -1, 2); lap[:, :K] *= 1 - k; top = K + 3; free = np.arange(2, K); nf = len(free); sr, sc, lw = SMOOTH[0], SMOOTH[1], SMOOTH[2] * NP; cut = nf * C * 3
    soft = lambda th: (lambda e: e / e.sum(-1, keepdims=True))(np.exp(th - th.max(-1, keepdims=True)))
    def energy(z):
        X = X0[:top].copy(); X[free] = z[:cut].reshape(nf, C, 3); wf = soft(z[cut:].reshape(nf, C, NB)); w = w0[:top].copy(); w[free] = wf; Z = np.einsum('pbij,rcj->prcbi', RR, X, optimize=True) + TT[:, None, None]; Y = np.einsum('rcb,prcbi->prci', w, Z); d = (Y - G[:, :top]) * om; E = (d * d).sum(); g = 2 * d * om
        a = Y[:, :-2] - 2 * Y[:, 1:-1] + Y[:, 2:]; E += sr * (a * a).sum(); q = 2 * sr * a; g[:, :-2] += q; g[:, 1:-1] -= 2 * q; g[:, 2:] += q; a = np.roll(Y, 1, 2) - 2 * Y + np.roll(Y, -1, 2) - lap[:, :top]; E += sc * (a * a).sum(); q = 2 * sc * a; g += np.roll(q, -1, 2) - 2 * q + np.roll(q, 1, 2)
        gw = np.zeros_like(w); a = w[:-2] - 2 * w[1:-1] + w[2:]; E += lw * (a * a).sum(); q = 2 * lw * a; gw[:-2] += q; gw[1:-1] -= 2 * q; gw[2:] += q; a = np.roll(w, -1, 1) - w; E += lw * .3 * (a * a).sum(); q = .6 * lw * a; gw += np.roll(q, 1, 1) - q
        gx = np.einsum('rcb,pbij,prci->rcj', wf, RR, g[:, free], optimize=True); gw = gw[free] + np.einsum('prci,prcbi->rcb', g[:, free], Z[:, free], optimize=True); return E, np.r_[gx.ravel(), (wf * (gw - (wf * gw).sum(-1, keepdims=True))).ravel()]
    r = minimize(energy, np.r_[G[0][free].ravel(), np.log(np.maximum(w0[free], 1e-3)).ravel()], jac=True, method='L-BFGS-B', options=dict(maxiter=260, maxcor=20)); X = X0.copy(); X[free] = r.x[:cut].reshape(nf, C, 3); w = w0.copy(); w[free] = soft(r.x[cut:].reshape(nf, C, NB))
    V = ps.to_model(first(ps.lbs(X.reshape(-1, 3) / 100, full(w).reshape(-1, nb), ps.apose()))); W = limit.four(V, full(w).reshape(-1, nb), lam=1e-4); return rest(V, W), W.reshape(NR, C, nb), kap
