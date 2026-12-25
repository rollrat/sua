"""옷장 재료를 만든다: viewer/wear.json(긴소매·목도리·타이츠·부츠 메시와 부위별 면 목록), viewer/tex/T_Wear_Id.png(픽셀이 어느 부위인지), T_Wear_Map.jpg(명암과 무늬).   python make_wear.py"""
import json, base64, numpy as np, cv2
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter1d
m = json.load(open('viewer/model.json')); g = m['gltf']; b = base64.b64decode(m['bin'])
def acc(i):
    a = g['accessors'][i]; v = g['bufferViews'][a['bufferView']]; n = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}[a['type']]; t = np.dtype({5121: 'u1', 5123: '<u2', 5125: '<u4', 5126: '<f4'}[a['componentType']])
    o = v.get('byteOffset', 0) + a.get('byteOffset', 0); st = v.get('byteStride') or t.itemsize * n; c = a['count']; raw = np.frombuffer(b, 'u1', st * (c - 1) + t.itemsize * n, o)
    x = np.lib.stride_tricks.as_strided(raw, (c, t.itemsize * n), (st, 1)).copy().view(t).reshape(c, n); return x / np.iinfo(t).max if a.get('normalized') else x
def mesh(name):
    n = next(n for n in g['nodes'] if n.get('name') == name and 'mesh' in n); p = g['meshes'][n['mesh']]['primitives'][0]; A = p['attributes']; J = np.array(g['skins'][n['skin']]['joints'])
    P = acc(A['POSITION']).astype(float); F = acc(p['indices']).reshape(-1, 3).astype(int); w = np.unique(np.round(P, 5), axis=0, return_inverse=True)[1].ravel(); E = w[F]; N = w.max() + 1
    l = connected_components(coo_matrix((np.ones(len(E) * 2), (np.r_[E[:, 0], E[:, 1]], np.r_[E[:, 1], E[:, 2]])), shape=(N, N)), False)[1][E[:, 0]]
    W = np.zeros((len(P), len(g['nodes']))); j = acc(A['JOINTS_0']).astype(int); ww = acc(A['WEIGHTS_0']).astype(float); [np.add.at(W, (np.arange(len(P)), J[j[:, k]]), ww[:, k]) for k in range(4)]
    return dict(P=P, N=acc(A['NORMAL']).astype(float), U=acc(A['TEXCOORD_0']).astype(float), F=F, c=l, W=W, J=J)
cloth, shoes, body = mesh('Cloth'), mesh('ClothShoes'), mesh('Body'); node = {n.get('name'): i for i, n in enumerate(g['nodes'])}
def comps(M, f): return [i for i in np.unique(M['c']) if f(M['P'][np.unique(M['F'][M['c'] == i])])]          # 연결된 덩어리를 크기와 위치로 찾는다
size = lambda M, i: (M['c'] == i).sum(); vert = lambda M, L: np.unique(M['F'][np.isin(M['c'], L)])
VEST = [i for i in np.unique(cloth['c']) if size(cloth, i) == 10952]; SKIRT = [i for i in np.unique(cloth['c']) if size(cloth, i) == 6544]; SLEEVE = [i for i in np.unique(cloth['c']) if size(cloth, i) == 3360]; RIB = [i for i in np.unique(cloth['c']) if size(cloth, i) == 480]
TIE = [i for i in np.unique(cloth['c']) if size(cloth, i) in (240, 224, 96)]; COLLAR = [i for i in np.unique(cloth['c']) if size(cloth, i) == 1080]; SOCK = [i for i in np.unique(shoes['c']) if size(shoes, i) == 2048]; SHORT = [i for i in np.unique(cloth['c']) if size(cloth, i) == 4616]; LEG = comps(body, lambda p: p[:, 1].max() < .8); ARM = comps(body, lambda p: abs(p[:, 0]).max() > .5)
ok = lambda L, n: len(L) == n or (_ for _ in ()).throw(SystemExit(f'{L} != {n}')); [ok(*x) for x in [(VEST, 1), (SKIRT, 1), (SLEEVE, 2), (RIB, 3), (TIE, 3), (COLLAR, 1), (SOCK, 2), (LEG, 2), (ARM, 2), (SHORT, 1)]]

# ---------------------------------------------------------------- 새 메시
R = {'sleeve': (.497, .622, .700, .708), 'scarf': (.10, .492, .30, .528), 'boot': (.03, .335, .31, .415), 'tights': (.06, .445, .07, .47), 'trim': (.10, .445, .11, .47), 'robe': (.14, .445, .15, .47), 'pants': (.18, .445, .24, .47), 'lining': (.28, .445, .30, .47)}          # 텍스처에서 겨울옷이 안 쓰는 자리
parts = {}; out = dict(P=[], N=[], U=[], W=[], F=[]); base = 0
def add(P, F, U, W, rect, N=None, part=None):
    global base
    if N is None:
        N = np.zeros_like(P); fn = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]); [np.add.at(N, F[:, k], fn) for k in range(3)]
        q = np.unique(np.round(P, 6), axis=0, return_inverse=True)[1].ravel(); S = np.zeros((q.max() + 1, 3)); np.add.at(S, q, N); N = S[q]; N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-12
    r = R[rect]; U = np.c_[r[0] + U[:, 0] * (r[2] - r[0]), r[1] + U[:, 1] * (r[3] - r[1])]
    for k, v in zip('PNUWF', (P, N, U, W, F + base)): out[k].append(v)
    parts.setdefault(part or rect, []).append(F + base); base += len(P)
def grid(P, flip=False, **k):          # P[i, j]: 고리 i, 둘레 j (첫 점과 끝 점이 같다)
    n, c = P.shape[:2]; i, j = np.meshgrid(np.arange(n - 1), np.arange(c - 1), indexing='ij'); a = (i * c + j).ravel(); F = np.r_[np.c_[a, a + c, a + 1], np.c_[a + 1, a + c, a + c + 1]]; F = F[:, ::-1] if flip else F
    u, v = np.meshgrid(np.linspace(0, 1, c), np.linspace(0, 1, n)); return P.reshape(-1, 3), F, np.c_[u.ravel(), v.ravel()]
def near(P, src, k=10):          # 가까운 원래 정점들의 웨이트를 섞는다
    d, i = cKDTree(src[0]).query(P, k); w = 1 / (d + .004) ** 2; w /= w.sum(1, keepdims=True); return np.einsum('ij,ijk->ik', w, src[1][i])
C = 33; th = np.linspace(0, 2 * np.pi, C)
def profile(Q, a, c, axis, step=.006):          # 축을 따라 각도마다 가장 바깥 반지름
    o = [k for k in range(3) if k != axis]; d = Q[:, o] - c(Q[:, axis]); r = np.hypot(*d.T); t = np.arctan2(d[:, 1], d[:, 0]); Z = np.zeros((len(a), C))
    for i, x in enumerate(a):
        near_ = abs(Q[:, axis] - x) < step * 1.6
        for j in range(C - 1): s = near_ & (abs((t - th[j] + np.pi) % (2 * np.pi) - np.pi) < .28); Z[i, j] = r[s].max() if s.any() else np.nan
        z = Z[i, :-1]; bad = np.isnan(z)
        if bad.all(): Z[i] = np.nan; continue
        z[bad] = np.interp(np.flatnonzero(bad), np.flatnonzero(~bad), z[~bad], period=C - 1); Z[i, -1] = z[0]
    for j in range(C): q = Z[:, j]; e = np.isnan(q); q[e] = np.interp(np.flatnonzero(e), np.flatnonzero(~e), q[~e])
    Z[:, :-1] = gaussian_filter1d(Z[:, :-1], 1.2, axis=1, mode='wrap'); Z[:, -1] = Z[:, 0]; return gaussian_filter1d(Z, 1.5, axis=0, mode='nearest')
for s in (1, -1):          # 긴소매: 어깨는 셔츠 소매 모양에서 시작해 팔을 여유 있게 감싸고, 손목에서 조여진다
    side = lambda M, L: vert(M, [i for i in L if np.sign(M['P'][M['F'][M['c'] == i][0, 0], 0]) == s]); sv, av = side(cloth, SLEEVE), side(body, ARM); mir = np.array([s, 1, 1]); S, A = cloth['P'][sv] * mir, body['P'][av] * mir
    A2 = A[A[:, 0] < .56]; ax = np.linspace(.21, .55, 12); cen = np.array([[(lambda q: (q.min() + q.max()) / 2)(A2[abs(A2[:, 0] - x) < .02][:, k]) for k in (1, 2)] for x in ax]); cs = lambda x: np.c_[np.interp(x, ax, cen[:, 0]), np.interp(x, ax, cen[:, 1])]
    x = np.r_[np.linspace(.122, .52, 58), .524, .530, .538, .546, .550, .549, .545]; ra = profile(A2, np.clip(x, .215, .55), cs, 0); rs = profile(S, np.clip(x, .125, .27), cs, 0); k = np.clip((x - .15) / .13, 0, 1)[:, None]; k = k * k * (3 - 2 * k)
    gap = np.interp(x, [.12, .24, .40, .50, .520, .524, .546, .550], [.012, .015, .017, .020, .017, .008, .0075, .004])[:, None]; r = rs * .97 * (1 - k) + (ra + gap) * k
    fold = .0022 * np.sin(x * 95 + 1.2 * np.sin(x * 31))[:, None] * (1 + .5 * np.cos(th + 1))[None] * np.clip((x - .2) / .06, 0, 1)[:, None] * (x < .515)[:, None]; r = r + fold; r[-2:] -= [[.001], [.005]]; c = cs(x)
    P = np.stack([np.repeat(x[:, None], C, 1), c[:, :1] + r * np.cos(th), c[:, 1:] + r * np.sin(th)], -1); T, F, U = grid(P * mir, s > 0); U[:, 1] = np.repeat(np.clip((x - .122) / .428, 0, 1), C)
    src = (np.r_[cloth['P'][sv][S[:, 0] < .235], body['P'][av][A[:, 0] > .225]], np.r_[cloth['W'][sv][S[:, 0] < .235], body['W'][av][A[:, 0] > .225]]); add(T, F, U, near(T, src, 14), 'sleeve')
    # 부츠 목
    lv = side(body, LEG); L = body['P'][lv]; ay = np.linspace(.14, .32, 8); lc = np.array([[(q.min() + q.max()) / 2 for q in L[abs(L[:, 1] - y) < .02][:, [0, 2]].T] for y in ay]); kv = side(shoes, SOCK); K = shoes['P'][kv]; ay = np.r_[.06, .09, .115, ay]; lc = np.r_[[[(q.min() + q.max()) / 2 for q in K[abs(K[:, 1] - y) < .012][:, [0, 2]].T] for y in ay[:3]], lc]
    cl = lambda y: np.c_[np.interp(y, ay, lc[:, 0]), np.interp(y, ay, lc[:, 1])]; y = np.r_[np.linspace(.048, .235, 26), .242, .246, .245, .238]; LK = np.r_[L, K]; rl = profile(LK, np.clip(y, .055, .30), cl, 1)
    r = rl + np.interp(y, [.05, .08, .12, .2, .235, .242, .246], [.006, .006, .0085, .012, .013, .015, .013])[:, None]; r[-2:] -= [[.004], [.010]]; r += .0012 * np.sin(y * 210)[:, None] * ((y > .07) & (y < .15))[:, None]; c = cl(y)
    P = np.stack([c[:, :1] + r * np.cos(th), np.repeat(y[:, None], C, 1), c[:, 1:] + r * np.sin(th)], -1); T, F, U = grid(P); add(T, F, U, near(T, (np.r_[L, K], np.r_[body['W'][lv], shoes['W'][kv]]), 12), 'boot')
    # 타이츠: 다리 피부를 1mm 부풀린 것
    f = body['F'][np.isin(body['c'], LEG) & (np.sign(body['P'][body['F'][:, 0], 0]) == s)]; i, F = np.unique(f, return_inverse=True); p = body['P'][i]; add(p + body['N'][i] * .001, F.reshape(-1, 3), np.c_[np.full(len(i), .5), np.clip((p[:, 1] - .14) / .54, 0, 1)], body['W'][i], 'tights', body['N'][i])
vv = vert(cloth, VEST); vest = (cloth['P'][vv], cloth['W'][vv]); rigid = lambda n, a: (lambda W: (W.__setitem__((slice(None), node['UpperChest']), 1 - a), W.__setitem__((slice(None), node['Neck']), a), W)[2])(np.zeros((n, len(g['nodes']))))
def tube(path, ry, rz, up, wave=0):          # 납작한 천 띠를 길을 따라 굴린다
    t = np.gradient(path, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True); o = np.cross(t, up); o /= np.linalg.norm(o, axis=1, keepdims=True); w = np.cross(o, t); sq = lambda v: np.sign(v) * abs(v) ** .8
    rib = 1 + wave * np.cos(th * 9)[None]; return path[:, None] + w[:, None] * (ry[:, None] * sq(np.cos(th)) * rib)[..., None] + o[:, None] * (rz[:, None] * sq(np.sin(th)) * rib)[..., None]
a = np.linspace(0, 2 * np.pi, 73)
for y0, rx, rz_, h, tilt, ph in [(1.247, .098, .090, .025, .020, .3), (1.281, .086, .080, .023, .016, 1.9)]:          # 목을 두 번 감은 고리
    path = np.c_[rx * np.sin(a), y0 - tilt * np.cos(a) + .004 * np.sin(2 * a + ph), -.026 + np.where(np.cos(a) > 0, rz_, rz_ * .62) * np.cos(a)]; path[-1] = path[0]; q = 1 + .10 * np.sin(3 * a + ph); P = tube(np.r_[path[-2:-1], path, path[1:2]], np.r_[q[-2], q, q[1]] * h, (lambda f: np.r_[f[-2], f, f[1]])(q * (.0125 + .0045 * np.cos(a))), np.array([0, 1., 0]), .035)[1:-1]
    T, F, U = grid(P); T, F, U = T, F, U * [1, 3] % [1.0001, 1.0001]; fy = np.clip((T[:, 1] - 1.24) / .06, 0, 1); W = rigid(len(T), .25); add(T, F if np.einsum('ij,ij->', np.cross(T[F[:, 1]] - T[F[:, 0]], T[F[:, 2]] - T[F[:, 0]]), T[F[:, 0]] - np.repeat(path, C, 0)[F[:, 0]]) > 0 else F[:, ::-1], U, W, 'scarf')
tv = cKDTree(vest[0][:, :2][vest[0][:, 2] > 0]); vz = vest[0][vest[0][:, 2] > 0][:, 2]
for x0, x1, y1, lift in [(.036, .058, 1.045, .0), (.020, .010, 1.085, .008)]:          # 앞으로 늘어뜨린 두 끝
    y = np.linspace(1.240, y1, 26); xx = np.interp(y, [y1, 1.24], [x1, x0]); z = np.array([vz[tv.query([p, q], 12)[1]].max() for p, q in zip(xx, y)]); z = gaussian_filter1d(z, 3, mode='nearest') + .014 + lift; z = np.maximum(z, np.interp(y, [1.17, 1.24], [0, .076]))
    path = np.c_[xx, y, z]; w = np.interp(y, [y1, 1.19, 1.24], [.030, .027, .017]); d = np.full(26, .0075); w[-1:] *= .97; d[0] = .010; d[-1] = .002; P = tube(path, w, d, np.array([1., 0, 0]), .03); T, F, U = grid(P); U[:, 1] = U[:, 1] * .8
    fn = np.cross(T[F[:, 1]] - T[F[:, 0]], T[F[:, 2]] - T[F[:, 0]]); F = F if (fn * (T[F[:, 0]] - np.repeat(path, C, 0)[F[:, 0]])).sum() > 0 else F[:, ::-1]; add(T, F, U, near(T * [1, 1, 1], vest, 24), 'scarf')
    for k in range(9):          # 술
        e = path[-1] + [(k / 8 - .5) * w[-1] * 1.8, .002, 0]; q = np.linspace(0, 1, 5); p = np.c_[np.full(5, e[0]) + .002 * np.sin(q * 3 + k), e[1] - q * .026, np.full(5, e[2])]; P = tube(p, np.full(5, .0021), np.full(5, .0021) * [1, 1, 1, 1, .2], np.array([1., 0, 0]))[:, ::4]; T = P.reshape(-1, 3); c = 9
        i, j = np.meshgrid(np.arange(4), np.arange(c - 1), indexing='ij'); s0 = (i * c + j).ravel(); F = np.r_[np.c_[s0, s0 + c, s0 + 1], np.c_[s0 + 1, s0 + c, s0 + c + 1]]; fn = np.cross(T[F[:, 1]] - T[F[:, 0]], T[F[:, 2]] - T[F[:, 0]]); F = F if (fn * (T[F[:, 0]] - np.repeat(p, c, 0)[F[:, 0]])).sum() > 0 else F[:, ::-1]; add(T, F, np.full((len(T), 2), .9), near(T, vest, 24), 'scarf')
# 로브: 몸 가운데에서 바깥으로 쏘아 만든 껍데기.  앞은 트여 있고, 안쪽 면은 안감 색이다
sk = vert(cloth, SKIRT); sl = vert(cloth, SLEEVE); shell = np.r_[cloth['P'][vv], cloth['P'][sk], cloth['P'][sl][abs(cloth['P'][sl][:, 0]) < .175]]; mid = np.array([0, 1.10, -.012]); NA = 73; HEM = .40
el = np.radians(np.linspace(68, 0, 18)); ys = np.r_[np.linspace(1.10, .60, 34)[1:], np.linspace(.60, HEM, 12)[1:]]; rad = np.zeros((len(el) + len(ys), NA)); ph = np.linspace(0, 2 * np.pi, NA)          # ph = 0: 앞
d = shell - mid; dr = np.hypot(d[:, 0], d[:, 2]); da = np.arctan2(d[:, 0], d[:, 2]); de = np.arctan2(d[:, 1], dr); near_a = [abs((da - p + np.pi) % (2 * np.pi) - np.pi) < .12 for p in ph]
for i, e_ in enumerate(el):
    for j in range(NA): q = near_a[j] & (abs(de - e_) < .07); rad[i, j] = np.linalg.norm(d[q], axis=1).max() if q.any() else np.nan
for i, y in enumerate(ys):
    for j in range(NA): q = near_a[j] & (abs(shell[:, 1] - max(y, .578)) < .014); rad[len(el) + i, j] = dr[q].max() if q.any() else np.nan
for j in range(NA): q = rad[:, j]; bad = np.isnan(q); q[bad] = np.interp(np.flatnonzero(bad), np.flatnonzero(~bad), q[~bad])
n0 = len(el) + 6; rad[n0:] = np.maximum.accumulate(rad[n0:], axis=0); rad[n0:] += np.linspace(0, 1, len(rad) - n0)[:, None] ** 2 * .022
rad[:, :-1] = gaussian_filter1d(rad[:, :-1], 1.3, axis=1, mode='wrap'); rad[:, -1] = rad[:, 0]; rad = gaussian_filter1d(rad, 1.6, axis=0, mode='nearest'); yy_ = np.r_[mid[1] + rad[:len(el)].mean(1) * np.sin(el), ys]; rad += np.interp(np.arange(len(rad)), [0, 10, 24, len(rad) - 1], [.007, .010, .013, .012])[:, None]
rad[n0 + 6:] += (.0045 * np.linspace(0, 1, len(rad) - n0 - 6)[:, None] * np.cos(ph * 14))          # 아래로 갈수록 주름
wide = np.interp(yy_, [HEM, .62, .90, 1.12, 1.24], [.118, .098, .070, .056, .046]); B = np.zeros((len(rad), NA, 3)); UU = np.zeros((len(rad), NA))
for i in range(len(rad)):
    r_ = rad[i]; f0 = np.arcsin(np.clip(wide[i] / (r_[0] * (np.cos(el[i]) if i < len(el) else 1)), 0, .97)); p = np.linspace(f0, 2 * np.pi - f0, NA); r_ = np.interp(p, ph, r_); c = np.cos(el[i]) if i < len(el) else 1.; s_ = np.sin(el[i]) if i < len(el) else 0.
    B[i] = np.c_[r_ * c * np.sin(p), (mid[1] + r_ * s_) if i < len(el) else np.full(NA, ys[i - len(el)]), mid[2] + r_ * c * np.cos(p)]
wsrc = (np.r_[cloth['P'][vv], cloth['P'][sk]], np.r_[cloth['W'][vv], cloth['W'][sk]])
def shellmesh(B, inner, weights):          # 겉면(검정)과 1.5mm 안쪽의 안감
    T, F, U = grid(B); fn = np.cross(T[F[:, 1]] - T[F[:, 0]], T[F[:, 2]] - T[F[:, 0]]); F = F if (fn * inner(T)[F[:, 0]]).sum() > 0 else F[:, ::-1]; N_ = np.zeros_like(T); fn = np.cross(T[F[:, 1]] - T[F[:, 0]], T[F[:, 2]] - T[F[:, 0]]); [np.add.at(N_, F[:, k], fn) for k in range(3)]; N_ /= np.linalg.norm(N_, axis=1, keepdims=True) + 1e-12; w = weights(T)
    add(T, F, U, w, 'robe', N_); return T, F, U, w, N_
T, F, U, w, N_ = shellmesh(B, lambda T: T - np.c_[np.zeros(len(T)), T[:, 1], np.full(len(T), mid[2])], lambda T: near(np.c_[T[:, 0], np.maximum(T[:, 1], .575), T[:, 2]], wsrc, 24)); add(T - N_ * .0022, F[:, ::-1], np.full((len(T), 2), .5), w, 'lining', -N_)
L_ = B.shape[0]
for e0, e1 in ((0, 3), (NA - 1, NA - 4)):          # 앞단: 안감 색 띠
    E_ = np.stack([B[:, e0] * (1 - k) + B[:, e1] * k for k in np.linspace(0, .55, 5)], 1); T2, F2, _ = grid(E_); o = T2 - np.c_[np.zeros(len(T2)), T2[:, 1], np.full(len(T2), mid[2])]; fn = np.cross(T2[F2[:, 1]] - T2[F2[:, 0]], T2[F2[:, 2]] - T2[F2[:, 0]]); F2 = F2 if (fn * o[F2[:, 0]]).sum() > 0 else F2[:, ::-1]
    N2 = N_.reshape(L_, NA, 3)[:, e0][:, None].repeat(5, 1).reshape(-1, 3); add(T2 + N2 * .0022, F2, np.full((len(T2), 2), .5), w.reshape(L_, NA, -1)[:, e0][:, None].repeat(5, 1).reshape(len(T2), -1), 'lining', N2)
for s in (1, -1):          # 나팔 소매
    side = lambda M, L: vert(M, [i for i in L if np.sign(M['P'][M['F'][M['c'] == i][0, 0], 0]) == s]); sv, av = side(cloth, SLEEVE), side(body, ARM); mir = np.array([s, 1, 1]); S, A = cloth['P'][sv] * mir, body['P'][av] * mir; A2 = A[A[:, 0] < .56]
    ax = np.linspace(.21, .55, 12); cen = np.array([[(lambda q: (q.min() + q.max()) / 2)(A2[abs(A2[:, 0] - x) < .02][:, k]) for k in (1, 2)] for x in ax]); cs = lambda x: np.c_[np.interp(x, ax, cen[:, 0]), np.interp(x, ax, cen[:, 1])]
    x = np.r_[np.linspace(.112, .505, 48), .512]; ra = profile(A2, np.clip(x, .215, .55), cs, 0); rs = profile(S, np.clip(x, .125, .27), cs, 0); k = np.clip((x - .17) / .13, 0, 1)[:, None]; k = k * k * (3 - 2 * k); r = (rs + .0095) * (1 - k) + (ra + np.interp(x, [.17, .30, .40, .512], [.022, .026, .034, .056])[:, None]) * k; r += .003 * np.cos(th * 5 + x[:, None] * 9) * np.clip((x - .3) / .2, 0, 1)[:, None]; c = cs(x)
    P = np.stack([np.repeat(x[:, None], C, 1), c[:, :1] + r * np.cos(th), c[:, 1:] + r * np.sin(th)], -1) * mir; src = (np.r_[cloth['P'][sv][S[:, 0] < .235], body['P'][av][A[:, 0] > .225]], np.r_[cloth['W'][sv][S[:, 0] < .235], body['W'][av][A[:, 0] > .225]]); cc_ = lambda T: T - np.c_[T[:, 0], np.interp(T[:, 0] * s, x, c[:, 0]), np.interp(T[:, 0] * s, x, c[:, 1])]
    def ws(T): W_ = near(T, src, 14); a_ = np.clip((T[:, 0] * s - .42) / .06, 0, 1)[:, None]; H_ = np.zeros_like(W_); H_[:, node['LowerArm_L' if s > 0 else 'LowerArm_R']] = 1; return W_ * (1 - a_) + H_ * a_
    T, F, U, w, N_ = shellmesh(P, cc_, ws); q = T[F][:, :, 0].min(1) * 1. if s > 0 else -T[F][:, :, 0].max(1); add(T - N_ * .0022, F[q > .33][:, ::-1], np.full((len(T), 2), .5), w, 'lining', -N_)
    m_ = P[-5:]; T2, F2, _ = grid(m_); fn = np.cross(T2[F2[:, 1]] - T2[F2[:, 0]], T2[F2[:, 2]] - T2[F2[:, 0]]); o = cc_(T2); F2 = F2 if (fn * o[F2[:, 0]]).sum() > 0 else F2[:, ::-1]; n2 = N_[-5 * C:]; add(T2 + n2 * .0018, F2, np.full((len(T2), 2), .5), w[-5 * C:], 'lining', n2)

for s in (1, -1):          # 긴 바지: 다리 하나마다 허리까지 올라가는 관.  가운데(x=0)에서 두 짝이 맞붙는다
    lv, hv = vert(body, LEG), vert(cloth, SHORT); BP, BW = np.r_[body['P'][lv], cloth['P'][hv]], np.r_[body['W'][lv], cloth['W'][hv]]; bv = BP[:, 0] * s > -.002; mir = np.array([s, 1, 1]); L = BP[bv] * mir; ay = np.r_[.15, .22, .30, .40, .50, .58, .645]; lq = body['P'][vert(body, LEG)]; lq = lq[lq[:, 0] * s > 0] * mir
    lc = np.array([[(q.min() + q.max()) / 2 for q in lq[abs(lq[:, 1] - y) < .02][:, [0, 2]].T] for y in ay]); ay = np.r_[ay, .74, .87]; lc = np.r_[lc, [[.066, -.008], [.062, -.008]]]; cl = lambda y: np.c_[np.interp(y, ay, lc[:, 0]), np.interp(y, ay, lc[:, 1])]
    y = np.r_[.078, .074, .078, np.linspace(.086, .872, 84)]; r = profile(L, np.clip(y, .15, .85), cl, 1, .008); r[y < .15] = np.maximum(r[y < .15], r[(y >= .15)][0].mean()); r = r + np.interp(y, [.07, .15, .30, .50, .68, .80, .845, .87], [.022, .020, .017, .014, .011, .0065, .0045, .002])[:, None]; r[0] -= .010; r[1] -= .003
    r += (.0022 * np.sin(y * 62 + 1.4 * np.sin(y * 23))[:, None] * (1 + .6 * np.cos(th * 2 + s))[None] * np.clip((.70 - y) / .1, 0, 1)[:, None] * (y > .10)[:, None]); c = cl(y)
    P = np.stack([np.maximum(c[:, :1] + r * np.cos(th), -.0006 - np.clip((.64 - y) / .02, 0, 1)[:, None]), np.repeat(y[:, None], C, 1), c[:, 1:] + r * np.sin(th)], -1); T, F, U = grid(P * mir, s < 0); U[:, 1] = np.repeat(np.clip((y - .074) / .798, 0, 1), C)
    add(T, F, U, near(T, (BP[bv], BW[bv]), 14), 'pants')
# ---- 심야 배달부: 부푼 재킷, 카고 바지, 두툼한 하이탑, 빛나는 선(neon).  로브·잠옷 바지와 함께 입지 않으므로 텍스처 자리를 같이 쓴다
def facing(T, F, o): fn = np.cross(T[F[:, 1]] - T[F[:, 0]], T[F[:, 2]] - T[F[:, 0]]); return F if (fn * (T - o)[F[:, 0]]).sum() > 0 else F[:, ::-1]
def normals(T, F): fn = np.cross(T[F[:, 1]] - T[F[:, 0]], T[F[:, 2]] - T[F[:, 0]]); N = np.zeros_like(T); [np.add.at(N, F[:, k], fn) for k in range(3)]; q = np.unique(np.round(T, 6), axis=0, return_inverse=True)[1].ravel(); S = np.zeros((q.max() + 1, 3)); np.add.at(S, q, N); N = S[q]; return N / (np.linalg.norm(N, axis=1, keepdims=True) + 1e-12)
class Skin:          # 격자 면: 메시로 넣고, 그 위에 선을 그릴 수 있게 기억한다
    def __init__(s, X, o, W, rect, part): s.part = 'work' if 'work' in part else 'jacket' if 'jacket' in part else 'cargo' if 'cargo' in part else 'sneaker'; T, F, U = grid(X); o = np.broadcast_to(o, X.shape).reshape(-1, 3); F = facing(T, F, o); s.P, s.N, s.W = X, normals(T, F).reshape(X.shape), W(T).reshape(*X.shape[:2], -1); add(T, F, U, s.W.reshape(len(T), -1), rect, s.N.reshape(-1, 3), part)
    def at(s, A, i, j): i, j = np.clip(i, 0, A.shape[0] - 1.001), np.clip(j, 0, A.shape[1] - 1.001); a, c = i.astype(int), j.astype(int); u, v = (i - a)[:, None], (j - c)[:, None]; return (A[a, c] * (1 - v) + A[a, c + 1] * v) * (1 - u) + (A[a + 1, c] * (1 - v) + A[a + 1, c + 1] * v) * u
    def line(s, i, j, w=.0024, lift=.0022, n=60, part=None, rect='trim'):          # (줄, 칸)을 잇는 빛나는 띠
        k = np.linspace(0, 1, len(i)); q = np.linspace(0, 1, n); i, j = np.interp(q, k, i), np.interp(q, k, j); P, N, W = s.at(s.P, i, j), s.at(s.N, i, j), s.at(s.W, i, j); N /= np.linalg.norm(N, axis=1, keepdims=True); t = np.gradient(P, axis=0); e = np.cross(N, t); e /= np.linalg.norm(e, axis=1, keepdims=True) + 1e-9; X = np.stack([P + e * w * a + N * lift * b_ for a, b_ in ((-1, .2), (-.7, 1), (.7, 1), (1, .2))], 1); T, F, U = grid(X); F = facing(T, F, np.repeat(P - N * .02, 4, 0)); add(T, F, U, np.repeat(W, 4, 0), rect, np.repeat(N, 4, 0), part or 'neon_' + s.part)
JR = [i for i in range(len(yy_)) if yy_[i] > .893]; jy = yy_[JR]; r = rad[JR].copy(); r -= .026 * (abs(np.sin(ph)) ** 6)[None] * np.interp(np.arange(len(r)), [5, 11, 19, 24], [0, 1, 1, 0])[:, None]; m0 = len(el); r[m0 - 4:] = np.maximum.accumulate(r[m0 - 4:], axis=0) * .15 + r[m0 - 4:] * .85; r += np.interp(jy, [.89, .93, 1.05, 1.18, 1.25], [.001, .005, .005, .003, .000])[:, None] + (.0020 * np.sin(jy * 120) * np.interp(jy, [.89, .94, 1.02, 1.08], [0, 1, .5, 0]))[:, None]
c_ = np.where(np.arange(len(JR)) < m0, np.cos(el[np.minimum(JR, m0 - 1)]), 1.); s_ = np.where(np.arange(len(JR)) < m0, np.sin(el[np.minimum(JR, m0 - 1)]), 0.); X = np.stack([(r * c_[:, None]) * np.sin(ph), np.where(np.arange(len(JR)) < m0, mid[1] + (r * s_[:, None]).T, jy).T, mid[2] + (r * c_[:, None]) * np.cos(ph)], -1); axis_ = lambda X: np.stack([0 * X[:, :, 0], np.minimum(X[:, :, 1], 1.13), 0 * X[:, :, 0] + mid[2]], -1); wj = lambda T: near(T, wsrc, 24); jk = Skin(X, axis_(X), wj, 'robe', 'jacket')
def ring(y, r, z, tilt, W, rect, part): X = np.stack([r[:, None] * np.sin(ph), y[:, None] - tilt[:, None] * np.cos(ph), z[:, None] + r[:, None] * 1.02 * np.cos(ph)], -1); return Skin(X, np.stack([0 * y, y, z], -1)[:, None], W, rect, part)
hb = np.linspace(0, 1, 7); X = np.repeat(X[-1:], 7, 0) + 0; X[:, :, 1] = .906 - .034 * hb[:, None]; o = np.c_[np.sin(ph), 0 * ph, np.cos(ph)]; X = X + o[None] * np.array([-.012, .0015, .003, .003, .003, .0015, -.014])[:, None, None]; hem_ = Skin(X, axis_(X), wj, 'lining', 'jackettrim')
V_ = lambda *a: np.array(a, float); wn = lambda T: (lambda a: near(T, vest, 24) * (1 - a) + rigid(len(T), .55) * a)(np.clip((T[:, 1] - 1.235) / .05, 0, 1)[:, None])
collar_ = ring(V_(1.228, 1.240, 1.256, 1.274, 1.290, 1.301, 1.306, 1.303), V_(.094, .087, .083, .082, .083, .0835, .080, .0765), np.full(8, -.030), V_(.004, .006, .010, .015, .019, .021, .021, .021), wn, 'robe', 'jacket'); X = collar_.P[-1:] + 0; X = np.concatenate([X, X * [.96, 1, 1] - [0, .03, 0], X * [.92, 1, 1] - [0, .065, 0]]); T, F, U = grid(X); F = facing(T, F, V_(0, 1.27, -.03))[:, ::-1]; add(T, F, U, wn(T), 'lining', None, 'jackettrim')
ring(V_(1.226, 1.234, 1.245, 1.262, 1.276, 1.283, 1.281), V_(.060, .057, .055, .0525, .0535, .054, .0505), np.full(7, -.031), V_(0, .002, .005, .009, .012, .013, .013), wn, 'trim', 'jackettrim')
# 공장장의 안전 조끼: 같은 몸통에서 소매를 빼고 덜 부풀린다.  반사띠는 neon_work
def slim(P, d): ax = axis_(P); n = P - ax; n[:, :, 1] = 0; return P - n / (np.linalg.norm(n, axis=2, keepdims=True) + 1e-9) * d
for S_, rect_, part_ in ((jk, 'robe', 'workvest'), (hem_, 'lining', 'workvesttrim'), (collar_, 'robe', 'workvest')): Xw = slim(S_.P, .0040) if S_ is not collar_ else S_.P * [.95, 1, .94] + [0, -.002, .0006]; k_ = Skin(Xw, axis_(Xw) if S_ is not collar_ else np.stack([0 * Xw[:, :, 0], Xw[:, :, 1], Xw[:, :, 2] * 0 + .010], -1), wj if S_ is not collar_ else wn, rect_, part_); wv = k_ if S_ is jk else wv
add(T, F, U, wn(T), 'lining', None, 'workvesttrim'); ring(V_(1.226, 1.234, 1.245, 1.262, 1.276, 1.283, 1.281), V_(.060, .057, .055, .0525, .0535, .054, .0505), np.full(7, -.031), V_(0, .002, .005, .009, .012, .013, .013), wn, 'trim', 'workvesttrim')
row = lambda y: m0 + np.interp(-y, -jy[m0:], np.arange(len(JR) - m0)); lo_, hi_ = row(.955), row(1.035)
wv.line([2, 8, len(JR) - 1], [.01, .01, .01], .0055, .0030, part='workvesttrim', rect='lining')
for b_ in (lo_, hi_): wv.line([b_, b_], [0, NA - 1.01], .0115, .0028, n=150)
for s in (1, -1):
    f = lambda j: j if s > 0 else NA - 1 - j
    wv.line([hi_, m0 + 2, 5], [f(9), f(9), f(9)], .0105, .0026, n=50); wv.line([5, m0 + 2, hi_], [f(27), f(27), f(27)], .0105, .0026, n=50)
nr = len(JR) - 1; q = np.arange(NA); 
for a in (0, 1): jk.line([2, 8, nr], [2.2, 2.2, 2.2], .0026) if a == 0 else None
for s in (1, -1):
    f = lambda j: j if s > 0 else NA - 1 - j
    jk.line([m0 + 2, m0 + 2, m0 - 6], [f(5), f(11), f(16.5)], .0022, n=50); jk.line([nr - 3, m0 + 6, m0 - 3], [f(36 - 1.5), f(36 - 1.5), f(36 - 9)], .0026); jk.line([m0 + 3, m0 + 3], [f(36 - 3.5), f(36 - 7.5)], .0050, n=20)          # 가슴의 꺾인 선, 등의 갈라지는 두 줄
collar_.line([4.6, 4.6], [0, NA - 1.01], .0018, n=120); hem_.line([3, 3], [6, 66], .0018, n=120)
for s in (1, -1):          # 부푼 소매
    side = lambda M, L: vert(M, [i for i in L if np.sign(M['P'][M['F'][M['c'] == i][0, 0], 0]) == s]); sv, av = side(cloth, SLEEVE), side(body, ARM); mir = np.array([s, 1, 1]); S, A = cloth['P'][sv] * mir, body['P'][av] * mir; A2 = A[A[:, 0] < .56]
    ax = np.linspace(.21, .55, 12); cen = np.array([[(lambda q: (q.min() + q.max()) / 2)(A2[abs(A2[:, 0] - x) < .02][:, k]) for k in (1, 2)] for x in ax]); cs = lambda x: np.c_[np.interp(x, ax, cen[:, 0]), np.interp(x, ax, cen[:, 1])]; src = (np.r_[cloth['P'][sv][S[:, 0] < .235], body['P'][av][A[:, 0] > .225]], np.r_[cloth['W'][sv][S[:, 0] < .235], body['W'][av][A[:, 0] > .225]])
    def tb(x, ex, rect, part): ra = profile(A2, np.clip(x, .215, .55), cs, 0); rs = profile(S, np.clip(x, .125, .27), cs, 0); k = np.clip((x - .16) / .14, 0, 1)[:, None]; k = k * k * (3 - 2 * k); r_ = rs * (1 - k) + (ra + .006) * k + ex; c = cs(x); X = np.stack([np.repeat(x[:, None], C, 1), c[:, :1] + r_ * np.cos(th), c[:, 1:] + r_ * np.sin(th)], -1) * mir; return Skin(X, np.stack([x * s, c[:, 0], c[:, 1]], -1)[:, None], lambda T: near(T, src, 14), rect, part)
    x = np.r_[np.linspace(.104, .500, 62), .508]; e = np.interp(x, [.104, .15, .25, .36, .46, .495, .508], [.000, .004, .008, .011, .014, .010, .002]); sl_ = tb(x, e[:, None] + .0024 * np.sin(x[:, None] * 88 + .8 * np.sin(th)) * np.clip((x - .20) / .08, 0, 1)[:, None], 'sleeve', 'jacket')
    tb(V_(.500, .503, .512, .528, .540, .545, .543), V_(.002, .0055, .006, .0055, .005, .003, -.001)[:, None], 'lining', 'jackettrim'); up = C // 4 * 0 + 0          # th = 0: 팔 위쪽
    sl_.line([6, 58], [1.0, 1.0], .0024, n=80); sl_.line([33, 33], [0, C - 1.01], .0030, n=80); sl_.line([36, 36], [0, C - 1.01], .0012, n=80)
for s in (1, -1):          # 카고 바지: 무릎은 넉넉하고 발목에서 조인다
    lv, hv = vert(body, LEG), vert(cloth, SHORT); BP, BW = np.r_[body['P'][lv], cloth['P'][hv]], np.r_[body['W'][lv], cloth['W'][hv]]; bv = BP[:, 0] * s > -.002; mir = np.array([s, 1, 1]); L = BP[bv] * mir; ay = np.r_[.15, .22, .30, .40, .50, .58, .645]; lq = body['P'][vert(body, LEG)]; lq = lq[lq[:, 0] * s > 0] * mir
    lc = np.array([[(q.min() + q.max()) / 2 for q in lq[abs(lq[:, 1] - y) < .02][:, [0, 2]].T] for y in ay]); ay = np.r_[ay, .74, .87]; lc = np.r_[lc, [[.066, -.008], [.062, -.008]]]; cl = lambda y: np.c_[np.interp(y, ay, lc[:, 0]), np.interp(y, ay, lc[:, 1])]; wl = lambda T: near(T, (BP[bv], BW[bv]), 14)
    def leg(y, ex, rect, part, w0=0, w1=C - 1, nc=C): r_ = profile(L, np.clip(y, .15, .85), cl, 1, .008); r_[y < .15] = np.maximum(r_[y < .15], profile(L, V_(.15), cl, 1, .008)); r_ = r_ + ex(y); q = np.linspace(w0, w1, nc); r_ = np.stack([np.interp(q, np.arange(C), z) for z in r_]); a_ = q * 2 * np.pi / (C - 1); c = cl(y); X = np.stack([np.maximum(c[:, :1] + r_ * np.cos(a_), -.0006 - np.clip((.64 - y) / .02, 0, 1)[:, None]), np.repeat(y[:, None], nc, 1), c[:, 1:] + r_ * np.sin(a_)], -1); return X * mir, np.stack([c[:, 0] * s, y, c[:, 1]], -1)[:, None]
    ex = lambda y: np.interp(y, [.12, .135, .17, .28, .42, .60, .72, .80, .845, .87], [.004, .010, .013, .015, .015, .014, .011, .0070, .0045, .002])[:, None] + (.0022 * np.sin(y * 70 + 1.5 * np.sin(y * 21)))[:, None] * (1 + .6 * np.cos(th * 2 + s))[None] * np.clip((.70 - y) / .1, 0, 1)[:, None]
    y = np.linspace(.128, .872, 86); X, o = leg(y, ex, '', ''); lg = Skin(X, o, wl, 'pants', 'cargo'); y = V_(.150, .147, .136, .124, .114, .111); X, o = leg(y, lambda y: V_(.003, .009, .0095, .009, .008, .003)[:, None], '', ''); Skin(X, o, wl, 'lining', 'cargotrim')
    # 허벅지 주머니와 덮개, 끈.  th = 0: 바깥쪽
    for ya, yb, up_, part, rect, a0 in ((.462, .572, .013, 'cargo', 'pants', 4.6), (.548, .584, .018, 'cargotrim', 'lining', 4.9)): y = np.r_[ya, ya + .001, np.linspace(ya + .004, yb - .004, 8), yb - .001, yb]; h_ = np.r_[0, .8, np.ones(8), .8, 0]; nq = 13; g_ = np.r_[0, .8, np.ones(nq - 4), .8, 0]; X, o = leg(y, lambda y: ex(y) * 1. - .001, '', '', 0, C - 1, C); X = np.stack([np.stack([np.interp(np.linspace(-a0, a0, nq) % (C - 1), np.arange(C), X[i, :, k]) for k in range(3)], -1) for i in range(len(y))]); n_ = X - o; n_[:, :, 1] = 0; n_ /= np.linalg.norm(n_, axis=2, keepdims=True); pk = Skin(X + n_ * (up_ * h_[:, None] * g_[None])[..., None], o, wl, rect, part)
    y = np.linspace(.405, .421, 5); X, o = leg(y, lambda y: ex(y) + V_(.0, .0030, .0036, .0030, .0)[:, None], '', ''); Skin(X, o, wl, 'lining', 'cargotrim'); lg.line([37, 6], [.8, .8], .0024, n=60); lg.line([78, 54], [.8, .8], .0024, n=50); pk.line([5.5, 5.5], [2.5, nq - 3.5], .0016, n=24)
    # 하이탑: 두꺼운 밑창과 폭신한 목
    from scipy.spatial import ConvexHull
    sh = shoes['P'][vert(shoes, [i for i in np.unique(shoes['c']) if i not in SOCK])]; sh = sh[sh[:, 0] * s > 0] * mir; q2 = sh[sh[:, 1] < .045][:, [0, 2]]; c2 = (q2.min(0) + q2.max(0)) / 2; hv_ = q2[ConvexHull(q2).vertices]; a_ = np.linspace(0, 2 * np.pi, 65); D = np.c_[np.sin(a_), np.cos(a_)]; H2 = ConvexHull(q2).equations; r2 = np.array([np.min([-(e_[:2] @ c2 + e_[2]) / (e_[:2] @ d_) for e_ in H2 if e_[:2] @ d_ > 1e-9]) for d_ in D]); r2[:-1] = gaussian_filter1d(r2[:-1], 1.2, mode='wrap'); r2[-1] = r2[0]
    foot = 'Foot_L' if s > 0 else 'Foot_R'; wf = lambda T: near(T * [1, 0, 1] + [0, .01, 0], (shoes['P'][(shoes['P'][:, 0] * s > 0) & (shoes['P'][:, 1] < .03)], shoes['W'][(shoes['P'][:, 0] * s > 0) & (shoes['P'][:, 1] < .03)]), 12)
    yo = V_(.0005, .0005, .004, .012, .020, .030, .037, .040, .038); ro = V_(-.05, .003, .008, .0095, .0085, .0095, .0085, .004, -.006); X = np.stack([np.stack([c2[0] + (r2 + e_) * D[:, 0], np.full(65, y_), c2[1] + (r2 + e_) * D[:, 1]], -1) for y_, e_ in zip(yo, ro)]) * mir; so = Skin(X, V_(c2[0] * s, .02, c2[1]), wf, 'trim', 'sneaker'); so.line([4, 4], [0, 63.99], .0030, .0018, 130)
    fr = np.linspace(1, .12, 16); G_ = np.stack([np.stack([c2[0] + (r2 + .003) * f * D[:, 0], np.zeros(65), c2[1] + (r2 + .003) * f * D[:, 1]], -1) for f in fr]); dd = np.linalg.norm(G_[:, :, None, [0, 2]] - sh[None, None, :, [0, 2]], axis=3); hh = np.where(dd < .012, sh[None, None, :, 1], 0).max(2); hh = np.maximum.accumulate(np.where(G_[:, :, 2] > c2[1] - .02, hh, hh), axis=0); hh[0] = .034; hh[1:] = np.maximum(hh[1:], .046) + .004; hh[:, :-1] = gaussian_filter1d(hh[:, :-1], 1.5, axis=1, mode='wrap'); hh[:, -1] = hh[:, 0]; hh[1:] = gaussian_filter1d(hh[1:], 1.2, axis=0, mode='nearest'); G_[:, :, 1] = np.minimum(hh, .094); up_s = Skin(G_ * mir, V_(c2[0] * s, -.05, c2[1]), wf, 'boot', 'sneakerup')          # 신발 등
    for f_ in (3.2, 4.6, 6.0): up_s.line([f_, f_ - .6, f_], [58.5 + 1, 63.99, 63.99], .0030, .003, 16) if False else None
    kv = side(shoes, SOCK); K = shoes['P'][kv] * mir; by = V_(.062, .072, .090, .110, .130, .146, .154, .156, .150); kc = np.array([[(q.min() + q.max()) / 2 for q in K[abs(K[:, 1] - min(max(y_, .06), .145)) < .012][:, [0, 2]].T] for y_ in by]); kr = np.array([[(((K[abs(K[:, 1] - min(max(y_, .06), .145)) < .012][:, [0, 2]] - kc[i]) @ np.array([np.cos(h), np.sin(h)])).max()) for h in th] for i, y_ in enumerate(by)]); kr = kr + V_(.006, .010, .011, .012, .015, .017, .015, .010, .002)[:, None]; X = np.stack([kc[:, :1] + kr * np.cos(th), np.repeat(by[:, None], C, 1), kc[:, 1:] + kr * np.sin(th)], -1) * mir; hi = Skin(X, np.stack([kc[:, 0] * s, by, kc[:, 1]], -1)[:, None], lambda T: near(T, (shoes['P'][kv], shoes['W'][kv]), 12), 'boot', 'sneakerup'); hi.line([4.5, 4.5], [0, C - 1.01], .0016, n=60)
fv = vest[0][(abs(vest[0][:, 0]) < .02) & (vest[0][:, 2] > 0)]
for by in (1.065, 1.010, .955, .900):          # 잠옷 단추
    z = fv[abs(fv[:, 1] - by) < .012][:, 2].max(); p = np.linspace(0, np.pi / 2, 5)[:, None]; q = np.linspace(0, 2 * np.pi, 13)[None]; P = np.stack([.0085 * np.sin(p) * np.cos(q), .0085 * np.sin(p) * np.sin(q), .0050 * np.cos(p) + 0 * q], -1) + [0, by, z]; T, F, U = grid(P); fn = np.cross(T[F[:, 1]] - T[F[:, 0]], T[F[:, 2]] - T[F[:, 0]]); F = F if fn[:, 2].sum() > 0 else F[:, ::-1]; add(T, F, U, near(T, vest, 24), 'trim')

# >>> 더플코트·후드티·우비·한복 저고리와 치마·멜빵·장화.  색 자리(TILE)를 따로 써서 다른 옷과 섞이지 않는다
TILE = {'coat': (0, 0), 'coat2': (.0317, 0), 'coat3': (.0635, 0), 'coat4': (.0952, 0), 'chima': (.127, 0), 'chima2': (.3267, 0), 'bib2': (.3584, 0), 'rubber': (.3901, 0), 'rubber2': (.4219, 0), 'gem': (.0352, .022), 'gem2': (.0669, .022), 'sky': (.0986, .022)}; R.update({k: (x + .012, y + .009, x + .020, y + .013) for k, (x, y) in TILE.items()})
sm = lambda x: (lambda q: q * q * (3 - 2 * q))(np.clip(x, 0, 1)); pf = np.linspace(-np.pi, np.pi, NA); FR = NA // 2          # 새 옷은 이음매가 등 뒤에 있다: 앞 가운데가 FR째 칸
def radii(pts, lows):          # 몸통 겉면까지의 거리: 어깨 위는 각도로, 아래는 높이로
    d = pts - mid; dr = np.hypot(d[:, 0], d[:, 2]); da = np.arctan2(d[:, 0], d[:, 2]); de = np.arctan2(d[:, 1], dr); Z = np.zeros((len(el) + len(lows), NA))
    for j, p in enumerate(pf):
        na = abs((da - p + np.pi) % (2 * np.pi) - np.pi) < .12
        for i, e_ in enumerate(el): q = na & (abs(de - e_) < .07); Z[i, j] = np.linalg.norm(d[q], axis=1).max() if q.any() else np.nan
        for i, y in enumerate(lows): q = na & (abs(pts[:, 1] - y) < .014); Z[len(el) + i, j] = dr[q].max() if q.any() else np.nan
        q = Z[:, j]; bad = np.isnan(q); q[bad] = np.interp(np.flatnonzero(bad), np.flatnonzero(~bad), q[~bad])
    Z[:, :-1] = gaussian_filter1d(Z[:, :-1], 1.3, axis=1, mode='wrap'); Z[:, -1] = Z[:, 0]; return gaussian_filter1d(Z, 1.6, axis=0, mode='nearest')
def surf(Z, lows):
    n = len(el); c = np.r_[np.cos(el), np.ones(len(lows))][:, None]; Y = np.r_[mid[1] + Z[:n] * np.sin(el)[:, None], np.repeat(np.array(lows)[:, None], NA, 1)]; return np.stack([Z * c * np.sin(pf), Y, mid[2] + Z * c * np.cos(pf)], -1)
def drape(T):          # 긴 옷자락: 앞은 허벅지를 따라가 앉거나 쪼그려도 무릎까지 덮고, 뒤는 치마를 따라간다
    W_ = near(np.c_[T[:, 0], np.maximum(T[:, 1], .575), T[:, 2]], wsrc, 24); f = sm((T[:, 2] + .185) / .11) * sm((.875 - T[:, 1]) / .17); u = sm((T[:, 0] + .10) / .20); L_ = np.zeros_like(W_); L_[:, node['UpperLeg_L']] = u; L_[:, node['UpperLeg_R']] = 1 - u; return W_ * (1 - f)[:, None] + L_ * f[:, None]
class Skin2(Skin):
    def __init__(s, X, o, W, rect, part): Skin.__init__(s, X, o, W, rect, part); s.part = part; s.wf = W
RB = np.c_[np.roll(rad[:, :-1], FR, 1), np.zeros(len(rad))]; RB[:, -1] = RB[:, 0]; Lall = np.r_[ys]; RB[len(el) - 6:] -= .007; RB -= .034 * (abs(np.sin(pf)) ** 6)[None] * np.interp(np.arange(len(RB)), [5, 11, 19, 25], [0, 1, 1, 0])[:, None]; NECK = lambda part: ring(V_(1.232, 1.244, 1.252, 1.260, 1.272, 1.281, 1.279), V_(.104, .088, .068, .0545, .0535, .054, .0505), np.full(7, -.031), V_(0, .002, .005, .009, .012, .013, .013), wn, 'coat4', part)
def torso(lo, ex, part, rect='coat', acc=.15, wave=0., nw=14, W=wj, top=0, hem=None):          # lo까지 내려오는 닫힌 몸통
    lows = np.r_[Lall[Lall > lo + .004], lo]; Z = np.array([np.interp(-lo, -Lall, RB[len(el):, j]) for j in range(NA)]); Z = np.r_[RB[:len(el) + len(lows) - 1], Z[None]]; m = len(el); Z[m - 4:] = np.maximum.accumulate(Z[m - 4:], axis=0) * acc + Z[m - 4:] * (1 - acc); Y0 = np.r_[mid[1] + Z[:m].mean(1) * np.sin(el), lows]; Z = Z + ex(Y0)[:, None] + wave * sm((1.02 - Y0) / .3)[:, None] * np.cos(pf * nw); X = surf(Z, lows)[top:]; X = hem(X) if hem else X
    k = Skin2(X, axis_(X), W, rect, part); k.y = Y0[top:]; k.row = lambda y: np.interp(-y, -k.y, np.arange(len(k.y))); E_ = X[-1:] - mid; E_[..., 1] = 0; E_ /= np.linalg.norm(E_, axis=2, keepdims=True); In = np.concatenate([X[-1:], X[-1:] - E_ * .004 + [0, .001, 0], X[-1:] - E_ * .016 + [0, .012, 0]]); T, F, U = grid(In); F = facing(T, F, T * [1, 0, 1] + [0, lo + .1, 0]); add(T, F, U, W(T), 'coat2' if rect == 'coat' else rect, None, part); return k
def band(k, y0, y1, h, rect, part, over=.0):          # 몸통을 두르는 띠 (밑단 골지, 허리띠)
    v = np.linspace(0, 1, 7); yv = y0 + (y1 - y0) * v; i = k.row(np.clip(yv, k.y[-1], None)); P_ = np.stack([[k.at(k.P, np.array([a_]), np.array([float(j)]))[0] for j in range(NA)] for a_ in i]); N_ = P_ - axis_(P_); N_[..., 1] = 0; N_ /= np.linalg.norm(N_, axis=2, keepdims=True); P_[..., 1] = yv[:, None]; X = P_ + N_ * (h * np.array([-1.5, .8, 1, 1, 1, .8, -1.5]))[:, None, None]; return Skin2(X, axis_(X), getattr(k, 'wf', wj), rect, part)
def patch(k, yf, jf, h, rect, part, n=(13, 13), edge=.16):          # 겉면에 덧댄 조각: 주머니, 멜빵 가슴판.  yf(v), jf(u, v)
    v, u = np.meshgrid(np.linspace(0, 1, n[0]), np.linspace(0, 1, n[1]), indexing='ij'); Y = yf(v, u); J_ = jf(u, v); i = k.row(Y.ravel()); P_ = k.at(k.P, i, J_.ravel()); N_ = k.at(k.N, i, J_.ravel()); N_ /= np.linalg.norm(N_, axis=1, keepdims=True); b = np.minimum(np.minimum(u, 1 - u), np.minimum(v, 1 - v)); b = np.where(b <= 0, -.35, np.sqrt(np.clip(b / edge, 0, 1))); X = (P_ + N_ * (h * b.ravel())[:, None]).reshape(*n, 3); return Skin2(X, axis_(X), getattr(k, 'wf', wj), rect, part)
def spot(k, y, j, out_=0.):  i = np.array([k.row(y)]); j = np.array([float(j)]); p, n = k.at(k.P, i, j)[0], k.at(k.N, i, j)[0]; n /= np.linalg.norm(n); return p + n * out_, n, k.at(k.W, i, j)[0]
def blob(k, y, j, a_, rect, part, out_=.002, turn=0.):          # 단추: a_ = (가로, 세로, 두께)
    p, n, w = spot(k, y, j, out_); r_ = np.cross([0, 1., 0], n); r_ /= np.linalg.norm(r_); u_ = np.cross(n, r_); r2_ = r_ * np.cos(turn) + u_ * np.sin(turn); u2 = -r_ * np.sin(turn) + u_ * np.cos(turn); A_, B_ = np.meshgrid(np.linspace(0, np.pi, 9), np.linspace(0, 2 * np.pi, 17), indexing='ij'); X = p + (np.sin(A_) * np.cos(B_))[..., None] * r2_ * a_[0] + (np.sin(A_) * np.sin(B_))[..., None] * u2 * a_[1] + np.cos(A_)[..., None] * n * a_[2]; T, F, U = grid(X); add(T, facing(T, F, p), U, np.repeat(w[None], len(T), 0), rect, None, part)
def cord(path, r1, r2_, W, rect, part, up=(1., 0, 0)):          # 끈과 리본
    path = np.asarray(path, float); n = len(path); P_ = tube(path, np.broadcast_to(r1, n) * 1., np.broadcast_to(r2_, n) * 1., np.array(up)); P_[0] = path[0] + (P_[0] - path[0]) * .15; P_[-1] = path[-1] + (P_[-1] - path[-1]) * .15; T, F, U = grid(P_); add(T, facing(T, F, np.repeat(path, C, 0)), U, W(T), rect, None, part)
spl = lambda P_, n=26: (lambda t_: np.c_[[np.interp(np.linspace(0, 1, n), t_, gaussian_filter1d(np.interp(np.linspace(0, 1, 200), t_, np.array(P_, float)[:, k_]), 12, mode='nearest')[np.round(t_ * 199).astype(int)] if False else np.array(P_, float)[:, k_]) for k_ in range(3)]].T)(np.linspace(0, 1, len(P_)))
def smooth(P_, n=30, s_=2.2): Q = spl(P_, n * 3); e0, e1 = Q[0].copy(), Q[-1].copy(); Q = gaussian_filter1d(Q, s_ * 3, axis=0, mode='nearest'); Q = Q[::3]; Q[0] = e0; Q[-1] = e1; return Q
def arms(part, ex, x1, cuff=None, rect='coat', x0=.104, wave=.0014, inner='coat2', droop=0.):          # 소매.  ex(x, 아래쪽 정도)
    made_ = []
    for s in (1, -1):
        side = lambda M, L: vert(M, [i for i in L if np.sign(M['P'][M['F'][M['c'] == i][0, 0], 0]) == s]); sv, av = side(cloth, SLEEVE), side(body, ARM); mir = np.array([s, 1, 1]); S, A = cloth['P'][sv] * mir, body['P'][av] * mir; A2 = A[A[:, 0] < .56]
        ax = np.linspace(.21, .55, 12); cen = np.array([[(lambda q: (q.min() + q.max()) / 2)(A2[abs(A2[:, 0] - x) < .02][:, k]) for k in (1, 2)] for x in ax]); cs = lambda x: np.c_[np.interp(x, ax, cen[:, 0]), np.interp(x, ax, cen[:, 1])]; src = (np.r_[cloth['P'][sv][S[:, 0] < .235], body['P'][av][A[:, 0] > .225]], np.r_[cloth['W'][sv][S[:, 0] < .235], body['W'][av][A[:, 0] > .225]])
        hand = np.zeros(len(g['nodes'])); hand[node['LowerArm_L' if s > 0 else 'LowerArm_R']] = 1
        def wa(T): a_ = sm((T[:, 0] * s - .44) / .06)[:, None]; return near(T, src, 14) * (1 - a_) + hand * a_
        def sleeve_(x, E_, rect, o_in=False): ra = profile(A2, np.clip(x, .215, .55), cs, 0); rs = profile(S, np.clip(x, .125, .27), cs, 0) * .94; k = sm((x - .16) / .14)[:, None]; r_ = rs * (1 - k) + (ra + .006) * k + E_; c = cs(x); X = np.stack([np.repeat(x[:, None], C, 1), c[:, :1] + r_ * np.cos(th), c[:, 1:] + r_ * np.sin(th)], -1) * mir; o = np.stack([x * s, c[:, 0], c[:, 1]], -1)[:, None]; return Skin2(X, 2 * X - o if o_in else o, wa, rect, part)
        low = np.clip(-np.cos(th) * np.cos(droop) - np.sin(th) * np.sin(droop), 0, 1)[None]; x = np.linspace(x0, x1, 60); E_ = ex(x)[0][:, None] + ex(x)[1][:, None] * low + wave * np.sin(x[:, None] * 82 + .8 * np.sin(th)) * sm((x - .2) / .1)[:, None] * sm((x1 - x) / .04)[:, None]; k_ = sleeve_(x, E_, rect); k_.x = x; made_.append(k_); xi = V_(x1, x1 - .001, x1 - .02); e1 = E_[-1:]; sleeve_(xi, e1 + V_(0, -.003, -.008)[:, None], inner, True)
        if cuff: x = x1 + V_(-.004, -.001, .006, .016, .026, .031, .030) * cuff[1]; sleeve_(x, V_(cuff[0] - .008, cuff[0], cuff[0] + .001, cuff[0], cuff[0] - .001, cuff[0] - .005, cuff[0] - .011)[:, None], cuff[2])
    return made_
def hood(part, big, rect='coat', inner='coat2'):          # 뒤로 젖힌 모자: 앞은 목을 감싸고 뒤는 주머니처럼 늘어진다
    b_ = sm((1 - np.cos(pf)) / 2) ** 1.3; rows_ = []
    A_ = V_(.082, .0815, .086, .096, .107, .112, .108); YA = V_(1.240, 1.258, 1.272, 1.275, 1.262, 1.240, 1.222); B_ = V_(.080, .084, .098, .122, .142, .146, .120); YB = V_(1.262, 1.288, 1.302, 1.292, 1.248, 1.185, 1.150)
    for q in np.linspace(0, 6, 25): f = lambda v: np.interp(q, np.arange(7), v); r_ = f(A_) * (1 - b_) + f(B_) * big * b_; y_ = f(YA) * (1 - b_) + f(YB) * b_ - .012 * np.cos(pf) * (1 - b_); rows_.append(np.c_[r_ * np.sin(pf) * (1 + .10 * (1 - abs(np.cos(pf)))), y_, -.030 + r_ * np.cos(pf) * np.where(np.cos(pf) > 0, .98, 1.0)])
    X = gaussian_filter1d(np.array(rows_), 1.5, axis=0, mode='nearest'); c_o = np.zeros_like(X); a_ = np.sin(pf), np.cos(pf); rc = (.095 * (1 - b_) + .112 * b_); c_o[..., 0] = rc * a_[0]; c_o[..., 1] = 1.245 * (1 - b_) + 1.225 * b_; c_o[..., 2] = -.030 + rc * a_[1]; k = Skin2(X, c_o, wn, rect, part); T, F, U = grid(X[:7] - [0, .0, 0]); return k
def fold(k, rows_, j0, j1, lift, rect, part): i = np.linspace(*rows_, 9); k.line(i, np.linspace(j0, j1, 9), .004, lift, 40, part, rect)

[NECK(n_) for n_ in ('duffle', 'hoodie', 'rain', 'jeogori')]
# 더플코트: 무릎 위까지, 나무 토글 네 개, 뚜껑 달린 주머니
dk = torso(.560, lambda y: np.interp(y, [.56, .75, .93, 1.05, 1.18, 1.25], [.013, .006, .002, .003, .001, -.001]), 'duffle', wave=.0014, nw=9, W=drape); arms('duffle', lambda x: (np.interp(x, [.104, .15, .25, .40, .505], [-.002, .001, .004, .006, .009]), 0 * x), .512); hood('duffle', .96)
dk.line([4, dk.row(1.0), len(dk.y) - 1], [FR + 2.6, FR + 2.3, FR + 1.7], .0011, .0016, 90, 'duffle', 'coat2')
for y in (1.135, 1.055, .975, .895):
    i = dk.row(y); [dk.line([i + d_, i + d_ * .5, i], [FR - 4.6, FR - 2.4, FR - 1.2], .0019, .0034, 26, 'duffle', 'coat4') or dk.line([i, i + d_ * .5, i + d_], [FR + .8, FR + 2.4, FR + 4.6], .0019, .0034, 26, 'duffle', 'coat4') for d_ in (-.35, .35)]
    for j in (FR - 4.7, FR + 4.7): patch(dk, lambda v, u: y - .012 + .024 * v, lambda u, v: j - .85 + 1.7 * u, .0026, 'coat2', 'duffle', (7, 7), .2)
    blob(dk, y, FR, (.0200, .0056, .0056), 'coat3', 'duffle', .0070)
for s in (1, -1): patch(dk, lambda v, u: .690 + .105 * v, lambda u, v: FR + s * (5.0 + 6.4 * u), .0040, 'coat', 'duffle'); patch(dk, lambda v, u: .775 + .040 * v - .004 * np.sin(np.pi * u) * (1 - v), lambda u, v: FR + s * (4.7 + 7.0 * u), .0085, 'coat', 'duffle', (9, 13), .2)
# 오버핏 후드티: 엉덩이까지, 캥거루 주머니, 끈
hk = torso(.800, lambda y: np.interp(y, [.80, .83, .90, 1.05, 1.18, 1.25], [.000, .007, .010, .008, .003, -.001]), 'hoodie', wave=.0016, nw=7, acc=.4); arms('hoodie', lambda x: (np.interp(x, [.104, .15, .25, .40, .48, .505], [-.001, .004, .009, .013, .015, .005]), .004 * sm((x - .2) / .2)), .505, (.0050, 1.0, 'coat2'), wave=.0024); hood('hoodie', 1.0)
band(hk, .792, .836, .0030, 'coat2', 'hoodie'); hp = patch(hk, lambda v, u: .848 + .100 * v, lambda u, v: FR + (u - .5) * 2 * (9.2 - 3.4 * sm((v - .25) / .75)), .0055, 'coat', 'hoodie', (15, 21), .10); [hp.line([1.5, 5, 12.6], [q_, q_, q_], .0013, .0012, 40, 'hoodie', 'coat2') for q_ in (1.6, 18.4)]; hp.line([12.6, 12.6], [1.6, 18.4], .0013, .0012, 40, 'hoodie', 'coat2')
for s in (1, -1):
    Q = [spot(hk, y, FR + s * j, .004)[0] for y, j in ((1.215, 2.6), (1.18, 2.9), (1.14, 2.7), (1.10, 2.9), (1.065, 2.8))]; cord(smooth(np.r_[[[s * .028, 1.246, .066]], Q]), .0028, .0028, lambda T: near(T, vest, 24), 'coat4', 'hoodie'); blob(hk, 1.062, FR + s * 2.8, (.0036, .0085, .0036), 'coat4', 'hoodie', .004)
# 노란 우비: 아래로 퍼지는 모양, 둥근 깃, 똑딱단추
rk = torso(.552, lambda y: np.interp(y, [.552, .75, .93, 1.05, 1.18, 1.25], [.034, .019, .006, .004, .001, -.001]), 'rain', wave=.0042, nw=9, W=drape); arms('rain', lambda x: (np.interp(x, [.104, .15, .25, .40, .512], [-.002, .001, .005, .010, .016]), 0 * x), .512)
rk.line([4, rk.row(1.0), len(rk.y) - 1], [FR + 3.0, FR + 2.6, FR + 2.0], .0011, .0016, 90, 'rain', 'coat2'); [blob(rk, y, FR + .2, (.0092, .0092, .0040), 'coat4', 'rain', .0015) for y in (1.150, 1.055, .960)]; TUCK = []
for y in (.865, .770): c0_ = base; blob(rk, y, FR + .2, (.0092, .0092, .0040), 'coat4', 'rain', .0015); TUCK.append((c0_, base))
for s in (1, -1): patch(rk, lambda v, u: .790 + .036 * v, lambda u, v: FR + s * (5.4 + 6.0 * u + .0 * v), .0060, 'coat', 'rain', (9, 13), .2); rk.line([rk.row(.789)] * 2, [FR + s * 5.6, FR + s * 11.2], .0012, .0014, 20, 'rain', 'coat2')
cq = V_(0, 1, 2, 3, 4, 5, 6); A_ = V_(.078, .080, .085, .098, .118, .133, .130); YA = V_(1.236, 1.258, 1.268, 1.264, 1.243, 1.216, 1.210); open_ = 1 - np.exp(-(pf / .20) ** 2)
X = np.stack([np.c_[(r_ * (1 if q < 3 else 1) - (r_ - .086) * (1 - open_) * (q > 2)) * np.sin(pf) * 1.04, y_ + .016 * (1 - np.cos(pf)) / 2 * 1.6 - .010 * np.cos(pf) + (1.250 - y_) * (1 - open_) * (q > 2) * .8, -.030 + (r_ - (r_ - .086) * (1 - open_) * (q > 2)) * np.cos(pf)] for q, r_, y_ in zip(cq, A_, YA)]); X = np.stack([[np.interp(np.linspace(0, 6, 19), cq, X[:, j, k]) for k in range(3)] for j in range(NA)], 1).transpose(2, 1, 0); X = gaussian_filter1d(X, 1.0, axis=0, mode='nearest'); Skin2(X, np.stack([.10 * np.sin(pf), 0 * pf + 1.20, -.030 + .10 * np.cos(pf)], -1)[None], wn, 'coat2', 'rain')
# 저고리: 짧은 몸통, 둥근 배래, 엇갈린 깃과 동정, 고름
zk = torso(1.012, lambda y: np.interp(y, [1.01, 1.05, 1.18, 1.25], [.0005, .0005, -.0010, -.002]), 'jeogori', acc=.2); arms('jeogori', lambda x: (np.interp(x, [.104, .15, .25, .40, .47], [-.003, .000, .002, .003, .003]), .022 * np.sin(np.pi * np.clip((x - .17) / .34, 0, 1)) ** 1.2), .478, (.0085, .85, 'coat4'), wave=0.)
y_ = zk.row; I_ = [2.0, 5.0, y_(1.165), y_(1.110), y_(1.055)]
zk.line([y_(1.182), 4.2, 0], [FR + .6, FR - 5.0, FR - 12], .0090, .0036, 60, 'jeogori', 'coat3'); zk.line([0, 4.2, y_(1.182), y_(1.135), y_(1.100)], [FR + 12, FR + 5.0, FR - .4, FR - 2.6, FR - 3.8], .0090, .0044, 80, 'jeogori', 'coat3')
zk.line([y_(1.193), 3.2, 0], [FR + .6, FR - 4.4, FR - 10], .0034, .0050, 60, 'jeogori', 'coat4'); zk.line([0, 3.2, y_(1.193), y_(1.160)], [FR + 10, FR + 4.4, FR - .6, FR - 2.2], .0034, .0058, 60, 'jeogori', 'coat4')
ring(V_(1.222, 1.232, 1.246, 1.262, 1.268, 1.264), V_(.080, .076, .0725, .0715, .0700, .0665), np.full(6, -.031), V_(.006, .008, .012, .017, .018, .018), wn, 'coat4', 'jeogori'); patch(zk, lambda v, u: 1.170 + .052 * v, lambda u, v: FR + .2 + (u - .5) * 2 * (.4 + 4.0 * v), .0024, 'coat4', 'jeogori', (11, 11), .1); ring(V_(1.250, 1.262, 1.2715, 1.2735, 1.268), V_(.0745, .0735, .0720, .0700, .0665), np.full(5, -.031), V_(.013, .0165, .018, .018, .018), wn, 'coat4', 'jeogori')
# 치마: 가슴 아래에서 무릎까지 퍼지는 주름
ck = torso(.470, lambda y: np.interp(y, [.47, .60, .80, .95, 1.03], [.046, .032, .012, -.003, -.0065]), 'chima', 'chima', acc=1., wave=.0052, nw=18, top=len(el) + int(np.argmin(abs(ys[:40] - 1.045))), W=drape); band(ck, .985, 1.040, .0026, 'chima2', 'chima')
for ln, x1, d_ in ((.36, .046, 0.), (.29, .010, .004)):          # 고름 두 가닥과 고 하나
    Y = np.linspace(1.098, 1.098 - ln, 26); xq = np.interp(Y, [1.098 - ln, 1.05, 1.098], [x1, x1 * .7 + .008, .010]); zq = np.array([max(spot(zk, max(y, 1.013), FR + a_ / .012, .006)[0][2], spot(ck, min(y, 1.04), FR + a_ / .013, .008)[0][2] if y < 1.04 else 0) for y, a_ in zip(Y, xq)]); zq = gaussian_filter1d(np.maximum.accumulate(zq), 2, mode='nearest') + d_; cord(np.c_[xq, Y, zq], np.interp(np.arange(26), [0, 3, 25], [.006, .010, .015]), .0022, drape, 'coat3', 'jeogori')
z0 = spot(zk, 1.10, FR + 1, .008)[0][2]; cord(smooth([[.012, 1.100, z0], [-.020, 1.106, z0 + .004], [-.056, 1.104, z0 - .002], [-.066, 1.094, z0 - .002], [-.050, 1.086, z0 + .004], [-.015, 1.094, z0 + .004], [.012, 1.098, z0 + .002]], 34, 1.4), .0080, .0030, lambda T: near(T, vest, 24), 'coat3', 'jeogori', (0, 1., .0)); blob(zk, 1.099, FR + .8, (.0105, .0110, .0070), 'coat3', 'jeogori', .010)
# 멜빵: 바지 허리에서 가슴판까지 이어지는 앞치마와 어깨끈
pv = np.unique(np.concatenate(parts['pants'])); PA = np.concatenate(out['P'])[pv]; sp = np.r_[cloth['P'][vv], PA[PA[:, 1] > .72], cloth['P'][sl][abs(cloth['P'][sl][:, 0]) < .175]]; bl = np.r_[np.linspace(1.10, .775, 30)[1:]]; Zb = radii(sp, bl); wb = (np.r_[cloth['P'][vv], body['P'][vert(body, LEG)], cloth['P'][vert(cloth, SHORT)]], np.r_[cloth['W'][vv], body['W'][vert(body, LEG)], cloth['W'][vert(cloth, SHORT)]]); WB = lambda T: near(T, wb, 24); Xb = surf(Zb + np.interp(np.arange(len(Zb)), [0, 12, len(Zb) - 7, len(Zb) - 4, len(Zb) - 1], [.0045, .0050, .0040, -.001, -.012])[:, None], bl)
class Ghost: at = Skin.at          # 메시로 넣지 않고 자리만 재는 면
bk = Ghost(); bk.P = Xb; bk.N = normals(*(lambda T, F: (T, facing(T, F, axis_(Xb).reshape(-1, 3))))(*grid(Xb)[:2])).reshape(Xb.shape); bk.W = WB(Xb.reshape(-1, 3)).reshape(*Xb.shape[:2], -1); bk.part = 'bib'; bk.y = np.r_[Xb[:len(el), FR, 1], bl]; bk.row = lambda y: np.interp(-y, -bk.y, np.arange(len(bk.y)))
ap = abs(pf); ytop = .935 + .150 * (1 - sm((ap - .44) / .30)) + .075 * sm((ap - 2.05) / .75); G_ = np.linspace(0, 1, 34); Yg = .785 + (ytop[None] - .785) * G_[:, None]; ii = np.stack([bk.row(Yg[:, j]) for j in range(NA)], 1); jj = np.broadcast_to(np.arange(NA), ii.shape).astype(float); X = bk.at(Xb, ii.ravel(), jj.ravel()).reshape(34, NA, 3); wg = lambda T: near(T, wb, 24); X[-1] -= bk.at(bk.N, ii[-1], jj[-1]) * .004; bb = Skin2(X, axis_(X), wg, 'pants', 'bib')
line2 = lambda i, j, w, l, n, r_: Skin.line(bk, i, j, w, l, n, 'bib', r_); jv = np.linspace(1, NA - 2, 200)
line2(bk.row(np.interp(jv, np.arange(NA), ytop) - .006), jv, .0011, .0014, 260, 'bib2')          # 윗선 박음질
for s in (1, -1): line2([bk.row(1.076), len(el) - 6, 7, 1.5], [FR + s * 4.0, FR + s * 4.6, FR + s * 7.2, FR + s * 12], .0100, .0032, 60, 'pants'); line2([1.5, 7, len(el) - 2, bk.row(1.000)], [FR + s * 12, FR + s * 26, FR + s * 32, FR + s * 34.2], .0100, .0032, 70, 'pants'); blob(bk, 1.066, FR + s * 4.0, (.0095, .0095, .0042), 'bib2', 'bib', .0050)
patch(bk, lambda v, u: .968 + .066 * v, lambda u, v: FR + (u - .5) * 6.2, .0038, 'pants', 'bib', (11, 13), .14); [line2([bk.row(a_), bk.row(b_)], [FR + c_, FR + d_], .0009, .0052, 24, 'bib2') for a_, b_, c_, d_ in ((1.026, 1.026, -2.7, 2.7),)]
# 장화: 둥근 코, 넉넉한 목, 두꺼운 밑창
for s in (1, -1):
    mir = np.array([s, 1, 1]); sh = shoes['P'][vert(shoes, [i for i in np.unique(shoes['c']) if i not in SOCK])]; sh = sh[sh[:, 0] * s > 0] * mir; q2 = sh[sh[:, 1] < .045][:, [0, 2]]; c2 = (q2.min(0) + q2.max(0)) / 2; H2 = ConvexHull(q2).equations; a_ = np.linspace(0, 2 * np.pi, 65); D = np.c_[np.sin(a_), np.cos(a_)]; r2 = np.array([np.min([-(e_[:2] @ c2 + e_[2]) / (e_[:2] @ d_) for e_ in H2 if e_[:2] @ d_ > 1e-9]) for d_ in D]); r2[:-1] = gaussian_filter1d(r2[:-1], 1.8, mode='wrap'); r2[-1] = r2[0]
    pick_ = (shoes['P'][:, 0] * s > 0) & (shoes['P'][:, 1] < .03); wf = lambda T: near(T * [1, 0, 1] + [0, .01, 0], (shoes['P'][pick_], shoes['W'][pick_]), 12); X = np.stack([np.stack([c2[0] + (r2 + e_) * D[:, 0], np.full(65, y_), c2[1] + (r2 + e_) * D[:, 1]], -1) for y_, e_ in zip(V_(.0005, .0005, .004, .013, .021, .025, .024), V_(-.05, .005, .0095, .0100, .0095, .0060, -.004))]) * mir; Skin2(X, V_(c2[0] * s, .012, c2[1]), wf, 'rubber2', 'rubber')
    fr = np.linspace(1, .10, 18); G_ = np.stack([np.stack([c2[0] + (r2 + .004) * f * D[:, 0], np.zeros(65), c2[1] + (r2 + .004) * f * D[:, 1]], -1) for f in fr]); tt = 1 - fr; hh = .022 + .062 * np.sqrt(np.clip(1 - (1 - np.clip(tt / .62, 0, 1)) ** 2, 0, 1))[:, None] * np.ones(65); dd = np.linalg.norm(G_[:, :, None, [0, 2]] - sh[None, None, :, [0, 2]], axis=3); top_ = np.where(dd < .012, sh[None, None, :, 1], 0).max(2) + .006; hh = np.maximum(hh, np.where(G_[..., 2] > c2[1] - .01, np.minimum(top_, .100), 0)); hh[:, :-1] = gaussian_filter1d(hh[:, :-1], 2, axis=1, mode='wrap'); hh[:, -1] = hh[:, 0]; hh[1:] = gaussian_filter1d(hh, 1.4, axis=0, mode='nearest')[1:]; hh[0] = .012; hh = np.r_[hh[:1], hh[:1] * .4 + np.maximum(hh[1:2], .034) * .6, hh[1:]]; G_ = np.r_[G_[:1], G_[:1], G_[1:]]; G_[..., 1] = hh; Skin2(G_ * mir, V_(c2[0] * s, -.05, c2[1]), wf, 'rubber', 'rubber')
    side = lambda M, L: vert(M, [i for i in L if np.sign(M['P'][M['F'][M['c'] == i][0, 0], 0]) == s]); lv, kv = side(body, LEG), side(shoes, SOCK); LK = np.r_[body['P'][lv], shoes['P'][kv]] * mir; LW = np.r_[body['W'][lv], shoes['W'][kv]]; by = np.r_[.040, np.linspace(.060, .262, 24), .268, .269, .264, .240]; q_ = lambda y: LK[abs(LK[:, 1] - np.clip(y, .06, .30)) < .012][:, [0, 2]]; kc = gaussian_filter1d(np.array([(q_(y).min(0) + q_(y).max(0)) / 2 for y in by]), 1.5, axis=0, mode='nearest'); kr = np.array([[((q_(y) - kc[i]) @ [np.cos(h), np.sin(h)]).max() for h in th] for i, y in enumerate(by)]); kr = gaussian_filter1d(kr, 1.5, axis=0, mode='nearest') + np.interp(by, [.04, .062, .09, .15, .262], [-.012, .001, .007, .010, .010])[:, None]; kr[-3:] -= [[.002], [.006], [.008]]
    X = np.stack([kc[:, :1] + kr * np.cos(th), np.repeat(by[:, None], C, 1), kc[:, 1:] + kr * np.sin(th)], -1) * mir; bt = Skin2(X, np.stack([kc[:, 0] * s, by, kc[:, 1]], -1)[:, None], lambda T: near(T, (LK * mir, LW), 12), 'rubber', 'rubber'); bt.line([23.5, 23.5], [0, C - 1.01], .0050, .0016, 80, 'rubber', 'rubber2')
# >>> 게임 의상 세 벌: 별 마녀(star), 폐허 탐사대(relic), 달밤 여우 무녀(fox).  sky_*는 별이 흐르는 천, neon_*은 빛나는 줄
class Sheet: at = Skin.at          # 메시로 넣지 않는 온전한 몸통 겉면: 망토와 옷자락을 여기서 떠낸다
def shell2(lo, ex, acc=.6):
    k = Sheet(); lows = np.r_[Lall[Lall > lo + .004], lo]; Z = np.r_[RB[:len(el)], np.array([np.interp(-lows, -Lall, RB[len(el):, j]) for j in range(NA)]).T]; m = len(el); Z[m - 4:] = np.maximum.accumulate(Z[m - 4:], axis=0) * acc + Z[m - 4:] * (1 - acc); k.y = np.r_[mid[1] + Z[:m].mean(1) * np.sin(el), lows]; k.P = surf(Z + ex(k.y)[:, None], lows); k.row = lambda y: np.interp(-y, -k.y, np.arange(len(k.y))); return k
def sheet(k, Y, A, W, out, inn, part, ipart, wave=None, gap=.0035):          # Y, A: 줄·칸마다 높이와 각도(뒤가 0, 왼쪽이 +)
    j = ((A + np.pi) % (2 * np.pi)) / (2 * np.pi) * (NA - 1); j = (A / (2 * np.pi) * (NA - 1)) % (NA - 1); X = k.at(k.P, k.row(Y).ravel(), j.ravel()).reshape(*Y.shape, 3); X = gaussian_filter1d(X, 1.0, axis=0, mode='nearest'); D = X - axis_(X); D[..., 1] = 0; D /= np.linalg.norm(D, axis=2, keepdims=True); X = X + D * (wave if wave is not None else 0. * Y)[..., None]
    a_ = Skin2(X, axis_(X), W, out, part); Xi = X - D * gap; Xi[0] = X[0]; Xi[-1] = X[-1]; Xi[:, 0] = X[:, 0]; Xi[:, -1] = X[:, -1]; Skin2(Xi, 2 * Xi - axis_(Xi), W, inn, ipart); return a_
def star(k, y, j, r_, h, rect, part, out_=.003, turn=0., n=5, thin=.44):          # 도톰한 별
    p, n_, w = spot(k, y, j, out_); a1 = np.cross([0, 1., 0], n_); a1 /= np.linalg.norm(a1); a2 = np.cross(n_, a1); t_ = np.arange(2 * n + 1) * np.pi / n + turn; q = np.where(np.arange(2 * n + 1) % 2 == 0, r_, r_ * thin); O = p + (np.sin(t_) * q)[:, None] * a1 + (np.cos(t_) * q)[:, None] * a2; X = np.stack([O - n_ * .004, O, p + (O - p) * .5 + n_ * h * .62, np.repeat((p + n_ * h)[None], len(O), 0)]); T, F, U = grid(X); add(T, facing(T, F, p - n_ * .003), U, np.repeat(w[None], len(T), 0), rect, None, part)
rim = lambda k, w=.0042, lift=.0022, rect='coat3', part='star', n=90, top=False: [k.line([a_, b_], [c_, d_], w, lift, n, part, rect) for a_, b_, c_, d_ in ((0, k.P.shape[0] - 1.2, .4, .4), (0, k.P.shape[0] - 1.2, k.P.shape[1] - 1.4, k.P.shape[1] - 1.4), (k.P.shape[0] - 1.2, k.P.shape[0] - 1.2, .4, k.P.shape[1] - 1.4))]
[NECK(n_) for n_ in ('star', 'relic')]; ring(V_(1.232, 1.244, 1.252, 1.260, 1.272, 1.281, 1.279), V_(.104, .088, .068, .0545, .0535, .054, .0505), np.full(7, -.031), V_(0, .002, .005, .009, .012, .013, .013), wn, 'coat', 'fox'); around = [0., NA - 1.01]
# 별 마녀: 앞이 아치로 열린 겉치마, 그 아래 별이 흐르는 속치마, 한쪽만 긴 망토, 별 깃
sx = lambda y: np.interp(y, [.55, .70, .85, .96, 1.05, 1.18, 1.25], [.052, .036, .014, -.002, -.001, -.001, -.001])
def star_hem(X): a_ = np.arctan2(X[..., 0], X[..., 2] - mid[2]); t_ = np.clip((.93 - X[..., 1]) / .35, 0, 1); X = X.copy(); X[..., 1] += t_ * (.175 * np.exp(-(a_ / .62) ** 2) + .026 * (1 - abs(np.cos(a_ * 3.5)))); return X
sd = torso(.580, sx, 'star', wave=.0042, nw=9, W=drape, hem=star_hem, acc=.6); su = torso(.508, lambda y: sx(np.maximum(y, .56)) - .0085 + .10 * np.maximum(.56 - y, 0), 'sky_star', 'sky', wave=.0036, nw=18, W=drape, top=len(el) + 6, acc=.6)
sd.line([len(sd.y) - 1.4] * 2, around, .0052, .0026, 260, 'star', 'coat3'); sd.line([len(sd.y) - 3.0] * 2, around, .0013, .0018, 260, 'star', 'coat3'); band(sd, .944, .984, .0036, 'coat3', 'star'); band(sd, .950, .978, .0050, 'coat2', 'star')
for s in (1, -1): sd.line([3, sd.row(1.10), sd.row(.99)], [FR + s * 8.6, FR + s * 5.2, FR + s * 3.0], .0032, .0026, 60, 'star', 'coat3')
patch(sd, lambda v, u: .988 + .215 * v, lambda u, v: FR + (u - .5) * 2 * (2.7 + 5.0 * v ** 1.3), .0016, 'coat4', 'star', (19, 13), .1); [star(sd, y, FR, .0088, .0036, 'coat3', 'star', .003) for y in (1.115, 1.070, 1.025)]; star(sd, .964, FR, .0250, .0090, 'coat3', 'star', .006)
sa = arms('star', lambda x: (np.interp(x, [.104, .135, .175, .225, .27, .36, .43, .505], [-.001, .012, .019, .012, .002, .001, .008, .034]), .010 * sm((x - .40) / .1)), .505, wave=.0010, inner='coat4')
for k_ in sa: k_.line([57.6] * 2, [0, C - 1.01], .0036, .0020, 70, 'star', 'coat3'); k_.line([26.5] * 2, [0, C - 1.01], .0044, .0030, 60, 'star', 'coat3')
cq = np.linspace(0, 1, 15); cx = .5 + .5 * np.cos(pf * 6)          # 별 모양으로 갈라진 깃
X = np.stack([np.c_[(.078 + (.064 + .026 * cx) * q_) * np.sin(pf) * 1.05, 1.262 - .050 * q_ ** 1.5 - .012 * cx * q_ ** 2 - .008 * np.cos(pf) + .012 * np.sin(np.pi * min(1, q_ * 1.6)), -.030 + (.076 + (.052 + .024 * cx) * q_) * np.cos(pf)] for q_ in cq]); sc = Skin2(X, V_(0, 1.10, -.03), wn, 'coat2', 'star'); Skin2(X - [0, .0032, 0], V_(0, 1.60, -.03), wn, 'coat4', 'star'); sc.line([12.8] * 2, around, .0026, .0020, 260, 'star', 'coat3')
star(sd, 1.212, FR, .0215, .0085, 'coat3', 'star', .016); [cord(smooth([[s * .004, 1.206, .098], [s * .022, 1.175, .108], [s * .030, 1.128, .112]], 18, 1.2), np.linspace(.006, .012, 18), .0022, lambda T: near(T, vest, 24), 'coat3', 'star') for s in (1, -1)]
cv = np.linspace(0, 1, 34)[:, None]; cu = np.linspace(-1, 1, 57)[None]; low_ = .800 - .430 * sm((cu + .75) / 1.5) + .030 * np.cos(cu * 9.5); Yc = 1.222 - (1.222 - low_) * cv; half = np.interp(Yc, [.35, .60, .90, 1.08, 1.222], [1.62, 1.42, 1.22, 1.30, 1.75]); cs_ = shell2(.36, lambda y: np.interp(y, [.36, .60, .80, .95, 1.10, 1.25], [.120, .082, .040, .016, .009, .008]))
c0_ = base; cape = sheet(cs_, Yc, half * cu, drape, 'coat2', 'sky', 'star', 'sky_star', wave=.010 * sm((.98 - Yc) / .3) * np.cos(cu * 15)); rim(cape); CAPE = (c0_, base)
# 폐허 탐사대: 왼쪽만 무릎까지 오는 방수 코트, 가로지르는 띠, 주머니, 뒤에 멘 두루마리 천막
def relic_hem(X): a_ = np.arctan2(X[..., 0], X[..., 2] - mid[2]); k_ = .40 + .60 * sm((np.sin(a_ - .12) + .95) / 1.75); X = X.copy(); X[..., 1] = np.where(X[..., 1] < .93, .93 - (.93 - X[..., 1]) * k_, X[..., 1]); return X
rc = torso(.500, lambda y: np.interp(y, [.50, .70, .86, .95, 1.05, 1.18, 1.25], [.030, .018, .006, .001, .003, .001, -.001]), 'relic', wave=.0020, nw=7, W=drape, hem=relic_hem); hood('relic', .98, inner='coat3')
rs_ = arms('relic', lambda x: (np.interp(x, [.104, .15, .25, .40, .50], [-.001, .003, .007, .008, .004]), .003 * sm((x - .2) / .2)), .500, (.0050, .95, 'coat2'), wave=.0022); zq = [FR - 1.5, FR - 2.4, FR - 5.2, FR - 6.2]; zi = [4, rc.row(1.10), rc.row(.90), len(rc.y) - 1.2]
rc.line(zi, zq, .0088, .0026, 100, 'relic', 'coat2'); rc.line(zi, zq, .0013, .0040, 100, 'neon_relic'); rc.line([len(rc.y) - 1.4] * 2, around, .0052, .0022, 220, 'relic', 'coat2')
for k_, s in zip(rs_, (1, -1)):
    k_.line([21.5] * 2, [0, C - 1.01], .0150, .0034, 70, 'relic', 'coat2'); k_.line([21.5] * 2, [0, C - 1.01], .0018, .0050, 70, 'neon_relic')
    rc.line([2, rc.row(1.12), rc.row(1.03)], [FR + s * 9.5, FR + s * 9.0, FR + s * 9.6], .0016, .0018, 40, 'relic', 'coat2')
band(rc, .918, .950, .0062, 'gem', 'relic'); patch(rc, lambda v, u: .912 + .044 * v, lambda u, v: FR + (u - .5) * 4.0, .0120, 'coat4', 'relic', (9, 9), .25); patch(rc, lambda v, u: .922 + .024 * v, lambda u, v: FR + (u - .5) * 2.2, .0140, 'gem', 'relic', (7, 7), .25)
rc.line([1.5, 8, rc.row(1.10), rc.row(.945)], [FR + 11.5, FR + 7.0, FR - .5, FR - 11.5], .0125, .0056, 90, 'relic', 'gem'); rc.line([rc.row(.945), rc.row(1.06), rc.row(1.15)], [FR - 11.5, FR - 26, 0], .0125, .0056, 70, 'relic', 'gem'); rc.line([rc.row(1.15), 9, 1.5], [NA - 1.01, FR + 26, FR + 11.5], .0125, .0056, 70, 'relic', 'gem'); blob(rc, 1.090, FR - 1.2, (.0165, .0125, .0060), 'coat4', 'relic', .006, .75)
for j_, w_, y_a, y_b, h_ in ((FR + 9.2, 5.0, .862, .936, .030), (FR + 15.6, 4.4, .870, .934, .026), (FR - 10.5, 4.6, .866, .936, .028)):
    patch(rc, lambda v, u: y_a + (y_b - y_a) * v, lambda u, v: j_ + (u - .5) * w_, h_, 'gem', 'relic', (11, 11), .22); patch(rc, lambda v, u: y_b - .026 + .030 * v, lambda u, v: j_ + (u - .5) * (w_ + .4), h_ + .004, 'gem2', 'relic', (9, 11), .22); q_ = spot(rc, y_b - .018, j_, h_ + .003); blob(rc, y_b - .018, j_, (.0042, .0042, .0030), 'coat4', 'relic', h_ + .004)
r0_ = base; rb = shell2(.60, lambda y: 0 * y + .002); z_ = rb.at(rb.P, np.array([rb.row(.915)]), np.array([0.]))[0][2] - .038; wr = lambda T: near(T * [0, 1, 0] + [0, 0, z_ + .04], wsrc, 24); xr = np.linspace(-.128, .128, 24); er = .031 * np.sqrt(np.clip(1 - (abs(xr) / .1285) ** 14, .05, 1)); cord(np.c_[xr, 0 * xr + .912, 0 * xr + z_], er, er, wr, 'coat3', 'relic', (0, 1., 0)); [cord(np.c_[np.linspace(x_ - .009, x_ + .009, 8), np.full(8, .912), np.full(8, z_)], .0335, .0335, wr, 'gem', 'relic', (0, 1., 0)) for x_ in (-.070, .070)]; ROLL = (r0_, base)
# 달밤 여우 무녀: 흰 저고리, 주름치마, 뒤로 흐르는 겉자락, 넓은 소매, 큰 매듭과 방울
fz = torso(.995, lambda y: np.interp(y, [.99, 1.05, 1.18, 1.25], [-.001, .000, -.0010, -.002]), 'fox', acc=.2); fa = arms('fox', lambda x: (np.interp(x, [.104, .15, .22, .30, .40, .492], [-.002, .001, .003, .008, .020, .040]), .075 * sm((x - .24) / .25)), .492, wave=.0012, inner='coat2', droop=1.15); fr_ = fz.row
fz.line([fr_(1.182), 4.2, 0], [FR + .6, FR - 5.0, FR - 12], .0090, .0036, 60, 'fox', 'coat3'); fz.line([0, 4.2, fr_(1.182), fr_(1.10), fr_(1.03)], [FR + 12, FR + 5.0, FR - .4, FR - 4.6, FR - 7.6], .0090, .0044, 80, 'fox', 'coat3'); fz.line([fr_(1.193), 3.2, 0], [FR + .6, FR - 4.4, FR - 10], .0030, .0052, 60, 'fox', 'coat4'); fz.line([0, 3.2, fr_(1.193), fr_(1.13)], [FR + 10, FR + 4.4, FR - .6, FR - 3.2], .0030, .0060, 60, 'fox', 'coat4'); patch(fz, lambda v, u: 1.170 + .052 * v, lambda u, v: FR + .2 + (u - .5) * 2 * (.4 + 4.0 * v), .0024, 'coat', 'fox', (11, 11), .1)
for k_ in fa: k_.line([57.4] * 2, [0, C - 1.01], .0044, .0022, 80, 'fox', 'coat3'); k_.line([54.2] * 2, [0, C - 1.01], .0016, .0022, 80, 'fox', 'coat4'); k_.line([20.5] * 2, [0, C - 1.01], .0040, .0034, 60, 'fox', 'coat4'); k_.line([22.8] * 2, [0, C - 1.01], .0040, .0034, 60, 'fox', 'coat4')
fk = torso(.475, lambda y: np.interp(y, [.475, .65, .82, .95, 1.03], [.050, .034, .012, -.002, -.0055]), 'fox', 'chima', acc=1., wave=.0060, nw=14, top=len(el) + int(np.argmin(abs(ys[:40] - 1.030))), W=drape); fk.line([len(fk.y) - 2.6] * 2, around, .0030, .0022, 260, 'fox', 'coat'); band(fk, .945, 1.028, .0050, 'chima2', 'fox'); band(fk, .978, .994, .0082, 'coat4', 'fox')
Yf = 1.000 - (1.000 - (.530 - .050 * abs(cu) ** 2 + .016 * np.cos(cu * 12))) * cv; fs = shell2(.44, lambda y: np.interp(y, [.44, .65, .82, .95, 1.05], [.086, .056, .026, .008, .004]), 1.); t0_ = base; tail = sheet(fs, Yf, np.interp(Yf, [.50, .75, 1.0], [2.15, 2.25, 2.55]) * cu, drape, 'coat', 'coat2', 'fox', 'fox', wave=.007 * sm((.93 - Yf) / .3) * np.cos(cu * 21)); rim(tail, .0040, .0022, 'coat3', 'fox'); TAIL = (t0_, base); BOW = []
wb2 = lambda T: near(T * [.4, 0, 0] + [0, 1.0, -.10], wsrc, 24); zb = fs.at(fs.P, np.array([fs.row(.99)]), np.array([0.]))[0][2] - .012          # 등 뒤의 큰 매듭
for s in (1, -1): cord(smooth([[0, 1.000, zb - .010], [s * .060, 1.040, zb - .022], [s * .135, 1.066, zb - .010], [s * .162, 1.022, zb + .006], [s * .120, .978, zb - .002], [s * .050, .982, zb - .010], [0, .998, zb - .012]], 40, 1.4), .024, .0050, wb2, 'coat3', 'fox', (0, 0, 1.)); bp_ = smooth([[s * .008, .990, zb - .014], [s * .040, .900, zb - .034], [s * .062, .790, zb - .056], [s * .078, .690, zb - .070]], 30, 1.4); b0_ = base; cord(bp_, np.linspace(.012, .026, 30), .0030, drape, 'coat3', 'fox'); BOW.append((b0_, base, bp_, s))
cord(np.c_[0 * cq, np.linspace(.965, 1.035, 15), 0 * cq + zb - .016], .020, .012, wb2, 'chima2', 'fox'); z1 = spot(fk, .986, FR, .012)[0][2]
SOLID = []
for s in (1, -1): bp_ = smooth([[0, .986, z1], [s * .022, .930, z1 + .010], [s * .030, .860, z1 + .026]], 20, 1.2); b0_ = base; cord(bp_, .0032, .0032, drape, 'coat4', 'fox'); SOLID.append((b0_, base, bp_))
BELL = [(0, .986, z1 + .006, .0125), (.030, .852, z1 + .030, .0115), (-.030, .852, z1 + .030, .0115)]
for x_, y_b, z_b, r_ in BELL: A_, B_ = np.meshgrid(np.linspace(0, np.pi, 13), np.linspace(0, 2 * np.pi, 21), indexing='ij'); X = V_(x_, y_b, z_b) + r_ * np.stack([np.sin(A_) * np.cos(B_), np.cos(A_), np.sin(A_) * np.sin(B_)], -1); T, F, U = grid(X); add(T, facing(T, F, V_(x_, y_b, z_b)), U, drape(np.repeat([[x_, y_b, z_b]], len(T), 0)), 'gem', None, 'fox'); SOLID.append((base - len(T), base, np.array([[x_, y_b, z_b]])))
# 앉은 모양.  긴 옷은 두 다리를 통째로 감싸고(LP, LW), 망토와 등 뒤의 끈은 허리에서 늘어져 바닥에 깔린다(HG).  outfits.js의 settle이 허벅지가 들린 만큼 섞는다
lows = np.linspace(.94, .44, 51); lz = np.r_[cloth['P'][vert(cloth, SHORT)], body['P'][vert(body, LEG)], cloth['P'][vv]]; lz = lz[(lz[:, 1] > .42) & (lz[:, 1] < .97)]; HU = np.zeros((51, NA)); dv = np.c_[np.sin(pf), np.cos(pf)]
for i, y in enumerate(lows): q_ = lz[abs(lz[:, 1] - y) < .013][:, [0, 2]] - [0, mid[2]]; e_ = ConvexHull(q_).equations; k_ = dv @ e_[:, :2].T; HU[i] = np.where(k_ > 1e-9, -e_[:, 2] / np.maximum(k_, 1e-9), 9).min(1)
HU[:, :-1] = gaussian_filter1d(HU[:, :-1], 1.6, axis=1, mode='wrap'); HU[:, -1] = HU[:, 0]; HU = gaussian_filter1d(HU, 2, axis=0, mode='nearest'); allP, allW = np.concatenate(out['P']), np.concatenate(out['W']); inr = lambda v, *L: np.any([(v >= a) & (v < b) for a, b in L], axis=0); LI, LP, LW = [], [], []; at_ = lambda A, i, j: Skin.at(None, A[..., None], i, j)[:, 0]
for nm_ in ('pants', 'cargo'):          # 바지를 입으면 얼마나 더 두꺼운지 (outfits.js의 THICK에 적는 값)
    q0 = allP[np.unique(np.concatenate(parts[nm_]))]; ex_ = []
    for i, y in enumerate(lows): q_ = q0[abs(q0[:, 1] - y) < .013][:, [0, 2]] - [0, mid[2]]; ex_.append(((q_ @ dv.T).max(0) - ((lz[abs(lz[:, 1] - y) < .013][:, [0, 2]] - [0, mid[2]]) @ dv.T).max(0)).max() if len(q_) else 0)
    print('thick', nm_, np.round(ex_[::5], 4))
SKIP = [CAPE, ROLL] + [b[:2] for b in BOW]
for part_, k in (('duffle', dk), ('rain', rk), ('chima', ck), ('jeogori', ck), ('star', sd), ('sky_star', su), ('relic', rc), ('neon_relic', rc), ('fox', fk)):
    v_ = np.unique(np.concatenate(parts[part_])); v_ = v_[(allP[v_, 1] < .935) & (abs(allP[v_, 0]) < .40) & ~inr(v_, *SKIP)]; T0 = allP[v_]; T = T0.copy()
    for b0, b1, c_ in SOLID: q_ = inr(v_, (b0, b1)); T[q_] = c_[cKDTree(c_).query(T0[q_])[1]] if q_.any() else T[q_]          # 끈과 방울은 찌그러지지 않게 가운데 점을 따라 통째로 옮긴다
    y = T[:, 1]; d = T - mid; r_ = np.hypot(d[:, 0], d[:, 2]); a_ = np.arctan2(d[:, 0], d[:, 2]); j = (a_ + np.pi) / (2 * np.pi) * (NA - 1)
    G_ = np.hypot(k.P[..., 0], k.P[..., 2] - mid[2]); J0 = np.clip(np.round(j).astype(int), 0, NA - 1); ro = np.zeros(len(T))
    for q_ in np.unique(J0): c_ = J0 == q_; y_ = np.minimum.accumulate(k.P[:, q_, 1]); ro[c_] = np.interp(-y[c_], -y_, np.arange(len(y_)))
    off = r_ - at_(G_, ro, j); w_ = inr(v_, TAIL); off = np.where(w_ & (off > .006), .006 + (off - .006) * .30, off); f = sm((.935 - y) / .10); m_ = .0085 - .0040 * np.exp(-(a_ / .75) ** 2) * sm((.86 - y) / .06) + .026 * np.exp(-((abs(a_) - 1.95) / .50) ** 2) * sm((.84 - y) / .18) + .010 * sm((.66 - y) / .16) + .0055 * (part_ == 'star') * np.exp(-(a_ / 1.1) ** 2)
    y0_ = y; y = y - (.046 * sm((.80 - y) / .14) * np.exp(-(a_ / .95) ** 2) if part_ in ('duffle', 'rain') else 0)          # 짧은 외투는 앞자락을 조금 당겨서 손끝이 밑단 아래로 비치지 않게 한다
    rt = np.interp(-y, -lows, np.arange(51)); rn = r_ * (1 - f) + (at_(HU, rt, j) + m_ + off) * f; q = rn / np.maximum(r_, 1e-6); P2 = np.c_[mid[0] + d[:, 0] * q, y, mid[2] + d[:, 2] * q]
    u = sm((P2[:, 0] + .055) / .11)[:, None]; lo_ = np.zeros((len(T), len(g['nodes']))); lo_[:, node['UpperLeg_L']] = u[:, 0]; lo_[:, node['UpperLeg_R']] = 1 - u[:, 0]; fl = sm((.80 - y) / .11)[:, None]; B_ = near(np.c_[P2[:, 0], np.maximum(y, .60), P2[:, 2]], wb, 24) * (1 - fl) + lo_ * fl; gm = sm((.935 - y) / .07)[:, None]; P2 = P2 + T0 - T
    for b0, b1 in TUCK: q_ = inr(v_, (b0, b1)); P2[q_] = P2[q_].mean(0) * [1, 1, 0] if q_.any() else P2[q_]          # 접힌 자리에 끼는 단추는 숨긴다
    LW_ = allW[v_] * (1 - gm) + B_ * gm
    for b0, b1 in TUCK: q_ = inr(v_, (b0, b1)); LW_[q_] = LW_[q_].mean(0) if q_.any() else LW_[q_]
    LI.append(v_); LP.append(P2); LW.append(LW_)
LI, LP, LW = np.concatenate(LI), np.concatenate(LP), np.concatenate(LW)
YW = .915; HC, HI, HV = [], [], []          # 늘어지는 줄: 허리 자리와 바깥 방향; 점마다 (줄, 허리부터의 길이, 옆, 겉쪽)
def hang(rng, G_, outw):          # G_[줄, 칸]: 위에서 아래로 가는 가운데 선들
    from scipy.interpolate import interp1d
    fi, fj = np.linspace(0, G_.shape[0] - 1, G_.shape[0] * 4), np.linspace(0, G_.shape[1] - 1, max(1, (G_.shape[1] - 1) * 4 + 1)); X = interp1d(np.arange(G_.shape[0]), G_, axis=0)(fi); X = interp1d(np.arange(G_.shape[1]), X, axis=1)(fj) if G_.shape[1] > 1 else X; S_ = np.r_[np.zeros((1, X.shape[1])), np.cumsum(np.linalg.norm(np.diff(X, axis=0), axis=2), 0)]; c0 = len(HC)
    for c in range(X.shape[1]): i0 = np.interp(-YW, -np.minimum.accumulate(X[:, c, 1]), np.arange(len(X))); an = np.array([np.interp(i0, np.arange(len(X)), X[:, c, k_]) for k_ in range(3)]); S_[:, c] -= np.interp(i0, np.arange(len(X)), S_[:, c]); HC.append([*an, outw(an)])
    v_ = np.arange(*rng); T = allP[v_]; v_ = v_[T[:, 1] < 1.02]; T = allP[v_]; I_ = cKDTree(X.reshape(-1, 3)).query(T)[1]; a_, c = np.unravel_index(I_, X.shape[:2]); o = T - X[a_, c]; t_ = np.gradient(X, axis=0)[a_, c]; t_ /= np.linalg.norm(t_, axis=1, keepdims=True); w_ = np.array(HC)[c0 + c, 3]; e_ = np.c_[np.sin(w_), 0 * w_, np.cos(w_)]; n_ = e_ - t_ * (e_ * t_).sum(1)[:, None]; n_ /= np.linalg.norm(n_, axis=1, keepdims=True); l_ = np.cross([0, 1., 0], e_); HI.append(v_); HV.append(np.c_[c0 + c, S_[a_, c] + (o * t_).sum(1), (o * l_).sum(1), (o * n_).sum(1)])
hang(CAPE, cape.P, lambda p: (lambda a: np.pi + np.clip((a - np.pi + np.pi) % (2 * np.pi) - np.pi, -1.25, 1.25))(np.arctan2(p[0], p[2] - mid[2])))
for b0, b1, bp_, s in BOW: hang((b0, b1), bp_[:, None], lambda p, s=s: np.pi - s * .22)
HC, HI, HV = np.array(HC), np.concatenate(HI), np.concatenate(HV)
# <<<
P, N, U, W, F = [np.concatenate(out[k]) for k in 'PNUWF']; J = list(cloth['J']); pos = {n: i for i, n in enumerate(J)}
top = np.argsort(-W, 1)[:, :4]; w4 = np.take_along_axis(W, top, 1); w4 /= w4.sum(1, keepdims=True); j4 = np.vectorize(lambda n: pos.get(n, 0))(top); assert all(n in pos for n in np.unique(top[w4 > 0])); tan = np.cross(N, [0, 1, 0.01]); tan /= np.linalg.norm(tan, axis=1, keepdims=True) + 1e-9
ltop = np.argsort(-LW, 1)[:, :4]; lw4 = np.take_along_axis(LW, ltop, 1); lw4 /= lw4.sum(1, keepdims=True); lj4 = np.vectorize(lambda n: pos.get(n, 0))(ltop); assert all(n in pos for n in np.unique(ltop[lw4 > 0]))
e = lambda x, t: base64.b64encode(np.ascontiguousarray(x).astype(t).tobytes()).decode(); keep = lambda M, f: e(M['F'][f], '<u4'); isin = lambda M, L: np.isin(M['c'], L); far = abs(body['P'][body['F']][:, :, 0]).min(1) > .515
json.dump(dict(position=e(P, '<f4'), normal=e(N, '<f4'), uv=e(U, '<f4'), tangent=e(np.c_[tan, np.ones(len(P))], '<f4'), skinIndex=e(j4, '<u2'), skinWeight=e(w4, '<f4'),
    lapI=e(LI, '<u4'), lapP=e(LP, '<f4'), lapJ=e(lj4, '<u2') if len(J) > 255 else e(lj4, 'u1'), lapW=e(np.round(lw4 * 255), 'u1'), hangC=e(HC, '<f4'), hangI=e(HI, '<u4'), hangV=e(HV, '<f4'), extra={k: e(np.concatenate(v), '<u4') for k, v in parts.items()},
    Cloth=dict(shirt=keep(cloth, isin(cloth, SLEEVE)), tie=keep(cloth, isin(cloth, TIE)), collar=keep(cloth, isin(cloth, COLLAR)), skirt=keep(cloth, isin(cloth, SKIRT)), vest=keep(cloth, isin(cloth, VEST + RIB)), base=keep(cloth, ~isin(cloth, SLEEVE + TIE + COLLAR + SKIRT + VEST + RIB))),
    ClothShoes=dict(sock=keep(shoes, isin(shoes, SOCK)), base=keep(shoes, ~isin(shoes, SOCK))),
    Body=dict(leg=keep(body, isin(body, LEG)), arm=keep(body, isin(body, ARM) & ~far), base=keep(body, ~isin(body, LEG + ARM) | isin(body, ARM) & far))), open('viewer/wear.json', 'w'))

# ---------------------------------------------------------------- 텍스처: 부위 번호와 (명암, 무늬 색이 섞이는 정도).  색은 viewer/outfits.js가 칠한다
im = cv2.imread('viewer/tex/T_Cloth_BaseColor.jpg')[:, :, ::-1].astype(np.float32) / 255; H = im.shape[0]; lum = im @ np.array([.3, .59, .11], np.float32); ident = np.zeros((H, H), np.uint8); shade = np.ones((H, H), np.float32); mix = np.zeros((H, H), np.float32)
def mask(M, L, d=9): k = np.zeros((H, H), np.uint8); [cv2.fillConvexPoly(k, t, 1) for t in np.round(M['U'][M['F'][np.isin(M['c'], L)]] * H).astype(np.int32)]; return cv2.dilate(k, np.ones((d, d), np.uint8)).astype(bool)
yy, xx = np.mgrid[:H, :H]
def put(n, k, s, t=0.): ident[k] = n; shade[k] = np.broadcast_to(s, (H, H))[k]; mix[k] = np.broadcast_to(t, (H, H))[k]
put(1, mask(cloth, VEST + RIB), np.clip(lum / .62, .55, 1.04), np.clip((lum - .78) / .1, 0, 1)); put(3, mask(cloth, SKIRT), 1., np.clip((lum - .07) / .42, 0, 1)); hem = np.isin(cloth['c'], SKIRT) & (cloth['P'][cloth['F']][:, :, 1].max(1) < .603); k = np.zeros((H, H), np.uint8); [cv2.fillConvexPoly(k, t, 1) for t in np.round(cloth['U'][cloth['F'][hem]] * H).astype(np.int32)]; ident[k.astype(bool)] = 12; put(11, mask(cloth, COLLAR), np.clip(lum / .60, .6, 1.1)); put(4, mask(shoes, [i for i in np.unique(shoes['c']) if i not in SOCK]), .42 + 2.6 * lum); put(9, mask(shoes, SOCK), .8 + .2 * lum)
used = mask(cloth, list(np.unique(cloth['c'])), 3) | mask(shoes, list(np.unique(shoes['c'])), 3); shirt = mask(cloth, SLEEVE, 3)
def rect(n):
    r = R[n]; p = .012; x0, y0, x1, y1 = [int(v * H) for v in (r[0] - p, r[1] - p, r[2] + p, r[3] + p)]; q = np.zeros((H, H), bool); q[y0:y1, x0:x1] = True; hit = (q & (used & ~shirt if n == 'sleeve' else used)).sum(); print(n, 'overlap', hit); return q, (xx / H - r[0]) / (r[2] - r[0]), (yy / H - r[1]) / (r[3] - r[1])
k, u, v = rect('sleeve'); put(2, k, np.where((v > .938) & (np.sin(u * 2 * np.pi * 34) < -.1), .82, .97 + .03 * np.sin(u * 2 * np.pi * 40)), (abs(v - .76) < .012) | (abs(v - .82) < .012))
k, u, v = rect('scarf'); put(7, k, 1 - .07 * (np.sin(u * 2 * np.pi * 14) < -.35), (v * 6 % 1) > .5); k, u, v = rect('boot'); put(5, k, np.where(v > .90, 1.25, 1 - .12 * (abs(v - .88) < .012))); k, u, v = rect('tights'); put(6, k, 1.); k, u, v = rect('robe'); put(8, k, 1.); k, u, v = rect('lining'); put(10, k, 1.); k, u, v = rect('trim'); put(13, k, 1.); k, u, v = rect('pants'); put(14, k, 1., abs(v - .045) < .010)
for n, (k, (x, y)) in enumerate(TILE.items()): q = np.zeros((H, H), bool); q[int(y * H):int((y + .022) * H), int(x * H):int((x + .0315) * H)] = True; print(k, 'overlap', (q & used).sum()); put(15 + n, q, 1.)
cv2.imwrite('viewer/tex/T_Wear_Id.png', ident, [cv2.IMWRITE_PNG_COMPRESSION, 9]); cv2.imwrite('viewer/tex/T_Wear_Map.jpg', np.dstack([np.zeros((H, H)), mix * 255, np.clip(shade / 1.6, 0, 1) * 255]).round().astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 92]); print('verts', len(P), 'tris', len(F))
