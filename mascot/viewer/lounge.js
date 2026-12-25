// 쉬는 몸짓: 기지개(서서, 앉아서, 무릎 꿇고)와 창 윗변에 엎드려 턱 괴기
import { api } from './app.js';
import { DO, POSES, KIND, extra, look, turn, arm, handRot, fingers, seat, SEAT, music, clock } from './acts.js';
import * as fits from './outfits.js';
const { THREE, state } = api, V = (x, y, z) => new THREE.Vector3(x, y, z), clamp = THREE.MathUtils.clamp, S = Math.sin, ease = k => (k = clamp(k, 0, 1), k * k * (3 - 2 * k)), mix = (a, b, k) => a + (b - a) * k;
let mine = null; const mouth = o => { state.target = mine = o; }; extra.push(() => { if (mine && !/^(yawn|prone)$/.test(KIND[state.pose])) { if (state.target === mine) state.target = {}; mine = null; } });          // 끝나면 표정을 돌려놓는다

// ---------------------------------------------------------------- 기지개: 깍지를 껴서 머리 위로 쭉 민다.  모자나 머리 위 친구가 있으면 두 팔을 벌려 편다
export const YAWN = 5.6;
for (const [id, base] of [['yawn', 'stand'], ['yawnS', 'sit'], ['yawnK', 'kneel']]) { KIND[id] = 'yawn'; POSES.push([id, base]); }
DO.yawn = (t, w) => {
  const B = api.bones, U = B.UpperChest, wide = fits.look.hat !== 'none' || fits.look.rider !== 'none', stand = state.pose === 'yawn', up = ease((t - .55) / 1.15), end = ease((t - 3.75) / .75), k = up * (1 - end), hug = ease((t - .10) / .55) * (1 - end), full = ease((t - 1.5) / .7) * (1 - ease((t - 3.55) / .35)), shake = full * .006 * S(t * 34) * ease((t - 2.6) / .5), side = full * S((t - 1.9) * 1.75);
  // 발돋움: 발볼은 제자리에 두고 뒤꿈치만 든다
  if (stand) { const a = .52 * full; for (const s of ['_L', '_R']) { turn('Foot' + s, a, 0, 0, w); B['Toes' + s]?.quaternion.premultiply(new THREE.Quaternion().setFromEuler(new THREE.Euler(-a * w, 0, 0))); } const p = B.Toes_L.position, z = Math.hypot(p.x, p.z), y = Math.abs(p.y); B.Hips.position.y += (z * S(a) - y * (1 - Math.cos(a))) * w; }
  turn('Spine', -.05 * k + .05 * end * (1 - ease((t - 4.6) / .8)), 0, .10 * side, w); turn('Chest', -.10 * k, 0, .09 * side + shake, w); turn('Neck', -.10 * k + .07 * hug * (1 - up), 0, .05 * side, w); turn('Head', -.17 * k + .08 * hug * (1 - up) + .10 * end * (1 - ease((t - 4.5) / .9)), 0, .06 * side, w); B.Hips.updateWorldMatrix(true, true);
  const m = U.matrixWorld, d = (x, y, z) => V(x, y, z).transformDirection(m), arc = S(Math.PI * k);
  for (const L of [true, false]) { const s = L ? 1 : -1; if (wide) {
      arm(L, V(s * mix(.10, .40, k), mix(-.05, .235, k) + shake, mix(.20, -.02, k) + .06 * arc).applyMatrix4(m), handRot(L, d(s * mix(-.5, .75, k), mix(.8, .85, k), mix(.35, .05, k)), d(-s * .25, mix(-.2, .1, k), mix(-.6, 1, k))), V(s, mix(-1, -.45, k), mix(-.1, -.6, k)), w * hug); const c = .55 + .75 * k; fingers(L, [[c, c * 1.1, .7], [c, c * 1.1, .7], [c, c * 1.1, .7], [c, c * 1.1, .7]], [.6, .5, .4], w * hug);
    } else {
      arm(L, V(s * mix(.070, .072, k), mix(-.075, .50, k), mix(.215, .015, k) + .15 * arc).applyMatrix4(m), handRot(L, d(-s, mix(.10, .16, k), mix(.10, .0, k)), d(s * .05, mix(-.15, 1, ease(k * 1.6)), mix(-1, -.05, ease(k * 1.6)) + .5 * arc)), V(s, mix(-.8, .10, k), mix(-.2, -.35, k)), w * hug); fingers(L, [[.42, .30, .10], [.44, .32, .10], [.46, .34, .12], [.48, .36, .12]], [.30, .2, .1], w * hug, .10);
    } }
  if (w > .4) mouth(full > .25 ? { aa: .72 * full, blink: 1 } : end > .3 ? { happy: .8 } : hug > .3 ? { squint: .6 } : {});
};

// ---------------------------------------------------------------- 엎드려 턱 괴기: 팔꿈치를 창 윗변에 대고, 다리는 뒤로 들어 까딱인다
const DOWN = .10;                                          // 카메라가 조금 위에서 보므로, 뒤로 갈수록 낮춰야 몸이 창 윗변에 붙어 보인다
export const PRONE = { hip: .080, z: -.315, view: .5 };
KIND.proneF = 'prone'; export function makeProne() {
  const K = api.clips.idle.keys[0], q = (x, y, z) => new THREE.Quaternion().setFromEuler(new THREE.Euler(x, y, z)), rot = {}; for (const n in K.rot) rot[n] = K.rot[n].clone(); rot.Hips = q(Math.PI / 2 - DOWN, 0, 0); rot.Spine = q(-.20, 0, 0); rot.Chest = q(-.25, 0, 0); rot.UpperChest = q(-.20, 0, 0); rot.Neck = q(-.38, 0, 0); rot.Head = q(-.34, 0, 0);
  for (const [s, k] of [['_L', 1], ['_R', -1]]) { rot['UpperLeg' + s] = q(.02, 0, k * .05); rot['LowerLeg' + s] = q(1.45, 0, 0); rot['Foot' + s] = q(.55, 0, 0); rot['UpperArm' + s] = q(0, -k * 1.35, -k * .35); rot['LowerArm' + s] = q(0, -k * 2.1, 0); rot['Shoulder' + s] = q(0, 0, k * .12); }
  api.clips.proneF = { id: 'proneF', loop: false, dur: 0, keys: [{ t: 0, hips: V(0, SEAT + PRONE.hip + DOWN * PRONE.z - .88, PRONE.z), rot }] };
}
DO.prone = (t, w, dt) => {
  const B = api.bones, beat = music.on, tap = beat ? (clock + .5) * Math.PI : t * 2.3, slow = beat ? S(clock * Math.PI / 2) : 0, dn = beat ? .5 + .5 * Math.cos(clock * 2 * Math.PI) : 0;
  const cross = ease((S(t * .21) - .1) * 3), a = .34 * S(tap), c = .34 * S(tap + Math.PI * (1 - cross)); turn('LowerLeg_L', a * (1 - .5 * cross), 0, 0, 1); turn('LowerLeg_R', c * (1 - .5 * cross) - .16 * cross, 0, 0, 1); for (const [s, k] of [['_L', 1], ['_R', -1]]) { turn('UpperLeg' + s, 0, 0, -k * .10 * cross, 1); turn('Foot' + s, .22 * S(tap * .5 + k), 0, 0, 1); }
  const tilt = beat ? .13 * slow : .10 * S(t * .43) + .05 * S(t * 1.1); if (beat) { turn('Chest', 0, 0, .035 * slow, w); turn('Neck', .05 * dn, 0, 0, w); } turn('Neck', look.y * .22, look.x * .30, tilt * .4, w); turn('Head', look.y * .25, look.x * .36, tilt * .6, w); B.Hips.updateWorldMatrix(true, true);
  const H = B.Head.matrixWorld, d = (x, y, z) => V(x, y, z).transformDirection(H);          // 손바닥으로 턱과 볼을 받친다
  for (const L of [true, false]) { const s = L ? 1 : -1; arm(L, V(s * .058, -.072, .050).applyMatrix4(H), handRot(L, d(s * .30, .92, -.12), d(-s * .72, .30, -.42)), V(s * .42, -1, .30), 1); fingers(L, [[.30, .40, .25], [.34, .45, .3], [.42, .52, .3], [.50, .58, .35]], [.25, .1, 0], 1, .08); }
};
let was = '', hop = 9; extra.push(dt => {          // 엎드릴 때와 일어나 앉을 때는 폴짝 뛰어서 다리가 창을 뚫고 지나가 보이지 않게 한다
  const p = state.pose; if (p !== was) { if (p === 'proneF' || was === 'proneF' && /S$|E$/.test(p)) hop = 0; was = p; } if (hop >= .62) return; hop += dt; api.bones.Hips.position.y += .24 * S(Math.PI * Math.min(1, hop / .62)); api.bones.Hips.updateWorldMatrix(true, true);
});
