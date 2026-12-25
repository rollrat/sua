// 뾰족한 마법사 모자. 머리 뼈에 붙는다
import { api } from './app.js';
import { part, toon } from './acts.js';
const { THREE } = api, box = new THREE.Group(); let ready = false, band;
function lathe(P, bend) {          // 돌려 깎은 모양을 위로 갈수록 뒤로 구부린다
  const g = new THREE.LatheGeometry(P.map(p => new THREE.Vector2(...p)), 48), a = g.attributes.position; for (let i = 0; i < a.count; i++) { const x = a.getX(i), y = a.getY(i), z = a.getZ(i), k = Math.max(0, y) / .24; a.setXYZ(i, x + bend * k * k * .55 + .004 * Math.sin(y * 70 + x * 20) * k, y - .035 * k ** 3 + (y < .012 ? .010 * Math.cos(2 * Math.atan2(x, z)) * Math.max(0, Math.hypot(x, z) - .10) / .08 : 0), z * 1.06 - bend * k * k); } g.computeVertexNormals(); return g;
}
// 산타 모자와 수면 모자: 옆으로 처지는 고깔, 털 테두리, 방울
function droop() {
  const c = new THREE.CatmullRomCurve3([[0, -.004, 0], [0, .035, 0], [.004, .070, -.006], [.030, .108, -.016], [.082, .120, -.026], [.132, .088, -.030], [.156, .040, -.028], [.158, .012, -.026]].map(p => new THREE.Vector3(...p))), N = 40, C = 33, R = t => .110 * (1 - t) ** .92 + .012, P = [], I = [], X = new THREE.Vector3(), Y = new THREE.Vector3(), Z = new THREE.Vector3(0, 0, 1);
  for (let i = 0; i <= N; i++) { const t = i / N, p = c.getPointAt(t); Y.copy(c.getTangentAt(t)); X.crossVectors(Y, Z).normalize(); const r = R(t) * (1 + .03 * Math.sin(t * 34)); for (let j = 0; j < C; j++) { const a = j / (C - 1) * 2 * Math.PI, z = new THREE.Vector3().crossVectors(X, Y); P.push(...p.clone().addScaledVector(X, r * Math.cos(a)).addScaledVector(z, r * Math.sin(a)).toArray()); } }
  for (let i = 0; i < N; i++) for (let j = 0; j < C - 1; j++) { const a = i * C + j; I.push(a, a + C, a + 1, a + 1, a + C, a + C + 1); } const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setIndex(I); g.computeVertexNormals(); return g;
}
const tint = (m, hex) => { const c = parseInt(hex.slice(1), 16); m.uniforms.uCol.value.set(c >> 16, c >> 8 & 255, c & 255).divideScalar(255); };
const lumpy = (g, k) => { const a = g.attributes.position, n = g.attributes.normal; for (let i = 0; i < a.count; i++) { const x = a.getX(i), y = a.getY(i), z = a.getZ(i), d = k * Math.sin(x * 190 + z * 60) * Math.sin(y * 210 + x * 40) * Math.sin(z * 200 + 1); a.setXYZ(i, x + n.getX(i) * d, y + n.getY(i) * d, z + n.getZ(i) * d); } g.computeVertexNormals(); return g; };
let wizard, soft, cloth2;
export function hat(kind, hex) {
  if (!ready) {
    api.bones.Head.add(box); box.position.set(0, .160, .004); box.rotation.set(-.10, 0, -.05); box.scale.set(1.10, 1.06, 1.16); wizard = new THREE.Group(); soft = new THREE.Group(); box.add(wizard, soft); const cloth = toon('#2d2a36'), fur = toon('#f8f5f0'); band = toon(hex); cloth2 = toon('#b5212b');
    part(wizard, lathe([[.0, -.004], [.10, -.004], [.182, -.007], [.186, -.004], [.182, -.001], [.118, .004], [.111, .012], [.104, .040], [.088, .085], [.066, .135], [.042, .185], [.020, .225], [.006, .243], [0, .245]], .075), cloth); part(wizard, lathe([[.1135, .008], [.1155, .012], [.1085, .038], [.1055, .040]], .075), band, [0, 0, 0], false);
    part(soft, droop(), cloth2); part(soft, lumpy(new THREE.TorusGeometry(.110, .021, 18, 72).rotateX(Math.PI / 2), .0022), fur, [0, .004, 0]); part(soft, lumpy(new THREE.SphereGeometry(.031, 24, 18), .0022), fur, [.158, -.010, -.026]);
    box.updateMatrixWorld = function (f) { THREE.Group.prototype.updateMatrixWorld.call(this, f); api.G.uHat.value.copy(this.matrixWorld).invert(); }; ready = true;
  }
  box.visible = kind !== 'none'; wizard.visible = kind === 'wizard'; soft.visible = kind === 'santa' || kind === 'night'; api.G.uHatOn.value = box.visible ? 1 : 0; tint(band, hex); tint(cloth2, kind === 'santa' ? '#b5212b' : hex);
}
