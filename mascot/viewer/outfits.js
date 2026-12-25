// 옷 입히기. 부위별 면 목록(wear.json)에서 보일 것만 고르고, 텍스처는 부위 번호(T_Wear_Id)와 명암·무늬(T_Wear_Map)로 그 자리에서 다시 칠한다 (make_wear.py가 만든 재료)
import { api } from './app.js';
import { KNIT, SKIRT, TIGHTS, LEATHER, SCARF, STRIPE, LINING, FRAME, PANTS,  SLIP, HATC, COAT, BASE, clean } from './wear-data.js';
import { glasses } from './glasses.js';
import { hat } from './hat.js';
import { slippers } from './slippers.js';
import { ride } from './rider.js';
import { VERT } from './shaders.js';
import { visor } from './courier.js';
const { THREE } = api, bytes = s => Uint8Array.from(atob(s), c => c.charCodeAt(0)).buffer, ints = s => new Uint32Array(bytes(s)); export let look = { ...BASE };
export const start = l => { look = clean(l); };
export const neon = { mesh: null, t: 0, dim: 1 }; let W, tex, ctx, orig, ids, map, geo = {}, extra = [], sleeve = [], painted = '';
const image = async url => { const i = new Image(); i.src = url; await i.decode(); return i; };
export async function prepare() {
  const [w, id, mp] = await Promise.all([fetch('wear.json').then(r => r.json()), image('tex/T_Wear_Id.png'), image('tex/T_Wear_Map.jpg')]), found = {}; api.scene.traverse(o => { if (o.isSkinnedMesh && o.name) found[o.name.replace(/_\d+$/, '')] ??= o; });
  const C = found.Cloth, old = C.material.uniforms.tB.value, S = old.image.width, canvas = Object.assign(document.createElement('canvas'), { width: S, height: S }); ctx = canvas.getContext('2d', { willReadFrequently: true }); const read = i => { ctx.drawImage(i, 0, 0, S, S); return ctx.getImageData(0, 0, S, S).data; };
  const I = read(id); map = read(mp); ids = new Uint8Array(S * S); for (let i = 0; i < ids.length; i++) ids[i] = I[i * 4]; orig = read(old.image);
  tex = new THREE.CanvasTexture(canvas); for (const k of ['flipY', 'wrapS', 'wrapT', 'colorSpace', 'anisotropy', 'minFilter', 'magFilter', 'generateMipmaps']) tex[k] = old[k];
  for (const n of ['Cloth', 'ClothShoes', 'Body']) { const o = found[n], g = geo[n] = new THREE.BufferGeometry(), was = o.geometry; for (const a in was.attributes) g.setAttribute(a, was.attributes[a]); g.setIndex(was.index); for (const m of [o, ...api.outlines.filter(l => l.geometry === was)]) { m.geometry = g; if (n !== 'Body') m.material.uniforms.tB.value = tex; } }
  lapI = ints(w.lapI); lapB = new Float32Array(bytes(w.lapP));
  const g = geo.extra = new THREE.BufferGeometry(), set = (n, T, k) => g.setAttribute(n, new THREE.BufferAttribute(new T(bytes(w[n])), k)); set('position', Float32Array, 3); set('normal', Float32Array, 3); set('uv', Float32Array, 2); set('tangent', Float32Array, 4); set('skinIndex', Uint16Array, 4); set('skinWeight', Float32Array, 4);
  g.setAttribute('_outline', new THREE.BufferAttribute(new Float32Array(g.attributes.position.count).fill(1), 1)); g.setIndex(new THREE.BufferAttribute(ints(w.extra.scarf), 1));
  const o = new THREE.SkinnedMesh(g, C.material); o.name = 'Cloth'; o.position.copy(C.position); o.quaternion.copy(C.quaternion); o.scale.copy(C.scale); C.parent.add(o); o.bind(C.skeleton, C.bindMatrix); const n = api.outlines.length; api.dress(o, { tex: { b: tex, n: C.material.uniforms.tN.value, o: C.material.uniforms.tO.value } }); extra = [o, ...api.outlines.slice(n)];
  { const e = new THREE.BufferGeometry(); for (const a in g.attributes) e.setAttribute(a, g.attributes[a]); geo.neon = e; const m = neon.mesh = new THREE.SkinnedMesh(e, new THREE.ShaderMaterial({ uniforms: { uC: { value: new THREE.Color(.78, 1, .22) }, uK: { value: 1 } }, vertexShader: VERT, fragmentShader: 'uniform vec3 uC; uniform float uK; void main() { gl_FragColor = vec4(mix(uC * .42, uC + .12, uK), 1.); }', side: THREE.DoubleSide })); m.frustumCulled = false; m.renderOrder = 3.6; m.position.copy(C.position); m.quaternion.copy(C.quaternion); m.scale.copy(C.scale); C.parent.add(m); m.bind(C.skeleton, C.bindMatrix); api.outlines.push(m); }
  if (found.BodySleeve) sleeve = [found.BodySleeve, ...api.outlines.filter(l => l.geometry === found.BodySleeve.geometry)];
  for (const k of ['Cloth', 'ClothShoes', 'Body', 'extra']) for (const p in w[k]) w[k][p] = ints(w[k][p]); W = w; wear(look);
}
let lapI, lapB, lapA, lapK = 0; const LONG = l => l.outer === 'duffle' || l.outer === 'rain' || l.bottom === 'chima', p0 = new THREE.Vector3(), p1 = new THREE.Vector3(), up = new THREE.Vector3();
export function settle() {          // 긴 옷은 허벅지가 들리면 앞자락이 그 위로 내려앉는다
  if (!W) return; const a = geo.extra.attributes.position, n = lapI.length; if (!lapA) { lapA = new Float32Array(n * 3); for (let i = 0; i < n; i++) for (let k = 0; k < 3; k++) lapA[i * 3 + k] = a.array[lapI[i] * 3 + k]; }
  let c = 0; if (LONG(look)) { const B = api.bones; up.setFromMatrixColumn(B.Hips.matrixWorld, 1).normalize(); for (const s of ['L', 'R']) { p0.setFromMatrixPosition(B['UpperLeg_' + s].matrixWorld); p1.setFromMatrixPosition(B['LowerLeg_' + s].matrixWorld).sub(p0).normalize(); c += (1 + p1.dot(up)) / 2; } } const x = LONG(look) ? Math.max(THREE.MathUtils.smoothstep(c, .15, .70), 1 - THREE.MathUtils.smoothstep(up.y, .3, .7)) : 0; if (Math.abs(x - lapK) < .004 && !(x === 0 && lapK)) return; lapK = x;
  for (let i = 0; i < n; i++) { const o = lapI[i] * 3; for (let k = 0; k < 3; k++) a.array[o + k] = lapA[i * 3 + k] + (lapB[i * 3 + k] - lapA[i * 3 + k]) * x; } a.needsUpdate = true;
}
function index(name, parts) { const L = parts.map(p => (W[name] || W.extra)[p]), a = new Uint32Array(L.reduce((n, x) => n + x.length, 0)); let i = 0; for (const x of L) { a.set(x, i); i += x.length; } geo[name].setIndex(new THREE.BufferAttribute(a, 1)); return a.length; }
const shadeOf = (h, k) => '#' + [1, 3, 5].map(i => Math.round(parseInt(h.slice(i, i + 2), 16) * k).toString(16).padStart(2, '0')).join('');
const rgb = h => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16));
function paint(l) {
  const knit = KNIT[l.topC], sweater = l.top !== 'vest', gray = ['', '#a5a5aa', '#f4f2ee'], K = sweater && !knit[1] ? gray : knit, L = LEATHER[l.shoesC], C = []; const put = (n, c, stripe = true) => { if (c[1]) C[n] = [...rgb(c[1]), ...rgb(stripe && c[2] || c[1])]; };
  put(1, K, !sweater); if (sweater) put(2, K); put(3, SKIRT[l.skirt]); { const c = SKIRT[l.skirt]; put(12, c[3] ? ['', c[3]] : c); } put(14, PANTS[l.pantsC]); if (l.top === 'pajama') { put(11, ['', K[2]]); put(13, ['', K[2]]); } put(4, L); put(5, L[1] ? L : ['', L[2]]); put(6, TIGHTS[l.tightsC]); put(7, l.scarf === 'stripe' ? STRIPE[l.stripeC] : SCARF[l.scarfC]); put(8, ['', '#2a2830']); put(10, LINING[l.outerC]); if (l.legs === 'tights') put(9, TIGHTS[l.tightsC]);
  if (l.outer === 'jacket') { put(8, ['', '#2b2d38']); put(10, ['', '#4a4e5e']); put(13, ['', '#d3d8e2']); put(2, ['', '#c3c9d6']); } if (l.outer === 'work') { put(8, ['', '#ee8a34']); put(10, ['', '#33405e']); put(13, ['', '#33405e']); } if (l.bottom === 'cargo') { put(14, ['', '#3c404d']); if (l.outer !== 'robe') put(10, ['', '#4a4e5e']); } if (l.shoes === 'sneaker') { put(13, ['', '#d3d8e2']); put(5, ['', '#30323d']); put(4, ['', '#30323d']); } if (l.outer === 'work') { if (l.bottom === 'cargo') put(14, ['', '#4a5b7c']); if (l.shoes === 'sneaker') { put(5, ['', '#8a5a34']); put(4, ['', '#8a5a34']); } }
  { const c = COAT[l.coatC][1], h = COAT[l.chimaC][1], r = COAT[l.rubberC][1], hb = l.outer === 'hanbok', flat = (n, x) => put(n, ['', x], false); flat(15, c); flat(16, shadeOf(c, .74)); flat(17, hb ? shadeOf(h, l.bottom === 'chima' ? .86 : .7) : '#9a6238'); flat(18, hb ? '#fbf8f2' : l.outer === 'duffle' ? '#e9d9b8' : '#fbf6ea'); flat(19, h); flat(20, '#fbf8f2'); flat(21, '#e2b04a'); flat(22, r); flat(23, shadeOf(r, .72)); }
  const key = JSON.stringify(C); if (key === painted) return; painted = key; const S = ctx.canvas.width, out = ctx.createImageData(S, S), d = out.data; d.set(orig);
  for (let i = 0, p = 0; i < ids.length; i++, p += 4) { const c = C[ids[i]]; if (!c) continue; const s = map[p] * 1.6 / 255, t = map[p + 1] / 255; d[p] = c[0] * s * (1 - t) + c[3] * t; d[p + 1] = c[1] * s * (1 - t) + c[4] * t; d[p + 2] = c[2] * s * (1 - t) + c[5] * t; }
  ctx.putImageData(out, 0, 0); tex.needsUpdate = true;
}
const COVER = { duffle: 'duffle', hoodie: 'hoodie', rain: 'rain', hanbok: 'jeogori' };          // 몸통과 소매를 다 가리는 겉옷과 그 메시 이름
export function wear(l) {
  look = clean(l); if (!W) return; const pj = look.top === 'pajama', chima = look.bottom === 'chima', overall = look.bottom === 'overall', pants = look.bottom !== 'skirt' && !chima, over = COVER[look.outer], rubber = look.shoes === 'rubber', jk = look.outer === 'jacket', wk = look.outer === 'work', cargo = look.bottom === 'cargo', hi = look.shoes === 'sneaker', slip = look.shoes === 'slipper', sw = look.top !== 'vest', scarf = look.scarf !== 'none', robe = look.outer === 'robe', tights = look.legs === 'tights', boots = look.shoes === 'boots';
  index('Cloth', ['base', ...(over ? [] : ['vest']), ...(sw || robe || jk || over ? [] : ['shirt']), ...(scarf || jk || wk || over ? [] : pj ? ['collar'] : ['collar', 'tie']), ...(pants || chima || look.outer === 'duffle' || look.outer === 'rain' ? [] : ['skirt'])]); index('ClothShoes', [...(slip || hi || rubber ? [] : ['base']), ...(boots || hi || rubber ? [] : ['sock'])]); index('Body', ['base', ...(sw ? [] : ['arm']), ...(tights || pants ? [] : ['leg'])]);
  const n = index('extra', [...(sw && !jk && !over ? ['sleeve'] : []), ...(boots ? ['boot'] : []), ...(tights && !pants ? ['tights'] : []), ...(look.bottom === 'pants' || overall ? ['pants'] : []), ...(overall ? ['bib'] : []), ...(chima ? ['chima'] : []), ...(over ? [over] : []), ...(rubber ? ['rubber'] : []), ...(jk ? ['jacket', 'jackettrim'] : []), ...(wk ? ['workvest', 'workvesttrim'] : []), ...(cargo ? ['cargo', 'cargotrim'] : []), ...(hi ? ['sneaker', 'sneakerup'] : []), ...(pj && !jk && !over ? ['trim'] : []), ...(scarf ? ['scarf'] : []), ...(robe ? ['robe', 'lining'] : [])]); for (const o of extra) o.visible = n > 0; for (const o of sleeve) o.visible = !sw;
  { const L = [...(jk ? ['neon_jacket'] : []), ...(wk ? ['neon_work'] : []), ...(cargo ? ['neon_cargo'] : []), ...(hi ? ['neon_sneaker'] : [])]; index('neon', L); neon.mesh.material.uniforms.uC.value.setRGB(...(wk ? [.86, .88, .84] : [.78, 1, .22])); neon.mesh.visible = L.length > 0; }
  paint(look); glasses(look.glasses === 'visor' ? 'none' : look.glasses, FRAME[look.frame][1]); hat(look.hat, look.hat === 'night' ? KNIT[look.topC][1] || '#a5a5aa' : look.hat === 'wizard' ? LINING[look.outerC][1] : HATC[look.hatC][1]); slippers(slip, SLIP[look.slipC][1]); ride(look.rider); visor(look.glasses === 'visor', look.hat !== 'none'); if (api.state.hair !== look.hair) api.hair(look.hair);
}
