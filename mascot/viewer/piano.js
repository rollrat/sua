// 피아노: 바닥에서는 장난감 크기 그랜드, 창턱에서는 무릎에 얹는 건반.  PC에서 나는 노래의 음높이를 찾아 그 건반을 치고, 노래가 없으면 화음 몇 개를 골라 그때그때 지어 친다 (소리는 내지 않는다)
import { api } from './app.js';
import { part, toon, props, DO, POSES, KIND, arm, handRot, fingers, turn, music, look } from './acts.js';
import { hear } from './music.js';
import * as fits from './outfits.js';
const { THREE } = api, V = (x, y, z) => new THREE.Vector3(x, y, z), clamp = THREE.MathUtils.clamp, box = (x, y, z) => new THREE.BoxGeometry(x, y, z), S = Math.sin, C = Math.cos, ease = k => (k = clamp(k, 0, 1), k * k * (3 - 2 * k)), rnd = n => Math.floor(Math.random() * n), pick = a => a[rnd(a.length)];
const N = 37, WHITES = 22, W = .021, HALF = WHITES * W / 2, STEP = [0, .5, 1, 1.5, 2, 3, 3.5, 4, 4.5, 5, 5.5, 6], at = k => Math.floor(k / 12) * 7 + STEP[k % 12], black = k => at(k) % 1 > 0, xOf = p => HALF - (p + .5) * W;          // 건반 번호 0(낮은 도)~36.  낮은 음이 수아의 왼쪽(+X)
const ROWS = 64, RATE = 34;                                // 올라가는 빛: 건반마다 한 칸, 시간마다 한 줄
// 옷에 맞춘 색: 몸통, 테두리, 다리, 안쪽, 빛 세 가지(낮은 음에서 높은 음으로), 음표 모양(0 음표, 1 별, 2 불꽃)
export const LOOKS = {
  plain: ['#f4ede2', '#d9ad5b', '#a8714a', '#e8c27a', ['#ff9db8', '#ffd27a', '#86c8ff'], 0], dark: ['#3a2b2a', '#d9ad5b', '#2c2020', '#e8c27a', ['#ffcf70', '#ff9a5a', '#fff0b8'], 1], star: ['#2f2f6b', '#e6b84b', '#26264f', '#5a55b0', ['#9a7bff', '#7fc4ff', '#ffe08a'], 1],
  fox: ['#a83238', '#e2b04a', '#5e1d24', '#fbf4e6', ['#5aa5ff', '#8fe6ff', '#ffb27a'], 2], relic: ['#8a6a4a', '#5fc9c4', '#5d4632', '#d9c7a0', ['#4de0dc', '#a8f5d8', '#ffd08a'], 0], neon: ['#2b2d38', '#c7ff38', '#22242c', '#4a4e5e', ['#c7ff38', '#5cf0ff', '#ff6ad5'], 0],
  work: ['#ee8a34', '#f4d04a', '#4a5b7c', '#c9ccd6', ['#ffb648', '#ffe27a', '#8fd0f5'], 0], santa: ['#b5212b', '#f8f5f0', '#6d3a26', '#e8c27a', ['#ff7d7d', '#fff3d0', '#7fd69a'], 1], night: ['#bcd4f2', '#fff6df', '#8fa6cc', '#fff0c2', ['#a9c4ff', '#e6c8ff', '#ffe6a8'], 1] };
export const styleOf = l => l.outer === 'star' ? 'star' : l.outer === 'fox' ? 'fox' : l.outer === 'relic' ? 'relic' : l.outer === 'jacket' ? 'neon' : l.outer === 'work' ? 'work' : l.outer === 'robe' || l.hat === 'wizard' ? 'dark' : l.hat === 'santa' || l.skirt === 'santa' && l.bottom === 'skirt' ? 'santa' : l.top === 'pajama' ? 'night' : 'plain';
const rgb = h => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16) / 255), paint = {}, U = { tN: { value: null }, uHead: { value: 0 }, uC: { value: [V(), V(), V()] }, uH: { value: 480 }, uKind: { value: 0 } };
let deck, grand, board, keys, roll, notes, dressed = '', head = 0, tick = 0;

const EDGE = (() => { const s = new THREE.Shape(), x = .262; s.moveTo(x, 0); s.lineTo(x, .47); s.bezierCurveTo(x, .59, .112, .60, .032, .53); s.bezierCurveTo(-.068, .43, -.162, .30, -.242, .24); s.bezierCurveTo(-x, .22, -x, .20, -x, .17); s.lineTo(-x, 0); return s.getPoints(18); })();          // 위에서 본 그랜드 피아노: 낮은 음 쪽은 곧고 높은 음 쪽은 휜다
function outline(d, z0) {                                  // 테두리에서 d만큼 안쪽으로 들인 모양.  z0보다 앞은 자른다
  const n = EDGE.length, P = EDGE.map((p, i) => { const a = EDGE[Math.max(0, i - 1)], b = EDGE[Math.min(n - 1, i + 1)], x = b.x - a.x, y = b.y - a.y, l = Math.hypot(x, y) || 1; return new THREE.Vector2(p.x - y / l * d, p.y + x / l * d); }); P[0].y = P[n - 1].y = z0; return new THREE.Shape(P);
}
const flat = (s, depth) => new THREE.ExtrudeGeometry(s, { depth, bevelEnabled: false, curveSegments: 20 }).rotateX(Math.PI / 2);          // 두께는 아래로
function makeDeck() {
  deck = new THREE.Group(); keys = [];
  for (let k = 0; k < N; k++) { const b = black(k), g = new THREE.Group(), m = toon(b ? '#2c2a33' : '#fffdf8'); g.position.set(xOf(at(k)), 0, .085); part(g, b ? box(.0115, .012, .052).translate(0, .003, -.026) : box(W - .0016, .010, .085).translate(0, -.005, -.0425), m, [0, 0, 0], false); deck.add(g); keys.push({ g, m, b, base: m.uniforms.uCol.value.clone(), v: 0, hold: 0 }); }
  const D = new Uint8Array(N * ROWS), T = U.tN.value = new THREE.DataTexture(D, N, ROWS, THREE.RedFormat); T.wrapT = THREE.RepeatWrapping; T.minFilter = T.magFilter = THREE.LinearFilter; T.unpackAlignment = 1; T.needsUpdate = true; roll = { D, T };
  const light = (w, h, frag) => { const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h).translate(0, h / 2, 0), new THREE.ShaderMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide, uniforms: U, vertexShader: 'varying vec2 vU; void main() { vU = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }', fragmentShader: `precision highp float; varying vec2 vU; uniform sampler2D tN; uniform float uHead; uniform vec3 uC[3]; vec3 hue(float x) { return x < .5 ? mix(uC[0], uC[1], x * 2.) : mix(uC[1], uC[2], x * 2. - 1.); } float key(float i, float age) { return texture2D(tN, vec2((i + .5) / ${N}., (uHead - age + .5) / ${ROWS}.)).r; }
    float pos(float k) { float o = floor(k / 12.), i = k - o * 12.; return o * 7. + (i < 4.5 ? i * .5 : (i + 1.) * .5); }\nvoid main() { float p = (1. - vU.x) * ${WHITES}. - .5; ${frag} }` })); m.frustumCulled = false; m.renderOrder = 8; api.outlines.push(m); return m; };
  // 건반에서 띠처럼 올라가는 빛
  roll.rise = light(WHITES * W, .30, `float a = 0.; float age = vU.y * ${(ROWS - 4).toFixed(1)}; for (int i = 0; i < ${N}; i++) { float k = float(i), d = abs(p - pos(k)); if (d > 1.1) continue; float e = key(k, age); a = max(a, e * (smoothstep(.46, .26, d) + .35 * smoothstep(1.1, .2, d))); } a *= pow(max(0., 1. - vU.y), 1.1); if (a < .01) discard; vec3 c = hue(p / ${WHITES}.); gl_FragColor = vec4(mix(c, vec3(1.), .5 * a * smoothstep(.45, .0, vU.y)), min(1., a * 1.15));`); roll.rise.position.set(0, .004, .088); deck.add(roll.rise);
  // 앞면의 불빛 줄: 누른 건반 자리가 켜진다
  roll.strip = light(WHITES * W, .010, `float a = 0.; for (int i = 0; i < ${N}; i++) { float k = float(i), d = abs(p - pos(k)); a = max(a, key(k, 0.) * smoothstep(1.5, .1, d)); } vec3 c = hue(p / ${WHITES}.); gl_FragColor = vec4(mix(c * .55, mix(c, vec3(1.), .5), a), 1.);`); deck.add(roll.strip);
}
export function makePiano() {
  makeDeck(); const p = props.piano = new THREE.Group(); p.add(deck); grand = new THREE.Group(); board = new THREE.Group(); p.add(grand, board); const m = n => paint[n] ??= toon('#ffffff'), T = .322, r = .262;
  // 몸통: 건반 뒤쪽만 속이 빈 상자이고 앞은 낮은 건반 받침
  const rear = outline(0, .112); rear.holes.push(new THREE.Path(outline(.016, .132).getPoints())); part(grand, flat(rear, .068), m('body'), [0, T, 0]);
  part(grand, flat(outline(.006, .118), .010), m('body'), [0, T - .056, 0], false); part(grand, flat(outline(.013, .128), .003), m('inner'), [0, T - .024, 0], false);
  for (let i = 0; i < 11; i++) { const len = .33 - i * .018 - Math.max(0, i - 5) * .017; part(grand, box(.0018, .0018, len), m('trim'), [.200 - i * .036, T - .021, .150 + len / 2], false); }
  part(grand, box(r * 2, .024, .118), m('body'), [0, T - .056, .056]); for (const s of [1, -1]) part(grand, box(r - HALF - .002, .040, .112), m('body'), [s * (r + HALF + .002) / 2, T - .024, .056]); part(grand, box(HALF * 2 + .004, .006, .008), m('trim'), [0, T - .041, -.004], false);
  for (const [x, z] of [[.215, .070], [-.215, .070], [.085, .485]]) { part(grand, new THREE.CylinderGeometry(.018, .011, T - .080, 16), m('leg'), [x, (T - .080) / 2 + .012, z]); part(grand, new THREE.SphereGeometry(.013, 14, 10), m('trim'), [x, .013, z]); }
  // 열린 뚜껑: 낮은 음 쪽 경첩을 축으로 들린다
  const lid = new THREE.Group(); lid.position.set(r, T + .004, 0); lid.rotation.z = -.62; grand.add(lid); part(lid, flat(outline(-.004, .125), .008), m('body'), [-r, .008, 0]); part(lid, flat(outline(.026, .155), .001), m('trim'), [-r, -.0008, 0], false); part(lid, flat(outline(.032, .161), .001), m('body'), [-r, -.0018, 0], false);
  { const a = V(-.215, T - .02, .235), b = V(r - .44 * C(.62), T + .44 * S(.62), .235), d = b.clone().sub(a), q = part(grand, new THREE.CylinderGeometry(.0042, .0042, d.length(), 8), m('trim'), [0, 0, 0]), o = grand.children.at(-1); for (const e of [q, o]) { e.position.copy(a).addScaledVector(d, .5); e.quaternion.setFromUnitVectors(V(0, 1, 0), d.clone().normalize()); } }
  // 무릎 건반
  part(board, box(HALF * 2 + .034, .024, .140), m('body'), [0, -.018, .052]); part(board, box(HALF * 2 + .034, .012, .030), m('body'), [0, -.001, .107]); for (const s of [1, -1]) part(board, box(.015, .012, .090), m('body'), [s * (HALF + .0095), -.001, .047], false); for (const s of [1, -1]) part(board, new THREE.CylinderGeometry(.006, .006, .006, 16), m('trim'), [s * .20, .008, .107]);
  // 음표
  const n = 44, G = new THREE.BufferGeometry(), A = (k, s) => { const a = new THREE.BufferAttribute(new Float32Array(n * s), s); a.setUsage(THREE.DynamicDrawUsage); G.setAttribute(k, a); return a; }; notes = { p: A('position', 3), c: A('aC', 4), s: A('aS', 2), L: Array.from({ length: n }, () => ({ t: 9, d: 1 })) };
  notes.m = new THREE.Points(G, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, uniforms: U, vertexShader: 'attribute vec4 aC; attribute vec2 aS; varying vec4 vC; varying float vA; uniform float uH; void main() { vC = aC; vA = aS.y; vec4 p = modelViewMatrix * vec4(position, 1.); gl_Position = projectionMatrix * p; gl_PointSize = aS.x * uH * .5 * projectionMatrix[1][1] / -p.z; }',
    fragmentShader: `precision highp float; varying vec4 vC; varying float vA; uniform float uKind; float seg(vec2 p, vec2 a, vec2 b) { vec2 q = p - a, d = b - a; return length(q - d * clamp(dot(q, d) / dot(d, d), 0., 1.)); }
    void main() { vec2 p = (gl_PointCoord - .5) * vec2(2., -2.); float c = cos(vA), s = sin(vA); p = mat2(c, -s, s, c) * p; float d; if (uKind < .5) { vec2 e = p - vec2(-.18, -.50); e = mat2(.92, .38, -.38, .92) * e; d = (length(e / vec2(1., .74)) - .27) * .8; d = min(d, seg(p, vec2(.06, -.42), vec2(.06, .62)) - .055); d = min(d, seg(p, vec2(.06, .60), vec2(.40, .28)) - .085 + .03 * p.x); } else if (uKind < 1.5) { float a = atan(p.x, p.y), k = 6.28318 / 5.; a = abs(mod(a + k * .5, k) - k * .5); vec2 q = length(p) * vec2(cos(a), sin(a)); vec2 t = vec2(.72, 0.), u = .34 * vec2(cos(k * .5), sin(k * .5)), n = normalize(vec2(u.y, t.x - u.x)); d = dot(q - t, n) - .06; } else { float y = p.y + .25; vec2 q = vec2(p.x + .10 * sin(p.y * 5.), y); d = y < 0. ? length(q) - .40 : abs(q.x) - .40 * pow(max(0., 1. - y / .95), .8); d *= .8; }
    float w = fwidth(p.x) * 1.2, f = smoothstep(w, -w, d), o = smoothstep(w, -w, d - .085); if (o < .01) discard; gl_FragColor = vec4(mix(vec3(1.), vC.rgb, f), o * vC.a); }` })); notes.m.frustumCulled = false; notes.m.renderOrder = 9; notes.m.visible = false; api.scene.add(notes.m); api.outlines.push(notes.m);
  api.scene.add(p);
}
KIND.pianoK = KIND.pianoS = 'piano'; POSES.push(['pianoK', 'kneel'], ['pianoS', 'sit']);

// ---------------------------------------------------------------- 무엇을 칠지
const hands = [{ c: 6, g: 6, v: 0, dip: 0, f: [0, 0, 0, 0, 0], until: [0, 0, 0, 0, 0] }, { c: 15, g: 15, v: 0, dip: 0, f: [0, 0, 0, 0, 0], until: [0, 0, 0, 0, 0] }];          // 왼손, 오른손: 가운뎃손가락이 놓인 흰 건반
let T = 0, beat = 0, bar = 0, step8 = -1, chord = [0, 4, 7], root = 0, line = 26, quiet = 9, force = 0, sung = null, cool = null;
function strike(k, dur = .3, vel = 1) {
  if (k < 0 || k >= N) return; const p = at(k), h = hands[p < (hands[0].c + hands[1].c) / 2 ? 0 : 1], o = clamp(p - h.g, -2, 2); if (Math.abs(p - h.g) > 2) h.g = clamp(p - o, 2, WHITES - 3); if (hands[1].g - hands[0].g < 5) { if (h === hands[0]) hands[1].g = Math.min(WHITES - 3, h.g + 5); else hands[0].g = Math.max(2, h.g - 5); }
  const f = clamp(Math.round(p - h.g) + 2, 0, 4); h.until[f] = T + dur; h.dip = Math.min(1, h.dip + .6 * vel); keys[k].hold = T + dur; keys[k].v = Math.max(keys[k].v, .55 + .45 * vel); if (Math.random() < .42 + .3 * (p > 11)) float(k);
}
export function spark(p, v, x, s = .07, d = 1.8, pop = false) { const o = notes?.L.find(o => o.t > o.d); if (!o) return; Object.assign(o, { t: 0, d: d * (.85 + Math.random() * .3), p: p.clone(), v, h: x, s: s * (.9 + Math.random() * .25), a: Math.random() * 6.28, pop }); notes.m.visible = true; }          // 다른 악기가 띄우는 음표: 자리와 날아가는 방향을 받는다
function float(k) { const o = notes.L.find(o => o.t > o.d); if (!o) return; Object.assign(o, { p: null, t: 0, d: 1.5 + Math.random() * .9, k, x: xOf(at(k)), a: Math.random() * 6.28, up: .32 + Math.random() * .20, dx: (Math.random() - .5) * .16, s: .066 + Math.random() * .026 }); }
const NEXT = { 0: [5, 9, 7, 2], 2: [7, 5], 5: [0, 7, 2], 7: [0, 9], 9: [5, 2, 7] }, MINOR = [2, 9], SCALE = [0, 2, 4, 7, 9];          // 다장조 화음 다섯 개를 이리저리 옮겨 다닌다
function invent(dt) {                                      // 왼손은 펼친 화음, 오른손은 가까운 음으로 옮겨 다니는 가락
  beat += dt * (music.on && music.bpm ? music.bpm : 84) / 60; const s = Math.floor(beat * 2); if (s === step8) return; step8 = s; const e = s % 8; if (e === 0) { root = pick(NEXT[root]); chord = MINOR.includes(root) ? [0, 3, 7] : [0, 4, 7]; bar++; }
  const low = root > 7 ? root - 12 + 12 : root; strike([low, low + chord[2], low + 12, low + chord[2]][e % 4] % 19, .34, e % 4 ? .5 : .9);
  if (e % 2 === 0 ? Math.random() < .85 : Math.random() < .38) { do line += pick([-3, -2, -1, 1, 2, 3]); while (!SCALE.includes(line % 12) && line > 18 && line < 35); line = clamp(line, 19, 35); if (!SCALE.includes(line % 12)) line--; strike(line, .22 + Math.random() * .3, .8); if (e === 0 && Math.random() < .5) strike(Math.min(36, line + (SCALE.includes((line + 4) % 12) ? 4 : 5)), .4, .7); }
}
function follow(dt) {                                      // 들리는 소리에서 막 커진 음을 골라 친다
  const E = hear(N); if (!E) return false; sung ??= new Float32Array(N); cool ??= new Float32Array(N); force = Math.max(0, force - dt); let top = 0; const L = []; for (let k = 0; k < N; k++) { cool[k] -= dt; const e = E[k], up = e - sung[k]; sung[k] += up * (1 - Math.exp(-dt * (up > 0 ? 14 : 5))); top = Math.max(top, e); if (keys[k].v > .3 && e > .25) keys[k].hold = Math.max(keys[k].hold, T + .06); if (up > .16 && e > .30 && cool[k] <= 0) L.push([up * (.6 + e), k]); }
  quiet += dt; if (L.length && !force) { L.sort((a, b) => b[0] - a[0]); for (const [, k] of L.slice(0, 3)) { strike(k, .16, clamp(E[k], .4, 1)); cool[k] = .16; } force = .085; quiet = 0; } return quiet < 1.4;
}
export const piano = { force: null, strike, up: false, get following() { return music.on && quiet < 1.4; } };             // up: 고개를 든 동안, force: 시험용
export function dress() { const id = styleOf(fits.look); if (id === dressed) return; dressed = id; const [body, trim, leg, inner, light, kind] = LOOKS[id]; for (const [n, h] of Object.entries({ body, trim, leg, inner })) paint[n]?.uniforms.uCol.value.fromArray(rgb(h)); light.forEach((h, i) => U.uC.value[i].fromArray(rgb(h))); U.uKind.value = kind; }
export const light3 = () => U.uC, tint = v => TINT.setRGB(v.x, v.y, v.z); const TINT = new THREE.Color(), HUE = V(); export const hue = x => x < .5 ? HUE.lerpVectors(U.uC.value[0], U.uC.value[1], x * 2) : HUE.lerpVectors(U.uC.value[1], U.uC.value[2], x * 2 - 1);

// ---------------------------------------------------------------- 치는 몸
DO.piano = (t, w, dt = 0) => {
  const K = api.state.pose === 'pianoK', c = t % 23, up = ease((c - 19) / .6) * (1 - ease((c - 22) / .6)); T += dt; piano.up = up > .4; dress(); grand.visible = K; board.visible = !K; roll.strip.visible = true;
  if (K) { deck.position.set(0, .310, .072); grand.position.set(0, 0, .068); roll.strip.position.set(0, -.031, -.009); } else { deck.position.set(0, .592, -.070); deck.rotation.x = 0; board.position.copy(deck.position); roll.strip.position.set(0, -.021, .1235); }
  if (t > .7 && !(music.on && follow(dt))) invent(dt); if (piano.force) piano.force(strike, T);
  const b = beat * Math.PI, mid = (hands[0].c + hands[1].c) / 2 - (WHITES - 1) / 2, sway = S(b / 2) * .5 + S(t * .7) * .5;
  turn('Spine', K ? .05 : .03, -.010 * mid, .022 * sway, w); turn('Chest', .05 + .012 * S(b), -.008 * mid, .020 * sway, w); turn('Neck', .10 * (1 - up) + look.y * .25 * up, -.020 * mid * (1 - up) + look.x * .35 * up, 0, w); turn('Head', (.17 + .03 * Math.abs(S(b / 2))) * (1 - up) + look.y * .3 * up, -.022 * mid * (1 - up) + look.x * .45 * up, -.05 * sway, w); api.bones.Hips.updateWorldMatrix(true, true);
  props.piano.updateWorldMatrix(true, true); const M = deck.matrixWorld, f = 1 - Math.exp(-dt * 13);
  hands.forEach((h, i) => { const L = !i, s = L ? 1 : -1, d = (h.g - h.c) * f; h.c += d; h.v += ((dt ? Math.abs(d) / dt : 0) - h.v) * f; h.dip *= Math.exp(-dt * 9); for (let j = 0; j < 5; j++) h.f[j] += ((T < h.until[j] ? 1 : 0) - h.f[j]) * (1 - Math.exp(-dt * 26));
    const lift = Math.min(.016, h.v * .0011), x = xOf(h.c); arm(L, V(x + s * .008, .050 + lift - .006 * h.dip, -.078).applyMatrix4(M), handRot(L, V(-s * (.10 - x * s * .35), -.17 + lift * 6, 1), V(-s * .05, -1, -.17)), V(s, -.72, -.30), w);
    const four = [0, 1, 2, 3].map(j => { const q = h.f[L ? 3 - j : j + 1]; return [.20 + .05 * j * .4 + .24 * q, .52 - .08 * q, .30]; }), th = h.f[L ? 4 : 0]; fingers(L, four, [.18 + .16 * th, .15 + .1 * th, .1], w, .07); });
  // 건반과 빛
  tick += dt * RATE; const rows = Math.min(ROWS, Math.floor(tick)); tick -= Math.floor(tick); keys.forEach((k, i) => { const on = T < k.hold; k.v += ((on ? Math.max(.75, k.v) : 0) - k.v) * (1 - Math.exp(-dt * (on ? 40 : 9))); k.g.rotation.x = (on ? .045 : 0) * Math.min(1, k.v * 1.4); k.m.uniforms.uCol.value.copy(k.base).lerp(hue(at(i) / WHITES), Math.min(1, k.v * (k.b ? .9 : .75))); });
  for (let r = 0; r < rows; r++) { head = (head + 1) % ROWS; for (let i = 0; i < N; i++) roll.D[head * N + i] = T < keys[i].hold ? 255 * Math.min(1, keys[i].v) : 90 * keys[i].v * (keys[i].v > .4); } if (rows) roll.T.needsUpdate = true; U.uHead.value = head + tick;
};
export function livePiano(dt) {                            // 떠오르는 음표: 그만 친 뒤에도 끝까지 올라가 사라진다
  if (!notes) return; const on = KIND[api.state.pose] === 'piano'; if (!on && !notes.m.visible) return; let any = false; U.uH.value = api.renderer.domElement.height; const D = deck.position;
  notes.L.forEach((o, i) => { const k = (o.t += dt) / o.d; if (k >= 1) { notes.s.array[i * 2] = 0; return; } any = true; const e = 1 - (1 - k) ** 1.7; if (o.p) { const j = o.pop ? .5 * S(Math.PI * Math.min(1, k * 1.6)) * .22 : 0; notes.p.array.set([o.p.x + o.v.x * e + .02 * S(o.a + o.t * 3), o.p.y + o.v.y * e * 1.6 + j, o.p.z + o.v.z * e], i * 3); } else notes.p.array.set([o.x + o.dx * e + .022 * S(o.a + o.t * 3), D.y + .05 + o.up * e, D.z + .088 + .02 * C(o.a)], i * 3); hue(o.p ? o.h : at(o.k) / WHITES); notes.c.array.set([HUE.x, HUE.y, HUE.z, Math.min(1, k * 8) * (1 - ease((k - .6) / .4))], i * 4); notes.s.array.set([o.s * (.6 + .4 * Math.min(1, k * 5)), .28 * S(o.a + o.t * 2.4)], i * 2); }); notes.m.visible = any; for (const a of [notes.p, notes.c, notes.s]) a.needsUpdate = any;
}
