"""The hairstyles of the character.  Each is one module with the same functions: build and image (mesh, texture; HAIR: its atlas), chains, bones, colliders and weights (what swings).
A long straight hair: one smooth curtain cut into locks from the bottom up (hair_a.py);  P ponytail (hair_p.py)
HAIR=A or HAIR=P in the environment says which one bake.py, rig.py and export_gltf.py take.  HAIR=AP is for the file of our viewer: both in it, one of them hidden there."""
import os, importlib
STYLES = dict(A='hair_a', P='hair_p'); HAIR = os.environ.get('HAIR', 'A').upper(); SUF = HAIR          # suffix of the files that belong to it: build/model<SUF>.pkl, textures/T_Hair<SUF>_*.png
assert HAIR and set(HAIR) <= set(STYLES), f'HAIR={HAIR}: there are {", ".join(STYLES)}, or two of them'
hr = importlib.import_module(STYLES[HAIR[0]]); FILE = dict(P='character_ponytail').get(HAIR, 'character')          # FILE: name of the finished files
PIECES = {'hair' + k * (i > 0): k for i, k in enumerate(HAIR)}          # name of the piece in the model -> style.  Only a second one bears its letter (hairP), and so do its meshes and materials (HairP, HairPFront)
EAR = dict(A=(.933, .768, .759))          # tone of the ears: the long hair keeps them in its shade
def tex(mat): return 'Hair' + PIECES['hair' + mat[4:].replace('Front', '')] if mat.startswith('Hair') else mat          # name of the textures of a material
def load(fn=None):
    """the pieces of the model: from build/model<style>.pkl, or from fn (two hairstyles: two files with a comma between them).  Of the second one only the hair is taken"""
    import pickle, numpy as np, paths; f = [q for q in (fn or '').split(',') if q]; f += [paths.ROOT + f'build/model{k}.pkl' for k in HAIR[len(f):]]; L = pickle.load(open(f[0], 'rb'))
    for k, g in zip(HAIR[1:], f[1:]):
        M = pickle.load(open(g, 'rb')); p = next(p for p in M if p.name == 'hair'); o = [b.name for a, b in zip(L, M) if b is not p and (a.name != b.name or a.V.shape != b.V.shape or np.abs(a.V - b.V).max() > 1e-4)]; p.name += k; L.append(p)
        if o: print(f'style: {os.path.basename(f[0])} and {os.path.basename(g)} were built from different versions of', ', '.join(o[:8]), '...' * (len(o) > 8))
    return L
