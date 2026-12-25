const { app, BrowserWindow, Menu, Tray, ipcMain, nativeImage, net, powerMonitor, protocol, screen, session } = require('electron');
const fs = require('fs'), path = require('path'), { pathToFileURL } = require('url');
if (!app.requestSingleInstanceLock()) app.exit();
protocol.registerSchemesAsPrivileged([{ scheme: 'sua', privileges: { standard: true, secure: true, supportFetchAPI: true, stream: true } }]);

let w32 = null; try { w32 = require('./win32'); } catch (e) { console.error('창 인식을 쓸 수 없음', e); }
const SEAT = .4128;                                        // 앉은 면의 높이(m). viewer/acts.js와 같다
const VIEW = { h: 2.1, w: 1.8, foot: .07 };                // 창에 담기는 범위(m). preload.js와 같아야 한다
const SIZES = [['작게', 320], ['보통', 480], ['크게', 680], ['아주 크게', 900]];
const DO = { '연주': [['기타', 'guitar'], ['일렉기타', 'electric'], ['피아노', 'piano'], ['하프', 'harp'], ['오카리나', 'ocarina'], ['리코더', 'recorder'], ['지휘', 'baton']], '놀기': [['폰 보기', 'phone'], ['홀로그램 단말기', 'pad'], ['햄버거 먹기', 'burger'], ['창틀 낚시', 'fish'], ['책 읽기', 'read'], ['노트북 하기', 'laptop'], ['공부하기', 'study'], ['마법 쓰기', 'spell'], ['별 부르기', 'star'], ['유적 스캔', 'scan'], ['부적 던지기', 'charm'], ['빗자루 타기', 'broom'], ['졸기', 'sleep'], ['창에 걸터앉기', 'climb'], ['창틀에 엎드리기', 'prone']], '수아 방': [['방에 들어가기', 'room'], ['방에서 낮잠', 'room:sleep'], ['어항 보기', 'room:fish'], ['랜덤으로 갈아입기', 'room:dress'], ['방에서 나오기', 'leave']], '걷기·달리기': [['걷기', 'walk'], ['달리기', 'run_loop']], '춤': [['그루브 타기', 'groove'], ['춤 1', 'dance1'], ['춤 2', 'dance2'], ['춤 3', 'dance3']], '포즈': [['서 있기', 'idle'], ['브이', 'd_vsign'], ['머리 위 하트', 'd_heart'], ['냥 포즈', 'd_paw'], ['하늘 콕', 'd_point'], ['크로스 스텝', 'd_cross'], ['한 발 턴', 'd_turn'], ['응원 점프', 'd_cheer'], ['손 허리', 'hips'], ['팔짱', 'crossed'], ['뒷짐', 'behind'], ['기지개', 'yawn'], ['옆구리 늘리기', 'stretch'], ['쪼그려 앉기', 'crouchK'], ['무릎 꿇고 앉기', 'kneel']] };
const FACES = [['기본', ''], ['미소', 'smile'], ['활짝', 'laugh'], ['부끄러움', 'shy'], ['우쭐', 'smug'], ['삐짐', 'pout'], ['시큰둥', 'deadpan'], ['놀람', 'surprised'], ['윙크', 'winkLeft']];
const file = () => path.join(app.getPath('userData'), 'mascot.json');
const cfg = { size: 480, look: null, auto: true, band: false, gravity: true, top: true, hear: true, night: true, day: null, slept: '', talk: true, fac: { on: true, at: 'left', n: 0, style: 'heavy' }, x: null, y: null };
const speed = { x: 0, y: 0 }; let home = null, back = 0, dropped = false;                                  // home: 사용자가 직접 앉혀 둔 창과 자리.  가려지거나 최소화되면 내려왔다가 다시 보이면 돌아간다
let win, tray, ward = null, dex = null, fac = null, facNow = null, facTold = '', facHit = false, x = 0, y = 0, vy = 0, walk = 0, press = null, held = false, shown = '', last = 0, perch = null, hop = null, flight = null, self = 0, falling = false, catching = false, idle = 0, low = false, gap = [9, 9]; const seen = {};
const mineFile = () => path.join(app.getPath('userData'), 'mine.json'); let mine = [], naming = null;
const saveMine = () => { try { fs.writeFileSync(mineFile(), JSON.stringify(mine)); } catch (e) { console.error(e); } if (ward) ward.webContents.send('mine', mine); };
const save = () => { try { fs.writeFileSync(file(), JSON.stringify({ ...cfg, x, y })); } catch (e) { console.error(e); } };
const send = (n, v) => { if (win && !win.isDestroyed()) win.webContents.send(n, v); };
const box = () => { const h = cfg.size, w = Math.round(h * VIEW.w / VIEW.h); return { x: Math.round(x - w / 2), y: Math.round(y - h * (1 - VIEW.foot / VIEW.h)), width: w, height: h }; };
const area = () => screen.getDisplayNearestPoint({ x: Math.round(x), y: Math.round(y - 2) }).workArea;

const px = m => m * cfg.size / VIEW.h, fits = (r, a) => !r.zoomed && !r.tool && r.width > px(.6) && r.y - px(.8) > a.y && r.y < a.y + a.height - px(.25);
const spot = p => { const r = w32.rect(p.h); if (!r || !fits(r, screen.getDisplayMatching(r).workArea)) return null; return { x: r.x + Math.max(px(.25), Math.min(r.width - px(.25), p.off)), y: r.y + px(SEAT), l: p.off, r: r.width - p.off }; };
function sit(r) { perch = { h: r.h, off: x - r.x }; if (dropped) home = { ...perch }; dropped = false; vy = 0; falling = catching = false; }
function caught(from) {                                    // 떨어지는 동안 앉은 면이 창 윗변을 지나면 거기 앉는다
  if (!w32) return false; const L = w32.list(), s0 = from - px(SEAT), s1 = y - px(SEAT); const r = L.find(r => r.y >= s0 - 1 && r.y <= s1 + 1 && x > r.x + px(.2) && x < r.x + r.width - px(.2) && fits(r, area()) && w32.topAt(L, x, r.y + 4) === r); if (!r) return false; y = r.y + px(SEAT); sit(r); return true;
}
const leap = (o, wait = perch ? 0 : .28) => { hop = { x, y, t: 0, k: 0, vy: 0, wait, ...o }; perch = null; };
function arc(dt, to) {                                     // 포물선으로 뛴다: 같은 중력으로 올라갔다 내려온다.  아주 높거나 먼 곳은 시간만 조금 늘이거나 줄인다
  const dx = Math.abs(to.x - hop.x), G = px(11), top = Math.min(hop.y, to.y) - px(.20) - dx * .12, t1 = Math.sqrt(2 * (hop.y - top) / G), T = t1 + Math.sqrt(2 * (to.y - top) / G), s = T / Math.max(Math.min(1.1, dx / px(4)), Math.min(1.25, T));
  hop.t = Math.min(T, hop.t + dt * s); hop.k = hop.t / T; hop.vy = G * (hop.t - t1) * s / px(1); x = hop.x + (to.x - hop.x) * hop.k; y = top + G / 2 * (hop.t - t1) ** 2;
}
function place() {                                         // 끌어다 놓은 자리가 창 윗변 근처면 그 창에 앉힌다 (조금 빗나가도 된다)
  if (!w32) return false; const L = w32.list(), s = y - px(SEAT), a = area();
  for (const r of L) { const at = Math.max(r.x + px(.25), Math.min(r.x + r.width - px(.25), x)); if (Math.abs(at - x) > px(.5) || s < r.y - px(.15) || s > r.y + px(.35) || !fits(r, a) || w32.topAt(L, at, r.y + 4) !== r) continue; home = { h: r.h, off: at - r.x }; leap({ h: r.h, off: home.off }, 0); catching = falling = false; vy = 0; return true; } return false;
}
function comeBack() {                                      // 앉혀 둔 창이 다시 보이면 돌아간다
  if (!w32.alive(home.h)) { home = null; return; } const p = spot(home); back = p && w32.topAt(w32.list(), p.x, p.y - px(SEAT) + 4)?.h === home.h ? back + 1 : 0; if (back >= 2) { back = 0; leap({ h: home.h, off: home.off }); }
}
function climb() {
  if (!w32 || held || hop || falling || flight || home && !perch) return false; const L = w32.list(), a = area();
  for (const r of L) { if ((perch && r.h === perch.h) || !fits(r, a)) continue; let best = null; const tight = at => Math.max(at - r.x, r.x + r.width - at) < px(.8) ? 1e5 : 0; for (let i = 0; i <= 12; i++) { const at = r.x + px(.3) + (r.width - px(.6)) * i / 12; if (at > a.x + px(.3) && at < a.x + a.width - px(.3) && w32.topAt(L, at, r.y + 4) === r && (best === null || Math.abs(at - x) + tight(at) < Math.abs(best - x) + tight(best))) best = at; } if (best === null) continue; leap({ h: r.h, off: best - r.x }); home = null; return true; }
  return false;
}
function down() { home = null; if (!perch) return; const a = area(); leap({ to: { x: Math.max(a.x + px(.3), Math.min(a.x + a.width - px(.3), x + (Math.random() < .5 ? -1 : 1) * px(.35))), y: a.y + a.height } }); }

function fly(sec) { if (held || hop || flight) return; const v = Math.random() < .5 ? -1 : 1; perch = null; falling = catching = false; vy = 0; flight = { t: 0, sec, x, y, vx: 0, vy: 0, dir: v, to: null }; }
function soar(dt, a, lo, hi, ground) {                     // 빗자루: 갈 곳을 하나씩 정해 부드럽게 휘어 가고, 시간이 다 되면 바닥에 내려앉는다
  const f = flight, m = px(1), end = f.t > f.sec, L = lo + m * .5, H = hi - m * .5; f.t += dt;
  if (end && !f.end) { f.end = true; f.to = { x: Math.max(L, Math.min(H, f.x + f.dir * m * 1.2)), y: ground }; }
  else if (!end && (!f.to || Math.hypot(f.to.x - f.x, f.to.y - f.y) < m * .5)) { const right = f.to ? f.to.x < (L + H) / 2 : f.x < (L + H) / 2; f.to = { x: right ? H - Math.random() * (H - L) * .3 : L + Math.random() * (H - L) * .3, y: Math.max(a.y + m * 1.75, ground - m * .25 - Math.random() * (a.height - m * 2)) }; }
  const dx = f.to.x - f.x, dy = f.to.y - f.y, d = Math.hypot(dx, dy) || 1, v = m * (f.end ? Math.min(1.1, .25 + d / m) : 1.25), k = 1 - Math.exp(-dt * 1.6); f.vx += (dx / d * v - f.vx) * k; f.vy += (dy / d * v - f.vy) * k; f.x = Math.max(lo, Math.min(hi, f.x + f.vx * dt)); f.y = Math.min(ground, f.y + f.vy * dt);
  if (Math.abs(f.vx) > m * .18) f.dir = Math.sign(f.vx); x = f.x; y = Math.min(ground, f.y + Math.sin(f.t * 2.3) * m * .03); if (f.end && f.y > ground - 2) { y = ground; flight = null; }
}
function resize(step) { cfg.size = Math.round(Math.max(240, Math.min(1300, cfg.size * 1.05 ** step))); clearTimeout(resize.t); resize.t = setTimeout(() => set('size', cfg.size), 400); }
const boot = () => ({ path: process.execPath, args: app.isPackaged ? [] : [app.getAppPath()] });
function tick() {                                          // 창 위치: 들고 있으면 커서를 따라가고, 놓으면 떨어져서 다른 창이나 작업 표시줄 위에 내려앉는다
  if (!win || win.isDestroyed()) return;
  const now = performance.now(), dt = Math.min(.05, (now - last) / 1000), c = screen.getCursorScreenPoint(), every = (k, ms) => now - (seen[k] || 0) >= ms && (seen[k] = now, true); last = now; if (every('idle', 500)) { idle = powerMonitor.getSystemIdleTime(); low = powerMonitor.isOnBatteryPower(); }
  if (press && !held && Math.hypot(c.x - press.x, c.y - press.y) > 5) { held = true; perch = hop = flight = home = null; }
  const a = area(), m = cfg.size * .12, lo = a.x + m, hi = a.x + a.width - m, ground = a.y + a.height; let edge = 0, air = false; const x0 = x, y0 = y;
  if (held) { x = c.x - press.dx; y = c.y - press.dy; vy = 0; }
  else if (flight) soar(dt, a, lo, hi, ground);
  else if (hop) {
    const to = hop.to || spot(hop); if (!to) { hop = null; falling = true; air = true; }
    else { air = true; if (hop.wait > 0) hop.wait -= dt; else arc(dt, to); if (hop.k >= 1) { if (hop.h) { perch = { h: hop.h, off: hop.off }; air = false; } else air = false; hop = null; } }
  } else if (perch) {
    const p = spot(perch), hid = p && every('list', 200) && w32.topAt(w32.list(), p.x, p.y - px(SEAT) + 4)?.h !== perch.h; if (p && !hid) { x = p.x; y = p.y; gap = [p.l / px(1), p.r / px(1)]; } else { perch = null; falling = air = true; }          // 창이 닫히거나, 최소화되거나, 가려지면 떨어진다
  } else {
    if (y > ground) y = ground; const was = y; if (catching && caught(y - 25)) air = false;
    else if ((cfg.gravity || falling) && y < ground - .5) { vy += px(11) * dt; y = Math.min(ground, y + vy * dt); air = y < ground - .5; if (catching && caught(was)) air = false; } else { vy = 0; falling = catching = dropped = false; }
    if (home && !press && !air && !perch && !falling && every('home', 250)) comeBack();
    if (!press && !air && !perch) x += walk * px(1) * dt;
    if (!perch) x = Math.max(lo, Math.min(hi, x)); edge = x <= lo + 1 ? -1 : x >= hi - 1 ? 1 : 0;
  }
  const on = perch || hop?.h && hop.k > .5 && hop; const up = cfg.top || !!on; if (win.isAlwaysOnTop() !== up) win.setAlwaysOnTop(up); if (on && every('above', 30) && w32.above(on.h, self)) win.moveTop();          // 다리가 늘 그 창 앞으로 내려오게
  const ev = 1 - Math.exp(-dt * 30); if (dt > 0) { speed.x += ((x - x0) / dt / px(1) - speed.x) * ev; speed.y += ((y - y0) / dt / px(1) - speed.y) * ev; }
  if (fac) mindFactory(c, every); const b = box(), k = JSON.stringify(b); if (k !== shown) { shown = k; win.setBounds(b); }
  send('state', { cx: c.x - b.x, cy: c.y - b.y, held, air, vx: speed.x, vy: hop ? hop.vy : vy ? vy / px(1) : speed.y, hop: hop ? { k: hop.k, wait: hop.wait > 0, sit: !!hop.h, dir: Math.sign((hop.to ? hop.to.x : spot(hop)?.x ?? hop.x) - hop.x) } : null, edge, auto: cfg.auto, band: !!cfg.band, pressed: !!press, perch: !!perch, gap, pin: !!perch && home?.h === perch.h, idle, low, fly: flight ? flight.dir : 0, dress: !!ward, talk: cfg.talk, x, fac: !!facNow && a.x === home1().x && a.y === home1().y, over: ((a, r) => a.width < r * 2 ? 0 : Math.min(0, x - a.x - r) || Math.max(0, x - a.x - a.width + r))(area(), px(.9)) });
}
function release() { if (!press) return; const was = held; press = null; held = false; if (was) { if (!place()) catching = dropped = true; save(); } else send('poke'); }
function wardrobe() {                                      // 옷장 창: 캐릭터 옆, 자리가 있는 쪽에 연다
  if (ward) return ward.show(); const a = area(), b = box(), w = 512, h = Math.min(1060, a.height - 60), left = b.x - w + Math.round(b.width * .2);
  ward = new BrowserWindow({ width: w, height: h, x: left > a.x ? left : Math.min(a.x + a.width - w, b.x + Math.round(b.width * .8)), y: Math.max(a.y + 10, a.y + a.height - h - 20), title: '수아 옷장', icon: path.join(__dirname, 'icon.png'), resizable: true, minWidth: 380, minHeight: 420, maximizable: false, fullscreenable: false, backgroundColor: '#f4f4f2', webPreferences: { preload: path.join(__dirname, 'preload.js') } });
  ward.setMenu(null); ward.webContents.setWindowOpenHandler(() => ({ action: 'deny' })); ward.webContents.on('will-navigate', e => e.preventDefault()); ward.on('closed', () => { ward = null; }); ward.loadURL('sua://app/wardrobe.html?' + new URLSearchParams({ look: JSON.stringify(cfg.look || {}) }));
}
function openDex() {                                        // 낚시 도감 창
  if (dex) return dex.show(); const a = area(), w = 620, h = Math.min(820, a.height - 60); dex = new BrowserWindow({ width: w, height: h, x: Math.max(a.x + 10, Math.min(a.x + a.width - w - 10, Math.round(x - w - px(.7)))), y: Math.max(a.y + 10, a.y + a.height - h - 20), title: '낚시 도감', icon: path.join(__dirname, 'icon.png'), minWidth: 360, minHeight: 360, maximizable: false, fullscreenable: false, backgroundColor: '#eaf4f8', webPreferences: { preload: path.join(__dirname, 'preload.js') } });
  dex.setMenu(null); dex.webContents.setWindowOpenHandler(() => ({ action: 'deny' })); dex.webContents.on('will-navigate', e => e.preventDefault()); dex.on('closed', () => { dex = null; }); dex.loadURL('sua://app/dex.html');
}
const tellDex = () => { send('dex', cfg.catch || {}); if (dex) dex.webContents.send('dex', cfg.catch || {}); };
ipcMain.on('dex', tellDex); ipcMain.on('caught', (_, v) => { if (!v || !/^[a-z]{2,10}$/.test(v.id) || !(v.cm > 0 && v.cm < 999)) return; const c = cfg.catch ||= {}, o = c[v.id] ||= { n: 0, best: 0, first: new Date().toLocaleDateString('sv') }; o.n++; o.best = Math.max(o.best, v.cm); save(); tellDex(); });
// ---------------------------------------------------------------- 작업표시줄 공장: 화면 아래에 깔리는 창.  고장 난 기계 위에서만 마우스를 받는다
function factory() {
  if (!cfg.fac.on) { if (fac) fac.destroy(); fac = facNow = null; return send('fac', null); } if (fac) return;
  fac = new BrowserWindow({ width: 400, height: 200, show: false, transparent: true, frame: false, resizable: false, maximizable: false, minimizable: false, fullscreenable: false, focusable: false, hasShadow: false, skipTaskbar: true, alwaysOnTop: cfg.top, backgroundColor: '#00000000', title: '수아 공장', webPreferences: { preload: path.join(__dirname, 'preload.js'), backgroundThrottling: false } }); fac.id_ = Number(fac.getNativeWindowHandle().readBigUInt64LE());
  fac.setIgnoreMouseEvents(true); facHit = false; facTold = ''; fac.webContents.setWindowOpenHandler(() => ({ action: 'deny' })); fac.webContents.on('will-navigate', e => e.preventDefault()); fac.webContents.on('console-message', e => { if (e.level === 'error') console.log(e.level, e.message); }); fac.loadURL('sua://app/factory.html');
}
const home1 = () => screen.getPrimaryDisplay().workArea;
function lay() {                                           // 공장 창을 놓고, 기계가 화면 어디에 있는지 수아에게 알린다
  if (!fac || !facNow) return; const a = home1(), u = Math.min(px(1), a.width / facNow.len), w = Math.round(u * facNow.len), h = Math.round(u * facNow.high), left = a.x + Math.round((a.width - w) * ({ left: 0, center: .5, right: 1 }[cfg.fac.at] ?? 0)), b = { x: left, y: a.y + a.height - h, width: w, height: h }; if (JSON.stringify(b) !== JSON.stringify(fac.getBounds())) fac.setBounds(b); if (!fac.isVisible()) { fac.showInactive(); win.moveTop(); }
  facNow.sx = left + facNow.x * w; facNow.u = u; facNow.foot = b.y + b.height; send('fac', { level: facNow.level, boxes: facNow.boxes, broken: facNow.broken, x: facNow.sx, at: facNow.at.map(q => left + q * w), lo: a.x + cfg.size * .12, hi: a.x + a.width - cfg.size * .12 });
}
function mindFactory(c, every) {                           // tick마다: 마우스를 받을지, 앞뒤 순서, 자리를 비웠는지
  const hit = !!facNow && facNow.broken >= 0 && Math.abs(c.x - facNow.sx) < facNow.u * .22 && c.y > facNow.foot - facNow.u * .57 && c.y < facNow.foot; if (hit !== facHit) { facHit = hit; fac.setIgnoreMouseEvents(!hit); }
  if (!every('fac', 500)) return; if (fac.isAlwaysOnTop() !== cfg.top) fac.setAlwaysOnTop(cfg.top); if (w32 && fac.isVisible() && w32.above(fac.id_, self)) win.moveTop(); const s = { boss: cfg.look?.outer === 'work' || cfg.look?.hat === 'helmet', away: idle > 150 }, k = JSON.stringify(s); if (facNow && k !== facTold) { facTold = k; fac.webContents.send('fac', s); }
}
ipcMain.on('fac', (e, v) => {
  if (!fac || e.sender !== fac.webContents) return; if (v === 'ready') return fac.webContents.send('fac', { style: cfg.fac.style, boxes: cfg.fac.n }); if (!v || !Number.isInteger(v.boxes) || !(v.len > 1 && v.len < 20) || !(v.high > .5 && v.high < 3) || !Array.isArray(v.at)) return;
  facNow = { ...v }; if (v.boxes > cfg.fac.n) { cfg.fac.n = v.boxes; save(); } lay();
});
ipcMain.on('fixed', (_, i) => { if (fac && Number.isInteger(i)) fac.webContents.send('fac', { fix: i }); }); ipcMain.on('boost', () => { if (fac) fac.webContents.send('fac', { boost: 60 }); });
const setFac = o => { Object.assign(cfg.fac, o); save(); factory(); if (fac && o.style) fac.webContents.send('fac', { style: o.style }); lay(); tray.setContextMenu(menu()); };
function set(k, v) { cfg[k] = v; if (k === 'hear') send('hear', v); if (k === 'size') lay(); save(); tray.setContextMenu(menu()); }
function menu() {
  const check = (label, k) => ({ label, type: 'checkbox', checked: cfg[k], click: i => set(k, i.checked) });
  return Menu.buildFromTemplate([
    ...Object.entries(DO).map(([label, L]) => ({ label, submenu: L.map(([label, pose]) => ({ label, click: () => send('do', { pose }) })) })),
    ...(home ? [{ label: '창에서 내려오기', click: down }] : []),
    { label: '공장', submenu: [{ label: '작업표시줄 공장 돌리기', type: 'checkbox', checked: cfg.fac.on, click: i => setFac({ on: i.checked }) }, { label: '점검하러 가기', enabled: cfg.fac.on, click: () => send('do', { pose: 'factory' }) }, { type: 'separator' }, ...[['묵직한 중공업', 'heavy'], ['빽빽한 자동화 라인', 'auto'], ['블록 기계실', 'block']].map(([label, style]) => ({ label, type: 'radio', checked: cfg.fac.style === style, click: () => setFac({ on: true, style }) })), { type: 'separator' }, ...[['왼쪽에', 'left'], ['가운데에', 'center'], ['오른쪽에', 'right']].map(([label, at]) => ({ label, type: 'radio', checked: cfg.fac.at === at, click: () => setFac({ at }) })), { type: 'separator' }, { label: `내보낸 상자 ${cfg.fac.n}개`, enabled: false }] },
    { label: '공부 타이머', submenu: [...[25, 50].map(n => ({ label: `${n}분 집중, 5분 휴식`, click: () => send('do', { timer: n }) })), { type: 'separator' }, { label: '그만하기', click: () => send('do', { timer: 0 }) }] },
    { label: '표정', submenu: FACES.map(([label, expr]) => ({ label, click: () => send('do', { expr }) })) }, { type: 'separator' },
    { label: '옷장 열기', click: wardrobe }, { label: `낚시 도감 (${Object.keys(cfg.catch || {}).length}/14)`, click: openDex }, { label: '옷 세트', submenu: [['교복', 'uniform'], ['겨울 사복', 'winter'], ['도서부', 'library'], ['마법학교', 'magic'], ['잠옷', 'pajama'], ['산타', 'santa'], ['심야 배달부', 'courier'], ['공장장', 'boss'], ['코트', 'coat'], ['후드티', 'hoodie'], ['소풍', 'picnic'], ['한복', 'hanbok'], ['우비', 'rainy'], ['별 마녀', 'star'], ['폐허 탐사대', 'relic'], ['여우 무녀', 'fox'], ['랜덤', 'random']].map(([label, v]) => ({ label, click: () => send('do', { preset: v }) })) },
    { label: '머리', submenu: [['긴 생머리', 'A'], ['포니테일', 'P'], ['양갈래', 'T'], ['땋은 양갈래', 'R'], ['단발', 'B'], ['낮은 똥머리', 'N']].map(([label, v]) => ({ label, type: 'radio', checked: (cfg.look?.hair || 'A') === v, click: () => send('do', { part: { hair: v } }) })) },
    { label: '머리 위 친구', submenu: [['없음', 'none'], ['클로드', 'clawd'], ['도마뱀 강아지', 'doggo'], ['파풀라투스', 'papu'], ['페리스', 'ferris'], ['턱스', 'tux'], ['고퍼', 'gopher']].map(([label, v]) => ({ label, type: 'radio', checked: (cfg.look?.rider || 'none') === v, click: () => send('do', { part: { rider: v } }) })) },
    { label: '크기', submenu: SIZES.map(([label, v]) => ({ label, type: 'radio', checked: cfg.size === v, click: () => set('size', v) })).concat([{ type: 'separator' }, { label: '조금 크게', click: () => resize(2) }, { label: '조금 작게', click: () => resize(-2) }, { label: '수아 위에서 Ctrl+휠로도 바뀜', enabled: false }]) }, { type: 'separator' },
    check('음악 모드 (음악 포즈만)', 'band'), check('알아서 움직이기', 'auto'), check('노래가 나오면 반응하기', 'hear'), check('가끔 말 걸기', 'talk'), check('밤에는 잠옷으로 갈아입기', 'night'), check('놓으면 바닥으로 떨어지기', 'gravity'), check('항상 위에 표시', 'top'), { label: '윈도우 시작할 때 자동 실행', type: 'checkbox', checked: app.getLoginItemSettings(boot()).openAtLogin, click: i => app.setLoginItemSettings({ openAtLogin: i.checked, ...boot() }) }, { type: 'separator' },
    { label: '종료', click: () => app.quit() }
  ]);
}
app.whenReady().then(() => {
  try { Object.assign(cfg, JSON.parse(fs.readFileSync(file(), 'utf8'))); } catch { /* 첫 실행 */ } { const f = cfg.fac || {}; cfg.fac = { on: f.on !== false, at: ['left', 'center', 'right'].includes(f.at) ? f.at : 'left', n: Number.isInteger(f.n) && f.n >= 0 ? f.n : 0, style: ['heavy', 'auto', 'block'].includes(f.style) ? f.style : 'heavy' }; }
  try { const m = JSON.parse(fs.readFileSync(mineFile(), 'utf8')); if (Array.isArray(m)) mine = m.filter(x => x && x.look && typeof x.name === 'string' && /^data:image\/png;base64,[\w+/=]+$/.test(x.img)); } catch { /* 아직 없음 */ }
  const root = path.join(__dirname, 'viewer');
  protocol.handle('sua', r => { const p = path.normalize(path.join(root, decodeURIComponent(new URL(r.url).pathname))); return p.startsWith(root + path.sep) ? net.fetch(pathToFileURL(p).href) : new Response('', { status: 403 }); });
  session.defaultSession.setDisplayMediaRequestHandler((r, cb) => cb({ video: r.frame, audio: 'loopback' }));          // 화면은 잡지 않는다: 영상 쪽에는 자기 창을 넘기고 바로 끈다
  const wa = screen.getPrimaryDisplay().workArea; x = Number.isFinite(cfg.x) ? cfg.x : wa.x + wa.width * .8; y = Number.isFinite(cfg.y) ? cfg.y : wa.y + wa.height;
  win = new BrowserWindow({ ...box(), show: false, transparent: true, frame: false, resizable: false, maximizable: false, minimizable: false, fullscreenable: false, hasShadow: false, skipTaskbar: true, alwaysOnTop: cfg.top, backgroundColor: '#00000000', webPreferences: { preload: path.join(__dirname, 'preload.js'), backgroundThrottling: false } });
  self = Number(win.getNativeWindowHandle().readBigUInt64LE()); win.setIgnoreMouseEvents(true); win.once('ready-to-show', () => win.showInactive()); win.on('blur', release);
  win.webContents.setWindowOpenHandler(() => ({ action: 'deny' })); win.webContents.on('will-navigate', e => e.preventDefault());
  win.webContents.on('console-message', e => { if (e.level === 'error') console.log(e.level, e.message); });
  win.webContents.on('did-finish-load', () => { send('dex', cfg.catch || {}); factory(); lay(); if (cfg.hear) win.webContents.executeJavaScript('mascot.listen(true)', true).catch(e => console.error(e)); });
  win.loadURL('sua://app/index.html?' + new URLSearchParams(cfg.look ? { look: JSON.stringify(cfg.look), hair: cfg.look.hair || 'A' } : { outfit: cfg.outfit || 'uniform', hair: cfg.hair || 'A' }));
  tray = new Tray(nativeImage.createFromPath(path.join(__dirname, 'icon.png'))); tray.setToolTip('sua'); tray.setContextMenu(menu()); tray.on('right-click', () => tray.setContextMenu(menu()));
  screen.on('display-metrics-changed', lay); setTimeout(bedtime, 8000); setInterval(bedtime, 60000); last = performance.now(); setInterval(() => { if (performance.now() - last > 40) tick(); }, 16);          // 평소에는 화면이 한 장 그려질 때마다 움직인다 (윈도우 타이머는 31ms까지 늘어져서 끊겨 보인다)
});
ipcMain.on('frame', tick); ipcMain.on('size', (_, v) => resize(Math.sign(v))); ipcMain.on('fly', (_, v) => fly(Math.max(3, Math.min(120, +v || 20)))); ipcMain.on('land', () => { if (flight) flight.sec = 0; });
ipcMain.on('walk', (_, v) => { walk = v; });
ipcMain.on('solid', (_, v) => win.setIgnoreMouseEvents(!v));
ipcMain.on('press', (_, v) => { if (!v) return release(); const c = screen.getCursorScreenPoint(); press = { x: c.x, y: c.y, dx: c.x - x, dy: c.y - y }; });
ipcMain.on('look', (_, v) => { if (!v || typeof v !== 'object' || JSON.stringify(v).length > 600) return; delete cfg.outfit; delete cfg.hair; set('look', v); send('do', { look: v }); if (ward) ward.webContents.send('look', v); }); ipcMain.on('wardrobe', () => wardrobe());
ipcMain.on('mine', (_, what, v) => {                       // 내 코디: 저장, 이름 바꾸기, 지우기
  const name = s => String(s || '').trim().slice(0, 12); if (what === 'list') return ward && ward.webContents.send('mine', mine);
  if (what === 'keep' && mine.length < 12 && cfg.look) { naming = { name: name(v) || '코디 ' + (mine.length + 1), look: { ...cfg.look } }; return send('do', { snap: true }); }
  const m = mine[v?.i]; if (!m) return; if (what === 'name' && name(v.name)) m.name = name(v.name); else if (what === 'drop') mine.splice(v.i, 1); saveMine();
});
ipcMain.on('shot', (_, v) => { if (!naming || typeof v !== 'string' || !v.startsWith('data:image/png;base64,') || v.length > 300000) return; mine.push({ ...naming, img: v }); naming = null; saveMine(); });
function bedtime() {                                       // 밤 11시부터 아침 6시까지는 잠옷.  밤사이 다른 옷으로 바꾸면 그대로 둔다
  const now = new Date(), h = now.getHours(), night = h >= 23 || h < 6, key = new Date(now - 12 * 36e5).toDateString();
  if (night && cfg.night && cfg.look && cfg.slept !== key) { cfg.slept = key; cfg.day = cfg.look; save(); send('do', { preset: 'pajama' }); } else if (!night && cfg.day) { const d = cfg.day; cfg.day = null; save(); send('do', { wake: d }); }
} ipcMain.on('climb', climb); ipcMain.on('down', down);
ipcMain.on('menu', () => menu().popup({ window: win }));
app.on('before-quit', save); app.on('window-all-closed', () => app.quit());
