// 오픈소스 마스코트 셋.  모두 고쳐 써도 된다고 풀린 캐릭터를 3D로 새로 만들었다 (조건과 만든 사람은 README)
// 페리스: Karen Rustad Tölva, CC0 / 턱스: Larry Ewing (lewing@isc.tamu.edu), The GIMP / 고퍼: Renee French, CC BY 4.0, 3D로 고쳐 만듦
import { api } from './app.js';
import { part, toon } from './acts.js';
const { THREE } = api, S = Math.sin, C = Math.cos, PI = Math.PI, { clamp } = THREE.MathUtils, E = (dt, x) => 1 - Math.exp(-dt * x);
const G = (p, x = 0, y = 0, z = 0) => { const g = new THREE.Group(); g.position.set(x, y, z); p.add(g); return g; }, ball = (x, y = x, z = x) => new THREE.SphereGeometry(1, 24, 16).scale(x, y, z), rod = (r, l) => new THREE.CapsuleGeometry(r, l, 5, 12), cone = (r, h) => new THREE.ConeGeometry(r, h, 10);
const lathe = P => new THREE.LatheGeometry(new THREE.SplineCurve(P.map(p => new THREE.Vector2(...p))).getPoints(28).map(p => new THREE.Vector2(Math.max(0, p.x), p.y)), 30);
const smile = (p, r, mat, x, y, z, w = .0011) => { const m = part(p, new THREE.TorusGeometry(r, w, 6, 16, PI * .8), mat, [x, y, z], false); m.rotation.z = PI * 1.1; return m; };
// ---------------------------------------------------------------- 페리스
const F = { legs: [], claws: [], eyes: [], snap: 0 };
export function makeFerris() {
  const root = new THREE.Group(), o = toon('#f0672b'), d = toon('#c8451c'), k = toon('#231a1c'), w = toon('#ffffff'); F.all = G(root); F.body = G(F.all, 0, .040, 0);
  part(F.body, ball(.066, .034, .042), o); for (let i = 0; i < 9; i++) { const a = PI * (.06 + .88 * i / 8), c = part(F.body, ball(.0068, .0135, .0068), o, [.064 * C(a), .033 * S(a) + .003, -.004]); c.rotation.z = a - PI / 2; } part(F.body, ball(.056, .014, .036), d, [0, -.022, .002]);
  for (const s of [1, -1]) {
    const e = G(F.body, s * .0165, .012, .0375); part(e, ball(.0088, .0122, .0050), k, [0, 0, 0], false); part(e, ball(.0036, .0044, .0020), w, [.0022, .0044, .0044], false); F.eyes.push(e);
    for (let i = 0; i < 3; i++) { const l = G(F.all, s * (.030 + i * .012), .024, .012 - i * .012); l.rotation.z = s * (.45 + i * .28); part(l, rod(.0046, .018), d, [0, -.011, 0]); F.legs.push([l, s, i]); }
    const a = G(F.body, s * .060, .004, .014); part(a, rod(.0062, .016), o, [s * .008, .005, 0]).rotation.z = -s * .9; const h = G(a, s * .020, .016, .003), up = G(h), dn = G(h); part(h, ball(.0125, .0115, .0100), o); const c1 = part(up, ball(.0082, .0180, .0085), o, [s * .0060, .0165, 0]), c2 = part(dn, ball(.0062, .0140, .0072), o, [-s * .0080, .0140, 0]); c1.rotation.z = -s * .12; c2.rotation.z = s * .10; F.claws.push([a, h, up, dn, s]);
  }
  F.mouth = smile(F.body, .0070, k, 0, .0040, .0412); return root;
}
export function poseFerris(o) {
  const { st, dt, t, q, air, sleep } = o, poked = st.act === 'spin', walk = o.step || o.pace > .004, w = o.dance ? o.beat * 2 : t * 20, snap = st.act === 'snap', wave = st.act === 'wave';
  F.body.scale.set(1 - q * .5, 1 + q, 1 - q * .5); F.body.position.y = (sleep ? .028 : .040) + (walk ? .003 * Math.abs(S(w)) : 0) + q * .02; F.body.rotation.z = walk && !o.dance ? .05 * S(w) : 0;
  F.legs.forEach(([l, s, i]) => { l.rotation.z = s * (.45 + i * .28 + (air ? .35 * S(t * 30 + i * 2) : sleep ? .5 : walk ? .32 * S(w + i * 2.1 + (s > 0 ? PI : 0)) : 0)); });
  for (const [a, h, up, dn, s] of F.claws) { const lift = sleep ? -.75 : air || poked ? .95 + .12 * S(t * 26 + s) : o.dance ? .35 + .5 * S(o.beat * 2 + (s > 0 ? 0 : PI)) : wave && s > 0 ? .8 + .3 * S(st.t * 15) : snap ? .45 : .08 + .05 * S(t * 2 + s); a.rotation.z += (s * lift - a.rotation.z) * E(dt, 18);
    const open = sleep ? .02 : poked || air ? .38 : snap || o.dance ? .42 * Math.max(0, S((o.dance ? o.beat * 2 : st.t * 16) + (s > 0 ? 0 : 1.2))) : .16 + .05 * S(t * 1.7 + s); up.rotation.z = -s * open; dn.rotation.z = s * open * .7; }
  for (const e of F.eyes) { const shut = sleep || st.blink < 0; e.children[1].visible = !shut; e.scale.y = shut ? .13 : poked ? 1.18 : 1; } F.mouth.scale.setScalar(poked || o.dance ? 1.35 : sleep ? .6 : 1);
}
// ---------------------------------------------------------------- 턱스
const X = { wings: [], feet: [], eyes: [], lie: 0 };
export function makeTux() {
  const root = new THREE.Group(), k = toon('#26262e'), w = toon('#fbf8f0'), y = toon('#f5b324'), d = toon('#d98a1a'), b = toon('#15151a'); X.all = G(root); X.body = G(X.all, 0, .008, 0);
  part(X.body, lathe([[0, 0], [.034, .002], [.047, .022], [.045, .048], [.032, .074], [.026, .086], [0, .092]]), k).scale.z = .86; const belly = part(X.body, ball(.036, .037, .022), w, [0, .037, .0220], false); belly.rotation.x = -.10;
  X.head = G(X.body, 0, .098, .002); part(X.head, ball(.030, .031, .029), k); for (const s of [1, -1]) part(X.head, ball(.0145, .0165, .0100), w, [s * .0115, .001, .0195], false);
  for (const s of [1, -1]) {
    const e = G(X.head, s * .0105, .006, .0268); part(e, ball(.0066, .0092, .0040), w, [0, 0, 0], false); part(e, ball(.0032, .0044, .0022), b, [-s * .0014, -.0004, .0034], false); X.eyes.push(e);
    const a = G(X.body, s * .036, .068, 0); part(a, ball(.0085, .031, .0170), k, [s * .003, -.026, 0]); X.wings.push([a, s]); const f = G(X.all, s * .022, .006, .012); part(f, ball(.0165, .0070, .0240), y, [0, 0, .008]); for (const x of [-.009, 0, .009]) part(f, ball(.0058, .0054, .0085), y, [x, -.0006, .028 - Math.abs(x) * .3], false); X.feet.push([f, s]);
  }
  X.beak = G(X.head, 0, -.0065, .0265); part(X.beak, ball(.0135, .0052, .0125), y, [0, .0018, .004]); X.jaw = G(X.beak, 0, -.0014, 0); part(X.jaw, ball(.0112, .0034, .0100), d, [0, -.001, .0035]); const tail = part(X.body, cone(.013, .026), k, [0, .012, -.042]); tail.rotation.x = -1.9; return root;
}
export function poseTux(o) {
  const { st, dt, t, q, air, sleep } = o, poked = st.act === 'spin', walk = o.step || o.pace > .004, w = o.dance ? o.beat : t * 13, slide = st.act === 'slide'; X.lie += ((slide && st.t < 1.7 ? 1 : 0) - X.lie) * E(dt, 11); const L = X.lie, go = slide ? S(clamp(st.t / 1.7, 0, 1) * 2 * PI) : 0;
  X.all.rotation.set(L * 1.32, 0, walk ? .13 * S(w) * (1 - L) : 0, 'YXZ'); X.all.rotation.y = L * 1.05; X.all.position.set((go * .022 - .052) * L, L * .036, -L * .030); X.body.scale.set(1 - q * .5, 1 + q, 1 - q * .5); X.body.rotation.x = sleep ? .10 : 0;
  X.head.rotation.set(-L * 1.05 + (sleep ? .42 : 0) + (poked ? -.25 : 0), 0, sleep ? .14 : .06 * S(t * 1.4)); X.head.position.y = .098 - (sleep ? .004 : 0) + q * .03;
  for (const [a, s] of X.wings) { const up = sleep ? .05 : air || poked ? 1.5 + .55 * S(t * 34) : L > .3 ? .9 : o.dance ? .8 + .6 * S(o.beat * 2 + (s > 0 ? 0 : PI)) : st.act === 'wave' && s > 0 ? 2.1 + .4 * S(st.t * 15) : walk ? .5 : .16 + .03 * S(t * 2.2); a.rotation.z += (s * up - a.rotation.z) * E(dt, 20); }
  X.feet.forEach(([f, s]) => { f.position.y = .006 + (walk && !air ? .010 * Math.max(0, s * S(w)) : 0) * (1 - L); f.rotation.x = air ? .5 + .3 * S(t * 26 + s) : L * 1.0; f.rotation.y = s * .28; }); X.jaw.rotation.x = air || poked ? .45 : o.dance ? .25 * Math.abs(S(o.beat * 2)) : 0; for (const e of X.eyes) { const shut = sleep || st.blink < 0; e.children[0].visible = !shut; e.children[1].scale.set(shut ? 1.9 : 1, shut ? .22 : 1, 1); }
}
// ---------------------------------------------------------------- 고퍼
const P = { arms: [], feet: [], eyes: [], down: 0 };
export function makeGopher() {
  const root = new THREE.Group(), b = toon('#74cfe6'), i = toon('#4fa9c4'), t = toon('#f0d7ae'), w = toon('#ffffff'), k = toon('#1e1c22'); P.all = G(root); P.body = G(P.all, 0, .008, 0);
  part(P.body, lathe([[0, 0], [.030, .001], [.042, .018], [.043, .050], [.041, .088], [.034, .112], [.018, .125], [0, .128]]), b).scale.z = .88;
  for (const s of [1, -1]) {
    const r = G(P.body, s * .032, .115, -.004); part(r, ball(.0105, .0115, .0070), b); part(r, ball(.0055, .0062, .0040), i, [0, .0004, .0046], false);
    const e = G(P.body, s * .0195, .095, .0295); part(e, ball(.0170, .0176, .0100), w); const p = G(e); part(p, ball(.0052, .0062, .0024), k, [0, 0, .0096], false); part(p, ball(.0018, .0020, .0012), w, [.0016, .0024, .0116], false); const lid = part(e, ball(.0172, .0178, .0102), b, [0, 0, .0006], false); lid.visible = false; const line = part(e, new THREE.TorusGeometry(.0095, .0011, 6, 16, PI), k, [0, .003, .0112], false); line.rotation.z = PI; line.visible = false; P.eyes.push([e, p, lid, line, s]);
    const a = G(P.body, s * .040, .056, .006); part(a, ball(.0078, .0145, .0078), t, [s * .003, -.010, 0]); P.arms.push([a, s]); const f = G(P.all, s * .020, .005, .014); part(f, ball(.0120, .0062, .0165), t); P.feet.push([f, s]);
  }
  part(P.body, ball(.0110, .0070, .0070), t, [0, .0765, .0370]); part(P.body, ball(.0060, .0044, .0044), k, [0, .0815, .0425], false); part(P.body, new THREE.BoxGeometry(.0072, .0074, .0026), w, [0, .0680, .0395]); part(P.body, new THREE.BoxGeometry(.0008, .0072, .0010), k, [0, .0680, .0411], false); part(P.body, ball(.010), b, [0, .010, -.038]); return root;
}
export function poseGopher(o) {
  const { st, dt, t, q, air, sleep } = o, poked = st.act === 'spin', walk = o.step || o.pace > .004, w = o.dance ? o.beat : t * 15, hide = st.act === 'hide', k = st.t; P.down += ((hide && k > .15 && k < 2.1 ? (k > 1.15 ? .62 : 1) : 0) - P.down) * E(dt, hide ? 13 : 20);          // 머리카락 속으로 쏙, 눈만 내밀었다가 다시 나온다
  P.all.position.y = -.118 * P.down + (sleep ? -.004 : 0); P.all.rotation.set(sleep ? .10 : 0, 0, walk ? .09 * S(w) : 0); P.body.scale.set(1 - q * .45, 1 + q, 1 - q * .45); P.body.rotation.z = sleep ? .10 : 0;
  for (const [a, s] of P.arms) { const up = sleep ? .1 : air || poked ? 2.6 + .3 * S(t * 28 + s) : o.dance ? 1.5 + .9 * S(o.beat * 2 + (s > 0 ? 0 : PI)) : st.act === 'wave' && s > 0 ? 2.4 + .4 * S(k * 15) : .45 + .05 * S(t * 2 + s); a.rotation.z += (s * up - a.rotation.z) * E(dt, 18); a.rotation.x = walk && !o.dance ? .5 * S(w + (s > 0 ? 0 : PI)) : 0; }
  P.feet.forEach(([f, s]) => { f.position.y = .005 + (walk && !air ? .009 * Math.max(0, s * S(w)) : 0); f.rotation.x = air ? .5 + .3 * S(t * 24 + s) : 0; });
  const lx = hide ? .0055 * S(k * 7) : st.act === 'look' ? 0 : .0030 * S(t * .7), ly = air ? .004 : hide ? .002 : .0012 * S(t * .9); for (const [e, p, lid, line, s] of P.eyes) { const shut = sleep || st.blink < 0; lid.visible = line.visible = shut; p.visible = !shut; p.position.set(lx - s * .0022 + (poked ? .0045 * C(t * 16 + s) : 0), ly + (poked ? .0045 * S(t * 16 + s) : 0), 0); e.scale.setScalar(air ? 1.08 : 1); }
}
