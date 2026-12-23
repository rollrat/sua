"""Spawn preview renders as parallel subprocesses."""
import paths
import pickle, subprocess, sys, os, tempfile
SP = paths.out(); os.makedirs(SP, exist_ok=True)
def show(jobs):
    ps = []
    for i, j in enumerate(jobs):
        f = f'{SP}/job_{os.getpid()}_{i}.pkl'; pickle.dump(j, open(f, 'wb'))
        ps.append((subprocess.Popen([sys.executable, '-m', 'lib.preview', f], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, cwd=paths.ROOT + 'src'), f))
    for p, f in ps:
        o = p.communicate()[0].decode()
        if p.returncode: print(o[-1500:])
        os.remove(f)
