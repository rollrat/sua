// 햄버거: 두 손으로 들고 다섯 입에 나눠 먹는다.  베어 문 자리는 셰이더로 파내고, 파인 면에는 층마다 속 색을 칠한다
import { api } from './app.js';
import { toon, ink, props, DO, POSES, KIND, extra, look, turn, arm, handRot, fingers } from './acts.js';
const { THREE, state } = api, V = (x, y, z) => new THREE.Vector3(x, y, z), clamp = THREE.MathUtils.clamp, ease = x => { x = clamp(x, 0, 1); return x * x * (3 - 2 * x); };
const BITES = [[0, -.066, .034], [-.036, -.046, .032], [.036, -.044, .032], [0, -.020, .036]], uN = { value: 0 };          // 입 자국 [x, z, 반지름] (-Z: 입 쪽), uN: 지금까지 베어 문 수
const CUT = `varying vec3 vL; uniform float uN; float rim = 1.; void bite() { vec3 B[4]; ${BITES.map((b, i) => `B[${i}] = vec3(${b.map(v => v.toFixed(4)).join(', ')});`).join(' ')} for (int i = 0; i < 4; i++) { vec2 d = vL.xz - B[i].xy; if (float(i) < uN) rim = min(rim, length(d) - B[i].z - .0016 * sin(atan(d.y, d.x) * 13.)); } if (rim < 0.) discard; }\n`;
const cut = (m, inner) => { const c = m.clone(); c.uniforms = { ...m.uniforms, uN }; c.vertexShader = 'varying vec3 vL;\n' + m.vertexShader.replace('void main() {', 'void main() { vL = position;'); c.fragmentShader = m.fragmentShader.replace('void main() {', CUT + 'void main() { bite();'); if (inner) { const k = parseInt(inner.slice(1), 16); c.side = THREE.DoubleSide; c.fragmentShader = c.fragmentShader.replace(/\}\s*$/, `if (!gl_FrontFacing || rim < .0042) gl_FragColor = vec4(${[k >> 16, k >> 8 & 255, k & 255].map(v => (v / 255).toFixed(3)).join(', ')}, 1.); }`); } return c; };
export function makeBurger() {
  const g = new THREE.Group(), body = new THREE.Group(), line = cut(ink); g.add(body);
  const add = (geo, hex, inner, edge = true) => { const m = new THREE.Mesh(geo, cut(toon(hex), inner)); m.frustumCulled = false; m.renderOrder = 2; body.add(m); if (edge) { const o = new THREE.Mesh(geo, line); o.frustumCulled = false; o.renderOrder = 3.5; body.add(o); api.outlines.push(o); } };
  const lathe = P => new THREE.LatheGeometry(P.map(p => new THREE.Vector2(...p)), 48), bend = (geo, f) => { const p = geo.attributes.position, v = V(); for (let i = 0; i < p.count; i++) { v.fromBufferAttribute(p, i); f(v); p.setXYZ(i, v.x, v.y, v.z); } geo.computeVertexNormals(); return geo; };
  add(lathe([[0, -.033], [.040, -.033], [.050, -.030], [.054, -.023], [.053, -.016], [.049, -.013], [0, -.013]]), '#dc9a4e', '#fbe6bd');
  add(lathe([[0, -.014], [.050, -.014], [.056, -.011], [.057, -.007], [.055, -.003], [.050, -.001], [0, -.001]]), '#7a4630', '#9c5d42');
  add(bend(new THREE.BoxGeometry(.088, .003, .088, 12, 1, 12).rotateY(Math.PI / 4).translate(0, .001, 0), v => { v.y -= Math.max(0, Math.hypot(v.x, v.z) - .050) * 1.1; }), '#ffc53d', '#ffd766');
  add(lathe([[0, .002], [.048, .002], [.051, .005], [.048, .008], [0, .008]]), '#e2503f', '#f58a72');
  add(bend(lathe([[0, .008], [.035, .008], [.058, .007], [.061, .009], [.058, .012], [.035, .012], [0, .012]]), v => { const r = Math.hypot(v.x, v.z), a = Math.atan2(v.z, v.x), k = clamp((r - .036) / .024, 0, 1); v.y += k * .0045 * Math.sin(a * 11); const q = 1 + k * .05 * Math.sin(a * 7 + 1); v.x *= q; v.z *= q; }), '#7fc24a', '#b7e08a');
  add(lathe([[0, .011], [.048, .011], [.055, .015], [.057, .021], [.054, .030], [.045, .039], [.031, .045], [.015, .048], [0, .0485]]), '#e0994a', '#fbe6bd');
  for (let i = 0; i < 26; i++) { const r = .046 * Math.sqrt((i + .5) / 26), a = i * 2.39996, y = .0485 - .0185 * (r / .054) ** 2.6; add(new THREE.SphereGeometry(1, 8, 6).scale(.0017, .0011, .0029).rotateY(a * 1.7).translate(r * Math.cos(a), y, r * Math.sin(a)), '#fff0cf', '#fff0cf', false); }          // 참깨
  g.userData.body = body; api.bones.UpperChest.add(g); return g;
}
export const BITE = 3.8, MEAL = BITE * 4 + 5.6;          // 한 입에 걸리는 시간과, 다 먹고 손을 모을 때까지의 시간(초)
const MOUTH = V(0, .030, .098), HOLD = V(0, -.035, .235), NEAR = [.056, .046, .046, .030, .016]; let mine = null;
KIND.burger = KIND.burgerS = 'burger'; POSES.push(['burger', 'stand'], ['burgerS', 'sit']);
DO.burger = (t, w) => {
  const g = props.burger, B = api.bones, C = B.UpperChest, m = t % MEAL, n = Math.min(4, Math.floor(m / BITE)), c = m - n * BITE, end = ease((m - BITE * 4 - 1.3) / .8) * (1 - ease((m - MEAL + .5) / .5));
  const up = ease((c - .1) / .75) * (1 - ease((c - 1.25) / .7)), open = c > .45 && c < 1.02, chew = c > 1.1 && (n < 4 || c < 2.7), s = Math.sin;
  uN.value = n + (c > 1.05 ? 1 : 0); g.userData.body.visible = !(n === 4 && c > 1.05); g.userData.body.scale.setScalar(m < .4 && t > 1 ? Math.max(.01, ease(m / .4)) : 1);
  const nod = chew ? s(c * 9) : 0; turn('Neck', .10 * up + .05 + .06 * end + look.y * .15, look.x * .22 * (1 - up), 0, w); turn('Head', .03 * up + .06 + .014 * nod + .08 * end + look.y * .2, look.x * .3 * (1 - up), .03 * s(t * .8) * (1 - up) + .012 * nod, w); C.updateWorldMatrix(true, true);
  // 햄버거: 가슴 앞에서 입으로.  기울여 들어서 베어 문 쪽이 위로 보인다
  const tilt = .95 - .75 * up, mouth = C.worldToLocal(B.Head.localToWorld(MOUTH.clone())), d = NEAR[n], bx = BITES[n]?.[0] || 0, p = V(-bx, mouth.y - Math.sin(tilt) * d, mouth.z + Math.cos(tilt) * d).lerp(HOLD, 1 - up); p.y += .004 * s(t * 1.6); g.position.copy(p); g.rotation.set(tilt, 0, 0);
  const M = C.matrixWorld, dir = v => v.transformDirection(M), half = (.064 - (n > 2 ? .006 : 0)) * (1 - end) + .024 * end, q = p.clone().lerp(V(0, -.010, .185), end);
  for (const k of [1, -1]) { const L = k > 0, f = V(-.30 * k, .62, .72).lerp(V(-.10 * k, 1, .10), end).normalize(), at = V(q.x + half * k, q.y - .004, q.z - .004).addScaledVector(f, -.082).applyMatrix4(M); arm(L, at, handRot(L, dir(f.clone()), dir(V(-1, 0, .10 * (1 - end)).multiply(V(k, 1, 1)))), V(.75 * k, -1, -.15), w);
    const o = 1 - end; fingers(L, [[.35 * o, .55 * o, .35 * o], [.40 * o, .60 * o, .35 * o], [.45 * o, .60 * o, .35 * o], [.50 * o, .60 * o, .35 * o]], [.35 * o, .25 * o, .1 * o], w); }
  if (w > .5) state.target = mine = !chew && end > .3 ? { happy: 1 } : open ? { aa: 1 } : chew ? { ou: .28 + .28 * s(c * 9), relaxed: .5 } : { smile: .7 };
};
extra.push(() => { if (mine && KIND[state.pose] !== 'burger') { if (state.target === mine) state.target = {}; mine = null; } });          // 그만 먹으면 입 모양을 돌려놓는다
