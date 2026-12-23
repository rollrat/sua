"""UV charts: where to cut a tube open, and unwrapping with Blender (as a python module); coordinates come back in cm"""
import numpy as np
from scipy import sparse
from scipy.sparse.csgraph import dijkstra
from lib.core import *
def _edges(F):
    E = {}
    for i, f in enumerate(F):
        for a, b in zip(f, f[1:] + f[:1]): E.setdefault((min(a, b), max(a, b)), []).append(i)
    return E
def tidy(F, ch, it=6):
    """small teeth along the border between two charts are given to the neighbour"""
    E = _edges(F); nb = [[] for _ in F]; [(nb[v[0]].append(v[1]), nb[v[1]].append(v[0])) for v in E.values() if len(v) == 2]; ch = np.array(ch)
    for _ in range(it):
        new = ch.copy()
        for i, n in enumerate(nb):
            if n: v, c = np.unique(ch[n], return_counts=True); k = np.argmax(c); new[i] = v[k] if c[k] * 2 > len(n) and v[k] != ch[i] and c[k] >= 3 else ch[i]
        if (new == ch).all(): break
        ch = new
    return ch
def tube_cut(V, F, axis, d):
    """edges of a path from one border loop to the other, along the side of the tube that faces d (seen from its axis)"""
    from body import loops
    from scipy.sparse.csgraph import connected_components; E = np.array(list(_edges(F))); lab = connected_components(sparse.csr_matrix((np.ones(len(E)), (E[:, 0], E[:, 1])), shape=(len(V),) * 2), directed=False)[1]; l = sorted(loops(F), key=len, reverse=True); by = {}; [by.setdefault(lab[q[0]], []).append(q) for q in l]; l = next(q for q in by.values() if len(q) > 1)[:2]
    m = (V[E[:, 0]] + V[E[:, 1]]) / 2; o = normalize(m - axis(m)); w = np.linalg.norm(V[E[:, 0]] - V[E[:, 1]], axis=1) * (1 + 12 * (1 - o @ d)); n = len(V); G = sparse.csr_matrix((np.r_[w, w], (np.r_[E[:, 0], E[:, 1]], np.r_[E[:, 1], E[:, 0]])), shape=(n, n)); s = l[0]; off = lambda q: 30 * (1 - normalize(V[q] - axis(V[q])) @ d); dist, pre = dijkstra(G, indices=s, return_predecessors=True); tot = dist[:, l[1]] + off(s)[:, None] + off(l[1])[None]; i, j = np.unravel_index(np.argmin(tot), tot.shape); a = int(l[1][j]); out = []
    while a != s[i]: b = int(pre[i, a]); out.append((min(a, b), max(a, b))); a = b
    return out
def unwrap(V, F, chart, cut, it=60):
    """per corner uv (cm; every chart at the true size of its surface)"""
    import bpy, bmesh
    bpy.ops.wm.read_factory_settings(use_empty=True); me = bpy.data.meshes.new('m'); me.from_pydata(V.tolist(), [], [list(f) for f in F]); ob = bpy.data.objects.new('m', me); bpy.context.collection.objects.link(ob); bpy.context.view_layer.objects.active = ob; ob.select_set(True); me.uv_layers.new(name='uv'); cs = set(cut); E = _edges(F); seam = {e for e, f in E.items() if len(f) == 2 and chart[f[0]] != chart[f[1]]} | cs
    for e in me.edges: e.use_seam = (min(e.vertices), max(e.vertices)) in seam
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.select_all(action='SELECT')
    try: bpy.ops.uv.unwrap(method='MINIMUM_STRETCH', fill_holes=False, correct_aspect=False, margin=0., iterations=it)
    except Exception as e: print('minimum stretch not available:', e); bpy.ops.uv.unwrap(method='ANGLE_BASED', fill_holes=False, correct_aspect=False, margin=0.)
    bpy.ops.object.mode_set(mode='OBJECT'); U = np.zeros((len(me.loops), 2)); me.uv_layers['uv'].data.foreach_get('uv', U.ravel()) if False else None; buf = np.zeros(len(me.loops) * 2, np.float32); me.uv_layers['uv'].data.foreach_get('uv', buf); U = buf.reshape(-1, 2).astype(float); uv = []; k = 0
    for f in F: uv.append(U[k:k + len(f)].copy()); k += len(f)
    a2 = lambda u: (np.dot(u[:, 0], np.roll(u[:, 1], -1)) - np.dot(u[:, 1], np.roll(u[:, 0], -1))) / 2; a3 = lambda p: sum(np.linalg.norm(np.cross(p[i] - p[0], p[i + 1] - p[0])) / 2 for i in range(1, len(p) - 1)); isl = islands(F, seam)
    for c in np.unique(isl):
        m = np.nonzero(isl == c)[0]; s2 = np.array([a2(uv[i]) for i in m]); s3 = np.array([a3(V[list(F[i])]) for i in m]); g = (s3.sum() / max(np.abs(s2).sum(), 1e-12)) ** .5; sg = np.sign(s2.sum())
        for i in m: uv[i] = uv[i] * (g, g) if sg > 0 else uv[i] * (-g, g)
        r = np.abs(s2) * g * g / np.maximum(s3, 1e-12); print('chart %d: %d faces, turned over %d, area ratio 2%%-98%% %.2f-%.2f' % (c, len(m), int((s2 * sg <= 0).sum()), *np.percentile(r, (2, 98))))
    return uv, isl
def islands(F, seam):
    E = _edges(F); p = list(range(len(F)))
    def find(a):
        while p[a] != a: p[a] = p[p[a]]; a = p[a]
        return a
    for e, f in E.items():
        if len(f) == 2 and e not in seam: p[find(f[0])] = find(f[1])
    r = np.array([find(i) for i in range(len(F))]); return np.unique(r, return_inverse=True)[1]
