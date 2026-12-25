// PC에서 나는 소리의 크기 변화만 보고 노래인지, 빠르기가 얼마인지 추정한다. 소리는 저장하거나 보내지 않는다
import { music } from './acts.js';
const RATE = 40, LEN = RATE * 8, flux = new Float32Array(LEN), loud = new Float32Array(LEN); let src = null, fine = null, bins, notes, raw, n = 0, score = 0, ctx, an, buf, prev, timer, stream, wanted = false;
export function analyse(flux, loud) {          // 최근 8초: 박자가 규칙적인가
  const N = flux.length; let on = 0, m = 0; for (let i = 0; i < N; i++) { on += loud[i] > .004; m += flux[i] / N; } if (on < N * .85) return { q: 0, bpm: 0 };
  let e = 1e-9; for (const v of flux) e += (v - m) ** 2; const ac = L => { let s = 0; for (let i = L; i < N; i++) s += (flux[i] - m) * (flux[i - L] - m); return s / e * N / (N - L); }; let best = 0, at = 0;
  for (let L = Math.floor(RATE * 60 / 170); L <= RATE * 60 / 65; L++) { const v = ac(L) + .5 * ac(2 * L); if (v > best) { best = v; at = L; } } return { q: best / 1.5, bpm: at ? 60 * RATE / at : 0 };
}
function tick() {
  an.getFloatFrequencyData(buf); let f = 0, l = 0; for (let i = 1; i < buf.length; i++) { const v = Math.max(0, (buf[i] + 90) / 90); f += Math.max(0, v - prev[i]); l += 10 ** (Math.max(-120, buf[i]) / 10); prev[i] = v; }
  flux.copyWithin(0, 1); loud.copyWithin(0, 1); flux[LEN - 1] = f; loud[LEN - 1] = Math.sqrt(l);
  if (++n % RATE || n < LEN) return; const a = analyse(flux, loud); score = Math.max(0, Math.min(6, score + (a.q > .22 ? 1 : a.q === 0 ? -2 : -1))); if (!music.on && score >= 4) music.on = true; else if (music.on && score === 0) music.on = false; if (a.q > .22) { music.bpm = music.bpm && Math.abs(a.bpm - music.bpm) < 12 ? music.bpm * .7 + a.bpm * .3 : a.bpm; if (music.bpm > 140) music.bpm /= 2; } music.q = a.q;
}
const LOW = 130.81;                                         // 피아노의 가장 낮은 건반(도)의 높이
export function hear(count) {                              // 반음마다 얼마나 또렷이 들리는지 0~1.  피아노를 칠 때만 부른다
  if (!src) return null; if (!fine) { fine = ctx.createAnalyser(); fine.fftSize = 8192; fine.smoothingTimeConstant = .3; bins = new Float32Array(fine.frequencyBinCount); notes = new Float32Array(count); raw = new Float32Array(count); src.connect(fine); } fine.getFloatFrequencyData(bins); const hz = ctx.sampleRate / fine.fftSize, dB = i => Math.max(-100, bins[i] ?? -100);
  for (let k = 0; k < count; k++) { const f = LOW * 2 ** (k / 12), a = Math.round(f * .975 / hz), b = Math.max(a, Math.round(f * 1.025 / hz)), A = Math.floor(f * .80 / hz), B = Math.ceil(f * 1.25 / hz); let m = -100, avg = 0; for (let i = a; i <= b; i++) m = Math.max(m, dB(i)); for (let i = A; i <= B; i++) avg += dB(i) / (B - A + 1); raw[k] = m; notes[k] = Math.max(0, Math.min(1, (m - avg - 4) / 20)) * Math.max(0, Math.min(1, (m + 78) / 30)); }
  for (let k = 0; k < count; k++) if (raw[k] < (raw[k - 1] ?? -200) || raw[k] < (raw[k + 1] ?? -200)) notes[k] = 0; return notes;          // 옆 건반으로 번진 소리는 버린다
}
export function attach(ac, node) { src = node; fine = null; ctx = ac; an = ac.createAnalyser(); an.fftSize = 1024; an.smoothingTimeConstant = 0; buf = new Float32Array(an.frequencyBinCount); prev = new Float32Array(buf.length); node.connect(an); n = score = 0; flux.fill(0); loud.fill(0); clearInterval(timer); timer = setInterval(tick, 1000 / RATE); music.ready = true; }
function stop() { clearInterval(timer); stream?.getTracks().forEach(t => t.stop()); ctx?.close(); stream = ctx = src = fine = null; music.on = music.ready = false; }
export async function listen(on) {
  if (on === wanted) return; wanted = on; stop(); if (!on) return;
  try { stream = await navigator.mediaDevices.getDisplayMedia({ video: true, audio: true }); stream.getVideoTracks().forEach(t => t.stop()); if (!wanted) return stop(); const ac = new AudioContext(); await ac.resume(); attach(ac, ac.createMediaStreamSource(new MediaStream(stream.getAudioTracks()))); stream.getAudioTracks()[0].onended = () => { wanted = false; stop(); setTimeout(() => listen(true), 5000); }; }
  catch (e) { music.error = String(e); console.warn('소리를 들을 수 없음: ' + e); }
}
