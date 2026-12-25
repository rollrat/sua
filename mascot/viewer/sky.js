// 별 마녀의 하늘 천: 속치마와 망토 안쪽이 지금 시각의 하늘이 된다.  가끔 별똥별이 치마를 가로지르고, '별 부르기'를 하면 치마의 별이 떠오른다
import { api } from './app.js';
const { THREE } = api, { clamp, smoothstep: smooth } = THREE.MathUtils, rand = (a, b) => a + Math.random() * (b - a), ROUND = .2;          // ROUND: 치마 둘레를 길이로 바꿀 때 쓰는 반지름 (m)
// 위에서 밑단까지 네 가지 색, 구름 색과 짙기, 별의 밝기와 별이 밑단까지 내려오는 정도
const HOURS = {
  dawn: [[.23, .24, .53], [.54, .44, .78], [.97, .66, .77], [1, .86, .72], [1, .91, .82], .50, .45, 0],
  day: [[.15, .29, .69], [.25, .50, .88], [.47, .73, .97], [.80, .92, 1], [1, 1, 1], .85, .16, 0],
  dusk: [[.17, .13, .38], [.55, .20, .50], [.95, .42, .35], [1, .75, .38], [1, .81, .53], .55, .38, 0],
  night: [[.03, .04, .14], [.07, .09, .29], [.15, .17, .46], [.30, .30, .66], [.27, .28, .62], .28, 1, 1] };
const KEYS = Object.keys(HOURS);
function paint(at) {          // at(e): 높이마다의 비율.  두 하늘이 섞이는 동안 탁해지지 않게 채도를 조금 올린다
  const o = []; [-1, -.33, .33, 1, 0].forEach((e, i) => { const w = at(e), c = [0, 0, 0]; let q = 0; for (const k of KEYS) if (w[k]) { q += w[k] ** 2; HOURS[k][i].forEach((v, j) => { c[j] += v * w[k]; }); } const g = (c[0] + c[1] + c[2]) / 3, s = 1 + 1.5 * (1 - q) * (i < 4 ? 1 : .4); o.push(...c.map(v => clamp(g + (v - g) * s, 0, 1))); }); const w = at(0); for (const i of [5, 6, 7]) o.push(KEYS.reduce((s, k) => s + (w[k] || 0) * HOURS[k][i], 0)); return o;
}
export function sun(d = new Date()) {          // 해 뜨고 지는 시각 (서울 근처의 위도, 분 단위까지는 맞지 않는다)
  const n = (d - new Date(d.getFullYear(), 0, 0)) / 864e5, tilt = -.409 * Math.cos(2 * Math.PI * (n + 10) / 365), half = Math.acos(clamp(-Math.tan(.655) * Math.tan(tilt), -1, 1)) * 12 / Math.PI; return [12.5 - half, 12.5 + half];
}
export function mixOf(h, e = 0, [up, down] = sun()) {          // 시각 → 네 하늘을 섞는 비율.  e: 위 -1 … 밑단 1.  노을빛은 밑단부터 번지고 위에서부터 걷힌다
  const k = e * .32, a = smooth(h + k, up - 1.5, up - .4), b = smooth(h - k, up + .5, up + 1.7), c = smooth(h + k, down - 1.5, down - .5), d = smooth(h - k, down + .5, down + 1.6); return { dawn: a * (1 - b), day: b * (1 - c), dusk: c * (1 - d), night: 1 - a + d };
}
const FRAG = `precision highp float; centroid varying vec3 vN; varying vec3 vQ; uniform float uT; uniform vec3 uSky[5]; uniform vec3 uK; uniform vec4 uF[4]; uniform float uL[4];
float h1(vec2 p) { p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
float n1(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f); return mix(mix(h1(i), h1(i + vec2(1, 0)), f.x), mix(h1(i + vec2(0, 1)), h1(i + 1.), f.x), f.y); }
float fbm(vec2 p) { float a = .5, s = 0.; for (int i = 0; i < 4; i++) { s += a * n1(p); p = mat2(1.6, 1.2, -1.2, 1.6) * p + 3.7; a *= .5; } return s * 1.04; }
float four(vec2 d, float z) { d = abs(d); return smoothstep(z, z * .25, d.x + d.y + 3. * sqrt(d.x * d.y)); }
vec3 stars(vec2 q, float c, float dens, float z, float px) { vec3 o = vec3(0); vec2 p = q / c, i = floor(p); float w = max(z, px * 2.0), dim = z / w * smoothstep(1.2, 5., c / px);          // 작게 그려질 때는 한 점보다 작아져 깜박이지 않게 키우고 어둡게
  for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) { vec2 g = i + vec2(x, y); if (h1(g + .7) > dens) continue; vec2 a = g + .5 + .8 * (vec2(h1(g + 3.1), h1(g + 7.7)) - .5), d = (p - a) * c; float m = h1(g + 9.2), b = (.35 + .65 * m) * (.70 + .30 * sin(uT * (1. + 3. * m) + m * 40.)); o += mix(vec3(.72, .84, 1.), vec3(1., .88, .74), h1(g + 5.5)) * b * dim * (exp(-dot(d, d) / (w * w * .10)) * 1.2 + .30 * exp(-dot(d, d) / (w * w * .9)) + (z > .004 ? four(d, w * 1.5) : 0.)); } return o; }
void main() { vec2 q = vQ.xy; vec2 fw = fwidth(q); float px = max(fw.x, fw.y), y0 = vQ.z, y = clamp(y0 + (fbm(q * vec2(7., 20.) + vec2(uT * .02, 0.)) - .5) * .32, 0., 1.);
  vec3 o = mix(mix(uSky[0], uSky[1], smoothstep(0., .42, y)), mix(uSky[2], uSky[3], smoothstep(.66, 1., y)), smoothstep(.32, .74, y));
  float c = smoothstep(.50, .70, fbm(q * vec2(9., 34.) + vec2(3. - uT * .035, 3.))) * smoothstep(.22, .66, y); o = mix(o, uSky[4], c * uK.x);
  float s = uK.y * mix(1. - smoothstep(.25, .75, y), 1., uK.z); if (s > .01) o += s * (stars(q, .012, .40, .003, px) + stars(q, .036, .40, .0085, px));
  for (int i = 0; i < 4; i++) { float L = uL[i]; if (L <= 0.) continue; vec4 F = uF[i]; vec2 d = vec2(-.850, -.527), r = q - F.xy; float a = -dot(r, d), b = abs(dot(r, vec2(-d.y, d.x))), w = max(.0026, px * 1.1) * (1. - a / L); if (a > 0. && a < L) o += F.w * pow(1. - a / L, 1.4) * vec3(.86, .92, 1.) * (smoothstep(w, w * .3, b) + .40 * exp(-b * b / .00004)); o += F.w * vec3(1., .96, .84) * (exp(-dot(r, r) / .000035) + four(r, max(.015, px * 5.)) * .9); }
  o *= .90 + .10 * step(0., normalize(vN).y + .35); gl_FragColor = vec4(min(o, 1.), 1.); }`;
const U = { uT: { value: 0 }, uSky: { value: Array.from({ length: 5 }, () => new THREE.Vector3()) }, uK: { value: new THREE.Vector3() }, uF: { value: Array.from({ length: 4 }, () => new THREE.Vector4()) }, uL: { value: [0, 0, 0, 0] } };
export const clothOf = vert => new THREE.ShaderMaterial({ uniforms: U, vertexShader: vert.replace('void main() {', 'attribute vec3 aQ; varying vec3 vQ;\nvoid main() { vQ = aQ;'), fragmentShader: FRAG, side: THREE.DoubleSide });
export function chart(P, uv, faces, cape) {          // 점마다 [옆으로 간 길이, 높이, 위 0 → 밑단 1].  펼친 천 위의 자리라서 앉거나 걸어도 별이 천에 붙어 있다
  const Q = new Float32Array(P.length), on = new Set(cape); for (const i of new Set(faces)) { const y = P[i * 3 + 1], c = on.has(i) || y > .985; Q[i * 3] = c ? P[i * 3] : (clamp((uv[i * 2] - .1106) / .008, 0, 1) - .5) * 2 * Math.PI * ROUND; Q[i * 3 + 1] = y; Q[i * 3 + 2] = c ? (.98 - y) / .58 : (.79 - y) / .29; } return new THREE.BufferAttribute(Q, 3);
}
// 별똥별: 치마 위쪽에서 나타나 왼쪽 아래로 흐른다
const falls = Array.from({ length: 4 }, () => ({ t: 9, d: 1, x: 0, y: 0, L: .1 })); let next = 3, more = 0, now = null, aim = [], W = {}, was = '', check = 0, rise = null, due = 0;
function drop(view) { const f = falls.find(f => f.t > f.d); if (!f) return; Object.assign(f, { t: 0, d: rand(.75, 1.1), x: view * ROUND + rand(-.02, .16), y: rand(.60, .73), L: rand(.09, .16), go: rand(.20, .28) }); }
const TINT = [[1, .84, .50], [1, .74, .93], [.74, .80, 1], [.86, .66, 1]];
function makeRise() {          // 치마에서 떠오르는 별
  const n = 44, g = new THREE.BufferGeometry(), at = (k, s) => { const a = new THREE.BufferAttribute(new Float32Array(n * s), s); a.setUsage(THREE.DynamicDrawUsage); g.setAttribute(k, a); return a; }, p = at('position', 3), c = at('aC', 4), z = at('aS', 1);
  const m = new THREE.Points(g, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, uniforms: { uH: { value: 480 } }, vertexShader: 'attribute vec4 aC; attribute float aS; varying vec4 vC; uniform float uH; void main() { vC = aC; vec4 p = modelViewMatrix * vec4(position, 1.); gl_Position = projectionMatrix * p; gl_PointSize = max(aS > 0. ? 3. : 0., aS * uH * .5 * projectionMatrix[1][1] / -p.z); }', fragmentShader: 'varying vec4 vC; void main() { vec2 d = abs(gl_PointCoord - .5) * 2.; float r = length(d), s = smoothstep(1., .15, d.x + d.y + 5. * sqrt(d.x * d.y)), a = clamp(s + exp(-r * r * 9.) * .8, 0., 1.) * vC.a * smoothstep(1., .8, r); gl_FragColor = vec4(mix(vC.rgb, vec3(1.), clamp(s * .8 + exp(-r * r * 40.), 0., 1.) * .75), a); }' }));
  m.frustumCulled = false; m.renderOrder = 9; m.visible = false; api.scene.add(m); api.outlines.push(m); return { m, p, c, z, L: Array.from({ length: n }, () => ({ t: 9, d: 1 })), O: new THREE.Vector3() };
}
/* s: { dt, on(별 드레스를 입었나), pick('auto'면 시각대로), hour(시험용), view(카메라 방향), pose, sit, sleep } */
export function liveSky(s) {
  const call = /^starS?$/.test(s.pose); if (!s.on && !(call && rise) && !rise?.m.visible) { now = null; return; } const dt = Math.min(.05, s.dt); U.uT.value += dt;
  if (!now || (check -= dt) <= 0 || was !== s.pick) { check = 2; was = s.pick; const d = new Date(), h = s.hour ?? d.getHours() + d.getMinutes() / 60, at = HOURS[was] ? () => ({ [was]: 1 }) : e => mixOf(h, e); W = at(0); aim = paint(at); }
  if (!now) now = [...aim]; else { const k = 1 - Math.exp(-dt * 2.2); now = now.map((v, i) => v + (aim[i] - v) * k); } U.uSky.value.forEach((v, i) => v.fromArray(now, i * 3)); U.uK.value.set(now[15], now[16], now[17]);
  const lit = (W.night || 0) + .6 * ((W.dusk || 0) + (W.dawn || 0)); if ((next -= dt) <= 0) { drop(s.view); next = call ? rand(.25, .5) : more > 0 ? (more--, rand(.18, .4)) : (more = Math.random() < .35 ? 1 + (Math.random() < .4) : 0, rand(5, 12) * (2 - Math.min(1, lit))); } if (call) next = Math.min(next, .5);
  falls.forEach((f, i) => { f.t += dt; const k = f.t / f.d, on = k < 1; U.uL.value[i] = on ? f.L * Math.min(1, k * 4) : 0; if (on) U.uF.value[i].set(f.x - .850 * f.go * k, f.y - .527 * f.go * k, 0, Math.min(1, k * 7) * (1 - smooth(k, .72, 1))); });
  if (call && s.on && !rise) rise = makeRise(); if (!rise) return; const hips = api.bones.Hips, sin = Math.sin(s.view), cos = Math.cos(s.view); if (call && s.on && (due -= dt) <= 0) { const o = rise.L.find(o => o.t > o.d); if (o) { due = .055; hips.getWorldPosition(rise.O); const a = rand(-1.5, 1.5) + s.view, r = s.sit ? rand(.10, .30) : rand(.20, .26); Object.assign(o, { t: 0, d: rand(1.2, 2.1), x: rise.O.x + Math.sin(a) * r, y: rise.O.y + (s.sit ? rand(-.02, .06) : -rand(.16, .38)), z: rise.O.z + Math.cos(a) * r, up: rand(.45, .85), a: rand(0, 6), s: rand(.045, .095), c: TINT[Math.random() * 4 | 0] }); } }
  let any = false; rise.m.material.uniforms.uH.value = api.renderer.domElement.height; rise.L.forEach((o, i) => { const k = (o.t += dt) / o.d; if (k >= 1) { rise.z.array[i] = 0; rise.c.array[i * 4 + 3] = 0; return; } any = true; const w = .035 * Math.sin(o.a + o.t * 2.6) * Math.min(1, k * 3); rise.p.array.set([o.x + cos * w, o.y + o.up * (1 - (1 - k) ** 1.6), o.z - sin * w], i * 3); rise.c.array.set([...o.c, Math.min(1, k * 7) * (1 - smooth(k, .55, 1)) * (.75 + .25 * Math.sin(o.a * 9 + o.t * 9))], i * 4); rise.z.array[i] = o.s * (1 - .4 * k); }); rise.m.visible = any; for (const a of [rise.p, rise.c, rise.z]) a.needsUpdate = any;
}
