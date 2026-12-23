"""model -> textures.  python bake.py [scale] [atlas ...]   writes ../textures/T_<Atlas>_{BaseColor,Normal,ORM}.png; with geo also build/model<style>.pkl
HAIR=P python bake.py 1 hair hairgeo   only the ponytail: its textures, and build/modelP.pkl made of build/modelA.pkl with the other hair (so both have the same clothes and need no textures of their own)
ORM: r = occlusion, g = roughness, b = viewer mask (skin: always in shade, hair: highlight ring); materials use metallicFactor 0, so b has no effect in a plain PBR renderer"""
import paths
import skel as sk
import sys, os, pickle, time, numpy as np, cv2
import model as md, atlas as at, paint as pt, face as fc, style as st, ear
from lib.core import *
OUT = paths.ROOT + 'textures/'; BLD = paths.ROOT + 'build/'
NAME = dict(cloth='Cloth', skin='Body', face='Face', hair='Hair' + st.SUF, eye='Eye')
def scale(k):
    for a in at.SIZE: at.SIZE[a] = int(at.SIZE[a] * k)
    for a in at.PAD: at.PAD[a] = max(3, int(round(at.PAD[a] * k)))
def geometry(k=1.):
    scale(k); L = md.build(); at.layout(L); return L
def save(a, C, N, O, M=None):
    os.makedirs(OUT, exist_ok=True); w = lambda n, x: cv2.imwrite(OUT + f'T_{NAME[a]}_{n}.png', (np.clip(x, 0, 1)[:, :, ::-1] * 255 + .5).astype(np.uint8), [cv2.IMWRITE_PNG_COMPRESSION, 5]); w('BaseColor', C); w('Normal', N * .5 + .5); w('ORM', O)
    if M is not None: w('Mask', M)
def paint_atlas(L, a, info=True):
    t0 = time.time()
    if a == 'hair':
        C, H, RG, M = st.hr.image(at.SIZE['hair']); W = C.shape[0]; N = pt.normal_map(H, np.full_like(H, 27. * W / 2048), np.ones_like(H, bool), W); save('hair', C, N, np.stack([M[..., 0], RG, M[..., 1]], -1)); print('hair', round(time.time() - t0, 1), 's'); return
    R = at.rasterise(L, a); W = R['W']; t = pt.Tex(len(R['y'])); t1 = time.time(); ao = np.ones(len(R['y'])); ext = np.zeros((len(R['y']),))
    if a in ('cloth', 'skin', 'face'): ao = at.ao_image(L, R, step=3 if W >= 2048 else 2, n=64, res=1100, who=md.darkens)
    if a == 'face': q = R['pos'] - sk.HEAD_OFF; ao = ao + (1 - ao) * np.exp(-(q[:, 0] / 2.2) ** 4 - ((q[:, 2] - fc.MZ - .02) / .95) ** 4) * (R['piece'] == list(R['names']).index('head'))        # closed lips: a drawn line only
    if a == 'face': ao[np.hypot(R['uv'][:, 0] - fc.MOUTH_PATCH[0], R['uv'][:, 1] - fc.MOUTH_PATCH[1]) < .55] = 1.
    if a == 'cloth': m, x = at.ao_rest(L, R, 'sleeve', md.darkens, step=3 if W >= 2048 else 2, n=64, res=1100); ao[m] = x
    if a == 'cloth': m = (R['piece'] == list(R['names']).index('sleeve')) & (R['uv'][:, 1] > 16.5); ao[m] = .50 + .50 * ao[m]          # inside of a white sleeve: in shade, not black
    if a == 'cloth': m = R['piece'] == list(R['names']).index('collar'); ao[m] = .45 + .55 * ao[m]          # keep the collar stand under the chin from going black
    if a == 'cloth': m = R['piece'] == list(R['names']).index('boxers'); ao[m] = .55 + .45 * ao[m]          # plain white cloth, hardly any shade in the folds
    if a == 'skin': m = np.isin(R['piece'], [i for i, n in enumerate(R['names']) if n in ('arm', 'bust')]); ao[m] = .60 + .40 * ao[m]          # the armpit of the modelled pose must not stay as a dark patch on a raised arm
    t2 = time.time()
    for i, nm in enumerate(R['names']):
        m = R['piece'] == i
        if not m.any(): continue
        r = {k: (v[m] if isinstance(v, np.ndarray) and len(v) == len(m) else v) for k, v in R.items()}; r['uv'] = r['uv'].astype(float); r['fit'] = r['pos'].astype(float); r['pos'] = r['pat'].astype(float);          # painters work on the pattern as it was drawn, before fitting; 'fit': the finished shape
        s = pt.Tex(m.sum()); fn = pt.CLOTH.get(nm) or pt.EYE.get(nm) or dict(head=pt.face, ear=pt.ear).get(nm) or (lambda t_, R_, n_=nm: pt.skin(t_, R_, n_)); fn(s, r)
        for k in ('c', 'h', 'r', 'ao', 'sp', 'm'): getattr(t, k)[m] = getattr(s, k)
    if a == 'face':          # the ear brings its own, drawn occlusion; where it grows out of the cheek nothing darkens either side
        m = R['piece'] == list(R['names']).index('ear'); ao[m] = t.ao[m]; m = (R['piece'] == list(R['names']).index('head')) & (R['pos'][:, 1] - sk.HEAD_OFF[1] > 5.) ; q = ear.to_ear((R['pos'][m] - sk.HEAD_OFF) * np.where(R['pos'][m, :1] < 0, (-1, 1, 1), (1, 1, 1))); ao[m] += (1 - ao[m]) * (1 - smooth01(q[:, 0], .25, .75)) * smooth01(q[:, 1], -2.7, -2.2) * (1 - smooth01(q[:, 1], 2.4, 3.2)) * smooth01(q[:, 0], -2.2, -1.2)
    # contact shading in the colour: cool for cloth, warm for skin
    k = np.clip((1 - ao) * 1.0, 0, 1) ** 1.15; tint = dict(cloth=pt.hexc('#5d6078'), skin=pt.hexc('#c9786c'), face=pt.hexc('#c9786c')).get(a)
    if tint is not None: t.c = t.c * (1 - (1 - tint) * (k * (.62 if a == 'cloth' else .34))[:, None])
    full = lambda x, d=0.: (lambda I: (I.__setitem__((R['y'], R['x']), x), I)[1])(np.full((W, W) + x.shape[1:], d, np.float32)); mask = np.zeros((W, W), bool); mask[R['y'], R['x']] = True; N = pt.normal_map(full(t.h), full(R['px']), mask, W); C = at.fill(full(t.c), mask); N = np.where(mask[..., None], N, [0, 0, 1.]); O = at.fill(full(np.c_[ao, t.r, t.m]), mask)
    save(a, C, N, O); S = at.fill(full(t.sp), mask); cv2.imwrite(OUT + f'T_{NAME[a]}_Spec.png', (np.clip(S, 0, 1) * 255).astype(np.uint8)); print(a, W, 'raster', round(t1 - t0, 1), 'ao', round(t2 - t1, 1), 'paint', round(time.time() - t2, 1), 's', flush=True)
if __name__ == '__main__':
    ar = sys.argv[1:]; k = float(ar[0]) if ar else 1.; which = ar[1:] or ['cloth', 'skin', 'face', 'hair', 'eye']; assert len(st.HAIR) == 1, 'one hairstyle at a time'
    if 'hairgeo' in which:
        scale(k); L = [p for p in pickle.load(open(BLD + 'modelA.pkl', 'rb')) if p.atlas != 'hair'] + [md.hair_piece()]; at.layout(L[-1:]); pickle.dump(L, open(BLD + f'model{st.SUF}.pkl', 'wb')); which.remove('hairgeo'); assert set(which) <= {'hair'}, 'hairgeo goes with hair only'
    else: L = geometry(k)
    if 'geo' in which: pickle.dump(L, open(BLD + f'model{st.SUF}.pkl', 'wb')); which.remove('geo')
    for a in which: paint_atlas(L, a)
