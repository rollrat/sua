// 의상. 겨울 사복은 교복의 조끼와 치마(흔들림 포함)를 살려 색을 바꾸고, 긴소매·목도리·타이츠·부츠를 더한 것 (make_winter.py가 만든다)
import { api } from './app.js';
const { THREE } = api, bytes = s => Uint8Array.from(atob(s), c => c.charCodeAt(0)).buffer;
export const OUTFITS = [['uniform', '교복'], ['winter', '겨울 사복']]; export let outfit = 'uniform';
export const start = id => { if (OUTFITS.some(o => o[0] === id)) outfit = id; };
const swaps = [], extra = [], hidden = [];
export async function prepare() {
  const W = await (await fetch('winter.json')).json(), tex = await new THREE.TextureLoader().loadAsync('tex/T_Winter_BaseColor.jpg'), found = {}; api.scene.traverse(o => { if (o.isSkinnedMesh && o.name) found[o.name.replace(/_\d+$/, '')] ??= o; });
  const C = found.Cloth, old = C.material.uniforms.tB.value; for (const k of ['flipY', 'wrapS', 'wrapT', 'colorSpace', 'anisotropy', 'minFilter', 'magFilter', 'generateMipmaps']) tex[k] = old[k]; tex.needsUpdate = true;
  for (const n of ['Cloth', 'ClothShoes', 'Body']) { const o = found[n], g = new THREE.BufferGeometry(); for (const a in o.geometry.attributes) g.setAttribute(a, o.geometry.attributes[a]); g.setIndex(new THREE.BufferAttribute(new Uint32Array(bytes(W[n])), 1)); for (const m of [o, ...api.outlines.filter(l => l.geometry === o.geometry)]) swaps.push({ m, was: m.geometry, now: g, tex: n === 'Body' ? null : m.material.uniforms.tB, old }); }
  const g = new THREE.BufferGeometry(), set = (n, T, k) => g.setAttribute(n, new THREE.BufferAttribute(new T(bytes(W[n])), k)); set('position', Float32Array, 3); set('normal', Float32Array, 3); set('uv', Float32Array, 2); set('tangent', Float32Array, 4); set('skinIndex', Uint16Array, 4); set('skinWeight', Float32Array, 4);
  g.setAttribute('_outline', new THREE.BufferAttribute(new Float32Array(g.attributes.position.count).fill(1), 1)); g.setIndex(new THREE.BufferAttribute(new Uint32Array(bytes(W.index)), 1));
  const o = new THREE.SkinnedMesh(g, C.material); o.name = 'Cloth'; o.position.copy(C.position); o.quaternion.copy(C.quaternion); o.scale.copy(C.scale); C.parent.add(o); o.bind(C.skeleton, C.bindMatrix); const n = api.outlines.length; api.dress(o, { tex: { b: tex, n: C.material.uniforms.tN.value, o: C.material.uniforms.tO.value } }); extra.push(o, ...api.outlines.slice(n));
  if (found.BodySleeve) hidden.push(found.BodySleeve, ...api.outlines.filter(l => l.geometry === found.BodySleeve.geometry)); for (const s of swaps) s.win = tex; wear(outfit);
}
export function wear(id) {
  outfit = id; const w = id === 'winter'; for (const s of swaps) { s.m.geometry = w ? s.now : s.was; if (s.tex) s.tex.value = w ? s.win : s.old; } for (const o of extra) o.visible = w; for (const o of hidden) o.visible = !w;
}
