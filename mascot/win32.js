// 다른 창의 위치만 읽는다 (제목이나 내용은 읽지 않는다)
const koffi = require('koffi'), { screen } = require('electron'), u = koffi.load('user32.dll'), d = koffi.load('dwmapi.dll');
koffi.struct('RECT', { l: 'int', t: 'int', r: 'int', b: 'int' });
const GetTopWindow = u.func('intptr_t __stdcall GetTopWindow(intptr_t h)'), GetWindow = u.func('intptr_t __stdcall GetWindow(intptr_t h, uint c)'), IsWindowVisible = u.func('bool __stdcall IsWindowVisible(intptr_t h)'), IsIconic = u.func('bool __stdcall IsIconic(intptr_t h)'), IsZoomed = u.func('bool __stdcall IsZoomed(intptr_t h)');
const Pid = u.func('uint __stdcall GetWindowThreadProcessId(intptr_t h, _Out_ uint *pid)'), Style = u.func('int __stdcall GetWindowLongW(intptr_t h, int i)'), ClassName = u.func('int __stdcall GetClassNameW(intptr_t h, void *buf, int n)');
const DwmRect = d.func('int __stdcall DwmGetWindowAttribute(intptr_t h, uint a, _Out_ RECT *r, uint n)'), DwmInt = koffi.load('dwmapi.dll').func('int __stdcall DwmGetWindowAttribute(intptr_t h, uint a, _Out_ int *r, uint n)');
const SHELL = /^(Progman|WorkerW|Shell_TrayWnd|Shell_SecondaryTrayWnd|Windows\.UI\.Core\.CoreWindow|XamlExplorerHostIslandWindow)$/, buf = Buffer.alloc(256);
const cls = h => { const n = ClassName(h, buf, 127); return buf.toString('utf16le', 0, n * 2); };
function rect(h) { if (!IsWindowVisible(h) || IsIconic(h)) return null; const r = {}; if (DwmRect(h, 9, r, 16)) return null; const b = screen.screenToDipRect(null, { x: r.l, y: r.t, width: r.r - r.l, height: r.b - r.t }); return { ...b, h, zoomed: IsZoomed(h) }; }
function list() {          // 위에 있는 창부터
  const L = []; for (let h = GetTopWindow(0), n = 0; h && n < 2000; h = GetWindow(h, 2), n++) {
    if (!IsWindowVisible(h) || IsIconic(h)) continue; const p = [0]; Pid(h, p); if (p[0] === process.pid) continue; const s = Style(h, -20); if (s & 0x08000020) continue; const c = [0]; DwmInt(h, 14, c, 4); if (c[0]) continue;
    const r = rect(h); if (!r || r.width < 40 || r.height < 40 || SHELL.test(cls(h))) continue; r.tool = !!(s & 0x80); L.push(r);
  } return L;
}
const topAt = (L, x, y) => L.find(r => x >= r.x && x < r.x + r.width && y >= r.y && y < r.y + r.height);
function above(a, b) { for (let h = GetWindow(b, 3), n = 0; h && n < 2000; h = GetWindow(h, 3), n++) if (h === a) return true; return false; }          // a가 b보다 앞에 있는가
const IsWindow = u.func('bool __stdcall IsWindow(intptr_t h)');
module.exports = { alive: h => IsWindow(h), above, rect, list, topAt };
