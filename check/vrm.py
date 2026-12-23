"""The finished model as the viewer loads it (viewer/model.json), piece by piece, posed by the bone matrices that the viewer itself computes: constraints, springs and colliders included.
split_web.py leaves check/pieces.npz here, which says what belongs to which piece.  Of two hairstyles only the one that is worn ($HAIRSTYLE, A or P) is looked at; its meshes are called Hair and HairFront here in any case."""
import json, base64, os, sys, numpy as np, subprocess, hashlib
from numba import njit, prange
HERE = os.path.dirname(os.path.abspath(__file__)) + '/'; V3 = os.path.dirname(HERE[:-1]) + '/'; sys.path[:0] = [HERE, V3 + 'src']; VIEW = os.environ.get('VIEW', 'viewer')          # VIEW: folder of another viewer below $V3 (quick.py)
import shot
DT = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}; NC = dict(SCALAR=1, VEC2=2, VEC3=3, VEC4=4, MAT4=16)
def norm(v): return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)
@njit(cache=True)
def _vn(V, T, N):
    for t in range(len(T)):
        a, b, c = T[t, 0], T[t, 1], T[t, 2]; e0, e1, e2 = V[b, 0] - V[a, 0], V[b, 1] - V[a, 1], V[b, 2] - V[a, 2]; f0, f1, f2 = V[c, 0] - V[a, 0], V[c, 1] - V[a, 1], V[c, 2] - V[a, 2]; x, y, z = e1 * f2 - e2 * f1, e2 * f0 - e0 * f2, e0 * f1 - e1 * f0
        for i in (a, b, c): N[i, 0] += x; N[i, 1] += y; N[i, 2] += z
def vnorm(V, T): N = np.zeros((len(V), 3)); _vn(np.ascontiguousarray(V, float), np.ascontiguousarray(T), N); return norm(N)
@njit(cache=True, parallel=True)
def _skin(V, J, W, R, t, X):
    for i in prange(len(V)):
        for a in range(3): X[i, a] = 0.
        for k in range(4):
            w = W[i, k]; j = J[i, k]
            if w > 0:
                for a in range(3): X[i, a] += w * (R[j, a, 0] * V[i, 0] + R[j, a, 1] * V[i, 1] + R[j, a, 2] * V[i, 2] + t[j, a])
class Piece:
    """name, mesh, outfit, V (T pose, metres), A (A pose, cm, Z up), T triangles, J W influences, ids: numbers of the vertices in the modelled piece, edge: vertex on the border, bt: which side of a triangle is a border"""
class Model:
    def __init__(s, path=None, pieces=None):
        d = json.load(open(path or V3 + VIEW + '/model.json')); g = s.g = d['gltf']; raw = base64.b64decode(d['bin'])
        def acc(i):
            a = g['accessors'][i]; v = g['bufferViews'][a['bufferView']]; return np.frombuffer(raw, DT[a['componentType']], a['count'] * NC[a['type']], v.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(a['count'], -1)
        nodes = g['nodes']; s.names = [nodes[i]['name'] for i in g['skins'][0]['joints']]; s.ix = {n: i for i, n in enumerate(s.names)}; s.head = -acc(g['skins'][0]['inverseBindMatrices']).reshape(-1, 4, 4)[:, 3, :3].astype(float); par = np.full(len(s.names), -1)
        for i, n in enumerate(nodes[:len(s.names)]): par[[c for c in n.get('children', []) if c < len(s.names)]] = i
        s.parent = par; s.bare = float((nodes[0].get('extras') or {}).get('bare', 0.)); q = np.load(pieces or (HERE if VIEW == 'viewer' else V3 + VIEW + '/') + 'pieces.npz'); M = {m['name']: m['primitives'][0] for m in g['meshes']}; s.pieces = []; o = 0; raws = []; feet = 'foot' in q['name']          # bare: how much lower she stands barefoot (sleeveless outfit); models from before the bare feet wear the shoes with both outfits
        for m, name, a, n in zip(q['mesh'], q['name'], q['start'], q['count']):
            m, name = str(m), str(name); ids = q['ids'][o:o + n]; ap = q['apose'][o:o + n]; o += n
            if m not in M or ('HairP' in M and m.startswith('Hair') and m.startswith('HairP') != (shot.HAIR == 'P')): continue
            at = M[m]['attributes']; assert a + n <= g['accessors'][at['POSITION']]['count'], 'check/pieces.npz belongs to another model'
            I = acc(M[m]['indices']).reshape(-1, 3).astype(np.int64); I = I[(I[:, 0] >= a) & (I[:, 0] < a + n)] - a; raws.append([m.replace('HairP', 'Hair'), 'hair' if name.startswith('hair') else name, None, I, ids, ap] + [acc(at[k])[a:a + n] for k in ('POSITION', 'JOINTS_0', 'WEIGHTS_0')])
        for x in raws:          # the exporter gives the start of the arms twice, as it is to the sleeveless outfit and drawn in under the sleeve to the uniform: put together again, one arm for each
            if x[0] in ('BodyInner', 'BodySleeve'): x[2] = 'inner' if x[0] == 'BodyInner' else 'uniform'
            if x[2] and x[1] in ('arm', 'armR'): y = next(y for y in raws if y[0] == 'Body' and y[1] == x[1] and y[2] in (None, 'low')); y[2] = 'low'; x[:] = ['Body', x[1], x[2], np.r_[y[3], x[3] + len(y[4])]] + [np.concatenate([b, a]) for b, a in zip(y[4:], x[4:])]
        two = any(x[0] == 'Body' and x[2] == 'uniform' for x in raws); raws = [x for x in raws if not (two and x[2] == 'low')]; [x.__setitem__(2, 'uniform') for x in raws if x[2] == 'low']
        for m, name, wear, I, ids, ap, Vx, Jx, Wx in raws:
            P = Piece(); u, f, inv = np.unique(ids, return_index=True, return_inverse=True); P.name = name if m != 'HairFront' else 'hair_front'; P.mesh = m; P.outfit = 'inner' if m.endswith('Inner') else 'uniform' if m == 'Cloth' or (m == 'ClothShoes' and feet) else 'both'
            P.outfit = wear or P.outfit; P.ids = u; P.A = ap[f].astype(float); P.V = Vx[f].astype(float); P.J = Jx[f].astype(np.int64); P.W = Wx[f].astype(float); T = inv.reshape(-1)[I]; P.T = T[(T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 2] != T[:, 0])]
            E = np.sort(np.concatenate([P.T[:, [1, 2]], P.T[:, [2, 0]], P.T[:, [0, 1]]]), 1); _, k, c = np.unique(E[:, 0] * len(u) + E[:, 1], return_inverse=True, return_counts=True); b = (c[k.reshape(-1)] == 1); P.bt = b.reshape(3, -1).T; P.edge = np.zeros(len(u), bool); P.edge[E[b].ravel()] = True          # bt[t, i]: the side opposite corner i has no neighbour
            e1, e2 = P.A[P.T[:, 1]] - P.A[P.T[:, 0]], P.A[P.T[:, 2]] - P.A[P.T[:, 0]]; ar = np.linalg.norm(np.cross(e1, e2), axis=1) / 6; P.area = np.zeros(len(u)); [np.add.at(P.area, P.T[:, k], ar) for k in range(3)]; s.pieces.append(P)
    def of(s, wear): return [p for p in s.pieces if p.outfit in ('both', wear)]
    def dense(s, p): D = np.zeros((len(p.V), len(s.names))); np.add.at(D, (np.arange(len(p.V))[:, None], p.J), p.W); return D
    def pose(s, p, M):
        """M: (bones, 3, 4) world matrices -> vertices, metres"""
        R = np.ascontiguousarray(M[:, :, :3], float); t = M[:, :, 3] - np.einsum('bij,bj->bi', R, s.head); X = np.empty_like(p.V); _skin(p.V, p.J, p.W, R, np.ascontiguousarray(t), X); return X
JS = """(()=>{const a=api;a.state.blink=false;const N=%s;window.dump=(w,id,at,settle)=>{if(a.state.wear!==w)a.wear(w);a.pose(id);const o=[],h=1/60;let n=0;const go=k=>{for(;n<k;n++)a.step(h);};for(const t of at){go(Math.round((settle+t)*60)+1);const f=new Float32Array(N.length*12);N.forEach((b,i)=>{const e=a.bones[b].matrixWorld.elements;for(let r=0;r<3;r++)for(let c=0;c<4;c++)f[i*12+r*4+c]=e[c*4+r];});let s='';const u=new Uint8Array(f.buffer);for(let i=0;i<u.length;i+=4096)s+=String.fromCharCode.apply(null,u.subarray(i,i+4096));o.push(btoa(s));}return [w,id,at,o];};})()"""
def plan(step=.25, ids=None, tpose=True):
    """[(pose, times, seconds to settle)]: stills after 1.5 s, loops after whole rounds of at least 1.5 s, sampled every `step` seconds (short loops at least eight times)"""
    P = {p['id']: p for p in json.load(open(V3 + VIEW + '/poses.json'))['poses']}; o = [('idle', [0., 1., 2., 3.], 1.5)] + ([('tpose', [0.], 1.5)] if tpose else [])
    for i, p in P.items():
        if i == 'idle': continue
        if not p['dur']: o.append((i, [0.], 1.5)); continue
        n = max(8, int(round(p['dur'] / step))); o.append((i, [round(p['dur'] * k / n, 4) for k in range(n)], p['dur'] * np.ceil(1.5 / p['dur'])))
    return [q for q in o if ids is None or q[0] in ids]
def dump(model, wears=('uniform', 'inner'), pl=None, procs=2, view=None, raw=False):
    """{outfit: [(label, bone matrices (bones, 3, 4))]}, from the page itself; raw: the poses as they were made for the bare body, without what armfit.py found"""
    pl = pl or plan(); jobs = []; os.makedirs(shot.TMP, exist_ok=True); tag = hashlib.md5(repr((os.getpid(), wears, pl)).encode()).hexdigest()[:8]; ch = [(w, k) for w in wears for k in range(max(1, procs // len(wears)))]; out = {w: [] for w in wears}
    for w, k in ch: n = max(1, procs // len(wears)); jobs.append(dict(query='noui=1', view=view or VIEW, w=64, h=64, save=shot.TMP + f'{tag}_{w}{k}.json', steps=[[None, ("for(const k in api.clips)delete api.clips[k].wear;" if raw else '') + JS % json.dumps(model.names)]] + [[None, f"dump('{w}','{i}',{json.dumps(t)},{s})"] for i, t, s in pl[k::n]]))
    assert shot.run(jobs), 'the page did not run'; got = {}
    for j in jobs:
        for w, i, at, o in json.load(open(j['save'])): got[w, i] = [(i if len(at) == 1 else f'{i}@{t:.2f}', np.frombuffer(base64.b64decode(b), np.float32).reshape(-1, 3, 4).astype(float)) for t, b in zip(at, o)]
        os.remove(j['save'])
    for w in wears: [out[w].extend(got[w, i]) for i, _, _ in pl]
    return out
