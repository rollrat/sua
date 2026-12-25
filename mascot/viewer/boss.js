// 공장장의 도구: 렌치로 기계를 고치고(fixK), 점검표에 적는다(check)
import { api } from './app.js';
import { part, toon, props, DO, POSES, KIND, arm, handRot, fingers, turn } from './acts.js';
const { THREE } = api, V = (x, y, z) => new THREE.Vector3(x, y, z), box = (x, y, z) => new THREE.BoxGeometry(x, y, z), S = Math.sin, ease = k => k * k * (3 - 2 * k);
function makeWrench() {
  const g = new THREE.Group(), steel = toon('#c6ccd8'), grip = toon('#e2574c');
  part(g, box(.017, .120, .009), grip, [0, .000, 0]); part(g, box(.013, .070, .007), steel, [0, .092, 0]); part(g, new THREE.TorusGeometry(.021, .0072, 10, 28, 4.5).rotateZ(Math.PI / 2 + .89), steel, [0, .142, 0]); part(g, new THREE.TorusGeometry(.012, .0050, 10, 24), steel, [0, -.070, 0]);
  g.position.set(-.072, -.024, -.002); g.quaternion.setFromUnitVectors(V(0, 1, 0), V(-.42, -.05, .90).normalize()); return g;
}
function makeBoard() {
  const g = new THREE.Group(), wood = toon('#b98452'), paper = toon('#fffdf4'), steel = toon('#aeb4c0'), ink = toon('#5b6a88'), green = toon('#3fa06f'), pen = new THREE.Group();
  part(g, box(.150, .005, .205), wood); part(g, box(.132, .002, .176), paper, [0, .0036, .008], false); part(g, box(.050, .010, .016), steel, [0, .006, -.092]);
  for (let i = 0; i < 5; i++) { part(g, box(.012, .0012, .012), i < 3 ? green : ink, [-.050, .0050, -.058 + i * .029], false); part(g, box(.074 - i % 2 * .018, .0012, .005), ink, [.006 - i % 2 * .009, .0050, -.058 + i * .029], false); }
  part(pen, new THREE.CylinderGeometry(.0036, .0036, .095, 10), toon('#e2574c'), [0, .056, 0]); part(pen, new THREE.ConeGeometry(.0036, .010, 10).rotateX(Math.PI), ink, [0, .005, 0]); pen.rotation.set(.45, 0, -.50); g.add(pen); g.userData.pen = pen;
  g.position.set(.045, -.085, .245); g.rotation.set(.52, -.12, 0); api.bones.UpperChest.add(g); return g;
}
export function makeTools() { props.wrench = makeWrench(); api.bones.Hand_R.add(props.wrench); props.board = makeBoard(); }
export const tool = { tip: V(0, 0, 0), hit: false };         // 렌치 끝: 불꽃이 튀는 자리
KIND.fixK = 'wrench'; KIND.check = 'board'; POSES.push(['fixK', 'squat'], ['check', 'stand']);
DO.wrench = (t, w) => {          // 조였다 풀었다: 돌릴 때마다 몸이 살짝 실린다
  const c = t % 1.15 / 1.15, k = c < .38 ? ease(c / .38) : 1 - ease((c - .38) / .62), rest = t % 6 > 5.2 ? 1 : 0, a = (1 - rest) * k; tool.hit = !rest && c > .30 && c < .42;
  turn('Spine', -.03 + .05 * a, 0, 0, w); turn('Neck', .10, 0, .03 * S(t * .8), w); turn('Head', .08 + .04 * a, .06 * S(t * .6), 0, w);
  arm(false, V(-.095 + .030 * a, .545 - .075 * a, .400), handRot(false, V(-.20, .42 - .95 * a, .85), V(.95, .1, .2)), V(-1, -.5, -.1), w); fingers(false, [[.9, 1.1, .6], [1.1, 1.2, .7], [1.2, 1.2, .7], [1.2, 1.2, .7]], [.7, .4, .3], w);
  arm(true, V(.120, .505, .385), handRot(true, V(-.35, .15, .9), V(-.9, -.2, -.1)), V(1, -.6, -.1), w); fingers(true, [[.4, .6, .4], [.45, .6, .4], [.5, .65, .4], [.5, .7, .4]], [.4, .3, .2], w);
  props.wrench.updateWorldMatrix(true, false); tool.tip.set(0, .15, 0).applyMatrix4(props.wrench.matrixWorld);
};
DO.board = (t, w) => {          // 적다가, 고개를 들어 기계를 보고, 끄덕인다
  const g = props.board, up = ease(Math.max(0, Math.min(1, (t % 5 - 3.1) * 3))) * (1 - ease(Math.max(0, Math.min(1, (t % 5 - 4.6) * 3)))), wr = 1 - up, x = -.020 + .022 * S(t * 7) * wr, z = -.030 + .022 * (t % 5) / 3.1 * wr; g.userData.pen.position.set(x, .006 + .02 * up, z);
  turn('Neck', .16 * wr, -.02, 0, w); turn('Head', .22 * wr + .07 * up * S(t * 6), -.04 + .10 * up, .03 * S(t * .7), w);
  g.updateWorldMatrix(true, true); const m = g.matrixWorld, q = g.getWorldQuaternion(new THREE.Quaternion()), d = (x, y, z) => V(x, y, z).applyQuaternion(q).normalize();
  { const f = d(-.75, .02, -.55), p = d(0, 1, 0), c = V(.060, -.010, .060).applyMatrix4(m); arm(true, c.addScaledVector(f, -.085).addScaledVector(p, -.040), handRot(true, f, p), V(.8, -1, -.3), w); fingers(true, [[.10, .15, .1], [.10, .15, .1], [.12, .15, .1], [.15, .2, .1]], [.1, .1, .1], w); }
  { const f = d(.55, -.30, -.62), p = d(.35, -.75, .35), c = V(x - .022, .040 + .02 * up, z + .028).applyMatrix4(m); arm(false, c.addScaledVector(f, -.110), handRot(false, f, p), V(-1, -.9, -.1), w); fingers(false, [[.6, .7, .3], [.7, .8, .4], [.95, 1.0, .6], [1.1, 1.1, .7]], [.55, .45, .3], w); }
};
