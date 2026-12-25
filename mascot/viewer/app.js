// Modified from https://github.com/youngbin201/sua (Copyright (c) 2026 youngbin201) for the desktop mascot: transparent background, no floor, frame hooks
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { VRMLoaderPlugin } from '@pixiv/three-vrm';
import { VERT, FRAG, DEPTH_FRAG, OUT_FRAG, FLOOR_FRAG, SEAT_VERT, SEAT_FRAG } from './shaders.js';
import { STILLS, MOVES, loadClips, sample } from './clips.js';

const Q = new URLSearchParams(location.search), $ = s => document.querySelector(s), canvas = $('#view');
let renderer; try { renderer = new THREE.WebGLRenderer({ canvas, alpha: true, antialias: Q.get('aa') !== '0', stencil: true, preserveDrawingBuffer: Q.has('shot') }); } catch (e) { $('#load').className = 'bad'; $('#bar').hidden = true; $('#msg').textContent = '이 브라우저에서는 3D 화면(WebGL)을 켤 수 없어요. 다른 브라우저로 열어 보세요.'; throw e; }
renderer.outputColorSpace = THREE.LinearSRGBColorSpace; renderer.autoClear = false;
const BG = new THREE.Vector3(), FL = new THREE.Vector3(), RM = { matches: false };
const probe = document.createElement('i'); probe.hidden = true; document.body.append(probe);
function theme() { for (const [v, n] of [[BG, '--bg'], [FL, '--floor']]) { probe.style.color = `var(${n})`; const m = getComputedStyle(probe).color.match(/[\d.]+/g).map(Number); v.set(m[0], m[1], m[2]).divideScalar(255); } }
theme(); matchMedia('(prefers-color-scheme: dark)').addEventListener('change', theme); new MutationObserver(theme).observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme'] });
const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(+Q.get('fov') || 14, 1, .05, 60), ctl = new OrbitControls(camera, canvas);
Object.assign(ctl, { enableDamping: true, dampingFactor: .08, minDistance: Q.has('shot') ? .04 : .65, maxDistance: 13, zoomSpeed: .8, rotateSpeed: .75 });

// ---------------------------------------------------------------- shared uniforms, shadow map
const SM = 2048, sun = new THREE.OrthographicCamera(-.98, .98, .98, -.98, .1, 6);
const smap = new THREE.WebGLRenderTarget(SM, SM, { depthTexture: new THREE.DepthTexture(SM, SM, THREE.FloatType), minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter });
const G = { tSh: { value: smap.depthTexture }, uShM: { value: new THREE.Matrix4() }, uL: { value: new THREE.Vector3(0, 1, 1) }, uF: { value: new THREE.Vector3(0, 0, 1) }, uLight: { value: new THREE.Vector3(1, 1, 1) }, uMode: { value: 0 }, uPx: { value: .0005 }, uShOn: { value: 1 }, uHat: { value: new THREE.Matrix4() }, uHatOn: { value: 0 } };
const KIND = {
  Face: { def: { SKIN: 1, FACE: 1 }, u: { uShade: [.915, .765, .750], uTh: -.44, uW: .12, uCast: .20, uSo: .0200, uFore: .85, uEar: [1, 1, 1] }, line: [.36, .17, .155], w: .0011, k: 3.9, back: .0025 },
  Body: { def: { SKIN: 1, NMAP: 1 }, u: { uShade: [.915, .765, .750], uTh: .0, uW: .12, uCast: .92, uSo: .002 }, line: [.36, .17, .155], w: .0009, k: 3.0, back: .0010 },
  Cloth: { def: { CLOTH: 1, NMAP: 1 }, u: { uShade: [.725, .738, .805], uTh: .08, uW: .22, uCast: .88, uSo: .002 }, line: [.34, .34, .42], w: .0008, back: .0018 },
  Hair: { def: { HAIR: 1, NMAP: 1, DOUBLE: 1 }, u: { uBand: [.735, .745, 0], uRing: [.06, .20, 0], uGl: 0, uShade: [.66, .66, .70], uTh: .02, uW: .34, uCast: .8, uSo: .003 }, line: [.35, .35, .38], w: .0006 },
  HairFront: { def: { HAIR: 1, NMAP: 1, DOUBLE: 1 }, u: { uBand: [.735, .745, 0], uRing: [.06, .20, 0], uGl: 0, uShade: [.66, .66, .70], uTh: .02, uW: .34, uCast: .8, uSo: .003 }, line: [.35, .35, .38], w: .0005 },
  Eye: { def: { EYE: 1, DOUBLE: 1 }, u: { uShade: [1, 1, 1], uTh: 0, uW: .1, uCast: .5, uSo: .006 } }
};
const kindOf = n => ({ ClothShoes: 'Cloth', ClothInner: 'Cloth', BodyInner: 'Body', BodySleeve: 'Body', })[n] || n.replace(/^Hair[A-Z](?=Front|$)/, 'Hair'), hairOf = n => /^Hair/.test(n) ? n.slice(4).replace('Front', '') || 'A' : undefined, wearOf = n => ({ Cloth: 'uniform', ClothShoes: 'uniform', ClothInner: 'inner', BodyInner: 'inner', BodySleeve: 'uniform' })[n], plain = o => o.name.replace(/_\d+$/, '');          // mesh name -> kind of material, hairstyle and outfit it belongs to (none: always there)
const mats = {}, outlines = [], worn = [], haired = [], { outfits, wear: WEAR, hair: HAIR1 } = document.documentElement.dataset, BOTH = outfits === 'both', HAIRS = !!HAIR1;          // <html data-outfits="both">: the model holds the body-check outfit too; <html data-hair="A">: it holds both hairstyles, long hair (A) and ponytail (P), and this one is shown first
function mk(kind, tex, extra = {}) {
  const k = KIND[kind], u = { ...G, tB: { value: tex.b }, tN: { value: tex.n }, tO: { value: tex.o }, uNs: { value: kind.startsWith('Hair') ? .9 : 1 }, uAlpha: { value: 1 } };
  for (const [n, v] of Object.entries({ ...k.u, ...extra.u })) u[n] = { value: Array.isArray(v) ? new THREE.Vector3(...v) : v };
  return new THREE.ShaderMaterial({ defines: { ...k.def, ...(kind.startsWith('Hair') ? { CAP: 1 } : {}), ...(extra.defines || {}) }, uniforms: u, vertexShader: VERT, fragmentShader: FRAG, side: k.def.DOUBLE ? THREE.DoubleSide : THREE.FrontSide, ...(extra.props || {}) });
}
const depthMat = new THREE.ShaderMaterial({ vertexShader: VERT, fragmentShader: DEPTH_FRAG, side: THREE.DoubleSide, colorWrite: false });
const floor = new THREE.Mesh(new THREE.CircleGeometry(12, 64).rotateX(-Math.PI / 2), new THREE.ShaderMaterial({ uniforms: { ...G, uBg: { value: BG }, uFl: { value: FL }, uBelt: { value: new THREE.Vector2() } }, vertexShader: 'varying vec3 vP; void main() { vec4 w = modelMatrix * vec4(position, 1.); vP = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }', fragmentShader: FLOOR_FRAG })); floor.renderOrder = -10; scene.add(floor);
const seat = new THREE.Group(), seatMat = new THREE.ShaderMaterial({ uniforms: { ...G, uBg: { value: BG }, uFl: { value: FL } }, vertexShader: SEAT_VERT, fragmentShader: SEAT_FRAG }); scene.add(seat);

// ---------------------------------------------------------------- load
let vrm, bones = {}, rest = {}, restW = {}, POSE = {}, CLIP = {}, faceMeshes = [], names = []; const state = { expr: {}, target: {}, pose: 'idle', wear: BOTH && (Q.get('wear') || WEAR) === 'inner' ? 'inner' : 'uniform', hair: HAIRS && (Q.get('hair') || HAIR1).toUpperCase() || 'A', blink: true, turn: false, follow: true, outline: true, mode: 0, gaze: !Q.has('shot') };
const say = (t, k) => { $('#msg').textContent = t; if (k !== undefined) $('#bar i').style.width = (k * 100).toFixed(1) + '%'; };
const SIZE = 21.10e6;                     // size of model.json, used when the server sends no length (split_web.py keeps it up to date)
function graft(m, h) {          // hair.json (make_hair.py): more hairstyles, numbered on from the end of model.json; they share its textures, skeleton and colliders
  const { gltf: g } = m, x = h.gltf, [n, len] = x.base; for (const k in n) if (g[k].length !== n[k]) throw new Error('hair.json: ' + k); for (const k of ['bufferViews', 'accessors', 'meshes', 'materials', 'nodes']) g[k].push(...x[k]);
  const [head, kids] = x.head, s = g.skins[0]; g.nodes[head].children.push(...kids); g.scenes[0].nodes.push(...x.roots); s.joints.push(...x.joints); s.inverseBindMatrices = x.ibm; g.extensions.VRMC_springBone.springs.push(...x.springs); Object.assign(g.nodes.find(o => o.extras?.poses).extras.hair, x.hair);
  const a = atob(m.bin), pad = -len & 3; m.bin = null; return { gltf: g, raw: [a, '\0'.repeat(pad), atob(h.bin)].join('') };
}
function unpack({ gltf, bin, raw }) {          // model.json: the glTF description plus its geometry as base64; the textures lie beside it in tex/
  const s = new TextEncoder().encode(JSON.stringify(gltf)), a = (s.length + 3) & ~3, d = raw ?? atob(bin), out = new Uint8Array(28 + a + d.length), v = new DataView(out.buffer); out.fill(32, 20, 20 + a); out.set(s, 20);
  for (const [i, x] of [0x46546C67, 2, out.length, a, 0x4E4F534A].entries()) v.setUint32(i * 4, x, true); v.setUint32(20 + a, d.length, true); v.setUint32(24 + a, 0x004E4942, true); for (let i = 0; i < d.length; i++) out[28 + a + i] = d.charCodeAt(i); return out.buffer;
}
async function fetchModel(url, tell = () => {}) {
  const loader = new GLTFLoader(); loader.register(p => new VRMLoaderPlugin(p, { autoUpdateHumanBones: false })); loader.register(p => { p.textureLoader = new THREE.TextureLoader(p.options.manager); return { name: 'plain-images' }; });      // decode through <img>
  const more = HAIRS && url.endsWith('.json') ? fetch('hair.json').then(r => r.json()) : null, res = await fetch(url); if (!res.ok) throw new Error(url + ' ' + res.status); const total = +(res.headers.get('content-length') || 0) || 0, rd = res.body.getReader(), parts = []; let n = 0;
  for (;;) { const { done, value } = await rd.read(); if (done) break; parts.push(value); n += value.length; tell(n, total); }
  const raw = new Blob(parts), gltf = await loader.parseAsync(url.endsWith('.json') ? unpack(HAIRS ? graft(JSON.parse(await raw.text()), await more) : JSON.parse(await raw.text())) : await raw.arrayBuffer(), ''), T = i => gltf.parser.getDependency('texture', i), M = {};
  for (const m of gltf.parser.json.materials) {
    const k = m.name.replace('M_', ''), t = { b: await T(m.pbrMetallicRoughness.baseColorTexture.index), n: m.normalTexture ? await T(m.normalTexture.index) : null, o: await T(m.occlusionTexture.index) };
    for (const x of Object.values(t)) if (x) { x.colorSpace = THREE.NoColorSpace; x.anisotropy = 8; x.needsUpdate = true; }
    M[k] = { kind: k, tex: t };
  }
  const found = []; gltf.scene.traverse(o => { if (o.isSkinnedMesh) found.push(o); }); return { gltf, M, found };
}
function dress(o, M) {          // our materials, the outline copy, and for the eyes the copy that shows through the fringe
  const n = plain(o), k = kindOf(n), w = wearOf(n), h = hairOf(n); o.frustumCulled = false; if (w) worn.push([w, o]); if (h) haired.push([h, o]); o.renderOrder = { Face: 0, Body: 1, Cloth: 2, Eye: 3, Hair: 4, HairFront: 6 }[k];
  o.material = mk(k, M.tex, { ...(k === 'HairFront' ? { props: { stencilWrite: true, stencilRef: 1, stencilFunc: THREE.AlwaysStencilFunc, stencilZPass: THREE.ReplaceStencilOp } } : {}) }); if (k === 'Face' || k === 'Eye') faceMeshes.push(o);
  if (KIND[k].w) {
    const m = new THREE.SkinnedMesh(o.geometry, new THREE.ShaderMaterial({ defines: { OUTLINE: 1, ...(k.startsWith('Hair') ? { CAP: 1 } : {}) }, uniforms: { ...G, tB: { value: M.tex.b }, uLine: { value: new THREE.Vector3(...KIND[k].line) }, uWidth: { value: KIND[k].w }, uBack: { value: KIND[k].back || 0 }, uLineK: { value: KIND[k].k || 1.35 } }, vertexShader: VERT, fragmentShader: OUT_FRAG, side: THREE.BackSide }));
    m.bind(o.skeleton, o.bindMatrix); m.frustumCulled = false; m.morphTargetInfluences = o.morphTargetInfluences; m.morphTargetDictionary = o.morphTargetDictionary; m.renderOrder = k.startsWith('Hair') ? 5 : 3.5; o.parent.add(m); outlines.push(m); if (w) worn.push([w, m]); if (h) haired.push([h, m]);
  }
  if (k === 'Eye') {                      // brows and lashes stay faintly visible through the fringe
    const m = new THREE.SkinnedMesh(o.geometry, mk('Eye', M.tex, { defines: { THROUGH: 1 }, props: { transparent: true, depthTest: false, depthWrite: false, stencilWrite: true, stencilRef: 1, stencilFunc: THREE.EqualStencilFunc } })); m.bind(o.skeleton, o.bindMatrix); m.frustumCulled = false; m.morphTargetInfluences = o.morphTargetInfluences; m.renderOrder = 9; o.parent.add(m); state.through = m;
  }
}
async function load(url) {
  const [{ gltf, M, found }, clips] = await Promise.all([fetchModel(url, (n, total) => say(`모델 받는 중 ${(n / 1e6).toFixed(1)}MB`, Math.min(.98, n / (total || SIZE)))), loadClips('poses.json')]); CLIP = clips; say('화면 준비 중', 1); vrm = gltf.userData.vrm; Object.assign(mats, M); const J = gltf.parser.json, root = gltf.scene;
  for (const o of found) dress(o, M[plain(o)] || M[kindOf(plain(o))]); wear(state.wear);
  names = Object.keys(faceMeshes[0].morphTargetDictionary); scene.add(root); root.updateMatrixWorld(true);
  root.traverse(o => { if (o.isBone) { bones[o.name] = o; rest[o.name] = o.position.clone(); restW[o.name] = o.getWorldPosition(new THREE.Vector3()); } if (o.userData && o.userData.poses) POSE = o.userData.poses; });
  const pj = J.nodes.find(x => x.extras && x.extras.poses); if (pj) { POSE = pj.extras.poses; BARE = pj.extras.bare || 0; } for (const [w, n] of [['uniform', 'ClothShoes'], ['inner', 'BodyInner']]) { const o = found.find(o => plain(o) === n); if (o) FEET[w] = soles(o); } joints(pj?.extras.hair); hang(); show(HAIR[state.hair] ? state.hair : 'A'); applyPose(0, 1); vrm.nodeConstraintManager?.update(); vrm.springBoneManager?.reset?.(); window.__info = { get bones() { let n = Object.keys(bones).length; for (const h in HAIR) if (h !== state.hair) n -= HAIR[h].length; return n; }, get tris() { return found.reduce((a, o) => a + (o.visible ? o.geometry.index.count / 3 : 0), 0); }, get verts() { return found.reduce((a, o) => a + (o.visible ? o.geometry.attributes.position.count : 0), 0); } };
}
function wear(w) { state.wear = w; for (const [k, o] of worn) o.visible = k === w; }          // uniform, or the white top and shorts for looking at the body
function facts() { const fmt = n => n >= 1e4 ? (n / 1e4).toFixed(1) + '만' : String(n), i = window.__info; $('#facts').replaceChildren(...[`삼각형 ${fmt(i.tris)}개`, `뼈 ${i.bones}개`, `표정 ${UI.find(u => u[1] === 'expr')[2].length - 1}가지`].map(t => { const s = document.createElement('span'); s.textContent = t; return s; })); }
// ---------------------------------------------------------------- animation
const q1 = new THREE.Quaternion(), q2 = new THREE.Quaternion(), e1 = new THREE.Euler(), I = new THREE.Quaternion(), cur = {};
const eul = (x, y, z) => q2.setFromEuler(e1.set(x, y, z, 'YXZ')), v2 = new THREE.Vector3();
const SHUT = { happy: 1, blink: 1, winkLeft: 1, relaxed: .16, deadpan: .26, smug: .18, shy: .08, sad: .09, angry: .09, squint: .08 };          // how far each mood already closes the lids: the automatic blink adds only the rest
let look = new THREE.Vector2(), lookT = new THREE.Vector2(), blinkT = 2.2, blinkV = 0;
const clip = () => state.pose === 'idle' ? null : CLIP[state.pose] || null, SWING = /^(Hair|Bangs|Skirt)/, NOHIP = new THREE.Vector3(), hipAt = new THREE.Vector3(), v3 = new THREE.Vector3(); let was = '', worn0 = '', since = 0, tr = 1, held = 9;          // tr: how far the change to a new pose has come; held: seconds since it began
function props(c) {          // what a pose needs: a seat (lower by the soles of the shoes when she is barefoot, so her feet still reach the floor), and for walking on the spot a floor that runs along
  const L = c && c.prop || null; seat.position.y = -drop(); if (seat.userData.of === L) return; seat.userData.of = L; seat.clear(); for (const q of L || []) { const m = new THREE.Mesh(new THREE.BoxGeometry(...q.size), seatMat); m.position.set(...q.center); m.frustumCulled = false; seat.add(m); }
}
function applyPose(t, k, dt = 0) {
  if (state.pose !== was) { tr = was ? 0 : 1; was = state.pose; since = t; } if (state.wear !== worn0) { if (worn0) tr = 0; worn0 = state.wear; } held = tr ? held + dt : 0; tr = Math.min(1, tr + dt / .5); into = t - since;
  const tpose = state.pose === 'tpose', c = clip(), S = c && sample(c, RM.matches && c.loop ? 0 : t - since, state.wear), P = tpose ? {} : S ? S.rot : (state.pose === 'apose' ? POSE.apose : state.wear === 'inner' && POSE.idle_inner || POSE.idle) || {}, s = Math.sin, br = s(t * 1.55), sw = s(t * .62), live = tpose || c || state.pose === 'apose' ? 0 : RM.matches ? 0 : 1; if (c && k < 1) k = tr >= 1 ? 1 : 1 - Math.exp(-dt * (6 + 60 * tr ** 3));
  props(c); { const u = floor.material.uniforms.uBelt.value, v = c && !RM.matches && c.belt || 0; u.y = (u.y + v * dt) % 1; u.x = THREE.MathUtils.damp(u.x, v ? 1 : 0, 6, dt); if (u.x < .01) u.x = 0; }
  for (const n in bones) {
    if (SWING.test(n)) continue; q1.copy(I); if (P[n]) P[n].isQuaternion ? q1.copy(P[n]) : q1.set(...P[n]); const L = n.endsWith('_L') ? 1 : -1;
    if (live) {
      if (n === 'Spine') q1.premultiply(eul(.008 * br, .018 * sw, .008 * sw)); else if (n === 'Chest') q1.premultiply(eul(-.012 * br, .016 * sw, -.010 * sw));
      else if (n === 'Neck') q1.premultiply(eul(look.y * .35 + .006 * br, look.x * .35 - .02 * sw, 0)); else if (n === 'Head') q1.premultiply(eul(look.y * .5 + .008 * s(t * .9), look.x * .55 - .015 * sw, .018 * s(t * .47)));
      else if (/^UpperArm/.test(n)) q1.premultiply(eul(0, 0, L * (.012 * br + .01 * sw))); else if (/^LowerArm/.test(n)) q1.premultiply(eul(-.02 + .012 * s(t * .8 + L), 0, 0)); else if (/^UpperLeg/.test(n)) q1.premultiply(eul(0, 0, -.0051 * sw)); else if (/^Foot/.test(n)) q1.premultiply(eul(0, 0, .0051 * sw));          // the weight shifts a little from side to side, the feet stay where they are
    }
    (cur[n] ??= new THREE.Quaternion()).slerp(q1, k); bones[n].quaternion.copy(cur[n]);
  }
  if (!bones.Hips) return; hipAt.lerp(S ? S.hips : NOHIP, k); v3.copy(hipAt); if (live) v3.x += .004 * sw; bones.Hips.position.copy(rest.Hips).add(v3); bones.Hips.position.y -= drop();
  bones.Hips.updateWorldMatrix(true, true); const d = low(); if (d < 0) bones.Hips.position.y -= d;          // no foot dips into the floor, neither between two keys of a movement nor on the way from one pose to the next
}
let BARE = 0; const FEET = {}, drop = () => state.wear === 'inner' ? BARE : 0;          // BARE: thickness of the soles, by which she stands lower without shoes; FEET: for each outfit the mesh that holds shoes or feet and those of its vertices that can touch the floor first, whatever way a foot is turned
function soles(o) {
  const P = o.geometry.attributes.position, J = o.geometry.attributes.skinIndex, W = o.geometry.attributes.skinWeight, S = new Set();
  for (const n of ['Foot_L', 'Foot_R', 'Toes_L', 'Toes_R']) {
    const b = o.skeleton.bones.indexOf(bones[n]), own = []; for (let i = 0; i < P.count; i++) for (let c = 0; c < 4; c++) if (J.getComponent(i, c) === b && W.getComponent(i, c) > .4) own.push(i);
    for (let a = 0; a < 12; a++) for (const y of [-30, -10, -3, -1, -.3, .3, 1, 3]) { const x = Math.cos(a * Math.PI / 6), z = Math.sin(a * Math.PI / 6); let at = -9, best = -1; for (const i of own) { const d = P.getX(i) * x + P.getY(i) * y + P.getZ(i) * z; if (d > at) { at = d; best = i; } } if (best >= 0) S.add(best); }
  }
  return { o, at: [...S] };
}
function low() { const f = FEET[state.wear] || FEET.inner; let d = 9; for (const i of f.at) d = Math.min(d, f.o.applyBoneTransform(i, v2.fromBufferAttribute(f.o.geometry.attributes.position, i)).y); return d; }          // how far the lowest point of the shoes or bare feet is off the floor
const hipM = new THREE.Matrix4(), hipW = new THREE.Matrix4(), HANG = new Map(), JOINTS = [], HAIR = {}, EAR = {}, LOCKS = new Map(); let hipOk = false;          // JOINTS: all that swings, whatever carries another joint before it; HAIR: the joints of each hairstyle; LOCKS: their settings and colliders, and the same without weight; EAR: tone of the ears under each hairstyle
function joints(own = {}) {          // own: which bones belong to which hairstyle; a model that holds only one says nothing
  const of = {}; for (const k in own) { EAR[k] = own[k].ear || [1, 1, 1]; for (const b of own[k].bones) of[b] = k; } for (const j of vrm.springBoneManager?.joints || []) { JOINTS.push(j); if (/^(Hair|Bangs)/.test(j.bone.name)) { (HAIR[of[j.bone.name] || 'A'] ??= []).push(j); LOCKS.set(j, [j.settings, j.colliderGroups, { ...j.settings, stiffness: 0, gravityPower: 0 }]); } }
  if (HAIRS && !HAIR.P) $('#hair').parentElement.style.display = 'none';
}
function hang() {          // where every lock and pleat hangs in the modelled shape, a little further out: pleats seen from the bone that carries them, hair from the head at its root to the chest at its tips.  Called in the T pose
  for (const j of JOINTS) {
    const n = j.bone.name; if (/^Bangs_/.test(n)) continue; const p = j.bone.localToWorld(j._initialLocalChildPosition.clone()), skirt = /^Skirt/.test(n), out = skirt ? v3.set(p.x, 0, p.z - restW.Hips.z).normalize() : v3.set(0, 0, /Side/.test(n) ? 1 : -1); let h = j.bone, r = h; while (/^(Skirt_|Hair|Bangs)/.test(h.name)) { r = h; h = h.parent; }
    const t = skirt ? n.at(-1) / 3 : /^Hair(Side|Back)/.test(n) ? (n.at(-1) - 1) / 3 : /^(HairTemple|Bangs)/.test(n) ? 0 : THREE.MathUtils.clamp((r.matrixWorld.elements[13] - p.y) / .35, 0, 1);          // the ponytail with its ribbon: the farther below the tie, the more it goes with the chest; its fringe and the locks at the temples stay with the head
    p.addScaledVector(out, (skirt ? .08 : .05) * t); HANG.set(j, skirt ? [[h, h.worldToLocal(p.clone()), 1]] : [[h, h.worldToLocal(p.clone()), 1 - t], [bones.UpperChest, bones.UpperChest.worldToLocal(p.clone()), t]]);
  }
}
const aim = new THREE.Vector3(), v4 = new THREE.Vector3(), LIE = new Map(); let lie = null, into = 0;          // LIE: poses worked out so far; into: seconds into the movement (0 when a pose begins, more when only the outfit changes)
function finished(t) {          // brings the bones into the pose as it is after the change, t seconds into a movement
  const c = clip(), S = c && sample(c, RM.matches && c.loop ? 0 : t, state.wear), P = (state.pose === 'tpose' ? null : S ? S.rot : state.pose === 'apose' ? POSE.apose : state.wear === 'inner' && POSE.idle_inner || POSE.idle) || {}, H = bones.Hips;
  for (const n in bones) if (!SWING.test(n)) { const q = bones[n].quaternion; if (!P[n]) q.identity(); else if (P[n].isQuaternion) q.copy(P[n]); else q.set(...P[n]); }
  H.position.copy(rest.Hips).add(S ? S.hips : NOHIP); H.position.y -= drop(); H.updateWorldMatrix(true, true); const d = low(); if (d < 0) H.position.y -= d;
}
function weightless(on) { for (const j of HAIR[state.hair] || []) { const [s, g, s0] = LOCKS.get(j); j.settings = on ? s0 : s; j.colliderGroups = on ? [] : g; } }
function resting() {          // where hair and skirt will lie in the pose that begins now: a place already known, or a new one to work out
  const id = state.pose + ' ' + state.wear + ' ' + state.hair, mid = clip()?.loop && into > 0, o = !mid && LIE.get(id) || { t: into + .46, i: 0, at: new Map(), on: null, done: false }; if (!mid) LIE.set(id, o); return o;
}
function calm(J, i, tick) {          // step i on the way to rest: held in the modelled shape at first, then let go.  Returns how far anything moved
  const back = i < 8 ? 1 : .18 * (1 - THREE.MathUtils.smoothstep(i, 7, 18)); let d = 0; if (back > 0) for (const j of J) { const g = HANG.get(j); if (!g) continue; aim.set(0, 0, 0); for (const [b, p, w] of g) aim.addScaledVector(v4.copy(p).applyMatrix4(b.matrixWorld), w); j._currentTail.lerp(aim, back); j._prevTail.lerp(aim, back); }
  tick(); for (const j of J) d = Math.max(d, j._currentTail.distanceTo(j._prevTail)); return d;
}
function workOut(o, n) {          // n steps towards that place, unseen, between two pictures (all at once would hold up a phone).  Hair and skirt start from the modelled shape, are let go and swing out until they rest, so it does not depend on the pose before and no pleat stays caught between the legs, no lock behind a shoulder
  const m = vrm.springBoneManager, H = bones.Hips, J = JOINTS.filter(j => m.joints.has(j)), get = () => J.map(j => [j._currentTail.clone(), j._prevTail.clone(), j.bone.quaternion.clone()]), set = s => { J.forEach((j, i) => { j._currentTail.copy(s[i][0]); j._prevTail.copy(s[i][1]); j.bone.quaternion.copy(s[i][2]); j.bone.updateMatrix(); }); vrm.nodeConstraintManager?.update(); scene.updateMatrixWorld(); }, keep = Object.values(bones).map(b => [b, b.quaternion.clone()]), at = H.position.clone(), seen = get();
  weightless(false); finished(o.t); set(o.on || seen);
  while (n-- > 0 && !o.done) { const i = o.i++, d = calm(J, i, () => m.update(1 / 60)); o.done = i > 38 && d < 2e-4 || i > 238; }
  hipW.copy(H.matrixWorld).invert(); for (const j of J) o.at.set(j, j._currentTail.clone().applyMatrix4(hipW)); o.on = o.done ? null : get(); for (const [b, q] of keep) b.quaternion.copy(q); H.position.copy(at); set(seen);
}
function show(k) { weightless(false); state.hair = k; for (const [h, o] of haired) o.visible = h === k; if (EAR[k]) for (const o of faceMeshes) o.material.uniforms.uEar?.value.set(...EAR[k]); const m = vrm.springBoneManager; for (const h in HAIR) for (const j of HAIR[h]) h === k ? m.addJoint(j) : m.deleteJoint(j); }          // the hairstyle that is not worn is neither drawn nor worked out
function hair(k) {          // the other hairstyle.  It is there at once and at rest, as if she had worn it all the time: worked out in one go in the pose of this moment, and in the middle of a change also where it will lie afterwards
  if (!HAIR[k] || k === state.hair) return; show(k); const J = HAIR[k]; vrm.nodeConstraintManager?.update(); scene.updateMatrixWorld(); vrm.springBoneManager.update(0); for (const j of J) j.reset();
  for (let i = 0, d = 1; i < 240 && (i < 40 || d > 5e-5); i++) d = calm(J, i, () => { for (const j of J) { j.bone.updateWorldMatrix(false, false); for (const c of j.bone.children) c.updateWorldMatrix(false, false); j.update(1 / 60); } });
  for (const j of J) j._prevTail.copy(j._currentTail); if (lie && held < .7) { lie = { t: lie.t, i: 0, at: new Map(), on: null, done: false }; while (!lie.done) workOut(lie, 60); }
}
function swing(dt) {          // hair and skirt.  While one pose or outfit changes into another they are carried along with the hips, so nothing flies up, and glide to where they will lie at rest in the new pose (hair also through an arm, so that no lock gets stuck on the wrong side and has to jump); afterwards they swing freely
  const m = vrm.springBoneManager, H = bones.Hips; vrm.nodeConstraintManager?.update(); scene.updateMatrixWorld(); if (!m) return; if (held === 0 && hipOk) lie = resting(); if (lie && !lie.done && held < .42) workOut(lie, Math.ceil(dt * 280)); const k = hipOk && lie && state.pose !== 'air' ? 1 - THREE.MathUtils.smoothstep(held, .52, .7) : 0; weightless(k === 1 && held > .2 && held < .42);
  if (k > 0) { hipW.copy(H.matrixWorld).multiply(hipM); const back = k < 1 ? 0 : THREE.MathUtils.smoothstep(held, .15, .42); for (const j of m.joints) { aim.copy(lie.at.get(j)).applyMatrix4(H.matrixWorld); for (const v of [j._currentTail, j._prevTail]) v.lerp(v3.copy(v).applyMatrix4(hipW), k).lerp(aim, back); } } hipM.copy(H.matrixWorld).invert(); hipOk = true; springs(m, dt);
}
const BASE = new Map(), wind = new THREE.Vector3();
function springs(m, dt) {          // three-vrm brakes hair and skirt once per frame, whatever the frame took: at 165 Hz they would hang stiff.  Same brake and same pull per second as at 60 Hz
  if (dt > 0) for (const j of m.joints) { const s = j.settings; if (BASE.has(s)) continue; const d = s.dragForce, d2 = 1 - (1 - d) ** (dt * 60), k = d > 0 ? d2 / d : dt * 60; BASE.set(s, [d, s.stiffness, s.gravityPower, s.gravityDir]); if (wind.lengthSq() > 1e-6 && j.bone.name.startsWith('Hair')) { const g = s.gravityDir.clone().multiplyScalar(s.gravityPower).add(wind); s.gravityPower = g.length(); s.gravityDir = g.normalize(); } s.dragForce = d2; s.stiffness *= k; s.gravityPower *= k; }
  m.update(dt); for (const [s, [d, f, g, n]] of BASE) { s.dragForce = d; s.stiffness = f; s.gravityPower = g; s.gravityDir = n; } BASE.clear();
}
function faces(dt) {
  if (state.blink && !RM.matches) { blinkT -= dt; if (blinkT < 0) { blinkV = 1; blinkT = 2.4 + Math.random() * 3.2; } } blinkV = Math.max(0, blinkV - dt * 6.2); const b = Math.min(1, Math.sin(Math.min(1, blinkV) * Math.PI) * 1.15), D = faceMeshes[0].morphTargetDictionary, W = faceMeshes[0].morphTargetInfluences;
  let closed = 0; for (const n of names) { const t = state.target[n] || 0; state.expr[n] = THREE.MathUtils.damp(state.expr[n] || 0, t, 14, dt); closed = Math.max(closed, state.expr[n] * (SHUT[n] || 0)); }
  for (const n of names) W[D[n]] = state.expr[n] + (n === 'blink' && state.blink && !Q.has('shot') ? b * (1 - closed) : 0); for (const m of faceMeshes.slice(1)) for (let i = 0; i < W.length; i++) m.morphTargetInfluences[i] = W[i]; for (const m of [...outlines, state.through]) if (m && m.morphTargetInfluences && m.morphTargetInfluences.length === W.length) for (let i = 0; i < W.length; i++) m.morphTargetInfluences[i] = W[i];
}
function eyesLook() { for (const [n, L] of [['Eye_L', 1], ['Eye_R', -1]]) if (bones[n]) bones[n].quaternion.copy(eul(look.y * .13, look.x * (look.x * L > 0 ? .15 : .10), 0)); }
// ---------------------------------------------------------------- light that follows the camera a little, as in character screens
const v1 = new THREE.Vector3(), CLR = new THREE.Color(), EYES = new THREE.Vector3(0, .092, .075);
function lighting() {
  const az = Math.atan2(camera.position.x - ctl.target.x, camera.position.z - ctl.target.z), a = (state.follow ? az * .72 : 0) - .52, el = .74; G.uL.value.set(Math.sin(a) * Math.cos(el), Math.sin(el), Math.cos(a) * Math.cos(el));
  v1.set(0, .80, 0); sun.position.copy(v1).addScaledVector(G.uL.value, 3); sun.lookAt(v1); sun.updateMatrixWorld(); sun.matrixWorldInverse.copy(sun.matrixWorld).invert(); G.uShM.value.multiplyMatrices(sun.projectionMatrix, sun.matrixWorldInverse);
}
function setMode(m) { state.mode = m; G.uMode.value = m ? 1 : 0; scene.traverse(o => { if (o.isSkinnedMesh && !outlines.includes(o) && o !== state.through && o.material.uniforms) o.material.wireframe = m === 2; }); }
function gaze() {
  if (!state.gaze || state.pose === 'tpose') { lookT.set(0, 0); return; }
  if (clip() && bones.Head) { const h = bones.Head; v1.copy(EYES).applyMatrix4(h.matrixWorld).sub(camera.position).negate().applyQuaternion(h.getWorldQuaternion(q1).invert()); const a = Math.atan2(v1.x, v1.z), e = Math.atan2(v1.y, Math.hypot(v1.x, v1.z)), k = 1 - THREE.MathUtils.smoothstep(Math.abs(a), .9, 1.6); lookT.set(THREE.MathUtils.clamp(a, -.95, .95) * k, -THREE.MathUtils.clamp(e, -.5, .5) * k); return; }          // here the head keeps the movement of the clip, only the eyes turn
  const x = camera.position.x, z = camera.position.z, a = Math.atan2(x, z), d = Math.hypot(x, z), e = Math.atan2(camera.position.y - 1.403 + drop(), d), k = 1 - THREE.MathUtils.smoothstep(Math.abs(a), 1.5, 2.2); lookT.set(THREE.MathUtils.clamp(a, -.95, .95) * k, -THREE.MathUtils.clamp(e, -.5, .5) * k); }
const VIEW = { full: [.785, 1.83, 0], bust: [1.24, .74, 0], face: [1.408, .335, 0], back: [.785, 1.83, Math.PI] }; let fly = null;
const box = new Map(); function extent(id) {          // room a pose takes over its whole length, from the joints: top, half width around the axis (metres), and how far the head is away from where it stands
  if (box.has(id)) return box.get(id); const c = CLIP[id]; let r = null;
  if (c && id !== 'idle') { r = { top: 0, wide: .3, head: new THREE.Vector3() }; const keep = new Map(), N = c.loop ? Math.min(24, c.keys.length) : 1, p0 = bones.Hips.position.clone(); for (const n in bones) keep.set(n, bones[n].quaternion.clone());
    for (let i = 0; i < N; i++) { const S = sample(c, c.dur * i / N, state.wear); for (const n in bones) if (!SWING.test(n)) bones[n].quaternion.copy(S.rot[n] || I); bones.Hips.position.copy(rest.Hips).add(S.hips); bones.Hips.updateWorldMatrix(true, true); for (const n in bones) { if (SWING.test(n)) continue; const e = bones[n].matrixWorld.elements, m = n === 'Head' ? .20 : .06; r.top = Math.max(r.top, e[13] + m); r.wide = Math.max(r.wide, Math.hypot(e[12], e[14]) + m); if (n === 'Head') r.head.add(v3.set(e[12], e[13], e[14]).sub(restW.Head).divideScalar(N)); } }
    for (const [n, q] of keep) bones[n].quaternion.copy(q); bones.Hips.position.copy(p0); bones.Hips.updateWorldMatrix(true, true); }
  box.set(id, r); return r;
}
function goto(n, now) {
  let [y, h, a0] = VIEW[n], wide = n === 'full' || n === 'back' ? .46 : n === 'bust' ? .31 : .16; const all = n === 'full' || n === 'back', at = (Q.get('at') || '').split(',').map(Number), T = new THREE.Vector3(), r = vrm && extent(state.pose);
  if (r && all) { if (r.top > 1.6) { h = Math.max(h, r.top * 1.13 + .06); y = Math.max(y, r.top / 2 + .01); } else if (r.top < 1.25) { h = r.top + .42; y = r.top / 2 + .03; } wide = Math.max(wide, r.wide + .04); } else if (r) T.copy(r.head);          // a sitting or kneeling figure is framed closer, raised arms get more room, face and bust follow the head
  if (at.length === 3) { y = at[1]; h = +Q.get('hh') || .4; T.set(at[0], 0, at[2]); } else y -= drop(); T.y += y; const f = Math.tan(camera.fov * Math.PI / 360), need = at.length === 3 ? h / 2 / f : Math.max(h / 2 / f, wide / f / camera.aspect), a = Q.has('az') ? +Q.get('az') * Math.PI / 180 : a0, el = (Q.has('el') ? +Q.get('el') : all ? 3 : 1.5) * Math.PI / 180, P = new THREE.Vector3(Math.sin(a) * Math.cos(el), Math.sin(el), Math.cos(a) * Math.cos(el)).multiplyScalar(need).add(T);
  if (now) { ctl.target.copy(T); camera.position.copy(P); fly = null; } else fly = { T, P, k: 0, T0: ctl.target.clone(), P0: camera.position.clone() };
}
function resize() { const w = canvas.clientWidth, h = canvas.clientHeight, d = Math.min(devicePixelRatio || 1, Q.has('shot') ? 4 : 2); if (canvas.width !== Math.floor(w * d) || canvas.height !== Math.floor(h * d)) { renderer.setPixelRatio(d); renderer.setSize(w, h, false); camera.aspect = w / h; camera.updateProjectionMatrix(); } G.uPx.value = 2 * Math.tan(camera.fov * Math.PI / 360) / (h * d) * Math.max(1, d * .8); }
let last = 0, T = 0;
function render() {
  document.body.classList.toggle('near', camera.position.distanceTo(ctl.target) * Math.tan(camera.fov * Math.PI / 360) * 2 * camera.aspect < .5);      // close-up: the title makes room for the face
  lighting(); const vis = outlines.map(m => m.visible); scene.overrideMaterial = depthMat; outlines.forEach(m => m.visible = false); floor.visible = false; const ey = faceMeshes[1]; if (ey) ey.visible = false; if (state.through) state.through.visible = false;
  renderer.setRenderTarget(smap); renderer.clear(); renderer.render(scene, sun); renderer.setRenderTarget(null); scene.overrideMaterial = null; outlines.forEach((m, i) => m.visible = vis[i] && state.outline && state.mode !== 2); if (ey) ey.visible = true; if (state.through) state.through.visible = state.mode === 0;
  renderer.setClearColor(CLR.setRGB(0, 0, 0), 0); renderer.clear(); renderer.render(scene, camera); outlines.forEach((m, i) => m.visible = vis[i]);
}
function step(dt) { T += dt; if (state.gaze) gaze(); look.lerp(lookT, 1 - Math.exp(-dt * 4)); applyPose(T, 1 - Math.exp(-dt * 7), dt); api.over?.(dt); eyesLook(); faces(dt); swing(dt); if (state.turn) { const a = dt * .45, o = camera.position.clone().sub(ctl.target).applyAxisAngle(v2.set(0, 1, 0), a); camera.position.copy(ctl.target).add(o); } if (fly) { fly.k = Math.min(1, fly.k + dt * 1.8); const k = 1 - (1 - fly.k) ** 3; ctl.target.lerpVectors(fly.T0, fly.T, k); camera.position.lerpVectors(fly.P0, fly.P, k); if (fly.k >= 1) fly = null; } }
function loop(ms) { if (ms - last < 1000 / (api.fps || 60) - 3) { requestAnimationFrame(loop); return; } if (document.hidden) { last = ms; requestAnimationFrame(loop); return; } const dt = Math.min(.05, (ms - last) / 1000 || .016); last = ms; resize(); api.before?.(dt); step(dt); render(); api.after?.(); requestAnimationFrame(loop); }
const UI = [
  ['시점', 'view', [['full', '전신'], ['bust', '상반신'], ['face', '얼굴'], ['back', '뒷모습']]],
  ...(BOTH ? [['옷', 'wear', [['uniform', '교복'], ['inner', '나시·속바지']]]] : []),
  ...(HAIRS ? [['머리', 'hair', [['A', '긴 생머리'], ['P', '포니테일'], ['T', '양갈래'], ['R', '땋은 양갈래'], ['B', '단발'], ['N', '낮은 똥머리']]]] : []),
  ['표정', 'expr', [['', '기본'], ['smile', '미소'], ['happy', '기쁨'], ['laugh', '활짝'], ['shy', '부끄러움'], ['smug', '우쭐'], ['pout', '삐짐'], ['deadpan', '시큰둥'], ['angry', '화남'], ['sad', '슬픔'], ['troubled', '당황'], ['surprised', '놀람'], ['relaxed', '나른함'], ['winkLeft', '윙크']]],
  ['입', 'mouth', [['aa', '아'], ['ih', '이'], ['ou', '우'], ['ee', '에'], ['oh', '오']]],
  ['자세', 'pose', [['idle', '서 있기'], ['tpose', 'T 포즈'], ...STILLS]],
  ['춤·동작', 'move', MOVES],
  ['보기', 'mode', [[0, '완성'], [1, '조형만'], [2, '와이어']]],
  ['설정', 'sw', [['turn', '자동 회전'], ['gaze', '나를 보기'], ['outline', '외곽선']]]
];
const pick = { view: v => goto(v), wear: v => { wear(v); facts(); if (now.view) goto(now.view); }, hair: v => { hair(v); facts(); }, expr: v => { state.target = v ? { [v]: 1 } : {}; now.mouth = null; }, mouth: v => { state.target = { [v]: 1 }; now.expr = null; }, pose: v => pose(v), move: v => pose(v), mode: v => setMode(+v), sw: v => { state[v] = !state[v]; } }, now = { view: Q.get('view') || 'full', wear: state.wear, hair: state.hair, expr: '', mouth: null, pose: 'idle', move: null, mode: 0 };
function pose(v) { const old = state.pose; state.pose = v; const m = MOVES.some(q => q[0] === v); now.pose = m ? null : v; now.move = m ? v : null; if (old !== v && now.view) goto(now.view); }
function panel() {
  $('#panel').innerHTML = UI.map(([t, k, L]) => `<section><h2>${t}</h2><div class="row" id="${k}" role="group" aria-label="${t}">${L.map(([v, n]) => `<button type="button" id="b-${k}-${v || 'none'}" data-v="${v}">${n}</button>`).join('')}</div></section>`).join('');
  const mark = panel.mark = () => { for (const [, k, L] of UI) for (const [v] of L) $(`#b-${k}-${v || 'none'}`).setAttribute('aria-pressed', k === 'sw' ? !!state[v] : String(now[k]) === String(v)); };
  $('#panel').addEventListener('click', e => { const b = e.target.closest('button'); if (!b || !vrm) return; const k = b.parentElement.id, v = b.dataset.v; pick[k](v); if (!['sw', 'pose', 'move'].includes(k)) now[k] = v; mark(); }); ctl.addEventListener('start', () => { fly = null; now.view = null; mark(); }); mark();
  canvas.addEventListener('keydown', e => { const d = { ArrowLeft: -.12, ArrowRight: .12 }[e.key]; if (d) { camera.position.sub(ctl.target).applyAxisAngle(v2.set(0, 1, 0), d).add(ctl.target); e.preventDefault(); } const z = { '+': .92, '=': .92, '-': 1.08 }[e.key]; if (z) camera.position.sub(ctl.target).multiplyScalar(z).add(ctl.target); });
}
panel();
$('#fold').addEventListener('click', () => { const w = document.body.classList.toggle('wide'), b = $('#fold'); b.textContent = w ? '조작판 열기' : '조작판 닫기'; b.setAttribute('aria-expanded', !w); resize(); if (now.view) goto(now.view, true); });
export const api = { renderer, wind, dress, FEET, state, goto, step, render, resize, G, THREE, get bones() { return bones; }, get vrm() { return vrm; }, KIND, mats, scene, camera, ctl, outlines, setMode, wear, hair, pose, now, extent, get clips() { return CLIP; }, low, get bare() { return BARE; }, setLook: (x, y) => { lookT.set(x, y); } }; window.api = api;
resize(); goto(Q.get('view') || 'full', true);
load(Q.get('model') || 'model.json').then(async () => {
  document.body.classList.add('ready'); facts(); if (Q.has('pose')) { pose(Q.get('pose')); panel.mark(); goto(now.view, true); } if (Q.get('ol') === '0') state.outline = false; if (Q.has('expr')) state.target[Q.get('expr')] = 1; if (Q.has('mode')) { setMode(+Q.get('mode')); }
  if (Q.has('shot')) { applyPose(0, 1); for (let i = 0; i < +(Q.get('n') || 40); i++) step(1 / 60); resize(); ctl.update(); render(); window.__ready = true; } else { requestAnimationFrame(loop); }
}).catch(e => { $('#load').className = 'bad'; $('#bar').hidden = true; say('모델을 불러오지 못했어요. 새로고침해 보세요. (' + e.message + ')'); console.error(e); window.__err = String(e.stack || e); });
