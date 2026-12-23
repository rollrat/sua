"""Joints of the figure in the pose in which body and clothes are modelled (A pose: upper arms 38 degrees from vertical, legs straight).  World axes: +X = character's left, -Y = front, +Z = up, floor z = 0, cm.
They are the joints of the finished base body (assets/base_body.npz, assets/skeleton.json)."""
import numpy as np
HEAD_OFF = np.array([0., -7.2, 131.8])                     # head-local (x, -d, z) -> world
def h2w(V): return np.asarray(V, float) + HEAD_OFF
UP = .9                                                    # shoulders and arms sit this much higher than in base/skn.py (base/lift.py)
A_UP = np.radians(38.)
_nz = lambda v: v / np.linalg.norm(v)
_a = _nz(np.array([np.sin(A_UP), 0.03, -np.cos(A_UP)]))
SH = np.array([11.5, 2.6, 121.9 + UP]); EL = SH + _a * 22.4
_f = _nz(np.array([np.sin(A_UP + .015), -.150, -np.cos(A_UP + .015)])); WR = EL + _f * 20.4
HIP, KNEE, ANK = np.array([7.4, .6, 85.3]), np.array([5.4, 2.5, 48.2]), np.array([4.7, 4.7, 9.0]); BALL, TOE = np.array([5.35, -4.6, 2.6]), np.array([5.75, -9.6, 2.2])
CLAV = np.array([1.9, 1.0, 123.2 + UP])                    # inner end of the shoulder bone
PALM = np.array([-np.cos(A_UP + .02), .10, -np.sin(A_UP + .02)]); PALM -= _f * (PALM @ _f); PALM = _nz(PALM)              # palm normal (towards thigh / floor)
THUMB = np.cross(PALM, _f); THUMB *= np.sign(-THUMB[1])      # thumb side = forward
def _fingers():
    import importlib.util, os; s = importlib.util.spec_from_file_location('_skn', os.path.dirname(os.path.abspath(__file__)) + '/base/skn.py'); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return {k: v + (0, 0, UP) for k, v in m.FING.items()}
FING = _fingers()                                          # joints of thumb (1) .. little finger (5), root to tip
