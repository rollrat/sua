// 토끼 슬리퍼. 발 뼈에 붙는다
import { api } from './app.js';
import { part, toon } from './acts.js';
const { THREE } = api; let G2 = null, fur, inner;
const egg = (x, y, z, floor) => { const g = new THREE.SphereGeometry(1, 28, 20).scale(x, y, z), a = g.attributes.position; if (floor !== undefined) for (let i = 0; i < a.count; i++) a.setY(i, Math.max(floor, a.getY(i))); g.computeVertexNormals(); return g; };
export function slippers(on, hex) {
  if (!G2) {
    if (!on) return; fur = toon(hex); inner = toon('#ffffff'); const dark = toon('#3a3340'), nose = toon('#e58ea4'), sole = toon('#e9e2da'); G2 = [];
    for (const s of [1, -1]) { const g = new THREE.Group(); g.position.set(-s * .009, -.090, .047); api.bones[s > 0 ? 'Foot_L' : 'Foot_R'].add(g); G2.push(g);
      part(g, egg(.053, .050, .080, -.026), fur, [0, .034, .050]); part(g, egg(.047, .036, .070, -.024), fur, [0, .032, -.040]); part(g, egg(.054, .010, .118), sole, [0, .008, .008]);
      for (const e of [1, -1]) { const h = new THREE.Group(); h.position.set(e * .021, .074, .036); h.rotation.set(-.75, 0, -e * .22); g.add(h); part(h, egg(.012, .036, .007), fur, [0, .024, 0]); part(h, egg(.0065, .026, .003), nose, [0, .024, .0058], false); part(g, egg(.0048, .0060, .004), dark, [e * .019, .050, .120], false); }
      part(g, egg(.0060, .0042, .004), nose, [0, .042, .1285], false); }
  }
  for (const g of G2) g.visible = on; const c = parseInt(hex.slice(1), 16); fur.uniforms.uCol.value.set(c >> 16, c >> 8 & 255, c & 255).divideScalar(255);
}

let Z = null; export function zoris(on) {          // 조리: 도톰한 밑창과 붉은 끈
  if (!Z) { if (!on) return; const sole = toon('#e9d7b2'), side = toon('#8c2f3a'), cord = toon('#d6404a'), oval = (h, k) => { const g = new THREE.CylinderGeometry(1, 1, h, 48).scale(.041 * k, 1, .112 * k), a = g.attributes.position; for (let i = 0; i < a.count; i++) { const z = a.getZ(i) / .112; a.setX(i, a.getX(i) * (1 - .14 * Math.max(0, -z))); } g.computeVertexNormals(); return g; }; Z = [];
    for (const s of [1, -1]) { const g = new THREE.Group(); g.position.set(-s * .009, -.090, .047); api.bones[s > 0 ? 'Foot_L' : 'Foot_R'].add(g); Z.push(g); part(g, oval(.010, 1), side, [0, .006, .006]); part(g, oval(.006, .985), sole, [0, .013, .006], false);
      for (const e of [1, -1]) part(g, new THREE.TubeGeometry(new THREE.CatmullRomCurve3([[s * -.006, .030, .086], [e * .016, .056, .052], [e * .035, .044, .012], [e * .038, .014, -.018]].map(p => new THREE.Vector3(...p))), 24, .0058, 8), cord); } }
  for (const g of Z) g.visible = on;
}
