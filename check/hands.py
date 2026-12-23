"""Hands on the clothes: how deep they lie in something and, where they lay on the bare body, how far off the clothes they are now.
python hands.py [uniform|inner] [--loops|--stills] [--poses a,b]      -> one line per pose (loops: the worst of all quarter seconds, and how often a hand rests)"""
import sys, re, numpy as np, vrm, armfit as af
def bare(f, M):
    """the bare body with the matrices of the viewer"""
    n = f.rig.n; f.R, f.P = M[:n, :, :3], M[:n, :, 3]; r = np.ascontiguousarray(f.R); t = np.ascontiguousarray(f.P - np.einsum('bij,bj->bi', r, f.rig.H)); f.bX = np.empty_like(f.bV); vrm._skin(f.bV, f.bJ, f.bW, r, t, f.bX); f.bX *= 100; f.stale = set(f.bT)
def table(wear, only=None, ids=None):
    m = vrm.Model(); pl = [p for p in vrm.plan(tpose=False) if (only is None or (len(p[1]) > 1) == (only == 'loops')) and (ids is None or p[0] in ids)]; F, G = (vrm.dump(m, (wear,), pl, **k)[wear] for k in ({}, dict(raw=True))); f = af.Fit(m, wear, True); T = {}
    for (lab, M), (_, M0) in zip(F, G):
        f.base(M0); bare(f, M0); rest = f.resting(); f.base(M); bare(f, M); d = f.depth(True); d = max(((v[0] * 10, v[1], k) for k, v in d.items() if k.startswith('arm')), default=(0., '', '')); g = []
        for n in {q[0] for q in rest}:
            R = [(a, v, 0., 1.) for a, v, _ in rest if a == n]
            if f.other(n, np.concatenate([q[1] for q in R])) > 1.5: g += [(max(0., h[0]) * 10, n) for h in f.hold(R)]
        T.setdefault(re.sub('@.*', '', lab), []).append((lab, d, max(g, default=None)))
    return T
def show(T):
    print(f"{'pose':10s} | deepest hand or forearm            | resting hand off the clothes, mm")
    for k, L in T.items():
        a = max(L, key=lambda q: q[1][0]); g = [q[2][0] for q in L if q[2]]; b = max((q for q in L if q[2]), key=lambda q: q[2][0], default=None)
        print(f"{k:10s} | {a[1][0]:4.1f} mm {a[1][2]:5s} in {a[1][1]:9s} {a[0] if len(L) > 1 else '':13s} |" + (f" {b[2][0]:5.1f} {b[2][1]:5s}" + (f" {b[0]:13s} rests in {len(g)} of {len(L)} moments, middle {np.median(g):.1f}" if len(L) > 1 else '') if b else ''))
if __name__ == '__main__': show(table(sys.argv[1] if len(sys.argv) > 1 else 'uniform', 'loops' if '--loops' in sys.argv else 'stills' if '--stills' in sys.argv else None, sys.argv[sys.argv.index('--poses') + 1].split(',') if '--poses' in sys.argv else None))
