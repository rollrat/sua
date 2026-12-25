// 뾰족한 마법사 모자. 머리 뼈에 붙는다
import { api } from './app.js';
import { part, toon } from './acts.js';
const { THREE } = api, box = new THREE.Group(); let now = '', ready = false, band;
function lathe(P, bend) {          // 돌려 깎은 모양을 위로 갈수록 뒤로 구부린다
  const g = new THREE.LatheGeometry(P.map(p => new THREE.Vector2(...p)), 48), a = g.attributes.position; for (let i = 0; i < a.count; i++) { const x = a.getX(i), y = a.getY(i), z = a.getZ(i), k = Math.max(0, y) / .24; a.setXYZ(i, x + bend * k * k * .55 + .004 * Math.sin(y * 70 + x * 20) * k, y - .035 * k ** 3 + (y < .012 ? .010 * Math.cos(2 * Math.atan2(x, z)) * Math.max(0, Math.hypot(x, z) - .10) / .08 : 0), z * 1.06 - bend * k * k); } g.computeVertexNormals(); return g;
}
export function hat(kind, hex) {
  if (!ready) { api.bones.Head.add(box); box.position.set(0, .160, .004); box.rotation.set(-.10, 0, -.05); box.scale.set(1.10, 1.06, 1.16); const cloth = toon('#2d2a36'); band = toon(hex);
    part(box, lathe([[.0, -.004], [.10, -.004], [.182, -.007], [.186, -.004], [.182, -.001], [.118, .004], [.111, .012], [.104, .040], [.088, .085], [.066, .135], [.042, .185], [.020, .225], [.006, .243], [0, .245]], .075), cloth); part(box, lathe([[.1135, .008], [.1155, .012], [.1085, .038], [.1055, .040]], .075), band, [0, 0, 0], false); box.updateMatrixWorld = function (f) { THREE.Group.prototype.updateMatrixWorld.call(this, f); api.G.uHat.value.copy(this.matrixWorld).invert(); }; ready = true; }
  box.visible = kind === 'wizard'; api.G.uHatOn.value = box.visible ? 1 : 0; if (now !== hex) { now = hex; const c = parseInt(hex.slice(1), 16); band.uniforms.uCol.value.set(c >> 16, c >> 8 & 255, c & 255).divideScalar(255); }
}
