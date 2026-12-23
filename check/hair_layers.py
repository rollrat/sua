"""Does the dark inside of the hair show through the outer locks?
python hair_layers.py [uniform|inner] [pose ...] [--model model.pkl]          default: all poses; loops every .25 s; the first line is the modelled shape
From nine directions around her (level, every 40 degrees) parallel rays 2.5 mm apart look at the hair.  Counted is a ray that meets an inner layer first although an outer lock, seen from its outside, lies less than 3 cm behind: there the inner layer has come through.
per pose: area in cm2 from the worst direction, how far it stands out in front of the outer lock along the view (mm, median / 90 %), then the densest patch: its area, its centre now (viewer cm) and as modelled (model cm: x left, y back, z up), the bones that carry the inner and the outer layer there"""
import sys, os, pickle, collections, numpy as np
from scipy.spatial import cKDTree
HERE = os.path.dirname(os.path.abspath(__file__)) + '/'; V3 = os.path.dirname(HERE[:-1]) + '/'; sys.path[:0] = [HERE, V3 + 'src']
import pose as ps, rig, bvh, stretch as st
STEP = .25
class Hair:
    def __init__(s, p):
        s.p = p; q = np.array([i for i, f in enumerate(p.F) for _ in range(len(f) - 2)]); s.T = np.array([(f[0], f[i], f[i + 1]) for f in p.F for i in range(1, len(f) - 1)]); g = np.asarray(p.k['grp'])[q]; s.grp = [f"{a['group']}/{a['side']}" for a in p.k['A']]; s.g = g
        s.inside = np.array([a['side'] == 'inner' or a['group'] == 'under' for a in p.k['A']])[g]; s.io = np.nonzero(~s.inside)[0]; X = s.view(np.asarray(p.V, float)); s.all, s.out = bvh.Tree(X, s.T), bvh.Tree(X, s.T[s.io]); s.C0 = np.asarray(p.V)[s.T].mean(1)
    view = staticmethod(lambda V: np.ascontiguousarray(np.stack([V[:, 0], V[:, 2], -V[:, 1]], 1)))
    def look(s, X, dirs=range(0, 360, 40)):
        """worst direction: (area cm2, distances cm, triangles of the inner layer, triangles of the outer lock behind, direction)"""
        T = s.T; s.all.fit(X); s.out.fit(X); n = np.cross(X[T[:, 1]] - X[T[:, 0]], X[T[:, 2]] - X[T[:, 0]]); best = (0., np.zeros(0), np.zeros(0, int), np.zeros(0, int), 0)
        for a in dirs:
            c, z = np.cos(np.radians(a)), np.sin(np.radians(a)); d, r = -np.array([z, 0, c]), np.array([c, 0, -z]); x = X @ r; gx, gy = np.meshgrid(np.arange(x.min(), x.max(), STEP), np.arange(X[:, 1].min(), 145., STEP)); P = gx.ravel()[:, None] * r + gy.ravel()[:, None] * (0, 1, 0) - 60. * d; t, h = s.all.ray(P, np.repeat(d[None], len(P), 0), 200., True); k = np.nonzero(h >= 0)[0]; k = k[s.inside[h[k]]]
            if not len(k): continue
            t2, h2 = s.out.ray(P[k] + d * (t[k, None] + 1e-3), np.repeat(d[None], len(k), 0), 3., True); ok = h2 >= 0; ok[ok] &= (n[s.io[h2[ok]]] @ d) < 0
            if ok.sum() * STEP ** 2 > best[0]: best = (float(ok.sum() * STEP ** 2), t2[ok], h[k[ok]], s.io[h2[ok]], a)
        return best
def run(wear='uniform', poses=None, fn=None):
    L = pickle.load(open(fn or V3 + f"tmp/quick_{os.environ.get('VIEW', 'viewer')}/model.pkl", 'rb')); B = rig.skeleton(); D = rig.all_weights(L, verbose=False); p = next(p for p in L if p.name == 'hair'); s = st.Part(p, D['hair'], B); H = Hair(p); nm = [b['name'] for b in B]; top = np.array(nm)[s.J[:, 0]]; most = lambda t: ' '.join(k for k, _ in collections.Counter(top[H.T[t]].ravel()).most_common(2)); out = []
    F = [(wear, 'modelled', None, None)] + [f for f in st.page(B) if f[0] == wear and (not poses or f[1].split('@')[0] in poses)]
    for _, n, R, T in F:
        X = H.view(np.asarray(p.V, float)) if R is None else np.ascontiguousarray(s.pose(R, T) * 100); a, d, i, o, w = H.look(X); out.append((n, a))
        if a < .5: print(f'{n:14s} {a:5.1f} cm2'); continue
        C = X[H.T].mean(1); t = cKDTree(C[i]); m = t.query_ball_point(C[i], 4., return_length=True); k = np.array(t.query_ball_point(C[i[int(np.argmax(m))]], 5.)); print(f"{n:14s} {a:5.1f} cm2 {np.median(d) * 10:5.1f} /{np.quantile(d, .9) * 10:5.1f} mm  from {w:3d} deg   densest {len(k) * STEP ** 2:4.1f} cm2 at {np.round(np.median(C[i[k]], 0), 1).tolist()} modelled {np.round(np.median(H.C0[i[k]], 0), 1).tolist()}  {collections.Counter(H.grp[g] for g in H.g[i[k]]).most_common(1)[0][0]} on {most(i[k])}, outer on {most(o[k])}", flush=True)
    return out
if __name__ == '__main__':
    a = sys.argv[1:]; fn = a.pop(a.index('--model') + 1) if '--model' in a else None; a = [x for x in a if x != '--model']; w = a.pop(0) if a and a[0] in ('uniform', 'inner') else 'uniform'; run(w, a, fn)
