// 머리 위에 올라탄 친구: Clawd(치수는 도트 한 칸 u 단위)와 도마뱀 강아지(doggo.js), 파풀라투스(papu.js), 페리스·턱스·고퍼(pals.js).  통통거리고, 두리번거리고, 노래가 나오면 춤춘다
import { api } from './app.js';
import { part, toon, ink, music } from './acts.js';
import { makeDoggo, poseDoggo } from './doggo.js';
import { makePapu, posePapu } from './papu.js';
import { makeFerris, poseFerris, makeTux, poseTux, makeGopher, poseGopher } from './pals.js';
const { THREE } = api, clamp = THREE.MathUtils.clamp, S = Math.sin, u = .0125, rand = (a, b) => a + Math.random() * (b - a), box = (x, y, z) => new THREE.BoxGeometry(x * u, y * u, z * u);
const block = (g, x, y, z, mat, p) => {               // 상자는 모서리 법선이 갈라져 외곽선이 끊긴다: 외곽선만 대각선 법선으로 부풀린다
  part(g, box(x, y, z), mat, p, false); const o = box(x, y, z), P = o.attributes.position, N = o.attributes.normal; for (let i = 0; i < P.count; i++) N.setXYZ(i, Math.sign(P.getX(i)), Math.sign(P.getY(i)), Math.sign(P.getZ(i))); const m = new THREE.Mesh(o, ink); m.position.set(...p); m.frustumCulled = false; m.renderOrder = 3.5; g.add(m); api.outlines.push(m);
};
const roots = {}; let root = null, kind = '', body, eyes = [], legs = [], arms = []; const at = new THREE.Vector3(), fwd = new THREE.Vector3(), st = { y: 0, v: 0, head: null, hv: 0, sq: 0, sqv: 0, act: '', t: 0, wait: 2, yaw: 0, yawT: 0, x: 0, blink: 3, walk: 0, spin: 0, amp: 0, ph: 0, jig: 0 };
export const rider = st;
// 모자마다 앉는 자리: [x, y, z, 크기]
const SEATS = { none: [0, .226, -.004, 1], santa: [.034, .338, -.012, .82], night: [.034, .338, -.012, .82], helmet: [0.000, 0.267, -0.004, 0.92], wizard: [-.150, .172, .060, .62], beret: [0.017, 0.232, -0.012, 0.95], pom: [0.000, 0.323, -0.030, 0.78], cap: [0.000, 0.267, -0.004, 0.92], capback: [0.000, 0.267, -0.004, 0.92], bucket: [0.000, 0.250, -0.004, 0.95], bear: [0.000, 0.267, -0.004, 0.78], bunny: [0.000, 0.266, 0.010, 0.55], straw: [0.000, 0.255, -0.004, 0.95], rainhat: [0.000, 0.264, -0.004, 0.92], starhat: [-.128, .186, .050, .62], scout: [0, .226, -.004, 1], foxmask: [-.020, .226, -.004, .92] };
function makeClawd() {
  const root = new THREE.Group(); body = new THREE.Group(); root.add(body); const skin = toon('#d97757'), dark = toon('#241a18');
  block(body, 11, 6.6, 7, skin, [0, 5.3 * u, 0]);
  for (const s of [1, -1]) {
    const a = new THREE.Group(); a.position.set(s * 5.2 * u, 5 * u, 0); body.add(a); block(a, 2.4, 2, 3, skin, [s * 1.2 * u, 0, 0]); arms.push([a, s]); const e = part(body, box(1.15, 2.3, .4), dark, [s * 3 * u, 6 * u, 3.5 * u], false); eyes.push(e);
    for (const x of [4.4, 2.2]) for (const z of [2]) { const l = new THREE.Group(); l.position.set(s * x * u, 2.2 * u, z * u * .5); root.add(l); block(l, 1.2, 2.6, 2.6, skin, [0, -1.1 * u, 0]); legs.push(l); }
  }
  return root;
}
const MAKE = { clawd: makeClawd, doggo: makeDoggo, papu: makePapu, ferris: makeFerris, tux: makeTux, gopher: makeGopher }, POSE = { doggo: poseDoggo, papu: posePapu, ferris: poseFerris, tux: poseTux, gopher: poseGopher }, TRICKS = { clawd: ['wave', 'hop'], doggo: ['lick', 'shake'], papu: ['wave', 'ring'], ferris: ['snap', 'wave'], tux: ['wave', 'slide'], gopher: ['hide', 'wave'] }, JOY = { clawd: .7, doggo: 1.5, papu: 1.4, ferris: 1.2, tux: 1.3, gopher: 1.3 }, TALL = { clawd: .13, doggo: .16, papu: .205, ferris: .09, tux: .145, gopher: .14 }, own = k => Object.prototype.hasOwnProperty.call(MAKE, k);
export function ride(k) {
  if (!own(k)) k = ''; if (k === kind) return; if (root) root.visible = false; kind = k; root = null; if (!k) return;
  if (!roots[k]) api.bones.Head.add(roots[k] = MAKE[k]()); root = roots[k]; root.visible = true; st.y = .10; st.v = 0; st.head = null; st.act = ''; st.wait = 1.5;
}
export function hop(v = .75) { st.v = v; st.act = 'spin'; st.t = 0; }
export const height = () => TALL[kind] || 0;
export function overRider(x, y, px) { if (!root?.visible) return false; root.getWorldPosition(at); const h = TALL[kind] / 2; at.y += h; at.project(api.camera); return Math.abs((at.x + 1) / 2 * innerWidth - x) < px * .095 && Math.abs((1 - at.y) / 2 * innerHeight - y) < px * (h + .01); }
/* s: { dt, hat, sleep, view(카메라 방향), vy(창의 속도 m/s, 아래가 +), side(커서가 있는 쪽 라디안), pace: [초당 걸음, 튀는 높이(m)] } */
export function live(s) {
  if (!root?.visible) return; const dt = Math.max(.001, s.dt), t = performance.now() / 1000, [X, Y, Zz, size] = SEATS[s.hat] || SEATS.none;
  // 머리가 갑자기 내려가면 몸이 뜨고, 다시 내려앉으면서 찌그러진다
  api.bones.Head.getWorldPosition(at); if (st.head === null) { st.head = at.y; st.hv = 0; } const hv0 = st.hv, raw = clamp((at.y - st.head) / dt - s.vy, -9, 9); st.head = at.y; st.hv += (raw - st.hv) * (1 - Math.exp(-dt * 25));
  st.v += -4.2 * dt - clamp(st.hv - hv0, -.6, .6) * .55; st.y += st.v * dt; if (st.y < 0) { if (st.v < -.12) st.sqv -= Math.min(6, -st.v * 7); st.v = st.v < -.35 ? -st.v * .28 : 0; st.y = 0; } if (st.y > .13) { st.y = .13; st.v = Math.min(0, st.v); } const air = st.y > .012;
  st.sqv += (-260 * st.sq - 17 * st.sqv) * dt; st.sq = clamp(st.sq + st.sqv * dt, -.35, .25);
  // 혼자 노는 동작
  st.t += dt; const dance = music.on && !s.sleep, beat = t * (music.bpm || 100) / 60 * Math.PI; if (s.sleep) st.act = ''; else if (!st.act && (st.wait -= dt) <= 0) { const r = Math.random(); st.t = 0; st.act = r < .30 ? 'look' : r < .52 ? 'walk' : r < .80 ? TRICKS[kind][0] : r < .91 ? TRICKS[kind][1] : 'hop'; if (st.act === 'hop') st.v = .55; if (st.act === 'walk') st.walk = st.x > 0 ? -.018 : .018; if (st.act === 'look') st.yawT = rand(.4, .9) * (Math.random() < .5 ? -1 : 1); }
  const long = { look: 1.6, walk: 1.1, wave: 1.5, lick: 1.7, shake: .9, ring: 1.3, snap: 1.6, slide: 2.1, hide: 2.5, hop: .7, spin: JOY[kind] }[st.act]; if (st.act && st.t > long) { st.act = ''; st.wait = rand(1.2, 4); st.yawT = 0; }
  const f3 = fwd.set(0, 0, 1).transformDirection(api.bones.Head.matrixWorld), front = clamp(Math.atan2(S(s.view - Math.atan2(f3.x, f3.z)), Math.cos(s.view - Math.atan2(f3.x, f3.z))), -1.1, 1.1);          // 수아가 고개를 돌려도 되도록 화면 쪽을 본다
  if (st.act !== 'look') st.yawT = s.sleep ? 0 : front + clamp(s.side, -.4, .4) * .7; else if (st.t < dt * 1.5) st.yawT += front; st.yaw += (st.yawT - st.yaw) * (1 - Math.exp(-dt * 7)); const step = st.act === 'walk' || dance; if (st.act === 'walk') st.x += (st.walk - st.x) * (1 - Math.exp(-dt * 3.5)); if ((st.blink -= dt) < -.13) st.blink = rand(1.8, 5);
  const land = st.amp > .002 ? -.10 * (1 - Math.abs(S(st.ph))) ** 3 * Math.min(1, st.amp / .012) : 0, breath = .018 * S(t * (s.sleep ? 1.6 : 3.1)), q = clamp(st.sq + breath + land, -.35, .25), hop1 = (st.amp += ((s.pace?.[1] || 0) - st.amp) * (1 - Math.exp(-dt * 8)), st.ph += dt * (s.pace?.[0] || 0) * Math.PI, Math.abs(S(st.ph))), jig = st.jig = Math.max(dance ? Math.abs(S(beat)) * .014 : 0, hop1 * st.amp), turn = kind === 'clawd' && st.act === 'spin' ? clamp(st.t / .5, 0, 1) : 0;
  root.scale.setScalar(size); root.position.set(X + st.x * size, Y + (st.y + jig) * size, Zz); root.rotation.set(0, st.yaw + turn * turn * (3 - 2 * turn) * 2 * Math.PI, dance ? .16 * S(beat) : step ? .06 * S(t * 16) : 0);
  if (POSE[kind]) return POSE[kind]({ st, dt, t, q, air, step, dance, beat, sleep: s.sleep, pace: st.amp });
  body.scale.set(1 - q * .55, 1 + q, 1 - q * .55); body.position.y = -(1.2 * u) * Math.max(0, -q) * 2;
  legs.forEach((l, i) => { l.rotation.set(air ? .35 * S(t * 24 + i) : step ? .45 * S((dance ? beat * 2 : t * 16) + (i % 2) * Math.PI) : 0, 0, 0); l.scale.y = clamp(1 + q * 1.4, .5, 1.2); });
  for (const [a, k] of arms) { const up = air ? .95 : dance ? .5 + .5 * S(beat * 2 + (k > 0 ? 0 : Math.PI)) : st.act === 'wave' && k > 0 ? .75 + .45 * S(st.t * 17) : 0; a.rotation.z += (k * up - a.rotation.z) * (1 - Math.exp(-dt * 20)); }
  const shut = s.sleep ? .14 : st.blink < 0 ? .12 : air ? 1.15 : 1; for (const e of eyes) e.scale.y = shut;
}
