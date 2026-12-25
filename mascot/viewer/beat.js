// 소리의 세기 변화만으로 노래인지, 빠르기, '쿵'의 순간, 노래의 세기를 찾는다.  화면이나 소리 장치와는 상관없는 계산만 있다
export const RATE = 40, LEN = RATE * 8; const BINS = 40, LATE = 15;          // LATE: 소리가 난 때와 분석에 잡히는 때의 차이(ms)
const cap = (v, a = 0, b = 1) => Math.max(a, Math.min(b, v));
export function makeBeat(music) {
  const flux = new Float32Array(LEN), loud = new Float32Array(LEN), low = new Float32Array(LEN), hits = new Float32Array(LEN), when = new Float64Array(LEN), o = new Float32Array(LEN), fold = new Float32Array(BINS), pw = [0, 0, 0];
  let n = 0, score = 0, top = 0, base = .3, lv = 1, wait = 0, P1 = 0, miss = 0;
  function onsets() {          // 튀어 오르는 순간만 남긴다.  저음을 더 무겁게 본다
    let ml = .02, mf = .5, mh = 1e-6; for (const v of hits) mh += v / LEN; for (let i = 0; i < LEN; i++) { ml += low[i] / LEN; mf += flux[i] / LEN; } for (let i = 0; i < LEN; i++) o[i] = .4 * Math.min(4, Math.max(0, low[i] / ml - 1)) + Math.min(9, hits[i] / mh) * .6 + .6 * Math.min(4, Math.max(0, flux[i] / mf - 1));
  }
  function tempo() {          // 최근 8초에 같은 간격이 되풀이되는가
    let m = 0, on = 0, e = 1e-9, hi = .0008; for (const v of loud) hi = Math.max(hi, v); const s = new Float32Array(LEN); for (let i = 0; i < LEN; i++) { s[i] = .25 * (o[i - 1] || 0) + .5 * o[i] + .25 * (o[i + 1] || 0); m += s[i] / LEN; on += loud[i] > hi * .003; } if (on < LEN * .85) return { q: 0 };
    for (const v of s) e += (v - m) ** 2; const ac = L => { let v = 0; const a = Math.floor(L), r = L - a; for (let i = a + 1; i < LEN; i++) v += (s[i] - m) * ((s[i - a] - m) * (1 - r) + (s[i - a - 1] - m) * r); return v / e * LEN / (LEN - a - 1); };
    let best = { v: 0 }; for (let bpm = 66; bpm <= 176; bpm *= 1.008) { const L = RATE * 60 / bpm, a1 = ac(L), a2 = ac(2 * L), v = (a1 + .7 * a2 + .4 * ac(4 * L)) / 2.1 * Math.exp(-.5 * (Math.log2(bpm / 112) / .9) ** 2); if (v > best.v) best = { v, bpm, q: Math.max(0, (a1 + a2) / 2) }; } return best.bpm ? best : { q: 0 };
  }
  function phase(bpm) {          // 한 박 길이로 접어 겹쳐서 가장 높은 곳이 '쿵'.  박 길이도 여기서 다듬는다
    const P0 = 6e4 / bpm, end = when[LEN - 1]; let best = { s: 0 };
    for (let j = -10; j <= 10; j++) {
      const P = P0 * (1 + j * .003); fold.fill(0); let sum = 1e-6; for (let i = 0; i < LEN; i++) { const x = (((when[i] - end) / P) % 1 + 1) % 1 * BINS, a = Math.floor(x), r = x - a, v = o[i] * (.5 + .5 * i / LEN); fold[a % BINS] += v * (1 - r); fold[(a + 1) % BINS] += v * r; sum += v; }
      for (let a = 0; a < BINS; a++) { const g = k => fold[(a + k + BINS) % BINS], v = (g(-2) * .4 + g(-1) * .8 + g(0) + g(1) * .8 + g(2) * .4) / 3.4, s = v * BINS / sum * (1 - Math.abs(j) * .003); if (s > best.s) best = { s, P, a: a + (2 * g(2) + g(1) - g(-1) - 2 * g(-2)) / (g(-2) + g(-1) + g(0) + g(1) + g(2) + 1e-6) }; }
    } return { ...best, at: end - (1 - best.a / BINS) * best.P - LATE };
  }
  function find() {
    onsets(); const a = tempo(); music.q = a.q; if (a.q > .24) music.raw = a.bpm; score = cap(score + (a.q > .24 ? 1 : a.q === 0 ? -2 : -1), 0, 9); if (!music.on && score >= 6) music.on = true; else if (music.on && score === 0) music.on = false; if (a.q < .24) { music.lock *= .8; return; }
    const b = a.bpm > 140 ? a.bpm / 2 : a.bpm, near = music.bpm && Math.abs(b / music.bpm - 1) < .05; if (!near && music.bpm && ++miss < 3) return; miss = 0;          // 한두 번 다르게 들린 것은 무시한다
    const p = phase(near ? music.bpm : b); music.bpm = 6e4 / p.P; music.at = p.at; music.lock = cap((p.s - 1.6) / 3);
  }
  // 세기: 이 노래에서 가장 큰 부분과 견준 크기, 그리고 타악기가 얼마나 또렷한지로 정한다.  볼륨을 바꿔도 거의 그대로다
  function mood(now, L, k) {
    const slow = pw[1]; const ef = (v, x, s) => v + (x - v) * (1 - Math.exp(-1 / RATE / s)); pw[0] = ef(pw[0], L, .35); pw[1] = ef(pw[1], L, 6); pw[2] = ef(pw[2], k, 3); top = Math.max(pw[0], top * (1 - .012 / RATE)); music.hush = pw[0] < top * .08;
    const rel = cap(1 + 20 * Math.log10((pw[0] + 1e-9) / (top + 1e-9)) / 14), punch = cap(pw[2] / .20), drive = (.88 * punch + .12 * music.lock) * (.4 + .6 * rel) * (.78 + .30 * cap(((music.raw || 105) - 85) / 45)); base = ef(base, drive, 1.2);
    if (n > LEN * 1.5 && slow > 0 && pw[0] > slow * 2 && pw[0] > top * .6 && punch > .3 && now > music.drop + 5000) { music.drop = now + 8 * 6e4 / (music.bpm || 120); base = Math.max(base, .75); }          // 갑자기 커지면 여덟 박 동안 뛴다
    const to = now < music.drop || base > (lv === 2 ? .52 : .60) ? 2 : base > (lv === 0 ? .30 : .22) ? 1 : 0; wait = to === lv ? 0 : wait + 1 / RATE; if (wait > (now < music.drop ? 0 : 1.2)) { lv = to; wait = 0; } music.level = lv; music.base = base;
  }
  return (now, f, k, L, hit) => { for (const [a, v] of [[flux, f], [low, k], [hits, hit], [loud, L], [when, now]]) { a.copyWithin(0, 1); a[LEN - 1] = v; } n++; mood(now, L, k); if (n >= LEN && n % (RATE / 2) === 0) find(); };
}
