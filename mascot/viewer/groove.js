// 그루브: 노래의 '쿵'에 맞춰 몸을 탄다.  서서 타는 동작(세기 3단계)과, 앉거나 책을 읽는 등 다른 자세에 얹는 까딱임
import { api } from './app.js';
import { DO, POSES, KIND, extra, under, look, turn, arm, handRot, fingers, music, clock } from './acts.js';
import * as fits from './outfits.js';
const { THREE, state } = api, V = (x, y, z) => new THREE.Vector3(x, y, z), clamp = THREE.MathUtils.clamp, S = Math.sin, C = Math.cos, PI = Math.PI, ease = k => (k = clamp(k, 0, 1), k * k * (3 - 2 * k)), mix = (a, b, k) => a + (b - a) * k;
export const groove = { force: null, level: 1, w: [0, 1, 0], hop: 0 };          // level: 0 잔잔, 1 보통, 2 신남.  force: 시험용
KIND.groove = 'groove'; POSES.push(['groove', 'stand']);

const wrap = c => c - Math.floor(c), dip = c => .5 + .5 * C(2 * PI * wrap(c) ** .85);          // 박자에 가장 낮고, 천천히 올라온다
let still = 1, amt = 0, mine = null; const mouth = o => { state.target = mine = o; };
extra.push(() => { if (mine && KIND[state.pose] !== 'groove') { if (state.target === mine) state.target = {}; mine = null; } });

// 다리 IK: 발을 바닥의 정한 자리에 두고 무릎은 앞으로 굽힌다
const M = new THREE.Matrix4(), q1 = new THREE.Quaternion(), q2 = new THREE.Quaternion(), qp = new THREE.Quaternion();
const aim = (q, dir, fwd) => { const y = dir.clone().negate(), z = fwd.clone().addScaledVector(y, -fwd.dot(y)).normalize(); return q.setFromRotationMatrix(M.makeBasis(V().crossVectors(y, z), y, z)); };
export function leg(s, ankle, yaw, point, w) {
  const B = api.bones, U = B['UpperLeg' + s], L = B['LowerLeg' + s], F = B['Foot' + s], a = L.position.length(), b = F.position.length(), h = U.getWorldPosition(V()), D = ankle.clone().sub(h), d = clamp(D.length(), .1, a + b - .0015); D.normalize();
  const x = (a * a - b * b + d * d) / (2 * d), y = Math.sqrt(Math.max(0, a * a - x * x)), f = V(S(yaw), 0, C(yaw)), n = f.clone().addScaledVector(D, -f.dot(D)).normalize(), k = D.clone().multiplyScalar(x).addScaledVector(n, y), up = k.clone().normalize(), lo = D.clone().multiplyScalar(d).sub(k).normalize();
  aim(q1, up, f); aim(q2, lo, f); U.parent.getWorldQuaternion(qp); U.quaternion.slerp(qp.invert().multiply(q1), w); L.quaternion.slerp(q1.clone().invert().multiply(q2), w); F.quaternion.slerp(q2.clone().invert().multiply(new THREE.Quaternion().setFromEuler(new THREE.Euler(point, yaw, 0, 'YXZ'))), w); U.updateWorldMatrix(false, true);
}
// 투스텝: 네 박에 한 번 오른쪽, 왼쪽.  [옆 위치, 든 높이]
const OUT = .150, IN = .115, step = (c, s) => { const e = (c % 4 + 4) % 4, a = ease((e - 2.42) / .58), b = ease((e - 3.42) / .58); return [s * mix(mix(OUT, -IN, a), OUT, b), .050 * S(PI * a) + .055 * S(PI * b), a * (1 - b)]; };

const demo = c => [1, 1, 2, 1, 0, 1, 2, 2][Math.floor(c / 16) % 8];          // 노래 없이 골랐을 때는 세기를 돌아가며 보여 준다
DO.groove = (t, w, dt) => {
  const B = api.bones, c = clock, W = groove.w, lv = groove.level = groove.force ?? (music.on ? music.level : demo(c)), f = dt ? 1 - Math.exp(-dt * 2.6) : 1; for (let i = 0; i < 3; i++) W[i] += ((i === lv ? 1 : 0) - W[i]) * f;
  still += ((music.on && music.hush ? .12 : 1) - still) * (dt ? 1 - Math.exp(-dt * 5) : 1); const g = still, burst = lv === 2 && (groove.force !== null ? groove.jump : music.on ? performance.now() < music.drop : Math.floor(c / 8) % 2 === 1); groove.hop += ((burst ? 1 : 0) - groove.hop) * (dt ? 1 - Math.exp(-dt * 6) : 1);
  const [a, b, h] = W, j = groove.hop * h * g, d = dip(c), slow = S(PI * c / 2), side = -C(PI * (c - .5) / 2), air = Math.abs(S(PI * c)) ** 1.2 * .105 * j, wide = fits.look.hat !== 'none' ? .07 : 0;
  const feet = ['_L', '_R'].map(s => B['Foot' + s].getWorldPosition(V())), drop = (a * .010 + b * .030 + h * mix(.052, .030, j)) * d * g + .012 * b + .018 * h;
  // 골반: 박자에 내려가고, 무게를 디딘 발 쪽으로 옮긴다.  오른쪽(-x)으로 먼저 간다
  B.Hips.position.x += (a * .022 * slow + b * .072 * side + h * .030 * slow) * g * w; B.Hips.position.y += (air - drop) * w; turn('Hips', .02 * h * d, (.05 * b * side + .09 * h * slow) * g, -(a * .030 * slow + b * .028 * side + h * .030 * slow) * g, w);
  turn('Spine', (.015 * b + .05 * h) * d * g, -.05 * b * side * g, (a * .045 * slow + b * .030 * side) * g, w); turn('Chest', (.02 * b + .05 * h) * d * g, (.07 * b * S(PI * c) + .06 * h * slow) * g, (.030 * a * slow + .045 * b * S(PI * c) + .05 * h * slow) * g, w);
  for (const [s, k] of [['_L', 1], ['_R', -1]]) turn('Shoulder' + s, 0, 0, k * (.09 * b * (k > 0 ? dip(c / 2) : dip(c / 2 + .5)) + .10 * h * (1 - d)) * g, w);
  const nod = (a * .05 + b * .13 + h * .17) * (d - .35) * g, eye = 1 - .75 * a; turn('Neck', nod * .5 + look.y * .2 * eye + .05 * a, look.x * .22 * eye, .03 * slow * a, w); turn('Head', nod * .7 + look.y * .25 * eye + .05 * a - .06 * h, look.x * .30 * eye, (.085 * a * slow + .055 * b * side + .05 * h * slow) * g, w); B.Hips.updateWorldMatrix(true, true);
  [['_L', 1], ['_R', -1]].forEach(([s, k], i) => { const p = feet[i], [x, y, tap] = step(c + (k > 0 ? 2 : 0), k), heel = h * (1 - j) * .30 * (k > 0 ? dip(c / 2) : dip(c / 2 + .5)) * g; leg(s, V(p.x + b * g * (x - k * .02) + h * k * .055, p.y + b * g * y + b * g * tap * .010 + air + heel * .11, p.z + .012 * b * tap), k * mix(.10, .20, h), b * g * tap * .16 + heel + j * .55 * Math.min(1, air / .05), w); });
  // 손
  const m = B.UpperChest.matrixWorld, at = (x, y, z) => V(x, y, z).applyMatrix4(m), dir = (x, y, z) => V(x, y, z).transformDirection(m), HM = B.Head.matrixWorld;
  for (const L of [true, false]) { const s = L ? 1 : -1, ph = L ? 0 : .5, sw = S(PI * c + (L ? 0 : PI)) * g, e = ((c + (L ? 2 : 0)) % 4 + 4) % 4, click = Math.exp(-(((e - 1) / .16) ** 2)) * b * g, load = ease((e - .3) / .4) * (e < 1 ? 1 : 0) * b;          // 발을 모으는 박에 그쪽 손가락을 튕긴다
    const p1 = at(s * (.235 + .03 * click), -.135 + .050 * sw + .055 * click, .150 + .045 * sw), up = .5 + .5 * C(2 * PI * (c / 2 + ph)), p2 = at(s * (.235 + wide + .03 * up), .235 + .085 * mix(up, 1 - d, .45) * g + .05 * j, .075), p0 = L ? at(.205, -.33, .055) : V(-.150, -.020, .045).applyMatrix4(HM), P = p0.multiplyScalar(a).addScaledVector(p1, b).addScaledVector(p2, h).divideScalar(a + b + h);
    const F0 = L ? dir(.10, -1, .12) : V(.10, .90, -.40).transformDirection(HM), N0 = L ? dir(-1, -.1, 0) : V(1, -.05, -.05).transformDirection(HM), F = F0.multiplyScalar(a).addScaledVector(dir(-s * .15, .55 + .2 * click, .80), b).addScaledVector(dir(-s * .12, 1, .10), h), N = N0.multiplyScalar(a).addScaledVector(dir(-s * .92, .10, .15), b).addScaledVector(dir(-s * .30, 0, .95), h);
    arm(L, P, handRot(L, F, N), V(s * mix(.75, 1, h), mix(-1, -.55, h), mix(L ? -.45 : mix(-.45, .55, a), -.25, h)), w);
    const o = L ? .30 : .16, i1 = .55 - .15 * load, m1 = mix(.62, 1.25, Math.max(click, 0)) + .1 * load, z = h * .75, q = (r, u, v) => a * r + b * u + h * v; fingers(L, [[q(o, i1, .10), q(o, .5, .12), .2], [q(o * 1.1, m1, 1.15), q(o, .8, 1.2), .5], [q(o * 1.2, 1.15, 1.15), q(o * 1.1, 1.2, 1.2), .6], [q(o * 1.3, 1.15, z * 1.6), q(o * 1.1, 1.2, 1.25), .6]], [q(.12, .55 + .25 * load, .65), q(.1, .35, .45), .2], w); }
  if (w > .4) mouth(a > .55 ? { blink: 1, smile: .5 } : h > .55 ? { happy: .55, aa: .22 + .25 * j } : { happy: .30, smile: .4 });
};

// ---------------------------------------------------------------- 하던 일을 멈추지 않고 얹는 까딱임.  손을 놓기 전에 더하므로 손은 소품에서 떨어지지 않는다
const HOW = { sit: 1, crouch: .9, phone: .7, sleep: 0, guitar: 0, piano: .35, ocarina: .5, recorder: .5, electric: 0, harp: .3, baton: 0, yawn: 0, groove: 0, wand: 0, broom: .4, prone: 0, fish: .7, pad: .7, book: .7, study: .6, laptop: .8, burger: .5 }, how = k => HOW[k] ?? 0;
export const nodding = () => amt;
under.push((kind, w, dt) => {
  const k = amt * w * how(kind); if (k < .01) return; const c = clock, d = dip(c), slow = S(PI * c / 2), up = .7 + .3 * music.level;
  turn('Spine', 0, 0, .020 * slow, k); turn('Chest', .018 * d * up, 0, .028 * slow, k); turn('Neck', .045 * (d - .4) * up, 0, .020 * slow, k); turn('Head', .075 * (d - .4) * up, 0, .045 * slow, k);
  if (kind === 'sit') { const p = dip(c), L = c / 2; for (const [s, o] of [['_L', 0], ['_R', .5]]) turn('LowerLeg' + s, -.20 * dip(L + o) * up, 0, 0, k); turn('Shoulder_L', 0, 0, .06 * dip(L) * up, k); turn('Shoulder_R', 0, 0, -.06 * dip(L + .5) * up, k);          // 다리는 번갈아, 손끝은 박자마다 톡톡
    const lift = (1 - p) * .30; for (const [s, q] of [['_L', 1], ['_R', -1]]) for (const n of ['Index', 'Middle', 'Ring']) api.bones[n + '1' + s]?.quaternion.multiply(new THREE.Quaternion().setFromEuler(new THREE.Euler(0, 0, q * lift * k))); }
});
extra.push(dt => {
  amt += ((music.on && !music.hush ? 1 : music.on ? .1 : 0) - amt) * (1 - Math.exp(-dt * 2.5));
  if (state.pose !== 'idle' || amt < .01) return; const c = clock, d = dip(c), slow = S(PI * c / 2), k = amt; turn('Head', .10 * (d - .3), 0, .05 * slow, k); turn('Neck', .04 * (d - .3), 0, 0, k); turn('Chest', .012 * d, 0, .020 * slow, k);
});
