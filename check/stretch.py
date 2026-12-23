"""How far is the texture pulled apart when she moves?
python stretch.py [model.pkl] [part ...] [--page]          default model: the one of the quick build of this viewer (VIEW)
Per triangle the singular values of (place in space / place on the pattern in cm), divided by the median of the piece in the modelled pose: 1 = as drawn, 2 = drawn pattern twice as long.
model, T : in the pose of modelling and in the T pose;  worst poses: the 24 stills and their mirror images, hair and skirt at rest;  --page adds the poses as the viewer shows them (arms laid on the clothes, skirt and hair settled, loops)
three numbers each: share of the area pulled more than 1.6x, more than 2.2x (percent), largest pull (99.5 % of the triangles stay below it)
moved: the same worst pose against the modelled shape instead of the pattern, so only what the movement adds.  at: middle of the area beyond 1.6x, modelling pose, cm"""
import sys, os, pickle, json, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)) + '/'; V3 = os.path.dirname(HERE[:-1]) + '/'; sys.path[:0] = [HERE, V3 + 'src']
import pose as ps, rig, limit, model as md
def tri(F): return np.array([(f[0], f[i], f[i + 1]) for f in F for i in range(1, len(f) - 1)]), np.array([(q, 0, i, i + 1) for q, f in enumerate(F) for i in range(1, len(f) - 1)])
def inv2(d): det = d[:, 0, 0] * d[:, 1, 1] - d[:, 0, 1] * d[:, 1, 0]; ok = np.abs(det) > 1e-7; q = np.where(ok, det, 1.); return np.stack([np.stack([d[:, 1, 1], -d[:, 0, 1]], 1), np.stack([-d[:, 1, 0], d[:, 0, 0]], 1)], 1) / q[:, None, None], ok
def edges(X, T): return np.stack([X[T[:, 1]] - X[T[:, 0]], X[T[:, 2]] - X[T[:, 0]]], 2)
def large(e, di, ok):
    """larger singular value of e di"""
    J = e @ di; a, b, c = (J[:, :, 0] ** 2).sum(1), (J[:, :, 1] ** 2).sum(1), (J[:, :, 0] * J[:, :, 1]).sum(1); return np.where(ok, np.sqrt((a + b) / 2 + np.sqrt(((a - b) / 2) ** 2 + c ** 2)), np.nan)
class Part:
    def __init__(s, p, W, B):
        s.p = p; s.name = p.name; s.T, q = tri(p.F); Q = np.array([np.asarray(p.uv[a])[[i, j, k]] for a, i, j, k in q], float); s.di, s.ok = inv2(np.stack([Q[:, 1] - Q[:, 0], Q[:, 2] - Q[:, 0]], 2)); V = np.asarray(p.V, float); s.V = V; s.area = np.linalg.norm(np.cross(V[s.T[:, 1]] - V[s.T[:, 0]], V[s.T[:, 2]] - V[s.T[:, 0]]), axis=1) / 2; s.C = V[s.T].mean(1)
        e = edges(V, s.T); x = e[:, :, 0] / np.maximum(np.linalg.norm(e[:, :, 0], axis=1), 1e-9)[:, None]; n = np.cross(e[:, :, 0], e[:, :, 1]); n /= np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]; y = np.cross(n, x); F2 = np.stack([(e * x[:, :, None]).sum(1), (e * y[:, :, None]).sum(1)], 1); s.fi, s.fo = inv2(F2)          # the triangle laid flat as it was modelled
        s.J = np.argsort(-W, 1)[:, :4]; s.W = np.take_along_axis(W, s.J, 1); s.X = ps.rest(V, W, B); s.m0 = large(e, s.di, s.ok); s.med = np.nanmedian(s.m0)
    def pose(s, R, T): return (np.einsum('vkij,vj->vki', R[s.J], s.X) * s.W[:, :, None]).sum(1) + (T[s.J] * s.W[:, :, None]).sum(1)
    def of(s, v): k = np.isfinite(v); a = s.area[k] / s.area[k].sum(); v = v[k]; return round(100 * float(a[v > 1.6].sum()), 1), round(100 * float(a[v > 2.2].sum()), 1), round(float(np.quantile(v, .995)), 1)
    def pull(s, X): return large(edges(X * 100, s.T), s.di, s.ok) / s.med
    def moved(s, X): return large(edges(X * 100, s.T), s.fi, s.fo)
def page(B):
    """[(outfit, label, R, T)] of all stills and loops, from the page"""
    import vrm; m = vrm.Model(); F = vrm.dump(m); ix = [m.ix[b['name']] for b in B]; H = m.head[ix]; return [(w, n, M[ix][:, :, :3], M[ix][:, :, 3] - np.einsum('bij,bj->bi', M[ix][:, :, :3], H)) for w in F for n, M in F[w]]
def run(fn, want=(), pg=False):
    L = pickle.load(open(fn, 'rb')); B = rig.skeleton(); D = rig.all_weights(L, verbose=False); R, T = limit.matrices(B); nm = [n for n, *_ in ps.frames(loops=False)]; nm = (nm + [n + '~' for n in nm])[:len(R)]; assert len(nm) == len(R), (len(nm), len(R)); PG = page(B) if pg else []; out = []
    f = lambda t: '%4.1f %4.1f %4.1f' % t; print(f"{'piece':12s} {'cm2':>5s} | {'model':^14s} | {'T pose':^14s} | {'worst poses: >1.6x  >2.2x  largest':^66s} | moved          | at" + (f" | {'in the viewer':^40s}" if pg else ''))
    for p in L:
        if p.src or p.atlas not in ('cloth', 'skin', 'hair') or (want and p.name not in want): continue
        s = Part(p, D[p.name], B); r = []
        for i in range(len(R)): X = s.pose(R[i], T[i]); v = s.pull(X); r.append((s.of(v), nm[i], X, v))
        r.sort(key=lambda z: (-z[0][0], -z[0][2])); X, v = r[0][2:]; k = v > 1.6; at = (s.C[k] * s.area[k, None]).sum(0) / s.area[k].sum() if k.any() else None; g = []
        for w, n, Rp, Tp in PG:
            if md.outfit(p.name) in ('both', w): g.append((s.of(s.pull(s.pose(Rp, Tp))), n if md.outfit(p.name) != 'both' else f'{n} {w}'))
        g.sort(key=lambda z: (-z[0][0], -z[0][2])); out.append((p.name, r, g)); print(f"{p.name:12s} {s.area.sum():5.0f} | {f(s.of(s.m0 / s.med))} | {f(s.of(s.pull(s.X)))} | " + '  '.join(f'{n:9s}{f(t)}' for t, n, *_ in r[:3]).ljust(66) + f" | {f(s.of(s.moved(X)))} | {np.round(at, 1).tolist() if at is not None else '-'}" + (' | ' + '  '.join(f'{n}: {f(t)}' for t, n in g[:3]) if g else ''), flush=True)
    return out
if __name__ == '__main__':
    a = [x for x in sys.argv[1:] if not x.startswith('--')]; fn = next((x for x in a if x.endswith('.pkl')), V3 + f"tmp/quick_{os.environ.get('VIEW', 'viewer')}/model.pkl"); run(fn, [x for x in a if not x.endswith('.pkl')], '--page' in sys.argv)
