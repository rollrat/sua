"""Stand-ins for lower.bones() / hair_a.bones(), their colliders and weights, used by rig.py until the garments bring their own.  Positions of the chains of the previous model."""
import numpy as np
from types import SimpleNamespace as NS
from lib.core import *
import skel as sk
SIDE_Z, BACK_Z, BANG_Z = (6., -2.8, -12., -20.6, -28.5), (6., -3.3, -13., -22.6, -32.), (14.5, 11.6, 8.9)
BACK_PHI = dict(L2=114., L1=147., C=180., R1=-147., R2=-114.); BANG_PHI = dict(L=33., C=0., R=-33.)
SKIRT_N, SKIRT_Z = 16, (83.2, 74.6, 65.8, 56.8)
def _chain(base, parent, P, sp):
    out = []
    for i in range(len(P) - 1): n = f'{base}_{i + 1}'; out.append(dict(name=n, parent=parent, head=P[i], tail=P[i + 1], spring=dict(sp, stiffness=sp['stiffness'] * (1 - .12 * i)))); parent = n
    return out
def hair_bones():
    """rows of points on simple curves: 8 cm beside the face, 10 .. 13 cm behind the ears"""
    out = []; S = dict(stiffness=1.1, drag=.42, gravity=.35, radius=.022, groups=['Upper', 'FrontRest']); B = dict(stiffness=1.0, drag=.42, gravity=.35, radius=.018, groups=['Upper', 'BackGuard']); G = dict(stiffness=3.2, drag=.45, gravity=.05, radius=.008, groups=['Head'])
    for s, m in (('L', 1.), ('R', -1.)): out += _chain('HairSide_' + s, 'Head', [sk.h2w(np.array([m * (8.6 + .02 * (6 - z)), -1.5 - .03 * (6 - z), z])) for z in SIDE_Z], S)
    for n, ph in BACK_PHI.items(): a = np.radians(ph); out += _chain('HairBack_' + n, 'Head', [sk.h2w(np.array([9.6 * np.sin(a), 6.5 - 9.6 * np.cos(a) * 1. - 1.5, z])) for z in BACK_Z], B)
    for n, ph in BANG_PHI.items(): a = np.radians(ph); out += _chain('Bangs_' + n, 'Head', [sk.h2w(np.array([9.8 * np.sin(a), 3.2 - (12.8 - .08 * (z - 9) ** 2) * np.cos(a), z])) for z in BANG_Z], G)
    return out
def hair_colliders():
    A = lambda *v: np.array(v, float); h = sk.HEAD_OFF[2]; C = [('Head', 'Head', A(0, 3.2 - 0, h + 9.7), None, 8.2), ('Upper', 'Neck', A(0, 2.1, 125.8), A(0, 1.2, h - .8), 2.9), ('Upper', 'UpperChest', A(-6.6, 2.0, 118.4), A(6.6, 2.0, 118.4), 5.0)]
    for b, z, w, r in (('UpperChest', 113.5, 5.4, 5.6), ('Chest', 105., 4.8, 5.6), ('Spine', 96.5, 5., 5.6)): C += [('Upper', b, A(-w, 1.1, z), A(w, 1.1, z), r)]
    for s, m in (('L', 1), ('R', -1)): q = np.array([m, 1, 1.]); S, E, W = sk.SH * q, sk.EL * q, sk.WR * q; C += [('Upper', 'UpperArm_' + s, S + (E - S) * .06, S + (E - S) * .62, 4.6), ('Upper', 'LowerArm_' + s, E, W, 2.6), ('BackGuard', 'UpperChest', A(0, -1.5, 117.2), A(16. * m, -2.5, 119.0), 7.5)]
    for s, m in (('L', 1), ('R', -1)): C += [('FrontRest', 'UpperChest', A(8.4 * m, -2., 118.), A(8.6 * m, -2., 111.), 4.5), ('FrontRest', 'Chest', A(8.6 * m, -2., 111.), A(8.7 * m, -2., 103.), 4.5)]
    return C
def _env(z, th):
    a, f, b = [np.interp(-z, [-86.4, -80.2, -73.4, -65.9, -56.7], v) for v in ([10.6, 13.0, 14.2, 15.95, 17.6], [-8.0, -9.3, -10.2, -11.4, -12.4], [10.0, 11.6, 12.5, 13.5, 14.3])]; c = np.cos(th); return np.array([a * np.sin(th), 1.6 - np.where(c > 0, (1.6 - f) * c, (b - 1.6) * c), z])
def skirt_bones():
    out = []; hip = np.array([7.4, .6, 85.3]); SP = dict(stiffness=1.6, drag=.50, gravity=.25, radius=.021, groups=['Legs'])
    for k in range(SKIRT_N):
        th = 2 * np.pi * k / SKIRT_N; th = th - 2 * np.pi if th > np.pi else th; c, s = np.cos(th), np.sin(th); w = .60 + .38 * max(c, 0) - .40 * max(-c, 0); n = f'SkirtSwing_{k:02d}'; P = [_env(z, th) for z in SKIRT_Z]; pr = 'Hips'
        if abs(s) < 1e-6:          # in the middle both legs have a say
            for e, src in (('a', 'UpperLeg_L'), ('b', 'UpperLeg_R')): m = n + e if e == 'a' else n; out.append(dict(name=m, parent=pr, head=hip * (0, 1, 1), tail=P[0], con=dict(type='rotation', source=src, weight=w / 2))); pr = m
        else: out.append(dict(name=n, parent=pr, head=hip * (np.sign(s), 1, 1), tail=P[0], con=dict(type='rotation', source='UpperLeg_' + 'LR'[int(s < 0)], weight=w)))
        out += _chain(f'Skirt_{k:02d}', n, P, SP)
    return out
def skirt_colliders():
    C = [('Hips', 'Hips', np.array([-4.6, 1.5, 86.]), np.array([4.6, 1.5, 86.]), 7.0)]
    for s, m in (('L', 1), ('R', -1)): q = np.array([m, 1, 1.]); H, K, F = sk.HIP * q, sk.KNEE * q, sk.ANK * q; C += [('Legs', 'UpperLeg_' + s, H + (-.6 * m, -1.0, 0), K + (0, -1.5, 0), 6.0), ('Legs', 'LowerLeg_' + s, K, F, 4.6)]
    return C
hair_a = NS(bones=hair_bones, colliders=hair_colliders, weights=None); lower = NS(bones=skirt_bones, colliders=skirt_colliders)
# ------------------------------------------------------------------ weights of the pieces of the previous model
def piece(p):
    import rig, body as bd; n = p.name; r = rig.Names(); P = p.V
    if n in ('skirt', 'skirt_in'):
        w = rig.Wt(r, len(P)); par, H = rig.bones_along(P[:, 2], SKIRT_Z); w.add('Hips', par); th = np.arctan2(P[:, 0], -(P[:, 1] - 1.6)) / (2 * np.pi) * SKIRT_N; f = np.floor(th); t = th - f; t = t * t * (3 - 2 * t); k = f.astype(int) % SKIRT_N; i0 = np.arange(len(P))
        for i in range(H.shape[1]):
            idx = np.array([r.i(f'Skirt_{a:02d}_{i + 1}') for a in range(SKIRT_N)])
            for kk, ww in ((k, 1 - t), ((k + 1) % SKIRT_N, t)): np.add.at(w.W, (i0, idx[kk]), ww * H[:, i])
        return w.W
    if n == 'hair':
        w = rig.Wt(r, len(P)); q = P - sk.HEAD_OFF; ph = np.degrees(np.arctan2(q[:, 0], -(q[:, 1] - 5.0))); a = np.abs(ph); z = q[:, 2]; fr = (z > 7.5) & (a < 47) & (q[:, 1] < 0); sd = ~fr & (a < 95) & (z < 6); bk = ~fr & ~sd
        par, H = rig.bones_along(z, BANG_Z); w.add('Head', fr * par); C = rig.hats(ph, [-33., 0., 33.]); [w.add(f'Bangs_{s}_{i + 1}', fr * c * H[:, i]) for i in range(H.shape[1]) for c, s in zip(C.T, 'RCL')]
        par, H = rig.bones_along(z, SIDE_Z); w.add('Head', sd * par); [w.add(f'HairSide_{s}_{i + 1}', sd * H[:, i] * g) for i in range(H.shape[1]) for s, g in (('L', ph > 0), ('R', ph <= 0))]
        par, H = rig.bones_along(z, BACK_Z); w.add('Head', bk * par); C = rig.hats(np.where(ph < 0, ph + 360, ph), [114., 147., 180., 213., 246.]); [w.add(f'HairBack_{s}_{i + 1}', bk * c * H[:, i]) for i in range(H.shape[1]) for c, s in zip(C.T, ('L2', 'L1', 'C', 'R1', 'R2'))]
        return w.W
    return None
