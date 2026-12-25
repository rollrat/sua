// 평소에 쓰는 모자: 베레모, 방울 털모자, 볼캡(앞·뒤), 버킷햇, 곰·토끼 귀 모자, 밀짚모자, 비 모자.  y = 0이 이마 둘레, 단위 m (hat.js의 상자 안)
import { api } from './app.js';
import { part, toon } from './acts.js';
const { THREE } = api, S = Math.sin, C = Math.cos, PI = Math.PI, { clamp } = THREE.MathUtils, V = (x, y, z) => new THREE.Vector3(x, y, z);
const tint = (m, hex, k = 1) => { const c = parseInt(hex.slice(1), 16); m.uniforms.uCol.value.set(c >> 16, c >> 8 & 255, c & 255).multiplyScalar(k / 255); };
function turn(P, f, n = 72, soft = true) {          // 돌려 깎고 점마다 f로 다듬는다.  이음매의 법선도 맞춘다
  const L = soft ? new THREE.SplineCurve(P.map(p => new THREE.Vector2(...p))).getPoints(P.length * 5).map(p => new THREE.Vector2(Math.max(0, p.x), p.y)) : P.map(p => new THREE.Vector2(...p)), g = new THREE.LatheGeometry(L, n), a = g.attributes.position, v = V(0, 0, 0);
  if (f) for (let i = 0; i < a.count; i++) { v.fromBufferAttribute(a, i); f(v, Math.atan2(v.x, v.z), Math.hypot(v.x, v.z)); a.setXYZ(i, v.x, v.y, v.z); } g.computeVertexNormals(); const N = g.attributes.normal, m = L.length; for (let j = 0; j < m; j++) { const e = n * m + j, q = V(N.getX(j) + N.getX(e), N.getY(j) + N.getY(e), N.getZ(j) + N.getZ(e)).normalize(); N.setXYZ(j, q.x, q.y, q.z); N.setXYZ(e, q.x, q.y, q.z); } return g;
}
const fluff = (r, k = .0022) => { const g = new THREE.SphereGeometry(r, 26, 20), a = g.attributes.position, n = g.attributes.normal; for (let i = 0; i < a.count; i++) { const x = a.getX(i), y = a.getY(i), z = a.getZ(i), d = k * S(x * 190 + z * 60) * S(y * 210 + x * 40) * S(z * 200 + 1); a.setXYZ(i, x + n.getX(i) * d, y + n.getY(i) * d, z + n.getZ(i) * d); } g.computeVertexNormals(); return g; };
const egg = (x, y = x, z = x) => new THREE.SphereGeometry(1, 24, 16).scale(x, y, z), curve = (P, r, n = 40) => new THREE.TubeGeometry(new THREE.CatmullRomCurve3(P.map(p => V(...p))), n, r, 7);
function brim(g, r0, r1, top, mat, line, rings, bend, thick = .0028) {          // 챙: 아랫면으로 나갔다가 윗면으로 돌아온다.  rings는 박음질 선
  const f = (v, a, r) => bend && bend(v, a, r, clamp((r - .12) / (r1 - .12), 0, 1)), R = [0, .2, .4, .6, .8, .97].map(k => r0 + (r1 - r0) * k), m = part(g, turn([...R.map(r => [r, top(r) - thick]), [r1 + .001, top(r1) - thick / 2], ...R.reverse().map(r => [r, top(r)])], f, 84), mat);
  const out = [m]; for (const r of rings) out.push(part(g, turn([[r + .0009, top(r) + .0002], [r, top(r) + .0013], [r - .0009, top(r) + .0002]], f, 84, false), line, [0, 0, 0], false)); return out;
}
const DOME = [[.121, -.006], [.1215, .020], [.116, .050], [.101, .080], [.076, .102], [.040, .115], [.012, .1185], [0, .119]];
let main, dark, second, white, live = {};
const MAKE = {
  beret(g) {          // 한쪽으로 처지는 납작한 주머니
    part(g, turn([[.112, -.004], [.119, -.002], [.120, .010], [.113, .013]], null, 72, false), dark); const slump = v => { const k = clamp((v.y - .008) / .05, 0, 1); v.x += .026 * k; v.y -= .17 * Math.max(0, v.x) * k + .004 * k * S(v.z * 40); v.z -= .010 * k; };
    part(g, turn([[.112, .008], [.134, .018], [.149, .034], [.148, .050], [.130, .064], [.095, .073], [.050, .077], [0, .078]], slump), main); part(g, new THREE.CapsuleGeometry(.0034, .012, 4, 8), main, [.026, .083, -.010]).rotation.z = -.35;
  },
  pom(g) {          // 골지 단과 방울
    const rib = (k, n) => (v, a, r) => { const d = 1 + k * C(a * n) / Math.max(r, .03) * Math.min(1, r / .05); v.x *= d; v.z *= d; }; part(g, turn(DOME.map(([r, y]) => [r * (y > .1 ? 1 : 1.0), y * 1.10]), rib(.0016, 36), 216), main); part(g, turn([[.120, -.012], [.1295, -.008], [.1315, .010], [.1300, .030], [.1235, .036]], rib(.0019, 44), 264), second);
    const b = new THREE.Group(); b.position.set(0, .126, 0); g.add(b); part(b, fluff(.034, .0030), white, [0, .026, 0]); live.pom = { g: b, x: 0, v: 0, z: 0, w: 0 };
  },
  cap(g) {
    part(g, turn(DOME, null), main); const prof = new THREE.SplineCurve(DOME.map(p => new THREE.Vector2(...p))).getPoints(40).filter(p => p.y > .004); for (let i = 0; i < 6; i++) { const a = i * PI / 3 + PI / 6; part(g, curve(prof.map(p => [p.x * S(a), p.y, p.x * C(a)]), .0011, 60), dark, [0, 0, 0], false); } part(g, egg(.0085, .0045), dark, [0, .1195, 0]);
    const b = new THREE.BufferGeometry(), P = [], I = [], n = 28, m = 8; for (const [dy, top] of [[.0022, 1], [-.0022, 0]]) for (let i = 0; i <= n; i++) for (let j = 0; j <= m; j++) { const a = (i / n * 2 - 1) * 1.0, k = j / m, ex = .098 * Math.sqrt(Math.max(0, 1 - Math.abs(i / n * 2 - 1) ** 2.4)), r = .117 + ex * k; P.push(r * S(a) * (1 - .10 * k), .004 + dy - .0165 * k * k - .75 * (S(a) * r) ** 2 * (k * .8 + .1), r * C(a)); }
    const w = m + 1, q = (n + 1) * w; for (let i = 0; i < n; i++) for (let j = 0; j < m; j++) { const a = i * w + j; I.push(a, a + 1, a + w, a + 1, a + w + 1, a + w); I.push(q + a, q + a + w, q + a + 1, q + a + 1, q + a + w, q + a + w + 1); } for (let i = 0; i < n; i++) { const a = i * w + m; I.push(a, q + a, a + w, q + a, q + a + w, a + w); } b.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); b.setIndex(I); b.computeVertexNormals(); part(g, b, main);
    const s = new THREE.Shape(); for (let i = 0; i < 10; i++) { const a = i * PI / 5, r = i % 2 ? .0085 : .019; s[i ? 'lineTo' : 'moveTo'](r * S(a), r * C(a)); } const star = part(g, new THREE.ExtrudeGeometry(s, { depth: .003, bevelEnabled: false }), white, [0, .053, .1155]); star.rotation.x = -.34; g.children.at(-1).rotation.x = -.34;
  },
  bucket(g) {
    part(g, turn([[.119, .000], [.1175, .040], [.111, .078], [.104, .092], [.090, .0975], [.04, .099], [0, .099]], null), main); brim(g, .114, .178, r => .008 - .040 * ((r - .114) / .064) ** 1.25, main, dark, [.138, .152, .166], (v, a, r, k) => { v.y += .005 * C(a * 2) * k; }); part(g, turn([[.1196, .006], [.1205, .008], [.1192, .026], [.1180, .027]], null, 72, false), second, [0, 0, 0], false);
  },
  bear(g) { animal(g, 'bear'); }, bunny(g) { animal(g, 'bunny'); },
  straw(g) {
    const gold = live.gold = toon('#e8c878'), brown = toon('#b98f45'); part(g, turn([[.118, .002], [.116, .040], [.110, .074], [.101, .092], [.084, .100], [.045, .104], [0, .105]], (v, a, r) => { const d = 1 + .008 * S(v.y * 520); v.x *= d; v.z *= d; }, 72), gold);
    live.brim = brim(g, .112, .207, r => .009 - .012 * ((r - .112) / .095) ** 1.4, gold, brown, [.134, .152, .170, .188], null).map(m => ({ a: m.geometry.attributes.position, p: m.geometry.attributes.position.array.slice() }));
    part(g, turn([[.1185, .006], [.1205, .008], [.1190, .032], [.1165, .034]], null, 72, false), main); for (const s of [1, -1]) { const l = part(g, egg(.017, .010, .005), main, [.1130 + .002 * s, .021, -.036 + s * .016]); l.rotation.set(0, 1.25, s * .35); g.children.at(-1).rotation.copy(l.rotation); } for (const s of [1, -1]) { const l = part(g, egg(.006, .024, .0022), main, [.1290, .006, -.036 + s * .011]); l.rotation.set(s * .25, 0, .95); g.children.at(-1).rotation.copy(l.rotation); } part(g, egg(.0065), main, [.1175, .021, -.036]);
    const d = new THREE.Group(); d.position.set(.092, .031, .078); d.rotation.set(0, .87, 0); g.add(d); for (let i = 0; i < 8; i++) { const l = part(d, egg(.0060, .0115, .0028), white, [.0125 * S(i * PI / 4), .0125 * C(i * PI / 4), .002]); l.rotation.z = -i * PI / 4; d.children.at(-1).rotation.z = l.rotation.z; } part(d, egg(.0072, .0072, .0045), brown, [0, 0, .005], false);
  },
  rainhat(g) {
    part(g, turn([[.119, .000], [.118, .040], [.111, .076], [.090, .100], [.050, .112], [0, .115]], null), main); brim(g, .114, .180, r => .009 - .036 * ((r - .114) / .066) ** 1.2, main, dark, [.170], (v, a, r, k) => { const f = C(a); v.y += k * (f > 0 ? .018 * f : .012 * f); if (f < 0) v.z *= 1 + .16 * k * -f; }, .0036); part(g, turn([[.1197, .010], [.1210, .012], [.1200, .020], [.1186, .021]], null, 72, false), dark, [0, 0, 0], false);
  }
};
function animal(g, kind) {          // 폭신한 모자와 움직이는 귀
  part(g, turn(DOME, null), main); part(g, turn([[.119, -.012], [.128, -.010], [.132, .004], [.128, .018], [.119, .020]], (v, a) => { v.y += .0010 * S(a * 31); }, 96), white); const L = live[kind] = { ears: [], a: 0, v: 0 }, blush = toon('#f0a9b8');
  for (const s of [1, -1]) { const e = new THREE.Group(); e.position.set(s * (kind === 'bear' ? .080 : .044), kind === 'bear' ? .092 : .104, kind === 'bear' ? .012 : 0); g.add(e); if (kind === 'bear') { part(e, egg(.034, .033, .016), main, [s * .008, .020, 0]); part(e, egg(.021, .020, .007), blush, [s * .008, .020, .0125], false); } else { part(e, egg(.021, .066, .012), main, [0, .056, 0]); part(e, egg(.0115, .048, .005), blush, [0, .056, .0095], false); } L.ears.push([e, s]); }
}
const made = {}, FIT = .87;          // 머리에 붙는 크기
 export const HATS = Object.keys(MAKE).concat('capback'), has = k => HATS.includes(k);
export function casual(box, kind, hex) {          // 고른 모자만 보인다
  if (!main) { main = toon('#ffffff'); dark = toon('#ffffff'); second = toon('#ffffff'); white = toon('#fbf6ec'); } const k = kind === 'capback' ? 'cap' : kind; if (MAKE[k] && !made[k]) { made[k] = new THREE.Group(); box.add(made[k]); MAKE[k](made[k]); } for (const n in made) made[n].visible = n === k; if (!made[k]) return;
  made[k].rotation.y = kind === 'capback' ? PI : k === 'beret' ? .25 : 0; made[k].scale.set(FIT, .85, FIT); tint(main, hex); tint(dark, hex, .74); tint(second, hex, .86);
}
export function liveHat(o) {          // o: { kind, dt, sleep, vy(아래가 +), jump(놀람), pace: [초당 걸음, 높이], music }
  const dt = Math.min(.04, o.dt), t = performance.now() / 1000, k = o.kind; if (!has(k)) return; const step = o.pace?.[0] ? S(t * o.pace[0] * PI) : 0, shake = clamp(o.vy, -4, 4);
  if (k === 'pom' && live.pom) { const p = live.pom; for (const [x, v, aim] of [['x', 'v', step * .22 + (o.music ? .25 * S(t * 7) : 0)], ['z', 'w', -shake * .16 + Math.abs(step) * .10]]) { p[v] += ((aim - p[x]) * 190 - p[v] * 7) * dt; p[x] = clamp(p[x] + p[v] * dt, -.7, .7); } p.g.rotation.set(p.z, 0, p.x); }
  if (live[k]?.ears) { const e = live[k], aim = o.sleep ? 1 : o.jump || shake > .5 ? -.35 : step * .10 + (S(t * .7) > .96 ? .25 : 0); e.v += ((aim - e.a) * 120 - e.v * 11) * dt; e.a += e.v * dt; for (const [g, s] of e.ears) g.rotation.set(k === 'bunny' ? -.12 - Math.max(0, e.a) * .35 : 0, 0, k === 'bunny' ? -s * (.16 + 1.15 * e.a) : -s * (.28 + .75 * e.a)); }
  if (k === 'straw' && live.brim) { for (const { a, p } of live.brim) { for (let i = 0; i < a.count; i++) { const x = p[i * 3], z = p[i * 3 + 2], r = Math.hypot(x, z), q = Math.atan2(x, z); a.array[i * 3 + 1] = p[i * 3 + 1] + clamp((r - .13) / .08, 0, 1) * (.0035 * S(q * 3 + t * 1.6) + .0025 * S(q * 2 - t * 1.1) + .010 * C(q * 2) - .010 * shake); } a.needsUpdate = true; } }
}
