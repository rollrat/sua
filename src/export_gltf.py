"""model + rig + textures -> VRM 1.0 / GLB.   python export_gltf.py [tex size cap] [out name] [jpg quality] [uniform | inner | both]          which outfit goes in; "both" is for our own viewer and the .blend, where one of them is hidden
HAIR=A or HAIR=P in the environment takes the long hair or the ponytail (see style.py), e.g.  HAIR=P python export_gltf.py 4096 character_ponytail 93;  HAIR=AP python export_gltf.py 2048 web 88 both  puts both into the file of the viewer.
Names that start with web carry tangents for the viewer.  MODEL=file.pkl and TEXDIR=folder/ read another model or other textures.
glTF space: metres, Y up, facing +Z, character's left = +X.  Bind pose = T-pose; the modelling A-pose is recovered exactly by skinning.  Helper bones carry VRMC_node_constraint, hair and skirt VRMC_springBone.
Beside the model: <name>.pieces.json (which vertices of a mesh belong to which piece) and .pieces.npz (the same with vertex numbers and A-pose positions), for the checks in ../check."""
import paths
import sys, os, json, struct, pickle, io, numpy as np, cv2
from lib.core import *
import model as md, rig as rg, pose as ps, skel as sk, expr, style
BLD, TEX, OUT = paths.ROOT + 'build/', os.environ.get('TEXDIR') or paths.ROOT + 'textures/', os.environ.get('OUTDIR') or paths.ROOT + 'export/'
g3 = lambda V: np.stack([V[:, 0], V[:, 2], -V[:, 1]], 1)
import copy
MESH = dict(Face='Face', Eye='Eye', Body='Body', Cloth='Cloth', ClothShoes='Cloth', Hair='Hair', HairFront='HairFront', BodyInner='Body', ClothInner='Cloth', BodySleeve='Body', **{k: k for h in list(style.PIECES)[1:] for k in ('H' + h[1:], 'H' + h[1:] + 'Front')})          # mesh -> material.  Cloth and ClothShoes (socks and loafers): uniform, *Inner: the white top and shorts with the shoulders and the bare feet that show with them.  HairP, HairPFront: a second hairstyle beside the first
ATLAS = dict(face='Face', eye='Eye', skin='Body', cloth='Cloth', hair='Hair')

def split(p, keep=None):
    """per-corner uv -> unique vertices.  returns source vertex ids, uv, triangles"""
    key = {}; ids, uv, T = [], [], []
    for fi, (f, u) in enumerate(zip(p.F, p.UV)):
        if keep is not None and not keep[fi]: continue
        q = []
        for v, w in zip(f, u):
            k = (v, round(float(w[0]), 6), round(float(w[1]), 6))
            if k not in key: key[k] = len(ids); ids.append(v); uv.append(w)
            q.append(key[k])
        pts = p.V[list(f)]
        if len(q) == 4 and np.linalg.norm(pts[0] - pts[2]) > np.linalg.norm(pts[1] - pts[3]) * 1.0001: T += [(q[0], q[1], q[3]), (q[1], q[2], q[3])]
        else:
            for i in range(1, len(q) - 1): T.append((q[0], q[i], q[i + 1]))
    T = np.array(T); a, b, c = p.V[np.array(ids)[T[:, 0]]], p.V[np.array(ids)[T[:, 1]]], p.V[np.array(ids)[T[:, 2]]]; ok = np.linalg.norm(np.cross(b - a, c - a), axis=1) > 1e-7; return np.array(ids), np.array(uv), T[ok]
def tangents(P, N, uv, T):
    e1, e2 = P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]; d1, d2 = uv[T[:, 1]] - uv[T[:, 0]], uv[T[:, 2]] - uv[T[:, 0]]; det = d1[:, 0] * d2[:, 1] - d2[:, 0] * d1[:, 1]; s = np.where(det < 0, -1., 1.); t = normalize((e1 * d2[:, 1:2] - e2 * d1[:, 1:2]) * s[:, None]); b = normalize((e2 * d1[:, :1] - e1 * d2[:, :1]) * s[:, None])
    A, B = np.zeros_like(P), np.zeros_like(P); w = np.linalg.norm(np.cross(e1, e2), axis=1, keepdims=True)
    for k in range(3): np.add.at(A, T[:, k], t * w); np.add.at(B, T[:, k], b * w)
    t = A - N * (A * N).sum(1, keepdims=True); bad = np.linalg.norm(t, axis=1) < 1e-9; t[bad] = np.cross(N[bad], [.3, .8, .5]); t = normalize(t); h = np.where((np.cross(N, t) * B).sum(1) < 0, -1., 1.); return np.c_[t, h]
def face_targets(L):
    """{piece name: {expression: (dV, dN)}} for the head group (world space); kept on disk until something about the face changes"""
    import inspect, hashlib, face, eyes, headfit; h = hashlib.md5(b''.join(open(m.__file__, 'rb').read() for m in (face, eyes, expr, headfit, sk)) + inspect.getsource(_face_targets).encode() + b''.join(inspect.getsource(f).encode() for f in (md.head, md.head_topology, md.eye_parts, md.mouth_inside, md.finished, md.finished_old, md.loops, md.ring_normals)) + open(paths.ROOT + 'assets/head_fit.npz', 'rb').read()); [h.update(np.round(p.V, 5).tobytes()) for p in L if p.name == 'head' or p.atlas == 'eye']; return cached('expressions', lambda: _face_targets(L), h.hexdigest())
def _face_targets(L):
    base = {p.name: p for p in L}; out = {}; E = dict(expr.EXPR)
    for e, P in E.items():
        V, F, uv, N = md.head(P); out.setdefault('head', {})[e] = (sk.h2w(V) - base['head'].V, N - base['head'].N); ep = md.eye_parts(P)
        for nm, (v, f, u) in ep.items():
            d = sk.h2w(v) - base[nm].V; n = vnormals(sk.h2w(v), f) - vnormals(base[nm].V, base[nm].F); out.setdefault(nm, {})[e] = (d, n); out.setdefault(nm + 'R', {})[e] = (d * (-1, 1, 1), n * (-1, 1, 1))
    # one-sided blinks
    for nm in out:
        for side, sg in (('blinkLeft', 1), ('blinkRight', -1)): x = base[nm].V[:, 0] * sg; w = smooth01(x, -.2, .2)[:, None]; dV, dN = out[nm]['blink']; out[nm][side] = (dV * w, dN * w)
        dV, dN = out[nm].pop('wink'); mV, mN = out[nm].pop('winkmouth'); w = smooth01(base[nm].V[:, 0], -.2, .2)[:, None]; out[nm]['winkLeft'] = (dV * w + mV, dN * w + mN)
    return out
class Buf:
    def __init__(s): s.b = bytearray(); s.views, s.acc = [], []
    def view(s, raw, target=None):
        while len(s.b) % 4: s.b.append(0)
        v = dict(buffer=0, byteOffset=len(s.b), byteLength=len(raw)); s.b += raw
        if target: v['target'] = target
        s.views.append(v); return len(s.views) - 1
    def add(s, a, typ, ct, target=None, mm=False, norm=False):
        a = np.ascontiguousarray(a); d = dict(bufferView=s.view(a.tobytes(), target), componentType=ct, count=len(a), type=typ)
        if mm: d['min'] = np.atleast_1d(a.min(0)).tolist(); d['max'] = np.atleast_1d(a.max(0)).tolist()
        if norm: d['normalized'] = True
        s.acc.append(d); return len(s.acc) - 1
    def sparse(s, D, n):
        """sparse vec3 accessor for morph deltas"""
        i = np.nonzero(np.abs(D).max(1) > 1e-6)[0]; f = D.astype(np.float32)
        if len(i) == 0: i = np.array([0])
        d = dict(componentType=5126, count=n, type='VEC3', min=np.minimum(f[i].min(0), 0).tolist(), max=np.maximum(f[i].max(0), 0).tolist(), sparse=dict(count=len(i), indices=dict(bufferView=s.view(i.astype(np.uint32).tobytes()), componentType=5125), values=dict(bufferView=s.view(f[i].tobytes())))); s.acc.append(d); return len(s.acc) - 1
HUM = {'Hips': 'hips', 'Spine': 'spine', 'Chest': 'chest', 'UpperChest': 'upperChest', 'Neck': 'neck', 'Head': 'head'}
for s_, S_ in (('L', 'left'), ('R', 'right')):
    HUM.update({f'{n_}_{s_}': S_ + n_ for n_ in ('Eye', 'Shoulder', 'UpperArm', 'LowerArm', 'Hand', 'UpperLeg', 'LowerLeg', 'Foot', 'Toes')})
    for f_ in ('Index', 'Middle', 'Ring', 'Little'):
        for i_, n_ in (('1', 'Proximal'), ('2', 'Intermediate'), ('3', 'Distal')): HUM[f'{f_}{i_}_{s_}'] = S_ + f_ + n_
    for i_, n_ in (('1', 'Metacarpal'), ('2', 'Proximal'), ('3', 'Distal')): HUM[f'Thumb{i_}_{s_}'] = S_ + 'Thumb' + n_
R6 = lambda v: [round(float(x), 6) for x in v]
def constraint(c, nid):
    """VRMC_node_constraint of a helper bone; all rest rotations are identity, so it does exactly what pose.constraint does"""
    k = dict(source=nid[c['source']], weight=round(float(c['weight']), 4)); k.update(dict(rollAxis=c['axis']) if c['type'] == 'roll' else {}); return dict(VRMC_node_constraint=dict(specVersion='1.0', constraint={c['type']: k}))
def ROOT(nodes): return next(i for i, n in enumerate(nodes) if n['name'] == 'Root')
def springs(nodes, nid, H, wear):
    """VRMC_springBone; the last joint of a chain is a node of its own at the tip"""
    at = {b['name']: b for b in rg.skeleton()}; K = rg.colliders(); G = list(dict.fromkeys((c['set'], c['group']) for c in K)); cols = [dict(node=nid[c['bone']] if c['bone'] else ROOT(nodes), shape=dict(sphere=dict(offset=R6(c['offset']), radius=round(c['radius'], 5))) if c['tail'] is None else dict(capsule=dict(offset=R6(c['offset']), tail=R6(c['tail']), radius=round(c['radius'], 5)))) for c in K]; sp = []
    for name, c in rg.chains():
        b = at[c[-1]]; nodes[nid[c[-1]]].setdefault('children', []).append(len(nodes)); nodes.append(dict(name=name + '_end', translation=R6(np.array(b['tail']) - np.array(b['head']))))
        if b['set'] == 'skirt' and wear == 'inner': continue
        J = [dict(node=nid[n], hitRadius=round(float(q['radius']), 5), stiffness=round(float(q['stiffness']), 4), gravityPower=round(float(q['gravity']), 4), gravityDir=[0., -1., 0.], dragForce=round(float(q['drag']), 4)) for n in c for q in [at[n]['spring']]]; J.append(dict(J[-1], node=len(nodes) - 1)); d = dict(name=name, joints=J, colliderGroups=[G.index((b['set'], g)) for g in rg.groups_of(c)]); sp.append(d)
        if at[c[0]]['spring'].get('center'): d['center'] = nid[at[c[0]]['spring']['center']]
    used = [g for _, g in G]; return dict(specVersion='1.0', colliders=cols, colliderGroups=[dict(name=g if used.count(g) == 1 else f'{k}_{g}', colliders=[i for i, c in enumerate(K) if (c['set'], c['group']) == (k, g)]) for k, g in G], springs=sp)
EARS = .325, .765          # where the ears lie in the texture of the face: farther than this from the middle, and lower than that (see SPOT in atlas.py)
def image(name, kind, cap, q, png=False):
    im = cv2.imread(TEX + f'T_{name}_{kind}.png', cv2.IMREAD_COLOR)
    if name + kind == 'FaceBaseColor' and style.HAIR in style.EAR: h, w = im.shape[:2]; y = int(EARS[1] * h); x = int((.5 - EARS[0]) * w); k = np.array(style.EAR[style.HAIR])[::-1]; im[y:, :x], im[y:, w - x:] = (np.round(a * k).astype(np.uint8) for a in (im[y:, :x], im[y:, w - x:]))          # with both hairstyles in the file the viewer does it
    if im.shape[0] > cap: im = cv2.resize(im, (cap, cap), interpolation=cv2.INTER_AREA)
    ok, b = cv2.imencode('.png' if png else '.jpg', im, [cv2.IMWRITE_PNG_COMPRESSION, 9] if png else [cv2.IMWRITE_JPEG_QUALITY, q, cv2.IMWRITE_JPEG_SAMPLING_FACTOR, cv2.IMWRITE_JPEG_SAMPLING_FACTOR_444]); return b.tobytes(), 'image/png' if png else 'image/jpeg'
def outline_image(U, I, O, n=512):
    """outline width per vertex -> small texture (MToon reads the green channel), gaps between the uv islands filled with the nearest value"""
    a = np.zeros((n, n), np.uint8); c = np.zeros((n, n), np.uint8); q = np.round(U * n * 16 - 8).astype(np.int32); v = np.round(255 * O[I].mean(1)).astype(int)
    for t, w in zip(I, v): cv2.fillConvexPoly(a, q[t], int(w), cv2.LINE_8, 4); cv2.fillConvexPoly(c, q[t], 255, cv2.LINE_8, 4)
    _, lb = cv2.distanceTransformWithLabels(255 - c, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL); ys, xs = np.nonzero(c); lut = np.zeros(lb.max() + 1, np.uint8); lut[lb[ys, xs]] = a[ys, xs]; a = cv2.blur(lut[lb], (3, 3)); ok, b = cv2.imencode('.png', np.repeat(a[..., None], 3, 2), [cv2.IMWRITE_PNG_COMPRESSION, 9]); return b.tobytes()
HID, PULL = .095, .0028          # m down the upper arm.  Nearer to the shoulder than HID the skin lies unseen in the sleeve (which ends at .169): in the uniform it is drawn in by PULL there, so it cannot come through the sleeve
def drawn(far): t = np.clip((HID - far) / .015, 0, 1); return t * t * (3 - 2 * t)          # 0 at the cut (same ring on both sides), 1 from .08 upwards
def plugs(L, W):
    """closes the sleeves inside: from the deepest row of the lining a ring of cloth runs to the arm and ends in its flesh, so nobody looks past the arm into the empty bodice.  It moves with the lining on one side and with the arm on the other; adds its weights to W"""
    import cloth, body; sk = body.sk; D = {p.name: p for p in L}; C = cloth.SNC; out = []; unit = lambda v: v / np.linalg.norm(v, axis=-1, keepdims=True)
    for t in ('', 'R'):
        if 'sleeve' + t not in D or os.environ.get('PLUG') == '0': continue
        p, q = D['sleeve' + t], D['arm' + t]; m = np.array([np.sign(p.V[:, 0].mean()), 1, 1]); a, o = unit(sk._a) * m, sk.SH * m; along = lambda V: (V - o) @ a; side = lambda V: unit(V - o - along(V)[:, None] * a); r = min(range(cloth.SNR, len(p.V) // C - 11), key=lambda r: along(p.V[r * C:(r + 1) * C]).mean()); ring = np.arange(r * C, (r + 1) * C)
        k = np.nonzero(np.abs(along(q.V) - 10.9) < 1.5)[0]; d = side(p.V[ring]); S = np.exp(-((1 - np.clip(d @ side(q.V[k]).T, -1, 1)) / .015 + ((along(q.V[k]) - 10.9) / .5) ** 2)); S /= S.sum(1, keepdims=True); x = q.V[k] - o; R = S @ np.linalg.norm(x - (x @ a)[:, None] * a, axis=1); Np = p.N if p.N is not None else vnormals(p.V, p.F); V = np.r_[p.V[ring], o + 10.9 * a + d * (R - .5)[:, None]]; F, U = [], []          # S: how much each skin vertex near the end of the ring counts for each column, so the edge at the arm is smooth
        for f, u in zip(p.F, p.UV):
            w = {v // C for v in f}
            if w == {r - 1, r}: F.append(tuple(v % C + C * (v // C == r - 1) for v in f)); U.append(np.asarray(u))
        n = sum(np.cross(V[f[1]] - V[f[0]], V[f[2]] - V[f[0]]) @ a for f in F)
        if n < 0: F, U = [f[::-1] for f in F], [u[::-1] for u in U]
        c = md.Piece('sleeve_in' + t, V, F, U, p.atlas, p.paint, N=np.r_[Np[ring], np.repeat(a[None], C, 0)], OW=np.zeros(len(V))); c.UV = U; W[c.name] = np.r_[W[p.name][ring], S @ W[q.name][k]]; out.append(c)
    return out
def barefoot(L, W, SK):
    """thickness of the soles she loses without shoes (m): height of the lowest point of the bare feet in the rest pose, where the loafers stand on the floor"""
    return min([float(ps.rest(p.V, W[p.name], SK)[:, 1].min()) for p in L if p.name in ('foot', 'footR')], default=0.)
def mesh_of(p):
    m, o = ATLAS[p.atlas], md.outfit(p.name)
    if (p.name[:-1] if p.name.endswith('R') else p.name) in ('sock', 'loafer', 'strap', 'sole'): return 'ClothShoes'
    return m + {'Cloth': dict(uniform='', both='Shoes', inner='Inner')[o], 'Body': 'Inner' if o == 'inner' else ''}.get(m, '')
def main(cap=4096, name='character', q=93, wear='uniform', vrm=True):
    os.makedirs(OUT, exist_ok=True); L = style.load(os.environ.get('MODEL')); SK = rg.skeleton(); W = rg.all_weights(L); nb = len(SK); nid = {b['name']: i for i, b in enumerate(SK)}; Hg = np.array([b['head'] for b in SK]); L = L + plugs(L, W); bare = barefoot(L, W, SK); down = np.array([0, bare if wear == 'inner' else 0., 0]); Hg = Hg - down          # the file with the sleeveless outfit alone stands barefoot on the floor; with both outfits in it the viewer lowers her (extras.bare)
    L = [p for p in L if wear == 'both' or md.outfit(p.name) in ('both', wear)]; FT = face_targets(L); ex = list(next(iter(FT.values())).keys())
    B = Buf(); prims = {m: [] for m in MESH}; stats = {}; parts = {m: [] for m in MESH}
    for p in L:
        N0 = p.N if p.N is not None else vnormals(p.V, p.F); bad = np.linalg.norm(N0, axis=1) < .5; N0 = np.where(bad[:, None], [0., -1., 0.], N0); VT, NT = ps.rest(p.V, W[p.name], SK, N0); VT = VT - down; m = mesh_of(p)
        jobs = [(m, None)]; ow = md.outline_width(p)
        if p.atlas == 'hair': A = p.k['A']; fr = np.array([A[g]['group'] in ('bang', 'bang_accent') for g in p.k['grp']]); h = 'H' + p.name[1:]; jobs = [(h, ~fr), (h + 'Front', fr)]
        whole = None; pull = np.zeros(len(VT)); jobs = [j + (False,) for j in jobs]
        if p.name in ('arm', 'armR'):          # cut across, with the normals and tangents of the uncut arm on both sides
            ce = Hg[nid['UpperArm_L']]; far = np.abs(VT[:, 0]) - abs(ce[0]); pull = drawn(far); low = np.array([far[list(f)].min() >= HID for f in p.F]);
            jobs = dict(both=[('Body', low, False), ('BodyInner', ~low, False), ('BodySleeve', ~low, True)], uniform=[('Body', None, True)], inner=[('Body', None, False)])[wear]
            i0, u0, t0 = split(p); key = lambda i, u: (int(i), round(float(u[0]), 6), round(float(u[1]), 6)); whole = {key(i, u): t for i, u, t in zip(i0, u0, tangents(VT[i0] * 100, NT[i0], u0, t0))}
        for mat, keep, under in jobs:
            ids, uv, T = split(p, keep); own = p
            if not len(ids): continue
            if under: own = copy.copy(p); own.V = p.V - N0 * pull[:, None] * PULL * 100
            P, N = VT[ids] - NT[ids] * pull[ids, None] * PULL * under, NT[ids]; tn = tangents(P * 100, N, uv, T) if whole is None else np.array([whole[key(i, u)] for i, u in zip(ids, uv)]); prims[mat].append((p, ids, uv, T, P, N, tn, ow[ids] * (1 - pull[ids] * under))); parts[mat].append((own, ids))
    meshes = []; used = []; RAW = {}
    for mat, stuff in MESH.items():
        if not prims[mat]: continue
        o = 0; Ps, Ns, Us, Ts, Is, Wi, Js = [], [], [], [], [], [], []; mor = {e: ([], []) for e in ex}
        Os = []
        for p, ids, uv, T, P, N, tn, ow in prims[mat]:
            Os.append(ow)
            w = W[p.name][ids]; k = np.argsort(-w, 1)[:, :4]; ww = np.take_along_axis(w, k, 1); ww /= ww.sum(1, keepdims=True); k = np.where(ww > 0, k, 0); Ps.append(P); Ns.append(N); Us.append(uv); Ts.append(tn); Is.append(T + o); Wi.append(ww); Js.append(k); o += len(ids)
            if mat in ('Face', 'Eye'):          # the head stands in the T pose as it was modelled, so the expressions need no change of pose
                for e in ex: dV, dN = FT.get(p.name, {}).get(e, (np.zeros_like(p.V), np.zeros_like(p.V))); mor[e][0].append(dV[ids]); mor[e][1].append(dN[ids])
        if stuff not in used: used.append(stuff)
        P, N, U, T4, I = np.concatenate(Ps), np.concatenate(Ns), np.concatenate(Us), np.concatenate(Ts), np.concatenate(Is); U = np.c_[U[:, 0], 1 - U[:, 1]]; tg = T4          # glTF v runs downwards; handedness follows the +Y normal map
        at = dict(POSITION=B.add(P.astype(np.float32), 'VEC3', 5126, 34962, True), NORMAL=B.add(normalize(N).astype(np.float32), 'VEC3', 5126, 34962), TEXCOORD_0=B.add(U.astype(np.float32), 'VEC2', 5126, 34962), JOINTS_0=B.add(np.concatenate(Js).astype(np.uint8 if nb < 256 else np.uint16), 'VEC4', 5121 if nb < 256 else 5123, 34962), WEIGHTS_0=B.add(np.concatenate(Wi).astype(np.float32), 'VEC4', 5126, 34962))
        if name.startswith('web'): at['TANGENT'] = B.add(tg.astype(np.float32), 'VEC4', 5126, 34962)          # only our own viewer needs it: with tangents three.js refuses the MToon shader and nothing but the face shows
        at['_OUTLINE'] = B.add(np.concatenate(Os).astype(np.float32), 'SCALAR', 5126, 34962)
        pr = dict(attributes=at, indices=B.add(I.astype(np.uint32).ravel(), 'SCALAR', 5125, 34963), material=used.index(stuff), mode=4); me = dict(name=mat, primitives=[pr])
        if mat in ('Face', 'Eye'): pr['targets'] = [dict(POSITION=B.sparse(g3(np.concatenate(mor[e][0])) / 100, len(P)), NORMAL=B.sparse(g3(np.concatenate(mor[e][1])), len(P))) for e in ex]; me['weights'] = [0.] * len(ex); me['extras'] = dict(targetNames=ex)
        meshes.append(me); stats[mat] = (len(P), len(I)); mat == 'BodySleeve' or RAW.setdefault(stuff, []).append((U, I, np.concatenate(Os)))
    # nodes: 0..nb-1 bones, then the tips of the chains, then the meshes
    nodes = [dict(name=b['name'], translation=R6(Hg[i] - (Hg[nid[b['parent']]] if b['parent'] else 0))) for i, b in enumerate(SK)]
    for i, b in enumerate(SK):
        if b['parent']: nodes[nid[b['parent']]].setdefault('children', []).append(i)
        if 'con' in b: nodes[i]['extensions'] = constraint(b['con'], nid)
    nodes.append(dict(name='Root', children=[0])); spring = springs(nodes, nid, Hg, wear); root = ROOT(nodes)          # Root stands on the floor and never moves by itself; the floor collider of the skirt hangs on it
    ibm = np.tile(np.eye(4, dtype=np.float32), (nb, 1, 1)); ibm[:, 3, :3] = -Hg; ia = B.add(ibm.reshape(nb, 16), 'MAT4', 5126); mn = []
    for k, me in enumerate(meshes): nodes.append(dict(name=me['name'], mesh=k, skin=0)); mn.append(len(nodes) - 1)
    imgs, texs = [], []
    def tex(n, kind, c, png=False): b, mt = image(n, kind, c, q, png); imgs.append(dict(name=f'T_{n}_{kind}', bufferView=B.view(b), mimeType=mt)); texs.append(dict(source=len(imgs) - 1, sampler=0)); return len(texs) - 1
    mats = []; TX = {}
    for m in used:
        n = style.tex(m); k = m if not m.startswith('Hair') else 'HairFront' if m.endswith('Front') else 'Hair'
        if n not in TX: TX[n] = (tex(n, 'BaseColor', cap, n == 'Eye'), tex(n, 'Normal', cap) if n not in ('Eye', 'Face') else None, tex(n, 'ORM', cap if n == 'Cloth' else min(cap, 2048 if n.startswith('Hair') else 1024)))
        b, nm, om = TX[n]; d = dict(name='M_' + m, pbrMetallicRoughness=dict(baseColorTexture=dict(index=b), metallicFactor=0., roughnessFactor=1., metallicRoughnessTexture=dict(index=om)), occlusionTexture=dict(index=om, strength=.8), doubleSided=k in ('Eye', 'Hair', 'HairFront'))
        if nm is not None: d['normalTexture'] = dict(index=nm, scale=1.)
        sh = dict(Face=(.93, .66, .62), Body=(.93, .66, .62), Cloth=(.60, .61, .74), Hair=(.45, .45, .54), HairFront=(.45, .45, .54), Eye=(.86, .82, .88))[k]; mt = dict(specVersion='1.0', shadeColorFactor=list(sh), shadeMultiplyTexture=dict(index=b), shadingShiftFactor=-.05, shadingToonyFactor=.88 if m in ('Face', 'Body', 'Eye') else .72, giEqualizationFactor=.9, parametricRimColorFactor=[.02, .02, .025] if k in ('Hair', 'HairFront') else [.10, .10, .12], parametricRimFresnelPowerFactor=4., rimLightingMixFactor=1., outlineWidthMode='none' if m in ('Eye',) else 'worldCoordinates', outlineWidthFactor=dict(Eye=0., Face=.0009, Body=.0007, Cloth=.0007).get(m, .0005), outlineColorFactor=dict(Face=(.107, .0196, .0149), Body=(.107, .0196, .0149), Cloth=(.03, .03, .05)).get(m, (.004, .004, .005)), outlineLightingMixFactor=0.)
        if m != 'Eye': imgs.append(dict(name=f'T_{m}_Outline', bufferView=B.view(outline_image(*[np.concatenate(x) for x in zip(*[(u, i + o, w) for (u, i, w), o in zip(RAW[m], np.cumsum([0] + [len(x[0]) for x in RAW[m]]))])])), mimeType='image/png')); texs.append(dict(source=len(imgs) - 1, sampler=0)); mt['outlineWidthMultiplyTexture'] = dict(index=len(texs) - 1)          # no lines inside lids and lips, a finer one on the nose
        d['extensions'] = dict(VRMC_materials_mtoon=mt); mats.append(d)
    ext = {}; eyes = [k for k, me in enumerate(meshes) if me['name'] in ('Face', 'Eye')]; bind = lambda e, w=1.: [dict(node=mn[k], index=ex.index(e), weight=w) for k in eyes]
    obl = lambda e: 'block' if e in ('happy', 'winkLeft') else 'blend' if e in ('relaxed', 'deadpan', 'smug') else 'none'; omo = lambda e: 'blend' if e in ('happy', 'surprised', 'laugh') else 'none'
    mk = lambda es: {e: dict(isBinary=False, overrideBlink=obl(e), overrideLookAt='none', overrideMouth=omo(e), morphTargetBinds=bind(e)) for e in es}
    pre = mk(('happy', 'angry', 'sad', 'relaxed', 'surprised', 'aa', 'ih', 'ou', 'ee', 'oh', 'blink', 'blinkLeft', 'blinkRight')); cus = mk(('smile', 'laugh', 'deadpan', 'shy', 'pout', 'smug', 'troubled', 'squint', 'winkLeft'))
    ext['VRMC_vrm'] = dict(specVersion='1.0', meta=dict(name='Student', version='1.0', authors=['youngbin201'], licenseUrl='https://vrm.dev/licenses/1.0/', avatarPermission='everyone', allowExcessivelyViolentUsage=False, allowExcessivelySexualUsage=False, commercialUsage='personalNonProfit', allowPoliticalOrReligiousUsage=False, allowAntisocialOrHateUsage=False, creditNotation='required', allowRedistribution=True, modification='allowModificationRedistribution'),
        humanoid=dict(humanBones={v: dict(node=nid[k]) for k, v in HUM.items()}), firstPerson=dict(meshAnnotations=[dict(node=k, type='auto') for k in mn]), lookAt=dict(type='bone', offsetFromHeadBone=[0., .092, .075], rangeMapHorizontalInner=dict(inputMaxValue=90., outputScale=6.), rangeMapHorizontalOuter=dict(inputMaxValue=90., outputScale=9.), rangeMapVerticalDown=dict(inputMaxValue=90., outputScale=7.), rangeMapVerticalUp=dict(inputMaxValue=90., outputScale=7.)), expressions=dict(preset=pre, custom=cus))
    ext['VRMC_springBone'] = spring
    nodes[0]['extras'] = dict(poses=rg.poses(wear), **(dict(bare=round(bare, 6)) if wear == 'both' and bare else {}), **(dict(hair={k: dict(bones=[b['name'] for b in SK if b['set'] == h], ear=style.EAR.get(k, (1, 1, 1))) for h, k in style.PIECES.items()}) if len(style.PIECES) > 1 else {}))          # hair: which bones belong to which hairstyle, if there are two to choose from
    J = dict(asset=dict(version='2.0', generator='procedural character pipeline'), scene=0, scenes=[dict(nodes=[root] + mn)], nodes=nodes, meshes=meshes, skins=[dict(joints=list(range(nb)), inverseBindMatrices=ia, skeleton=0)], materials=mats, textures=texs, images=imgs, samplers=[dict(magFilter=9729, minFilter=9987, wrapS=10497, wrapT=10497)], accessors=B.acc, bufferViews=B.views, buffers=[dict(byteLength=len(B.b))], extensionsUsed=['VRMC_vrm', 'VRMC_springBone', 'VRMC_materials_mtoon', 'VRMC_node_constraint'], extensions=ext)
    while len(B.b) % 4: B.b.append(0)
    J['buffers'][0]['byteLength'] = len(B.b); js = json.dumps(J, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4); fn = OUT + name + ('.vrm' if vrm else '.glb')
    with open(fn, 'wb') as f: f.write(struct.pack('<III', 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(B.b))); f.write(struct.pack('<II', len(js), 0x4E4F534A)); f.write(js); f.write(struct.pack('<II', len(B.b), 0x004E4942)); f.write(bytes(B.b))
    R, o = {}, []
    for m, q in parts.items():
        k = 0
        for p, ids in q: R.setdefault(m, []).append(dict(name=p.name, start=k, count=len(ids))); o.append((m, p.name, k, ids, p.V[ids])); k += len(ids)
    json.dump(R, open(OUT + name + '.pieces.json', 'w'), indent=0); np.savez_compressed(OUT + name + '.pieces.npz', mesh=[a[0] for a in o], name=[a[1] for a in o], start=[a[2] for a in o], count=[len(a[3]) for a in o], ids=np.concatenate([a[3] for a in o]).astype(np.int32), apose=np.concatenate([a[4] for a in o]).astype(np.float32))
    print(fn, round((len(js) + len(B.b)) / 1e6, 2), 'MB  bones', nb, 'verts/tris', stats, 'total', sum(v for v, _ in stats.values()), sum(t for _, t in stats.values()), 'expr', len(ex)); return fn
if __name__ == '__main__': a = sys.argv[1:]; main(int(a[0]) if a else 4096, a[1] if len(a) > 1 else style.FILE, int(a[2]) if len(a) > 2 else 93, a[3] if len(a) > 3 else 'uniform')
