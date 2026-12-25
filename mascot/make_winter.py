"""겨울 사복을 만든다: viewer/winter.json(추가 메시와 가릴 면)과 viewer/tex/T_Winter_BaseColor.jpg.   python make_winter.py"""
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
TIE = [i for i in np.unique(cloth['c']) if size(cloth, i) in (240, 224, 96, 1080)]; SOCK = [i for i in np.unique(shoes['c']) if size(shoes, i) == 2048]; LEG = comps(body, lambda p: p[:, 1].max() < .8); ARM = comps(body, lambda p: abs(p[:, 0]).max() > .5)
ok = lambda L, n: len(L) == n or (_ for _ in ()).throw(SystemExit(f'{L} != {n}')); [ok(*x) for x in [(VEST, 1), (SKIRT, 1), (SLEEVE, 2), (RIB, 3), (TIE, 4), (SOCK, 2), (LEG, 2), (ARM, 2)]]

# ---------------------------------------------------------------- 새 메시
R = {'sleeve': (.49, .615, .71, .715), 'scarf': (.645, .82, .845, .97), 'boot': (.03, .335, .31, .415), 'tights': (.08, .445, .26, .47)}          # 텍스처에서 겨울옷이 안 쓰는 자리
out = dict(P=[], N=[], U=[], W=[], F=[]); base = 0
def add(P, F, U, W, rect, N=None):
    global base
    if N is None:
        N = np.zeros_like(P); fn = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]); [np.add.at(N, F[:, k], fn) for k in range(3)]
        q = np.unique(np.round(P, 6), axis=0, return_inverse=True)[1].ravel(); S = np.zeros((q.max() + 1, 3)); np.add.at(S, q, N); N = S[q]; N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-12
    r = R[rect]; U = np.c_[r[0] + U[:, 0] * (r[2] - r[0]), r[1] + U[:, 1] * (r[3] - r[1])]
    for k, v in zip('PNUWF', (P, N, U, W, F + base)): out[k].append(v)
    base += len(P)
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
    f = body['F'][np.isin(body['c'], LEG) & (np.sign(body['P'][body['F'][:, 0], 0]) == s)]; f = f[body['P'][f][:, :, 1].min(1) > .19]; i, F = np.unique(f, return_inverse=True); p = body['P'][i]; add(p + body['N'][i] * .001, F.reshape(-1, 3), np.c_[np.full(len(i), .5), np.clip((p[:, 1] - .14) / .54, 0, 1)], body['W'][i], 'tights', body['N'][i])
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
P, N, U, W, F = [np.concatenate(out[k]) for k in 'PNUWF']; J = list(cloth['J']); pos = {n: i for i, n in enumerate(J)}
top = np.argsort(-W, 1)[:, :4]; w4 = np.take_along_axis(W, top, 1); w4 /= w4.sum(1, keepdims=True); j4 = np.vectorize(lambda n: pos.get(n, 0))(top); assert all(n in pos for n in np.unique(top[w4 > 0])); tan = np.cross(N, [0, 1, 0.01]); tan /= np.linalg.norm(tan, axis=1, keepdims=True) + 1e-9
for s in (0, 1): pass
e = lambda x, t: base64.b64encode(np.ascontiguousarray(x).astype(t).tobytes()).decode(); keep = lambda M, f: e(M['F'][f], '<u4'); hand = abs(body['P'][body['F']][:, :, 0]).min(1) > .515
json.dump(dict(position=e(P, '<f4'), normal=e(N, '<f4'), uv=e(U, '<f4'), tangent=e(np.c_[tan, np.ones(len(P))], '<f4'), skinIndex=e(j4, '<u2'), skinWeight=e(w4, '<f4'), index=e(F, '<u4'), Cloth=keep(cloth, ~np.isin(cloth['c'], SLEEVE + TIE)), ClothShoes=keep(shoes, ~np.isin(shoes['c'], SOCK)), Body=keep(body, ~np.isin(body['c'], LEG + ARM) | hand)), open('viewer/winter.json', 'w'))

# ---------------------------------------------------------------- 텍스처
im = cv2.imread('viewer/tex/T_Cloth_BaseColor.jpg')[:, :, ::-1].astype(np.float32) / 255; H = im.shape[0]; lum = im @ np.array([.3, .59, .11], np.float32); new = im.copy(); rng = np.random.default_rng(3)
def mask(M, L): k = np.zeros((H, H), np.uint8); [cv2.fillConvexPoly(k, t, 1) for t in np.round(M['U'][M['F'][np.isin(M['c'], L)]] * H).astype(np.int32)]; return cv2.dilate(k, np.ones((9, 9), np.uint8)).astype(bool)
yy, xx = np.mgrid[:H, :H]; RED, CREAM, BROWN = np.array([.74, .13, .15]), np.array([.95, .90, .80]), np.array([.46, .29, .19])
def put(k, c): new[k] = np.clip(c, 0, 1)[k]
k = mask(cloth, VEST + RIB); put(k, RED * np.clip(lum / .62, .55, 1.04)[..., None])
k = mask(cloth, SKIRT); t = np.clip((lum - .07) / .42, 0, 1)[..., None]; put(k, np.array([.17, .165, .19]) * (1 - t) + np.array([.86, .82, .76]) * t)
k = mask(shoes, [i for i in np.unique(shoes['c']) if i not in SOCK]); put(k, BROWN * (.42 + 2.6 * lum[..., None]))
def rect(n): r = R[n]; p = .012; x0, y0, x1, y1 = [int(v * H) for v in (r[0] - p, r[1] - p, r[2] + p, r[3] + p)]; q = np.zeros((H, H), bool); q[y0:y1, x0:x1] = True; return q, (xx / H - r[0]) / (r[2] - r[0]), (yy / H - r[1]) / (r[3] - r[1])
k, u, v = rect('sleeve'); c = RED * (.97 + .03 * np.sin(u * 2 * np.pi * 40))[..., None]; band = (abs(v - .76) < .012) | (abs(v - .82) < .012); c = np.where(((v > .938) & (np.sin(u * 2 * np.pi * 34) < -.1))[..., None], c * .82, c); put(k, np.where(band[..., None], CREAM, c))
k, u, v = rect('scarf'); put(k, CREAM * (1 - .07 * (np.sin(u * 2 * np.pi * 14) < -.35))[..., None])
k, u, v = rect('boot'); put(k, BROWN * np.where(v > .90, 1.25, 1 - .12 * (abs(v - .88) < .012))[..., None])
k, u, v = rect('tights'); put(k, np.array([.175, .165, .20]) * np.ones((H, H, 1)))
cv2.imwrite('viewer/tex/T_Winter_BaseColor.jpg', (new[:, :, ::-1] * 255).round().astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 92]); print('verts', len(P), 'tris', len(F))
