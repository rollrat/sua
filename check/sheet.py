"""All poses of the viewer in one picture, front and side.   python sheet.py [uniform|inner] [out.png] [--poses a,b] [--views front,side,back] [--moments 4] [--w 200]
HAIRSTYLE=P in the environment: with the ponytail.  Loops are shown at several moments.  Takes about a minute for all poses with two pages side by side"""
import sys, cv2, numpy as np
import shot, vrm
VIEW = dict(front=(0, 3), side=(90, 3), back=(180, 3), left=(-90, 3), half=(35, 3), halfback=(145, 3))
if __name__ == '__main__':
    a = sys.argv[1:]; opt = lambda k, d=None: a[a.index(k) + 1] if k in a else d; wear = 'inner' if 'inner' in a else 'uniform'; out = next((q for q in a if q.endswith('.png')), vrm.V3 + f'preview_out/rig_sheet_{wear}' + ('' if vrm.VIEW == 'viewer' else '_' + vrm.VIEW) + shot.TAG + '.png'); w = int(opt('--w', 200)); h = int(w * 1.62); d = shot.durations(vrm.VIEW); ids = opt('--poses'); V, names = [], []; m = int(opt('--moments', 4)); views = opt('--views', 'front,side').split(',')
    for i in (ids.split(',') if ids else ['idle', 'tpose'] + [k for k in d if k != 'idle']):
        L = d.get(i, 0) if i != 'idle' else 0
        for t in ([None] if not L else [L * k / m for k in range(m)]):
            for v in views: V.append([wear, v, i if t is None else f'{i}@{t:.3f}']); names.append(i + ('' if t is None else f' {t:.2f}'))
    I = shot.shots(V, w, h, angles=VIEW); n = len(views); cols = max(1, 12 // n) * n; I = [None if im is None else im.copy() for im in I]
    for im, s, v in zip(I, names, V):
        if im is not None and v[1] == views[0]: cv2.putText(im, s, (5, 14), cv2.FONT_HERSHEY_SIMPLEX, .42, (60, 60, 60), 1, cv2.LINE_AA)
    import os; os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True); cv2.imwrite(out, shot.grid(I, cols)); print(out, len(V), 'pictures')
