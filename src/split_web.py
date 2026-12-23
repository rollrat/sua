"""splits a .vrm/.glb into what a shared web page may load: textures as image files, everything else in one JSON file.   python split_web.py in.glb viewer_folder
Textures that the model no longer uses are removed from viewer_folder/tex, and the size for the loading bar (const SIZE in app.js) is brought up to date.  The list of the pieces, for the tools in check, goes to check/pieces.npz if viewer_folder is `viewer`, else into viewer_folder."""
import sys, json, struct, base64, os, re, glob, shutil
src, out = sys.argv[1:3]; b = open(src, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + n]); B = b[28 + n:28 + n + struct.unpack('<I', b[20 + n:24 + n])[0]]
os.makedirs(out + '/tex', exist_ok=True); img = {im['bufferView'] for im in j.get('images', []) if 'bufferView' in im}
for i, im in enumerate(j.get('images', [])):
    v = j['bufferViews'][im.pop('bufferView')]; o = v.get('byteOffset', 0); f = f"tex/{im.get('name', i)}.{im['mimeType'].split('/')[1].replace('jpeg', 'jpg')}"; open(out + '/' + f, 'wb').write(B[o:o + v['byteLength']]); im['uri'] = f
new, keep, m = bytearray(), [], {}
for i, v in enumerate(j['bufferViews']):
    if i in img: continue
    o = v.get('byteOffset', 0); new += b'\0' * (-len(new) % 4); m[i] = len(keep); keep.append(dict(v, byteOffset=len(new))); new += B[o:o + v['byteLength']]
def fix(x):
    if isinstance(x, dict): return {k: m[q] if k == 'bufferView' else fix(q) for k, q in x.items()}
    return [fix(q) for q in x] if isinstance(x, list) else x
j['bufferViews'] = []; j = fix(j); j['bufferViews'] = keep; new += b'\0' * (-len(new) % 4); j['buffers'] = [dict(byteLength=len(new))]
json.dump(dict(gltf=j, bin=base64.b64encode(new).decode()), open(out + '/model.json', 'w'), separators=(',', ':'), ensure_ascii=False)
for f in set(glob.glob(out + '/tex/T_*')) - {out + '/' + im['uri'] for im in j.get('images', [])}: os.remove(f)
n = os.path.getsize(out + '/model.json'); a = out + '/app.js'
if os.path.exists(a):
    t = open(a, encoding='utf-8').read(); t2 = re.sub(r'const SIZE = [\d.e]+;', f'const SIZE = {n / 1e6:.2f}e6;', t, count=1)
    if t2 != t: open(a, 'w', encoding='utf-8').write(t2)
print('model.json', round(n / 1e6, 2), 'MB, textures', len(j.get('images', [])), round(sum(os.path.getsize(out + '/' + im['uri']) for im in j.get('images', [])) / 1e6, 2), 'MB')
p = os.path.splitext(sys.argv[1])[0] + '.pieces.npz'; c = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../check'); c = c if os.path.basename(os.path.abspath(out)) == 'viewer' else out
if os.path.exists(p) and os.path.isdir(c): shutil.copyfile(p, c + '/pieces.npz')
