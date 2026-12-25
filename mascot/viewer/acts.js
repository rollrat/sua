// 소품(통기타, 폰)과 새 동작. 손은 매 프레임 소품 위치에 맞춰 풀어서(IK) 몸이 흔들려도 떨어지지 않는다
import { api } from './app.js';
const { THREE, G, state } = api, V = (x, y, z) => new THREE.Vector3(x, y, z), E = (x, y, z) => new THREE.Quaternion().setFromEuler(new THREE.Euler(x, y, z, 'YXZ'));
const clamp = THREE.MathUtils.clamp, ease = x => x * x * (3 - 2 * x);

// ---------------------------------------------------------------- 재질: 캐릭터와 같은 두 톤 음영 + 외곽선
const VS = 'varying vec3 vP, vN; uniform float uW; void main() { vN = normalize(mat3(modelMatrix) * normal); vec4 w = modelMatrix * vec4(position, 1.); w.xyz += vN * uW; vP = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }';
const FS = `precision highp float; precision highp sampler2D; uniform sampler2D tSh; uniform mat4 uShM; uniform vec3 uL, uCol; varying vec3 vP, vN;
void main() { vec3 n = normalize(vN); vec4 q = uShM * vec4(vP + n * .004, 1.); vec2 c = q.xy * .5 + .5; float z = q.z * .5 + .5, s = 0.; for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) s += step(z - .002, texture2D(tSh, c + vec2(x, y) * 1.6 / 2048.).r); s /= 9.;
  gl_FragColor = vec4(mix(uCol * vec3(.70, .66, .74), uCol, smoothstep(.0, .2, dot(n, uL)) * mix(.35, 1., s)), 1.); }`;
export const toon = hex => { const c = parseInt(hex.slice(1), 16); return new THREE.ShaderMaterial({ uniforms: { ...G, uW: { value: 0 }, uCol: { value: V(c >> 16, c >> 8 & 255, c & 255).divideScalar(255) } }, vertexShader: VS, fragmentShader: FS }); };
export const ink = new THREE.ShaderMaterial({ uniforms: { uW: { value: .0022 } }, vertexShader: VS, fragmentShader: 'void main() { gl_FragColor = vec4(.17, .11, .10, 1.); }', side: THREE.BackSide });
export function part(g, geo, mat, at = [0, 0, 0], line = true) {
  const m = new THREE.Mesh(geo, mat); m.position.set(...at); m.frustumCulled = false; m.renderOrder = 2; g.add(m);
  if (line) { const o = new THREE.Mesh(geo, ink); o.position.copy(m.position); o.frustumCulled = false; o.renderOrder = 3.5; g.add(o); api.outlines.push(o); } return m;
}
const box = (x, y, z) => new THREE.BoxGeometry(x, y, z), disc = r => new THREE.CircleGeometry(r, 32);

// 기타 좌표: +X 넥 쪽, +Y 위, +Z 줄이 있는 앞면. 원점은 몸통 가운데
const FRONT = .035, NECK = [.18, .455];
function makeGuitar() {
  const g = new THREE.Group(), half = [[-.2, 0], [-.19, .062], [-.15, .115], [-.09, .134], [-.02, .110], [.03, .087], [.08, .092], [.125, .099], [.16, .080], [.177, .04]];
  const P = [...half, [.18, 0], ...half.slice(1).reverse().map(([x, y]) => [x, -y])].map(p => new THREE.Vector2(...p)), shape = new THREE.Shape(new THREE.SplineCurve([...P, P[0]]).getPoints(96));
  const wood = toon('#e2ad68'), side = toon('#8f4f2b'), dark = toon('#3a2620'), neck = toon('#a4673c'), pale = toon('#f1e6cf'), steel = toon('#d8dbe2');
  const body = new THREE.ExtrudeGeometry(shape, { depth: .062, bevelThickness: .004, bevelSize: .004, bevelSegments: 2, steps: 1 }); body.translate(0, 0, -.031); part(g, body, [wood, side]);
  part(g, new THREE.RingGeometry(.036, .043, 40), pale, [.055, 0, FRONT + .0012], false); part(g, disc(.036), dark, [.055, 0, FRONT + .0012], false);
  const guard = new THREE.Shape(); guard.moveTo(.03, -.040); guard.bezierCurveTo(-.03, -.05, -.05, -.085, -.015, -.092); guard.bezierCurveTo(.02, -.09, .05, -.07, .062, -.044); part(g, new THREE.ShapeGeometry(guard), dark, [0, 0, FRONT + .001], false);
  part(g, box(.022, .092, .008), dark, [-.10, 0, FRONT + .004]); part(g, box(.004, .066, .004), pale, [-.095, 0, FRONT + .009], false);
  part(g, box(NECK[1] - NECK[0] + .02, .040, .020), neck, [(NECK[0] + NECK[1]) / 2 - .01, 0, FRONT - .006]); part(g, box(NECK[1] - .10, .042, .006), dark, [(NECK[1] + .10) / 2, 0, FRONT + .006], false);
  for (let i = 1; i <= 14; i++) part(g, box(.0018, .040, .0015), steel, [NECK[1] - .55 * (1 - 2 ** (-i / 12)), 0, FRONT + .0095], false);
  for (const i of [3, 5, 7, 9]) part(g, disc(.0035), pale, [NECK[1] - .55 * (1 - 2 ** (-(i - .5) / 12)), 0, FRONT + .0096], false);
  part(g, box(.005, .042, .010), pale, [NECK[1], 0, FRONT + .006], false); const head = new THREE.Group(); head.position.set(NECK[1], 0, FRONT - .002); head.rotation.y = .18; g.add(head); part(head, box(.105, .056, .014), side, [.054, 0, 0]);
  for (const s of [-1, 1]) for (const i of [0, 1, 2]) part(head, box(.012, .016, .010), steel, [.022 + i * .032, s * .036, 0]);
  for (let i = 0; i < 6; i++) part(g, box(NECK[1] + .10, .0011, .0011), steel, [(NECK[1] - .10) / 2, (i - 2.5) * .0066, FRONT + .0115], false);
  g.position.set(-.075, -.085, .158); g.quaternion.copy(E(-.10, -.20, .30)); return g;
}
function makePhone() { const g = new THREE.Group(); part(g, box(.132, .009, .066), toon('#f2b8c6')); part(g, box(.120, .001, .058), toon('#dff1ff'), [0, -.0051, 0], false); part(g, box(.020, .004, .024), toon('#4a3c48'), [-.048, .006, .014], false); g.position.set(-.075, -.024, .002); g.quaternion.copy(E(0, .12, 0)); return g; }

// ---------------------------------------------------------------- 팔 IK
let bones; const A = V(), B = V(), C = V(), D = V(), N = V(), Zv = V(), M = new THREE.Matrix4(), qp = new THREE.Quaternion(), qu = new THREE.Quaternion(), ql = new THREE.Quaternion();
const basis = (x, y) => { Zv.crossVectors(x, y); return M.makeBasis(x, y, Zv); };
export function handRot(L, fingers, palm) {                       // 손가락 방향과 손바닥이 보는 방향 -> 손의 월드 회전 (T 포즈: 손가락 ±X, 손바닥 -Y)
  const x = fingers.clone().normalize().multiplyScalar(L ? 1 : -1), y = palm.clone().negate(); y.addScaledVector(x, -y.dot(x)).normalize(); return new THREE.Quaternion().setFromRotationMatrix(basis(x, y));
}
export function arm(L, wrist, hand, pole, w = 1) {
  const s = L ? '_L' : '_R', U = bones['UpperArm' + s], Lo = bones['LowerArm' + s], H = bones['Hand' + s], k = L ? 1 : -1, a = .224, b = .204;
  U.getWorldPosition(A); D.copy(wrist).sub(A); const d = clamp(D.length(), .06, a + b - .003); D.normalize(); const x = (a * a - b * b + d * d) / (2 * d), h = Math.sqrt(Math.max(0, a * a - x * x));
  C.copy(pole).addScaledVector(D, -C.copy(pole).dot(D)).normalize(); B.copy(D).multiplyScalar(x).addScaledVector(C, h); N.copy(D).multiplyScalar(d).sub(B).normalize(); B.normalize();
  const X1 = B.clone().multiplyScalar(k), X2 = N.clone().multiplyScalar(k), Y = V().crossVectors(B, N).multiplyScalar(-k).normalize();
  qu.setFromRotationMatrix(basis(X1, Y)); ql.setFromRotationMatrix(basis(X2, Y)); U.parent.getWorldQuaternion(qp);
  U.quaternion.slerp(qp.invert().multiply(qu), w); Lo.quaternion.slerp(qu.clone().invert().multiply(ql), w); H.quaternion.slerp(ql.clone().invert().multiply(hand), w); U.updateWorldMatrix(false, true);
}
export function fingers(L, curl, thumb = [0, 0, 0], w = 1, spread = 0) {          // curl: 검지부터 새끼까지 [첫 마디, 둘째, 셋째]
  const s = L ? '_L' : '_R', k = L ? -1 : 1; ['Index', 'Middle', 'Ring', 'Little'].forEach((n, i) => curl[i].forEach((c, j) => bones[n + (j + 1) + s]?.quaternion.slerp(E(0, j ? 0 : k * spread * (i - 1.5), k * c), w)));
  thumb.forEach((c, j) => bones[`Thumb${j + 1}${s}`]?.quaternion.slerp(E(0, -k * c, k * c * .3), w));
}

// ---------------------------------------------------------------- 동작
const makeWand = () => { const g = new THREE.Group(), P = [[0, -.045], [.0052, -.045], [.0058, -.030], [.0044, -.024], [.0058, -.016], [.0050, .010], [.0036, .016], [.0030, .10], [.0016, .205], [0, .206]].map(p => new THREE.Vector2(...p)); part(g, new THREE.LatheGeometry(P, 12), toon('#7a4b2c')); g.position.set(-.072, -.024, -.002); g.quaternion.setFromUnitVectors(V(0, 1, 0), V(-.42, -.05, .90).normalize()); return g; };
export const props = {}; const CHORD = [[.345, [.95, .95, .7], [.8, 1.1, .7], [1., 1., .7], [.6, .6, .4]], [.315, [.75, 1.1, .7], [1., 1., .8], [.75, 1.05, .7], [.8, .9, .5]], [.345, [1., 1., .8], [1., 1., .7], [.7, 1.1, .6], [.5, .5, .4]], [.285, [.9, 1., .7], [.75, 1.1, .7], [.95, .95, .7], [.95, .95, .6]]];
const gx = { at: CHORD[0][0], c: CHORD[0].slice(1).map(a => a.slice()) }, KICK = [1, 0, 1, 1, 0, 1, 1, 1];          // KICK: 8분음표마다 줄을 치는지 (D _ D U _ U D U)
export const strum = { e: 0, chord: 0, at: .3, hit: e => KICK[(e % 8 + 8) % 8] };          // 지금 치는 줄: 빛 효과가 읽는다
export function playGuitar(beat, w, dt, g = props.guitar, solo = 0) {          // solo: 0~1, 왼손이 몸통 쪽으로 올라가고 오른손은 잘게 친다
  const m = g.matrixWorld, dir = v => v.transformDirection(m), at = v => v.applyMatrix4(m); g.updateWorldMatrix(true, false);
  const c = CHORD[Math.floor(beat / 4) % CHORD.length], f = dt ? 1 - Math.exp(-dt * 16) : 1; gx.at += (c[0] + (.225 + .045 * Math.sin(beat * Math.PI / 2) + .012 * Math.sin(beat * 7) - c[0]) * solo - gx.at) * f; gx.c.forEach((a, i) => a.forEach((_, j) => { a[j] += (c[i + 1][j] - a[j]) * f; }));
  arm(true, at(V(gx.at - .004, -.085, FRONT + .024)), handRot(true, dir(V(.10, .92, .12)), dir(V(0, .1, -1))), V(.45, -1, -.15), w); fingers(true, gx.c, [.55, .5, .3], w);
  const e = beat * 2; strum.e = e + .5; strum.chord = Math.floor(beat / 4) % CHORD.length; strum.at = gx.at + .012; const hit = KICK[Math.floor(e) % 8], s = Math.cos(e * Math.PI) * .026 * (1 - solo) + Math.cos(e * Math.PI * 2) * .009 * solo, lift = hit ? 0 : .012;          // 팔은 늘 박자대로 오르내리고, 안 치는 박에는 줄에서 살짝 뜬다
  arm(false, at(V(.0, .078 + s, FRONT + .034 + lift)), handRot(false, dir(V(.62, -.76 + s * 5, -.16)), dir(V(.05, -.1, -1))), V(-1, -.25, -.25), w); fingers(false, [[.45, .5, .2], [.6, .6, .3], [.7, .7, .4], [.75, .7, .4]], [.45, .2, .1], w);
}
function holdPhone(t, w) {
  const u = bones.UpperChest, m = u.matrixWorld, at = v => v.applyMatrix4(m), dir = v => v.transformDirection(m);
  arm(false, at(V(-.075, -.085, .20)), handRot(false, dir(V(.30, .80, .42)), dir(V(.12, .45, -.88))), V(-.7, -1, -.3), w); const tap = Math.max(0, Math.sin(t * 5.3)) * Math.max(0, Math.sin(t * .9 + 1)); fingers(false, [[.35, .7, .4], [.4, .75, .4], [.45, .8, .4], [.5, .8, .4]], [.75 + .15 * tap, .45 + .3 * tap, .2], w);
  if (state.pose === 'phone') { arm(true, at(V(-.035, -.155, .135)), handRot(true, dir(V(-1, .12, .1)), dir(V(0, -.1, -1))), V(1, -.7, -.1), w); fingers(true, [[.3, .5, .3], [.35, .5, .3], [.35, .5, .3], [.4, .5, .3]], [.2, .1, 0], w); }
}
function castSpell(t, w) {                                 // 지팡이로 원을 그리다가 앞으로 뻗는다 (3.2초마다)
  const m = bones.UpperChest.matrixWorld, c = t % 3.2, a = c * 5.2, k = ease(clamp((c - 2.1) / .22, 0, 1)) * (1 - ease(clamp((c - 2.75) / .4, 0, 1))), mix = (p, q) => p + (q - p) * k;
  arm(false, V(mix(-.215 + .045 * Math.cos(a), -.20), mix(.045 + .045 * Math.sin(a), .035), mix(.215, .315)).applyMatrix4(m), handRot(false, V(mix(-.25 + .2 * Math.cos(a), -.18), mix(.35 + .2 * Math.sin(a), -.25), .9).transformDirection(m), V(.95, .1, .2).transformDirection(m)), V(-.8, -1, -.2), w); fingers(false, [[.9, 1.1, .6], [1.1, 1.2, .7], [1.2, 1.2, .7], [1.2, 1.2, .7]], [.7, .4, .3], w);
}
const tip = V(); export const wand = { on: false, burst: false, tip };
export const extra = [], DO = {}, POSES = [['sitE', 'sit'], ['guitarS', 'sit'], ['phoneS', 'sit'], ['sleepS', 'sit'], ['guitarK', 'kneel'], ['crouchK', 'squat'], ['sleepK', 'kneel'], ['phone', 'stand'], ['spell', 'stand'], ['spellS', 'sit']];          // 다른 파일이 더 넣는다: DO는 종류마다 손과 소품을 놓는 함수, POSES는 [이름, 바탕 자세]
export const KIND = { lieB: 'sleep', spell: 'wand', spellS: 'wand', guitarK: 'guitar', guitarS: 'guitar', phone: 'phone', phoneS: 'phone', sleepK: 'sleep', sleepS: 'sleep', sitE: 'sit', crouchK: 'crouch' }, SITS = /S$|E$|^broom$/; export const turn = (n, x, y, z, w) => bones[n].quaternion.premultiply(E(x * w, y * w, z * w));
export const kindOf = id => KIND[id];
let seen = '', age = 0; export let clock = 0; export const recount = () => { clock = 0; }, under = [], music = { on: false, bpm: 0, at: 0, lock: 0, level: 1, hush: false, drop: 0 };          // clock: 지금까지 센 박자.  at: 가장 최근 '쿵'의 시각(ms), level: 노래의 세기 0~2, drop: 이 시각까지는 터지는 부분
function overlay(kind, t, w, dt, look) {
  const s = Math.sin; if (!kind) return;
  turn('Spine', .008 * s(t * 1.55), .012 * s(t * .62), .006 * s(t * .62), w); turn('Chest', -.012 * s(t * 1.55), .010 * s(t * .62), 0, w);
  if (kind === 'sit' || kind === 'crouch' || kind === 'wand' || kind === 'broom' || kind === 'guitar' || kind === 'phone' && t % 11 > 9) { const k = kind === 'guitar' ? .35 : 1; turn('Neck', look.y * .35 * k, look.x * .35 * k, 0, w); turn('Head', look.y * .45 * k, look.x * .5 * k, .018 * s(t * .47), w); }
  if (SITS.test(state.pose)) for (const [sd, p] of [['_L', 0], ['_R', 2.4]]) turn('LowerLeg' + sd, .16 * s(t * 1.9 + p) - .04, 0, 0, w * (kind === 'sleep' ? .15 : .55 + .45 * s(t * .23)));
  if (kind === 'guitar') { const b = clock * Math.PI; turn('Head', .10 + .05 * Math.abs(s(b)), -.10, .05 * s(b / 2), w); turn('Neck', .05, -.06, .03 * s(b / 2), w); turn('Chest', 0, 0, .018 * s(b / 2), w); }
  if (kind === 'phone') { turn('Neck', .16, -.03, 0, w); turn('Head', .20, -.05, .03 * s(t * .7), w); }
  if (kind === 'sleep') { const n = (t % 5.2) / 5.2, nod = n < .8 ? ease(n / .8) : 1 - ease((n - .8) / .2); turn('Neck', .10 + .16 * nod, 0, .05, w); turn('Head', .12 + .26 * nod, 0, .08 + .04 * nod, w); turn('Spine', .05 * nod, 0, .02 * nod, w); if (state.pose !== 'lieB') for (const sd of ['_L', '_R']) turn('UpperArm' + sd, -(.03 + .06 * nod) * (state.pose === 'sleepS' ? .3 : 1), 0, 0, w); }          // 고개를 떨구는 만큼 팔을 들어 손이 허벅지에 파묻히지 않게 한다
  for (const f of under) f(kind, w, dt); bones.UpperChest.updateWorldMatrix(true, true); if (kind === 'guitar') playGuitar(clock, w, dt); else if (kind === 'phone') holdPhone(t, w); else if (kind === 'wand') castSpell(t, w); else DO[kind]?.(t, w, dt);
}
export const seat = { indoors: false, view: 0 };                     // 방 안 침대에 앉을 때는 창 모서리로 가리지 않는다
export const SEAT = .4128;                                 // 앉은 면의 높이(m). main.js의 SEAT와 같다
const ledge = new THREE.Mesh(box(3, SEAT, .7), new THREE.MeshBasicMaterial({ colorWrite: false })); ledge.position.set(0, SEAT / 2, .073 - .35); ledge.renderOrder = -5; ledge.frustumCulled = false; ledge.visible = false; api.scene.add(ledge); api.outlines.push(ledge);          // 창 모서리 자리: 보이지 않고 뒤에 있는 것만 가린다
// 창 앞면에 지는 다리 그림자
const shade = new THREE.Mesh(new THREE.PlaneGeometry(1.4, SEAT + .06), new THREE.ShaderMaterial({ transparent: true, depthWrite: false, uniforms: { ...G }, vertexShader: 'varying vec3 vP; void main() { vec4 w = modelMatrix * vec4(position, 1.); vP = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }',
  fragmentShader: `precision highp float; precision highp sampler2D; uniform sampler2D tSh; uniform mat4 uShM; varying vec3 vP; void main() { vec4 q = uShM * vec4(vP, 1.); vec2 c = q.xy * .5 + .5; float z = q.z * .5 + .5, s = 0.; for (int y = -4; y <= 4; y++) for (int x = -4; x <= 4; x++) s += step(z - .001, texture2D(tSh, c + vec2(x, y) * 3. / 2048.).r); gl_FragColor = vec4(.05, .06, .14, .30 * smoothstep(-.055, .06, vP.y) * (1. - s / 81.)); }` }));
shade.position.set(0, (SEAT - .06) / 2, .0745); shade.renderOrder = 1; shade.frustumCulled = false; shade.visible = false; api.scene.add(shade); api.outlines.push(shade);
export function setup() {
  bones = api.bones; props.guitar = makeGuitar(); bones.UpperChest.add(props.guitar); props.phone = makePhone(); bones.Hand_R.add(props.phone); props.wand = makeWand(); bones.Hand_R.add(props.wand); for (const p in props) props[p].visible = false;
  const zero = { x: 0, y: 0 }, was = state.pose, keep = Object.values(bones).map(b => [b, b.quaternion.clone()]), hip = bones.Hips.position.clone();
  for (const [id, base] of POSES) {
    const K = api.clips[base].keys[0], rot = {}; for (const n in bones) if (!/^(Hair|Bangs|Skirt)/.test(n)) K.rot[n] ? bones[n].quaternion.copy(K.rot[n]) : bones[n].quaternion.identity(); bones.Hips.position.copy(V(0, .88, -.002)).add(K.hips); bones.Hips.updateWorldMatrix(true, true);
    state.pose = id; if (id !== 'sitE') overlay(KIND[id], 0, 1, 0, zero); for (const n in bones) if (!/^(Hair|Bangs|Skirt|Eye|ShoulderHalf|Elbow|Forearm|HipSwing|KneeBend)/.test(n)) rot[n] = bones[n].quaternion.clone();
    if (id !== 'sitE') { for (const n of ['Neck', 'Head', 'Spine', 'Chest']) rot[n] = (K.rot[n] || new THREE.Quaternion()).clone(); } api.clips[id] = { id, loop: false, dur: 0, keys: [{ t: 0, hips: K.hips.clone(), rot }] };
  }
  state.pose = was; for (const [b, q] of keep) b.quaternion.copy(q); bones.Hips.position.copy(hip); bones.Hips.updateWorldMatrix(true, true);
}
export const look = { x: 0, y: 0, tx: 0, ty: 0, pet: 0, side: 0 }; let pet = 0;          // pet: 쓰다듬는 중(0~1), side: 손이 있는 쪽
api.over = dt => {                                         // 원래 자세가 정해진 뒤, 머리카락과 치마를 계산하기 전
  if (state.pose !== seen) { seen = state.pose; age = 0; } age += dt; const kind = KIND[seen], f = 1 - Math.exp(-dt * 4); look.x += (look.tx - look.x) * f; look.y += (look.ty - look.y) * f;
  clock = music.on && music.bpm ? clock + dt * music.bpm / 60 : clock + dt * 96 / 60; if (music.on && music.at && music.lock) { const e = (performance.now() - music.at) / 6e4 * music.bpm - clock; clock += (e - Math.round(e)) * (1 - Math.exp(-dt * 3)); }          // 정수가 되는 순간이 '쿵'과 겹치게 조금씩 당긴다
  overlay(kind, age, ease(clamp((age - .15) / .6, 0, 1)), dt, look);
  pet += (look.pet - pet) * (1 - Math.exp(-dt * 7)); if (pet > .01) { turn('Neck', .06, 0, -.05 * look.side, pet); turn('Head', .10 + .02 * Math.sin(age * 5), 0, -.13 * look.side, pet); }
  for (const f of extra) f(dt);          // 자세가 바뀌어도 이어지는 움직임 (jump.js)
  const flat = seen === 'proneF'; ledge.visible = (flat ? age > .1 : /S$|E$/.test(seen) && age > .35) && !seat.indoors; shade.visible = ledge.visible && !flat; if (flat) { ledge.scale.z = .01; ledge.rotation.y = seat.view; ledge.position.set(.073 * Math.sin(seat.view), SEAT / 2, .073 * Math.cos(seat.view)); } else if (ledge.scale.z < 1) { ledge.scale.z = 1; ledge.rotation.y = 0; ledge.position.set(0, SEAT / 2, .073 - .35); }          // 엎드리면 몸이 창 뒤로 뻗으므로 앞면만 남긴다
  for (const p in props) { const k = kind === p ? ease(clamp((age - .3) / .3, 0, 1)) : 0; props[p].visible = k > 0; if (k) props[p].scale.setScalar(Math.max(.01, k)); }
  wand.on = kind === 'wand' && age > .7; if (wand.on) { props.wand.updateWorldMatrix(true, false); tip.set(0, .205, 0).applyMatrix4(props.wand.matrixWorld); wand.burst = age % 3.2 > 2.25 && age % 3.2 < 2.6; }
};
