// PC에서 나는 소리의 크기 변화만 보고 노래인지, 빠르기가 얼마인지 추정한다. 소리는 저장하거나 보내지 않는다
import { music } from './acts.js';
import { RATE, makeBeat } from './beat.js';
let push = null, was = 0, src = null, fine = null, bins, notes, raw, ctx, an, buf, prev, timer, stream, wanted = false;
function tick() {          // f: 전체가 얼마나 튀었나, k: 저음이 얼마나 튀었나, hit: 저음이 실제로 얼마나 커졌나, l: 크기
  an.getFloatFrequencyData(buf); let f = 0, k = 0, l = 0, b = 0; for (let i = 1; i < buf.length; i++) { const v = Math.max(0, (buf[i] + 90) / 90), p = 10 ** (Math.max(-120, buf[i]) / 10), u = Math.max(0, v - prev[i]); f += u; l += p; if (i < 5) { k += u; b += p; } prev[i] = v; }
  b = Math.sqrt(b); const hit = Math.max(0, b - was); was = b; push(performance.now(), f, k, Math.sqrt(l), hit);
}
const LOW = 130.81;                                         // 피아노의 가장 낮은 건반(도)의 높이
export function hear(count) {                              // 반음마다 얼마나 또렷이 들리는지 0~1.  피아노를 칠 때만 부른다
  if (!src) return null; if (!fine) { fine = ctx.createAnalyser(); fine.fftSize = 8192; fine.smoothingTimeConstant = .3; bins = new Float32Array(fine.frequencyBinCount); notes = new Float32Array(count); raw = new Float32Array(count); src.connect(fine); } fine.getFloatFrequencyData(bins); const hz = ctx.sampleRate / fine.fftSize, dB = i => Math.max(-100, bins[i] ?? -100);
  for (let k = 0; k < count; k++) { const f = LOW * 2 ** (k / 12), a = Math.round(f * .975 / hz), b = Math.max(a, Math.round(f * 1.025 / hz)), A = Math.floor(f * .80 / hz), B = Math.ceil(f * 1.25 / hz); let m = -100, avg = 0; for (let i = a; i <= b; i++) m = Math.max(m, dB(i)); for (let i = A; i <= B; i++) avg += dB(i) / (B - A + 1); raw[k] = m; notes[k] = Math.max(0, Math.min(1, (m - avg - 4) / 20)) * Math.max(0, Math.min(1, (m + 78) / 30)); }
  for (let k = 0; k < count; k++) if (raw[k] < (raw[k - 1] ?? -200) || raw[k] < (raw[k + 1] ?? -200)) notes[k] = 0; return notes;          // 옆 건반으로 번진 소리는 버린다
}
export function attach(ac, node) { src = node; fine = null; ctx = ac; an = ac.createAnalyser(); an.fftSize = 1024; an.smoothingTimeConstant = 0; buf = new Float32Array(an.frequencyBinCount); prev = new Float32Array(buf.length); node.connect(an); was = 0; Object.assign(music, { lock: 0, at: 0, drop: 0, level: 1, hush: false }); push = makeBeat(music); clearInterval(timer); timer = setInterval(tick, 1000 / RATE); music.ready = true; }
function stop() { clearInterval(timer); stream?.getTracks().forEach(t => t.stop()); ctx?.close(); stream = ctx = src = fine = null; music.on = music.ready = false; }
export async function listen(on) {
  if (on === wanted) return; wanted = on; stop(); if (!on) return;
  try { stream = await navigator.mediaDevices.getDisplayMedia({ video: true, audio: true }); stream.getVideoTracks().forEach(t => t.stop()); if (!wanted) return stop(); const ac = new AudioContext(); await ac.resume(); attach(ac, ac.createMediaStreamSource(new MediaStream(stream.getAudioTracks()))); stream.getAudioTracks()[0].onended = () => { wanted = false; stop(); setTimeout(() => listen(true), 5000); }; }
  catch (e) { music.error = String(e); console.warn('소리를 들을 수 없음: ' + e); }
}
