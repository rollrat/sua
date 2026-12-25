// 행동: 언제 걷고, 춤추고, 무엇에 반응하는지. 창의 위치는 main.js가 맡는다
import { api } from './app.js';
import { setup, kindOf, look, music, wand } from './acts.js';
import { makePhones, headphones, snowdrift, makeBroom, broom } from './gear.js';
import { props, seat } from './acts.js';
import { listen } from './music.js';
import { makeTools, tool } from './boss.js';
import { makeDesk } from './desk.js';
import './groove.js';
import { makeStage, liveStage } from './stage.js';
import { makeWind, hang, liveWind, wind } from './wind.js';
import { makePiano, livePiano, piano as keys } from './piano.js';
import { makeProne, YAWN, PRONE } from './lounge.js';
import { makeRod, fishing } from './fish.js';
import { room, placeRoom, makeLie, stockTank, BED } from './room.js';
import { makePad, glow } from './courier.js';
import { makeBurger, MEAL } from './burger.js';
import { makeFx, liveFx, SIGN } from './fx.js';
import { liveSky } from './sky.js';
import { motion } from './jump.js';
import * as top from './rider.js';
import { hello, chat, REST, PET, OUTFIT, pick } from './talk.js';
import { prepare, wear } from './outfits.js';
import { liveHat } from './hats.js';
import { PRESETS, keep, clean, presetOf, random } from './wear-data.js';
import * as fits from './outfits.js';
const { state, camera, ctl, THREE } = api, host = window.host, canvas = document.querySelector('#view');
const VIEW = host.view, WALK_AZ = 1.15;                    // VIEW: 창에 담기는 범위(m)
const rand = (a, b) => a + Math.random() * (b - a);
const GESTURES = ['d_vsign', 'd_heart', 'd_paw', 'd_point', 'd_cheer'], DANCES = ['dance1', 'dance2', 'dance3'];
const RESTS = ['hips', 'crossed', 'behind', 'yawn', 'yawn', 'crouchK', 'crouchK'], SMILES = ['smile', 'happy', 'laugh', 'shy', 'winkLeft', 'smug', 'surprised', 'pout'];

ctl.enabled = false; state.gaze = false; api.now.view = null;
let win = { cx: 0, cy: 0, held: false, air: false, edge: 0, auto: true, perch: false, idle: 0, hear: true, talk: true }, az = 0, azT = 0, left = 4, faceLeft = 0, solid = null, mode = 'idle', wasUp = false, ready = false, pending = null, asleep = false, wasOn = false, dozed = false;
const DOZE = 180;                                          // 이만큼(초) 입력이 없으면 존다

const desky = p => /^(study|laptop|book)$/.test(kindOf(p) || ''), DESK = { study: ['studyK', 'readS'], laptop: ['laptopK', 'laptopS'], read: ['readK', 'readS'] }; let going = 0, pinned = 0;
const face = (name, sec) => { state.target = name ? { [name]: 1 } : {}; faceLeft = sec || 0; };
function act(pose, sec, dir = 0) {                         // dir: 걷는 방향 -1 왼쪽, 1 오른쪽
  mode = dir ? 'walk' : pose === 'idle' || pose === 'sitE' ? 'idle' : 'act'; api.pose(pose); left = sec; azT = desky(pose) ? .42 : /^burger/.test(pose) ? .38 : -dir * WALK_AZ;
  host.walk(going = dir * (api.clips[pose]?.belt || 0) * Math.sin(WALK_AZ));
}
const rest = sec => act(win.perch ? 'sitE' : 'idle', sec), guitar = sec => { act(win.perch ? 'guitarS' : 'guitarK', sec); face('smile', 6); }, pad = sec => { act(win.perch ? 'padS' : 'pad', sec); face(pick(['', 'smile', 'smug']), 4); }, courier = () => fits.look.outer === 'jacket' || fits.look.glasses === 'visor', phone = sec => courier() ? pad(sec) : act(win.perch ? 'phoneS' : 'phone', sec);          // 배달부 차림이면 폰 대신 단말기를 본다
const eat = (n = 1) => act(win.perch ? 'burgerS' : 'burger', MEAL * n - .3), hungry = () => { const h = new Date().getHours(); return h >= 11 && h < 14 || h >= 17 && h < 20 ? .10 : .04; };          // 햄버거: 끼니때는 더 자주 먹는다
const piano = sec => { act(win.perch ? 'pianoS' : 'pianoK', sec); azT = win.perch ? -.35 : -.75; face(pick(['smile', 'relaxed', 'smile']), 7); if (win.talk && Math.random() < .4) say(pick(music.on ? ['이 노래 따라 쳐 볼게', '오, 이거 피아노로 치면 예쁘겠다'] : ['한 곡 쳐 줄까?', '손가락 좀 풀어 볼까', '지금 떠오른 가락이 있어']), 3); };          // 그랜드 피아노가 옆으로 보이게 돌아앉는다
const sway = sec => { act('groove', sec); if (win.talk && music.on && Math.random() < .25) say(pick(['이 노래 좋다~', '오, 이거 신나는데?', '음음~ ♪', '몸이 막 움직여']), 3); };          // 노래에 맞춰 그루브를 탄다
const ocarina = sec => { act(win.perch ? 'ocarinaS' : 'ocarina', sec); azT = .28; if (win.talk && Math.random() < .35) say(pick(['바람 소리 같지?', '조용히 들어 봐~', '이 음, 마음에 들어']), 3); };          // 가락이 화면 왼쪽으로 흘러간다
const recorder = sec => { act(win.perch ? 'recorderS' : 'recorder', sec); azT = .42; if (win.talk && Math.random() < .35) say(pick(['음악 시간이다!', '나 리코더 좀 불어', '이번엔 안 틀릴 거야']), 3); };
const electric = sec => { act(win.perch ? 'electricS' : 'electric', sec); azT = .12; if (win.talk && Math.random() < .35) say(pick(['소리 질러~!', '간다! 원, 투!', '오늘은 록이다!']), 3); };
const harp = sec => { act(win.perch ? 'harpS' : 'harpK', sec); azT = -.90; if (win.talk && Math.random() < .35) say(pick(['줄이 반짝반짝해', '물방울 소리 같지?', '살살 튕겨야 해']), 3); };          // 줄이 보이게 옆으로 돌아앉는다
const baton = sec => { act(win.perch ? 'batonS' : 'baton', sec); azT = .25; if (win.talk && Math.random() < .35) say(pick(['자, 다 같이!', '하나, 둘, 셋, 넷~', '거기, 조금 더 크게!']), 3); };
wind.onSlip = () => { if (win.talk) say(pick(['삑!!', '삐익—!', '…방금 거 못 들은 걸로 해줘']), 2.6); };
const jam = sec => { const r = Math.random(), h = new Date().getHours(), calm = music.on ? music.level === 0 : h >= 20 || h < 6; if (calm && r < .5) return r < .25 ? ocarina(sec) : harp(sec); if (music.on && music.level === 2 && r < .5) return r < .34 ? electric(sec) : baton(sec); return pick([guitar, guitar, piano, piano, recorder, ocarina, harp, electric, baton])(sec); };          // 잔잔한 노래나 밤에는 오카리나를 자주 분다
const yawn = () => { const p = state.pose; act(win.perch ? 'yawnS' : /K$/.test(p) && p !== 'crouchK' ? 'yawnK' : 'yawn', YAWN - .2); };          // 기지개: 앉아 있던 자세 그대로 편다
const prone = sec => { const [l, r] = win.gap || [9, 9]; act('proneF', sec); azT = PRONE.view * (Math.min(l, r) > .75 ? pick([-1, 1]) : r >= l ? 1 : -1); face(pick(['smile', 'relaxed', 'happy']), 6); };          // 창 윗변에 엎드린다.  다리는 자리가 넓은 쪽으로 뻗는다
const fish = sec => { act('fishS', sec); };          // 창틀 낚시는 앉아 있을 때만
// ---------------------------------------------------------------- 창틀 낚시: 잡은 것은 main.js가 도감에 적는다
fishing.say = (text, sec) => { if (win.talk) say(text, sec); }; fishing.splash = () => drops(); fishing.caught = got => { const fresh = !room.stock[got.id]; room.stock[got.id] = { n: (room.stock[got.id]?.n || 0) + 1 }; stockTank(); host.caught(got); if (left < 5) left = 5; return fresh; };
fishing.fall = () => { if (win.pin || !win.perch) return false; if (win.talk) say('으아아…!', 2); host.down(); return true; };          // 큰 놈이면 끌려 내려간다.  앉혀 둔 창에서는 줄만 끊어진다
function drops() { const s = innerHeight / 480; for (let i = 0; i < 9; i++) { const e = document.createElement('i'); e.textContent = '●'; e.style.cssText = `left:${50 + .50 / VIEW.w * 100}%;bottom:${(VIEW.foot + .10) / VIEW.h * 100}%;font-size:${rand(1.2, 2.6)}vh;color:${pick(['#bfe8ff', '#8fd0f5', '#ffffff'])};text-shadow:0 0 2px #3a7ab0;--dx:${rand(-46, 46) * s}px;--dy:${-rand(24, 78) * s}px;animation-duration:.7s`; pop.append(e); setTimeout(() => e.remove(), 720); } }
host.on('dex', v => { room.stock = v || {}; stockTank(); });
// ---------------------------------------------------------------- 방: 할 일을 차례로 적은 대본(generator)을 따라간다.  수: 기다릴 시간, 함수: 참이 될 때까지
let play = null, waitFor = 0, bye = false, moving = null, change2 = null; const near = (a, b) => b + 2 * Math.PI * Math.round((a - b) / 2 / Math.PI), inRoom = () => !!play;
function pace(pose, sec, to = 0) { mode = 'room'; left = 1e9; api.pose(pose); azT = near(az, to); return sec; }
const walkIn = (x, z) => { const dx = x - room.x, dz = z - room.z, d = Math.hypot(dx, dz); if (d < .03) return 0; pace('walk', 0, -Math.atan2(dx, dz)); moving = { x, z, v: api.clips.walk.belt || .8, turn: true }; return () => !moving; }, slide = (x, z, sec) => { moving = { x, z, x0: room.x, z0: room.z, t: 0, sec }; return () => !moving; };
const doors = v => () => (room.open += Math.sign(v - room.open) * Math.min(Math.abs(v - room.open), tickDt * 1.9)) === v; let tickDt = 0;
const SITZ = BED.z + BED.d / 2 - .10;
function* toBed() { if (Math.abs(room.z - SITZ) < .02) return; yield walkIn(-.14, SITZ + .30); pace('sitE', 0); yield slide(-.14, SITZ, .55); yield .4; }
function* offBed() { if (Math.abs(room.z - SITZ) > .02) return; pace('idle', 0); yield slide(-.14, SITZ + .30, .5); }
function* lie(until) { yield* toBed(); pace('lieB', 0, -Math.PI / 2); yield slide(0, BED.z, .9); state.target = { blink: 1 }; faceLeft = 1e9; const cover = v => () => (room.cosy += Math.sign(v - room.cosy) * Math.min(Math.abs(v - room.cosy), tickDt * 1.6)) === v; yield cover(1); room.dim = 0; asleep = true; yield () => nap ? napping() : until(); asleep = false; room.dim = 1; face('surprised', 1.2); yield cover(0); pace('sitE', 0); yield slide(-.14, SITZ, .8); if (bye || change2) { yield 1; return; } pace('yawnS', 0); yield YAWN - .2; pace('sitE', 0); yield .5; }
const until = sec => { let t = 0; return () => bye || nap || change2 || (t += tickDt) > sec; };
let nap = false; const napping = () => bye || change2;          // 자리를 비운 동안: 하던 일을 접고 침대로 가서, 돌아올 때까지 잔다
function* activity(k) {
  if (k === 'sleep') { if (win.talk) say('잠깐만 누울게…', 3); yield* lie(until(rand(40, 70))); if (win.talk && !bye) say('하암… 잘 잤다', 3); }
  else if (k === 'fish') { yield* offBed(); yield walkIn(-.10, -.98); pace('crouchK', 0, -1.25); const n = Object.keys(room.stock).length; face('smile', 8); if (win.talk) say(n ? pick(['잘 있었어?', `우리 물고기들 ${n}종류나 모았어`, '밥 먹을 시간이야~']) : '어항이 텅 비었네.\n낚시하러 갈까?', 4); yield until(rand(12, 20)); }
  else if (k === 'piano') { yield* offBed(); yield walkIn(-.16, -.98); pace('pianoK', 0, -.75); face('smile', 6); yield until(rand(25, 45)); }
  else if (k === 'study' || k === 'laptop') { yield* offBed(); yield walkIn(-.08, -.98); pace(DESK[k][0], 0, .42); yield until(rand(25, 45)); }
  else { yield* toBed(); pace(k, 0); if (k === 'guitarS') face('smile', 6); yield until(k === 'burgerS' ? MEAL - .3 : rand(20, 35)); if (state.pose !== 'sitE') pace('sitE', 0); yield .5; }
}
function* swap() { const l = change2; change2 = null; if (win.talk) say('갈아입을게, 보지 마!', 2.4); yield* offBed(); if (state.pose !== 'idle') pace('idle', 0); yield doors(0); yield 1.1; wear(l); yield .5; yield doors(1); face('happy', 4); if (win.talk && OUTFIT[presetOf(l)]) say(OUTFIT[presetOf(l)], 3.5); yield 2.2; }
function* visit(first) {
  if (win.over) { const d = -Math.sign(win.over), v = api.clips.walk.belt || .8; let t = 0; pace('walk', 0, -d * WALK_AZ); host.walk(going = d * v * Math.sin(WALK_AZ)); yield () => win.over * d >= 0 || (t += tickDt) > 20; host.walk(going = 0); pace('idle', 0); yield .4; }          // 문이 화면 밖으로 잘릴 자리면 안쪽으로 걸어와서 연다
  Object.assign(room, { on: true, open: 0, size: 0, dim: 1, cosy: 0, x: 0, z: .42 }); pace('idle', 0); yield () => (room.size = Math.min(1, room.size + tickDt * 2.6)) === 1; yield .25; yield doors(1); if (win.talk && !nap) say(pick(['내 방 구경할래?', '들어와, 들어와~', '잠깐 방에 갔다 올게']), 3); yield walkIn(-.08, -.80); pace('idle', 0); yield .5;
  const L = nap || first === 'dress' ? [] : first ? [first] : [], more = ['readS', 'guitarS', 'ocarinaS', 'harpS', 'piano', 'burgerS', 'fish', 'study', 'laptop', 'sleep'].filter(k => k !== first).sort(() => Math.random() - .5); if (first !== 'dress' && !nap) while (L.length < 3) L.push(more.pop()); if (first === 'dress') change2 = random(fits.look);
  if (change2) { const l = change2; yield* swap(); if (first === 'dress') host.look(l); } for (const k of L) { if (bye || nap) break; yield* activity(k); while (change2) yield* swap(); }
  if (nap) { while (!bye) { yield* lie(napping); while (change2) yield* swap(); } face('happy', 4); if (win.talk) say(pick(['하암… 왔어?', '어, 왔다! 기다렸어', '잘 잤다~ 다녀왔어?']), 3.5); }
  yield* offBed(); yield walkIn(0, .42); pace('idle', 0); face('smile', 3); yield .3; yield doors(0); yield () => (room.size = Math.max(0, room.size - tickDt * 3)) === 0;
}
function goRoom(first) { if (play || win.perch || up3()) return; host.walk(going = 0); picker(false); bye = false; nap = first === 'nap'; change2 = null; moving = null; waitFor = 0; play = visit(first); }
function leaveRoom() { bye = true; }
function closeRoom() { if (!play && !room.on) return; const was = play, l = change2; play = null; moving = change2 = null; asleep = nap = false; if (going) host.walk(going = 0); if (l) wear(l); Object.assign(room, { on: false, open: 0, size: 0, cosy: 0, dim: 1, x: 0, z: .42 }); az = near(0, az) === az ? az : Math.atan2(Math.sin(az), Math.cos(az)); if (was) { mode = 'idle'; if (state.target.blink) face(''); } }
function acting(dt) {
  if (!play) return; tickDt = dt; if (win.held || win.air || win.perch) return closeRoom();
  if (moving) { const m = moving; if (m.sec) { m.t += dt; const k = Math.min(1, m.t / m.sec), e = k * k * (3 - 2 * k); room.x = m.x0 + (m.x - m.x0) * e; room.z = m.z0 + (m.z - m.z0) * e; if (k === 1) moving = null; } else if (Math.abs(az - azT) < .5 || !m.turn) { m.turn = false; const dx = m.x - room.x, dz = m.z - room.z, d = Math.hypot(dx, dz), s = m.v * dt; if (d <= s) { room.x = m.x; room.z = m.z; moving = null; } else { room.x += dx / d * s; room.z += dz / d * s; } } }
  for (let i = 0; i < 6; i++) { if (typeof waitFor === 'number' ? (waitFor -= i ? 0 : dt) > 0 : waitFor && !waitFor()) return; const r = play.next(); if (r.done) { closeRoom(); rest(rand(5, 9)); return; } waitFor = r.value || 0; }
}
// ---------------------------------------------------------------- 공장: 고장 난 기계로 달려가 고치고, 가끔 돌아다니며 점검한다
let fac = null, fixIn = 0, asked = false; const PRODUCT = ['', '', '철판', '톱니', '모터', '엔진'], toM = d => d * VIEW.h / innerHeight, boss = () => fits.look.outer === 'work' || fits.look.hat === 'helmet';
host.on('fac', v => { const was = fac; fac = v; if (v?.broken >= 0 && was?.broken !== v.broken) { fixIn = rand(1.5, 4); asked = false; } if (was && v && v.level > was.level && !asleep) { face('happy', 5); if (win.talk) say(`공장이 커졌어!\n이제 ${PRODUCT[v.level]}도 만들 수 있어`, 6); } });
function* goTo(x) {
  const m = toM(Math.abs(x - win.x)), d = Math.sign(x - win.x), p = m > 2 ? 'run_loop' : 'walk'; if (m < .05) return; let t = 0; pace(p, 0, -d * WALK_AZ); yield () => Math.abs(az - azT) < .5; host.walk(going = d * (api.clips[p].belt || .8) * Math.sin(WALK_AZ)); yield () => (x - win.x) * d <= 2 || bye || (t += tickDt) > 30; host.walk(going = 0);
}
const beside = (x, m) => { let s = win.x < x ? -1 : 1; const px = innerHeight / VIEW.h; if (x + s * m * px < fac.lo || x + s * m * px > fac.hi) s = -s; return [s, x + s * m * px]; };          // 기계의 어느 쪽에 설지
function* repairing() {
  const i = fac.broken, [s, x] = beside(fac.x, .62), gone = () => !fac || fac.broken !== i || bye; face('surprised', 1.4); if (win.talk) say(pick(['앗, 기계가 멈췄다!', '어? 또 고장이야?', '내가 고치고 올게!', '벨트 막혔다! 비켜 비켜~']), 2.6); pace('idle', 0, s * .5); yield .7; yield* goTo(x); if (gone()) return;
  let t = 0, hit = false; pace('fixK', 0, s * 1.08); face('deadpan', 5); yield 1; yield () => { if (tool.hit && !hit) clang(); hit = tool.hit; return gone() || (t += tickDt) > 5.2; }; if (bye) return; const mine = fac?.broken === i; if (mine) host.fixed(i); pace('idle', 0); face('happy', 4); if (win.talk) say(mine ? pick(['고쳤다! 다시 가동~', '휴, 이제 잘 돌아가', '역시 난 천재 공장장', '나사 하나 빠져 있었어']) : '어, 벌써 고쳐졌네?', 3); yield 2;
}
function* patrol() {
  for (let n = 0; n < 2 && fac && !bye && !nap && fac.broken < 0; n++) { const [s, x] = beside(pick(fac.at), .40); yield* goTo(x); if (bye || !fac) return; pace('check', 0, s * .38); face(pick(['', 'smile']), 6); if (win.talk) say(n ? pick(['온도 좋고, 속도 좋고!', '기름칠 한 번 해 줄까?', '이 상자들 다 어디로 갈까?']) : pick(['점검 시작~', '어디 보자… 이상 없음', `오늘까지 상자 ${fac.boxes}개!`, '벨트가 예쁘게 도네']), 3.5); const w = until(rand(8, 12)); yield () => w() || !fac || fac.broken >= 0; }
  if (fac && !bye && fac.broken < 0) { host.boost(); pace('idle', 0); face('happy', 3); if (win.talk) say('좋아, 조금 더 빨리 돌려 보자!', 2.5); yield 1.5; }
}
function clang() { at3.copy(tool.tip).project(camera); const s = innerHeight / 480; for (let i = 0; i < 6; i++) { const e = document.createElement('i'), a = rand(.2, 2.9), r = rand(18, 54) * s; e.textContent = pick(['✦', '•', '✧']); e.style.cssText = `left:${(at3.x + 1) * 50}%;top:${(1 - at3.y) * 50}%;margin:-1.8vh 0 0 -1vh;font-size:${rand(1.6, 3)}vh;color:${pick(['#ffe27a', '#ffb648', '#fff6cf'])};--dx:${Math.cos(a) * r}px;--dy:${-Math.sin(a) * r}px;animation-duration:.5s`; pop.append(e); setTimeout(() => e.remove(), 520); } }
function goJob(g) { if (play || win.perch || up3()) return; host.walk(going = 0); picker(false); bye = nap = false; change2 = moving = null; waitFor = 0; play = g; }
function watchFactory(dt) {          // 하던 일이 있으면 20초쯤 더 하다가 간다.  앉혀 둔 창에서는 못 내려가니 부탁한다
  if (!fac || !win.fac || fac.broken < 0 || play || asleep || pending || win.dress || !win.auto || win.band || task.on === 'study' || (fixIn -= dt) > (mode === 'act' && !win.pin ? -20 : 0)) return;
  if (win.pin) { if (!asked && win.talk) say('앗, 기계가 멈췄어!\n눌러서 고쳐 줄래?', 6); asked = true; } else if (win.perch) { host.down(); fixIn = 1.5; } else goJob(repairing());
}
const desk = (sec, what = pick(['study', 'laptop', 'read'])) => { act(DESK[what][+win.perch], sec); face(pick(['', 'relaxed', 'smile']), 5); };
const PACE = p => p === 'walk' ? [2 / api.clips.walk.dur, .011] : p === 'run_loop' ? [2 / api.clips.run_loop.dur, .026] : /^(dance|d_)/.test(p) ? [2, .018] : [0, 0];          // 머리 위 친구가 발걸음에 맞춰 튀는 빠르기와 높이
const magical = () => fits.look.outer === 'robe' || fits.look.hat === 'wizard', spell = sec => { act(win.perch ? 'spellS' : 'spell', sec); face('smug', 5); };
const SAY = { star: ['별아, 내려와라~', '소원 빌 준비 됐어?', '오늘 밤하늘은 내가 연출할게'], scan: ['스캔 시작! 뭐가 나올까', '이 근처에 유물 반응이 있어', '드론, 저쪽 좀 비춰 줘'], charm: ['나쁜 기운은 물러가라!', '부적 하나 받아 갈래?', '여우불아, 길을 밝혀 줘'] }, sign = (k, sec) => { act(k + (win.perch ? 'S' : ''), sec); face({ star: 'happy', scan: 'smug', charm: '' }[k], 6); if (win.talk) say(pick(SAY[k]), 3); };          // 게임 의상의 전용 동작
const lengthOf = id => { const c = api.clips[id]; return c?.loop ? Math.max(1, Math.round(5 / c.dur)) * c.dur : (c?.dur || 0) + 3.5; };
const say = (text, sec = 4) => { if (!text) return; bubble.textContent = text; talkLeft = sec; }; let talkLeft = 0, wantShot = false; const bubble = document.querySelector('#say');
const fly = sec => { if (!win.fly && !win.held) host.fly(sec); };
function startLook() {
  const q = new URLSearchParams(location.search); let l = null; try { l = JSON.parse(q.get('look')); } catch { /* 깨진 설정 */ }
  if (!l) { l = { ...(PRESETS.find(p => p[0] === q.get('outfit')) || PRESETS[0])[2], hair: q.get('hair') || 'A' }; host.look(l); } fits.start(l);
}
// ---------------------------------------------------------------- 공부 타이머와 말 걸기
const clock = document.querySelector('#clock'), task = { on: '', until: 0, min: 0 }; let shownClock = '', chatIn = rand(600, 1500), busyFor = 0, greeted = false, petTalk = 0;
function timer(min) {                                      // min: 공부할 시간(분), 0이면 그만
  if (!min) { if (task.on) { const was = task.on; task.on = ''; if (was === 'study') { rest(5); say('여기까지 할게'); } } return; }
  task.on = 'study'; task.min = min; task.until = Date.now() + min * 6e4; if (asleep) doze(false); if (mode === 'fly') host.land(); picker(false); say(`${min}분 동안 같이 집중하자!`); if (play) { pending = 'study'; leaveRoom(); } else if (!up3()) desk(rand(240, 420), win.perch ? undefined : 'study');
}
function ticking(dt) {
  if (task.on && Date.now() >= task.until) {
    if (task.on === 'study') { task.on = 'rest'; task.until = Date.now() + 5 * 6e4; say(`${task.min}분 끝! 수고했어.\n5분만 쉬자`, 45); if (!busy()) { yawn(); face('happy', 6); } } else { task.on = ''; say('쉬는 시간 끝!\n한 번 더 할까?', 45); face('smile', 5); }
  }
  let s = ''; if (task.on) { const n = Math.max(0, Math.ceil((task.until - Date.now()) / 1000)); s = `${task.on === 'rest' ? '휴식 ' : ''}${Math.floor(n / 60)}:${String(n % 60).padStart(2, '0')}`; } if (s !== shownClock) { shownClock = s; if (s) clock.textContent = s; clock.classList.toggle('rest', task.on === 'rest'); } clock.classList.toggle('on', !!s && !bubble.classList.contains('on') && !fit.classList.contains('on'));
  busyFor = win.idle > 300 ? 0 : busyFor + dt; petTalk -= dt; if (!win.talk || task.on || asleep || busy() || win.dress || talkLeft > 0) return;
  if (!greeted) { greeted = true; return say(hello(), 6); } if (busyFor > 3600) { busyFor = 0; chatIn = rand(1200, 2400); say(pick(REST), 12); if (mode === 'idle') yawn(); return; }
  if (win.idle < 60 && (chatIn -= dt) <= 0) { chatIn = rand(1200, 2400); say(chat(), 7); }
}
// 음악 모드: 악기, 그루브, 춤만 돌아가며 한다.  같은 것을 잇달아 하지 않고, 창에 앉아 있으면 앉아서 할 수 있는 것만 고른다
let lastTune = '', wasBand = false; function band() {
  const I = [piano, guitar, ocarina, recorder, electric, harp, baton], L = win.perch ? I : [...I, sway, sway, sway, dance, dance], f = pick(L.filter(f => f.name !== lastTune)); lastTune = f.name; azT = 0; f(rand(30, 50));
}
const dance = () => { const d = pick(DANCES); act(d, lengthOf(d) * 3); face('happy', 8); };
function next() {
  if (win.dress) { if (mode !== 'idle') return rest(5); left = 3; return; }          // 옷장이 열려 있으면 얌전히 서 있는다
  if (task.on === 'study') return desk(rand(240, 420));
  if (win.band) return band();
  if (music.on && win.auto && courier() && Math.random() < .35) return pad(rand(15, 25));
  if (music.on && win.auto) { const r = Math.random(); if (win.perch) return r < .50 ? act('sitE', rand(25, 45)) : r < .70 && Math.max(...win.gap || [9]) > .55 ? prone(rand(25, 45)) : jam(rand(25, 40)); if (r < .55) return sway(rand(30, 50)); if (r < .82) return jam(rand(25, 40)); const d = pick(DANCES); act(d, lengthOf(d) * 3); return face('happy', 8); }
  if (mode !== 'idle') return (desky(state.pose) || /^(guitar|piano|ocarina|recorder|electric|harp|baton|phone)$/.test(kindOf(state.pose) || '')) && win.auto && Math.random() < .3 ? yawn() : rest(rand(6, 16));          // 한참 앉아 있었으면 가끔 기지개를 켠다
  if (!win.auto) { left = 5; return; }
  if (magical() && Math.random() < .36) return win.pin || Math.random() < .5 ? spell(9.4) : (left = 8, fly(rand(18, 32)));
  if (SIGN[fits.look.outer] && Math.random() < .30) return sign(SIGN[fits.look.outer], { star: 10.2, scan: 13.6, charm: 10.1 }[SIGN[fits.look.outer]]);
  if (Math.random() < hungry()) return eat();
  const r = Math.random(), dir = win.edge ? -win.edge : pick([-1, 1]);
  if (win.perch && Math.random() < .24) return fish(rand(45, 80));
  if (!win.perch && Math.random() < .05) return goRoom();
  if (!win.perch && fac && win.fac && Math.random() < (boss() ? .25 : .06)) return goJob(patrol());
  if (win.perch) { if (r < .22 && !win.pin) host.down(); else if (r < .36) phone(rand(10, 20)); else if (r < .50) jam(rand(20, 35)); else if (r < .64) desk(rand(25, 50)); else if (r < .82 && Math.max(...win.gap || [9]) > .55) prone(rand(25, 50)); else { face(pick(['smile', 'relaxed', 'shy', 'smug']), 4); left = rand(6, 14); } return; }
  if (Math.random() < .10) return desk(rand(30, 60));
  if (r < .34) act('walk', rand(3, 9), dir);
  else if (r < .40) act('run_loop', rand(1.5, 3), dir);
  else if (r < .52) { left = rand(5, 9); host.climb(); }
  else if (r < .63) phone(rand(10, 20));
  else if (r < .71) jam(rand(20, 35));
  else if (r < .81) { const p = pick(RESTS); if (p === 'yawn') yawn(); else act(p, p === 'crouchK' ? rand(12, 25) : rand(4, 8)); }
  else if (r < .89) { const g = pick(fits.look.hat === 'none' ? GESTURES : GESTURES.filter(g => g !== 'd_heart')); act(g, lengthOf(g)); face('smile', 4); }
  else if (r < .93) { const d = pick(DANCES); act(d, lengthOf(d) * 2); face('happy', 8); }
  else { face(pick(['smile', 'relaxed', 'deadpan', 'shy']), 4); left = rand(4, 9); }
}
let waiting = 0; const KEEP = /^(guitar|piano|ocarina|recorder|electric|harp|baton|book|laptop|study|pad|phone|prone|fish|burger|crouch)$/;          // 노래가 나와도 멈추지 않고 그대로 박자만 타는 일
function doze(on, here) { if (play) { if (!on) leaveRoom(); else if (!bye) nap = true; return; } if (on && !here && !win.perch && !win.dress) return goRoom('nap'); asleep = on; if (on) { act(win.perch ? 'sleepS' : 'sleepK', 1e9); face('blink', 1e9); } else { yawn(); face('surprised', .5); if (win.talk) say(pick(['하아암… 잘 잤다', '으으으~ 찌뿌둥해', '어? 나 안 잤어!']), 3); } }

host.on('state', s => { win = s; });
function hearts(x, y, s) { const e = document.createElement('i'); e.textContent = '♥'; e.style.cssText = `left:${x + rand(-34, 34) * s}px;top:${y - rand(14, 34) * s}px;font-size:${rand(3, 5)}vh;color:${pick(['#ff7d9c', '#ff9db4', '#f4607f'])};text-shadow:0 0 3px #fff;--dx:${rand(-14, 14) * s}px;--dy:${-44 * s}px;animation-duration:1.2s`; pop.append(e); setTimeout(() => e.remove(), 1250); }
host.on('poke', () => {
  if (top.overRider(win.cx, win.cy, innerHeight / VIEW.h)) { top.hop(); face('laugh', 2.5); return; }
  if (mode === 'fly') return face(pick(['laugh', 'happy', 'winkLeft']), 3); if (play) { if (asleep) { leaveRoom(); return; } if (!room.on) { if (win.talk) say(state.pose === 'fixK' ? pick(['잠깐, 나사 조이는 중!', '거기 스패너 좀… 아, 여기 있네']) : pick(['지금 바빠!', '공장장은 쉴 틈이 없어']), 2.5); return face(pick(['smile', 'winkLeft']), 2); } if (win.talk) say(pick(['내 방 어때?', '노크는 했어?', '편하게 있어~', '어항 봤어? 내가 다 낚은 거야']), 3); return state.pose === 'burgerS' ? 0 : face(pick(['smile', 'happy', 'shy']), 2.5); }
  if (asleep) return doze(false); const k = kindOf(state.pose); if (k === 'fish') { if (win.talk) say(pick(['쉿! 물고기 도망가', '오늘은 큰 거 낚을 거야', '…입질이 안 오네']), 3); return; }
  if (k === 'burger') return say(pick(['한 입 줄까?', '…왜, 먹고 싶어?', '우물우물…', '이거 진짜 맛있어']), 3);
  if (k === 'phone') { win.perch ? rest(rand(5, 9)) : act('behind', 3.5); return face('surprised', 2); }          // 폰 보다가 들키면 뒤로 숨긴다
  if (talkLeft > 8 && task.on !== 'study') { talkLeft = 0; return face('smile', 2); } if (task.on === 'study') { const n = Math.ceil((task.until - Date.now()) / 6e4); say(`${n}분 남았어. ${pick(['집중!', '조금만 더!', '잘하고 있어'])}`, 3); return face('smile', 3); }          // 오래 떠 있는 말풍선은 눌러서 닫는다
  face(pick(SMILES), 3); const open = !fit.classList.contains('on'); picker(open); if (/^(guitar|piano|ocarina|recorder|electric|harp|baton)$/.test(k) || desky(state.pose) || win.perch) return; if (open) rest(8); else if (Math.random() < .6) { const g = pick(GESTURES); act(g, lengthOf(g)); }
});
// ---------------------------------------------------------------- 옷 고르기
const fit = document.querySelector('#fit'), pop = document.querySelector('#pop'); let fitLeft = 0, spin = 0, change = null, twirl = false, fitHover = false;
fit.append(...PRESETS.map(([id, name]) => { const b = document.createElement('button'), i = document.createElement('img'); b.type = 'button'; b.dataset.id = id; i.src = `ui/${id}.png`; i.alt = ''; b.append(i, name); return b; }));
{ const b = document.createElement('button'); b.type = 'button'; b.dataset.id = 'wardrobe'; b.innerHTML = '<svg viewBox="0 0 48 48" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"><path d="M19 13a5 5 0 1 1 7 4.6c-1.4.6-2 1.4-2 3.4L43 33.5a2.5 2.5 0 0 1-1.5 4.5h-35A2.5 2.5 0 0 1 5 33.5L24 21"/></svg>'; b.append('옷장'); fit.append(b); }
function fitIn(zy) {          // 머리 위에 뜨는 것들이 창이나 모니터 위쪽에서 잘리지 않게, 넘치는 만큼 내린다
  const over = Math.max(0, (screen.availTop || 0) - screenY) + 6; for (const e of [fit, bubble, clock]) { if (!e.classList.contains('on')) continue; const v = Math.max(0, Math.round(zy + innerHeight * .032 + e.offsetHeight + over - innerHeight)) + 'px'; if (e.style.marginBottom !== '-' + v) e.style.marginBottom = '-' + v; }
}
const mark = id => { for (const b of fit.children) b.setAttribute('aria-pressed', b.dataset.id === id); };
function picker(on) { fitLeft = on ? 7 : 0; fit.classList.toggle('on', on); mark(presetOf(fits.look)); }
function dressUp(l) {                                      // 많이 바뀌면 한 바퀴 돌면서, 조금 바뀌면 그 자리에서 갈아입는다
  l = clean(l); const old = change2 || change || fits.look, n = Object.keys(l).filter(k => l[k] !== old[k]).length; if (!n) return; mark(presetOf(l)); if (room.on) { change2 = l; return; } if (asleep) doze(false);
  if (win.talk && OUTFIT[presetOf(l)] && !win.dress && Math.random() < .5) say(OUTFIT[presetOf(l)], 3.5); if (change) { change = l; return; } change = l; twirl = n > 2 && !play && !win.perch && mode !== 'walk' && mode !== 'fly'; if (twirl) { rest(6); spin = 1; } else spin = .5; if (n > 2) face('happy', 3); else if (faceLeft <= 0) face('smile', 2);
}
const choose = id => host.look(id === 'random' ? random(fits.look) : { ...PRESETS.find(p => p[0] === id)[2], ...keep(change || fits.look) });          // main.js가 저장하고 'do'로 돌려보낸다
function changing(dt) {
  if (fitLeft > 0 && !fitHover && (fitLeft -= dt) <= 0) picker(false); if (!change && spin <= 0) return 0;
  spin = Math.max(0, spin - dt / .95); if (change && spin <= .5) { wear(change); change = null; pop.append(...Array.from({ length: 9 }, (_, i) => { const e = document.createElement('i'), a = i / 9 * 6.28; e.textContent = '✦'; e.style.cssText = `left:${46 + 12 * Math.cos(a)}%;bottom:calc(var(--zy) * ${.5 + .28 * Math.sin(a)});--dx:${50 * Math.cos(a)}px;--dy:${-60 * Math.sin(a)}px;animation-delay:${i % 3 * .07}s`; return e; })); { const old = [...pop.children]; setTimeout(() => old.forEach(e => e.remove()), 1200); } }
  if (!twirl) return 0; const k = 1 - spin; return 2 * Math.PI * k * k * (3 - 2 * k);
}
let dust = 0, peek = 0; const at3 = new THREE.Vector3();
function sparkle(dt) {                                     // 지팡이 끝에서 떨어지는 별.  앞으로 뻗을 때 크게 터진다
  const ride = mode === 'fly' && broom.on; if (!wand.on && !ride || (dust -= dt) > 0) return; dust = wand.burst && !ride ? .02 : ride ? .05 : .09; at3.copy(ride ? broom.tip : wand.tip).project(camera); const e = document.createElement('i'), a = Math.random() * 6.28, r = wand.burst ? rand(50, 130) : rand(8, 26), s = innerHeight / 480;
  e.textContent = pick(['✦', '✧', '⋆']); e.style.cssText = `left:${(at3.x + 1) * 50}%;top:${(1 - at3.y) * 50}%;margin:-2.5vh 0 0 -1.6vh;font-size:${rand(2, wand.burst ? 5 : 3.4)}vh;color:${pick(['#ffe27a', '#fff6cf', '#a9d4ff', '#e6b8ff'])};--dx:${(Math.cos(a) * r - (ride ? 46 * broom.dir : 0)) * s}px;--dy:${(Math.sin(a) * r + (wand.burst && !ride ? 0 : 22)) * s}px`; pop.append(e); setTimeout(() => e.remove(), 850);
}
fit.addEventListener('click', e => { const b = e.target.closest('button'); if (!b) return; if (b.dataset.id === 'wardrobe') { host.wardrobe(); picker(false); } else { choose(b.dataset.id); fitLeft = 2.5; } });
const overFit = (x, y) => { if (!fit.classList.contains('on')) return false; const r = fit.getBoundingClientRect(); return x >= r.left && x <= r.right && y >= r.top && y <= r.bottom + 4; };

let stroke = 0, petting = 0, hx = 0, hy = 0, heart = 0;
function pet(dt, px) {                                     // 머리 위에서 마우스를 문지르면 쓰다듬는 것으로 본다
  api.bones.Head.getWorldPosition(at3); at3.y += .14; at3.project(camera); const x = (at3.x + 1) / 2 * innerWidth, y = (1 - at3.y) / 2 * innerHeight, d = Math.hypot(win.cx - hx, win.cy - hy), on = !win.pressed && !fitHover && Math.hypot(win.cx - x, win.cy - y) < px * .17; hx = win.cx; hy = win.cy;
  stroke = stroke * Math.exp(-dt / .7) + (on && d < px * .3 ? d / px : 0); const was = petting; petting = up3() ? 0 : petting ? +(stroke > .05) : +(stroke > .32); look.pet = petting; look.side = THREE.MathUtils.clamp((win.cx - x) / (px * .1), -1, 1);
  if (petting && !was) { if (mode === 'walk') rest(6); picker(false); if (!asleep) face('shy', 1e9); heart = 0; } else if (!petting && was) { if (!asleep) { face('smile', 2.5); if (win.talk && petTalk <= 0 && !task.on) { petTalk = 40; say(pick(PET), 2.5); } } if (mode === 'idle') left = Math.max(left, 3); }
  if (petting && (heart -= dt) <= 0) { heart = .42; hearts(x, y, innerHeight / 480); }
}
const busy = () => up3() || inRoom(), up3 = () => win.held || win.air || mode === 'fly';
function perform(pose) {
  if (play) { if (pose === 'leave') return leaveRoom(); if (/^room/.test(pose)) return; pending = pose; return leaveRoom(); } if (pose === 'leave') return;
  if (/^room/.test(pose) && !win.perch && mode !== 'fly') return goRoom(pose.slice(5)); if (pose === 'fish') { if (win.perch) return fish(150); pending = 'fish'; waiting = 8; if (host.climb(), win.talk) say('낚시하기 좋은 창을 찾아볼게', 2.5); return; }
  if (pose === 'factory' && !win.perch && mode !== 'fly') { if (!fac || !win.fac) return; return goJob(fac.broken >= 0 ? repairing() : patrol()); } if (pose === 'broom') return fly(40); if (mode === 'fly') { pending = pose; return host.land(); }
  if (pose === 'prone') { if (win.perch) return prone(120); pending = 'prone'; waiting = 8; if (host.climb(), win.talk) say('엎드리기 좋은 창을 찾아볼게', 2.5); return; } if (pose === 'yawn') return yawn(); if (pose === 'piano') return piano(90); if (pose === 'ocarina') return ocarina(90); if (pose === 'recorder') return recorder(90); if (pose === 'electric') return electric(90); if (pose === 'harp') return harp(90); if (pose === 'baton') return baton(90); if (pose === 'guitar') return guitar(60); if (pose === 'groove' && !win.perch) return sway(60); if (pose === 'phone') return act(win.perch ? 'phoneS' : 'phone', 30); if (pose === 'pad') return pad(30); if (pose === 'burger') { if (win.talk) say('잘 먹겠습니다!', 2.5); return eat(2); } if (DESK[pose]) return desk(90, pose); if (pose === 'spell') return spell(16); if (SAY[pose]) return sign(pose, { star: 20.6, scan: 20.6, charm: 20.5 }[pose]); if (pose === 'sleep') return doze(true, true); if (pose === 'climb') return host.climb(); if (pose === 'idle') return rest(8);
  if (win.perch) { pending = pose; return host.down(); }          // 서서 하는 동작은 내려가서 한다
  /^(walk|run_loop)$/.test(pose) ? act(pose, 6, win.edge ? -win.edge : pick([-1, 1])) : act(pose, /^(crouchK|kneel)$/.test(pose) ? 90 : api.clips[pose].loop ? 30 : 20);
}
host.on('do', ({ pose, expr, look, preset, part, wake, snap, timer: min }) => { if (min !== undefined) return timer(min); if (snap) wantShot = true; if (wake && presetOf(fits.look) === 'pajama') host.look({ ...wake, ...keep(fits.look) }); if (look) dressUp(look); if (preset) choose(preset); if (part) host.look({ ...fits.look, ...part }); if (asleep && (pose || expr !== undefined)) doze(false); if (expr !== undefined) face(expr, 8); if (pose) perform(pose); });
host.on('hear', on => listen(on));

canvas.addEventListener('mousedown', e => { if (e.button === 0) host.press(true); });
addEventListener('mouseup', e => { if (e.button === 0) host.press(false); });
addEventListener('mousemove', e => { if (!(e.buttons & 1) && win.pressed) host.press(false); });
addEventListener('wheel', e => { if (e.ctrlKey) { e.preventDefault(); host.size(e.deltaY < 0 ? 1 : -1); } }, { passive: false });
addEventListener('contextmenu', e => { e.preventDefault(); host.menu(); });

api.before = dt => {
  if (!ready) { props.broom = makeBroom(); makeDesk(); makePiano(); makeWind(); makeStage(); props.pad = makePad(); props.burger = makeBurger(); makeRod(); makeTools(); makeFx(); setup(); hang(); makeLie(); makeProne(); makePhones(); ready = true; host.dex(); startLook(); prepare().catch(e => console.error('옷을 불러오지 못함: ' + e)); }
  acting(dt); const up = win.held || win.air; headphones(music.on && win.hear !== false && !up, dt, fits.look.hat !== 'none');
  if (win.fly && !up) { if (mode !== 'fly') { picker(false); asleep = false; host.walk(0); api.pose('broom'); mode = 'fly'; face('happy', 5); } broom.dir = win.fly; azT = -win.fly * .55; going = 0; broom.on = true; } else { broom.on = false; if (mode === 'fly' && !up) rest(rand(4, 8)); } api.wind.set(broom.on ? -broom.dir * 1.1 : -.34 * wind.breeze * (1 + .5 * Math.sin(performance.now() / 900)), broom.on ? .25 : .05 * wind.breeze, broom.on ? -.35 : 0);
  if (up && !wasUp) { picker(false); asleep = false; act('air', 1e9); face(win.hop ? 'smile' : 'surprised', win.hop ? 2 : 1.6); if (win.held) motion.py = THREE.MathUtils.clamp((innerHeight - win.cy) / innerHeight * VIEW.h - VIEW.foot, .7, 1.4); }
  if (up) {
    motion.vx = win.vx; motion.vy = win.vy; const h = win.hop; motion.phase = win.held ? 'held' : h?.wait ? 'ready' : win.vy < 0 ? 'up' : 'fall'; if (!win.held && !h && win.vy > 3) face('surprised', .5);
    if (h?.sit && h.k > .66) { if (state.pose !== 'sitE') act('sitE', 1e9); motion.phase = ''; } else { if (state.pose !== 'air') act('air', 1e9); azT = h ? -h.dir * .75 : 0; } if (!win.held) motion.hit = Math.max(0, win.vy);          // 앉을 자리에 닿기 전에 미리 앉는 자세를 잡는다
    const c = THREE.MathUtils.clamp; api.wind.set(c(-win.vx * .16, -1.3, 1.3), c(win.vy * .10, -.3, .55), -c(win.vy * .10, 0, .55));
  } else if (motion.phase !== 'land' || state.pose !== 'air') motion.phase = '';
  if (!up && wasUp) { if (win.perch) { rest(rand(6, 12)); face('smile', 3); if (win.pin && pinned !== 1 && win.talk && !task.on) say('여기 앉아 있을게', 3); pinned = +win.pin; } else { act('air', .55); motion.phase = 'land'; if (motion.hit > 4) face('squint', .9); } }
  else if (!up && mode !== 'fly') {
    if (win.idle > DOZE && !music.on && !win.band && win.auto && (!asleep || play && !nap) && task.on !== 'study') doze(true); else if ((asleep || nap) && win.idle < 2 && dozed) doze(false); dozed = win.idle > DOZE;
    if (!!win.band !== wasBand && !play && !win.dress && task.on !== 'study') { wasBand = !!win.band; if (asleep) doze(false); if (wasBand) { if (win.talk) say(pick(['음악 모드 시작!', '오늘은 연주회야~']), 3); next(); } else rest(rand(3, 6)); }
    if (music.on !== wasOn) { wasOn = music.on; if (!play && !win.band && win.auto && !asleep && !win.dress && task.on !== 'study') { if (wasOn && (mode !== 'act' || !KEEP.test(kindOf(state.pose) || ''))) { mode = 'act'; next(); } else if (!wasOn && mode === 'act' && !KEEP.test((kindOf(state.pose) || '').replace(/guitar|piano|ocarina|recorder|electric|harp|baton/, ''))) rest(rand(3, 6)); } }
    if (waiting > 0 && (waiting -= dt) <= 0 && /^(fish|prone)$/.test(pending)) { pending = null; if (win.talk) say('앉을 만한 창이 없네…', 3); } if (/^(fish|prone)$/.test(pending)) { if (win.perch) { const p = pending; pending = null; waiting = 0; p === 'fish' ? fish(150) : prone(120); } } else if (pending && !win.perch && mode === 'idle') { const p = pending; pending = null; perform(p); }
    watchFactory(dt); if (mode === 'walk' && win.dress) rest(5); else if (mode === 'walk' && win.edge && Math.sign(-azT) === win.edge) rest(rand(3, 8)); else if (!asleep && (left -= dt) <= 0) next();
  }
  if (win.held) pinned = talkLeft = 0; document.body.classList.toggle('zz', asleep && !play); { const s = fits.look.hat === 'santa'; document.body.classList.toggle('snow', s); snowdrift(s && win.perch && /S$|E$/.test(state.pose)); }
  wasUp = up; if (faceLeft > 0 && (faceLeft -= dt) <= 0) face('');
  az = THREE.MathUtils.damp(az, azT, 5, dt); sparkle(dt); const turn = changing(dt), view = az + turn; api.fps = asleep || win.low ? 60 : 400;          // 모니터 주사율 그대로.  졸 때와 배터리로 돌 때만 60
  // 카메라: 크기는 늘 같고, 걸을 때는 카메라가 옆으로 돌아 옆모습이 된다
  const d = VIEW.h / 2 / Math.tan(camera.fov * Math.PI / 360), el = .05, y = VIEW.h / 2 - VIEW.foot;
  peek = THREE.MathUtils.damp(peek, THREE.MathUtils.clamp((win.cx / innerWidth - .5) * -.16, -.10, .10), 4, dt); if (!placeRoom(dt, view, peek, d, el, y)) {
  ctl.target.set(0, y, 0); camera.position.set(Math.sin(view) * Math.cos(el) * d, y + Math.sin(el) * d, Math.cos(view) * Math.cos(el) * d); camera.lookAt(ctl.target); }
  // 시선: 마우스 커서
  const px = innerHeight / VIEW.h, sit = state.pose === 'proneF' ? .53 : /S$|E$|^broom$/.test(state.pose) ? .37 : /^(crouch|fix)K$/.test(state.pose) ? .50 : /K$/.test(state.pose) ? .67 : 0, lift = fits.look.hat === 'wizard' ? .24 : top.height() + ({ starhat: .24, foxmask: .06, scout: .05, santa: .10, night: .10, pom: .12, bunny: .16, bear: .06 }[fits.look.hat] || 0); { const zy = (VIEW.foot + 1.5 - sit + lift) * px; document.body.style.setProperty('--zy', zy + 'px'); fitIn(zy); } const dx = (win.cx - innerWidth / 2) / px, dy = (innerHeight - (VIEW.foot + 1.4 - sit) * px - win.cy) / px;
  seat.view = view; livePiano(dt); liveWind(dt, view); liveStage(dt, view); liveSky({ dt, on: fits.look.outer === 'star', pick: fits.look.skyC, hour: api.hour, view, pose: state.pose, sit: win.perch, sleep: asleep }); liveFx({ dt, outer: fits.look.outer, pose: state.pose, view, sleep: asleep, sit: win.perch, vy: up ? win.vy : 0, music: music.on });
  fits.settle(); liveHat({ kind: fits.look.hat, dt, sleep: asleep, vy: up ? win.vy : 0, jump: up, pace: PACE(state.pose), music: music.on });
  glow(dt, { mesh: fits.neon.mesh, sleep: asleep, sit: win.perch, music: music.on, phones: music.on && win.hear !== false && !up }); top.live({ dt, view, hat: fits.look.hat, sleep: asleep, vy: up ? win.vy : 0, side: Math.atan2(dx, 1) - az, pace: PACE(state.pose) }); pet(dt, px); ticking(dt); if (talkLeft > 0) talkLeft -= dt; bubble.classList.toggle('on', talkLeft > 0 && !fit.classList.contains('on') && !up);
  const a = az + Math.atan2(dx, 1.2), e = Math.atan2(dy, 1.5), k = 1 - THREE.MathUtils.smoothstep(Math.abs(a), 1.5, 2.4);
  look.tx = THREE.MathUtils.clamp(a, -.95, .95) * k; look.ty = -THREE.MathUtils.clamp(e, -.5, .5) * k; desky(state.pose) || kindOf(state.pose) === 'piano' && !keys.up ? api.setLook(0, .22) : api.setLook(THREE.MathUtils.clamp(a, -.95, .95) * k, -THREE.MathUtils.clamp(e, -.5, .5) * k);
};
function snapshot() {                                       // 옷장의 '내 코디'에 쓸 작은 그림
  wantShot = false; const px = canvas.height / VIEW.h, h = 1.80 * px, w = h / 2, o = Object.assign(document.createElement('canvas'), { width: 130, height: 260 }), c = o.getContext('2d'); c.imageSmoothingQuality = 'high'; c.drawImage(canvas, canvas.width / 2 - w / 2, canvas.height - (VIEW.foot + 1.76) * px, w, h, 0, 0, 130, 260); host.shot(o.toDataURL('image/png'));
}
{ const box = document.querySelector('#snow'); for (let i = 0; i < 30; i++) { const e = document.createElement('i'), s = rand(.7, 1.7); e.style.cssText = `left:${rand(0, 100)}%;width:${s}vh;height:${s}vh;opacity:${rand(.6, 1)};--dx:${rand(-9, 9)}vh;animation-duration:${rand(5, 11)}s;animation-delay:${-rand(0, 11)}s`; box.append(e); } }
const gl = canvas.getContext('webgl2'), pix = new Uint8Array(4);
api.after = () => {                                        // 커서 밑이 캐릭터일 때만 클릭을 받고, 빈 곳은 뒤 창으로 통과시킨다
  host.frame(); if (wantShot && !change && spin <= 0) snapshot(); if (win.pressed) return; let on = false; const s = canvas.width / innerWidth;
  fitHover = overFit(win.cx, win.cy); if (fitHover) on = true; else if (win.cx >= 0 && win.cy >= 0 && win.cx < innerWidth && win.cy < innerHeight) { gl.readPixels(Math.floor(win.cx * s), Math.floor(canvas.height - 1 - win.cy * s), 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, pix); on = pix[3] > 128; }
  if (on !== solid) host.solid(solid = on);
};
window.mascot = { get fac() { return fac; }, goJob, patrol, goRoom, leaveRoom, closeRoom, room, fishing, get playing() { return !!play; }, say, top, timer, task, desk, next, get talking() { return talkLeft; }, set busyFor(v) { busyFor = v; }, set chatIn(v) { chatIn = v; }, fly, get petting() { return petting; }, listen, fits, picker, overFit, dressUp, choose, act, face, music, perform, doze, get win() { return win; }, get mode() { return mode; } };
