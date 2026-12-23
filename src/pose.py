"""The skeleton in its rest pose (T pose), its helper bones (VRM 1.0 node constraints), forward kinematics, linear blend skinning, and the poses and loops of assets/poses.json.
Viewer axes: metres, +X = character's left, +Y up, the character looks along +Z.  All rest rotations are identity, so a pose is {bone: local quaternion (x, y, z, w)} plus an offset of the hips.
Bodies and clothes are modelled in the A pose (cm, Z up, see skel.py); rest() takes them into the T pose."""
import paths, json, numpy as np
A = paths.ROOT + 'assets/'
C = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float)
def to_view(V): return (np.asarray(V, float) @ C.T) / 100
def to_model(V): return (np.asarray(V, float) @ C) * 100
I4 = np.array([0, 0, 0, 1.])
def qn(q): q = np.asarray(q, float); return q / np.linalg.norm(q, axis=-1, keepdims=True)
def qmul(a, b):
    ax, ay, az, aw = np.moveaxis(np.asarray(a, float), -1, 0); bx, by, bz, bw = np.moveaxis(np.asarray(b, float), -1, 0)
    return np.stack([aw * bx + ax * bw + ay * bz - az * by, aw * by - ax * bz + ay * bw + az * bx, aw * bz + ax * by - ay * bx + az * bw, aw * bw - ax * bx - ay * by - az * bz], -1)
def qinv(q): return np.asarray(q, float) * (-1, -1, -1, 1)
def qmat(q):
    x, y, z, w = np.moveaxis(qn(q), -1, 0); return np.stack([1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w), 2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w), 2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)], -1).reshape(np.shape(x) + (3, 3))
def matq(R):
    from scipy.spatial.transform import Rotation as Ro; q = Ro.from_matrix(R).as_quat(); return q * np.where(q[..., 3:] < 0, -1, 1)
def axis(ax, deg): ax = np.asarray(ax, float); a = np.radians(deg) / 2; return np.r_[ax / np.linalg.norm(ax) * np.sin(a), np.cos(a)]
def slerp(a, b, t):
    a, b = qn(a), qn(b); d = float(a @ b)
    if d < 0: b, d = -b, -d
    if d > .9995: return qn(a + (b - a) * t)
    o = np.arccos(d); return (np.sin((1 - t) * o) * a + np.sin(t * o) * b) / np.sin(o)
def between(a, b): a, b = np.asarray(a, float) / np.linalg.norm(a), np.asarray(b, float) / np.linalg.norm(b); return qn(np.r_[np.cross(a, b), 1 + a @ b])
# ------------------------------------------------------------------ skeleton
UP, LO, HI, N0, N1 = .9, 99., 113., 125.2, 130.6          # shoulders, arms and upper trunk sit .9 cm higher than in the first draft of the skeleton (mannequin/lift.py)
ARMS = ('Shoulder', 'UpperArm', 'LowerArm', 'Hand', 'Thumb', 'Index', 'Middle', 'Ring', 'Little', 'Elbow', 'Forearm')
_s = lambda x, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((np.asarray(x, float) - a) / (b - a), 0, 1))
_SK = []
def skeleton():
    """70 dicts name, parent, head, tail (T pose, metres): 52 humanoid bones, then 18 helpers with `con`: {type: rotation | roll, source, weight, axis}"""
    if not _SK:
        for b in json.load(open(A + 'skeleton.json'))['bones'] + json.load(open(A + 'helpers.json')):
            b = dict(b)
            for k in ('head', 'tail'): h = list(b[k]); z = h[1] * 100; h[1] = h[1] + UP / 100 * (1. if b['name'].startswith(ARMS) else float(_s(z, LO, HI) * (1 - _s(z, N0, N1)))); b[k] = h
            _SK.append(b)
    return _SK
def constraint(c, q):
    """local rotation of a helper bone from the local rotation q of its source, exactly as VRMC_node_constraint defines it for identity rest rotations"""
    if c['type'] == 'rotation': return slerp(I4, q, c['weight'])
    ax = dict(X=[1, 0, 0], Y=[0, 1, 0], Z=[0, 0, 1])[c['axis']]; to = qmat(q) @ np.array(ax, float); return slerp(I4, qmul(qinv(between(ax, to)), q), c['weight'])
def fk(pose, hips=(0, 0, 0), B=None):
    """world rotation (n, 3, 3) and head position (n, 3) of every bone.  B: a longer list of bones (parents first)"""
    B = B or skeleton(); ix = {b['name']: i for i, b in enumerate(B)}; Q = [None] * len(B); P = np.zeros((len(B), 3)); R = np.zeros((len(B), 3, 3))
    for i, b in enumerate(B):
        q = constraint(b['con'], np.asarray(pose.get(b['con']['source'], I4), float)) if 'con' in b else np.asarray(pose.get(b['name'], I4), float); h = np.array(b['head'])
        if b['parent'] is None: Q[i] = qn(q); P[i] = h + np.asarray(hips, float)
        else: p = ix[b['parent']]; Q[i] = qmul(Q[p], qn(q)); P[i] = P[p] + R[p] @ (h - np.array(B[p]['head']))
        R[i] = qmat(Q[i])
    return R, P
def lbs(V, W, pose, hips=(0, 0, 0), B=None, N=None):
    """V: rest vertices (T pose, metres), W: dense weights in the order of the bones"""
    B = B or skeleton(); R, P = fk(pose, hips, B); H = np.array([b['head'] for b in B]); t = P - np.einsum('bij,bj->bi', R, H); X = np.einsum('vb,bij,vj->vi', W, R, V, optimize=True) + W @ t
    if N is None: return X
    n = np.einsum('vb,bij,vj->vi', W, R, N, optimize=True); return X, n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
def unlbs(X, W, pose, B=None, N=None):
    """rest vertices whose skinned position in `pose` is X"""
    B = B or skeleton(); R, P = fk(pose, (0, 0, 0), B); H = np.array([b['head'] for b in B]); t = P - np.einsum('bij,bj->bi', R, H); M = np.einsum('vb,bij->vij', W, R); Y = np.linalg.solve(M, (X - W @ t)[..., None])[..., 0]
    if N is None: return Y
    n = np.linalg.solve(M, np.asarray(N, float)[..., None])[..., 0]; return Y, n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
_AP = {}
def apose():
    """the pose in which everything is modelled, as local rotations of the T pose skeleton"""
    if not _AP:
        import skel as sk; nz = lambda v: v / np.linalg.norm(v)
        def bet(a, b): a, b = nz(a), nz(b); c = np.cross(a, b); n = np.linalg.norm(c); k = c / n; K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]]); return np.eye(3) + n * K + (1 - a @ b) * K @ K
        for s, m in (('L', 1.), ('R', -1.)):          # world rotations that take the arm of the A pose into the T pose, inverted
            q = np.array([m, 1, 1]); x = np.array([m, 0, 0.]); P = np.eye(3)
            for n, a, b in (('UpperArm', sk.SH, sk.EL), ('LowerArm', sk.EL, sk.WR), ('Hand', sk.WR, sk.FING[3][0])): Rt = bet(P @ ((b - a) * q), x) @ P; L = C @ (P @ Rt.T) @ C.T; _AP[f'{n}_{s}'] = matq(L); P = Rt
    return _AP
def rest(V, W, B=None, N=None):
    """modelled vertices (A pose, cm) -> T pose, metres"""
    return unlbs(to_view(V), W, apose(), B, None if N is None else np.asarray(N, float) @ C.T)
# ------------------------------------------------------------------ poses
_PO = {}
def clips():
    if not _PO: _PO.update({p['id']: p for p in json.load(open(A + 'poses.json'))['poses']})
    return _PO
def sample(name, t=0.):
    """({bone: quaternion}, hips offset) of a pose or of a loop at time t"""
    c = clips()[name]; K = c['keys']
    if len(K) == 1 or not c['dur']: return K[0]['rot'], K[0]['hips']
    t = t % c['dur']; T = [k['t'] for k in K]; i = int(np.searchsorted(T, t, 'right') - 1); a = K[i]; b = K[i + 1] if i + 1 < len(K) else K[0]; t1 = b['t'] if i + 1 < len(K) else c['dur']; u = (t - a['t']) / max(t1 - a['t'], 1e-9); return {n: slerp(a['rot'].get(n, I4), b['rot'].get(n, I4), u) for n in set(a['rot']) | set(b['rot'])}, (np.array(a['hips']) * (1 - u) + np.array(b['hips']) * u).tolist()
def frames(step=.27, loops=True):
    """[(label, pose, hips)]: every still, and the loops sampled every `step` seconds"""
    o = []
    for n, c in clips().items():
        if not c['dur']: o.append((n, *sample(n)))
        elif loops: o += [(f'{n}@{t:.2f}', *sample(n, t)) for t in np.arange(0, c['dur'], step if c['dur'] > 1.2 else step / 3)]
    return o
