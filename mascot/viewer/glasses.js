// 안경. 머리 뼈에 붙는다. 좌표는 T 포즈의 얼굴 (m)
import { api } from './app.js';
import { part, toon } from './acts.js';
const { THREE } = api, HEAD = [0, 1.312, -.031], EYE = [.0405, 1.3985, .0745], YAW = .27;
const LENS = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide, uniforms: { uC: { value: new THREE.Vector4(1, 1, 1, .07) } }, vertexShader: 'varying vec2 vQ; void main() { vQ = position.xy; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }',
  fragmentShader: 'varying vec2 vQ; uniform vec4 uC; void main() { float d = (vQ.x + vQ.y) / .027, s = smoothstep(.02, .08, d) * (1. - smoothstep(.36, .42, d)) + .7 * smoothstep(.52, .56, d) * (1. - smoothstep(.66, .70, d)); vec4 c = mix(uC, vec4(1., 1., 1., max(uC.a, .30)), s * .6); gl_FragColor = c; }' });
const rounded = (w, h, r) => { const s = new THREE.Shape(); s.moveTo(-w + r, h); s.lineTo(w - r, h); s.quadraticCurveTo(w, h, w, h - r); s.lineTo(w * .93, -h + r); s.quadraticCurveTo(w * .90, -h, w * .90 - r, -h); s.lineTo(-w * .90 + r, -h); s.quadraticCurveTo(-w * .90, -h, -w * .93, -h + r); s.lineTo(-w, h - r); s.quadraticCurveTo(-w, h, -w + r, h); return s; };
const STYLE = { round: [() => new THREE.Shape().absellipse(0, 0, .0262, .0252, 0, Math.PI * 2), .0017], square: [() => rounded(.0275, .0195, .008), .0029], half: [() => rounded(.0275, .0185, .010), .0024], sun: [() => rounded(.0290, .0205, .010), .0026] };
const box = new THREE.Group(); let ready = false, now = '';
export function glasses(style, hex) {
  if (!ready) { api.bones.Head.add(box); ready = true; } const id = style + hex; if (id === now) return; now = id; for (const m of [...box.children]) m.geometry?.dispose(); box.clear(); if (style === 'none') return;
  const [make, r] = STYLE[style], mat = toon(hex), at = (x, y, z) => new THREE.Vector3(x - HEAD[0], y - HEAD[1], z - HEAD[2]), tube = (P, k = r, g = box, closed = false) => part(g, new THREE.TubeGeometry(new THREE.CatmullRomCurve3(P, closed, 'centripetal'), P.length > 20 ? 72 : 20, k, 8, closed), mat, [0, 0, 0], false), lens = LENS.clone(); if (style === 'sun') lens.uniforms.uC.value.set(.10, .09, .14, .80);
  const ends = {}; for (const s of [1, -1]) {
    const g = new THREE.Group(), shape = make(); g.position.copy(at(EYE[0] * s, EYE[1], EYE[2])); g.rotation.y = YAW * s; box.add(g); let P = shape.getSpacedPoints(48).slice(0, -1).map(p => new THREE.Vector3(p.x, p.y, 0)); const w = Math.max(...P.map(p => p.x));
    if (style === 'half') { const i = P.findIndex((p, i) => p.y > -.001 && P.at(i - 1).y <= -.001); P = [...P.slice(i), ...P.slice(0, i)].filter(p => p.y > -.001); tube(P, r, g); } else tube(P, r, g, true);
    const l = new THREE.Mesh(new THREE.ShapeGeometry(shape, 24), lens); l.renderOrder = 7; l.frustumCulled = false; g.add(l); api.outlines.includes(l) || api.outlines.push(l);
    g.updateMatrix(); ends[s] = [new THREE.Vector3(-w * s, .005, 0).applyMatrix4(g.matrix), new THREE.Vector3(w * s, .007, 0).applyMatrix4(g.matrix)];
  }
  const [a, b] = [ends[1][0], ends[-1][0]]; tube([a, at(0, EYE[1] + .0085, a.z + HEAD[2] + .003), b]); for (const s of [1, -1]) { const o = ends[s][1]; tube([o, at(.0755 * s, EYE[1] + .007, .045), at(.0790 * s, EYE[1] + .006, .005), at(.0800 * s, EYE[1] - .002, -.030), at(.0790 * s, EYE[1] - .022, -.044)], r * .85); }
  for (let i = api.outlines.length - 1; i >= 0; i--) if (api.outlines[i].material?.uniforms?.uC && !box.getObjectById(api.outlines[i].id)) api.outlines.splice(i, 1);
}
