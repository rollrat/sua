// 파풀라투스: 메이플스토리의 보스를 본떠 작고 둥글게 새로 만든 팬 모델.  새싹 달린 파란 조종사가 자명종 로봇에 타고 있고, 바늘은 지금 시각을 가리킨다
import { api } from './app.js';
import { part, toon } from './acts.js';
const { THREE } = api, S = Math.sin, C = Math.cos, { clamp } = THREE.MathUtils, TAU = Math.PI * 2;
const G = (p, x, y, z) => { const g = new THREE.Group(); g.position.set(x, y, z); p.add(g); return g; }, ball = (x, y = x, z = x) => new THREE.SphereGeometry(1, 24, 16).scale(x, y, z), rod = (r, l) => new THREE.CapsuleGeometry(r, l, 5, 12);
const flat = (P, d) => new THREE.ExtrudeGeometry(new THREE.Shape(new THREE.SplineCurve(P.map(p => new THREE.Vector2(...p))).getPoints(28)), { depth: d, bevelEnabled: false, curveSegments: 6 });
let all, robot, pilot, sprout, mouth, hour, minute; const bells = [], fists = [], arms = [], eyes = [], leaves = [], e = { a: 0, v: 0, open: 0, up: 0 };
export function makePapu() {
  const root = new THREE.Group(), K = { r: toon('#d8353a'), d: toon('#a3242e'), y: toon('#f6b53f'), c: toon('#fbf1cf'), w: toon('#ffffff'), s: toon('#c9ced8'), g: toon('#59606e'), k: toon('#2b2a35'), b: toon('#4aa8e6'), l: toon('#7cc8f5'), t: toon('#2f86c9'), m: toon('#c8323e'), n: toon('#9cc63c'), p: toon('#ee5fa0') };
  all = G(root, 0, 0, 0); robot = G(all, 0, .062, 0);
  // 자명종: 빨간 몸통, 은색 테, 크림색 문자판
  part(robot, ball(.058, .055, .038), K.r); const ring = part(robot, new THREE.TorusGeometry(.0455, .0062, 12, 48), K.s, [0, 0, .0245]); ring.scale.y = .95; part(robot, ball(.044, .042, .012), K.c, [0, 0, .0290], false);
  for (const [x, y] of [[0, .034], [.036, .006], [-.036, .006]]) part(robot, ball(.0046, .0046, .0035), K.b, [x, y, .0368], false);
  hour = G(robot, 0, .007, .0415); part(hour, ball(.0050, .0100, .0012), K.b, [0, .0100, 0], false); minute = G(robot, 0, .007, .0428); part(minute, ball(.0038, .0145, .0012), K.t, [0, .0140, 0], false); part(robot, ball(.0052, .0052, .0032), K.g, [0, .007, .0432], false);
  // 입: 톱니가 난 문자판 아래쪽이 벌어진다
  mouth = G(robot, 0, -.0195, .0400); part(mouth, ball(.0260, .0125, .0030), K.k, [0, 0, 0], false); part(mouth, ball(.0135, .0060, .0020), K.m, [0, -.0055, .0022], false); for (const x of [-.0135, -.0045, .0045, .0135]) part(mouth, rod(.0024, .0030), K.l, [x, .0092 - Math.abs(x) * .16, .0024], false);
  for (const s of [1, -1]) {
    const b = G(robot, s * .037, .045, 0); b.rotation.z = -s * .72; part(b, rod(.0050, .010), K.y, [0, 0, 0]); const h = G(b, 0, .010, 0); part(h, new THREE.SphereGeometry(.0235, 22, 12, 0, TAU, 0, Math.PI / 2).scale(1, .86, 1), K.c); part(h, ball(.0236, .0030, .0236), K.y, [0, 0, 0], false); part(h, ball(.0045), K.y, [0, .0215, 0], false); bells.push([b, s]);
    part(all, ball(.0145, .0095, .0190), K.t, [s * .026, .0095, .006]);
    const f = G(all, s * .079, .052, .012); part(f, ball(.0185, .0180, .0180), K.r); part(f, ball(.0190, .0060, .0186), K.k, [0, .009, 0], false); for (const z of [-.009, 0, .009]) part(f, ball(.0070, .0062, .0056), K.d, [-s * .010, -.010, z + .003], false); fists.push([f, s]);
  }
  // 조종석과 조종사
  part(robot, ball(.031, .010, .026), K.g, [0, .053, 0]); part(robot, ball(.026, .033, .008), K.k, [0, .078, -.021]); part(robot, ball(.018, .0085, .0080), K.n, [0, .058, .0235]); part(robot, rod(.0014, .008), K.g, [-.010, .066, .0245], false); part(robot, ball(.0040), K.p, [-.010, .073, .0245], false); part(robot, ball(.0026), K.l, [.006, .0665, .0260], false); part(robot, ball(.0026), K.y, [.0115, .0655, .0245], false);
  pilot = G(robot, 0, .058, 0); const P = [[0, .0], [.0190, .0], [.0235, .012], [.0240, .026], [.0205, .042], [.0120, .0525], [0, .0560]].map(p => new THREE.Vector2(...p)); part(pilot, new THREE.LatheGeometry(new THREE.SplineCurve(P).getPoints(24).map(p => new THREE.Vector2(Math.max(0, p.x), p.y)).reverse().reverse(), 28), K.b);
  part(pilot, ball(.0150, .0170, .0060), K.l, [0, .0165, .0190], false);
  for (const s of [1, -1]) {
    const y = G(pilot, s * .0092, .0375, .0193); y.rotation.set(-.22, s * .42, 0); part(y, ball(.0058, .0076, .0022), K.k, [0, 0, 0], false); part(y, ball(.0047, .0064, .0022), K.w, [0, 0, .0008], false); const lid = part(y, new THREE.TorusGeometry(.0046, .0010, 8, 16, Math.PI), K.k, [0, 0, .0012], false); eyes.push([y, lid]);
    part(pilot, ball(.0040, .0022, .0014), K.p, [s * .0150, .0285, .0176], false).rotation.y = s * .7;
    const a = G(pilot, s * .0210, .0240, .003); part(a, rod(.0044, .013), K.b, [0, -.0085, 0]); arms.push([a, s]);
  }
  const lip = part(pilot, ball(.0044, .0056, .0020), K.m, [0, .0270, .0232], false); lip.userData.y = lip.position.y; pilot.userData.lip = lip;
  sprout = G(pilot, 0, .0545, 0); part(sprout, rod(.0017, .012), K.b, [0, .0065, 0]);
  for (const s of [1, -1]) { const l = G(sprout, 0, .0125, 0); part(l, ball(.0110, .0024, .0060), K.l, [s * .0105, 0, 0]); leaves.push([l, s]); }
  const curl = new THREE.CatmullRomCurve3([[0, 0], [.001, .007], [.005, .012], [.010, .012], [.0115, .008], [.0085, .0062]].map(([x, y]) => new THREE.Vector3(x, y + .012, 0))); part(sprout, new THREE.TubeGeometry(curl, 24, .0012, 6), K.t, [0, 0, 0], false);
  return root;
}
/* o: { st, dt, t, q(찌그러짐), air, step, dance, beat, sleep, pace } */
export function posePapu(o) {
  const { st, dt, t, q, air, sleep } = o, E = x => 1 - Math.exp(-dt * x), poked = st.act === 'spin', bell = poked || st.act === 'ring' ? S(clamp(st.t / 1.3, 0, 1) * Math.PI) ** .4 : 0, buzz = S(t * 75) * bell, walk = o.step || o.pace > .004, w = o.dance ? o.beat : t * 14, wave = st.act === 'wave';
  const d = new Date(), m = d.getMinutes() + d.getSeconds() / 60; minute.rotation.z = -m / 60 * TAU; hour.rotation.z = -(d.getHours() % 12 + m / 60) / 12 * TAU;
  all.rotation.y = .10 * S(t * .6) * (sleep ? 0 : 1); robot.scale.set(1 - q * .45, 1 + q * .8, 1 - q * .45); robot.position.set(buzz * .0016, .062 + (walk ? .003 * Math.abs(S(w)) : 0) - (sleep ? .003 : 0), 0); robot.rotation.set(sleep ? .05 : 0, 0, buzz * .035 + (walk ? .07 * S(w) : 0));
  for (const [b, s] of bells) b.rotation.z = -s * .72 + S(t * 75 + (s > 0 ? 0 : 2)) * .16 * bell;
  e.open += ((sleep ? .10 + .06 * S(t * 1.6) : bell ? .85 + .15 * S(t * 30) : air ? .95 : o.dance ? .30 + .30 * Math.abs(S(o.beat)) : .24) - e.open) * E(14); mouth.scale.set(.86 + e.open * .14, Math.max(.12, e.open), 1);
  // 주먹은 몸에 붙지 않고 떠 있다
  fists.forEach(([f, s], i) => { const lift = air ? .040 : bell ? .032 + .008 * S(t * 26 + i * 3) : o.dance ? .014 + .016 * S(o.beat * 2 + i * Math.PI) : wave && s > 0 ? .040 + .006 * S(st.t * 15) : 0, k = E(12), swing = walk && !o.dance ? .012 * S(w + i * Math.PI) : 0; f.position.x += (s * (.079 + (air ? .006 : 0) + (wave && s > 0 ? .008 * S(st.t * 15) : 0)) - f.position.x) * E(22); f.position.y += ((sleep ? .024 : .052) + lift + .004 * S(t * 2.2 + i * 1.3) * (sleep ? .3 : 1) - f.position.y) * k; f.position.z = .012 + swing; f.rotation.z = s * (lift * 9); });
  // 조종사: 떨어지면 자리에서 붕 뜨고, 새싹은 늦게 따라온다
  e.up += ((air ? .016 : bell ? .005 : 0) - e.up) * E(12); pilot.position.y = .058 + e.up + .0012 * S(t * 3) - (sleep ? .006 : 0); pilot.rotation.set(sleep ? .22 : 0, 0, (sleep ? .16 : .07 * S(t * 1.3)) + (o.dance ? .16 * S(o.beat) : 0)); pilot.scale.set(1 - q * .5, 1 + q * 1.2, 1 - q * .5);
  for (const [a, s] of arms) { const up = sleep ? .15 : air || bell ? 2.5 + .25 * S(t * 28 + s) : o.dance ? 1.6 + .8 * S(o.beat * 2 + (s > 0 ? 0 : Math.PI)) : wave && s < 0 ? 2.4 + .4 * S(st.t * 15) : .55; a.rotation.z += (s * up - a.rotation.z) * E(18); a.rotation.x = sleep || air || bell || o.dance ? 0 : -.75; }
  const aim = clamp(-st.v * .5 + (air ? .3 : 0), -.5, .7) + st.sq * 1.2; e.v += ((aim - e.a) * 150 - e.v * 9) * dt; e.a = clamp(e.a + e.v * dt, -.8, 1); sprout.rotation.z = (sleep ? .55 : .10 * S(t * 1.9)) + buzz * .3; for (const [l, s] of leaves) l.rotation.z = s * (.38 + e.a * .9 - (sleep ? .75 : 0) + .10 * S(t * 2.6 + s));
  const joy = poked || o.dance; for (const [g, lid] of eyes) { lid.visible = sleep || joy; g.children[0].visible = g.children[1].visible = !lid.visible; lid.rotation.z = sleep ? Math.PI : 0; g.scale.y = !lid.visible && st.blink < 0 ? .12 : 1; }
  const lip = pilot.userData.lip; lip.scale.set(sleep ? .5 : 1, sleep ? .35 : bell || air ? 1.25 : wave || o.dance ? 1 : .55, 1);
}
