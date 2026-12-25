// 작업표시줄 공장: 원석을 캐서 벨트에 싣고, 녹이고, 누르고, 깎고, 조립해서 상자로 내보낸다.  생산은 여기서, 생김새는 fac-*.js에서.  생산 쪽 좌표는 m, 원점은 왼쪽 바닥 (수아와 같은 크기 단위)
import { T, stage, reseed, K, PI, S, C, clamp, ease, M, toon, glow, tex, HAZ, ST, DK, VD, YL, RD, WH, HOT } from './fac3d.js';
import { heavy } from './fac-heavy.js';
import { auto } from './fac-auto.js';
import { block } from './fac-block.js';
const STYLES = { heavy, auto, block }, cv = document.querySelector('canvas'), rand = (a, b) => a + Math.random() * (b - a);
// 레벨: 상자를 이만큼 내보내면 기계가 한 대 늘어난다
export const NEED = [0, 20, 60, 150, 300], W = .40, B = .26, PAD = .62, EDGE = .10;
const KINDS = { miner: { out: 'ore', t: 3.0 }, furnace: { out: 'ingot', n: 1, t: 2.2 }, press: { out: 'plate', n: 1, t: 1.7 }, cutter: { out: 'gear', n: 1, t: 1.9 }, builder: { out: 'motor', n: 2, t: 3.4 }, toy: { out: 'robot', n: 2, t: 5.0 }, packer: { out: 'box', n: 4, t: 1.8 } };
const LINE = [['miner', 'furnace', 'packer'], ['miner', 'furnace', 'press', 'packer'], ['miner', 'furnace', 'press', 'cutter', 'packer'], ['miner', 'furnace', 'press', 'cutter', 'builder', 'packer'], ['miner', 'furnace', 'press', 'cutter', 'builder', 'toy', 'packer']], PACK = [4, 4, 4, 2, 1];
export const levelOf = n => NEED.reduce((l, v, i) => n >= v ? i + 1 : l, 1), lengthOf = level => EDGE * 2 + LINE[level - 1].length * W + (LINE[level - 1].length - 1) * B + PAD;
let level = 0, boxes = 0, line = [], belts = [], stack = 0, drone = null, puffs = [], bits = [], t = 0, boost = 0, boss = false, away = false, nextBreak = rand(100, 200), told = '', party = 0, speed = 1, style = 'heavy', view = null;
function build(n) {          // 레벨이 오르면 줄을 새로 깔되, 있던 기계의 상태는 이어받는다
  const first = !level; level = levelOf(n); const old = Object.fromEntries(line.map(m => [m.kind, m])); line = LINE[level - 1].map((kind, i) => Object.assign(old[kind] || { kind, in: 0, t: 0, busy: false, full: false, broke: 0, spin: 0, age: first ? 9 : 0, wob: 0 }, { i, x: EDGE + i * (W + B) }));
  belts = line.slice(1).map((m, i) => ({ x: m.x - B, items: [], kind: KINDS[line[i].kind].out })); line.at(-1).need = PACK[level - 1];
}
const need = m => m.need || KINDS[m.kind].n || 0, mid = m => m.x + W / 2;
// 연기와 불꽃: 자리는 기계 생김새(view)가 정한다
const smoke = (m, dark, v) => { const o = view?.M[m.i]; if (!o) return; const [x, y, z, s = 1] = v || [rand(-.7, .7), 2.4, .6, .7]; puffs.push({ x: o.x + x, y, z, r: .17 * s, v: rand(.8, 1.2) * s, s: rand(.1, .5) * s, t: 0, d: rand(1.6, 2.4), g: .42 * s, col: dark ? DARK[Math.random() * 2 | 0] : PALE[Math.random() * 3 | 0], a: rand(0, 6) }); }, col = c => new T.Color(c), DARK = ['#3b3942', '#4c4953'].map(col), PALE = ['#77747e', '#8f8c96', '#a5a2aa'].map(col), FIRE = ['#ffe27a', '#ffb13a', '#fff3c4'].map(col), COLD = ['#a9e8ff', '#ffffff'].map(col), DIRT = ['#96633f', '#7f5236'].map(col), GOOD = ['#8ff0b0', '#ffe27a', '#ffffff'].map(col);
const spark = (m, n = 6, cols = FIRE, k = 1, up = 0) => { const o = view?.M[m.i]; if (!o) return; const [x, y, z] = o.hit; for (let i = 0; i < n && bits.length < 160; i++) { const a = rand(.1, PI - .1), v = rand(1.6, 5) * k; bits.push({ x: o.x + x, y: y + up, z, vx: C(a) * v, vy: S(a) * v, vz: rand(0, 1.6) * k, t: 0, d: rand(.25, .6), col: cols[i % cols.length], r: rand(.6, 1.2) }); } };
export function breakDown(i) { const m = line[i ?? Math.floor(rand(0, line.length))]; if (!m || line.some(m => m.broke)) return; m.broke = .001; for (let i = 0; i < 4; i++) smoke(m, true); spark(m, 14); tell(); }
export function repair(i) { const m = line[i]; if (!m?.broke) return; m.broke = 0; m.wob = 1; spark(m, 20, GOOD, 1, .6); nextBreak = rand(150, 320); tell(); }
function step(dt) {
  t += dt; boost = Math.max(0, boost - dt); party = Math.max(0, party - dt); const v = speed = (boss ? 1.25 : 1) * (boost ? 1.4 : 1), d = dt * v;
  if (!away && !line.some(m => m.broke) && (nextBreak -= dt) <= 0) breakDown();
  for (const b of belts) {          // 앞의 물건이 막히면 뒤도 선다
    const m = line[belts.indexOf(b) + 1]; let lim = 1; b.run = false; for (const it of b.items) { const p = Math.min(lim, it.p + d * .115 / B); if (p > it.p + 1e-5) b.run = true; it.p = p; lim = p - .30; }
    if (!b.items.length) b.run = true; const f = b.items[0]; if (f && f.p >= 1 && !m.broke && m.in < need(m) + (need(m) < 2 ? 1 : 0)) { b.items.shift(); m.in++; }
  }
  for (const m of line) {
    const K = KINDS[m.kind], out = belts[m.i]; m.age += dt; m.wob = Math.max(0, m.wob - dt * 1.6);
    if (m.broke) { m.broke += dt; if (Math.random() < dt * 5) smoke(m, true); if (Math.random() < dt * 1.3) spark(m, 6); if (m.broke > 240) repair(m.i); continue; }          // 아무도 안 고치면 4분 뒤 스스로 다시 켜진다
    if (m.full) { if (m.kind === 'packer' ? stack < 6 && !drone?.grab : !out.items.length || out.items.at(-1).p > .30) { m.full = false; if (m.kind === 'packer') ship(); else out.items.push({ p: 0 }); } else continue; }
    if (!m.busy) { if (m.in < need(m)) continue; m.in -= need(m); m.busy = true; m.t = 0; }
    m.t += d / K.t; m.spin += d; const hit = (a) => m.t >= a && m.t - d / K.t < a;
    if (m.kind === 'miner' && Math.random() < dt * 9) spark(m, 1, DIRT, .5); if (m.kind === 'press' && (hit(.35) || hit(.75))) spark(m, 12); if (m.kind === 'cutter' && Math.random() < dt * 5) spark(m, 1); if (m.kind === 'builder' && Math.random() < dt * 22) spark(m, 1, COLD, .8); if (m.kind === 'toy' && hit(.85)) spark(m, 10);
    for (const v of view?.M[m.i].vents || []) if (Math.random() < dt * 3.4) smoke(m, false, v);
    if (m.t >= 1) { m.busy = false; m.full = true; }
  }
  if (!drone && stack >= 6) drone = { t: 0, grab: false }; if (drone) { drone.t += dt; if (drone.t > 2.0 && !drone.grab) { drone.grab = true; drone.n = stack; stack = 0; } if (drone.t > 5) drone = null; }
  for (const p of puffs) { p.t += dt; p.x += p.s * dt * (1 + p.t); p.y += p.v * dt; p.r += dt * p.g * .55; } puffs = puffs.filter(p => p.t < p.d).slice(-90); for (const b of bits) { b.t += dt; b.vy -= (b.slow ? 3 : 11) * dt; b.x += b.vx * dt; b.y = Math.max(.04, b.y + b.vy * dt); b.z += b.vz * dt; } bits = bits.filter(b => b.t < b.d);
}
function ship() {
  stack++; boxes++; const l = levelOf(boxes); if (l !== level) { build(boxes); party = 3; show(); for (let i = 0; i < 60; i++) bits.push({ x: rand(0, lengthOf(level) * K), y: rand(4, 7), z: rand(0, 2), vx: rand(-.8, .8), vy: rand(-.5, 1.5), vz: 0, t: 0, d: rand(1, 2.4), slow: true, col: [...GOOD, ...COLD, ...FIRE][i % 8], r: 1 }); } tell();
}
// ---------------------------------------------------------------- 그리기
const gl = new T.WebGLRenderer({ canvas: cv, alpha: true, antialias: true, preserveDrawingBuffer: /keep/.test(location.search) }); gl.shadowMap.enabled = true; gl.shadowMap.type = T.PCFShadowMap; gl.setClearColor(0, 0);
const q3 = x => x * K; let dtDraw = 0;
function board(v) {          // 전광판
  const [bg, fg] = STYLES[style].sign, d = v.getContext('2d'), a = NEED[level - 1], b = NEED[level], k = b ? (boxes - a) / (b - a) : 1; d.fillStyle = bg; d.fillRect(0, 0, 512, 288); d.fillStyle = fg; d.textAlign = 'center'; d.font = '700 58px "Malgun Gothic",sans-serif'; d.fillText('수아 공장', 256, 76); d.font = '700 76px Consolas,monospace'; d.fillText(`LV${level}`, 110, 172); d.textAlign = 'right'; d.fillText(String(boxes).padStart(5, '0'), 484, 172); d.lineWidth = 5; d.strokeStyle = fg; d.strokeRect(28, 206, 456, 46); for (let i = 0; i < 16; i++) if (i < k * 16) d.fillRect(38 + i * 27.4, 215, 22, 28); d.fillStyle = '#0003'; for (let y = 0; y < 288; y += 6) d.fillRect(0, y, 512, 2);
}
function show() {          // 레벨이나 생김새가 바뀌면 무대를 새로 짓는다
  view?.q.dispose(); if (view) view.sign.map.dispose(); reseed(); puffs = []; const Y = STYLES[style], len = q3(lengthOf(level)), q = stage({ len, high: Y.high, cam: Y.cam, front: Y.front, back: Y.back, sun: Y.sun, sky: Y.sky }), xs = line.map(m => q3(mid(m))), end = q3(line.at(-1).x + W) + .15; Y.items ? Y.items(q) : q.items(120);
  const M3 = line.map((m, i) => { let r; const g = q.move(xs[i], 0, 0, () => { r = Y.machine[m.kind](q); }); return Object.assign(r, { g, x: xs[i] }); });
  belts.forEach(b => { if (!Y.beltless) q.belt(q3(b.x) - .12, q3(b.x + B) + .12, Y.beltY, Y.beltZ, { rail: Y.rail }); });
  const vis = document.createElement('canvas'); vis.width = 512; vis.height = 288; board(vis); const map = new T.CanvasTexture(vis); map.colorSpace = T.SRGBColorSpace; const sign = new T.MeshBasicMaterial({ map }), sx = end + 2.75, sz = Y.signZ ?? -1.2; q.box(2.5, 1.46, .16, DK, sx, Y.signY ?? 2.1, sz); q.box(2.3, 1.28, .03, sign, sx, (Y.signY ?? 2.1) + .09, sz + .09, 0, 0, 0, 0); for (const d of [-.9, .9]) q.box(.16, Y.signY ?? 2.1, .16, DK, sx + d, 0, sz);
  q.box(2.75, .14, 1.15, M('#8f6233'), end + 1.5, .06, .3); for (const d of [-1.2, 0, 1.2]) q.box(.3, .08, 1.1, M('#6b4826'), end + 1.5 + d, 0, .3);
  q.def('box', Y.crate ? () => Y.crate(q) : () => { q.box(.78, .7, .8, M('#c98f4e'), 0, 0, 0); for (const y of [0, .56]) q.box(.82, .14, .84, M('#8f6233'), 0, y, 0, 0, 0, 0, .02); q.box(.2, .3, .03, VD, 0, .2, .41, 0, 0, 0, 0); }, 14);
  q.def('drone', () => { q.box(1.5, .36, .9, Y.drone, 0, 0, 0); q.box(1.52, .12, .92, HAZ(4), 0, 0, 0); q.box(.5, .2, .3, VD, 0, .08, .4); for (const a of [-1, 1]) { q.rod([a * .6, .2, 0], [a * 1.35, .3, 0], .07, DK); q.cyl(.12, .26, DK, a * 1.35, .24, 0); q.rod([a * .55, 0, .3], [a * .85, -.35, .3], .05, ST); } }, 2); q.def('rotor', () => q.box(1.5, .04, .14, M('#c9ced6'), 0, 0, 0, 0, 0, 0, .015), 4);
  q.def('puff', () => q.add(Y.cube ? q.geo('pf', () => new T.BoxGeometry(1.5, 1.5, 1.5)) : q.geo('pf', () => new T.IcosahedronGeometry(1, 2)), M('#ffffff'), 0, 0, 0, 0, 0, 0, 0), 90); q.def('bit', () => q.box(.05, .05, .05, toonless, 0, -.025, 0, 0, 0, 0, 0), 160); q.def('warn', () => { const s = new T.Shape([[-.62, 0], [.62, 0], [0, 1.08]].map(p => new T.Vector2(...p))); q.add(new T.ExtrudeGeometry(s, { depth: .14, bevelEnabled: false }), YL, 0, 0, -.07); for (const [y, h] of [[.12, .13], [.33, .38]]) q.box(.13, h, .18, VD, 0, y, 0, 0, 0, 0, 0); }, 1);
  const alarm = q.light('#ff3020', 0, 6, 0, 2, 2.6), dress = Y.dress(q, { xs, len, end, W: q3(W), B: q3(B), belts, level }); q.finish(); view = { q, M: M3, dress, alarm, sign, vis, map, Y, end, arm: view?.arm || 0 }; size();
}
const toonless = glow('#ffffff');
function draw() {
  if (!view) return; const { q, M: L, Y, end } = view, v = speed, d = dtDraw, red = t * 2.5 % 1 < .5; q.begin(); view.arm += d * v; const bad = line.find(m => m.broke); view.alarm.intensity = bad && red ? 26 : 0; if (bad) view.alarm.position.x = q3(mid(bad));
  belts.forEach((b, i) => { const x0 = q3(b.x) - .12, w = q3(B) + .24; if (b.run && !line[i + 1].broke) b.a = (b.a || 0) + d * .115 * K * v; if (Y.beltless) return; q.slats(x0 + .05, x0 + w - .02, Y.beltY, Y.beltZ, b.a || 0); for (const it of b.items) q.put(b.kind, x0 + .1 + it.p * (w - .1), Y.beltY + .04, Y.beltZ); });
  line.forEach((m, i) => { const o = L[i], g = o.g, drop = m.age < .5 ? 4 * (1 - m.age / .5) ** 2 : 0, w = m.wob ? .04 * m.wob * S(m.wob * 22) : m.age < .8 && m.age > .5 ? .06 * S((m.age - .5) * 20) * (.8 - m.age) / .3 : 0; g.position.set(o.x + (m.broke ? .02 * S(t * 47) : 0), drop, 0); g.scale.set(1 + w, 1 - w, 1 + w); o.lamp.color.set(m.broke ? (red ? '#ff4438' : '#5a1c18') : m.busy ? '#6dff93' : '#ffc23a'); o.tick(m, t, d); if (m.broke) q.put('warn', o.x, (Y.warnY || 5.6) + .1 * S(t * 5), 1.2, 0, .5 * S(t * 2), 0); });
  view.dress(view, d * v, t); for (const [x, y, z] of view.smoke || []) if (Math.random() < d * 1.6) puffs.push({ x, y, z: z ?? -6, r: .1, v: rand(.6, .9), s: rand(.1, .3), t: 0, d: 1.6, g: .25, col: PALE[1], a: 0 }); const at = i => [end + .62 + i % 3 * .88, .2 + Math.floor(i / 3) * .72]; for (let i = 0; i < stack; i++) q.put('box', ...at(i), .3);
  if (drone) { const k = drone.t, top = Y.high + 1, y0 = 1.95, y = k < 2 ? top - (top - y0) * ease(clamp(k / 1.7, 0, 1)) : y0 + (top + 1 - y0) * ease(clamp((k - 2.3) / 2.4, 0, 1)) ** 1.4, x = end + 1.5 + (k > 2.3 ? (k - 2.3) ** 2 * .3 : 0), yy = y + .04 * S(t * 9); if (drone.grab) for (let i = 0; i < drone.n; i++) { const [a, b] = at(i); q.put('box', a - end - 1.5 + x, b + yy - y0, .3); } q.put('drone', x, yy, .3, 0, 0, .03 * S(t * 5)); for (const s of [-1, 1]) q.put('rotor', x + s * 1.35, yy + .52, .3, 0, t * 31 * s, 0); }
  for (const p of puffs) { const k = p.t / p.d; q.tint('puff', p.col, p.x, p.y, p.z, 0, p.a + (Y.cube ? p.t * .5 : 0), 0, p.r * (k > .6 ? 1 - ((k - .6) / .4) ** 2 : 1)); } for (const b of bits) q.tint('bit', b.col, b.x, b.y, b.z, 0, b.slow ? b.t * 5 : 0, b.slow ? b.t * 7 : Math.atan2(b.vy, b.vx), b.slow ? 2.2 : b.r * (1 + Math.hypot(b.vx, b.vy) * .9) * (1 - b.t / b.d * .5), b.slow ? 2.2 : b.r * .9, b.r);
  q.end(); gl.render(q.scene, q.cam);
}
function size() { gl.setPixelRatio(devicePixelRatio); gl.setSize(innerWidth, innerHeight, false); }
function tell() { if (view && view.seen !== level + ':' + boxes) { view.seen = level + ':' + boxes; board(view.vis); view.map.needsUpdate = true; } const i = line.findIndex(m => m.broke), v = { level, boxes, len: lengthOf(level), high: STYLES[style].high / K, broken: i, x: i < 0 ? 0 : mid(line[i]) / lengthOf(level), at: line.map(m => mid(m) / lengthOf(level)) }, k = JSON.stringify(v); if (k !== told) { told = k; host.fac(v); } }
host.on('fac', v => { if (v.style !== undefined && STYLES[v.style] && v.style !== style) { style = v.style; if (level) { show(); tell(); } } if (v.boxes !== undefined && !level) { boxes = v.boxes; build(boxes); show(); tell(); } if (v.boss !== undefined) boss = v.boss; if (v.away !== undefined) away = v.away; if (v.fix !== undefined) repair(v.fix); if (v.boost) boost = v.boost; });
addEventListener('resize', size); addEventListener('mousedown', e => { const x = e.clientX / innerWidth * lengthOf(level), m = line.find(m => m.broke && x > m.x - .05 && x < m.x + W + .05); if (m && e.button === 0) repair(m.i); });
let last = performance.now(), acc = 0; function frame(now) { requestAnimationFrame(frame); acc += now - last; last = now; if (acc < 30 || !level) return; const dt = Math.min(.1, acc / 1000); acc = 0; dtDraw = dt; for (let i = Math.ceil(dt / .05), n = i; i > 0; i--) step(dt / n); draw(); }
window.factory = { breakDown, repair, draw, step: s => { for (let i = 0; i < s * 20; i++) step(.05); }, get info() { return { calls: gl.info.render.calls, tris: gl.info.render.triangles, geo: gl.info.memory.geometries, tex: gl.info.memory.textures }; }, get line() { return line; }, get state() { return { style, level, boxes, stack, broken: line.findIndex(m => m.broke), speed, items: belts.map(b => b.items.length), drone: !!drone }; }, add(n) { boxes += n; } };
requestAnimationFrame(frame); host.fac('ready');
