"""Closest points and rays on triangle meshes that move: a tree is built once on the mesh at rest and only refitted in every pose (numba)."""
import numpy as np, math
from numba import njit, prange
@njit(cache=True)
def _order(C, k):
    n = len(C); o = np.arange(n); nl = 1 << k; st = np.zeros(nl + 1, np.int64)
    for i in range(nl + 1): st[i] = i * n // nl
    step = nl
    while step > 1:          # split every range in the middle of its longest side
        for a in range(0, nl, step):
            i, j = st[a], st[a + step]; q = o[i:j]
            if j - i < 2: continue
            best = -1.; ax = 0
            for d in range(3):
                c = C[q, d]; e = c.max() - c.min()
                if e > best: best = e; ax = d
            o[i:j] = q[np.argsort(C[q, ax])]
        step //= 2
    return o, st
@njit(cache=True)
def _refit(V, T, st, k, lo, hi):
    nl = 1 << k; f = nl - 1
    for i in range(nl):
        for d in range(3): lo[f + i, d] = 1e30; hi[f + i, d] = -1e30
        for t in range(st[i], st[i + 1]):
            for c in range(3):
                for d in range(3):
                    x = V[T[t, c], d]
                    if x < lo[f + i, d]: lo[f + i, d] = x
                    if x > hi[f + i, d]: hi[f + i, d] = x
    for i in range(f - 1, -1, -1):
        for d in range(3): lo[i, d] = min(lo[2 * i + 1, d], lo[2 * i + 2, d]); hi[i, d] = max(hi[2 * i + 1, d], hi[2 * i + 2, d])
@njit(cache=True)
def _closest(p, a, b, c):
    """barycentric coordinates of the point of a triangle closest to p"""
    ab = b - a; ac = c - a; ap = p - a; d1 = ab @ ap; d2 = ac @ ap
    if d1 <= 0 and d2 <= 0: return 1., 0., 0.
    bp = p - b; d3 = ab @ bp; d4 = ac @ bp
    if d3 >= 0 and d4 <= d3: return 0., 1., 0.
    vc = d1 * d4 - d3 * d2
    if vc <= 0 and d1 >= 0 and d3 <= 0: v = d1 / (d1 - d3 + 1e-30); return 1. - v, v, 0.
    cp = p - c; d5 = ab @ cp; d6 = ac @ cp
    if d6 >= 0 and d5 <= d6: return 0., 0., 1.
    vb = d5 * d2 - d1 * d6
    if vb <= 0 and d2 >= 0 and d6 <= 0: w = d2 / (d2 - d6 + 1e-30); return 1. - w, 0., w
    va = d3 * d6 - d5 * d4
    if va <= 0 and (d4 - d3) >= 0 and (d5 - d6) >= 0: w = (d4 - d3) / ((d4 - d3) + (d5 - d6) + 1e-30); return 0., 1. - w, w
    s = 1. / (va + vb + vc + 1e-30); return 1. - (vb + vc) * s, vb * s, vc * s
@njit(cache=True)
def _box(p, lo, hi, i):
    d = 0.
    for k in range(3):
        e = lo[i, k] - p[k]
        if e < 0: e = p[k] - hi[i, k]
        if e > 0: d += e * e
    return d
@njit(cache=True, parallel=True)
def _nearest(P, V, T, st, k, lo, hi, dmax):
    n = len(P); D = np.full(n, 1e30); I = np.full(n, -1); B = np.zeros((n, 3)); f = (1 << k) - 1
    for q in prange(n):
        p = P[q]; best = dmax * dmax; s = np.empty(64, np.int64); m = 1; s[0] = 0
        while m:
            m -= 1; i = s[m]
            if _box(p, lo, hi, i) >= best: continue
            if i >= f:
                for t in range(st[i - f], st[i - f + 1]):
                    a, b, c = V[T[t, 0]], V[T[t, 1]], V[T[t, 2]]; u, v, w = _closest(p, a, b, c); d = 0.
                    for x in range(3): e = p[x] - (u * a[x] + v * b[x] + w * c[x]); d += e * e
                    if d < best: best = d; I[q] = t; B[q, 0] = u; B[q, 1] = v; B[q, 2] = w
            else:
                l, r = 2 * i + 1, 2 * i + 2
                if _box(p, lo, hi, l) < _box(p, lo, hi, r): s[m] = r; s[m + 1] = l
                else: s[m] = l; s[m + 1] = r
                m += 2
        if I[q] >= 0: D[q] = math.sqrt(best)
    return D, I, B
@njit(cache=True, parallel=True)
def _ray(P, N, V, T, st, k, lo, hi, tmax, first):
    """distance to the first hit (first) or to any hit, inf: none; and the triangle"""
    n = len(P); D = np.full(n, np.inf); I = np.full(n, -1); f = (1 << k) - 1
    for q in prange(n):
        p = P[q]; r = N[q]; best = tmax; s = np.empty(64, np.int64); m = 1; s[0] = 0; iv = np.empty(3)
        for x in range(3): iv[x] = 1. / r[x] if abs(r[x]) > 1e-12 else 1e12
        while m:
            m -= 1; i = s[m]; t0 = 0.; t1 = best
            for x in range(3):
                a = (lo[i, x] - p[x]) * iv[x]; b = (hi[i, x] - p[x]) * iv[x]
                if a > b: a, b = b, a
                if a > t0: t0 = a
                if b < t1: t1 = b
            if t0 > t1: continue
            if i >= f:
                for t in range(st[i - f], st[i - f + 1]):
                    a = V[T[t, 0]]; e1 = V[T[t, 1]] - a; e2 = V[T[t, 2]] - a; h = np.cross(r, e2); det = e1 @ h
                    if abs(det) < 1e-16: continue
                    g = p - a; u = (g @ h) / det
                    if u < -1e-9 or u > 1 + 1e-9: continue
                    c = np.cross(g, e1); v = (r @ c) / det
                    if v < -1e-9 or u + v > 1 + 1e-9: continue
                    w = (e2 @ c) / det
                    if 0 <= w < best:
                        best = w; I[q] = t
                        if not first: m = 0; break
            else: s[m] = 2 * i + 1; s[m + 1] = 2 * i + 2; m += 2
        if I[q] >= 0: D[q] = best
    return D, I
class Tree:
    """T: triangles into the vertex array that is passed to fit()"""
    def __init__(s, V, T):
        s.k = max(0, math.ceil(math.log2(max(len(T), 1) / 4))); o, s.st = _order(V[T].mean(1), s.k); s.o = o; s.T = np.ascontiguousarray(T[o]).astype(np.int64); n = (2 << s.k) - 1; s.lo, s.hi = np.zeros((n, 3)), np.zeros((n, 3)); s.fit(V)
    def fit(s, V): s.V = np.ascontiguousarray(V, float); _refit(s.V, s.T, s.st, s.k, s.lo, s.hi); return s
    def nearest(s, P, dmax=1e9):
        """distance, triangle (-1: nothing within dmax), barycentric coordinates"""
        D, I, B = _nearest(np.ascontiguousarray(P, float), s.V, s.T, s.st, s.k, s.lo, s.hi, dmax); return D, np.where(I >= 0, s.o[I], -1), B
    def ray(s, P, N, tmax=1e9, first=False): D, I = _ray(np.ascontiguousarray(P, float), np.ascontiguousarray(N, float), s.V, s.T, s.st, s.k, s.lo, s.hi, tmax, first); return D, np.where(I >= 0, s.o[I], -1)
@njit(cache=True)
def winding(P, V, T):
    """how far a surface with openings encloses a point: 1 inside, 0 outside, about .5 in an opening"""
    o = np.zeros(len(P))
    for i in range(len(P)):
        p0, p1, p2 = P[i, 0], P[i, 1], P[i, 2]; s = 0.
        for t in range(len(T)):
            a, b, c = T[t, 0], T[t, 1], T[t, 2]; a0, a1, a2, b0, b1, b2, c0, c1, c2 = V[a, 0] - p0, V[a, 1] - p1, V[a, 2] - p2, V[b, 0] - p0, V[b, 1] - p1, V[b, 2] - p2, V[c, 0] - p0, V[c, 1] - p1, V[c, 2] - p2
            A, B, C = (a0 * a0 + a1 * a1 + a2 * a2) ** .5, (b0 * b0 + b1 * b1 + b2 * b2) ** .5, (c0 * c0 + c1 * c1 + c2 * c2) ** .5; d = a0 * (b1 * c2 - b2 * c1) - a1 * (b0 * c2 - b2 * c0) + a2 * (b0 * c1 - b1 * c0); e = A * B * C + (a0 * b0 + a1 * b1 + a2 * b2) * C + (b0 * c0 + b1 * c1 + b2 * c2) * A + (c0 * a0 + c1 * a1 + c2 * a2) * B; s += np.arctan2(d, e)
        o[i] = s / (2 * np.pi)
    return o
