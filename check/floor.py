"""Feet on the floor: how high the lowest point of each foot (shoe or bare) and of each knee is, in both outfits, pose by pose.
python floor.py [--raw] [--poses a,b,...]          --raw: the sleeveless outfit with the poses as they were made, without what armfit.py found
A bare foot should touch the floor wherever the shoe does.  mm; loops: the lowest point of the round, and the moment where bare foot and shoe differ most while one of them is on the floor"""
import sys, re, numpy as np, vrm
def low(m, wear, F):
    """per moment: [left foot, right foot, left leg, right leg] lowest height in mm, and what it is"""
    g = [[p for p in m.of(wear) if p.name in q] for q in (('sole', 'loafer', 'strap', 'sock', 'foot'), ('soleR', 'loaferR', 'strapR', 'sockR', 'footR'), ('leg',), ('legR',))]; return np.array([[min(float(m.pose(p, M)[:, 1].min()) for p in q) * 1000 for q in g] for _, M in F])
def main(raw=False, ids=None):
    m = vrm.Model(); pl = vrm.plan(ids=ids); U = vrm.dump(m, ('uniform',), pl)['uniform']; I = vrm.dump(m, ('inner',), pl, raw=raw)['inner']; a, b = low(m, 'uniform', U), low(m, 'inner', I); T = {}
    for i, (l, _) in enumerate(U): T.setdefault(re.sub('@.*', '', l), []).append(i)
    print(f"{'pose':10s} | {'shoes: left right':>17s} | {'bare: left right':>17s} | {'knees shod':>13s} | {'knees bare':>13s} | bare foot against shoe where one of them is on the floor (< 4 mm)"); bad = []
    for n, k in T.items():
        d = (b - a)[k][:, :2]; on = np.minimum(a, b)[k][:, :2] < 4; e = np.where(on, d, 0.); j = np.unravel_index(np.argmax(np.abs(e)), e.shape); f = lambda q: '%6.1f %6.1f' % tuple(q); kn = lambda q: f(q[k][:, 2:].min(0)) if q[k][:, 2:].min() < 60 else ''
        print(f"{n:10s} | {f(a[k][:, :2].min(0)):>17s} | {f(b[k][:, :2].min(0)):>17s} | {kn(a):>13s} | {kn(b):>13s} | {e[j]:+6.1f} {'LR'[j[1]]} {U[k[j[0]]][0] if len(k) > 1 else ''}" + (f"   lowest of all: shoes {a[k][:, :2].min(1).max():.1f} at most, bare {b[k][:, :2].min(1).max():.1f}" if len(k) > 1 else ''))
if __name__ == '__main__': main('--raw' in sys.argv, sys.argv[sys.argv.index('--poses') + 1].split(',') if '--poses' in sys.argv else None)
