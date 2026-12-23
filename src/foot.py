"""The bare left foot, seen with the sleeveless outfit.  Its upper end is the lower end of the leg piece (same points, normals and weights); under the loafers it is not there at all.
The base body ends in a smooth tip without toes, as socks and shoes need it.  Here the front is made anew: the 40 columns around the foot run on into five toes of 8 columns each, 4 above and 4 below.  Modelling pose, cm; the sole lies at z = SOLE."""
import numpy as np
from lib.core import *
import skel as sk, body as bd
SOLE = 1.30
# toe by toe, big toe first: middle of the root (x), middle of the tip (x), y of the tip, half width, height of the back at root and nail
TOES = [dict(x0=3.10, x1=3.34, y1=-10.95, a=.93, t0=3.16, t1=2.70), dict(x0=4.56, x1=4.70, y1=-10.66, a=.60, t0=3.00, t1=2.46), dict(x0=5.62, x1=5.64, y1=-10.14, a=.56, t0=2.88, t1=2.36), dict(x0=6.58, x1=6.46, y1=-9.46, a=.525, t0=2.76, t1=2.28), dict(x0=7.44, x1=7.14, y1=-8.62, a=.50, t0=2.60, t1=2.20)]
WEB = [-8.30, -8.75, -8.70, -8.20, -7.50, -7.05]          # y where the toes part: medial side of the big toe, the four gaps, lateral side of the little toe
FIX, ROWS = -4.6, 8          # rows behind this y stay as they are; number of new rows up to the toes
def raw():
    """faces of the base body below the leg piece: vertex ids, faces"""
    B = bd.base(); V, F = B['V'], B['F']; L, q = bd.parts_of(); return bd.sub(V, [F[i] for i in L[q == 'foot']], np.ones(len(V), bool))
def rows(V, F):
    """closed rows of 40 points around the front of the foot, from behind to the tip.  column 0 = medial side, 0..20 over the back of the foot, 20 = lateral side, 20..40 below"""
    nb, fa = {}, {}
    for i, f in enumerate(F):
        for a, b in zip(f, f[1:] + f[:1]): nb.setdefault(a, set()).add(b); nb.setdefault(b, set()).add(a); fa.setdefault(frozenset((a, b)), []).append(i)
    def loop(a, b):
        L = [a, b]
        while len(L) < 60:
            if len(nb[b]) != 4: return None
            bad = {v for i in fa[frozenset((a, b))] for v in F[i]}; c = [v for v in nb[b] if v != a and v not in bad]
            if len(c) != 1: return None
            if c[0] == L[0]: return L
            a, b = b, c[0]; L.append(b)
    N = vnormals(V, F); out, seen = [], set()
    for i in sorted((i for i in range(len(V)) if N[i, 2] > .6 and abs(V[i, 0] - 5.2) < .35 and V[i, 1] < .4), key=lambda i: -V[i, 1]):
        if i in seen: continue
        L = next((l for b in nb[i] if V[b, 0] > V[i, 0] and abs(V[b, 0] - V[i, 0]) > abs(V[b, 1] - V[i, 1]) for l in [loop(i, b)] if l), None)
        if L and len(L) == 40: seen |= set(L); out.append(L)
    k = int(np.argmin([V[v, 0] for v in out[len(out) // 2]])); m = out[len(out) // 2][k]; R = []          # the medial column of the middle row, followed through all rows
    for L in out: R.append(L)
    c = len(out) // 2; R[c] = R[c][k:] + R[c][:k]
    for step in (1, -1):
        i = c
        while 0 <= i + step < len(R): j = next(q for q, v in enumerate(R[i + step]) if v in nb[R[i][0]]); R[i + step] = R[i + step][j:] + R[i + step][:j]; i += step
    return np.array([L if V[L[10], 2] > V[L[30], 2] else [L[0]] + L[:0:-1] for L in R])
def toe(p, w0, w1):
    """rings of one toe, 8 points each: medial side, 3 above, lateral side, 3 below; and the point at its tip.  a rounded box that ends in half an ellipsoid"""
    y0 = (w0 + w1) / 2; L = y0 - p['y1']; r = p['a'] * 1.05 / L; body = np.linspace(.06, 1 - r, 4); out = []; K = np.sin(np.pi / 4) ** .80
    for i, (u, f) in enumerate([(u, 1.) for u in body] + [(1 - r + r * np.sin(np.radians(q)), np.cos(np.radians(q)) ** .92) for q in (27, 52, 74)]):
        x = p['x0'] + (p['x1'] - p['x0']) * u ** 1.3; y = y0 - L * u; s = (w1 - w0) / 2 * (1 - u) ** 1.6; w = p['a'] * f * np.interp(u, [0, .30, .55, 1.], [1., .955, .985, 1.]); v = np.clip((u - .05) / .72, 0, 1); zt = p['t0'] + (p['t1'] - p['t0']) * v ** .8; zl = SOLE + np.interp(u, [0., .25, .55, .8, 1.], [.40, .26, .04, .0, .10]); zc = zl + (zt - zl) * .44; zt, zl = zc + (zt - zc) * f, zc + (zl - zc) * f ** .8
        q = lambda c, e, z: (x + w * c, y + s * c - .10 * (1 - abs(c)) * (i < 4), z); out.append([q(-1, 0, zc), q(-K, 0, zc + (zt - zc) * K), q(0, 0, zt), q(K, 0, zc + (zt - zc) * K), q(1, 0, zc), q(K, 0, zc + (zl - zc) * K), q(0, 0, zl), q(-K, 0, zc + (zl - zc) * K)])
    e = np.array(out[-1]).mean(0); return np.array(out), np.array([p['x1'], p['y1'], e[2]])
def shape():
    """V, F (kept faces of the base), G (new faces), chart of the new faces (0 above, 1 sole), W, toe (index per vertex, -1 elsewhere), ids of the kept points in the base, their number"""
    from scipy.spatial import cKDTree
    B = bd.base(); ids, F = raw(); V, W = B['V'][ids], B['W'][ids]; R = rows(V, F); S = V[R]; r0 = int(np.nonzero(S[:, 10, 1] > FIX)[0][-1]); n = len(V); ring = R[r0]; keep = set(int(v) for v in ring); front = set(int(v) for v in R[r0 + 1:].ravel()); q = list(front); adj = neighbours(F, n)
    while q:                                                                       # everything in front of row r0 goes
        for b in adj[q.pop()]:
            if b not in front and b not in keep: front.add(int(b)); q.append(int(b))
    Fk = [f for f in F if not any(v in front for v in f)]; T = [toe(p, WEB[i], WEB[i + 1]) for i, p in enumerate(TOES)]; P1 = np.zeros((40, 3))          # the last common row, just behind the toes
    for i, (g, _) in enumerate(T):
        for k in range(1, 4): P1[4 * i + k] = g[0][k] + (0, .32, .03); P1[40 - 4 * i - k] = g[0][8 - k] + (0, .32, .0)
    for i in range(1, 5): m = (T[i - 1][0][0][4] + T[i][0][0][0]) / 2; P1[4 * i] = (m[0], WEB[i] + .16, m[2] + .52); P1[40 - 4 * i] = (m[0], WEB[i] + .10, m[2] - .50)
    P1[0] = T[0][0][0][0] + (0, .34, 0); P1[20] = T[4][0][0][4] + (0, .34, 0)
    # the old surface as a map (row, column) -> point; every column runs from its place in row r0 to the place next to its toe
    jj, cc = np.meshgrid(np.arange(r0, len(R) - 1 + 1e-6, .1), np.arange(-4, 44, .1), indexing='ij')
    def surf(j, c): a = np.clip(np.floor(j).astype(int), 0, len(R) - 2); f = (j - a)[..., None]; c0 = np.floor(c).astype(int); g = (c - c0)[..., None]; at = lambda r, k: S[r, k % 40]; return (at(a, c0) * (1 - g) + at(a, c0 + 1) * g) * (1 - f) + (at(a + 1, c0) * (1 - g) + at(a + 1, c0 + 1) * g) * f
    Q = surf(jj, cc).reshape(-1, 3); jq, cq = jj.ravel(), cc.ravel(); end = np.zeros((40, 2))
    for c in range(40):
        lo, hi = (-3, 3) if c == 0 else (17, 23) if c == 20 else (0, 20) if c < 20 else (20, 40); m = (cq >= lo) & (cq <= hi); w = np.array([1., 1., .15 if c % 20 else 1.]); i = cKDTree(Q[m] * w).query(P1[c] * w)[1]; end[c] = jq[m][i], cq[m][i]
    X = [S[r0]]
    for k in range(1, ROWS + 1): t = k / (ROWS + 1.); e = t + (smooth01(t, 0., 1.) - t) * .5; c = np.arange(40); row = surf(r0 + (end[:, 0] - r0) * t, c + (end[:, 1] - c) * e); w = smooth01(t, .35, 1.08)[..., None] if np.ndim(t) else smooth01(np.array([t]), .35, 1.08); X.append(row * (1 - w) + P1 * w)
    X.append(P1); X = np.array(X); nv = [V]; idx = [ring]; at = n; tag = [np.full(n + 40 * (len(X) - 1), -1)]
    for r in X[1:]: idx.append(np.arange(at, at + 40)); at += 40; nv.append(r)
    G, ch = [], []; add = lambda f, c: (G.append(tuple(int(v) for v in f[::-1])), ch.append(int(c)))
    for a, b in zip(idx, idx[1:]):
        for c in range(40): add((a[c], a[(c + 1) % 40], b[(c + 1) % 40], b[c]), c >= 20)
    e = idx[-1]
    for i, (g, tip) in enumerate(T):
        loop = [e[(4 * i + k) % 40] for k in range(5)] + [e[(40 - 4 * i - 4 + k) % 40] for k in range(5)]          # medial .. lateral above, lateral .. medial below
        ri = [np.arange(at + 8 * r, at + 8 * r + 8) for r in range(len(g))]; at += 8 * len(g); nv += [g.reshape(-1, 3), tip[None]]; tp = at; at += 1; tag.append(np.full(8 * len(g) + 1, i)); a = ri[0]
        for k in range(4): add((loop[k], loop[k + 1], a[k + 1], a[k]), 0); add((loop[5 + k], loop[6 + k], a[(5 + k) % 8], a[4 + k]), 1)
        for a, b in zip(ri, ri[1:]): [add((a[k], a[(k + 1) % 8], b[(k + 1) % 8], b[k]), k >= 4) for k in range(8)]
        [add((ri[-1][k], ri[-1][k + 1], ri[-1][(k + 2) % 8], tp), k >= 4) for k in (0, 2, 4, 6)]
        if i: add((last[0], ri[0][0], last[1], last[2]), 0)
        last = (loop[4], loop[5], ri[0][4])
    V2 = np.concatenate(nv); tag = np.concatenate(tag); nm = B['names']; new = np.arange(n, len(V2)); L, q = bd.parts_of(); Wx, _, _ = bd.on_skin(V2[new], np.isin(np.arange(len(B['F'])), L[q == 'foot']), 'foot'); W2 = np.r_[W, Wx]; k = tag >= 0; W2[k] = 0; W2[k, nm.index('Toes_L')] = 1.
    # melt the new part into the old one; toes keep their shape
    M = nbr_all(Fk + G, len(V2)); mask = np.zeros(len(V2)); mask[n:n + 40 * ROWS] = 1.; mask[e] = .9; mask[k] = .12; mask[R[max(r0 - 2, 0):r0 + 1].ravel()] = .6; first = n + 40 * (ROWS + 1)
    for i, (g, _) in enumerate(T): j = first + i * (8 * len(g) + 1); mask[j:j + 8] = .85; mask[j + 8:j + 16] = .5          # the root of every toe
    V2 = bd.taubin(V2, M, 9, mask=mask); V2[n:, 2] = np.maximum(V2[n:, 2], SOLE); return V2, Fk, G, np.array(ch), W2, tag, ids, n
def nbr_all(F, n):
    from scipy import sparse
    e = {(min(a, b), max(a, b)) for f in F for a, b in zip(f, f[1:] + f[:1])}; e = np.array(sorted(e)); M = sparse.csr_matrix((np.ones(len(e) * 2), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), shape=(n, n)); return sparse.diags(1 / np.maximum(np.asarray(M.sum(1)).ravel(), 1)) @ M
def finer(V, Fk, G, ch, W, tag, first):
    """the toes and the last rows before them once more divided (Catmull-Clark), so they are round; faces next to them take in the points half way.  first: first point that belongs to the fine part"""
    D = [i for i, f in enumerate(G) if min(f) >= first]; R = [f for i, f in enumerate(G) if min(f) < first]; cr = [ch[i] for i, f in enumerate(G) if min(f) < first]; ids, f = bd.sub(V, [G[i] for i in D], np.ones(len(V), bool)); m = len(ids); M, Fa, par = catmull_clark(f, m); P = V[ids]; brd = bd.border(f); t = tag[ids]
    E = {}
    for (fi, k), q in zip(par, Fa): g = f[fi]; E[frozenset((g[k], g[(k + 1) % len(g)]))] = q[1]
    Q = P.copy()
    for _ in range(4): Q = Q + (P - (M @ Q)[:m]); Q[brd] = P[brd]          # the points of the coarse mesh stay where they are
    X = M @ Q; Y = M @ W[ids]; X[:m][brd] = P[brd]; Y[:m][brd] = W[ids][brd]; b = set(int(v) for v in brd); cnt = {}
    for g in f:
        for a, c in zip(g, g[1:] + g[:1]): cnt[frozenset((a, c))] = cnt.get(frozenset((a, c)), 0) + 1
    mid = {k: E[k] for k, c in cnt.items() if c == 1}; nxt = {}
    for k in mid: a, c = k; nxt.setdefault(a, []).append(c); nxt.setdefault(c, []).append(a)
    for k, e in mid.items():                                       # half way on a smooth curve through the row
        a, c = k; a0 = [v for v in nxt[a] if v != c][0]; c0 = [v for v in nxt[c] if v != a][0]; X[e] = (P[a] + P[c]) * .5625 - (P[a0] + P[c0]) * .0625; Y[e] = (W[ids][a] + W[ids][c]) / 2
    base = len(V); new = np.where(np.arange(len(X)) < m, 0, base + np.arange(len(X)) - m); new[:m] = ids; V2 = np.r_[V, X[m:]]; V2[ids] = X[:m]; W2 = np.r_[W, Y[m:]]; W2[ids] = Y[:m]; tp = np.full(len(X), -1); tp[:m] = t
    for (fi, k), q in zip(par, Fa): j = list(q[1:]); tp[j] = np.maximum(tp[j], max(t[list(f[fi])]))
    glob = {frozenset((int(ids[a]), int(ids[c]))): int(new[mid[frozenset((a, c))]]) for a, c in (tuple(k) for k in mid)}
    def take(g):
        for i, (a, c) in enumerate(zip(g, g[1:] + g[:1])):
            if frozenset((a, c)) in glob: return (glob[frozenset((a, c))],) + tuple(g[i + 1:]) + tuple(g[:i + 1])          # starts at the new point: no thin triangles
        return g
    return V2, [take(g) for g in Fk], [take(g) for g in R] + [tuple(int(new[v]) for v in q) for q in Fa], np.array(cr + [ch[D[fi]] for fi, k in par]), W2, np.r_[tag, tp[m:]]
def _piece():
    import uvcut; B = bd.base(); V, Fk, G, ch, W, tag, ids, n = shape(); V, Fk, G, ch, W, tag = finer(V, Fk, G, ch, W, tag, n + 40 * (ROWS - 2)); F = Fk + G; N = vnormals(V, F); old = np.r_[B['N'][ids], np.zeros((len(V) - n, 3))]; b = bd.border(F); b = b[(b < n) & (V[b, 2] > 10.)]; N[b] = old[b]
    use = np.unique(np.concatenate([np.array(f) for f in F])); m = np.full(len(V), -1); m[use] = np.arange(len(use)); F = [tuple(int(m[v]) for v in f) for f in F]; V, N, W, tag = V[use], N[use], W[use], tag[use]
    c = np.array([N[list(f)].mean(0) for f in F]); z = np.array([V[list(f), 2].mean() for f in F]); y = np.array([V[list(f), 1].mean() for f in F]); q = ((c[:, 2] < -.45) & (z < 3.5)).astype(int); q[len(Fk):] = ch; q = uvcut.tidy(F, q)
    cut = uvcut.tube_cut(V, [f for f, k in zip(F, q) if k == 0], lambda P: np.c_[np.full(len(P), 4.7), np.full(len(P), 3.5), P[:, 2]], np.array([0, 1., 0])); uv, q = uvcut.unwrap(V, F, q, cut); return dict(V=V, F=F, N=N, ids=use, uv=uv, chart=q, W=W / W.sum(1, keepdims=True), toe=tag, nails=nails(V, N, tag))
def nails(V, N, tag):
    """per toe: middle of the nail, direction of the toe, normal of its back, half width, half length"""
    out = []
    for i, p in enumerate(TOES):
        k = np.nonzero(tag == i)[0]; X = V[k]; ln = .40 if i == 0 else .27; wd = p['a'] * (.66 if i == 0 else .62); y = p['y1'] + .22 * p['a'] / .5 + ln; q = k[(np.abs(X[:, 1] - y) < .3) & (N[k, 2] > .6)]; j = q[np.argsort(np.linalg.norm(V[q, :2] - (np.interp(y, [p['y1'], WEB[i]], [p['x1'], p['x0']]), y), axis=1))[:6]]; back = normalize(N[j].mean(0)); d = np.array([(p['x1'] - p['x0']) * .5, p['y1'] - (WEB[i] + WEB[i + 1]) / 2, 0]); d = normalize(d - back * (d @ back)); out.append((V[j].mean(0), d, back, wd, ln))
    return out
def piece():
    import inspect; return cached('foot', _piece, ''.join(inspect.getsource(f) for f in (_piece, raw, rows, toe, shape, finer, nails)) + repr((TOES, WEB, FIX, ROWS, SOLE, bd.LEG0, round(float(bd.base()['V'].sum()), 2))))
