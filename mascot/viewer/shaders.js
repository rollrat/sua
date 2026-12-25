// Hybrid toon shading.  Everything works in display (gamma) space so painted colours stay what they are.
export const VERT = /* glsl */`
#include <common>
#include <morphtarget_pars_vertex>
#include <skinning_pars_vertex>
attribute vec4 tangent;
centroid varying vec3 vP, vN, vT, vB; centroid varying vec2 vUv; varying vec2 vUw;          // vUv: where to read; vUw: how fast it changes (centroid derivatives pick a wrong mip level on thin triangles)
#ifdef OUTLINE
attribute float _outline; uniform float uWidth, uPx, uBack, uLineK; varying float vK;
#endif
void main() {
  vUv = uv; vUw = uv;
  #include <beginnormal_vertex>
  #include <morphnormal_vertex>
  #include <skinbase_vertex>
  #include <skinnormal_vertex>
  #include <begin_vertex>
  #include <morphtarget_vertex>
  #include <skinning_vertex>
  vec3 tg = tangent.xyz;
  #ifdef USE_SKINNING
    tg = (skinMatrix * vec4(tg, 0.)).xyz;
  #endif
  mat3 m3 = mat3(modelMatrix); vN = normalize(m3 * objectNormal); vT = normalize(m3 * tg); vB = cross(vN, vT) * tangent.w;
  vec4 wp = modelMatrix * vec4(transformed, 1.);
  #ifdef OUTLINE
    float d = length(cameraPosition - wp.xyz); float w = clamp(d * uPx * uLineK, .00012, uWidth) * _outline; vK = _outline; wp.xyz += vN * w + normalize(wp.xyz - cameraPosition) * (w * 1.6 + uBack);          // uBack keeps shallow folds (nose, lips) free of broken line bits
  #endif
  vP = wp.xyz; gl_Position = projectionMatrix * viewMatrix * wp;
}`;
export const DEPTH_FRAG = /* glsl */`centroid varying vec2 vUv; void main() { gl_FragColor = vec4(1.); }`;
export const OUT_FRAG = /* glsl */`
uniform sampler2D tB; uniform vec3 uLine; centroid varying vec3 vP; centroid varying vec2 vUv; varying vec2 vUw; varying float vK;
#ifdef CAP
uniform mat4 uHat; uniform float uHatOn;          // 모자 챙보다 위에 있는 머리카락은 그리지 않는다 (챙의 굴곡은 hat.js의 lathe와 같다)
bool capped(vec3 p) { if (uHatOn < .5) return false; vec3 h = (uHat * vec4(p, 1.)).xyz; float r = length(h.xz); return h.y > -.003 + .010 * (h.z * h.z - h.x * h.x) / max(r * r, 1e-6) * max(0., r - .10) / .08; }
#endif
void main() { if (vP.y < -.006) discard;
#ifdef CAP
  if (capped(vP)) discard;
#endif
 if (vK < .02) discard; vec3 c = textureGrad(tB, vUv, dFdx(vUw), dFdy(vUw)).rgb; float l = dot(c, vec3(.3, .59, .11)); c = mix(vec3(l), c, 1.35) * uLine; gl_FragColor = vec4(clamp(c, 0., 1.), 1.); }`;
export const FRAG = /* glsl */`
precision highp float; precision highp sampler2D;
uniform sampler2D tB, tN, tO, tSh; uniform mat4 uShM; uniform vec3 uL, uF, uShade, uLight; uniform float uTh, uW, uNs, uCast, uMode, uAlpha, uShOn, uSo, uFore, uGl; uniform vec3 uEar; uniform vec3 uBand; uniform vec3 uRing;
centroid varying vec3 vP, vN, vT, vB; centroid varying vec2 vUv; varying vec2 vUw;          // vUv: where to read; vUw: how fast it changes (centroid derivatives pick a wrong mip level on thin triangles)
const float SM = 2048.;
float shadow(vec3 p, vec3 n) {
  vec4 q = uShM * vec4(p + n * .0050 + uL * uSo, 1.); vec3 c = q.xyz * .5 + .5; if (c.x < .0 || c.x > 1. || c.y < 0. || c.y > 1.) return 1.;
  vec2 u = c.xy * SM - .5, f = fract(u); ivec2 b = ivec2(floor(u)); float s = 0., W = 0.;
  for (int y = -1; y <= 2; y++) for (int x = -1; x <= 2; x++) { float wx = x == -1 ? 1. - f.x : (x == 2 ? f.x : 1.), wy = y == -1 ? 1. - f.y : (y == 2 ? f.y : 1.); float z = texelFetch(tSh, clamp(b + ivec2(x, y), ivec2(0), ivec2(int(SM) - 1)), 0).r; s += wx * wy * step(c.z, z + .0004); W += wx * wy; }
  return s / W;
}
#if defined(SKIN) || defined(CLOTH)
float shadowWide(vec3 p, vec3 n, float uSo) {          // smooth 7 x 7 tent filter: clean outline for cast shadows
  vec4 q = uShM * vec4(p + n * .0050 + uL * uSo, 1.); vec3 c = q.xyz * .5 + .5; vec2 u = c.xy * SM - .5, f = fract(u); ivec2 b = ivec2(floor(u)); float s = 0., W = 0.;
  for (int y = -3; y <= 4; y++) for (int x = -3; x <= 4; x++) { vec2 d = max(vec2(0.), 1. - abs(vec2(float(x), float(y)) - f) / 3.5); float w = d.x * d.y; if (w <= 0.) continue; s += w * step(c.z, texelFetch(tSh, clamp(b + ivec2(x, y), ivec2(0), ivec2(int(SM) - 1)), 0).r + .0006); W += w; }
  return s / W;
}
#endif
float ggx(float nh, float r) { float a = r * r, d = nh * nh * (a * a - 1.) + 1.; return a * a / (3.1416 * d * d); }
vec3 studio(vec3 r) {                       // what polished leather sees: a dark room, one long overhead strip and two side windows
  float strip = smoothstep(.34, .26, abs(r.x + .10)) * smoothstep(.62, .68, r.y) * smoothstep(1.0, .93, r.y); float win = smoothstep(.10, .06, abs(abs(r.x) - .70)) * smoothstep(.02, .10, r.y) * smoothstep(.64, .56, r.y); float low = smoothstep(-.05, -.45, r.y) * .10;
  return vec3(.95, .97, 1.) * (strip * .85 + win * .42) + vec3(.10, .105, .13) * smoothstep(-.3, .9, r.y) * .5 + vec3(.5, .5, .56) * low;
}
#ifdef CAP
uniform mat4 uHat; uniform float uHatOn;          // 모자 챙보다 위에 있는 머리카락은 그리지 않는다 (챙의 굴곡은 hat.js의 lathe와 같다)
bool capped(vec3 p) { if (uHatOn < .5) return false; vec3 h = (uHat * vec4(p, 1.)).xyz; float r = length(h.xz); return h.y > -.003 + .010 * (h.z * h.z - h.x * h.x) / max(r * r, 1e-6) * max(0., r - .10) / .08; }
#endif
void main() { if (vP.y < -.006) discard;
#ifdef CAP
  if (capped(vP)) discard;
#endif
          // 바닥 아래로 내려간 옷자락은 그리지 않는다

  vec3 V = normalize(cameraPosition - vP), Ng = normalize(vN); bool back = !gl_FrontFacing;
  vec2 gX = dFdx(vUw), gY = dFdy(vUw); vec4 tex = textureGrad(tB, vUv, gX, gY); vec3 base = tex.rgb; vec3 orm = vec3(1., .6, 0.);
  #ifndef EYE
    orm = textureGrad(tO, vUv, gX, gY).rgb;
  #endif
  #ifdef FACE
    base *= mix(vec3(1.), uEar, step(.765, vUv.y) * step(.325, abs(vUv.x - .5)));          // ears: under the long hair they lie in its shade
  #endif
  #ifdef DOUBLE
    if (back) Ng = -Ng;
  #endif
  vec3 N = Ng;
  #ifdef NMAP
    vec3 t = textureGrad(tN, vUv, gX, gY).xyz * 2. - 1.; vec2 tx = vec2(textureSize(tN, 0)); float px = max(length(gX * tx), length(gY * tx)); t.xy *= uNs * mix(1., .30, smoothstep(.8, 2.6, px));          // fine relief fades before it turns into a dot pattern N = normalize(normalize(vT) * t.x + normalize(vB) * t.y + Ng * max(t.z, .05));
  #endif
  float ao = orm.r, rough = orm.g, nl = dot(N, uL), nv = clamp(dot(N, V), 0., 1.), shd = 1.; vec3 H = normalize(uL + V); float nh = clamp(dot(N, H), 0., 1.);
  #ifdef FACE                                 // the shade under the fringe is painted, as in the drawing; only the hair at the sides throws a live shadow
    float kCast = uCast * smoothstep(.215, .275, abs(vUv.x - .5)); if (kCast * uShOn > .01) shd = smoothstep(.36, .64, shadowWide(vP, Ng, uSo));
    float kFore = uFore * uShOn * smoothstep(.660, .690, vUv.y) * (1. - smoothstep(.22, .28, abs(vUv.x - .5))), fore = 1.; if (kFore > .01) fore = mix(1., smoothstep(.10, .90, shadowWide(vP, Ng, .0015)), kFore);          // soft edge of shade beside the strands, only on the forehead
  #else
    float kCast = uCast;
    #if defined(SKIN) || defined(CLOTH)
      shd = mix(1., smoothstep(.30, .70, shadowWide(vP, Ng, uSo)), uShOn);
    #else
      shd = mix(1., shadow(vP, Ng), uShOn);
    #endif
  #endif
  vec3 col;
  #ifndef EYE
  if (uMode > .5) { base = vec3(.74, .73, .72); rough = .7; }
  #endif
  #if defined(SKIN)
    float form = smoothstep(uTh - uW, uTh + uW, nl + (ao - 1.) * .30); float keep = 1. - orm.b * .94; float lit = min(min(form, mix(1., shd, kCast)), keep); form = min(form, keep); vec3 dark = base * uShade; vec3 deep = base * uShade * vec3(.94, .88, .89);
    col = mix(mix(dark, deep, 1. - ao), base, lit); float band = form * (1. - form) * 4. * step(.5, shd); col *= mix(vec3(1.), vec3(1.015, .95, .925), band * .8); col *= mix(vec3(.93, .85, .84), vec3(1.), smoothstep(.0, .75, ao)) * mix(vec3(1.), vec3(.915, .865, .885), orm.b);
    
    #ifdef FACE
      float sp = min(ggx(nh, .62) * .012, .035) * lit;          // the drawing has no gloss on the face: just enough to feel round, never a white patch
    #else
      float sp = ggx(nh, .56) * .016 * lit;          // a breath of light, not plastic
    #endif
     col += vec3(1., .97, .95) * sp * (1. - smoothstep(.55, 1., rough) * .5); float rim = pow(1. - nv, 3.5) * smoothstep(-.2, .6, N.y * .4 + dot(N, normalize(vec3(uL.x, .15, uL.z))));
    #ifdef FACE
      col *= mix(vec3(.935, .775, .745), vec3(1.), fore); rim *= .22;
    #else
      rim *= 1. - orm.b * .78;          // the shaded neck meets the jaw without a step
    #endif
    col += vec3(1., .93, .90) * rim * .16; col *= uLight;
  #elif defined(HAIR)
    // ring: painted mask (b) slides a little along the strands with the view, plus a fine strand-wise glint
    float outer = 1. - smoothstep(uBand.x, uBand.y, vUv.y), sl = clamp(dot(V, normalize(vB)), -1., 1.), ring = textureGrad(tO, vec2(vUv.x, clamp(vUv.y - (sl - .05) * .020, .0, .733)), gX, gY).b * step(vUv.y, .735), s = clamp((.58 - rough) / .18, 0., 1.);
    float form = smoothstep(uTh - uW, uTh + uW, nl), lit = mix(.70, min(form, mix(1., shd, .85)), outer), face = smoothstep(.05, .62, dot(Ng, V)); col = mix(base * uShade, base, lit) * mix(.72, 1., mix(1., ao, outer));          // the inside of the hair keeps its painted tone
    vec3 D = normalize(vB + N * ((s - .5) * .20 + .10)); float th = dot(D, H), a = pow(max(0., 1. - th * th), 42.); vec3 up = vec3(.92, .94, 1.);
    col += up * ring * face * (uRing.x + uRing.y * lit) * (.6 + .5 * s); col += up * a * s * .045 * lit * face * outer;
    float gloss = pow(clamp(dot(normalize(mix(Ng, N, .5)), normalize(uL * .55 + V)), 0., 1.), 9.); col += uGl * vec3(.090, .092, .104) * gloss * (.30 + .70 * lit) * (.45 + .55 * s) * mix(.4, 1., ao) * outer;          // soft gloss on the back of every lock: black hair shows its volume by shine, not by shade
    float rim = pow(1. - clamp(dot(Ng, V), 0., 1.), 3.2); col += vec3(.17, .175, .19) * rim * outer * (.15 + .85 * lit) * (.35 + .65 * s); col *= uLight;
  #elif defined(EYE)
    // atlas cells (image coordinates): iris top-left, sclera top-right, lashes middle row, mouth line / brow / highlight / mouth cavity bottom row
    vec2 u = vUv; bool iris = u.x < .495 && u.y < .495, scl = u.x > .505 && u.y < .495, hl = u.x > .49 && u.x < .71 && u.y > .75, cav = u.x > .712 && u.y > .69;
    if (iris) { vec2 q = (u - .25) / .2208; float r = length(q), vn = max(dot(V, Ng), .35), k = (1. - smoothstep(.55, .92, r)) * .050; u += vec2(-dot(V, normalize(vT)), dot(V, normalize(vB))) / vn * k; q = (u - .25) / .2208; r = length(q); if (r > .93) u = .25 + q * (.93 / r) * .2208; base = textureGrad(tB, u, gX, gY).rgb; }          // the look-up never leaves the iris
    col = base; if (iris || scl) col *= mix(vec3(.965, .96, .97), vec3(1.), shd * .5 + .5); else if (cav)          // the shade on the white is painted; a live shadow would only streak it
      col *= .92; else if (!hl) col *= mix(mix(.85, 1., smoothstep(.22, .55, dot(col, vec3(.3, .59, .11)))), 1., shd);          // ink gets darker in the shade, the soft russet tones stay as painted
    if (hl) col = vec3(1.);
    #ifdef THROUGH
      if (iris || scl || hl || cav || (u.x < .24 && u.y > .74) || dot(normalize(vN), V) < .16) discard; bool brow = u.x > .24 && u.x < .48 && u.y > .74; gl_FragColor = vec4(col * (brow ? .55 : 1.), brow ? .85 : .38 * (1. - smoothstep(.24, .42, dot(col, vec3(.3, .59, .11))))); return;          // only ink shows through the fringe, never the soft shade around it
    #endif
  #else
    float ng = dot(Ng, uL), form = smoothstep(uTh - uW, uTh + uW, mix(ng, nl, .55) + (ao - 1.) * .35); float lit = min(form, mix(1., shd, uCast)); vec3 dark = base * uShade; col = mix(dark, base, lit); col *= mix(vec3(.62, .62, .72), vec3(1.), smoothstep(.0, .8, ao)) * mix(vec3(.925, .93, .955), vec3(1.), smoothstep(.10, .92, mix(ng, nl, .5)));          // cloth keeps a soft roundness inside the lit side
    float gl = smoothstep(.62, .26, rough); vec3 R = reflect(-V, N); vec3 Rv = vec3(dot(R, normalize(cross(vec3(0., 1., 0.), V))), R.y, dot(R, V)); float fr = .04 + .96 * pow(1. - nv, 5.); col += studio(Rv) * gl * gl * (.17 + .9 * fr) * mix(.55, 1., ao); col += vec3(1.) * ggx(nh, max(rough, .22)) * .045 * gl * lit;
    float fz = pow(1. - nv, 3.); col += base * fz * .30 * smoothstep(.75, .95, rough) * (.4 + .6 * lit); float rim = pow(1. - clamp(dot(Ng, V), 0., 1.), 4.); col += vec3(.75, .80, .95) * rim * .14 * (.3 + .7 * lit); col *= uLight;
  #endif
  if (uMode > 1.5) col = N * .5 + .5;
  gl_FragColor = vec4(clamp(col, 0., 1.), uAlpha);
}`;
export const FLOOR_FRAG = /* glsl */`
precision highp float; precision highp sampler2D; uniform sampler2D tSh; uniform mat4 uShM; uniform vec3 uBg, uFl; uniform vec2 uBelt; varying vec3 vP; const float SM = 2048.;
void main() {
  vec4 q = uShM * vec4(vP, 1.); vec2 c = q.xy * .5 + .5; float z = q.z * .5 + .5, s = 0.; for (int y = -3; y <= 3; y++) for (int x = -3; x <= 3; x++) s += step(z - .002, texture2D(tSh, c + vec2(x, y) * 2.2 / SM).r); s /= 49.; vec2 e = min(c, 1. - c); s = mix(1., s, smoothstep(.0, .06, min(e.x, e.y)) * smoothstep(1.25, .35, length(vP.xz)));
  float r = length(vP.xz); float blob = exp(-pow(length(vP.xz * vec2(1., 1.25)) / .20, 2.)) * .30; float a = smoothstep(1.9, .5, r); vec3 f = mix(uBg, uFl, a); f *= 1. - (1. - s) * .20 * a; f *= 1. - blob;
  if (uBelt.x > 0.) { vec2 g = vec2(vP.x, vP.z + uBelt.y) / .25, w = fwidth(vP.xz) / .25 * 1.4, d = abs(fract(g - .5) - .5); vec2 l = 1. - smoothstep(w * .5, w * 1.5, d); f *= 1. - .22 * uBelt.x * max(l.x * .32, l.y) * smoothstep(1.5, .3, r); }          // marks that run along with the walk
  gl_FragColor = vec4(f, 1.);
}`;
export const SEAT_VERT = /* glsl */`varying vec3 vP, vN; void main() { vec4 w = modelMatrix * vec4(position, 1.); vP = w.xyz; vN = normal; gl_Position = projectionMatrix * viewMatrix * w; }`;
export const SEAT_FRAG = /* glsl */`
precision highp float; precision highp sampler2D; uniform sampler2D tSh; uniform mat4 uShM; uniform vec3 uBg, uFl, uL; varying vec3 vP, vN; const float SM = 2048.;
void main() {          // a plain block in the colour of the floor
  vec3 n = normalize(vN); vec4 q = uShM * vec4(vP + n * .004, 1.); vec2 c = q.xy * .5 + .5; float z = q.z * .5 + .5, s = 0.; for (int y = -2; y <= 2; y++) for (int x = -2; x <= 2; x++) s += step(z - .0015, texture2D(tSh, c + vec2(x, y) * 1.6 / SM).r); s /= 25.;
  float l = smoothstep(-.1, .5, dot(n, uL)); vec3 f = mix(uFl, uBg, .35) * mix(.80, 1.02, l * mix(.55, 1., s)); gl_FragColor = vec4(f * (.93 + .07 * smoothstep(0., .12, vP.y)), 1.);
}`;
