// poses.json: stills and loops as {bone: local rotation} relative to the T pose, plus an offset of the hips.  Here: which of them have a button, and how they are played
import * as THREE from 'three';
export const STILLS = [['stand', '기본 서기'], ['arms_up', '만세'], ['hips', '손 허리'], ['crossed', '팔짱'], ['reach', '앞으로 뻗기'], ['behind', '뒷짐'], ['sit', '의자 앉기'], ['squat', '쪼그려 앉기'], ['kneel', '무릎 꿇고 앉기'], ['stretch', '옆구리 늘리기'], ['bow', '허리 숙이기'], ['twist', '몸 비틀기'], ['one_leg', '한 발 서기'], ['lunge', '런지'], ['jump', '점프'], ['run', '달리는 순간']];
export const MOVES = [['walk', '걷기'], ['run_loop', '달리기'], ['dance1', '춤 1'], ['dance2', '춤 2'], ['dance3', '춤 3'], ['d_point', '하늘 콕'], ['d_heart', '머리 위 하트'], ['d_vsign', '브이'], ['d_cross', '크로스 스텝'], ['d_end', '엔딩 포즈'], ['d_turn', '한 발 턴'], ['d_cheer', '응원 점프'], ['d_paw', '냥 포즈']];
const Qt = o => { for (const b in o) o[b] = new THREE.Quaternion(...o[b]).normalize(); return o; }, NONE = {}, KEY = { rot: NONE };
export async function loadClips(url) {
  const res = await fetch(url); if (!res.ok) throw new Error(url + ' ' + res.status); const C = {}, ready = k => { if (k.rot) Qt(k.rot); if (k.hips) k.hips = new THREE.Vector3(...k.hips); };
  for (const p of (await res.json()).poses) { p.keys.forEach(ready); for (const w in p.wear || {}) p.wear[w].forEach(ready); C[p.id] = p; }          // wear: what is different in one of the outfits (hands lie on thicker clothes), one entry per key
  return C;
}
const S = { rot: {}, hips: new THREE.Vector3() }, I = new THREE.Quaternion();
export function sample(c, t, wear) {          // pose of a clip at time t, in the given outfit
  const K = c.keys, V = c.wear && c.wear[wear]; let i = 0, f = 0;
  if (K.length > 1) { const u = c.loop ? t % c.dur : Math.min(t, c.dur - 1e-6); let a = 0, b = K.length - 1; while (b - a > 1) { const m = a + b >> 1; if (K[m].t <= u) a = m; else b = m; } i = a; f = Math.min(1, (u - K[a].t) / (K[b].t - K[a].t || 1)); }
  const j = Math.min(i + 1, K.length - 1), k0 = K[i], k1 = K[j], v0 = V && V[i] || KEY, v1 = V && V[j] || KEY, r0 = v0.rot || NONE, r1 = v1.rot || NONE, one = b => { const a = r0[b] || k0.rot[b] || I; return f ? a.clone().slerp(r1[b] || k1.rot[b] || I, f) : a; }; S.rot = {};
  for (const r of [k0.rot, r0, r1]) for (const b in r) S.rot[b] ??= one(b);
  S.hips.lerpVectors(v0.hips || k0.hips, v1.hips || k1.hips, f); return S;
}
