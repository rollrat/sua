// 헤드폰과 빗자루
import { api } from './app.js';
import { part, toon, props, DO, POSES, KIND, arm, handRot, fingers, seat, SEAT } from './acts.js';
const { THREE } = api, V = (x, y, z) => new THREE.Vector3(x, y, z), clamp = THREE.MathUtils.clamp;

let phones, band; export function makePhones() {
  phones = new THREE.Group(); band = new THREE.Group(); phones.add(band); const white = toon('#f1eef2'), pink = toon('#e58ea4'), dark = toon('#3a3745'), arc = Array.from({ length: 25 }, (_, i) => { const a = Math.PI * i / 24; return V(.114 * Math.cos(a), .078 + .187 * Math.sin(a), 0); });
  part(band, new THREE.TubeGeometry(new THREE.CatmullRomCurve3(arc), 48, .0085, 10), white); part(band, new THREE.TubeGeometry(new THREE.CatmullRomCurve3(arc.slice(7, 18)), 24, .0125, 10), pink);
  for (const s of [1, -1]) { const c = new THREE.Group(); c.position.set(s * .117, .074, 0); c.rotation.z = -s * Math.PI / 2; phones.add(c); part(c, new THREE.CylinderGeometry(.041, .044, .020, 28), dark, [0, -.006, 0]); part(c, new THREE.CylinderGeometry(.034, .041, .018, 28), white, [0, .013, 0]); part(c, new THREE.CylinderGeometry(.018, .018, .003, 20), pink, [0, .023, 0], false); }
  phones.position.set(0, 0, -.004); phones.visible = false; api.bones.Head.add(phones);
}
let worn = 0; export function headphones(on, dt, hat) { worn = clamp(worn + (on ? dt : -dt) / .35, 0, 1); phones.visible = worn > 0; band.visible = !hat; if (worn) phones.scale.setScalar(1 + (1 - worn) * .35); }

let drift; export function snowdrift(on) {                 // 산타 옷으로 창에 걸터앉으면 창턱에 눈이 쌓인다
  if (!on) { if (drift) drift.visible = false; return; } if (drift) { drift.visible = true; drift.rotation.y = api.state.pose === 'proneF' ? seat.view : 0; return; } drift = new THREE.Group(); api.scene.add(drift); const N = 90, C = 13, P = [], I = [];
  for (let i = 0; i <= N; i++) { const x = (i / N - .5) * 1.5, e = Math.min(1, (.75 - Math.abs(x)) / .28), h = (.030 + .010 * Math.sin(x * 17) + .007 * Math.sin(x * 41 + 1)) * Math.sqrt(Math.max(0, e)) + .001; for (let j = 0; j < C; j++) { const a = j / (C - 1) * Math.PI; P.push(x, SEAT - .004 + h * Math.sin(a) - .014 * Math.max(0, Math.cos(a)) * e, .055 + (.040 + .008 * Math.sin(x * 23)) * Math.cos(a) * Math.max(.05, e)); } }
  for (let i = 0; i < N; i++) for (let j = 0; j < C - 1; j++) { const a = i * C + j; I.push(a, a + C, a + 1, a + 1, a + C, a + C + 1); } const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setIndex(I); g.computeVertexNormals(); if (g.attributes.normal.getY(5 * C + 6) < 0) { g.setIndex(I.map((_, k) => I[k - k % 3 + 2 - k % 3])); g.computeVertexNormals(); } part(drift, g, toon('#f7f9fd'));
}
export const broom = { dir: 1, on: false, tip: V() };
export function makeBroom() {
  const g = new THREE.Group(), wood = toon('#8a5a34'), straw = toon('#d9a856'), tie = toon('#9e2030'), X = geo => geo.rotateZ(Math.PI / 2);          // 자루 끝이 +X
  part(g, X(new THREE.LatheGeometry([[0, -.66], [.010, -.66], [.0125, -.64], [.0115, .28], [0, .28]].map(p => new THREE.Vector2(...p)), 14)), wood);
  part(g, X(new THREE.LatheGeometry([[0, .26], [.016, .265], [.024, .29], [.026, .32], [.050, .40], [.060, .48], [.052, .58], [.030, .67], [0, .685]].map(p => new THREE.Vector2(...p)), 18)), straw);
  for (const x of [-.292, -.312]) part(g, new THREE.TorusGeometry(.0265, .0045, 8, 24).rotateY(Math.PI / 2), tie, [x, 0, 0]);
  for (let i = 0; i < 9; i++) { const a = i / 9 * 6.28, q = new THREE.CatmullRomCurve3([[-.33, .027], [-.42, .056], [-.50, .061], [-.60, .050], [-.69, .026]].map(([x, r]) => V(x, r * Math.cos(a), r * Math.sin(a)))); part(g, new THREE.TubeGeometry(q, 12, .0022, 5), toon('#a87732'), [0, 0, 0], false); }
  g.position.set(0, SEAT + .004, -.085); api.scene.add(g); return g;
}
KIND.broom = 'broom'; POSES.push(['broom', 'sit']);
DO.broom = (t, w) => {                                     // 옆으로 걸터앉아 양손으로 자루를 잡는다
  const g = props.broom, d = broom.dir; g.rotation.set(0, d > 0 ? 0 : Math.PI, .07 + .02 * Math.sin(t * 2.1)); g.updateWorldMatrix(true, true); const m = g.matrixWorld, at = x => V(x, .022, 0).applyMatrix4(m);
  for (const L of [true, false]) { const s = L ? 1 : -1, x = s * .235 * d; arm(L, at(x).add(V(0, .028, -.035)), handRot(L, V(s * .12, -.35, 1), V(0, -1, -.35)), V(s, -.15, -.9), w); fingers(L, [[.7, 1.1, .7], [.75, 1.15, .7], [.8, 1.15, .7], [.8, 1.1, .7]], [.5, .4, .3], w); }
  broom.tip.set(-.66, 0, 0).applyMatrix4(m);
};
