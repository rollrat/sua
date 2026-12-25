// 앉아서 하는 일: 책 읽기, 노트북, 필기.  이름 끝이 S면 창턱에, K면 바닥에 앉은 자세
import { api } from './app.js';
import { part, toon, props, DO, POSES, KIND, arm, handRot, fingers, turn } from './acts.js';
const { THREE } = api, V = (x, y, z) => new THREE.Vector3(x, y, z), clamp = THREE.MathUtils.clamp, box = (x, y, z) => new THREE.BoxGeometry(x, y, z), S = Math.sin;
const TOP = .268;                                          // 앉은뱅이책상 윗면 높이
function table() {
  const g = new THREE.Group(), wood = toon('#d9a873'), leg = toon('#a87445'); part(g, box(.66, .020, .32), wood, [0, TOP - .010, .17]);
  for (const x of [-.29, .29]) for (const [z, y] of [[.045, 0], [.295, .020]]) part(g, new THREE.CylinderGeometry(.013, .010, TOP - .020 - y, 12), leg, [x, (TOP - .020 + y) / 2, z]); return g;
}
function mug(g, x, z) { part(g, new THREE.CylinderGeometry(.024, .021, .050, 24), toon('#f4f1ee'), [x, TOP + .025, z]); part(g, new THREE.TorusGeometry(.014, .0038, 8, 20), toon('#f4f1ee'), [x + .030, TOP + .026, z]); part(g, new THREE.CircleGeometry(.0205, 24).rotateX(-Math.PI / 2), toon('#6b4630'), [x, TOP + .0505, z], false); }
let page, laptopTable, screen, pencil; const PEN = new THREE.Matrix4();
function book() {                                          // 원점은 책등 가운데.  펼친 면이 +Y, 글 읽는 쪽이 -Z
  const g = new THREE.Group(), cover = toon('#3f6b8f'), paper = toon('#fbf6ea'), ink = toon('#b9b3a8');
  for (const s of [1, -1]) { const h = new THREE.Group(); h.rotation.z = s * .20; g.add(h); part(h, box(.112, .005, .160), cover, [s * .057, 0, 0]); part(h, box(.105, .011, .150), paper, [s * .053, .0075, 0]); for (let i = 0; i < 8; i++) part(h, box(i % 4 === 3 ? .045 : .078, .0006, .0026), ink, [s * .053 - (i % 4 === 3 ? .016 : 0), .0134, .052 - i * .0145], false); }
  part(g, box(.010, .006, .160), cover, [0, -.001, 0]); page = new THREE.Group(); g.add(page); part(page, box(.103, .0008, .148), paper, [.052, .0145, 0]); return g;
}
export function makeDesk() {
  const st = props.study = new THREE.Group(); st.add(table()); mug(st, -.25, .25); const paper = toon('#fbf6ea'), ink = toon('#8f94a8');
  part(st, box(.250, .008, .165), paper, [-.005, TOP + .004, .135]); part(st, box(.002, .0085, .165), ink, [-.005, TOP + .0045, .135], false); for (let i = 0; i < 7; i++) for (const s of [1, -1]) part(st, box(s > 0 ? .095 : i < 4 ? .092 : .03, .0006, .0022), ink, [s > 0 ? .058 : i < 4 ? -.068 : -.037, TOP + .0085, .078 + i * .018], false);
  [['#9e2030', .150, .024, .1], ['#2f6a50', .140, .020, -.12], ['#d8b04a', .128, .018, .2]].reduce((y, [c, w, h, r]) => { const m = part(st, box(w, h, w * .74), toon(c), [.225, y + h / 2, .235]); m.rotation.y = r; st.children.at(-1).rotation.y = r; const p = part(st, box(w * .97, h * .7, w * .76), paper, [.225, y + h / 2, .237], false); p.rotation.y = r; return y + h; }, TOP);
  pencil = new THREE.Group(); pencil.matrixAutoUpdate = false; st.add(pencil); part(pencil, new THREE.CylinderGeometry(.0036, .0036, .115, 8), toon('#f0b429'), [0, .070, 0]); part(pencil, new THREE.CylinderGeometry(.0036, .0004, .014, 8), toon('#3a3340'), [0, .0065, 0]); part(pencil, new THREE.CylinderGeometry(.0040, .0040, .010, 8), toon('#e58ea4'), [0, .132, 0]);
  const lp = props.laptop = new THREE.Group(); laptopTable = new THREE.Group(); laptopTable.add(table()); mug(laptopTable, -.26, .24); lp.add(laptopTable); const l = lp.userData.pc = new THREE.Group(); lp.add(l); const alu = toon('#c9ccd6'), dark = toon('#34323c');
  part(l, box(.290, .010, .195), alu, [0, .005, 0]); part(l, box(.250, .001, .085), dark, [0, .0106, -.012], false); part(l, box(.085, .001, .045), toon('#b4b8c4'), [0, .0106, -.070], false); const lid = new THREE.Group(); lid.position.set(0, .010, .094); lid.rotation.x = .30; l.add(lid);
  part(lid, box(.290, .190, .007), alu, [0, .095, .003]); screen = part(lid, box(.272, .172, .001), toon('#cfe6ff'), [0, .097, -.0012], false); for (let i = 0; i < 6; i++) part(lid, box([.12, .16, .09, .14, .06, .11][i], .006, .0006), toon(['#7f9bd8', '#e58ea4', '#6fb08c'][i % 3]), [.115 - [.12, .16, .09, .14, .06, .11][i] / 2, .160 - i * .021, -.0020], false);
  { const heart = new THREE.Shape(); heart.moveTo(0, -.014); heart.bezierCurveTo(-.026, .004, -.012, .022, 0, .009); heart.bezierCurveTo(.012, .022, .026, .004, 0, -.014); part(lid, new THREE.ShapeGeometry(heart), toon('#e58ea4'), [0, .098, .0070], false); }
  props.book = book(); for (const k of ['study', 'laptop', 'book']) api.scene.add(props[k]);
}
for (const [id, kind, base] of [['readS', 'book', 'sit'], ['readK', 'book', 'kneel'], ['laptopS', 'laptop', 'sit'], ['laptopK', 'laptop', 'kneel'], ['studyK', 'study', 'kneel']]) { KIND[id] = kind; POSES.push([id, base]); }
const glance = (t, every) => { const c = t % every; return clamp((c - every + 2.6) / .5, 0, 1) * (1 - clamp((c - every + .5) / .5, 0, 1)); };          // 가끔 고개를 든다
const lean = (k, w) => { turn('Spine', .06 * k, 0, 0, w); turn('Chest', .06 * k, 0, 0, w); api.bones.Hips.updateWorldMatrix(true, true); };
DO.book = (t, w) => {
  const up = glance(t, 17); turn('Neck', .17 * (1 - up), 0, 0, w); turn('Head', .26 * (1 - up) + .012 * S(t * .8), .05 * S(t * .55) * (1 - up), .03 * S(t * .37), w);
  const g = props.book, m = api.bones.UpperChest.matrixWorld, c = V(0, -.105, .250).applyMatrix4(m), y = V(0, .66, -.75).transformDirection(m), x = V(1, 0, 0).transformDirection(m), z = V().crossVectors(x, y); g.position.copy(c); g.quaternion.setFromRotationMatrix(new THREE.Matrix4().makeBasis(x, y, z)); g.updateWorldMatrix(true, true);
  const f = clamp((t % 8 - 7) / .9, 0, 1), k = f * f * (3 - 2 * f); page.visible = k > 0 && k < 1; page.rotation.z = -.0 + .2 + k * (Math.PI - .4); const M = g.matrixWorld, at = v => v.applyMatrix4(M), dir = v => v.transformDirection(M);
  for (const L of [true, false]) { const s = L ? 1 : -1; arm(L, at(V(s * .150, -.012, .052)), handRot(L, dir(V(-s * .80, -.10, -.55)), dir(V(-s * .10, 1, 0))), V(s * .8, -1, -.1), w); fingers(L, [[.15, .35, .2], [.15, .35, .2], [.18, .35, .2], [.2, .4, .2]], [.35, .25, .1], w, .06); }
};
DO.laptop = (t, w) => {
  const K = api.state.pose === 'laptopK', up = glance(t, 21), pc = props.laptop.userData.pc; laptopTable.visible = K; K ? pc.position.set(0, TOP, .165) : pc.position.set(0, .560, -.008); pc.rotation.x = K ? 0 : .05; lean(K ? 1 : .6, w); turn('Neck', .12 * (1 - up), 0, 0, w); turn('Head', .16 * (1 - up), .04 * S(t * .6) * (1 - up), .02 * S(t * .43), w);
  props.laptop.updateWorldMatrix(true, true); const M = pc.matrixWorld, busy = Math.max(0, S(t * .55) + .55) > .15 && up < .2, tap = (i, L) => busy ? .16 * Math.max(0, S(t * (11 + i * 1.7) + i * 2 + (L ? 0 : 1.3))) : 0;
  for (const L of [true, false]) { const s = L ? 1 : -1; arm(L, V(s * .068, .040, -.098).applyMatrix4(M), handRot(L, V(-s * .14, -.12, 1), V(0, -1, -.12)), V(s * 1, -.7, -.35), w); fingers(L, [0, 1, 2, 3].map(i => [.28 + tap(i, L), .45, .25]), [.25, .2, .1], w, .05); }
};
DO.study = (t, w) => {
  const up = glance(t, 19), line = t * .16 % 1, wob = up > .3 ? 0 : 1; lean(1.15, w); turn('Neck', .16 * (1 - up), 0, .03, w); turn('Head', .22 * (1 - up), -.06 * (1 - up), .05 + .02 * S(t * .4), w);
  const x = .012 + .078 * line, z = .100 + .018 * (Math.floor(t * .16) % 4);          // 오른손이 줄을 따라간다
  arm(false, V(-x - .040 + .0022 * S(t * 23) * wob, TOP + .052 + .0015 * S(t * 31) * wob + .02 * up, z - .062), handRot(false, V(.30, -.18, 1), V(.55, -.85, .05)), V(-1, -.75, -.2), w); fingers(false, [[.55, .85, .35], [.70, .95, .45], [.95, 1.1, .6], [1.05, 1.1, .6]], [.55, .45, .25], w);
  arm(true, V(.120, TOP + .030, .050), handRot(true, V(-.55, -.06, 1), V(0, -1, -.05)), V(1, -.6, -.3), w); fingers(true, [[.10, .25, .1], [.10, .25, .1], [.12, .28, .1], [.16, .3, .1]], [.2, .1, 0], w, .05);
  const H = api.bones.Hand_R; H.updateWorldMatrix(true, true); const I = api.bones.Index3_R.getWorldPosition(V()), p = V(-x, TOP + .0095, z + .014), d = V(-.34, .80, -.42).normalize(); I.add(V(.004, 0, .006)); p.copy(I).addScaledVector(d, -Math.max(.012, (I.y - TOP - .0095) / d.y)); if (up <= .3) p.y = TOP + .0095; PEN.makeRotationFromQuaternion(new THREE.Quaternion().setFromUnitVectors(V(0, 1, 0), d)).setPosition(up > .3 ? I.clone().addScaledVector(d, -.045) : p); pencil.matrix.copy(PEN); pencil.matrixWorldNeedsUpdate = true;
};
