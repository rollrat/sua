// 행동: 언제 걷고, 춤추고, 무엇에 반응하는지. 창의 위치는 main.js가 맡는다
import { api } from './app.js';
import { setup, kindOf, look, music } from './acts.js';
import { listen } from './music.js';
import { OUTFITS, prepare, wear } from './outfits.js';
import * as fits from './outfits.js';
const { state, camera, ctl, THREE } = api, host = window.host, canvas = document.querySelector('#view');
const VIEW = host.view, WALK_AZ = 1.15;                    // VIEW: 창에 담기는 범위(m)
const pick = a => a[Math.floor(Math.random() * a.length)], rand = (a, b) => a + Math.random() * (b - a);
const GESTURES = ['d_vsign', 'd_heart', 'd_paw', 'd_point', 'd_cheer'], DANCES = ['dance1', 'dance2', 'dance3'];
const RESTS = ['hips', 'crossed', 'behind', 'stretch'], SMILES = ['smile', 'happy', 'laugh', 'shy', 'winkLeft', 'smug', 'surprised', 'pout'];

ctl.enabled = false; state.gaze = false; api.now.view = null;
let win = { cx: 0, cy: 0, held: false, air: false, edge: 0, auto: true, perch: false, idle: 0, hear: true }, az = 0, azT = 0, left = 4, faceLeft = 0, solid = null, mode = 'idle', wasUp = false, ready = false, pending = null, asleep = false, wasOn = false, dozed = false;
const DOZE = 180;                                          // 이만큼(초) 입력이 없으면 존다

const face = (name, sec) => { state.target = name ? { [name]: 1 } : {}; faceLeft = sec || 0; };
function act(pose, sec, dir = 0) {                         // dir: 걷는 방향 -1 왼쪽, 1 오른쪽
  mode = dir ? 'walk' : pose === 'idle' || pose === 'sitE' ? 'idle' : 'act'; api.pose(pose); left = sec; azT = -dir * WALK_AZ;
  host.walk(dir * (api.clips[pose]?.belt || 0) * Math.sin(WALK_AZ));
}
const rest = sec => act(win.perch ? 'sitE' : 'idle', sec), guitar = sec => { act(win.perch ? 'guitarS' : 'guitarK', sec); face('smile', 6); }, phone = sec => act(win.perch ? 'phoneS' : 'phone', sec);
const lengthOf = id => { const c = api.clips[id]; return c?.loop ? Math.max(1, Math.round(5 / c.dur)) * c.dur : (c?.dur || 0) + 3.5; };
function next() {
  if (music.on && win.auto) { if (win.perch || Math.random() < .6) return guitar(rand(25, 40)); const d = pick(DANCES); act(d, lengthOf(d) * 3); return face('happy', 8); }
  if (mode !== 'idle') return rest(rand(6, 16));
  if (!win.auto) { left = 5; return; }
  const r = Math.random(), dir = win.edge ? -win.edge : pick([-1, 1]);
  if (win.perch) { if (r < .22) host.down(); else if (r < .45) phone(rand(10, 20)); else if (r < .65) guitar(rand(20, 35)); else { face(pick(['smile', 'relaxed', 'shy', 'smug']), 4); left = rand(6, 14); } return; }
  if (r < .34) act('walk', rand(3, 9), dir);
  else if (r < .40) act('run_loop', rand(1.5, 3), dir);
  else if (r < .52) { left = rand(5, 9); host.climb(); }
  else if (r < .63) phone(rand(10, 20));
  else if (r < .71) guitar(rand(20, 35));
  else if (r < .81) act(pick(RESTS), rand(4, 8));
  else if (r < .89) { const g = pick(GESTURES); act(g, lengthOf(g)); face('smile', 4); }
  else if (r < .93) { const d = pick(DANCES); act(d, lengthOf(d) * 2); face('happy', 8); }
  else { face(pick(['smile', 'relaxed', 'deadpan', 'shy']), 4); left = rand(4, 9); }
}
function doze(on) { asleep = on; if (on) { act(win.perch ? 'sleepS' : 'sleepK', 1e9); face('blink', 1e9); } else { rest(rand(5, 9)); face('surprised', 1.6); } }

host.on('state', s => { win = s; });
host.on('poke', () => {
  if (asleep) return doze(false); const k = kindOf(state.pose);
  if (k === 'phone') { win.perch ? rest(rand(5, 9)) : act('behind', 3.5); return face('surprised', 2); }          // 폰 보다가 들키면 뒤로 숨긴다
  face(pick(SMILES), 3); const open = !fit.classList.contains('on'); picker(open); if (k === 'guitar' || win.perch) return; if (open) rest(8); else if (Math.random() < .6) { const g = pick(GESTURES); act(g, lengthOf(g)); }
});
// ---------------------------------------------------------------- 옷 고르기
const fit = document.querySelector('#fit'), pop = document.querySelector('#pop'); let fitLeft = 0, spin = 0, change = null, fitHover = false;
fit.append(...OUTFITS.map(([id, name]) => { const b = document.createElement('button'), i = document.createElement('img'); b.type = 'button'; b.dataset.id = id; i.src = `ui/${id}.png`; i.alt = ''; b.append(i, name); return b; }));
const mark = id => { for (const b of fit.children) b.setAttribute('aria-pressed', b.dataset.id === id); };
function picker(on) { fitLeft = on ? 7 : 0; fit.classList.toggle('on', on); mark(fits.outfit); }
function dressUp(id) {                                     // 서 있으면 한 바퀴 돌면서, 앉아 있으면 그 자리에서 갈아입는다
  if (change || id === fits.outfit) return; mark(id); change = id; if (asleep) doze(false); if (win.perch || mode === 'walk') spin = .5; else { rest(6); spin = 1; } face('happy', 3); host.outfit(id);
}
function changing(dt) {
  if (fitLeft > 0 && !fitHover && (fitLeft -= dt) <= 0) picker(false); if (!change && spin <= 0) return 0;
  spin = Math.max(0, spin - dt / .95); if (change && spin <= .5) { wear(change); change = null; pop.replaceChildren(...Array.from({ length: 9 }, (_, i) => { const e = document.createElement('i'), a = i / 9 * 6.28; e.textContent = '✦'; e.style.cssText = `left:${46 + 12 * Math.cos(a)}%;bottom:calc(var(--zy) * ${.5 + .28 * Math.sin(a)});--dx:${50 * Math.cos(a)}px;--dy:${-60 * Math.sin(a)}px;animation-delay:${i % 3 * .07}s`; return e; })); setTimeout(() => pop.replaceChildren(), 1200); }
  if (win.perch || mode === 'walk') return 0; const k = 1 - spin; return 2 * Math.PI * k * k * (3 - 2 * k);
}
fit.addEventListener('click', e => { const b = e.target.closest('button'); if (b) { dressUp(b.dataset.id); fitLeft = 2.5; } });
const overFit = (x, y) => { if (!fit.classList.contains('on')) return false; const r = fit.getBoundingClientRect(); return x >= r.left && x <= r.right && y >= r.top && y <= r.bottom + 4; };

function perform(pose) {
  if (pose === 'guitar') return guitar(60); if (pose === 'phone') return phone(30); if (pose === 'sleep') return doze(true); if (pose === 'climb') return host.climb(); if (pose === 'idle') return rest(8);
  if (win.perch) { pending = pose; return host.down(); }          // 서서 하는 동작은 내려가서 한다
  /^(walk|run_loop)$/.test(pose) ? act(pose, 6, win.edge ? -win.edge : pick([-1, 1])) : act(pose, api.clips[pose].loop ? 30 : 20);
}
host.on('do', ({ pose, expr, hair, outfit }) => { if (outfit) dressUp(outfit); if (hair) api.hair(hair); if (asleep && (pose || expr !== undefined)) doze(false); if (expr !== undefined) face(expr, 8); if (pose) perform(pose); });
host.on('hear', on => listen(on));

canvas.addEventListener('mousedown', e => { if (e.button === 0) host.press(true); });
addEventListener('mouseup', e => { if (e.button === 0) host.press(false); });
addEventListener('mousemove', e => { if (!(e.buttons & 1) && win.pressed) host.press(false); });
addEventListener('contextmenu', e => { e.preventDefault(); host.menu(); });

api.before = dt => {
  if (!ready) { setup(); ready = true; fits.start(new URLSearchParams(location.search).get('outfit')); prepare().catch(e => console.error('옷을 불러오지 못함: ' + e)); }
  const up = win.held || win.air;
  if (up && !wasUp) { picker(false); asleep = false; act('jump', 1e9); face('surprised', 1e9); }
  else if (!up && wasUp) { if (win.perch) { rest(rand(6, 12)); face('smile', 3); } else { act('squat', .7); face('squint', 1.2); } }
  else if (!up) {
    if (win.idle > DOZE && !music.on && win.auto && !asleep) doze(true); else if (asleep && win.idle < 2 && dozed) doze(false); dozed = win.idle > DOZE;
    if (music.on !== wasOn) { wasOn = music.on; if (win.auto && !asleep) { if (wasOn && kindOf(state.pose) !== 'guitar') { mode = 'act'; next(); } else if (!wasOn && mode === 'act') rest(rand(3, 6)); } }
    if (pending && !win.perch && mode === 'idle') { const p = pending; pending = null; perform(p); }
    if (mode === 'walk' && win.edge && Math.sign(-azT) === win.edge) rest(rand(3, 8)); else if (!asleep && (left -= dt) <= 0) next();
  }
  document.body.classList.toggle('zz', asleep);
  wasUp = up; if (faceLeft > 0 && (faceLeft -= dt) <= 0) face('');
  az = THREE.MathUtils.damp(az, azT, 5, dt); const turn = changing(dt), view = az + turn; api.fps = (mode === 'idle' || asleep) && !turn && !up && !win.perch ? 30 : 60;
  // 카메라: 크기는 늘 같고, 걸을 때는 카메라가 옆으로 돌아 옆모습이 된다
  const d = VIEW.h / 2 / Math.tan(camera.fov * Math.PI / 360), el = .05, y = VIEW.h / 2 - VIEW.foot;
  ctl.target.set(0, y, 0); camera.position.set(Math.sin(view) * Math.cos(el) * d, y + Math.sin(el) * d, Math.cos(view) * Math.cos(el) * d); camera.lookAt(ctl.target);
  // 시선: 마우스 커서
  const px = innerHeight / VIEW.h, sit = /S$|E$/.test(state.pose) ? .37 : /K$/.test(state.pose) ? .67 : 0; document.body.style.setProperty('--zy', (VIEW.foot + 1.5 - sit) * px + 'px'); const dx = (win.cx - innerWidth / 2) / px, dy = (innerHeight - (VIEW.foot + 1.4 - sit) * px - win.cy) / px;
  const a = az + Math.atan2(dx, 1.2), e = Math.atan2(dy, 1.5), k = 1 - THREE.MathUtils.smoothstep(Math.abs(a), 1.5, 2.4);
  look.tx = THREE.MathUtils.clamp(a, -.95, .95) * k; look.ty = -THREE.MathUtils.clamp(e, -.5, .5) * k; api.setLook(THREE.MathUtils.clamp(a, -.95, .95) * k, -THREE.MathUtils.clamp(e, -.5, .5) * k);
};
const gl = canvas.getContext('webgl2'), pix = new Uint8Array(4);
api.after = () => {                                        // 커서 밑이 캐릭터일 때만 클릭을 받고, 빈 곳은 뒤 창으로 통과시킨다
  if (win.pressed) return; let on = false; const s = canvas.width / innerWidth;
  fitHover = overFit(win.cx, win.cy); if (fitHover) on = true; else if (win.cx >= 0 && win.cy >= 0 && win.cx < innerWidth && win.cy < innerHeight) { gl.readPixels(Math.floor(win.cx * s), Math.floor(canvas.height - 1 - win.cy * s), 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, pix); on = pix[3] > 128; }
  if (on !== solid) host.solid(solid = on);
};
window.mascot = { listen, fits, picker, overFit, dressUp, act, face, music, perform, doze, get win() { return win; }, get mode() { return mode; } };
