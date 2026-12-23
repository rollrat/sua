"""Pictures of the viewer in $V3/viewer, without its panel.   python shot.py out.png "wear,view,pose[,x,y,z,height,az,el]" ...
wear uniform|inner, view full|bust|face|back, pose: an id of poses.json, idle, tpose, or id@seconds for a moment of a loop (settled 1.5 s, the springs run).  With x,y,z,height,az,el (metres, degrees) the camera looks at that point.
Environment: W, H, DPR size of one picture, COLS pictures per row, VIEW folder of another viewer, HAIRSTYLE A (long hair, default) or P (ponytail), EXPR an expression, MODE 1 (clay) or 2 (wire)"""
import json, subprocess, sys, os, cv2, numpy as np, hashlib
HERE = os.path.dirname(os.path.abspath(__file__)) + '/'; V3 = os.path.dirname(HERE[:-1]) + '/'; E = os.environ; TMP = V3 + 'tmp/shot/'; HAIR = E.get('HAIRSTYLE', 'A').upper(); TAG = '' if HAIR == 'A' else '_' + HAIR          # TAG: for the names of result files
def durations(view='viewer'): f = V3 + view + '/poses.json'; return {p['id']: p['dur'] for p in json.load(open(f))['poses']} if os.path.exists(f) else {}
def go(pose, dur, settle=90):
    """js that brings the page into a pose; a loop is run until it shows the wanted moment"""
    p, _, at = pose.partition('@'); n = settle
    if at:
        n = round(60 * float(at))
        while n < settle: n += round(60 * dur[p])
    return "a.pose('%s');for(let i=0;i<%d;i++)a.step(1/60);" % (p, n)
def cam(c): return "{const c=a.camera,d=%g/2/Math.tan(c.fov*Math.PI/360),p=%g*Math.PI/180,e=%g*Math.PI/180;a.ctl.target.set(%g,%g,%g);c.position.set(%g+Math.sin(p)*Math.cos(e)*d,%g+Math.sin(e)*d,%g+Math.cos(p)*Math.cos(e)*d);c.lookAt(a.ctl.target);c.updateMatrixWorld();}" % (c[3], c[4], c[5], c[0], c[1], c[2], c[0], c[1], c[2])
def turn(az, el): return "{const c=a.camera,t=a.ctl.target,d=c.position.distanceTo(t),p=%g*Math.PI/180,e=%g*Math.PI/180;c.position.set(t.x+Math.sin(p)*Math.cos(e)*d,t.y+Math.sin(e)*d,t.z+Math.cos(p)*Math.cos(e)*d);c.lookAt(t);c.updateMatrixWorld();}" % (az, el)
def js(v, dur, angles={}):
    w, view, pose = v[:3]; c = list(map(float, v[3:9])) if len(v) > 8 else None; ex = E.get('EXPR')
    return "(()=>{const a=window.api;a.state.blink=false;a.wear('%s');%s%s%s%s a.step(1/60);a.resize();a.render();})()" % (w, f"a.state.target={{'{ex}':1}};" if ex else '', f"a.setMode({E['MODE']});" if 'MODE' in E else '', go(pose, dur), cam(c) if c else "a.goto('full',true);a.ctl.update();" + turn(*angles[view]) if view in angles else "a.goto('%s',true);a.ctl.update();" % view)
def run(jobs, timeout=110):
    """jobs: list of dicts for multi.mjs, each in a process of its own.  All pages show the hairstyle $HAIRSTYLE, unless the query names one"""
    os.makedirs(TMP, exist_ok=True); ps = []; jobs = [j if 'hair=' in j['query'] else dict(j, query=j['query'] + '&hair=' + HAIR) for j in jobs]
    for j in jobs: f = TMP + hashlib.md5(json.dumps(j).encode()).hexdigest()[:10] + '.json'; json.dump(j, open(f, 'w')); ps.append((f, subprocess.Popen(['timeout', str(timeout), 'node', HERE + 'multi.mjs', f], stdout=subprocess.PIPE, stderr=subprocess.STDOUT)))
    ok = True
    for f, p in ps:
        o = p.communicate()[0].decode().strip(); os.remove(f); ok &= p.returncode == 0
        if p.returncode or 'ERR' in o or 'rror' in o: print(o[-1500:] or f'stopped after {timeout} s')
    return ok
def shots(V, w=420, h=860, dpr=1, procs=2, view=None, angles={}):
    """list of pictures for the list of requests.  angles: {name of a view: (azimuth, elevation)}, framed like the full view"""
    view = view or E.get('VIEW', 'viewer'); d = durations(view); tag = hashlib.md5(repr((V, os.getpid())).encode()).hexdigest()[:8]; files = [TMP + f'{tag}_{i}.png' for i in range(len(V))]; os.makedirs(TMP, exist_ok=True)
    run([dict(query='noui=1', view=view, w=w, h=h, dpr=dpr, steps=[[files[i], js(v, d, angles)] for i, v in enumerate(V) if i % procs == k]) for k in range(min(procs, len(V)))]); I = [cv2.imread(f) for f in files]; [os.remove(f) for f in files if os.path.exists(f)]; return I
def grid(I, cols): b = np.full_like(next(i for i in I if i is not None), 255); I = [b if i is None else i for i in I] + [b] * (-len(I) % cols); return np.vstack([np.hstack(I[r:r + cols]) for r in range(0, len(I), cols)])
if __name__ == '__main__': V = [v.split(',') for v in sys.argv[2:]]; I = shots(V, int(E.get('W', 420)), int(E.get('H', 860)), int(E.get('DPR', 1))); cv2.imwrite(sys.argv[1], grid(I, int(E.get('COLS', len(I)))))
