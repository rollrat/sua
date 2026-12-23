"""Joints of the new base body (A-pose, upper arms 38 deg from vertical, legs as when standing straight). World axes: +X = character's left, -Y = front, +Z = up, floor z = 0, soles z = 1.3, cm."""
import numpy as np
HEAD_OFF = np.array([0., -7.2, 131.8])                     # head-local (x, -d, z) -> world.  The ears stand over the shoulders, the nose is level with the chest
def h2w(V): return np.asarray(V, float) + HEAD_OFF
A_UP = np.radians(38.)                                       # upper arm angle from vertical in the rest pose
_nz = lambda v: v / np.linalg.norm(v)
_a = np.array([np.sin(A_UP), 0.03, -np.cos(A_UP)]); _a = _nz(_a)
SH = np.array([11.5, 2.6, 121.9]); EL = SH + _a * 22.4
_f = _nz(np.array([np.sin(A_UP + .015), -.150, -np.cos(A_UP + .015)])); WR = EL + _f * 20.4
HIP, KNEE, ANK = np.array([7.4, .6, 85.3]), np.array([5.4, 2.5, 48.2]), np.array([4.7, 4.7, 9.0]); BALL, TOE = np.array([5.35, -4.6, 2.6]), np.array([5.75, -9.6, 2.2])          # the leg sweeps back to the ankle: the weight stands over the middle of the foot
SPINE = dict(Hips=(0, .2, 88.0), Spine=(0, -.5, 94.5), Chest=(0, -1.0, 103.8), UpperChest=(0, .2, 113.2), Neck=(0, 3.9, 124.9), Head=(0, 3.1, 131.2), Top=(0, 2.4, 152.2))
CLAV = np.array([1.9, 1.0, 123.2])          # inner end of the shoulder bone
PALM = np.array([-np.cos(A_UP + .02), .10, -np.sin(A_UP + .02)]); PALM -= _f * (PALM @ _f); PALM = _nz(PALM)              # palm normal (towards thigh / floor)
THUMB = np.cross(PALM, _f); THUMB *= np.sign(-THUMB[1])      # thumb side = forward
def fingers():
    """finger joints of a relaxed hand: index straightest, little finger curled most, thumb resting beside the index."""
    out = {}
    base = {2: (6.45, 2.05, .12), 3: (6.70, .50, .26), 4: (6.35, -.98, .14), 5: (5.75, -2.28, -.16)}   # along, thumbward, dorsal
    seg = {2: (3.60, 2.15, 1.90), 3: (4.00, 2.45, 2.0), 4: (3.70, 2.30, 1.95), 5: (2.95, 1.75, 1.70)}
    spr = {2: 3.6, 3: .6, 4: -2.6, 5: -6.8}; flx = {2: (9, 13, 8), 3: (13, 18, 11), 4: (17, 22, 13), 5: (19, 24, 14)}
    for f in base:
        a, t, d = base[f]; p = WR + _f * a + THUMB * t - PALM * d; J = [p]; ang = 0.; s = np.radians(spr[f]); dirx = _f * np.cos(s) + THUMB * np.sin(s)
        for l, fl in zip(seg[f], flx[f]): ang += np.radians(fl); p = p + (dirx * np.cos(ang) + PALM * np.sin(ang)) * l; J.append(p)
        out[f] = np.array(J)
    p = WR + _f * 1.55 + THUMB * 1.45 + PALM * .45; J = [p]
    for l, (a, t, n) in zip((3.25, 2.65, 2.15), ((.78, .52, .34), (.90, .30, .30), (.95, .16, .26))): v = _f * a + THUMB * t + PALM * n; p = p + v / np.linalg.norm(v) * l; J.append(p)
    out[1] = np.array(J); return out
FING = fingers()

import numpy as _np
def ring(n=22):
    """where head and body meet: root of the skull, left half, front -> back (n points), and the direction in which the neck runs on downwards"""
    t = _np.linspace(0, _np.pi, n); c = _np.cos(t); P = _np.c_[3.0 * _np.sin(t) ** .96, 3.45 - 3.35 * c - .10 * _np.sin(t) ** 2, 130.75 - .80 * c]; P[[0, -1], 0] = 0
    D = _np.c_[.16 * _np.sin(t), .24 - .06 * c, -_np.ones(n)]; return P, D / _np.linalg.norm(D, axis=1, keepdims=True)
