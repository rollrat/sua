"""What pokes through what, in every pose and loop of the viewer and for both outfits (hair and skirt swinging as they do there).
python poke_vrm.py [uniform|inner|both] [--poses a,b,...] [--shots n] [--step .25] [--all]      -> tables on the screen, check/poke_<outfit>.json, with --shots pictures of the n worst places in preview_out/rig_poke_<outfit>.png
  cloth : points of a lower layer (skin, shirt under the vest, shorts under the skirt, sock in the shoe ...) that lie under an upper layer in the modelled pose and come out of it.  mm: how far; cm2: size of the patch that can really be seen
  arm   : how deep a hand or forearm dips into clothes or body (deepest point, mm)
  hair  : how deep strands sink into clothes, neck or shoulders
  floor : lowest point of the shoes, the bare feet or the body against the floor (mm, below zero is in the floor)
Places are given in the modelled pose (A pose, cm, +x = her left, -y = front), so they can be found in the garment code.
HAIRSTYLE=P in the environment: with the ponytail (results in check/poke_<outfit>_P.json)"""
import sys, time, json, re, numpy as np, os
import vrm, bvh, shot
from vrm import norm, vnorm, V3, HERE
TAG = ('' if vrm.VIEW == 'viewer' else '_' + vrm.VIEW) + shot.TAG; SKIN = ('neck', 'bust', 'arm', 'leg', 'foot', 'head', 'ear'); base = lambda n: n[:-1] if n.endswith('R') else n; REACH = 7.; SEEN = .02          # cm: reach of the test for "is covered", and what counts as poking out
def lining(V, T, near=2., far=45.):
    """triangles that face the body: the lining of a skirt, the inner side of a sleeve, of the collar or of a shoe.  Looking along their normal one sees the same piece from its front, across the limb; the patchy answer is smoothed over neighbours"""
    from scipy.sparse import coo_matrix
    c = V[T].mean(1); n = norm(np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])); tree = bvh.Tree(V, T); P = c + n * .02; gone = np.zeros(len(T)); D, I = tree.ray(P, n, far, True)
    for _ in range(3):          # a second layer close in front that faces the same way (the lining before the rows that back the sleeve) is looked through
        k = np.nonzero((I >= 0) & ((n[I] * n).sum(1) > 0) & (gone + D < near))[0]
        if not len(k): break
        gone[k] += D[k] + .005; P[k] = c[k] + n[k] * (.02 + gone[k, None]); D[k], I[k] = tree.ray(P[k], n[k], far, True)
    f = ((I >= 0) & (gone + D > near) & ((n[I] * n).sum(1) < 0)).astype(float)
    k = coo_matrix((np.ones(3 * len(T)), (np.repeat(np.arange(len(T)), 3), T.ravel())), shape=(len(T), len(V))).tocsr(); M = k @ k.T; M = M.multiply(1 / np.asarray(M.sum(1))).tocsr()
    for _ in range(4): f = M @ f
    return f > .5
def inner(p):
    """triangles of a garment that are not its outer side.  The sleeve tells it by its rows: after the outer ones come the edge, the lining and the rows that back it"""
    if base(p.name) != 'sleeve': return lining(p.A, p.T)
    import cloth; return (p.ids[p.T] // cloth.SNC >= cloth.SNR).all(1)
class Layer:
    def __init__(s, p):
        s.p = p; s.name = p.name; s.skin = base(p.name) in SKIN; s.N0 = vnorm(p.A, p.T); m = np.full(len(p.T), not base(p.name).endswith('_in')) & (~inner(p) if not s.skin and p.mesh.startswith('Cloth') else True); s.out = m.any(); s.T, s.bt = (p.T[m], p.bt[m]) if s.out else (p.T, p.bt); s.tree = bvh.Tree(p.A, s.T)
        u, f = np.unique(s.T.ravel(), return_index=True); n = len(s.T); s.I = np.concatenate([s.T[f // 3], s.T]); s.B = np.concatenate([np.eye(3)[f % 3], np.full((n, 3), 1 / 3)]); a = np.linalg.norm(np.cross(p.A[s.T[:, 1]] - p.A[s.T[:, 0]], p.A[s.T[:, 2]] - p.A[s.T[:, 0]]), axis=1) / 2; g = np.bincount(s.T.ravel(), np.repeat(a / 6, 3), len(p.A)); s.area = np.r_[g[u], a / 2]          # watched points: every vertex and the middle of every triangle, each with its share of the surface
        s.fit(p.A); s.A, s.NA = s.at(p.A), norm(s.at(s.N))
    def at(s, X, k=slice(None)): return (X[s.I[k]] * s.B[k][:, :, None]).sum(1)
    def fit(s, X): s.X = X; s.N = vnorm(X, s.p.T); s.tree.fit(X); s.lo, s.hi = X.min(0), X.max(0)
    def side(s, P, dmax):
        """distance to the surface, on which side (+ outside), whether the closest point lies on an open border, normal there, anything found"""
        D, I, B = s.tree.nearest(P, dmax); ok = I >= 0; T = s.T[I]; n = norm((s.N[T] * B[:, :, None]).sum(1)); q = (s.X[T] * B[:, :, None]).sum(1); S = np.where(ok, ((P - q) * n).sum(1), 0.); e = ok & ((B < 1e-6) & s.bt[I]).any(1); return D, S, e, n, ok
    def inside_of(s, P, n, D):
        """is the cloth buried in what the point belongs to: going back along its normal, do we meet the cloth about as deep as the closest cloth is far?"""
        d, _ = s.tree.ray(P, -n, 1e9, True); return d < 1.8 * D + .1
    def behind(s, P, n, reach):
        """does the direction n leave through this layer from its inner side?"""
        D, I = s.tree.ray(P, n, reach, True); T = s.T[I]; m = np.cross(s.X[T[:, 1]] - s.X[T[:, 0]], s.X[T[:, 2]] - s.X[T[:, 0]]); return (I >= 0) & ((m * n).sum(1) > 0)
def layers(model, wear): return [Layer(p) for p in model.of(wear)]
def covers(L, reach=REACH, margin=.6):
    """[(lower, upper, points)]: what lies under what in the modelled pose; points close to the end of the cover do not count, there nothing is hidden for good"""
    from scipy.spatial import cKDTree
    out = []; cl = [l for l in L if l.out and not l.skin and l.p.mesh not in ('Eye', 'Hair', 'HairFront', 'Face')]
    for u in L:
        if u.p.mesh in ('Eye', 'Hair', 'HairFront') or u.name == 'ear' or not u.out: continue
        c = np.zeros(len(u.A), bool); H = {}
        for o in cl:
            if o is u or (o.lo > u.hi + reach).any() or (o.hi < u.lo - reach).any(): continue
            h = o.behind(u.A - u.NA * .05, u.NA, reach); H[o.name] = (o, h); c |= h
        if not c.any(): continue
        k = cKDTree(u.A[~c]).query(u.A)[0] if (~c).any() else np.full(len(c), 99.)
        for o, h in H.values():
            v = np.nonzero(h & (k > margin))[0]
            if len(v) >= 3: out.append((u, o, v))
    return out
def tilt(n):
    """a direction and four around it, 50 degrees off"""
    a = norm(np.cross(n, np.where(np.abs(n[:, :1]) < .8, [1., 0, 0], [0., 1, 0]))); b = np.cross(n, a); c, s = np.cos(.87), np.sin(.87); return [n] + [norm(n * c + d * s) for d in (a, -a, b, -b)]
FORE = re.compile(r'(LowerArm|ForearmTwist\d|ElbowBend\d|Hand|Thumb\d|Index\d|Middle\d|Ring\d|Little\d)_'); HANDS = re.compile(r'(Hand|Thumb\d|Index\d|Middle\d|Ring\d|Little\d)_')
def arms(model, L):
    """[(layer, vertices of the forearm, vertices of the hand)] without the skin inside the sleeve"""
    o = []; f = np.array([bool(FORE.match(n)) for n in model.names]); h = np.array([bool(HANDS.match(n)) for n in model.names])
    for l in L:
        if base(l.name) != 'arm': continue
        wf, wh = (l.p.W * f[l.p.J]).sum(1), (l.p.W * h[l.p.J]).sum(1); o.append((l, np.nonzero((wf > .8) & (wh < .5))[0], np.nonzero(wh >= .5)[0]))
    return o
def dips(P, own, L, dmax=5.):
    """deepest point of P inside any of the layers: (cm, layer, index)"""
    best = (0., '', -1)
    for l in L:
        if l is own or not l.out: continue
        b = np.nonzero(((P > l.lo) & (P < l.hi)).all(1))[0]
        if not len(b): continue
        D, S, e, _, ok = l.side(P[b], dmax); m = ok & (S < -.7 * D) & ~e; far = np.nonzero(m & (D > 1.5))[0]
        if len(far): m[far] = bvh.winding(P[b[far]], l.X, l.T) > .4          # near an opening the closest cloth may be seen from its inside although the point is outside
        if m.any(): i = int(np.argmax(np.where(m, D, 0))); best = max(best, (float(D[i]), l.name, int(b[i])))
    return best
def run(model, wear, F, verbose=True):
    """F: [(label, matrices)]"""
    L = layers(model, wear); at = {l.name: l for l in L}; C = covers(L); A = arms(model, L); hair = [l for l in L if l.p.mesh.startswith('Hair')]; solid = [l for l in L if l.p.mesh not in ('Eye', 'Hair', 'HairFront', 'Face')]; shell = [l for l in solid if base(l.name) in ('vest', 'trim_neck', 'trim_arm', 'sleeve', 'collar', 'hem_rib', 'skirt', 'neck', 'tank', 'bust', 'arm')]; VO, TO = 0, []
    for l in solid: TO.append(l.p.T + VO); VO += len(l.p.V)
    allT = bvh.Tree(np.concatenate([l.p.A for l in solid]), np.concatenate(TO)); recs, rows = [], []
    if verbose: print(f'{wear}: {len(L)} pieces, {len(C)} pairs, {sum(len(v) for *_, v in C)} covered points, {len(F)} moments' + (', faces inwards: ' + ' '.join(l.name for l in L if not l.out) if any(not l.out for l in L) else ''))
    for fi, (lab, M) in enumerate(F):
        for l in L: X = model.pose(l.p, M); l.fit(np.c_[X[:, 0], -X[:, 2], X[:, 1]] * 100)
        allT.fit(np.concatenate([l.X for l in solid])); row = dict(pose=lab)
        for ci, (u, o, v) in enumerate(C):
            P = u.at(u.X, v); D, S, e, n, ok = o.side(P, 4.); b = np.nonzero(ok & (S > np.maximum(SEEN, .3 * D)) & ~e)[0]
            if not len(b): continue
            nu = norm(u.at(u.N, v[b])); k = ~o.behind(P[b] - nu * .05, nu, REACH) & o.inside_of(P[b], nu, D[b]); b, nu = b[k], nu[k]          # still behind the cloth: a fold, not a hole; no cloth right below the surface: it has only swung away
            if not len(b): continue
            q = P[b] + nu * .06; see = np.zeros(len(b), bool)
            for d in tilt(nu): see |= ~np.isfinite(allT.ray(q, d, 60.)[0])
            recs += [(fi, ci, int(v[i]), float(D[i]), bool(s), *n[i]) for i, s in zip(b, see)]
        for k, w in (('forearm', 1), ('hand', 2)): row[k] = max((dips(a[0].X[a[w]], a[0], [l for l in solid if l is not at.get('sleeve' if a[0].name == 'arm' else 'sleeveR')]) + (a[0].name, int(a[w][0])) for a in A if len(a[w])), default=(0., '', -1, '', 0))[:2]
        hd = [dips(h.X, h, shell, 3.) for h in hair]; row['hair'] = max(hd, default=(0., '', -1))[:2]; lo = min(((float(l.X[:, 2].min()), l.name) for l in L if l.p.mesh not in ('Eye', 'Face')), default=(0, '')); row['floor'] = lo; rows.append(row)
    return C, recs, rows
def places(C, recs, F, n=24, r=6.):
    """the worst places: one line per pair and spot, the deepest pose first"""
    out = []; R = {}
    for q in recs:
        if q[4]: R.setdefault(q[1], []).append(q)
    for ci, Q in R.items():
        u, o, v = C[ci]; Q = sorted(Q, key=lambda q: -q[3]); used = []; A = u.A
        while Q and len(used) < 6:
            q = Q[0]; near = [k for k in Q if np.linalg.norm(A[k[2]] - A[q[2]]) < r]; same = {k[2] for k in near if k[0] == q[0]}; fr = {k[0] for k in near}; out.append(dict(under=u.name, over=o.name, mm=round(q[3] * 10, 1), cm2=round(float(sum(u.area[i] for i in same)), 1), pose=F[q[0]][0], poses=len(fr), others=[F[f][0] for f in sorted(fr, key=lambda f: -max(k[3] for k in near if k[0] == f))][1:5], at=np.round(A[q[2]], 1).tolist(), vertex=int(u.p.ids[u.I[q[2]][np.argmax(u.B[q[2]])]]), frame=q[0], index=int(u.I[q[2]][np.argmax(u.B[q[2]])]), n=list(q[5:8]))); used.append(q); Q = [k for k in Q if np.linalg.norm(A[k[2]] - A[q[2]]) >= r]
    return sorted(out, key=lambda q: -(q['mm'] * (1 + q['cm2']) ** .5))[:n]
def table(C, recs, rows, everything=False):
    g = {}
    for fi, ci, v, d, s, *_ in recs:
        if s: k = g.setdefault((fi, 'skin' if C[ci][0].skin else 'cloth'), {}); k.setdefault('v', {}).setdefault((C[ci][0].name, v), 0); k['v'][C[ci][0].name, v] = max(k['v'][C[ci][0].name, v], d); k['w'] = max(k.get('w', (0., '')), (d, f'{C[ci][0].name}/{C[ci][1].name}'))
    ar = {(u.name, i): a for u, _, _ in C for i, a in enumerate(u.area)}; T = {}
    for fi, r in enumerate(rows):
        n = r['pose'].split('@')[0]; t = T.setdefault(n, dict(skin=[0., 0., ''], cloth=[0., 0., ''], forearm=(0., ''), hand=(0., ''), hair=(0., ''), floor=(99., '')))
        for k in ('skin', 'cloth'):
            q = g.get((fi, k))
            if q: t[k][1] = max(t[k][1], sum(ar[a] for a in q['v'])); t[k][0], t[k][2] = max((t[k][0], t[k][2]), q['w'])
        for k in ('forearm', 'hand', 'hair'): t[k] = max(t[k], r[k])
        t['floor'] = min(t['floor'], r['floor'])
    print(f"{'pose':10s} | {'skin through clothes':34s} | {'layer through layer':34s} | {'forearm in':16s} | {'hand in':16s} | {'hair in':16s} | floor"); f = lambda q: '%5.1f mm %-8s' % (q[0] * 10, q[1][:8]) if q[0] > .02 else ' ' * 17; h = lambda q: '%5.1f mm %5.1f cm2 %-16s' % (q[0] * 10, q[1], q[2][:16]) if q[0] > .02 else ' ' * 34
    for n, t in T.items(): print(f"{n:10s} | {h(t['skin'])} | {h(t['cloth'])} | {f(t['forearm'])[:16]} | {f(t['hand'])[:16]} | {f(t['hair'])[:16]} | {t['floor'][0] * 10:5.1f} {t['floor'][1]}")
    return {n: {k: list(v) for k, v in t.items()} for n, t in T.items()}
def pictures(model, wear, F, W, out, n=12):
    """close views of the worst places, straight onto the cloth; around the hips always from further away and never from below"""
    V = []; C2 = {p.name: p for p in model.of(wear)}
    for w in W[:n]: p = C2[w['under']]; x = model.pose(p, F[w['frame']][1])[w['index']]; d = np.array(w['n']); d = np.array([d[0], d[2], -d[1]]); low = 46 < w['at'][2] < 90 or (wear == 'inner' and 88 < w['at'][2] < 122); az = np.degrees(np.arctan2(d[0], d[2])); el = float(np.clip(np.degrees(np.arcsin(np.clip(d[1], -1, 1))), 8 if low else -15, 55)); V.append([wear, 'full', w['pose']] + ['%.4f' % q for q in (*x, .85 if low else .34, az, el)])
    import cv2; I = shot.shots(V, 360, 360); k = 0
    for w, im in zip(W, I):
        if im is None: continue
        k += 1; cv2.drawMarker(im, (180, 180), (40, 40, 230), cv2.MARKER_CROSS, 18, 1); [cv2.putText(im, s, (6, y), cv2.FONT_HERSHEY_SIMPLEX, .42, (30, 30, 30), 1, cv2.LINE_AA) for s, y in ((f"{k} {w['under']} > {w['over']} {w['mm']} mm {w['cm2']} cm2", 16), (f"{w['pose']}  at {w['at']}", 32))]
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True); cv2.imwrite(out, shot.grid(I, 4)); print(out)
if __name__ == '__main__':
    a = sys.argv[1:]; opt = lambda k, d=None: a[a.index(k) + 1] if k in a else d; wears = [w for w in ('uniform', 'inner') if a and a[0] == w] or ['uniform', 'inner']; t0 = time.time(); model = vrm.Model(); ids = opt('--poses'); pl = vrm.plan(float(opt('--step', .25)), ids.split(',') if ids else None); F = vrm.dump(model, tuple(wears), pl); t1 = time.time()
    for w in wears:
        C, recs, rows = run(model, w, F[w]); T = table(C, recs, rows); W = places(C, recs, F[w], 999 if '--all' in a else 24); print('worst places (lower > upper, deepest point, visible patch, pose, in how many moments, where)')
        for i, q in enumerate(W): print(f"{i + 1:3d} {q['under']:>12s} > {q['over']:12s} {q['mm']:5.1f} mm {q['cm2']:5.1f} cm2  {q['pose']:14s} {q['poses']:4d}  at {q['at']}  also {' '.join(q['others'])}")
        json.dump(dict(table=T, places=W), open(HERE + f'poke_{w}{TAG}.json', 'w'), indent=0); vis = [q for q in recs if q[4]]; print(f"{w}: {len({q[0] for q in vis})} of {len(F[w])} moments show something; time {t1 - t0:.0f} s in the page, {time.time() - t1:.0f} s here\n")
        if '--shots' in a and W: pictures(model, w, F[w], W, V3 + f'preview_out/rig_poke_{w}{TAG}.png', int(opt('--shots', 12)))
