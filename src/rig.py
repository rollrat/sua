"""Skeleton of the finished character (70 bones of the body, eyes, hair, skirt), the spring chains with their colliders, the skin weights of every piece, and the standing poses that are stored in the model.
Bones are dicts as in pose.py: T pose, metres, viewer axes, identity rest rotations, parents first.  The hair (style.py: which one) and lower.bones() give theirs in the modelling pose (A pose, cm); they are converted here.
python rig.py [model.pkl]   prints bones, chains and a report on the weights"""
import paths, sys, re, numpy as np
from lib.core import *
import pose as ps, skel as sk, body as bd, style
# ------------------------------------------------------------------ bones
_S = {}
def _apose():
    if 'ap' not in _S: _S['ap'] = ps.fk(ps.apose())
    return _S['ap']
def _module(name, *need):
    """a garment module, or the stand-ins of rig_stub.py as long as it has no bones yet"""
    import importlib, traceback
    try:
        m = importlib.import_module(name)
        if all(hasattr(m, n) for n in need): return m
        why = 'no ' + ', '.join(n for n in need if not hasattr(m, n)) + '() yet'
    except Exception as e: why = f'{type(e).__name__}: {e}'
    if name not in _S.setdefault('said', set()): _S['said'].add(name); print(f'rig: {name}: {why} -> stand-ins of rig_stub.py', file=sys.stderr, flush=True)
    import rig_stub; return getattr(rig_stub, name)
def hair(piece='hair'): return _module(style.STYLES[style.PIECES[piece]], 'bones', 'colliders')
def skirt(): return _module('lower', 'bones', 'colliders')
def swinging():
    """[(set, module)] of all that brings bones of its own.  A second hairstyle in the same file comes last, so all other bones keep their numbers"""
    h = [(p, hair(p)) for p in style.PIECES]; return h[:1] + [('skirt', skirt())] + h[1:]
def _anchor(n, par):
    """the bone of the body that a bone or a collider hangs from"""
    base = {b['name']: i for i, b in enumerate(ps.skeleton())}
    while n not in base: n = par[n]
    return base[n]
def to_rest(P, bone, par={}):
    """points of the modelling pose (cm) that belong to a bone -> T pose, metres"""
    R, H = _apose(); i = _anchor(bone, par); return np.array(ps.skeleton()[i]['head']) + (ps.to_view(P) - H[i]) @ R[i]
def skeleton():
    """all bones: name, parent, head, tail, optional con (constraint), spring, set ('body', 'eye', 'hair', 'skirt', and 'hairP' for a second hairstyle)"""
    if 'sk' in _S: return _S['sk']
    import face as fc, eyes as ey
    B = [dict(b, set='body') for b in ps.skeleton()]; o = sk.h2w(ey.frame(fc.cage({})[0])[1])
    for s, m in (('L', 1.), ('R', -1.)): h = o * (m, 1, 1); B.append(dict(name='Eye_' + s, parent='Head', head=to_rest(h, 'Head').tolist(), tail=to_rest(h + (0, -6., 0), 'Head').tolist(), set='eye'))
    par = {b['name']: b['parent'] for b in B}
    for kind, mod in swinging():
        for b in mod.bones():
            assert b['name'] not in par, 'bone twice: ' + b['name']; assert b['parent'] in par, f"{b['name']}: parent {b['parent']} must come first"; par[b['name']] = b['parent']
            d = dict(name=b['name'], parent=b['parent'], head=to_rest(np.asarray(b['head'], float), b['parent'], par).tolist(), tail=to_rest(np.asarray(b['tail'], float), b['parent'], par).tolist(), set=kind)
            for k in ('con', 'spring'):
                if b.get(k): d[k] = dict(b[k])
            B.append(d)
    for b in B: assert 'con' not in b or b['con']['source'] in par, f"{b['name']}: source {b['con']['source']} is no bone"
    _S['sk'] = B; return B
def names(): return [b['name'] for b in skeleton()]
def index(): return {n: i for i, n in enumerate(names())}
def chains():
    """[(name, [bones from the root down])] of everything that swings.  The bones of a chain have one name and a number each.  What hangs from a joint under another name is a chain of its own (the tips of a ponytail); it comes after the one that carries it, because springs have to be worked out in that order"""
    B = skeleton(); kids = {}; at = {b['name']: b for b in B}; [kids.setdefault(b['parent'], []).append(b['name']) for b in B]; out = []; stem = lambda n: re.sub(r'_?\d+$', '', n)
    for b in B:
        if 'spring' not in b or ('spring' in at.get(b['parent'], {}) and stem(b['parent']) == stem(b['name'])): continue
        c = [b['name']]
        while True:
            k = [q for q in kids.get(c[-1], []) if 'spring' in at[q] and stem(q) == stem(c[-1])]
            if not k: break
            assert len(k) == 1, f'{c[-1]} goes on in {len(k)} bones of the same name'; c.append(k[0])
        out.append((re.sub(r'_?1$', '', c[0]), c))
    return out
def colliders():
    """[dict(group, bone, offset, tail or None, radius)] in the space of the bone, metres; set: which chains they are for.  bone None: the root on the floor"""
    par = {b['name']: b['parent'] for b in skeleton()}; at = {b['name']: np.array(b['head']) for b in skeleton()}; out = []
    for kind, mod in swinging():
        for g, b, a, c, r in mod.colliders(): q = lambda p: ps.to_view(p) if b is None else to_rest(np.asarray(p, float), b, par) - at[b]; out.append(dict(group=g, bone=b, offset=q(a), tail=None if c is None else q(c), radius=float(r) / 100, set=kind))
    return out
def groups_of(chain):
    """names of the collider groups a chain reacts to: spring['colliders'] (a list of names), or all of its module"""
    b = skeleton()[index()[chain[0]]]; G = list(dict.fromkeys(c['group'] for c in colliders() if c['set'] == b['set'])); g = b['spring'].get('colliders', b['spring'].get('groups')); g = G if g is None else ([g] if isinstance(g, str) else list(g)); bad = [q for q in g if q not in G]; assert not bad, f'{chain[0]}: no collider group {bad}, there are {G}'; return g
def mirror():
    """index of the bone on the other side"""
    if 'mir' in _S: return _S['mir']
    ix = index(); at = {b['name']: b for b in skeleton()}; H = {n: np.array(b['head']) for n, b in at.items()}; other = lambda n: re.sub(r'_([LR])(?=\d*(_|$))', lambda k: '_' + 'RL'['LR'.index(k[1])], n); src = lambda n: at[n].get('con', {}).get('source')
    pleats = len({n[:8] for n in at if re.match(r'Skirt_\d\d_', n)}) or 1          # chains around the skirt, counted from the middle of the front: k lies opposite of -k
    def m(n):
        q = re.fullmatch(r'(Skirt\w*?_)(\d\d)(.*)', n); t = f'{q[1]}{-int(q[2]) % pleats:02d}{other(q[3])}' if q else other(n); w = other(src(n)) if src(n) else None; ok = [k for k in ix if at[k]['set'] == at[n]['set'] and src(k) == w and np.abs(H[k] - H[n] * (-1, 1, 1)).max() < .02]
        if t in ok: return ix[t]
        ok = [k for k in ok if re.match(r'[A-Za-z]+(_\d\d)?', k)[0] == re.match(r'[A-Za-z]+(_\d\d)?', t)[0]]; return ix[ok[0]] if len(ok) == 1 else -1
    _S['mir'] = np.array([m(n) for n in ix]); return _S['mir']
# ------------------------------------------------------------------ small tools for weights (hair and skirt use them as well)
def hats(x, nodes):
    """partition of unity: smooth hats on ascending nodes, clamped outside -> (n, len(nodes))"""
    nodes = np.asarray(nodes, float); W = np.zeros((len(x), len(nodes))); j = np.clip(np.searchsorted(nodes, x) - 1, 0, len(nodes) - 2); t = np.clip((x - nodes[j]) / (nodes[j + 1] - nodes[j]), 0, 1); t = t * t * (3 - 2 * t); i = np.arange(len(x)); W[i, j] = 1 - t; W[i, j + 1] += t; return W
def bones_along(x, joints):
    """x descending through joints (z).  weights for the len(joints) - 1 bones, smooth between the middles of the bones; also the share kept by the parent above the root"""
    j = np.asarray(joints, float); mid = (j[:-1] + j[1:]) / 2; H = hats(-np.asarray(x, float), -np.r_[j[0] + (j[0] - j[1]) * .5, mid]); return H[:, 0], H[:, 1:]
class Names:
    """what older weight functions expect of a rig: names and i(name)"""
    def __init__(s): s.names = names(); s._i = index()
    def i(s, n): return s._i[n.replace('.', '_')]
class Wt:
    def __init__(s, r, n): s.r = r; s.W = np.zeros((n, len(r.names)))
    def add(s, b, w): s.W[:, s.r.i(b)] += w
def cut4(W, k=4):
    """the k strongest influences.  A bone fades out before it drops from the list, so neighbouring vertices never jump, and equal weights left and right of the centre line go together"""
    s = np.sort(W, axis=1)[:, ::-1]
    if W.shape[1] <= k or s[:, k].max() < 1e-9: return W / np.maximum(W.sum(1, keepdims=True), 1e-12)
    n = s[:, k:k + 1]; out = W * np.clip((W - n) / np.maximum(n, 1e-9), 0, 1); return out / np.maximum(out.sum(1, keepdims=True), 1e-12)
def few(V, W):
    """at most four bones per vertex, chosen so that the vertex stays where it was in all check poses (limit.py); whoever has no more than four keeps them exactly"""
    import limit
    if (W > 1e-9).sum(1).max() <= 4: return W / W.sum(1, keepdims=True)
    n = len(bd.base()['names']); ids = np.nonzero((W > 1e-9).sum(1) > 4)[0]; body = W[ids, n:].max() < 1e-9; w = W[ids]; out = W / W.sum(1, keepdims=True)
    v = np.asarray(V, float)[ids]; f = lambda: limit.four(v, w[:, :n] if body else w, None if body else skeleton())
    if len(ids) > 200: import hashlib; r = cached('few', f, hashlib.md5(b''.join([np.round(v, 5).tobytes(), np.round(w, 6).tobytes()] + [open(q, 'rb').read() for q in (limit.__file__, ps.__file__, ps.A + 'poses.json')])).hexdigest())
    else: r = f()
    out[ids] = np.c_[r, np.zeros((len(r), W.shape[1] - r.shape[1]))]; return out
# ------------------------------------------------------------------ weights
RIGID = ('ear', 'sclera', 'lash', 'wedge', 'lash_low', 'crease', 'mouth_line', 'brow', 'mouth_in')
def _row(n, bone): W = np.zeros((n, len(names()))); W[:, index()[bone]] = 1.; return W
def _wide(W): return np.c_[W, np.zeros((len(W), len(names()) - W.shape[1]))]
def head_w(p):
    """face and skull: like the skin of the base body under them: all Head in front, passing into the neck at the nape"""
    B = bd.base(); W, D, _ = bd.on_skin(p.V, B['head'], 'head'); W[W < 1e-4] = 0; return _wide(W / W.sum(1, keepdims=True))
def piece_w(p):
    """weights before the cut to four influences"""
    ix = index(); n = len(p.V); W, X = p.k.get('W'), p.k.get('WX'); base = bd.base()['names']; assert names()[:len(base)] == base
    if W is not None or X:
        o = np.zeros((n, len(ix)))
        if W is not None: assert W.shape == (n, len(base)), f'{p.name}: W is {W.shape}, not {(n, len(base))}'; o[:, :len(base)] = W
        for b, w in (X or {}).items(): o[:, ix[b]] += w
        s = o.sum(1); bad = np.abs(s - 1).max()
        if bad > .02: print(f'rig: {p.name}: weights sum to {s.min():.3f} .. {s.max():.3f}, normalised')
        assert s.min() > .05, f'{p.name}: vertices without weights'; return o / s[:, None]
    if p.name == 'head': return head_w(p)
    if p.name in RIGID: return _row(n, 'Head')
    if p.name in ('iris', 'eye_hl'): return _row(n, 'Eye_L')
    if p.atlas == 'hair':
        m = hair(p.name); f = getattr(m, 'weights', None)
        if f is not None: W = f(Names(), p.k['K'], p.V); return W / np.maximum(W.sum(1, keepdims=True), 1e-9)
    import rig_stub; f = getattr(rig_stub, 'piece', lambda p: None)(p)
    print(f'rig: {p.name} brings no weights ->', 'stand-in' if f is not None else 'those of the skin under it'); return f if f is not None else _wide(bd.on_skin(p.V)[0])
def _key(V): return [tuple(q) for q in np.round(np.asarray(V) * 2000).astype(np.int64)]
def weld(L, W, verbose=True):
    """vertices that lie at the same place in two pieces of skin, or in two garments, move together: they get the same weights"""
    fam = lambda p: 'skin' if p.atlas == 'skin' or p.name == 'head' else 'cloth' if p.atlas == 'cloth' else None; at = {}
    for p in sorted(L, key=lambda p: p.name == 'head'):          # the head comes last and takes over from the neck
        if fam(p) is None: continue
        b = bd.border(p.F)
        for v, k in zip(b, _key(p.V[b])): at.setdefault((fam(p), k), []).append((p.name, int(v)))
    big = {}; n = 0; P = {p.name: p for p in L}
    for q in at.values():
        if len({a for a, _ in q}) < 2: continue
        R = [W[a][v] for a, v in q]; e = max(np.abs(r - R[0]).sum() for r in R[1:])
        n += 1
        if e < 1e-9: continue
        r = R[0] if any(a == 'head' for a, _ in q) else np.mean(R, 0); r = few(P[q[0][0]].V[q[0][1]][None], r[None])[0]; k = tuple(sorted({a for a, _ in q})); big[k] = max(big.get(k, 0), e / 2)
        for a, v in q: W[a][v] = r
    if verbose: print(f'rig: {n} shared border points;', 'all moved alike already' if not big else 'made equal: ' + ', '.join('%s %.3f' % ('/'.join(k), e) for k, e in sorted(big.items(), key=lambda q: -q[1])[:8]))
    return W
def all_weights(L, verbose=True, full=None):
    """{piece name: dense (n, number of bones)}, at most four influences, normalised.  full: a dict that receives the weights before the cut"""
    M = mirror(); D = {}; lost = {}
    for p in L:
        if p.src: continue
        W = piece_w(p); C = cut4(W) if p.atlas == 'hair' else few(p.V, W)          # few() judges by poses in which nothing swings: of no use for hair
        D[p.name] = C; e = .5 * np.abs(C - W).sum(1); lost[p.name] = (float(e.max()), float(e.mean()))
        if full is not None: full[p.name] = W
    for p in L:
        if p.src:
            for T in (D,) + ((full,) if full is not None else ()): W = T[p.src]; assert not (W[:, M < 0] > 0).any(), p.name; T[p.name] = np.zeros_like(W); T[p.name][:, M[M >= 0]] = W[:, M >= 0]
    weld(L, D, verbose)
    if verbose: print('rig: share moved by the cut to 4 influences, largest / mean:', ', '.join('%s %.2f/%.3f' % (n, *e) for n, e in sorted(lost.items(), key=lambda q: -q[1][0]) if e[0] > 1e-3) or 'nothing')
    return D
def cut_error(L, D, full, step=.6):
    """how far the cut to four influences moves a vertex in all poses and loops, mm (springs at rest)"""
    B = skeleton(); out = {}
    for p in L:
        if p.src or np.abs(D[p.name] - full[p.name]).sum(1).max() < 1e-3: continue
        a, b = ps.rest(p.V, D[p.name], B), ps.rest(p.V, full[p.name], B); e = [(float(np.linalg.norm(ps.lbs(a, D[p.name], q, h, B) - ps.lbs(b, full[p.name], q, h, B), axis=1).max() * 1000), n) for n, q, h in ps.frames(step)]; out[p.name] = max(e)
    return out
# ------------------------------------------------------------------ poses stored in the model
IDLE = dict(uniform=dict(up=14., low=10.8), inner=dict(up=10.5, low=9.))          # upper arm / forearm, degrees from vertical: clear of the vest and the skirt / close to the body in the sleeveless top
LEGS = 1.2                                                                          # degrees the legs open, so the shoes stand free of each other
def idle(wear='uniform', up=None, low=None, fwd=9., back=2.5):
    """standing at ease: {bone: quaternion}.  back: upper arm behind the vertical, fwd: forearm in front of it (degrees)"""
    c = IDLE[wear]; up, low = up or c['up'], low or c['low']; rel = ps.sample('stand')[0]; P = {}; d2r = np.radians
    for s, m in (('L', 1.), ('R', -1.)):
        P['UpperLeg_' + s] = ps.axis([0, 0, 1], m * LEGS); P['Foot_' + s] = ps.axis([0, 0, 1], -m * LEGS)
        x = np.array([m, 0, 0.]); d = np.array([np.sin(d2r(up)) * m, -np.cos(d2r(up)), -np.sin(d2r(back))]); d /= np.linalg.norm(d); e = np.array([np.sin(d2r(low)) * m, -np.cos(d2r(low)), np.sin(d2r(fwd))]); e /= np.linalg.norm(e)
        q = ps.between(x, d); f = ps.qmat(q).T @ e; tw = np.arctan2(f[1], f[2])          # turn the arm about itself until the elbow, a hinge, points the forearm where it should go
        q = ps.qmul(q, ps.axis([1, 0, 0], np.degrees(-tw))); f = ps.qmat(q).T @ e; a = np.degrees(np.arctan2(f[2], f[0] * m)); P['UpperArm_' + s] = q; P['LowerArm_' + s] = ps.axis([0, 1, 0], -m * a)
        w = ps.qmul(P['UpperArm_' + s], P['LowerArm_' + s]); y = ps.qmat(w).T @ np.array([-m, 0, 0.]); r = np.arctan2(y[2], -y[1]); P['Hand_' + s] = ps.qmul(ps.axis([1, 0, 0], float(np.clip(-np.degrees(r), -45, 45)) * .7), ps.axis([0, 0, 1], -m * 4.))          # palm towards the thigh
        for k, v in rel.items():
            if k.endswith('_L') and re.match('Thumb|Index|Middle|Ring|Little', k): P[k[:-1] + s] = np.array(v, float) * ((1, 1, 1, 1) if m > 0 else (1, -1, -1, 1))
    return {k: np.round(v, 6).tolist() for k, v in P.items()}
def apose(): return {k: np.round(v, 6).tolist() for k, v in ps.apose().items()}
def poses(wear='both'): return dict(idle=idle('inner' if wear == 'inner' else 'uniform'), idle_inner=idle('inner'), apose=apose())
def report(fn):
    B = skeleton(); print('bones', len(B), {k: sum(b['set'] == k for b in B) for k in dict.fromkeys(b['set'] for b in B)}, '| constraints', sum('con' in b for b in B)); C = chains(); print('chains', len(C), 'joints', sum(len(c) for _, c in C), '|', ', '.join(f'{n} {len(c)} -> ' + '+'.join(groups_of(c)) for n, c in C)); K = colliders(); print('colliders', len(K), {g: sum(c['group'] == g for c in K) for g in dict.fromkeys(c['group'] for c in K)})
    L = style.load(fn); full = {}; D = all_weights(L, full=full); print('error of the cut in the poses, mm:', ', '.join('%s %.1f (%s)' % (n, *e) for n, e in sorted(cut_error(L, D, full).items(), key=lambda q: -q[1][0]) if e[0] > .05) or 'none')
if __name__ == '__main__': import rig; rig.report(next((a for a in sys.argv[1:] if a.endswith('.pkl')), None))
