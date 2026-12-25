// 부는 악기: 오카리나와 리코더.  들리는 노래의 가락을 따라 손가락을 움직이고, 노래가 없으면 그때그때 지어 분다 (소리는 내지 않는다).  분 가락은 빛 리본이 되어 흘러간다.  기타 줄의 빛도 여기에 있다
import { api } from './app.js';
import { part, toon, props, DO, POSES, KIND, extra, arm, handRot, fingers, turn, music, look, clock, strum } from './acts.js';
import { hear } from './music.js';
import { spark, dress, hue, tint, styleOf, light3 } from './piano.js';
import * as fits from './outfits.js';
const { THREE, state } = api, V = (x, y, z) => new THREE.Vector3(x, y, z), clamp = THREE.MathUtils.clamp, S = Math.sin, C = Math.cos, ease = k => (k = clamp(k, 0, 1), k * k * (3 - 2 * k)), mix = (a, b, k) => a + (b - a) * k, pick = a => a[Math.floor(Math.random() * a.length)];
export const wind = { slip: null, onSlip: null, breeze: 0, force: null, get following() { return music.on && quiet < 1.4; }, get note() { return note; } };          // slip: 음이탈이 난 뒤 지난 시간, breeze: 머리카락을 날리는 바람
const MOUTH = V(0, .028, .098), LEAN = V(0, -.80, .60).normalize(), FACE = V(0, .60, .80).normalize();          // 머리뼈 좌표: 입술 자리, 리코더가 뻗는 방향, 구멍이 보는 방향
export let strings = null; let oca, rec, holes = { ocarina: [], recorder: [] }, ribbon, was = '', mine = null; const mouth = o => { state.target = mine = o; }, paint = {}, m = (n, h) => paint[n] ??= toon(h);
// 몸통, 무늬, 입 대는 곳
const COLOR = { plain: ['#c8734e', '#f6dfb8', '#8c4a33'], dark: ['#4a3546', '#d9ad5b', '#2c2030'], star: ['#3b3f86', '#f0c95c', '#262a5c'], fox: ['#f6eee0', '#c8413e', '#a83238'], relic: ['#5b9a90', '#e2cf9c', '#3b6a66'], neon: ['#3a3d4b', '#c7ff38', '#22242c'], work: ['#f0a03c', '#4a5b7c', '#c96f24'], santa: ['#3f8a55', '#fff6e6', '#b5212b'], night: ['#b7c8f0', '#fff3c4', '#8fa6cc'] };
let dressed = ''; function coat() { dress(); const id = styleOf(fits.look); if (id === dressed) return; dressed = id; COLOR[id].forEach((h, i) => { const c = parseInt(h.slice(1), 16); paint[['clay', 'mark', 'lip'][i]].uniforms.uCol.value.set(c >> 16, c >> 8 & 255, c & 255).divideScalar(255); }); }

const glowDot = (g, at, r, dir, list) => { const o = new THREE.Mesh(new THREE.CircleGeometry(r, 18), new THREE.MeshBasicMaterial({ color: 0x2a2028 })); o.position.copy(at); o.quaternion.setFromUnitVectors(V(0, 0, 1), dir); o.frustumCulled = false; o.renderOrder = 4; g.add(o); api.outlines.push(o); list.push(o); };
export function makeWind() {
  const clay = m('clay', '#c8734e'), mark = m('mark', '#f6dfb8'), lip = m('lip', '#8c4a33');
  // 오카리나: 옆으로 누운 물방울.  한쪽은 통통하고 한쪽은 뾰족하며, 위쪽 가운데에서 부는 곳이 나온다
  oca = props.ocarina = new THREE.Group(); const body = new THREE.Group(); body.position.set(0, -.020, .062); body.rotation.x = -.35; oca.add(body); { const P = []; for (let i = 0; i <= 28; i++) { const u = i / 28, x = -.092 + .184 * u, r = .040 * Math.pow(S(Math.PI * Math.pow(u, 1.32)), .72) * (1 - .10 * u); P.push(new THREE.Vector2(Math.max(0, i === 0 || i === 28 ? 0 : r), x)); }
    const g = new THREE.LatheGeometry(P, 40).rotateZ(-Math.PI / 2).scale(1, .96, .82); part(body, g, clay); for (const [x, r] of [[.050, .0372], [-.050, .0268]]) part(body, new THREE.TorusGeometry(r, .0022, 8, 40).rotateY(Math.PI / 2).scale(1, .96, .82), mark, [x, 0, 0], false); }
  part(oca, new THREE.CylinderGeometry(.0085, .0125, .038, 18).scale(1.25, 1, .8).rotateX(-Math.PI / 2 + .35), lip, [0, -.004, .018]);
  for (const [x, y] of [[.034, .010], [.015, .015], [-.006, .014], [-.027, .009], [.026, -.010], [.004, -.012], [-.018, -.010]]) { const n = V(0, y / .037, 0); n.z = Math.sqrt(Math.max(.1, 1 - n.y * n.y)); glowDot(body, V(x, y, .0335 * n.z + .0012), .0042, n.normalize(), holes.ocarina); }
  // 리코더: 부리, 머리, 몸통, 끝
  rec = props.recorder = new THREE.Group(); const pipe = new THREE.Group(); pipe.quaternion.setFromRotationMatrix(new THREE.Matrix4().makeBasis(V().crossVectors(LEAN.clone().negate(), FACE), LEAN.clone().negate(), FACE)); rec.add(pipe);          // +Y는 입 쪽, +Z는 구멍 쪽
  const lathe = (a, mat, line = true) => part(pipe, new THREE.LatheGeometry(a.map(([r, y]) => new THREE.Vector2(r, -y)).reverse(), 22), mat, [0, 0, 0], line), ivory = m('ivory', '#fbf3e2');
  part(pipe, new THREE.CylinderGeometry(.0105, .0050, .030, 18).rotateX(Math.PI).scale(1.15, 1, .8), ivory, [0, -.013, 0]); lathe([[0, .026], [.0115, .026], [.0135, .034], [.0135, .074], [.0158, .076], [.0158, .092], [0, .092]], ivory); lathe([[0, .090], [.0118, .090], [.0108, .232], [0, .232]], clay); lathe([[0, .230], [.0145, .230], [.0145, .242], [.0112, .246], [.0125, .272], [.0165, .284], [.0165, .290], [0, .290]], ivory);
  for (const y of [.084, .236]) part(pipe, new THREE.TorusGeometry(y < .1 ? .0160 : .0148, .0014, 6, 30).rotateX(Math.PI / 2), mark, [0, -y, 0], false); part(pipe, new THREE.BoxGeometry(.010, .007, .002), lip, [0, -.046, .0130], false);
  for (let i = 0; i < 7; i++) glowDot(pipe, V(0, -(i < 3 ? .108 + i * .019 : .110 + i * .0200), .0121), .0033, V(0, 0, 1), holes.recorder);
  makeRibbon(); makeStrings();
}
export function hang() { for (const g of [oca, rec]) { api.bones.Head.add(g); g.position.copy(MOUTH); } props.guitar.add(strings.g); }
for (const k of ['ocarina', 'recorder']) { KIND[k] = KIND[k + 'S'] = k; POSES.push([k, 'stand'], [k + 'S', 'sit']); }

// ---------------------------------------------------------------- 무엇을 불지
const SCALE = [12, 14, 16, 19, 21, 24, 26, 28, 31, 33, 36], F = [0, 0, 0, 0, 0, 0, 0]; let T = 0, beat = 0, until = 0, left = 6, idx = 4, note = 24, loud = 0, vol = 0, quiet = 9, bend = 24, mood = 0, eyes = 1, air = .5, pop = 0;
function lead(dt) {          // 들리는 음 가운데 가장 또렷한 가락 하나를 고른다
  const E = hear(37); if (!E) return false; let b = 0, at = -1; for (let k = 12; k < 37; k++) { const e = E[k] * (1 + (k - 12) * .012) + (k === note && vol > .2 ? .12 : 0); if (e > b) { b = e; at = k; } } for (const h of [24, 19, 12]) if (at - h >= 12 && E[at - h] > .55 * E[at]) { at -= h; break; }          // 배음을 짚었으면 바탕음으로 내려간다
  quiet = b > .30 ? 0 : quiet + dt; if (b > .30 && at !== note) blow(at); vol = b > .26 ? clamp(b, .45, 1) : 0; return quiet < 1.4;
}
function blow(k) { note = k; pop = 1; if (KIND[state.pose] === 'recorder' || Math.random() < .55) emit(k); }
function invent(dt) {          // 가까운 음으로 옮겨 다니다가 한 구절이 끝나면 숨을 쉰다
  beat += dt * (music.on && music.bpm ? music.bpm : 88) / 60; if (beat < until) { vol = left < 0 ? 0 : beat > until - .07 ? .25 : .85; return; }
  if (left < 0) { left = 5 + Math.floor(Math.random() * 6); } if (left-- === 0) { left = -1; until = beat + 1.1; vol = 0; return; } idx = clamp(idx + pick([-2, -1, -1, 1, 1, 2, 3, -3]), 1, SCALE.length - 1); until = beat + (left === 0 ? 2.2 : pick([.5, .5, 1, 1, 1.5])); blow(SCALE[idx]);
}
function emit(k) {
  const o = state.pose.startsWith('oc'), g = o ? oca : rec, p = (o ? V(-.085, .004, .075) : LEAN.clone().multiplyScalar(.292)); g.updateWorldMatrix(true, false); p.applyMatrix4(g.matrixWorld); const x = (k - 12) / 24;
  if (o) spark(p, V(-.24 - Math.random() * .10, .10 + .12 * x, .05), x, .078, 2.2); else spark(p, V((Math.random() - .5) * .30 - .10, .06 + Math.random() * .10, .16), x, .080, 1.7, true);
}
extra.push(() => { const k = KIND[state.pose]; if (mine && k !== 'ocarina' && k !== 'recorder') { if (state.target === mine) state.target = {}; mine = null; wind.slip = null; } });

// ---------------------------------------------------------------- 부는 몸
let slipIn = 14; function play(kind, t, w, dt) {
  const O = kind === 'ocarina', B = api.bones, stand = state.pose === kind; T += dt; coat(); if (was !== kind) { was = kind; left = 4; until = beat + .4; vol = 0; slipIn = 9 + Math.random() * 14; } wind.breeze += ((O ? 1 : 0) - wind.breeze) * (1 - Math.exp(-dt * 2));
  const heard = t > .9 && music.on && lead(dt); if (t > .9 && !heard && wind.slip === null) invent(dt); if (wind.force) { note = wind.force; vol = .9; }
  if (!O && !music.on && wind.slip === null && t > 2 && (slipIn -= dt) <= 0 && vol > .5) { wind.slip = 0; slipIn = 40 + Math.random() * 40; emit(36); emit(36); emit(34); wind.onSlip?.(); } if (wind.slip !== null && (wind.slip += dt) > 3.0) { wind.slip = null; until = beat + .5; left = 5; }
  const sl = wind.slip, off = sl === null ? 0 : ease((sl - .25) / .3) * (1 - ease((sl - 2.4) / .5)); if (sl !== null) vol = sl < .22 ? 1 : 0;
  loud += (vol - loud) * (1 - Math.exp(-dt * 18)); bend += (note - bend) * (1 - Math.exp(-dt * 22)); air += ((vol > .1 ? .35 : 1) - air) * (1 - Math.exp(-dt * (vol > .1 ? 1.2 : 3.5))); pop *= Math.exp(-dt * 7);
  mood += ((bend - 24) / 12 - mood) * (1 - Math.exp(-dt * .9)); eyes += ((O || sl !== null || S(t * .23) > -.55 ? 1 : 0) - eyes) * (1 - Math.exp(-dt * 7)); const b = clock * Math.PI, hi = mood * .6,          // 고개는 음 하나하나가 아니라 가락의 흐름을 천천히 따라간다
    sway = S(b / 2) * .6 + S(t * .8) * .4, br = (air - .5) * .05;
  if (stand) { B.Hips.position.x += .012 * sway * w; turn('Hips', 0, 0, -.018 * sway, w); for (const s of ['_L', '_R']) turn('UpperLeg' + s, 0, 0, .018 * sway, w); }
  turn('Spine', -.01 - br * .5, .02 * S(t * .5), .030 * sway, w); turn('Chest', -.02 - br, .03 * S(t * .5), .028 * sway, w); turn('Neck', .05 - .05 * hi + look.y * .1, look.x * .15, .02 * sway, w); turn('Head', (O ? .05 : .07) - .07 * hi + .12 * off + look.y * .12, look.x * .18 + .22 * off, .055 * sway, w);
  const g = O ? oca : rec; g.position.copy(MOUTH).add(V(0, (O ? 0 : -.003) - .075 * off, (O ? 0 : .010) + .030 * off)); g.rotation.set(.35 * off - .10 * hi * (1 - off), 0, O ? .10 * S(t * .6) : 0); B.Hips.updateWorldMatrix(true, true);
  const M = g.matrixWorld, d = (x, y, z) => V(x, y, z).transformDirection(M), at = v => v.applyMatrix4(M);
  // 높은 음일수록 아래쪽 구멍부터 연다
  const open = clamp(Math.round((note - 12) / 24 * 7), 0, 7); for (let i = 0; i < 7; i++) F[i] += ((i >= 7 - open && loud > .1 ? 1 : 0) - F[i]) * (1 - Math.exp(-dt * 24));
  for (const L of [true, false]) { const s = L ? 1 : -1, q = i => F[L ? i : 3 + i] || 0, curl = (i, a) => { const o = q(i); return [a - .34 * o, .62 - .22 * o, .34 - .1 * o]; };
    if (O) { arm(L, at(V(s * .112, -.066, .092)), handRot(L, d(-s * .62, .74, .16), d(-s * .42, -.10, -.90)), V(s * .75, -1, -.05), w); fingers(L, [curl(0, .46), curl(1, .50), curl(2, .54), [.60, .66, .4]], [.30, .25, .15], w, .05); }
    else { const c = LEAN.clone().multiplyScalar(L ? .140 : .206).addScaledVector(FACE, .034); c.x += s * .092; c.y -= .012; arm(L, at(c), handRot(L, d(-s, .10, .02), FACE.clone().negate().add(V(0, -.10, 0)).transformDirection(M)), V(s * .9, -1, .05), w); fingers(L, [curl(0, .30), curl(1, .32), curl(2, .34), [L ? .15 : .36, .45, .3]], [.55, .30, .2], w, .06); } }
  // 구멍의 빛
  holes[kind].forEach((h, i) => h.material.color.setRGB(.16, .12, .15).lerp(tint(hue((bend - 12) / 24)), Math.min(1, loud * (i === 6 - open || i === 7 - open ? 1 : .35) + pop * .3)));
  if (w > .4) mouth(sl !== null ? sl < .9 ? { surprised: .8 } : { squint: .35, happy: .45 } : vol > .1 || left >= 0 ? { ou: .30, blink: eyes } : { blink: eyes, ih: .12 });
}
DO.ocarina = (t, w, dt = 0) => play('ocarina', t, w, dt); DO.recorder = (t, w, dt = 0) => play('recorder', t, w, dt);

// ---------------------------------------------------------------- 가락 리본: 음높이만큼 오르내리며 옆으로 흘러가는 빛
const K = 90; const makeRibbon = () => { ribbon = newRibbon(K); }; export function newRibbon(K) {
  const G = new THREE.BufferGeometry(), n = K * 2, A = (k, s) => { const a = new THREE.BufferAttribute(new Float32Array(n * s), s); a.setUsage(THREE.DynamicDrawUsage); G.setAttribute(k, a); return a; }, I = [], ribbon = { p: A('position', 3), c: A('aC', 4), v: A('aV', 1), L: [], due: 0 }; for (let i = 0; i < K - 1; i++) I.push(i * 2, i * 2 + 1, i * 2 + 2, i * 2 + 1, i * 2 + 3, i * 2 + 2); G.setIndex(I);
  ribbon.m = new THREE.Mesh(G, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide, vertexShader: 'attribute vec4 aC; attribute float aV; varying vec4 vC; varying float vV; void main() { vC = aC; vV = aV; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }', fragmentShader: 'precision highp float; varying vec4 vC; varying float vV; void main() { float d = abs(vV), core = smoothstep(.42, .18, d), a = vC.a * (core * .95 + .38 * smoothstep(1., .25, d)); if (a < .008) discard; gl_FragColor = vec4(mix(vC.rgb, vec3(1.), .55 * smoothstep(.30, .0, d)), a); }' })); ribbon.m.frustumCulled = false; ribbon.m.renderOrder = 8; ribbon.m.visible = false; api.scene.add(ribbon.m); api.outlines.push(ribbon.m); return ribbon;
}
const P0 = V(), R = V(), VIEW = V(); export function liveWind(dt, view = 0) {
  if (!ribbon) return; liveStrings(dt); const kind = KIND[state.pose], on = kind === 'ocarina' || kind === 'recorder', L = ribbon.L; if (!on) { wind.breeze *= Math.exp(-dt * 3); loud *= Math.exp(-dt * 9); was = ''; } if (!on && !L.length) { ribbon.m.visible = false; return; }
  R.set(C(view), 0, -S(view)); const life = 1.9;
  if (on && props[kind].visible) { const O = kind === 'ocarina'; P0.copy(O ? VIEW.set(-.088, 0, .070) : VIEW.copy(LEAN).multiplyScalar(.294)).applyMatrix4(props[kind].matrixWorld); ribbon.due += dt; while (ribbon.due > life / (K - 4)) { ribbon.due -= life / (K - 4); L.unshift({ t: ribbon.due, x: P0.x, y: P0.y, z: P0.z, k: bend, a: loud, s: O ? -1 : -.8, O }); if (L.length > K - 1) L.pop(); } }
  for (const o of L) o.t += dt; while (L.length && L.at(-1).t > life) L.pop(); const n = L.length; if (n < 2) { ribbon.m.visible = false; return; } let q = null;
  for (let i = 0; i < K; i++) { const o = L[Math.min(i, n - 1)], e = o.t / life, g = ease(o.t / .5), h = (o.k - 24) / 12, run = o.s * (.44 * e + .05 * e * e), up = o.O ? .16 * e + .075 * h * g + .016 * S(o.t * 4.2) * g : -.03 * S(Math.min(1, e * 3) * Math.PI) + .27 * e * e + .11 * e + .075 * h * g, y = o.y + up, X = o.x + R.x * run, Z = o.z + R.z * run + .05 * e, w = (.010 + .020 * o.a) * (.35 + .65 * g) * (i < n ? 1 : 0), dx = q ? run - q[0] : -1, dy = q ? y - q[1] : 0, l = Math.hypot(dx, dy) || 1, nx = -dy / l, ny = dx / l; q = [run, y];
    for (const j of [0, 1]) { const u = (j ? 1 : -1) * w, a = (i * 2 + j); ribbon.p.array.set([X + R.x * nx * u, y + ny * u, Z + R.z * nx * u], a * 3); const c = hue(clamp((o.k - 12) / 24, 0, 1)); ribbon.c.array.set([c.x, c.y, c.z, i < n ? o.a * ease(o.t / .12) * (1 - ease((e - .45) / .55)) : 0], a * 4); ribbon.v.array[a] = j ? 1 : -1; } }
  ribbon.p.needsUpdate = ribbon.c.needsUpdate = ribbon.v.needsUpdate = ribbon.m.visible = true;
}

// ---------------------------------------------------------------- 기타: 튕긴 줄이 떨리며 빛나고, 울림구멍에서 빛이 퍼지며 음표가 난다
const X0 = -.095, X1 = .455, HOLE = .055, FR = .035; function makeStrings() {
  const g = new THREE.Group(), U = { uA: { value: new Float32Array(6) }, uT: { value: 0 }, uC: light3(), uR: { value: [V(9, 0, 0), V(9, 0, 0), V(9, 0, 0)] }, uF: { value: .3 } }, vs = 'varying vec2 vP; void main() { vP = position.xy; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }', hueS = 'uniform vec3 uC[3]; vec3 hue(float x) { x = clamp(x, 0., 1.); return x < .5 ? mix(uC[0], uC[1], x * 2.) : mix(uC[1], uC[2], x * 2. - 1.); }', put = (geo, z, frag, o) => { const q = new THREE.Mesh(geo, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide, uniforms: U, vertexShader: vs, fragmentShader: `precision highp float; varying vec2 vP; uniform float uA[6], uT, uF; uniform vec3 uR[3]; ${hueS} void main() { ${frag} }` })); q.position.z = z; q.frustumCulled = false; q.renderOrder = o; g.add(q); api.outlines.push(q); };
  put(new THREE.PlaneGeometry(X1 - X0, .064).translate((X0 + X1) / 2, 0, 0), FR + .0135, `float a = 0., u = (vP.x - ${X0}) / (uF - ${X0}); vec3 c = vec3(0.); if (u > 1.) discard; for (int i = 0; i < 6; i++) { float f = float(i), y = (f - 2.5) * .0066 + .0034 * uA[i] * sin(u * 3.14159) * sin(uT * (46. + f * 7.) + u * 9.), d = abs(vP.y - y), e = uA[i] * (smoothstep(.0026, .0008, d) + .55 * smoothstep(.0100, .0, d)); if (e > a) { a = e; c = mix(hue(f / 5.), vec3(1.), .55 * smoothstep(.0018, .0, d)); } } a *= smoothstep(0., .04, u) * smoothstep(1., .96, u); if (a < .01) discard; gl_FragColor = vec4(c, min(1., a));`, 8);
  put(new THREE.CircleGeometry(.26, 48).translate(HOLE, 0, 0), FR + .024, `float r = length(vP - vec2(${HOLE}, 0.)), a = 0.; vec3 c = vec3(0.); for (int i = 0; i < 3; i++) { float t = uR[i].x; if (t > 1.) continue; float q = .036 + .20 * (1. - pow(1. - t, 1.8)), d = abs(r - q), e = uR[i].y * (1. - t) * 1.3 * (smoothstep(.0060, .002, d) + .45 * smoothstep(.026, .0, d)); if (e > a) { a = e; c = mix(hue(uR[i].z), vec3(1.), .08); } } if (a < .01) discard; gl_FragColor = vec4(c, a);`, 7);
  strings = { g, U, n: 0, last: -1, wait: [] };
}
function liveStrings(dt) {
  const { U } = strings, G = KIND[state.pose] === 'electric' ? props.electric : props.guitar, on = /^(guitar|electric)$/.test(KIND[state.pose]) && G.visible; if (strings.g.parent !== G) G.add(strings.g); U.uT.value = (U.uT.value + dt) % 60; for (let i = 0; i < 6; i++) U.uA.value[i] *= Math.exp(-dt * 3.4); for (const r of U.uR.value) r.x += dt / .85; strings.g.visible = on; if (!on) { strings.last = -1; return; } coat();
  const e = Math.floor(strum.e); if (e !== strings.last) { const first = strings.last < 0; strings.last = e; if (!first && strum.hit(e)) { const down = e % 2 === 0, v = down ? 1 : .7, x = [.15, .5, .85, .35][strum.chord % 4]; for (let i = 0; i < 6; i++) strings.wait.push([(down ? 5 - i : i) * .011, i, v]); const r = U.uR.value[strings.n++ % 3]; r.set(G === props.guitar ? 0 : 9, v, x); U.uF.value = strum.at;
      G.updateWorldMatrix(true, false); if (G === props.guitar) for (let i = 0; i < (e % 8 === 0 ? 2 : 1); i++) if (down || Math.random() < .5) { const p = V(HOLE + (Math.random() - .5) * .05, .02, FR + .03).applyMatrix4(props.guitar.matrixWorld); spark(p, V((Math.random() < .5 ? -1 : 1) * (.26 + Math.random() * .20), .16 + Math.random() * .16, .12), clamp(x + (Math.random() - .5) * .4, 0, 1), .076, 1.9); } } }
  strings.wait = strings.wait.filter(o => (o[0] -= dt) > 0 || (U.uA.value[o[1]] = o[2], false));
}
