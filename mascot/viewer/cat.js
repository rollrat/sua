// 고양이 친구.  같은 창 안에서 수아 곁을 따라다닌다.  x는 화면 오른쪽(m), 얼굴은 +Z를 본다
import { api } from './app.js';
import { part, toon, SEAT } from './acts.js';
import { broom } from './gear.js';
const { THREE } = api, V = (x, y, z) => new THREE.Vector3(x, y, z), clamp = THREE.MathUtils.clamp, S = Math.sin, rand = (a, b) => a + Math.random() * (b - a);
export const COATS = { cheese: ['#f3b36b', '#d98a3c', '#fff6ea'], gray: ['#a9adb8', '#7c818f', '#f6f6f8'], black: ['#3d3b46', '#3d3b46', '#3d3b46'], white: ['#fbf8f3', '#fbf8f3', '#ffffff'] };
const egg = (x, y, z) => new THREE.SphereGeometry(1, 26, 18).scale(x, y, z), rgb = (u, hex) => { const c = parseInt(hex.slice(1), 16); u.value.set(c >> 16, c >> 8 & 255, c & 255).divideScalar(255); };
const K = { base: { value: V(1, 1, 1) }, band: { value: V(1, 1, 1) }, pale: { value: V(1, 1, 1) } };
function fur(rule) {                                       // 털: 부위마다 줄무늬와 흰 부분이 놓이는 자리가 다르다 (o: 그 부위의 좌표)
  const m = toon('#ffffff'); Object.assign(m.uniforms, { uBase: K.base, uBand: K.band, uPale: K.pale }); m.vertexShader = m.vertexShader.replace('varying vec3 vP, vN;', 'varying vec3 vP, vN, vO;').replace('void main() {', 'void main() { vO = position;');
  m.fragmentShader = m.fragmentShader.replace('varying vec3 vP, vN;', 'varying vec3 vP, vN, vO; uniform vec3 uBase, uBand, uPale;').replace('void main() {', `vec3 coat() { vec3 o = vO; float s = 0., w = 0.; ${rule} return mix(mix(uBase, uBand, clamp(s, 0., 1.)), uPale, clamp(w, 0., 1.)); }\nvoid main() { vec3 col = coat();`).replaceAll('uCol *', 'col *').replace('), uCol,', '), col,'); return m;
}
const J = {}; let root = null, hat, eyes = [], shut = [], tail = [];
const joint = (p, x, y, z) => { const g = new THREE.Group(); g.position.set(x, y, z); p.add(g); return g; };
function make() {
  root = new THREE.Group(); root.visible = false; api.scene.add(root); const body = J.body = joint(root, 0, .12, 0), dark = toon('#2b2430'), pink = toon('#f0a3ae'), white = fur('w = 1.;'), leg = fur('s = step(.55, sin(o.y * 210.)) * step(-.07, o.y); w = 1. - smoothstep(-.086, -.082, o.y);');
  J.trunk = joint(body, 0, 0, 0); part(J.trunk, egg(.066, .064, .122), fur('s = step(.5, sin(o.z * 105. + 1.)) * step(.012, o.y); w = smoothstep(-.012, -.018, o.y + .25 * max(0., o.z - .05) * -1.);'), [0, 0, .062]);
  for (const s of [1, -1]) { const h = J['hip' + s] = joint(body, s * .036, -.010, -.005); part(h, egg(.034, .046, .048), fur('s = step(.6, sin(o.y * 130.));'), [0, 0, 0]); }
  for (const [n, z] of [['f', .140], ['b', -.012]]) for (const s of [1, -1]) { const l = J[n + s] = joint(body, s * .034, -.030, z); part(l, new THREE.CapsuleGeometry(.0175, .070, 6, 14).translate(0, -.040, 0), leg); part(l, egg(.0205, .0150, .0270), white, [0, -.082, .007]); }
  const head = J.head = joint(body, 0, .062, .178); part(head, egg(.082, .070, .068), fur('s = step(.45, sin(o.x * 210. + 1.57)) * step(.034, o.y) * step(abs(o.x), .038) + step(.4, sin(o.y * 190. + 1.)) * step(.060, abs(o.x)) * step(o.y, .02); w = 1. - smoothstep(.98, 1.02, length(vec2(o.x / .040, (o.y + .036) / .034))); w *= step(0., o.z);'), [0, 0, 0]);
  for (const s of [1, -1]) {
    const e = J['ear' + s] = joint(head, s * .046, .046, -.004); e.rotation.z = -s * .34; part(e, new THREE.ConeGeometry(.029, .058, 20).scale(1, 1, .62), fur('s = 0.;'), [0, .020, 0]); part(e, new THREE.ConeGeometry(.018, .038, 16).scale(1, 1, .4), pink, [0, .015, .0105], false);
    const o = joint(head, s * .034, .004, .0610); o.rotation.y = s * .42; part(o, egg(.0118, .0155, .0045), dark, [0, 0, 0], false); part(o, egg(.0042, .0050, .002), toon('#ffffff'), [-.0035, .0062, .0042], false); eyes.push(o);
    const c = joint(head, s * .034, .001, .0635); c.rotation.y = s * .42; part(c, new THREE.TorusGeometry(.0110, .0020, 6, 16, Math.PI).rotateX(.0), dark, [0, 0, 0], false); shut.push(c);
    part(head, egg(.0125, .0085, .0015), pink, [s * .052, -.018, .0490], false).rotation.y = s * .8;
    for (const k of [0, 1]) { const w = part(head, new THREE.BoxGeometry(.050, .0014, .0014), dark, [s * .080, -.016 - k * .011, .046], false); w.rotation.set(0, s * .35, s * (.10 - k * .24)); }
    part(head, new THREE.TorusGeometry(.0062, .0013, 6, 12, Math.PI).rotateZ(Math.PI), dark, [s * .0062, -.0245, .0668], false);
  }
  part(head, egg(.0062, .0044, .004), pink, [0, -.0165, .0675], false); part(body, new THREE.TorusGeometry(.046, .0055, 10, 36).rotateX(1.05), toon('#c9303e'), [0, .026, .150]); part(head, egg(.0095, .0095, .0095), toon('#f2c94c'), [0, -.071, .034]);
  let p = J.tail = joint(body, 0, .018, -.052); for (let i = 0; i < 9; i++) { const r = .0150 - i * .0006; part(p, new THREE.CapsuleGeometry(r, .024, 5, 12).rotateX(Math.PI / 2).translate(0, 0, -.012), fur(i === 8 ? 'w = 1.;' : i % 2 ? 's = 1.;' : 's = 0.;')); tail.push(p); if (i < 8) p = joint(p, 0, 0, -.026); }
  hat = joint(head, .010, .062, -.004); hat.rotation.z = -.22; const red = toon('#b5212b'), snow = toon('#f8f5f0'); part(hat, new THREE.ConeGeometry(.036, .072, 24), red, [0, .036, 0]); part(hat, new THREE.TorusGeometry(.036, .0095, 10, 28).rotateX(Math.PI / 2), snow, [0, .002, 0]); part(hat, egg(.013, .013, .013), snow, [0, .076, 0]);
  root.traverse(o => o.layers.set(1)); api.camera.layers.enable(1);          // 그림자 그림에는 넣지 않는다: 비스듬히 볼 때 창 앞면에 엉뚱한 그림자가 진다
}
//            엉덩이 높이, 몸 기울기(위로), 앞다리 길이, 앞다리 각, 뒷다리 길이, 뒷다리 각, 머리 y, 머리 z, 꼬리 처음 각, 꼬리 마디마다 위로, 옆으로, 몸통 폭, 눈 감음
const POSE = {
  stand: [.128, .02, 1, 0, 1, 0, .062, .178, .75, .16, 0, 1, 0], sit: [.056, .92, 1.32, 0, .62, -1.45, .066, .152, -.30, .035, .33, 1.05, 0], loaf: [.058, .03, .25, -.6, .25, -.6, .044, .172, -.22, .03, .36, 1.18, 1],
  air: [.150, .25, 1, -.7, 1, .7, .062, .178, .9, .10, .05, 1, 0], groom: [.056, .92, 1.32, 0, .62, -1.45, .050, .160, -.30, .035, .33, 1.05, .8], stretch: [.128, -.42, 1.05, -1.0, 1, 0, .050, .185, 1.1, .12, 0, 1, 1]
};
const cur = POSE.sit.slice(), st = { on: false, x: .6, z: -.10, y: 0, side: 1, face: 0, pose: 'sit', left: 4, happy: 0, pop: 0, step: 0, coat: '', lx: 0, ly: 0, gone: 0, warp: 0 };
export const cat = st; const p3 = V();
// 화면 좌표에서 커서까지의 거리(m)로 고양이 위인지 본다
export const over = (cx, cy, px, foot) => root?.visible && Math.abs((cx - innerWidth / 2) / px - st.x) < .15 && (innerHeight - cy) / px - foot > st.y - .02 && (innerHeight - cy) / px - foot < st.y + .36;
export function poke() { st.happy = 2.2; if (st.pose === 'loaf') { st.pose = 'stretch'; st.left = 1.8; } }
/* s: { coat, view, dt, walk(창이 옆으로 가는 속도 m/s), sit(창턱), up(들림), fly, sleep, busy(책상), room: [왼, 오른], cx, cy(커서, m), petting, santa } */
export function live(s) {
  const dt = s.dt; if (s.coat !== st.coat && COATS[s.coat]) { if (!root) make(); const c = COATS[s.coat]; rgb(K.base, c[0]); rgb(K.band, c[1]); rgb(K.pale, c[2]); } st.coat = s.coat; if (!root) return; const on = !!COATS[s.coat];
  // 어느 쪽에 있을지: 걸을 때는 뒤쪽, 그 밖에는 화면에 자리가 있는 쪽
  const far = s.busy ? .62 : .56, ok = d => s.room[d > 0 ? 1 : 0] > far + .16; if (Math.abs(s.walk) > .05) { const d = -Math.sign(s.walk); if (ok(d)) st.side = d; } else if (!ok(st.side) && ok(-st.side)) st.side = -st.side;
  const show = on && (s.fly || ok(st.side) || !s.sit); st.pop += clamp((show ? 1 : 0) - st.pop, -dt * 4, dt * 4); root.visible = st.pop > .01; if (!root.visible) { st.x = st.side * far; return; }
  let want = 'sit', vx = 0; if (s.fly) {
    st.x += (-s.fly * .40 - st.x) * (1 - Math.exp(-dt * 6)); st.z += (-.02 - st.z) * (1 - Math.exp(-dt * 6)); st.y += (SEAT + .02 - st.y) * (1 - Math.exp(-dt * 6)); st.face += (s.fly * 1.05 - st.face) * (1 - Math.exp(-dt * 6)); want = 'sit';
  } else {
    const tx = st.side * far, dx = tx - st.x, max = 1.1 * dt, go = Math.abs(dx) > .012, mv = clamp(dx, -max, max); st.x += mv; const cross = Math.abs(st.x) < .42 && go; st.z += clamp((cross ? -.34 : -.06) - st.z, -dt * 1.2, dt * 1.2); const ty = s.sit ? SEAT : 0; st.y += (ty - st.y) * (1 - Math.exp(-dt * 9)); vx = s.walk + (go ? mv / Math.max(dt, .001) : 0);
    const moving = Math.abs(vx) > .05; let face; if (s.up) { want = 'air'; face = st.side * -.5; } else if (moving) { want = 'stand'; face = Math.sign(vx) * 1.35; st.step += Math.abs(vx) * dt * 21; st.left = rand(2, 5); st.pose = 'sit'; }
    else { face = -st.side * .35; if (s.sleep) st.pose = 'loaf'; else if ((st.left -= dt) <= 0) { const r = Math.random(); if (st.pose !== 'sit') { st.pose = 'sit'; st.left = rand(8, 20); } else if (r < .35 && !s.petting) { st.pose = 'loaf'; st.left = rand(25, 60); } else if (r < .7) { st.pose = 'groom'; st.left = rand(4, 7); } else { st.pose = 'stretch'; st.left = 2; } } want = st.pose; if (want === 'stretch') face = -st.side * 1.0; }
    st.face += (face - st.face) * (1 - Math.exp(-dt * 7));
  }
  const P = POSE[want], f = 1 - Math.exp(-dt * 9); P.forEach((v, i) => { cur[i] += (v - cur[i]) * f; }); const [hy, pitch, fl, fa, bl, ba, hdy, hdz, t0, tu, ts, wide, eye] = cur, t = performance.now() / 1000, gait = want === 'stand' ? 1 : 0; st.warp += (gait - st.warp) * f;
  const c = Math.cos(s.view), n = S(s.view); root.position.set(st.x * c + st.z * n, st.y, -st.x * n + st.z * c); root.rotation.set(0, s.view + st.face, 0); root.scale.setScalar(Math.max(.01, st.pop) * 1.12);
  const br = S(t * (want === 'loaf' ? 1.7 : 2.6)); J.body.position.set(0, hy + .004 * Math.abs(S(st.step)) * st.warp, want === 'sit' || want === 'groom' ? -.05 : -.07); J.body.rotation.set(-pitch, 0, 0); J.trunk.scale.set(wide * (1 + .012 * br), 1 + .018 * br, 1 - .10 * clamp(pitch, 0, 1));
  for (const d of [1, -1]) {
    const a = S(st.step + (d > 0 ? 0 : Math.PI)) * .62 * st.warp, lick = want === 'groom' && d > 0 ? 1 : 0, F = J['f' + d], B = J['b' + d]; F.scale.set(1, fl, 1); F.rotation.set(pitch + fa + a - lick * (1.75 + .18 * S(t * 9)), 0, -lick * .25); B.scale.set(1, bl, 1); B.rotation.set(pitch + ba - a, 0, 0); const h = clamp(pitch, 0, 1); J['hip' + d].position.set(d * (.036 + .014 * h), -.010 - .004 * h, -.005 + .030 * h); J['ear' + d].rotation.set(0, 0, -d * (.34 + .10 * Math.max(0, S(t * .9 + d)) ** 12 + (st.happy > 0 || s.petting ? .25 : 0)));
  }
  st.happy = Math.max(0, st.happy - dt); const lookOn = want !== 'loaf' && want !== 'groom' && want !== 'stretch' ? 1 : 0, lx = clamp(Math.atan2(s.cx - st.x, .8), -.8, .8) - clamp(st.face, -.8, .8), ly = clamp(Math.atan2(s.cy - st.y - .25, .9), -.5, .6); st.lx += (clamp(lx, -.8, .8) * lookOn - st.lx) * (1 - Math.exp(-dt * 5)); st.ly += (ly * lookOn - st.ly) * (1 - Math.exp(-dt * 5));
  J.head.position.set(0, hdy, hdz + (want === 'groom' ? .006 * S(t * 9) : 0)); J.head.rotation.set(pitch - st.ly * .8 + (want === 'groom' ? .30 + .10 * S(t * 9) : want === 'loaf' ? .16 : 0), st.lx * .9, .05 * S(t * .7) + (st.happy > 0 || s.petting ? .10 * S(t * 6) : 0), 'YXZ');
  const closed = st.happy > 0 || s.petting ? 1 : eye > .5 ? 1 : 0, blink = t % 4.3 < .12 ? .1 : 1; for (const e of eyes) { e.visible = !closed; e.scale.y = blink * (want === 'air' ? 1.15 : 1); } for (const e of shut) e.visible = !!closed;
  J.tail.rotation.set(t0 + pitch * (want === 'sit' || want === 'groom' ? .75 : 0), 0, 0); tail.forEach((g, i) => { if (i) g.rotation.set(tu + (want === 'stand' ? .05 * S(t * 3 - i * .6) : 0), ts + (want === 'stand' || want === 'air' ? .09 : .045) * S(t * 1.8 - i * .5), 0); }); hat.visible = !!s.santa;
}
