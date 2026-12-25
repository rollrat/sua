"""머리 모양 재료를 만든다: viewer/hair.json(model.json 뒤에 이어 붙일 메시·뼈·흔들림).   python make_hair.py
T 양갈래, R 땋은 양갈래, N 낮은 똥머리: 포니테일의 앞머리와 결을 쓰고, 뒤통수를 묶는 점으로 새로 빗어 넘긴다.  B 단발: 긴 생머리를 가닥대로 줄인다"""
import json, base64, re, numpy as np
from scipy.spatial import cKDTree
from scipy.interpolate import PchipInterpolator
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
m = json.load(open('viewer/model.json')); g = m['gltf']; b = base64.b64decode(m['bin']); V = lambda *a: np.array(a, float)
unit = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12); smooth = lambda x, a, c: (lambda t: t * t * (3 - 2 * t))(np.clip((np.asarray(x, float) - a) / (c - a), 0, 1))
def acc(i):
    a = g['accessors'][i]; v = g['bufferViews'][a['bufferView']]; n = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}[a['type']]; t = np.dtype({5121: 'u1', 5123: '<u2', 5125: '<u4', 5126: '<f4'}[a['componentType']])
    o = v.get('byteOffset', 0) + a.get('byteOffset', 0); st = v.get('byteStride') or t.itemsize * n; c = a['count']; raw = np.frombuffer(b, 'u1', st * (c - 1) + t.itemsize * n, o)
    x = np.lib.stride_tricks.as_strided(raw, (c, t.itemsize * n), (st, 1)).copy().view(t).reshape(c, n); return x / np.iinfo(t).max if a.get('normalized') else x
node = {n.get('name'): i for i, n in enumerate(g['nodes']) if 'mesh' not in n}; par = {c: i for i, n in enumerate(g['nodes']) for c in n.get('children', [])}
wpos = lambda i: V(*g['nodes'][i].get('translation', [0, 0, 0])) + (wpos(par[i]) if i in par else 0); SKIN = g['skins'][0]['joints']; HEAD = wpos(node['Head'])
def mesh(name):
    n = next(n for n in g['nodes'] if n.get('name') == name and 'mesh' in n); p = g['meshes'][n['mesh']]['primitives'][0]; A = p['attributes']; P = acc(A['POSITION']).astype(float); F = acc(p['indices']).reshape(-1, 3).astype(int)
    w = np.unique(np.round(P, 5), axis=0, return_inverse=True)[1].ravel(); E = w[F]; N = w.max() + 1; l = connected_components(coo_matrix((np.ones(len(E) * 2), (np.r_[E[:, 0], E[:, 1]], np.r_[E[:, 1], E[:, 2]])), shape=(N, N)), False)[1][w]
    j = acc(A['JOINTS_0']).astype(int); ww = acc(A['WEIGHTS_0']).astype(float); return dict(P=P, N=acc(A['NORMAL']).astype(float), U=acc(A['TEXCOORD_0']).astype(float), F=F, c=l, J=j, W=ww, O=acc(A['_OUTLINE']).astype(float).ravel())
HA, HAF, HP, HPF, FACE = (mesh(n) for n in ('Hair', 'HairFront', 'HairP', 'HairPFront', 'Face'))

# ---------------------------------------------------------------- 붙일 조각을 모으는 곳
class Style:
    def __init__(s, id): s.id = id; s.mesh = {'': [], 'Front': []}; s.bones = []; s.springs = []; s.clones = {}
    def bone(s, name, parent, at): s.bones.append((name, parent, np.asarray(at, float))); return name
    def chain(s, name, pts, spring, groups):          # pts: 관절 위치, 마지막은 끝점
        p = 'Head'; L = []
        for k, x in enumerate(pts): n = f'{name}_{k + 1}' if k < len(pts) - 1 else f'{name}_end'; s.bone(n, p, x); L.append(n); p = n
        K = len(L); s.springs.append(dict(name=name, joints=[(n, {q: (float(np.interp(k / max(1, K - 2), np.linspace(0, 1, len(v)), v)) if isinstance(v, (list, tuple)) else v) for q, v in spring.items()}) for k, n in enumerate(L)], groups=groups)); return L[:-1]
    def clone(s, name):          # 원래 뼈 하나를 이 머리 것으로 복사한 이름
        m0 = re.match(r'(.*)_(\d+)$', name)
        if not m0 or not re.match('Hair|Bangs', name): return name
        c = m0[1]; new = c.replace('Bangs_', 'BangsX_').replace('_', s.id + '_', 1)
        if c not in s.clones:
            s.clones[c] = new; q = next(q for q in g['extensions']['VRMC_springBone']['springs'] if q['name'] == c); p = 'Head'; L = []
            for j in q['joints']: o = g['nodes'][j['node']]['name']; n = o.replace(c, new); s.bone(n, p, wpos(j['node'])); p = n; L.append((n, {k: v for k, v in j.items() if k not in ('node', 'gravityDir')}))
            s.springs.append(dict(name=new, joints=L, groups=q['colliderGroups']))
        return f'{new}_{m0[2]}'
    def add(s, P, F, U, W, N=None, O=None, part=''):          # W: [(뼈 이름, 정점마다의 무게)]
        if N is None: N = normals(P, F)
        s.mesh[part].append((P, F, U, W, N, np.ones(len(P)) if O is None else O))
    def copy(s, M, comps, part='', warp=None, bone=None):          # 원래 메시의 조각을 (옮겨서) 가져온다
        f = np.isin(M['c'][M['F'][:, 0]], comps) if comps is not None else np.ones(len(M['F']), bool); F = M['F'][f]; v, F = np.unique(F, return_inverse=True); F = F.reshape(-1, 3); P, N = M['P'][v], M['N'][v]
        if warp: P, N = warp(P, N)
        if bone: W = [(bone, np.ones(len(v)))]
        else:
            W = {}
            for k in range(4):
                for q in np.unique(M['J'][v, k]):
                    w = np.where(M['J'][v, k] == q, M['W'][v, k], 0.)
                    if w.max() > 0: n = s.clone(g['nodes'][SKIN[q]]['name']); W[n] = W.get(n, 0) + w
            W = list(W.items())
        s.add(P, F, M['U'][v], W, N, M['O'][v], part)
def normals(P, F):
    fn = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]); q = np.unique(np.round(P, 6), axis=0, return_inverse=True)[1].ravel(); S = np.zeros((q.max() + 1, 3)); [np.add.at(S, q[F[:, k]], fn) for k in range(3)]; return unit(S[q])
def grid(X, wrap=False):          # X[i, j]
    n, c = X.shape[:2]; i, j = np.meshgrid(np.arange(n - 1), np.arange(c - 1), indexing='ij'); a = (i * c + j).ravel(); return X.reshape(-1, 3), np.r_[np.c_[a, a + 1, a + c], np.c_[a + 1, a + c + 1, a + c]]
def outward(P, F, c): fn = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]); return F if (fn * (P[F].mean(1) - c)).sum() > 0 else F[:, ::-1]
mir = V(-1, 1, 1)

# ---------------------------------------------------------------- 두상: 포니테일의 빗어 넘긴 면을 매끈하게 한 껍질
C0 = V(0, 1.435, -.025)
big = [c for c in np.unique(HP['c']) if (HP['c'][HP['F'][:, 0]] == c).sum() > 2000]; shell = HP['P'][np.isin(HP['c'], big)]; shell = np.r_[shell, shell * mir, HPF['P'][HPF['P'][:, 1] > 1.50], HPF['P'][HPF['P'][:, 1] > 1.50] * mir]; _d = unit(shell - C0); _r = np.linalg.norm(shell - C0, axis=1)
near_tie = _d @ unit(V(0, 1.505, -.13) - C0) > .955; keep = ~near_tie; _t = cKDTree(_d[keep]); _rk = _r[keep]
def R(d):          # 방향 -> 껍질까지의 거리
    d = unit(d); ds, i = _t.query(d, 60); h = np.maximum(.16, ds[:, -1:] * .6); w = np.exp(-(ds / h) ** 2); hi = np.quantile(_rk[i], .75, axis=1); return .5 * (w * _rk[i]).sum(1) / w.sum(1) + .5 * hi
def slerp(a, c, t): o = np.arccos(np.clip((a * c).sum(-1, keepdims=True), -1, 1)); s = np.maximum(np.sin(o), 1e-6); return unit((np.sin((1 - t) * o) * a + np.sin(t * o) * c) / s)
def spline(P, n):
    P = np.asarray(P, float); k = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; f = PchipInterpolator(k, P); q = f(np.linspace(0, k[-1], 400)); k2 = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; t = np.linspace(0, k2[-1], n); return np.stack([np.interp(t, k2, q[:, i]) for i in range(3)], 1)
def comb(st, start, tie, front=None, over=None, locks=20, per=9, nt=30, lift=.010, groove=.0016, sides=(1, -1), u=(.588, .842), parted=None, r_off=.001, dull=(.30, .55)):
    """start: 결이 시작하는 곡선, tie: 묶는 점.  front: 곡선의 어느 만큼이 귀 위로 넘어가는지(정점마다 0~1), over: 그때 거치는 두 점"""
    n = locks * per + 1; X = spline(start, n); s = np.linspace(0, 1, n); A = unit(X - C0); T = np.broadcast_to(unit(tie - C0), A.shape); w = np.zeros(n) if front is None else front(X, s); t = np.linspace(0, 1, nt); W1, W2 = slerp(A, T, 1 / 3), slerp(A, T, 2 / 3)
    if over is not None: W1, W2 = unit(W1 + (unit(over[0] - C0) - W1) * w[:, None]), unit(W2 + (unit(over[1] - C0) - W2) * w[:, None])
    D = np.stack([(lambda a, b_, c: slerp(slerp(a, b_, k), slerp(b_, c, k), k))(slerp(A, W1, k), slerp(W1, W2, k), slerp(W2, T, k)) for k in t], 1); rr = R(D.reshape(-1, 3)).reshape(n, nt); rt = np.linalg.norm(tie - C0)
    ph = np.abs(np.sin(np.pi * locks * s)); jag = np.random.default_rng(3).uniform(.5, 1.2, locks)[np.minimum((s * locks).astype(int), locks - 1)]; rr = rr + r_off + groove * ((ph ** .55 - .6) * jag)[:, None] * smooth(t, .03, .22) * (1 - .6 * smooth(t, .8, 1.)); k = smooth(t, .55, 1.); rr = rr * (1 - k) + (rr + (rt - rr) * 1.0) * k; rr = np.maximum(rr, 0)
    rr -= .004 * (1 - smooth(t, 0, .10)) * (1 if parted is None else parted(X, s)[:, None]); Q = C0 + D * rr[..., None]
    hub = tie[None] + (Q[:, -1] - tie); spread = unit(Q[:, -4] - Q[:, -1]) * .009; Q[:, -1] = tie + spread; Q[:, -2] = .5 * (Q[:, -2] + Q[:, -1])
    P, F = grid(Q); uu, vv = np.meshgrid(u[0] + s * (u[1] - u[0]), .045 + .335 * t, indexing='ij'); v0 = .20 * smooth(s, *dull)[:, None]; vv = vv + v0 * (1 - t)          # 뒤쪽 아래로 갈수록 윤기 띠가 옅게 밀려 나간다
    for sd in sides: Pm = P * V(sd, 1, 1); Fm = outward(Pm, F, C0); st.add(Pm, Fm, np.c_[uu.ravel(), vv.ravel()], [('Head', np.ones(len(P)))])

# ---------------------------------------------------------------- 가닥, 땋은 줄, 리본
def frames(X, up=V(0, 0, 1)):
    T = unit(np.gradient(X, axis=0)); a = unit(up - T[0] * (T[0] @ up)); A = [a]
    for t in T[1:]: a = unit(a - t * (t @ a)); A.append(a)
    A = np.array(A); return T, A, np.cross(T, A)
def tube(X, A, B, ra, rb, u, v, nr=10):          # A, B: 단면의 두 축
    q = np.linspace(0, 2 * np.pi, nr + 1); P = X[:, None] + A[:, None] * (np.cos(q)[None, :, None] * np.asarray(ra)[:, None, None]) + B[:, None] * (np.sin(q)[None, :, None] * np.asarray(rb)[:, None, None]); P[:, -1] = P[:, 0]; Pq, F = grid(P); fn = np.cross(Pq[F[:, 1]] - Pq[F[:, 0]], Pq[F[:, 2]] - Pq[F[:, 0]]); c = np.repeat(X, nr + 1, 0)
    if (fn * (Pq[F].mean(1) - c[F].mean(1))).sum() < 0: F = F[:, ::-1]
    k = 1 - np.abs(np.linspace(-1, 1, nr + 1)); uu, vv = np.meshgrid(u[0] + k * (u[1] - u[0]), v, indexing='ij'); return Pq, F, np.c_[uu.T.ravel(), vv.T.ravel()]
STRIP = [(.004 + .0463 * k, .040 + .0463 * k) for k in range(11)]
def along(names, joints, P, root=0.):          # 사슬을 따라 이웃한 두 뼈가 나눠 가진다
    J = np.array(joints); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(J, axis=0), axis=1))]; t = np.linspace(0, s[-1], 300); L = np.stack([np.interp(t, s, J[:, i]) for i in range(3)], 1); k = t[cKDTree(L).query(P)[1]]; c = (s[:-1] + s[1:]) / 2; W = []
    x = np.r_[root - 1e-6, c]; nm = ['Head'] + list(names); M = np.zeros((len(P), len(nm))); q = np.interp(k, np.r_[0, c], np.arange(len(nm))); i = np.clip(q.astype(int), 0, len(nm) - 2); f = q - i; f = f * f * (3 - 2 * f); M[np.arange(len(P)), i] = 1 - f; M[np.arange(len(P)), i + 1] = f; return [(n, M[:, z]) for z, n in enumerate(nm)]
def tail(st, name, path, joints, spring, groups, n=11, rad=.027, curl=.018, seed=1, sides=(1, -1)):
    rng = np.random.default_rng(seed); J = spline(joints, 5 + 1)
    for sd, tag in zip(sides, 'LR'):
        nm = st.chain(f'{name}_{tag}', J * V(sd, 1, 1), spring, groups); Y = spline(path, 46)
        T, A, B = frames(Y); s = np.linspace(0, 1, 46); r = rad * np.interp(s, [0, .06, .22, .55, .85, 1], [.34, .55, .92, 1., .72, .42]); g0 = np.pi * (3 - 5 ** .5); rg = np.random.default_rng(seed)
        for k in range(n):
            q = k * g0 + rg.uniform(-.2, .2); d = ((k + .35) / n) ** .5 * .72; L = rg.uniform(.88, 1.0) if k else 1.; z = np.linspace(0, L, 40); at = lambda M: np.stack([np.interp(z, s, M[:, i]) for i in range(3)], 1); rr = np.interp(z, s, r); X, a, c = at(Y), unit(at(A)), unit(at(B)); w = z / L
            o = a * np.cos(q) + c * np.sin(q); e = unit(np.cross(at(T), o)); X = X + o * (d * rr + curl * smooth(w, .72, 1.) ** 1.5 * (.4 + d))[:, None] + e * (.004 * np.sin(w * 5 + k) * w)[:, None]
            wd = np.interp(w, [0, .08, .35, .75, .92, 1], [.5, .72, 1, .9, .5, .02]) * rad * .56; P, F, U = tube(X, e, o, wd, wd * .62, STRIP[(k * 3) % 11], .405 + .32 * w); P = P * V(sd, 1, 1); F = F if sd > 0 else F[:, ::-1]; st.add(P, F, U, along(nm, J * V(sd, 1, 1), P))
def braid(st, name, path, joints, spring, groups, turns=7.5, wide=.0125, sides=(1, -1), end=None):
    J = spline(joints, 5 + 1); M = 150; Y = spline(path, M); T, A, B = frames(Y); s = np.linspace(0, 1, M); k = np.interp(s, [0, .05, .3, .84, .875, .91, 1], [.70, .95, 1.05, .80, .42, .62, .5]); mix = 1 - smooth(s, .86, .89)
    out = []
    for sd, tag in zip(sides, 'LR'):
        nm = st.chain(f'{name}_{tag}', J * V(sd, 1, 1), spring, groups)
        for h in range(3):
            th = 2 * np.pi * (turns * s / .87 + h / 3); th2 = 2 * np.pi * h / 3 + .3; x = wide * k * (mix * np.sin(th) + (1 - mix) * np.sin(th2) * .55); y = wide * k * .62 * (mix * np.sin(2 * th) + (1 - mix) * np.cos(th2)); X = Y + B * x[:, None] + A * y[:, None]; t = unit(np.gradient(X, axis=0)); a = unit(A - t * (t * A).sum(1, keepdims=True)); c = np.cross(t, a); wd = wide * k * np.where(s > .995, .05, np.interp(s, [0, .9, .96, 1], [.86, .80, .6, .06])); P, F, U = tube(X, c, a, wd, wd * .74, STRIP[(h * 4 + 1) % 11], .478 + .085 * s, nr=10); P = P * V(sd, 1, 1); F = F if sd > 0 else F[:, ::-1]; st.add(P, F, U, along(nm, J * V(sd, 1, 1), P))
        i = int(M * .875); out.append((nm[-1], Y[i] * V(sd, 1, 1), T[i] * V(sd, 1, 1), A[i] * V(sd, 1, 1)))
    return out
def band(st, at, axis, r, bone, thick=.0045):          # 머리끈
    axis = unit(axis); a = unit(np.cross(axis, V(.3, .1, 1))); c = np.cross(axis, a); q = np.linspace(0, 2 * np.pi, 25); X = at + a * (np.cos(q) * r)[:, None] + c * (np.sin(q) * r)[:, None]; rad = unit(X - at); P, F, U = tube(X, rad, np.broadcast_to(axis, X.shape).copy(), np.full(25, thick * .7), np.full(25, thick), (.80, .84), np.linspace(.45, .62, 25), nr=8); st.add(P, F, U, [(bone, np.ones(len(P)))])
def bow(st, at, face, k, bone, up=V(0, 1, 0)):          # 포니테일 리본의 고리와 매듭.  face: 리본이 바라보는 쪽
    z = -unit(face); x = unit(np.cross(up, z)); y = np.cross(z, x); M = np.stack([x, y, z], 1); o = V(0, 1.510, -.125); st.copy(HP, BOW, warp=lambda P, N: (at + ((P - o) * k) @ M.T, N @ M.T), bone=bone)
size = lambda c: (HP['c'][HP['F'][:, 0]] == c).sum(); BOW = [c for c in np.unique(HP['c']) if size(c) in (948, 696)]; TEMPLE = [c for c in np.unique(HP['c']) if size(c) == 232]; assert len(BOW) == 3 and len(TEMPLE) == 6
EDGE = [V(.081, 1.440, .018), V(.083, 1.466, .024), V(.074, 1.488, .034), V(.058, 1.506, .042), V(.030, 1.524, .038), V(0, 1.533, .032)]; MID = [V(0, 1.548, -.008), V(0, 1.541, -.05), V(0, 1.512, -.095), V(0, 1.47, -.122), V(0, 1.42, -.122), V(0, 1.38, -.104), V(0, 1.355, -.070)]; NAPE = [V(.037, 1.356, -.066), V(.060, 1.370, -.044), V(.078, 1.408, -.032)]
LAST = [V(.083, 1.428, -.018), V(.0835, 1.442, .002)]
def base(st): st.copy(HPF, None, 'Front'); st.copy(HP, TEMPLE)
SOFT = dict(hitRadius=[.024, .024], stiffness=[1.0, .50], gravityPower=[.35, .66], dragForce=.40)

# ---------------------------------------------------------------- 네 가지 머리
T = Style('T'); base(T); tie = V(.106, 1.436, -.072); comb(T, EDGE + MID + NAPE + LAST, tie, locks=28)
path = [tie, V(.125, 1.437, -.080), V(.143, 1.412, -.076), V(.148, 1.36, -.054), V(.145, 1.30, -.012), V(.136, 1.24, .044), V(.126, 1.17, .080), V(.120, 1.10, .098), V(.116, 1.03, .104)]; tail(T, 'HairTwSide', path, path, SOFT, [1, 2])
for sd in (1, -1): band(T, V(.114 * sd, 1.4365, -.0755), V(sd, .05, -.4), .0125, 'Head', .0050); bow(T, V(.117 * sd, 1.444, -.077), V(.75 * sd, .10, -.6), .50, 'Head')

D = Style('R'); base(D); tie = V(.072, 1.372, -.074); fr = lambda X, s: smooth(X[:, 2], -.045, .02); comb(D, EDGE + MID + NAPE + LAST, tie, fr, (V(.097, 1.462, -.030), V(.094, 1.415, -.070)), locks=26, lift=.004)
path = [tie, V(.082, 1.352, -.066), V(.090, 1.322, -.042), V(.092, 1.285, -.002), V(.088, 1.240, .046), V(.082, 1.185, .085), V(.078, 1.12, .106), V(.077, 1.05, .112)]
for bone, at, t, a in braid(D, 'HairBrSide', path, path, dict(SOFT, hitRadius=.017), [1, 2]): band(D, at, t, .0062, bone, .0036); bow(D, at + V(0, .003, .008), V(0, .1, 1), .34, bone)
for sd in (1, -1): band(D, V(.0755 * sd, 1.366, -.0715), V(.5 * sd, -1, .4), .0115, 'Head', .0034)

B_ = Style('N'); base(B_); tie = V(0, 1.402, -.136); fr = lambda X, s: smooth(np.abs(X[:, 0]), .045, .078)
for sd in (1, -1): comb(B_, [p * V(sd, 1, 1) for p in EDGE + MID[:1]], tie, lambda X, s: smooth(np.abs(X[:, 0]), .040, .078), (V(.097 * sd, 1.456, -.036), V(.076 * sd, 1.424, -.096)), locks=15, sides=(1,), parted=lambda X, s: smooth(s, 0, .06) * (1 - smooth(s, .85, 1.)), dull=(5, 6)); comb(B_, [p * V(sd, 1, 1) for p in [EDGE[0]] + LAST[::-1] + NAPE[::-1] + MID[-1:]], tie, lambda X, s: smooth(X[:, 2], -.034, .018), (V(.097 * sd, 1.456, -.036), V(.076 * sd, 1.424, -.096)), locks=11, sides=(1,), u=(.858, .995), r_off=.001, dull=(-2, -1), parted=lambda X, s: smooth(s, 0, .06))
bc = V(0, 1.398, -.160); nrm = unit(V(0, -.12, -1)); ax = V(1, 0, 0); ay = np.cross(nrm, ax); n = 130; q = np.linspace(0, 1, n); ang = q * 2 * np.pi * 2.35 + .6; rr = np.interp(q, [0, .55, 1], [.0275, .0255, .004]); X = bc + ax * (np.cos(ang) * rr)[:, None] + ay * (np.sin(ang) * rr)[:, None] + nrm * np.interp(q, [0, .43, .8, 1], [-.006, .002, .013, .016])[:, None]; t, A, B1 = frames(X, nrm)
for h in range(3):
    th = 2 * np.pi * (q * 5.2 + h / 3); w = np.interp(q, [0, .04, .5, 1], [.55, 1, .95, .6]) * .0100; Y = X + A * (np.cos(th) * w * .62)[:, None] + B1 * (np.sin(th) * w * .62)[:, None]; P, F, U = tube(Y, A, B1, w * .92, w * .92, STRIP[(h * 4 + 2) % 11], .478 + .085 * q, nr=10); B_.add(P, F, U, [('Head', np.ones(len(P)))])
e = np.linspace(0, np.pi, 14); f = np.linspace(0, 2 * np.pi, 25); P = np.stack([bc + (ax * np.cos(a) * np.sin(c) * .031 + ay * np.sin(a) * np.sin(c) * .031 + nrm * np.cos(c) * .014) for c in e for a in f]); F = grid(P.reshape(14, 25, 3))[1]; B_.add(P, outward(P, F, bc), np.c_[np.tile(np.linspace(.05, .08, 25), 14), np.repeat(np.linspace(.48, .53, 14), 25)], [('Head', np.ones(len(P)))])
band(B_, V(0, 1.400, -.141), nrm, .0275, 'Head', .0046); bow(B_, V(0, 1.366, -.150), V(0, -.25, -1), .55, 'Head')

# 단발: 어깨에 늘어진 부분까지 가닥(u)대로 턱선 길이로 줄이고 끝을 안으로 만다
S = Style('B'); Y1, YB = 1.425, 1.322; P0, U0 = HA['P'], HA['U']; P1 = P0.copy(); keepc = []
rad = lambda P: np.arctan2(P[:, 0], P[:, 2] + .025)
for c in np.unique(HA['c']):
    v = np.where(HA['c'] == c)[0]; P = P0[v]; lo = P[:, 1].min()
    if P[:, 1].max() < Y1 or (len(v) < 200 and P[:, 1].max() < 1.45): continue
    keepc.append(c); a = rad(P); out = np.sign((HA['N'][v] * unit(np.c_[P[:, 0], 0 * a, P[:, 2] + .03])).sum(1)); u = U0[v, 0]; feat = lambda y: np.c_[u * 3.0, y * 1.0, out * .05]; low = P[:, 1] < Y1
    if not low.any(): continue
    ub = np.round(u * 60).astype(int); tip = np.full(ub.max() - ub.min() + 1, 9.); np.minimum.at(tip, ub - ub.min(), P[:, 1]); tip = np.minimum(tip[ub - ub.min()], 1.12); f = np.clip((Y1 - P[:, 1]) / (Y1 - tip), 0, 1); front = smooth(P[:, 2], .0, .06); jit = .0035 * np.sin(np.round(u * 90) * 2.4); yt = YB + .004 * front + jit; ny = np.where(low, Y1 - f * (Y1 - yt), P[:, 1]); d, i = cKDTree(feat(P[:, 1])).query(feat(np.maximum(ny, Y1 - .055)), 12); w = 1 / (d + .002) ** 2; w /= w.sum(1, keepdims=True); xz = np.einsum('ij,ijk->ik', w, P[i][:, :, [0, 2]]); k = smooth(f, 0, .12)[:, None]; X = P[:, [0, 2]] * (1 - k) + xz * k
    ctr = V(0, -.028); r = X - ctr; puff = 1 + .035 * smooth(f, 0, .7) - .17 * np.clip(f, 0, 1) ** 3; X = np.where(low[:, None], ctr + r * puff[:, None], X); P1[v] = np.c_[X[:, 0], ny, X[:, 1]]
f = np.isin(HA['c'][HA['F'][:, 0]], keepc); F = HA['F'][f]; v, F = np.unique(F, return_inverse=True); F = F.reshape(-1, 3); P = P1[v]; N = normals(P, F); same = (N * HA['N'][v]).sum(1); N = np.where((P0[v, 1] > Y1 + .01)[:, None], HA['N'][v], N)
K = 8; an = np.linspace(-np.pi, np.pi, K, endpoint=False) + np.pi / K; names = []; ang = rad(P); wsum = []; h = smooth(Y1 + .005 - P[:, 1], 0, Y1 - YB)
for k, a in enumerate(an):
    d = V(np.sin(a), 0, np.cos(a)); q = P[(np.abs(np.angle(np.exp(1j * (ang - a)))) < .3) & (P[:, 1] < 1.40)]
    if len(q) < 5: names.append(None); continue
    top = q[q[:, 1] > 1.385]; r1 = np.median(np.hypot(top[:, 0], top[:, 2] + .025)) if len(top) else .11; r2 = np.median(np.hypot(q[q[:, 1] < 1.345][:, 0], q[q[:, 1] < 1.345][:, 2] + .025)) if (q[:, 1] < 1.345).any() else r1; o = V(0, 0, -.025); front = 'Side' if d[2] > .3 else ''; names.append((S.chain(f'HairBob{front}{k}', [o + d * r1 + V(0, 1.415, 0), o + d * r1 + V(0, 1.375, 0), o + d * r2 + V(0, 1.325, 0)], dict(hitRadius=.010, stiffness=[2.6, 1.8], gravityPower=[.12, .2], dragForce=.40), [1, 0]), a))
names = [x for x in names if x]; w = np.stack([np.maximum(0, np.cos(np.clip(np.abs(np.angle(np.exp(1j * (ang - a)))) * 1.9, 0, np.pi / 2))) ** 2 + 1e-9 for _, a in names], 1); w /= w.sum(1, keepdims=True); lower = smooth(1.395 - P[:, 1], 0, .05); W = {'Head': 1 - h}
for (L, _), x in zip(names, w.T): W[L[0]] = h * x * (1 - lower); W[L[1]] = h * x * lower
# 앞머리 뼈를 따르던 부분은 그대로 앞머리를 따른다
for k in range(4):
    for q in np.unique(HA['J'][v, k]):
        nq = g['nodes'][SKIN[q]]['name']
        if nq.startswith('Bangs'): z = np.where(HA['J'][v, k] == q, HA['W'][v, k], 0.) ; nn = S.clone(nq); W[nn] = W.get(nn, 0) + z; W['Head'] = W['Head'] - z * (1 - h)
W['Head'] = np.maximum(W['Head'], 0); S.add(P, F, U0[v], list(W.items()), N, HA['O'][v])
inn = (P[F][:, :, 2] < .005).all(1) & (P[F][:, :, 1] < 1.415).all(1); vi, Fi = np.unique(F[inn], return_inverse=True); cs, sn = np.cos(.16), np.sin(.16); turn = lambda q: np.c_[q[:, 0] * cs + q[:, 2] * sn, q[:, 1], q[:, 2] * cs - q[:, 0] * sn]; Pi = turn(P[vi] - V(0, 0, -.025)) * V(.955, 1, .955) + V(0, .003, -.025); S.add(Pi, Fi.reshape(-1, 3), U0[v][vi], [(n, w[vi]) for n, w in W.items()], turn(N[vi]), HA['O'][v][vi])          # 갈라진 틈 사이로 목이 비치지 않게 안쪽에 한 겹 더
S.copy(HAF, None, 'Front')

# ---------------------------------------------------------------- 내보내기: model.json 다음 번호부터 이어 붙인다
buf = bytearray(); out = dict(bufferViews=[], accessors=[], meshes=[], materials=[], nodes=[], springs=[], hair={}); base0 = {k: len(g[k]) for k in ('bufferViews', 'accessors', 'meshes', 'materials', 'nodes')}; joints = []; pos = []; off = (len(b) + 3) & ~3
def put(x, t, kind, target=None, mm=False, norm=False):
    x = np.ascontiguousarray(x, t); buf.extend(b'\0' * (-len(buf) % 4)); v = dict(buffer=0, byteOffset=off + len(buf), byteLength=x.nbytes); v.update(target=target) if target else 0; buf.extend(x.tobytes()); out['bufferViews'].append(v); a = dict(bufferView=base0['bufferViews'] + len(out['bufferViews']) - 1, componentType={'<f4': 5126, '<u2': 5123, '<u4': 5125}[t], count=len(x), type=kind, **(dict(normalized=True) if norm else {}))
    if mm: a.update(min=x.min(0).tolist(), max=x.max(0).tolist())
    out['accessors'].append(a); return base0['accessors'] + len(out['accessors']) - 1
mat = {x['name']: i for i, x in enumerate(g['materials'])}; idx = dict(node); headkids = []
for st, src in ((T, 'HairP'), (D, 'HairP'), (B_, 'HairP'), (S, 'Hair')):
    at = {}
    for n, p, x in st.bones:
        i = base0['nodes'] + len(out['nodes']); idx[n] = i; at[n] = x; o = at[p] if p in at else wpos(node[p]); out['nodes'].append(dict(name=n, translation=[round(float(q), 6) for q in x - o])); joints.append(i); pos.append(x)
        if p in at: out['nodes'][idx[p] - base0['nodes']].setdefault('children', []).append(i)
        else: headkids.append(i)
    for q in st.springs: out['springs'].append(dict(name=q['name'], joints=[dict(node=idx[n], gravityDir=[0., -1., 0.], **{k: round(float(z), 4) for k, z in o.items()}) for n, o in q['joints']], colliderGroups=q['groups']))
    out['hair'][st.id] = dict(bones=[n for n, _, _ in st.bones if not n.endswith('_end')], ear=[.96, .88, .87] if st is S else [1, 1, 1])
where = {j: i for i, j in enumerate(SKIN + joints)}
for st, src in ((T, 'HairP'), (D, 'HairP'), (B_, 'HairP'), (S, 'Hair')):
    for part, L in st.mesh.items():
        nv = sum(len(x[0]) for x in L); P, U, N, O = (np.concatenate([x[k] for x in L]) for k in (0, 2, 4, 5)); F = []; c = 0; M = {}
        for x in L:
            for n, w in x[3]: M.setdefault(n, np.zeros(nv))[c:c + len(x[0])] += w
            F.append(x[1] + c); c += len(x[0])
        F = np.concatenate(F); ar = np.linalg.norm(np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]), axis=1); F = F[ar > 1e-12]; names = list(M); W = np.stack([M[n] for n in names], 1); J = np.array([where[idx[n]] for n in names]); W = np.c_[W, np.zeros((nv, 4))]; J = np.r_[J, [0] * 4]; o = np.argsort(-W, 1)[:, :4]; w4 = np.take_along_axis(W, o, 1); w4 /= w4.sum(1, keepdims=True); j4 = np.where(w4 > 0, J[o], 0)
        e1, e2 = P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]; d1, d2 = U[F[:, 1]] - U[F[:, 0]], U[F[:, 2]] - U[F[:, 0]]; det = d1[:, 0] * d2[:, 1] - d2[:, 0] * d1[:, 1]; inv = np.where(np.abs(det) > 1e-12, 1 / np.where(np.abs(det) > 1e-12, det, 1), 0); tx = unit((e1 * d2[:, 1:] - e2 * d1[:, 1:]) * np.sign(inv)[:, None]); bt = unit((e2 * d1[:, :1] - e1 * d2[:, :1]) * np.sign(inv)[:, None]); tn, bn = np.zeros((nv, 3)), np.zeros((nv, 3))
        for k in range(3): np.add.at(tn, F[:, k], tx); np.add.at(bn, F[:, k], bt)
        tn = tn - N * (tn * N).sum(1, keepdims=True); bad = np.linalg.norm(tn, axis=1) < 1e-6; tn[bad] = np.cross(N[bad], V(0, 1, .01)); tn = unit(tn); hand = np.where((np.cross(N, tn) * bn).sum(1) < 0, -1., 1.)
        assert np.isfinite(P).all() and np.isfinite(N).all() and np.isfinite(tn).all(); name = f'Hair{st.id}{part}'; mt = json.loads(json.dumps(g['materials'][mat[f'M_{src}{part}']])); mt['name'] = f'M_{name}'; out['materials'].append(mt)
        out['meshes'].append(dict(name=name, primitives=[dict(attributes=dict(POSITION=put(P, '<f4', 'VEC3', 34962, True), NORMAL=put(N, '<f4', 'VEC3', 34962), TEXCOORD_0=put(U, '<f4', 'VEC2', 34962), JOINTS_0=put(j4, '<u2', 'VEC4', 34962), WEIGHTS_0=put(np.round(w4 * 65535), '<u2', 'VEC4', 34962, norm=True), TANGENT=put(np.c_[tn, hand], '<f4', 'VEC4', 34962), _OUTLINE=put(O[:, None], '<f4', 'SCALAR', 34962)), indices=put(F.reshape(-1, 1), '<u2', 'SCALAR', 34963), material=base0['materials'] + len(out['materials']) - 1, mode=4)]))
        out['nodes'].append(dict(name=name, mesh=base0['meshes'] + len(out['meshes']) - 1, skin=0)); out.setdefault('roots', []).append(base0['nodes'] + len(out['nodes']) - 1); print(name, nv, len(F), P.min(0).round(3), P.max(0).round(3))
I = np.tile(np.eye(4), (len(pos), 1, 1)); I[:, 3, :3] = -np.array(pos); old = acc(g['skins'][0]['inverseBindMatrices']).reshape(-1, 16); out['ibm'] = put(np.r_[old, I.reshape(-1, 16)], '<f4', 'MAT4'); out['joints'] = joints; out['head'] = [node['Head'], headkids]; out['base'] = [base0, len(b)]
json.dump(dict(gltf=out, bin=base64.b64encode(bytes(buf)).decode()), open('viewer/hair.json', 'w'), separators=(',', ':')); print('hair.json', round(len(buf) * 4 / 3 / 1e6, 2), 'MB, bones', len(joints), 'springs', len(out['springs']))
