"""Spring bones in python: the update of VRMC_springBone as three-vrm carries it out (stiffness, drag, gravity, hit radius, sphere and capsule colliders, one step of 1/60 s after the other), so poses can be judged with the skirt and the hair where they come to rest.
bones: pose.skeleton() + extra bones (dicts name, parent, head, tail in the T pose, metres; `con` = node constraint, `spring` = dict stiffness, drag, gravity, radius).  A chain is a run of spring bones, each the child of the one before.
colliders: list (group, bone or None = the floor / root, offset, tail or None, radius) in the T pose, metres.  extra()/coll() take them there from the A pose, cm."""
import numpy as np
import pose as ps
DT, DOWN = 1 / 60, np.array([0, -1., 0])
def extra(E, base=None):
    """extra bones given in the A pose (cm) -> T pose, metres.  Every joint moves rigidly with the first ancestor that is a bone of the body"""
    B = list(base or ps.skeleton()); f = to_rest(B); par = {b['name']: b['name'] for b in B}; out = []
    for b in E: par[b['name']] = a = par[b['parent']]; out.append(dict(b, head=f(b['head'], a).tolist(), tail=f(b['tail'], a).tolist()))
    return out
def to_rest(B):
    R, P = ps.fk(ps.apose(), (0, 0, 0), B); ix = {b['name']: i for i, b in enumerate(B)}
    def f(X, bone):
        X = ps.to_view(np.asarray(X, float))
        if bone is None: return X
        i = ix[bone]; return R[i].T @ (X - P[i]) + np.array(B[i]['head'])
    return f
def coll(C, base=None):
    f = to_rest(list(base or ps.skeleton())); return [(g, b, f(o, b), None if t is None else f(t, b), r / 100) for g, b, o, t, r in C]
class Springs:
    """state of all chains; step(R, P) with the world rotations and positions of the other bones moves on by one frame"""
    def __init__(s, B, C, groups=None):
        s.B = B; s.ix = {b['name']: i for i, b in enumerate(B)}; H = np.array([b['head'] for b in B]); T = np.array([b['tail'] for b in B]); sp = [i for i, b in enumerate(B) if 'spring' in b]; dep = {}
        for i in sp: p = s.ix[B[i]['parent']]; dep[i] = dep[p] + 1 if p in dep else 0
        s.lev = []; s.par = {}
        for d in range(max(dep.values()) + 1 if dep else 0):
            I = np.array([i for i in sp if dep[i] == d]); a = T[I] - H[I]; L = np.linalg.norm(a, axis=1); q = [B[i]['spring'] for i in I]; g = lambda k, z=0.: np.array([float(x.get(k, z)) for x in q])
            s.lev.append(dict(I=I, p=np.array([s.ix[B[i]['parent']] for i in I]), off=H[I] - H[[s.ix[B[i]['parent']] for i in I]], ax=a / L[:, None], L=L, k=g('stiffness', 1.), d=g('drag', .4), g=g('gravity'), r=g('radius'), grp=[x.get('colliders') for x in q]))
        s.col = [(g, None if b is None else s.ix[b], np.asarray(o) - (0 if b is None else H[s.ix[b]]), None if t is None else np.asarray(t) - (0 if b is None else H[s.ix[b]]), r) for g, b, o, t, r in C if groups is None or g in groups]; s.use = [np.array([[q is None or c[0] in q for q in l['grp']] for c in s.col]) for l in s.lev]; s.tail = None
    def step(s, R, P, dt=DT, reset=False):
        R, P = R.copy(), P.copy(); reset = reset or s.tail is None; new = []; cw = [(o if b is None else P[b] + R[b] @ o, None if t is None else (t if b is None else P[b] + R[b] @ t), r) for _, b, o, t, r in s.col]
        for j, l in enumerate(s.lev):
            Rp = R[l['p']]; X = P[l['p']] + np.einsum('nij,nj->ni', Rp, l['off']); ax = np.einsum('nij,nj->ni', Rp, l['ax']); L = l['L'][:, None]
            if reset: n = X + ax * L; new.append((n, n))
            else:
                c, pv = s.tail[j]; n = c + (c - pv) * (1 - l['d'])[:, None] + ax * (l['k'] * dt)[:, None] + DOWN * (l['g'] * dt)[:, None]; n = X + ps_norm(n - X) * L
                for m, (o, t, r) in enumerate(cw):
                    q = n - o
                    if t is not None: e = t - o; h = np.clip((q @ e) / (e @ e), 0, 1); q = q - h[:, None] * e
                    ln = np.linalg.norm(q, axis=1); ds = ln - l['r'] - r; hit = (ds < 0) & s.use[j][m]
                    if hit.any(): y = n + q / np.maximum(ln, 1e-9)[:, None] * (-ds)[:, None]; y = X + ps_norm(y - X) * L; n = np.where(hit[:, None], y, n)
                new.append((n, c))
            v = np.einsum('nji,nj->ni', Rp, n - X); D = turn(l['ax'], ps_norm(v)); R[l['I']] = np.einsum('nij,njk->nik', Rp, D); P[l['I']] = X; l['D'] = D
        s.tail = new; return R, P
    def local(s): return {s.B[i]['name']: ps.matq(D) for l in s.lev for i, D in zip(l['I'], l['D'])}
def ps_norm(v): return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)
def turn(a, b):
    """rotation matrices that take the unit vectors a into b along the shortest way"""
    c = np.cross(a, b); d = (a * b).sum(-1); K = np.zeros(a.shape + (3,)); K[..., 0, 1], K[..., 0, 2], K[..., 1, 0], K[..., 1, 2], K[..., 2, 0], K[..., 2, 1] = -c[..., 2], c[..., 1], c[..., 2], -c[..., 0], -c[..., 1], c[..., 0]; return np.eye(3) + K + K @ K / np.maximum(1 + d, 1e-9)[..., None, None]
def need(B, C):
    """the bones that the springs depend on (with their ancestors), as a shorter list"""
    ix = {b['name']: b for b in B}; k = set()
    def add(n):
        while n is not None and n not in k: k.add(n); n = ix[n]['parent']
    for b in B:
        if 'spring' in b: add(b['parent'])
    for c in C: add(c[1])
    return [b for b in B if b['name'] in k and 'spring' not in b]
def run(B, C, clip, step=.27, settle=1.6, rate=7., start=None, groups=None, warm=1.):
    """poses of one clip with the rotations of the spring bones added: [(label, pose, hips)].  A still is reached from the standing pose the way the viewer does it (every frame a share 1 - exp(-rate dt) of what is missing) and given `settle` seconds; a loop is run through once after `warm` seconds"""
    c = ps.clips()[clip]; D = need(B, C); nd = [b['name'] for b in D]; src = [b['con']['source'] for b in D if 'con' in b]; keys = [n for n in dict.fromkeys(nd + src)]; S = Springs(B, C, groups); out = []; ix = [S.ix[n] for n in nd]
    def put(q, h):
        R, P = np.zeros((len(B), 3, 3)), np.zeros((len(B), 3)); R[ix], P[ix] = ps.fk(q, h, D); return R, P
    cur, hip = ps.sample('stand'); cur = {k: np.asarray(cur.get(k, ps.I4), float) for k in keys}; hip = np.asarray(hip, float); a = 1 - np.exp(-rate * DT); S.step(*put(cur, hip), reset=True); T = 0. if not c['dur'] else c['dur']; n = int(settle * 60) if not T else int((warm + T) * 60) + 1; t0 = 0 if not T else -warm; marks = [] if not T else list(np.arange(0, T, step if T > 1.2 else step / 3))
    for i in range(n):
        t = t0 + i * DT; q, h = ps.sample(clip, t % T if T else 0.); w = a if (not T or t < -.4) else 1 - (1 - a) * max(0., -t / .4); w = 1. if T and t >= 0 else w; cur = {k: ps.slerp(cur[k], np.asarray(q.get(k, ps.I4), float), w) for k in keys}; hip = hip + (np.asarray(h, float) - hip) * w; S.step(*put(cur, hip))
        if T and marks and t >= marks[0] - 1e-6: m = marks.pop(0); q, h = ps.sample(clip, m); out.append((f'{clip}@{m:.2f}', dict(q, **S.local()), h))
    if not T: q, h = ps.sample(clip); out.append((clip, dict(q, **S.local()), h))
    return out
def _job(a): return run(*a)
def frames(B, C, clips=None, step=.27, groups=None, workers=2, **k):
    """all stills and sampled loops (the labels of pose.frames()) with the springs at work"""
    from concurrent.futures import ProcessPoolExecutor; import functools
    ids = clips or list(ps.clips()); f = functools.partial(run, B, C, step=step, groups=groups, **k)
    if workers < 2: return [x for i in ids for x in f(i)]
    with ProcessPoolExecutor(workers) as ex: return [x for r in ex.map(f, ids) for x in r]
