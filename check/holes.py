"""Looks into the sleeves of the uniform: how much of the opening shows something else than sleeve and arm.
python holes.py [--stills] [model.json pieces.npz]...      (default: the viewer's)
For every still and loop (every quarter second), both arms and 52 directions a person may look from, rays go through the opening; faces seen from behind are passed if they have no outline (lining), otherwise they show their dark outline."""
import sys, numpy as np, vrm, bvh, poke_vrm as pk, cloth
from vrm import norm
def look(model, F, say=6):
    P = [p for p in model.of('uniform') if p.mesh != 'Eye']; T, own, lin, o = [], [], [], 0
    for k, p in enumerate(P):
        T.append(p.T + o); o += len(p.V); b = pk.base(p.name); q = p.name.endswith('R'); own.append(np.full(len(p.T), (1 if b in ('sleeve', 'sleeve_in', 'arm') else 0) * (2 if q else 1))); lin.append((p.ids[p.T] // cloth.SNC >= cloth.SNR).any(1) if b == 'sleeve' else np.zeros(len(p.T), bool))
    T, own, lin = np.concatenate(T), np.concatenate(own), np.concatenate(lin); start = np.cumsum([0] + [len(p.V) for p in P]); tree = None; out = []; D = np.array([(np.sin(a) * np.cos(e), np.sin(e), np.cos(a) * np.cos(e)) for e in np.radians((-10, 0, 20, 40)) for a in np.radians(np.arange(0, 360, 360 / 13))]); B = np.array([(.7, .15, .15), (.35, .5, .15), (.35, .15, .5), (.1, .45, .45)])
    ring = {}
    for k, p in enumerate(P):
        if pk.base(p.name) == 'sleeve': i = {int(v): j for j, v in enumerate(p.ids)}; ring[p.name] = np.array([i[(cloth.SNR - 1) * cloth.SNC + c] for c in range(cloth.SNC)]) + start[k]
    for lab, M in F:
        X = np.concatenate([model.pose(p, M) * 100 for p in P]); tree = tree or bvh.Tree(X, T); tree.fit(X); n = norm(np.cross(X[T[:, 1]] - X[T[:, 0]], X[T[:, 2]] - X[T[:, 0]]))
        for s, name in ((1, 'sleeve'), (2, 'sleeveR')):
            R = X[ring[name]]; c = R.mean(0); Q = np.stack([np.repeat(c[None], len(R), 0), R, np.roll(R, -1, 0)], 1); a = np.cross(Q[:, 1] - Q[:, 0], Q[:, 2] - Q[:, 0]) / 2; ax = norm(a.sum(0)[None])[0]; inner = X[start[[p.name for p in P].index(name)]:][:cloth.SNC].mean(0); ax = ax if ax @ (c - inner) > 0 else -ax; p0 = np.einsum('kj,tjx->tkx', B, Q).reshape(-1, 3); ar = np.repeat(np.linalg.norm(a, axis=1) / 4, 4)
            for v in D[D @ ax > .2]:
                p = np.ascontiguousarray(p0 + v * .05); d, h = tree.ray(p, np.repeat(v[None], len(p), 0), 80., True); k = np.nonzero(h < 0)[0]
                if not len(k): continue
                q = p[k].copy(); bad = np.zeros(len(k), bool); act = np.arange(len(k)); what = np.full(len(k), -1)
                for _ in range(8):
                    d, h = tree.ray(q[act], np.repeat(-v[None], len(act), 0), 120., True); hit = h >= 0; back = hit & ((n[h] @ v) < 0); thro = back & lin[h]; end = ~thro; bad[act[end]] = ~hit[end] | back[end] | (own[h[end]] != s); what[act[end]] = h[end]; q[act[thro]] -= v * (d[thro, None] + 1e-3); act = act[thro]
                    if not len(act): break
                A = float((ar[k[bad]]).sum() * (v @ ax))
                if A > .03: w = what[bad]; w = w[w >= 0]; names = [P[int(np.searchsorted(start, T[t, 0], 'right')) - 1].name for t in w]; out.append((A, lab, name, int(round(np.degrees(np.arctan2(v[0], v[2])))) % 360, int(round(np.degrees(np.arcsin(v[1])))), max(set(names), key=names.count) if names else 'background', X[T[w]].mean((0, 1)).round(1).tolist() if len(w) else ''))
    out.sort(key=lambda o: -o[0]); print(f'{len(out)} views into a sleeve show something else, largest {out[0][0] if out else 0:.2f} cm2, sum {sum(o[0] for o in out):.1f} cm2'); [print('   %.2f cm2  %-12s %-8s from %3d deg, height %3d deg: %s at %s' % o) for o in out[:say]]; return out
if __name__ == '__main__':
    a = [x for x in sys.argv[1:] if x != '--stills']; F = vrm.dump(vrm.Model(), ('uniform',), pl=vrm.plan(tpose=False))['uniform']; F = [f for f in F if '--stills' not in sys.argv or '@' not in f[0]]
    for m, p in zip(a[::2], a[1::2]) if a else [(None, None)]: print(m or 'viewer'); look(vrm.Model(m, p), F)
