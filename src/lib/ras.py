"""Small, fast software renderer used for look-dev contact sheets (numba)."""
import numpy as np, math, os
os.environ.setdefault('NUMBA_NUM_THREADS', '4')
from numba import njit, prange
from PIL import Image
from lib.core import vnormals, normalize

@njit(cache=True, fastmath=True, parallel=True)
def _raster(P, T, W, H, zb, tb, bb, cull):
    # P: screen x,y, 1/z ; tiled by horizontal bands for threading
    nb = 8; bh = (H + nb - 1) // nb
    for band in prange(nb):
        y0b, y1b = band * bh, min(H, (band + 1) * bh)
        for t in range(T.shape[0]):
            a, b, c = T[t, 0], T[t, 1], T[t, 2]
            za, zb_, zc = P[a, 2], P[b, 2], P[c, 2]
            if za <= 0 or zb_ <= 0 or zc <= 0: continue
            ax, ay, bx, by, cx, cy = P[a, 0], P[a, 1], P[b, 0], P[b, 1], P[c, 0], P[c, 1]
            ar = (bx - ax) * (cy - ay) - (by - ay) * (cx - ax)
            if ar == 0: continue
            if cull == 1 and ar > 0: continue
            if cull == 2 and ar < 0: continue
            mny = max(y0b, int(math.floor(min(ay, by, cy)))); mxy = min(y1b - 1, int(math.ceil(max(ay, by, cy))))
            if mny > mxy: continue
            mnx = max(0, int(math.floor(min(ax, bx, cx)))); mxx = min(W - 1, int(math.ceil(max(ax, bx, cx)))); ia = 1. / ar
            for y in range(mny, mxy + 1):
                py = y + .5
                for x in range(mnx, mxx + 1):
                    px = x + .5
                    w0 = ((bx - px) * (cy - py) - (by - py) * (cx - px)) * ia
                    if w0 < 0: continue
                    w1 = ((cx - px) * (ay - py) - (cy - py) * (ax - px)) * ia
                    if w1 < 0: continue
                    w2 = 1. - w0 - w1
                    if w2 < 0: continue
                    iz = w0 * za + w1 * zb_ + w2 * zc
                    if iz > zb[y, x]:
                        zb[y, x] = iz; tb[y, x] = t; bb[y, x, 0] = w0 * za / iz; bb[y, x, 1] = w1 * zb_ / iz; bb[y, x, 2] = w2 * zc / iz

def look(az, el, ct, size, lens=110.):
    dist = size * lens / 36.; a, e = math.radians(az), math.radians(el); ct = np.asarray(ct, float)
    fw = -np.array([math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)]); eye = ct - fw * dist
    r = normalize(np.cross(fw, [0, 0, 1.])); u = np.cross(r, fw); return eye, r, u, fw, dist

class Prep:
    """parts -> merged corner arrays"""
    def __init__(s, parts):
        s.parts = []
        for p in parts:
            V = np.asarray(p['V'], float); T, C = [], []; k = 0
            for f in p['F']:
                m = len(f)
                for q in range(1, m - 1): T.append((f[0], f[q], f[q + 1])); C.append((k, k + q, k + q + 1))
                k += m
            T = np.array(T, np.int64).reshape(-1, 3); C = np.array(C, np.int64).reshape(-1, 3)
            N = np.asarray(p['N'], float) if p.get('N') is not None else vnormals(V, None, T)
            if p.get('flatshade'): V = V[T].reshape(-1, 3); T = np.arange(len(V)).reshape(-1, 3); N = vnormals(V, None, T)
            NC_ = N[C] if len(N) == k and len(N) != len(V) else N[T]
            uv = np.concatenate([np.asarray(u, float) for u in p['uv']])[C] if p.get('uv') is not None else None
            vc = np.asarray(p['vcol'], float)[T] if p.get('vcol') is not None else None
            tex = p.get('tex'); tex = np.asarray(Image.open(tex).convert('RGBA'), np.float32) / 255. if isinstance(tex, str) else tex
            s.parts.append(dict(p, V=V, T=T, NC=NC_, UVC=uv, VC=vc, TEX=tex))

def _tex(t, uv):
    h, w = t.shape[:2]; x = (uv[:, 0] % 1.) * w - .5; y = ((1 - uv[:, 1]) % 1.) * h - .5
    x0 = np.floor(x).astype(int); y0 = np.floor(y).astype(int); fx = (x - x0)[:, None]; fy = (y - y0)[:, None]
    g = lambda yy, xx: t[yy % h, xx % w]
    return (g(y0, x0) * (1 - fx) + g(y0, x0 + 1) * fx) * (1 - fy) + (g(y0 + 1, x0) * (1 - fx) + g(y0 + 1, x0 + 1) * fx) * fy

def view(pr, az, el, ct, size, w, h, mode='clay', ss=2, lens=110., light=(-.55, -.8, .75), shadow=True, bg=(.66, .66, .67), outline=0.):
    W, H = w * ss, h * ss; eye, r, u, fw, dist = look(az, el, ct, size, lens); f = H * lens / 36.
    zb = np.zeros((H, W), np.float64); img = np.ones((H, W, 3)) * np.asarray(bg); L = normalize(np.asarray(light, float))
    if mode == 'clay': L = normalize(r * -.55 + u * .72 - fw * .72)       # camera-relative key light keeps every angle comparable
    def proj(V):
        q = V - eye; z = q @ fw; iz = 1. / np.maximum(z, 1e-3); return np.c_[W / 2 + f * (q @ r) * iz, H / 2 - f * (q @ u) * iz, iz]
    sm = None
    if shadow:
        S = 1400; ctr = np.asarray(ct, float); lr = normalize(np.cross(-L, [0, 0, 1.])); lu = np.cross(lr, -L); ext = size * 1.0
        sm = np.zeros((S, S))
        def lproj(V): q = V - ctr; return np.c_[S / 2 + (q @ lr) / ext * S / 2, S / 2 - (q @ lu) / ext * S / 2, 1000. + (q @ L)]
        for p in pr.parts:
            if p.get('noshadow') or p.get('alpha'): continue
            _raster(lproj(p['V']), p['T'], S, S, sm, np.zeros((S, S), np.int64), np.zeros((S, S, 3)), 0)
    def shade(p, y, x, tb, bb):
        t = tb[y, x]; b = bb[y, x][:, :, None]; T = p['T'][t]; pos = (p['V'][T] * b).sum(1); n = normalize((p['NC'][t] * b).sum(1)); vd = normalize(eye - pos)
        gn = np.cross(p['V'][T[:, 1]] - p['V'][T[:, 0]], p['V'][T[:, 2]] - p['V'][T[:, 0]]); back = (gn * vd).sum(1) < 0
        if not p.get('single'): n = np.where(back[:, None], -n, n)
        col = np.broadcast_to(np.asarray(p.get('color', (.62, .6, .58)), float), (len(t), 3)).copy(); al = np.ones(len(t))
        if p['UVC'] is not None and p['TEX'] is not None and (mode != 'clay' or p.get('keepcolor')):
            c4 = _tex(p['TEX'], (p['UVC'][t] * b).sum(1)); col = c4[:, :3].astype(float); al = c4[:, 3] if p.get('alpha') else al
        if p['VC'] is not None and (mode != 'clay' or p.get('keepcolor')): col = col * (p['VC'][t] * b).sum(1)[:, :3]
        if mode == 'clay' and not p.get('keepcolor'): col[:] = (.70, .68, .66)
        sh = np.ones(len(t))
        if sm is not None and not p.get('noreceive'):
            q = lproj(pos + n * .10); S = sm.shape[0]; acc = np.zeros(len(t))
            for dx, dy in ((-1.2, -.4), (.4, -1.2), (1.2, .4), (-.4, 1.2)):
                xi = np.clip(q[:, 0] + dx, 0, S - 1).astype(int); yi = np.clip(q[:, 1] + dy, 0, S - 1).astype(int); acc += (sm[yi, xi] <= q[:, 2] + .12)
            sh = acc / 4
        nl = (n * L).sum(1); fres = 1 - np.clip((n * vd).sum(1), 0, 1)
        if mode == 'flat': return col, al, pos
        if mode == 'normal': return n * .5 + .5, al, pos
        if mode == 'clay':
            hf = normalize(L + vd); sp = np.clip((n * hf).sum(1), 0, 1) ** 28 * .10
            k = np.clip(nl, 0, 1) * (.35 + .65 * sh); fill = .5 + .5 * n[:, 2]; o = col * (.30 + .16 * fill)[:, None] + col * (.70 * k)[:, None] + sp[:, None] * sh[:, None] + (.10 * fres ** 3)[:, None]
            return np.clip(o, 0, 1), al, pos
        # toon
        soft = p.get('soft', .06); th = p.get('th', .08); lit = np.clip((nl - th) / soft * .5 + .5, 0, 1); lit = lit * lit * (3 - 2 * lit) * sh
        sc = np.asarray(p.get('shade', (.80, .74, .80)), float); o = col * (sc + (1 - sc) * lit[:, None])
        rim = np.clip((fres - .62) / .2, 0, 1) * .10 * (.4 + .6 * lit); o = o + rim[:, None] * (.4 + .6 * col)
        if p.get('spec'): hf = normalize(L + vd); o += (p['spec'] * np.clip((n * hf).sum(1), 0, 1) ** p.get('gloss', 40))[:, None]
        return np.clip(o, 0, 1), al, pos
    order = [p for p in pr.parts if not p.get('alpha')] + [p for p in pr.parts if p.get('alpha')]
    idb = np.zeros((H, W), int)
    for k, p in enumerate(order):
        z2 = zb.copy(); tb = -np.ones((H, W), np.int64); bb = np.zeros((H, W, 3)); P = proj(p['V'])
        if p.get('zoff'): P = P.copy(); P[:, 2] *= 1 + p['zoff'] / dist
        _raster(P, p['T'], W, H, z2, tb, bb, 1 if p.get('single') else 0); y, x = np.nonzero(tb >= 0)
        if len(y):
            c, a, _ = shade(p, y, x, tb, bb); img[y, x] = img[y, x] * (1 - a[:, None]) + c * a[:, None]
            if not p.get('alpha'): zb = z2; idb[y, x] = k + 1
            else: m = a > .5; zb[y[m], x[m]] = z2[y[m], x[m]]
        if outline and not p.get('nooutline') and not p.get('alpha'):
            Vn = np.zeros_like(p['V']); np.add.at(Vn, p['T'].ravel(), p['NC'].reshape(-1, 3)); Vo = p['V'] + normalize(Vn) * outline * p.get('ow', 1.)
            z3 = zb.copy(); tb = -np.ones((H, W), np.int64); _raster(proj(Vo), p['T'], W, H, z3, tb, bb, 2); y, x = np.nonzero(tb >= 0); img[y, x] = np.asarray(p.get('oc', (.10, .08, .09))); zb[y, x] = z3[y, x]
    if mode == 'clay':       # cheap cavity from the depth buffer
        import cv2
        d = np.where(zb > 0, 1 / np.maximum(zb, 1e-9), dist * 1.4)
        for sg, amt in ((3 * ss, .22), (10 * ss, .12)):
            bl = cv2.GaussianBlur(d, (0, 0), sg); q = np.clip((d - bl) / (size * .012 * sg / ss / 3), 0, 1); q[zb <= 0] = 0; img *= (1 - amt * q)[:, :, None]
    img = img.reshape(h, ss, w, ss, 3).mean((1, 3)); return (np.clip(img, 0, 1) * 255 + .5).astype(np.uint8)

def wire(img, V, F, az, el, ct, size, lens=110., color=(20, 60, 160), pr=None):
    import cv2
    h, w = img.shape[:2]; eye, r, u, fw, dist = look(az, el, ct, size, lens); f = h * lens / 36.; q = V - eye; z = q @ fw; p = np.c_[w / 2 + f * (q @ r) / z, h / 2 - f * (q @ u) / z]
    T = np.array([(a[0], a[i], a[i + 1]) for a in F for i in range(1, len(a) - 1)]); zb = np.zeros((h, w)); _raster(np.c_[p, 1 / z], T, w, h, zb, np.zeros((h, w), np.int64), np.zeros((h, w, 3)), 0)
    S = 8; E = set((min(a, b), max(a, b)) for fc in F for a, b in zip(fc, tuple(fc[1:]) + (fc[0],))); img = img.copy()
    for a, b in E:
        m = (p[a] + p[b]) / 2; xi, yi = int(m[0]), int(m[1])
        if 0 <= xi < w and 0 <= yi < h and 1 / ((z[a] + z[b]) / 2) >= zb[yi, xi] * (1 - .12 / dist * 3):
            cv2.line(img, tuple(int(v * S) for v in p[a]), tuple(int(v * S) for v in p[b]), color, 1, cv2.LINE_AA, 3)
    return img

def sheet(parts, views, out, cols=None, w=420, h=500, **kw):
    pr = Prep(parts); ims = []
    ct, size = kw.pop('center', (0, 0, 0)), kw.pop('size', 30.); wr = kw.pop('wireparts', None)
    for v in views:
        a, e = v[0], v[1]; c = v[2] if len(v) > 2 and v[2] is not None else ct; s = v[3] if len(v) > 3 and v[3] else size; k = dict(kw, **(v[4] if len(v) > 4 else {}))
        im = view(pr, a, e, c, s, w, h, **k)
        if wr:
            for q in wr: im = wire(im, q['V'], q['F'], a, e, c, s, k.get('lens', 110.))
        ims.append(im)
    cols = cols or len(ims); rows = (len(ims) + cols - 1) // cols; S = np.full((h * rows, w * cols, 3), 255, np.uint8)
    for i, im in enumerate(ims): S[(i // cols) * h:(i // cols + 1) * h, (i % cols) * w:(i % cols + 1) * w] = im
    Image.fromarray(S).save(out)
