// 도마뱀 강아지: 새티스팩토리의 Lizard Doggo를 본떠 인형처럼 귀엽게 새로 빚은 팬 모델.  길이 1 = 발바닥에서 정수리까지, 앞은 +Z
import { api } from './app.js';
import { toon, ink } from './acts.js';
const { THREE } = api, S = Math.sin, C = Math.cos, { clamp, smoothstep: sm } = THREE.MathUtils, SIZE = .168, RAW = c => new THREE.Vector3(parseInt(c.slice(1, 3), 16), parseInt(c.slice(3, 5), 16), parseInt(c.slice(5, 7), 16)).divideScalar(255);
const OR = RAW('#f0854a'), RED = RAW('#e67440'), PALE = RAW('#fbc49c'), WH = RAW('#fff8ef'), GR = RAW('#f3e6da'), PINK = RAW('#f79a86');
const G = (p, x, y, z) => { const g = new THREE.Group(); g.position.set(x, y, z); p.add(g); return g; }, mixc = (a, b, k) => a.clone().lerp(b, clamp(k, 0, 1));
let hide;          // 두 톤 음영에 꼭짓점 색을 더한 재질
function hideMat() {
  const m = toon('#ffffff');
  m.vertexShader = 'attribute vec3 tint; varying vec3 vT; varying vec3 vP, vN; uniform float uW; void main() { vT = tint; vN = normalize(mat3(modelMatrix) * normal); vec4 w = modelMatrix * vec4(position, 1.); vP = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }';
  m.fragmentShader = m.fragmentShader.replace('varying vec3 vP, vN;', `varying vec3 vP, vN, vT;`)
    .replace('gl_FragColor =', 'vec3 col = vT; gl_FragColor =').replaceAll('uCol', 'col').replace('uniform vec3 uL, col;', 'uniform vec3 uL;');
  return m;
}
/* 구를 빚는다: shape(방향) -> 위치, paint(방향, 위치) -> 색 */
function clay(g, shape, paint, at = [0, 0, 0], nu = 40, nv = 28, line = true) {
  const geo = new THREE.SphereGeometry(1, nu, nv), P = geo.attributes.position, n = P.count, tint = new Float32Array(n * 3), d = new THREE.Vector3();
  for (let i = 0; i < n; i++) { d.fromBufferAttribute(P, i); const p = shape(d), c = paint(d, p); P.setXYZ(i, ...p); tint.set([c.x, c.y, c.z], i * 3); }
  geo.computeVertexNormals(); const N = geo.attributes.normal, w = nu + 1; for (let j = 0; j <= nv; j++) { const a = j * w, b = a + nu, x = N.getX(a) + N.getX(b), y = N.getY(a) + N.getY(b), z = N.getZ(a) + N.getZ(b), l = Math.hypot(x, y, z) || 1; N.setXYZ(a, x / l, y / l, z / l); N.setXYZ(b, x / l, y / l, z / l); }          // 이음매
  geo.setAttribute('tint', new THREE.BufferAttribute(tint, 3)); return put(g, geo, hide, at, line);
}
function put(g, geo, mat, at, line) { const m = new THREE.Mesh(geo, mat); m.position.set(...at); m.frustumCulled = false; m.renderOrder = 2; g.add(m); if (line) { const o = new THREE.Mesh(geo, ink); o.position.copy(m.position); o.frustumCulled = false; o.renderOrder = 3.5; g.add(o); api.outlines.push(o); } return m; }
const blob = (g, r, mat, at, line = false) => put(g, new THREE.SphereGeometry(1, 18, 12).scale(...r), mat, at, line), egg = (x, y, z) => d => [d.x * x, d.y * y, d.z * z], one = c => () => c;
const mottle = (x, y, z) => .5 + .25 * (S(x * 19 + z * 7) * C(y * 23 - x * 5) + S(z * 17 + y * 11)), skin = (x, y, z) => mixc(mixc(OR, RED, .35), RAW('#f59058'), mottle(x, y, z));
let all, body, head, jaw, tongue; const eyes = [], legs = [], ears = [], tail = [], e = { a: 0, v: 0, yaw: 0, sway: 0, sv: 0, out: 0, wag: 0 };
const plate = (g, at, w, l, tilt) => { const m = clay(g, d => [d.x * w * (1 - .16 * d.z), d.y * (d.y > 0 ? w * .52 : w * .20), d.z * l], (d, p) => { return mixc(mixc(PALE, OR, sm(d.z, -.1, .9)), WH, sm(-d.z, .45, .62)); }, at, 24, 16); for (const c of g.children.slice(-2)) c.rotation.x = tilt; return m; };
/* 귀: 매 프레임 모양을 바꾸는 가는 끈 하나 */
const RN = 16, RS = 8, rope = i => .0215 + .004 * S(i / RN * 3.1) + .010 * sm(i / RN, .72, .95) - .032 * sm(i / RN, .90, 1.0);
function makeEar(s) {
  const geo = new THREE.BufferGeometry(), n = (RN + 1) * RS, ix = [], tint = new Float32Array(n * 3); for (let i = 0; i <= RN; i++) for (let j = 0; j < RS; j++) { const c = mixc(mixc(OR, RED, .3 + .35 * S(i * 1.7) ** 2), RAW('#f59058'), j / RS); tint.set([c.x, c.y, c.z], (i * RS + j) * 3); if (i < RN) { const a = i * RS + j, b = i * RS + (j + 1) % RS; ix.push(a, b, a + RS, b, b + RS, a + RS); } }
  geo.setAttribute('position', new THREE.BufferAttribute(new Float32Array(n * 3), 3)); geo.setAttribute('normal', new THREE.BufferAttribute(new Float32Array(n * 3), 3)); geo.setAttribute('tint', new THREE.BufferAttribute(tint, 3)); geo.setIndex(ix); put(head, geo, hide, [0, 0, 0], true); ears.push([geo, s]);
}
function bendEar([geo, s], lift, sway, t, len) {
  const P = geo.attributes.position, N = geo.attributes.normal; let x = s * .215, y = .055, z = -.045;
  for (let i = 0; i <= RN; i++) {
    const k = i / RN, a = s * ((.62 * (1 - k) ** 5 + .02 + .05 * k) + lift * (1.25 + .25 * k)) + sway * (.25 + .75 * k) + .018 * S(t * 1.7 + k * 3 + s), dx = S(a), dy = -C(a), r = rope(i); if (i) { x += dx * len / RN; y += dy * len / RN; z += (.10 * (1 - k)) * len / RN; }
    for (let j = 0; j < RS; j++) { const q = j / RS * 2 * Math.PI, c = C(q), w = S(q), nx = -dy * c, ny = dx * c, o = i * RS + j; P.setXYZ(o, x + nx * r, y + ny * r, z + w * r); N.setXYZ(o, nx, ny, w); }
  } P.needsUpdate = N.needsUpdate = true;
}
export function makeDoggo() {
  hide = hideMat(); const root = new THREE.Group(), K = { k: toon('#241614'), r: toon('#6b3a2c'), b: toon('#63b4e4'), h: toon('#ffffff'), m: toon('#8c3f3a'), p: toon('#fba596') };
  all = G(root, 0, 0, 0); all.scale.setScalar(SIZE); body = G(all, 0, 0, .04);
  // 몸통: 가슴이 크고 허리가 살짝 들어간 긴 통.  가슴과 배는 가로 주름이 잡힌 흰색
  const trunk = G(body, 0, -.13, 0); trunk.scale.z = .74; const chest = (x, y, z) => .5 + .5 * S(y * 62 + Math.abs(x) * 9), white = (x, y, z, nz, ny) => sm(nz * .95 - ny * .75 - Math.abs(x) * 2.2, .22, .34);
  clay(trunk, d => { const z = d.z * .43 - .06, k = d.z, rx = .185 + .035 * sm(k, .1, .75) - .025 * Math.exp(-((k + .05) ** 2) / .06), ry = .195 + .045 * sm(k, .1, .75) - .02 * Math.exp(-((k + .05) ** 2) / .06), f = Math.sqrt(Math.max(0, 1 - Math.abs(k) ** 3.2)) / Math.max(.001, Math.hypot(d.x, d.y)); return [d.x * f * rx, .47 + d.y * f * ry, z]; },
    (d, [x, y, z]) => mixc(skin(x, y, z), mixc(GR, WH, chest(x, y, z)), white(x, y, z, d.z, d.y)), [0, 0, 0], 48, 40);
  clay(trunk, d => [d.x * .165, .62 + d.y * .20, .235 + d.z * .150], (d, [x, y, z]) => mixc(skin(x, y, z), mixc(GR, WH, chest(x, y, z)), white(x, y - .1, z, d.z, d.y * .4)), [0, 0, 0], 36, 28, false);
  for (const [z, thigh] of [[.150, 0], [-.235, 1]]) for (const s of [1, -1]) {
    const l = G(body, s * .135, .27, z); clay(l, d => { const k = (1 - d.y) / 2, r = thigh ? .112 - .030 * sm(k, .15, .7) : .092 - .010 * sm(k, .2, .7), f = Math.sqrt(Math.max(0, 1 - Math.abs(d.y) ** 4)) / Math.max(.001, Math.hypot(d.x, d.z)); return [d.x * f * r, .09 - k * .33, d.z * f * r * (thigh ? 1.15 - .15 * k : 1) + (thigh ? -.05 * S(k * 3.1) : 0)]; }, (d, [x, y, z]) => skin(x + s, y, z), [0, 0, 0], 22, 20);
    clay(l, egg(.082, .046, .102), (d, p) => skin(...p), [0, -.226, .026], 20, 14); legs.push(l);
  }
  // 등에서 꼬리까지 겹쳐 덮인 껍질판
  plate(trunk, [0, .690, .100], .150, .125, .22); plate(trunk, [0, .690, -.060], .150, .125, .14); plate(trunk, [0, .675, -.215], .138, .118, .05); plate(trunk, [0, .635, -.350], .120, .105, -.12);
  let at = G(trunk, 0, .555, -.420); for (let i = 0; i < 6; i++) {
    const w = .100 - i * .0125, l = .112 - i * .004; tail.push(at); clay(at, egg(w * .86, w * .80, l * .80), (d, p) => mixc(skin(p[0], p[1], p[2] - i), WH, sm(-d.y, .1, .5)), [0, 0, -l * .45], 20, 14); plate(at, [0, w * .42, -l * .42], w * 1.08, l * .80, .06);
    if (i < 5) at = G(at, 0, 0, -l); else for (const s of [1, 0, -1]) { const f = G(at, s * .012, .004, -l * .95); f.rotation.y = -s * .34; clay(f, d => [d.x * .030 * (1 - d.z * .35), d.y * .010, d.z * .078 - .055], d => mixc(PALE, d.z < -.4 ? WH : OR, d.z < -.4 ? .6 : .35), [0, 0, 0], 14, 10); }
  }
  // 머리: 넓고 이마가 둥근 윗머리 + 따로 움직이는 턱.  눈 둘레는 움푹 팬 흰 무늬
  head = G(body, 0, .620, .185); head.scale.setScalar(1.42); const az = d => Math.atan2(Math.abs(d.x), d.z), patch = d => { const u = (az(d) - .80) / .62, top = .60, v = d.y; return sm(1 - Math.abs(u) ** 2.2, .0, .22) * sm(v, -.50, -.30) * (1 - sm(v + .30 * u * u, top - .06, top + .06)); };
  clay(head, d => { const up = d.y > 0, a = Math.abs(d.x), wide = up ? .240 + .012 * d.y : .240, k = 1 + 0, beak = Math.exp(-((d.x / .30) ** 2)) * sm(d.z, .35, .8); return [Math.sign(d.x) * a ** (up ? .96 : .86) * wide * k, (up ? d.y ** .90 * .238 : d.y * .066 - beak * .030 * sm(-d.y, -.10, .35) + .030 * a * a * sm(-d.y, 0, .5)) , (Math.sign(d.z) * Math.abs(d.z) ** .90 * .215 + beak * .022) * k + .01]; },
    (d, p) => { const w = patch(d); return mixc(mixc(skin(p[0], p[1] + 2, p[2]), RAW('#f8a066'), .6 * sm(d.y, .3, .9)), mixc(GR, WH, sm(d.y, -.35, .15)), w); }, [0, 0, 0], 120, 72);
  blob(head, [.182, .034, .164], K.m, [0, -.042, .010]);
  jaw = G(head, 0, -.050, -.10); clay(jaw, d => { const a = Math.abs(d.x); return [Math.sign(d.x) * a ** .84 * .186, (d.y > 0 ? d.y * .024 : -((-d.y) ** .8) * .052), Math.sign(d.z) * Math.abs(d.z) ** .86 * .160 + .104]; }, (d, p) => mixc(skin(p[0] + 1, p[1], p[2]), WH, sm(d.y, -.25, .05) * .85), [0, 0, 0], 52, 28);
  tongue = G(head, .045, -.052, .175); clay(tongue, d => [d.x * .040 * (1 + .12 * d.y), d.y * .056 - .046, d.z * .013 + .030 * S((1 - d.y) * .9)], one(RAW('#63b4e4')), [0, 0, 0], 18, 14); tongue.children[0].material = K.b;
  for (const s of [1, -1]) {
    for (const [a, y, r] of [[.60, .062, .060], [1.10, .070, .036]]) { const g = G(head, s * S(a) ** .96 * .226, y, C(a) ** .90 * .200 + .006); g.rotation.set(-.06, s * a, 0, 'YXZ'); blob(g, [r, r * 1.14, r * .42], K.k, [0, 0, 0]); blob(g, [r * .70, r * .52, r * .20], K.r, [0, -r * .42, r * .26]); blob(g, [r * .34, r * .36, r * .16], K.h, [r * .30, r * .46, r * .34]); blob(g, [r * .15, r * .16, r * .12], K.h, [-r * .32, -r * .36, r * .40]); const arc = new THREE.TorusGeometry(r * .80, r * .17, 8, 18, Math.PI), lid = put(g, arc, K.k, [0, 0, r * .30], false); lid.visible = false; eyes.push([g, lid]); }
    { const c = G(head, s * .190, .010, .158); c.rotation.y = s * .86; blob(c, [.036, .018, .012], K.p, [0, 0, 0]); }
    blob(head, [.0075, .006, .005], K.k, [s * .022, .012, .240]); makeEar(s);
  }
  return root;
}
/* o: { st, dt, t, q(찌그러짐), air, step, dance, beat, sleep, pace } */
export function poseDoggo(o) {
  const { st, dt, t, q, air, sleep } = o, E = x => 1 - Math.exp(-dt * x), happy = st.act === 'spin', lick = st.act === 'lick' ? S(clamp(st.t / 1.7, 0, 1) * Math.PI) : 0, shake = (st.act === 'shake' ? S(clamp(st.t / .9, 0, 1) * Math.PI) : 0) + (happy && st.t > .5 ? S(clamp(st.t - .5, 0, 1) * Math.PI) : 0), wob = S(t * 38) * shake;
  body.scale.set(1 - q * .5, 1 + q, 1 - q * .5); body.position.y = -.07 * Math.max(0, -q) * 2 - (sleep ? .13 : 0); body.rotation.set(0, wob * .08, wob * .16);
  all.rotation.y = .72;          // 비스듬히 서서 등판과 꼬리가 보이게 하고 얼굴은 화면을 본다
  const pant = !sleep && !air && !lick && (happy || S(t * .55) > -.45);
  head.rotation.set((sleep ? .22 : -lick * .14 + (o.dance ? .12 * S(o.beat * 2) : .03 * S(t * 2.1))) + (air ? -.18 : 0), -.50, wob * .4 + (sleep ? 0 : .13 * S(t * .7)) + lick * .16 + (happy ? .16 : 0), 'YXZ'); head.position.y = .620 - (sleep ? .06 : 0);
  // 귀: 떨어지거나 튀면 위로 뜨고, 고개가 돌면 늦게 따라온다
  const vy = clamp(-st.v * .8 + (air ? .35 : 0), -.05, 1.3) + st.sq * .8 + shake * .35 + o.pace * 7 * Math.abs(S(st.ph)); e.v += ((vy - e.a) * 120 - e.v * 11) * dt; e.a = clamp(e.a + e.v * dt, -.06, 1.5); const dy = clamp((st.yaw - e.yaw) / dt, -8, 8); e.yaw = st.yaw; e.sv += ((-dy * .08 + wob * .7 - e.sway) * 110 - e.sv * 9) * dt; e.sway = clamp(e.sway + e.sv * dt, -.7, .7);
  for (const g of ears) bendEar(g, e.a + (sleep ? .16 : 0), e.sway - head.rotation.z, t, .56);
  e.wag += dt * (happy ? 24 : o.dance ? 14 : sleep ? 1.2 : 6.5); tail.forEach((g, i) => { g.rotation.y = (sleep ? .02 : happy ? .13 : .06) * S(e.wag - i * .5); g.rotation.x = (i ? -.075 : .20) + (sleep ? -.05 : .018 * S(t * 2 + i)) + (air ? .10 : 0); });
  legs.forEach((g, i) => { g.rotation.x = air ? .5 * S(t * 22 + i * 1.6) : o.step || o.pace > .004 ? .38 * S((o.dance ? o.beat * 2 : t * 16) + (i % 3 ? Math.PI : 0)) : 0; g.scale.y = sleep ? .48 : clamp(1 + q * .6, .7, 1.1); g.position.y = sleep ? .24 : .27; });
  // 혀: 평소에는 헥헥거리고, 가끔 제 눈을 핥는다
  e.out += ((lick ? 1 : pant ? .84 + .16 * S(t * 11) : 0) - e.out) * E(16); tongue.visible = e.out > .06; tongue.scale.set(1, Math.max(.05, e.out) * (1 + lick * .75), 1); tongue.rotation.set(-.42 + lick * .30, .25, .16 + lick * 2.42 + lick * .16 * S(st.t * 13)); tongue.position.z = .175 + lick * .055; jaw.rotation.x = e.out * .075;
  const shut = st.blink < 0 ? .12 : air ? 1.10 : 1; eyes.forEach(([g, lid], i) => { const wink = lick > .55 && i < 2, bow = sleep || happy || wink; g.children.forEach(c => c.visible = (c === lid) === bow); lid.rotation.z = sleep ? Math.PI : 0; lid.position.y = (sleep ? .012 : -.012); g.scale.y = bow ? .8 : shut; });
}
