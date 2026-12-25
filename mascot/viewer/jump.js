// 들리고, 뛰고, 떨어지고, 착지하는 몸짓.  정해진 자세 하나가 아니라 속도와 상황에 맞춰 관절을 매번 계산한다
import { api } from './app.js';
import { POSES, KIND, extra, turn, look } from './acts.js';
const { THREE } = api, clamp = THREE.MathUtils.clamp, S = Math.sin, V = (x, y, z) => new THREE.Vector3(x, y, z), Z = V(0, 0, 1), Q = new THREE.Quaternion(), P = V(0, 0, 0);
POSES.push(['air', 'stand']); KIND.air = 'air';
// phase: '' | held(들림) | ready(뛰기 전 웅크림) | up(오름) | fall(떨어짐) | land(착지).  vx, vy: 창의 속도(m/s, 아래가 +), hit: 부딪힌 속도, py: 잡힌 높이(m)
export const motion = { phase: '', vx: 0, vy: 0, hit: 0, py: 1.25, t: 0 };
const TO = { //  crouch  왼다리 오른다리 팔벌림 팔앞 팔꿈치 발끝 숙임 고개
  '': [0, 0, 0, 0, 0, 0, 0, 0, 0], held: [0, .20, .08, .30, .06, .40, .55, .04, -.04], ready: [.64, 0, 0, .12, -.75, .25, 0, .34, -.30], up: [0, .10, .42, .42, .85, .45, .75, .04, -.14], fall: [0, .85, .30, 1.25, .25, .40, .35, .10, .10], land: [0, 0, 0, .34, .25, .45, 0, 0, 0]
}, RATE = { '': 7, held: 7, ready: 17, up: 15, fall: 6, land: 18 };
const cur = TO[''].slice(); let last = '', th = 0, om = 0, lag = 0, v0 = 0;
extra.push(dt => {
  const b = api.bones, m = motion; if (m.phase !== last) { last = m.phase; m.t = 0; } m.t += dt; const t = m.t, to = TO[m.phase].slice();
  if (m.phase === 'held') { const k = .30 * Math.exp(-t * .45) + .05; to[1] += k * (1 + S(t * 6.5)) * .5; to[2] += k * (1 - S(t * 6.5)) * .5; }          // 처음엔 발버둥, 점점 얌전해진다
  if (m.phase === 'fall') { const k = clamp(m.vy / 5, .25, 1); to[3] = .50 + 1.10 * k + .10 * S(t * 13); to[4] += .12 * S(t * 11 + 1); to[1] += .10 * S(t * 9); to[2] += .10 * S(t * 9 + 2); }
  if (m.phase === 'land') { const a = clamp(.30 + m.hit * .075, .30, .95), k = t < .10 ? S(t / .10 * Math.PI / 2) : Math.cos(clamp((t - .10) / .42, 0, 1) * Math.PI) * .5 + .5; to[0] = a * k; to[3] = .15 + .35 * k; to[4] = .30 * k; to[7] = .36 * a * k; to[8] = -.20 * a * k; }
  const f = 1 - Math.exp(-dt * RATE[m.phase]); for (let i = 0; i < cur.length; i++) cur[i] += (to[i] - cur[i]) * f; const [c, L, R, out, fwd, elbow, toe, bend, head] = cur;
  // 매달려 흔들리기: 창이 옆으로 빨라지거나 멈출 때마다 밀린다
  const swing = m.phase === 'held' ? 1 : 0; if (swing) { om -= (m.vx - v0) * .75; om += (-14 * (th + clamp(m.vx * .06, -.28, .28)) - 2.6 * om) * dt; } else om += (-60 * th - 13 * om) * dt; v0 = m.vx; om = clamp(om, -5, 5); th = clamp(th + om * dt, -.55, .55); lag += (th - lag) * (1 - Math.exp(-dt * 7));
  if (cur.every(v => Math.abs(v) < .002) && Math.abs(th) + Math.abs(om) < .004) return;
  const H = b.Hips, seg = (p, q) => b[p].position && b[q].position.length(), a1 = seg('Hips', 'LowerLeg_L'), a2 = seg('Hips', 'Foot_L'), A = c * 1.05, B = Math.asin(clamp(a1 / a2 * S(A), -1, 1));          // 발은 제자리에 두고 무릎만 굽는다
  H.position.y -= a1 * (1 - Math.cos(A)) + a2 * (1 - Math.cos(B));
  for (const [s, k, p] of [['_L', 1, L], ['_R', -1, R]]) {
    turn('UpperLeg' + s, -A - p * .85, 0, (lag - th) * .9, 1); turn('LowerLeg' + s, A + B + p * 1.45, 0, 0, 1); turn('Foot' + s, -B + toe * .75 - p * .15, 0, 0, 1);
    turn('UpperArm' + s, -fwd, 0, k * out + (lag - th) * .8, 1); turn('LowerArm' + s, 0, -k * elbow, k * .45 * clamp(out - .6, 0, 1), 1);
  }
  turn('Spine', bend * .5, 0, 0, 1); turn('Chest', bend * .5, 0, (th - lag) * .25, 1); turn('Neck', head * .5, 0, 0, 1); turn('Head', head * .5, 0, -th * .35, 1); if (api.state.pose === 'air') { turn('Neck', look.y * .3, look.x * .3, 0, 1); turn('Head', look.y * .35, look.x * .4, 0, 1); }
  Q.setFromAxisAngle(Z, th); P.set(0, m.py, 0); H.position.sub(P).applyQuaternion(Q).add(P); H.quaternion.premultiply(Q); H.updateWorldMatrix(true, true);
});
