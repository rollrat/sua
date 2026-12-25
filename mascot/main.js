const { app, BrowserWindow, Menu, Tray, ipcMain, nativeImage, net, powerMonitor, protocol, screen, session } = require('electron');
const fs = require('fs'), path = require('path'), { pathToFileURL } = require('url');
if (!app.requestSingleInstanceLock()) app.exit();
protocol.registerSchemesAsPrivileged([{ scheme: 'sua', privileges: { standard: true, secure: true, supportFetchAPI: true, stream: true } }]);

let w32 = null; try { w32 = require('./win32'); } catch (e) { console.error('창 인식을 쓸 수 없음', e); }
const SEAT = .4128;                                        // 앉은 면의 높이(m). viewer/acts.js와 같다
const VIEW = { h: 2.1, w: 1.8, foot: .07 };                // 창에 담기는 범위(m). preload.js와 같아야 한다
const SIZES = [['작게', 320], ['보통', 480], ['크게', 680], ['아주 크게', 900]];
const DO = { '놀기': [['기타 치기', 'guitar'], ['폰 보기', 'phone'], ['마법 쓰기', 'spell'], ['졸기', 'sleep'], ['창에 걸터앉기', 'climb']], '걷기·달리기': [['걷기', 'walk'], ['달리기', 'run_loop']], '춤': [['춤 1', 'dance1'], ['춤 2', 'dance2'], ['춤 3', 'dance3']], '포즈': [['서 있기', 'idle'], ['브이', 'd_vsign'], ['머리 위 하트', 'd_heart'], ['냥 포즈', 'd_paw'], ['하늘 콕', 'd_point'], ['크로스 스텝', 'd_cross'], ['한 발 턴', 'd_turn'], ['응원 점프', 'd_cheer'], ['손 허리', 'hips'], ['팔짱', 'crossed'], ['뒷짐', 'behind'], ['기지개', 'stretch'], ['무릎 꿇고 앉기', 'kneel']] };
const FACES = [['기본', ''], ['미소', 'smile'], ['활짝', 'laugh'], ['부끄러움', 'shy'], ['우쭐', 'smug'], ['삐짐', 'pout'], ['시큰둥', 'deadpan'], ['놀람', 'surprised'], ['윙크', 'winkLeft']];
const file = () => path.join(app.getPath('userData'), 'mascot.json');
const cfg = { size: 480, look: null, auto: true, gravity: true, top: true, hear: true, x: null, y: null };
let win, tray, ward = null, x = 0, y = 0, vy = 0, walk = 0, press = null, held = false, shown = '', last = 0, perch = null, hop = null, self = 0, falling = false, catching = false, frame = 0, idle = 0;
const save = () => { try { fs.writeFileSync(file(), JSON.stringify({ ...cfg, x, y })); } catch (e) { console.error(e); } };
const send = (n, v) => { if (win && !win.isDestroyed()) win.webContents.send(n, v); };
const box = () => { const h = cfg.size, w = Math.round(h * VIEW.w / VIEW.h); return { x: Math.round(x - w / 2), y: Math.round(y - h * (1 - VIEW.foot / VIEW.h)), width: w, height: h }; };
const area = () => screen.getDisplayNearestPoint({ x: Math.round(x), y: Math.round(y - 2) }).workArea;

const px = m => m * cfg.size / VIEW.h, fits = (r, a) => !r.zoomed && !r.tool && r.width > px(.6) && r.y - px(.8) > a.y && r.y < a.y + a.height - px(.25);
const spot = p => { const r = w32.rect(p.h); if (!r || !fits(r, screen.getDisplayMatching(r).workArea)) return null; return { x: r.x + Math.max(px(.25), Math.min(r.width - px(.25), p.off)), y: r.y + px(SEAT) }; };
function sit(r) { perch = { h: r.h, off: x - r.x }; vy = 0; falling = catching = false; }
function caught(from) {                                    // 떨어지는 동안 앉은 면이 창 윗변을 지나면 거기 앉는다
  if (!w32) return false; const L = w32.list(), s0 = from - px(SEAT), s1 = y - px(SEAT); const r = L.find(r => r.y >= s0 - 1 && r.y <= s1 + 1 && x > r.x + px(.2) && x < r.x + r.width - px(.2) && fits(r, area()) && w32.topAt(L, x, r.y + 4) === r); if (!r) return false; y = r.y + px(SEAT); sit(r); return true;
}
function climb() {
  if (!w32 || held || hop || falling) return false; const L = w32.list(), a = area();
  for (const r of L) { if ((perch && r.h === perch.h) || !fits(r, a)) continue; let best = null; for (let i = 0; i <= 12; i++) { const at = r.x + px(.3) + (r.width - px(.6)) * i / 12; if (at > a.x + px(.3) && at < a.x + a.width - px(.3) && w32.topAt(L, at, r.y + 4) === r && (best === null || Math.abs(at - x) < Math.abs(best - x))) best = at; } if (best === null) continue; hop = { x, y, t: 0, h: r.h, off: best - r.x }; perch = null; return true; }
  return false;
}
function down() { if (!perch) return; const a = area(); perch = null; hop = { x, y, t: 0, to: { x: Math.max(a.x + px(.3), Math.min(a.x + a.width - px(.3), x + (Math.random() < .5 ? -1 : 1) * px(.35))), y: a.y + a.height } }; }

function tick() {                                          // 창 위치: 들고 있으면 커서를 따라가고, 놓으면 떨어져서 다른 창이나 작업 표시줄 위에 내려앉는다
  if (!win || win.isDestroyed()) return;
  const now = performance.now(), dt = Math.min(.05, (now - last) / 1000), c = screen.getCursorScreenPoint(); last = now; if (++frame % 30 === 0) idle = powerMonitor.getSystemIdleTime();
  if (press && !held && Math.hypot(c.x - press.x, c.y - press.y) > 5) { held = true; perch = hop = null; }
  const a = area(), m = cfg.size * .12, lo = a.x + m, hi = a.x + a.width - m, ground = a.y + a.height; let edge = 0, air = false;
  if (held) { x = c.x - press.dx; y = c.y - press.dy; vy = 0; }
  else if (hop) {
    const to = hop.to || spot(hop); if (!to) { hop = null; falling = true; air = true; }
    else { hop.t = Math.min(1, hop.t + dt / .75); const k = hop.t; x = hop.x + (to.x - hop.x) * k; y = hop.y + (to.y - hop.y) * k - 4 * k * (1 - k) * (px(.25) + Math.abs(to.y - hop.y) * .15); air = true; if (k >= 1) { if (hop.h) { perch = { h: hop.h, off: hop.off }; air = false; } else air = false; hop = null; } }
  } else if (perch) {
    const p = spot(perch), hid = p && frame % 12 === 0 && w32.topAt(w32.list(), p.x, p.y - px(SEAT) + 4)?.h !== perch.h; if (p && !hid) { x = p.x; y = p.y; } else { perch = null; falling = air = true; }          // 창이 닫히거나, 최소화되거나, 가려지면 떨어진다
  } else {
    if (y > ground) y = ground; const was = y; if (catching && caught(y - 25)) air = false;
    else if ((cfg.gravity || falling) && y < ground - .5) { vy += 2600 * dt; y = Math.min(ground, y + vy * dt); air = y < ground - .5; if (catching && caught(was)) air = false; } else { vy = 0; falling = catching = false; }
    if (!press && !air && !perch) x += walk * px(1) * dt;
    if (!perch) x = Math.max(lo, Math.min(hi, x)); edge = x <= lo + 1 ? -1 : x >= hi - 1 ? 1 : 0;
  }
  const on = perch || hop?.h && hop.t > .5 && hop; const up = cfg.top || !!on; if (win.isAlwaysOnTop() !== up) win.setAlwaysOnTop(up); if (on && w32.above(on.h, self)) win.moveTop();          // 다리가 늘 그 창 앞으로 내려오게
  const b = box(), k = JSON.stringify(b); if (k !== shown) { shown = k; win.setBounds(b); }
  send('state', { cx: c.x - b.x, cy: c.y - b.y, held, air, edge, auto: cfg.auto, pressed: !!press, perch: !!perch, idle, dress: !!ward });
}
function release() { if (!press) return; const was = held; press = null; held = false; if (was) { catching = true; save(); } else send('poke'); }
function wardrobe() {                                      // 옷장 창: 캐릭터 옆, 자리가 있는 쪽에 연다
  if (ward) return ward.show(); const a = area(), b = box(), w = 512, h = Math.min(930, a.height - 60), left = b.x - w + Math.round(b.width * .2);
  ward = new BrowserWindow({ width: w, height: h, x: left > a.x ? left : Math.min(a.x + a.width - w, b.x + Math.round(b.width * .8)), y: Math.max(a.y + 10, a.y + a.height - h - 20), title: '수아 옷장', icon: path.join(__dirname, 'icon.png'), resizable: true, minWidth: 380, minHeight: 420, maximizable: false, fullscreenable: false, backgroundColor: '#f4f4f2', webPreferences: { preload: path.join(__dirname, 'preload.js') } });
  ward.setMenu(null); ward.webContents.setWindowOpenHandler(() => ({ action: 'deny' })); ward.webContents.on('will-navigate', e => e.preventDefault()); ward.on('closed', () => { ward = null; }); ward.loadURL('sua://app/wardrobe.html?' + new URLSearchParams({ look: JSON.stringify(cfg.look || {}) }));
}
function set(k, v) { cfg[k] = v; if (k === 'hear') send('hear', v); save(); tray.setContextMenu(menu()); }
function menu() {
  const check = (label, k) => ({ label, type: 'checkbox', checked: cfg[k], click: i => set(k, i.checked) });
  return Menu.buildFromTemplate([
    ...Object.entries(DO).map(([label, L]) => ({ label, submenu: L.map(([label, pose]) => ({ label, click: () => send('do', { pose }) })) })),
    { label: '표정', submenu: FACES.map(([label, expr]) => ({ label, click: () => send('do', { expr }) })) }, { type: 'separator' },
    { label: '옷장 열기', click: wardrobe }, { label: '옷 세트', submenu: [['교복', 'uniform'], ['겨울 사복', 'winter'], ['도서부', 'library'], ['마법학교', 'magic'], ['랜덤', 'random']].map(([label, v]) => ({ label, click: () => send('do', { preset: v }) })) },
    { label: '머리', submenu: [['긴 생머리', 'A'], ['포니테일', 'P']].map(([label, v]) => ({ label, type: 'radio', checked: (cfg.look?.hair || 'A') === v, click: () => send('do', { part: { hair: v } }) })) },
    { label: '크기', submenu: SIZES.map(([label, v]) => ({ label, type: 'radio', checked: cfg.size === v, click: () => set('size', v) })) }, { type: 'separator' },
    check('알아서 움직이기', 'auto'), check('노래가 나오면 반응하기', 'hear'), check('놓으면 바닥으로 떨어지기', 'gravity'), check('항상 위에 표시', 'top'), { type: 'separator' },
    { label: '종료', click: () => app.quit() }
  ]);
}
app.whenReady().then(() => {
  try { Object.assign(cfg, JSON.parse(fs.readFileSync(file(), 'utf8'))); } catch { /* 첫 실행 */ }
  const root = path.join(__dirname, 'viewer');
  protocol.handle('sua', r => { const p = path.normalize(path.join(root, decodeURIComponent(new URL(r.url).pathname))); return p.startsWith(root + path.sep) ? net.fetch(pathToFileURL(p).href) : new Response('', { status: 403 }); });
  session.defaultSession.setDisplayMediaRequestHandler((r, cb) => cb({ video: r.frame, audio: 'loopback' }));          // 화면은 잡지 않는다: 영상 쪽에는 자기 창을 넘기고 바로 끈다
  const wa = screen.getPrimaryDisplay().workArea; x = Number.isFinite(cfg.x) ? cfg.x : wa.x + wa.width * .8; y = Number.isFinite(cfg.y) ? cfg.y : wa.y + wa.height;
  win = new BrowserWindow({ ...box(), show: false, transparent: true, frame: false, resizable: false, maximizable: false, minimizable: false, fullscreenable: false, hasShadow: false, skipTaskbar: true, alwaysOnTop: cfg.top, backgroundColor: '#00000000', webPreferences: { preload: path.join(__dirname, 'preload.js'), backgroundThrottling: false } });
  self = Number(win.getNativeWindowHandle().readBigUInt64LE()); win.setIgnoreMouseEvents(true); win.once('ready-to-show', () => win.showInactive()); win.on('blur', release);
  win.webContents.setWindowOpenHandler(() => ({ action: 'deny' })); win.webContents.on('will-navigate', e => e.preventDefault());
  win.webContents.on('console-message', e => { if (e.level === 'error') console.log(e.level, e.message); });
  win.webContents.on('did-finish-load', () => { if (cfg.hear) win.webContents.executeJavaScript('mascot.listen(true)', true).catch(e => console.error(e)); });
  win.loadURL('sua://app/index.html?' + new URLSearchParams(cfg.look ? { look: JSON.stringify(cfg.look), hair: cfg.look.hair || 'A' } : { outfit: cfg.outfit || 'uniform', hair: cfg.hair || 'A' }));
  tray = new Tray(nativeImage.createFromPath(path.join(__dirname, 'icon.png'))); tray.setToolTip('sua'); tray.setContextMenu(menu());
  last = performance.now(); setInterval(tick, 16);
});
ipcMain.on('walk', (_, v) => { walk = v; });
ipcMain.on('solid', (_, v) => win.setIgnoreMouseEvents(!v));
ipcMain.on('press', (_, v) => { if (!v) return release(); const c = screen.getCursorScreenPoint(); press = { x: c.x, y: c.y, dx: c.x - x, dy: c.y - y }; });
ipcMain.on('look', (_, v) => { if (!v || typeof v !== 'object' || JSON.stringify(v).length > 600) return; delete cfg.outfit; delete cfg.hair; set('look', v); send('do', { look: v }); if (ward) ward.webContents.send('look', v); }); ipcMain.on('wardrobe', () => wardrobe()); ipcMain.on('climb', climb); ipcMain.on('down', down);
ipcMain.on('menu', () => menu().popup({ window: win }));
app.on('before-quit', save); app.on('window-all-closed', () => app.quit());
