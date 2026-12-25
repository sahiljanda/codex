// film.js — edit, whip-pan transitions with motion blur, captions, seamless loop. window.seek(t) paints any moment.
import * as L from './lib.js';
import { c, W, H, clamp, lerp, sin, cos, abs, max, min, PI, TAU, E, ss, spring, al, OUT, prog } from './lib.js';
import { CUT, DUR, FPS } from './timeline.js';
import { s1, s2, s3, s4, s5, s6, s7, s8, s9, s10a, s10b, napScene, eyesECU, s12, s13, loopGate } from './rscenes.js';
import { strata as strataArt } from './fx2d.js';
const strata = () => L.layer('strata', W, 900, strataArt);

const SHOTS = [[-9, s1], [CUT.s2, s2], [CUT.s3, s3], [CUT.s4, s4], [CUT.s5, s5], [CUT.s6, s6], [CUT.s7, s7], [CUT.s8, s8], [CUT.s9, s9], [CUT.s10, s10a], [37.62, s10b], [39.15, napScene], [43.3, eyesECU], [44.62, napScene], [CUT.s12, s12], [CUT.s13, s13]];
const shotAt = (t) => { let f = s1; for (const [a, s] of SHOTS) if (t >= a) f = s; return f; };
// whips: [cut, duration, direction the camera travels, from, to, connector height]
const WHIP = [[CUT.s2, 0.5, 'down', s1, s2, 900], [CUT.s3, 0.36, 'right', s2, s3, 0], [CUT.s4, 0.36, 'right', s3, s4, 0], [CUT.s5, 0.44, 'down', s4, s5, 0], [CUT.s6, 0.48, 'up', s5, s6, 0], [37.62, 0.3, 'right', s10a, s10b, 0], [39.15, 0.32, 'right', s10b, napScene, 0]];
const DISS = [[CUT.s7, 0.36, s6, null], [CUT.s10, 0.34, s9, s10a]]; // dip to black / warm dissolve
const mk = () => Object.assign(document.createElement('canvas'), { width: W, height: H });
const bA = mk(), bB = mk(), bM = mk();
const into = (cv, fn, t) => { const g = cv.getContext('2d'), p = L.setCtx(g); g.setTransform(1, 0, 0, 1, 0, 0); g.globalAlpha = 1; g.globalCompositeOperation = 'source-over'; g.clearRect(0, 0, W, H); g.save(); fn(t); g.restore(); L.setCtx(p); return cv; };

function picture(t, g) {
  for (const [T, d, dir, A, B, conn] of WHIP) if (abs(t - T) < d / 2) {
    into(bA, A, t); into(bB, B, t); const vert = dir !== 'right', S = vert ? H : W, D = S + conn, N = 22, e = (x) => { const p = clamp((x - T + d / 2) / d); return p < 0.5 ? 8 * p ** 4 : 1 - 8 * (1 - p) ** 4; };
    for (let k = 0; k < N; k++) { const o = e(t + ((k / N) * 0.85) / FPS) * D, sg = dir === 'up' ? -1 : 1; g.globalAlpha = 1 / (k + 1); const put = (im, q, h = S) => { if (q > S || q + h < 0) return; const v = sg > 0 ? q : S - q - h; if (vert) g.drawImage(im, 0, v); else g.drawImage(im, v, 0); }; put(bA, -o); if (conn) put(strata(), S - o, conn); put(bB, D - o); }
    g.globalAlpha = 1; return;
  }
  for (const [T, d, A, B] of DISS) if (abs(t - T) < d / 2) { const p = (t - T + d / 2) / d; if (!B) { into(bA, t < T ? A : shotAt(t), t); g.drawImage(bA, 0, 0); if (t < T) { g.fillStyle = al('#000000', E.inQ(p * 2)); g.fillRect(0, 0, W, H); } return; } into(bA, A, t); into(bB, B, t); g.drawImage(bA, 0, 0); g.globalAlpha = E.ioS(p); g.drawImage(bB, 0, 0); g.globalAlpha = 1; g.fillStyle = al('#fff0c4', min(1, 1.12 * sin(PI * p) ** 1.3)); g.fillRect(0, 0, W, H); return; }
  into(bM, shotAt(t), t); g.drawImage(bM, 0, 0);
}

// ------------------------------------------------------------------ captions
let BLOCKS = [];
const LAYOUT = [[3, 2, 2], [2, 2, 2], [2, 2, 2], [2, 2, 2], [2, 3, 2], [3, 2, 2], [2, 1], [1, 1], [1], [2, 2, 1], [3, 2], [3], [2, 2], [3], [3, 2], [1, 2], [2, 1], [3, 2], [2, 2, 3], [3, 2], [2]];
export function buildCaptions(words) {
  let i = 0; BLOCKS = LAYOUT.map((rows) => ({ rows: rows.map((n) => words.slice(i, (i += n)).map(([w, a, b]) => ({ w: w.toUpperCase(), a, b }))) }));
  if (i !== words.length) console.error('caption layout covers', i, 'of', words.length);
  BLOCKS.forEach((b, k) => { const all = b.rows.flat(); b.t0 = all[0].a; b.end = all[all.length - 1].b; b.hook = k === 0; b.w12 = k === 18; }); BLOCKS.forEach((b, k) => { const nx = BLOCKS[k + 1]; const cut = Object.values(CUT).find((x) => x > b.end) ?? 99; b.t1 = min(b.w12 ? 49.66 : 99, b.end + (b.hook ? 0.12 : 1.3), nx ? nx.t0 - 0.05 : DUR - 0.42, cut - 0.02); });
}
const CY = 1392;
function captions(g, t) {
  for (const b of BLOCKS) { if (t < b.t0 - 0.05 && !b.hook) continue; if (t > b.t1 + 0.09) continue;
    if (!b.size) { g.font = '100px Lucky'; const w = max(...b.rows.map((r) => g.measureText(r.map((x) => x.w).join(' ')).width)); b.size = Math.floor(min(b.rows.length === 1 ? 150 : b.rows.length === 2 ? 136 : 120, 86400 / w)); g.font = `${b.size}px Lucky`; const sp = b.size * 0.31; b.rows.forEach((r) => { let x = 0; r.forEach((o) => { o.wd = g.measureText(o.w).width; o.x = x + o.wd / 2; x += o.wd + sp; }); r.tot = x - sp; }); }
    const S = b.size, lh = S * 0.99, y0 = CY - ((b.rows.length - 1) * lh) / 2 + S * 0.36, out = clamp((t - b.t1) / 0.09), items = [];
    b.rows.forEach((r, j) => r.forEach((o, i) => { const q = t - o.a + 0.045, k = b.hook ? 1 + 0.17 * (q > 0 ? Math.exp(-q * 7) * Math.cos(q * 16) : 0) : q <= 0 ? 0 : spring(q, 700, 37), live = q > 0 && t < o.b + 0.05 ? 1.035 : 1; if (k > 0.01) items.push({ o, x: 540 - r.tot / 2 + o.x, y: y0 + j * lh, k: k * live * (1 - 0.3 * out), r: (b.hook ? 0 : (1 - min(1, k)) * (i % 2 ? 0.22 : -0.22)) + (i % 2 ? 0.012 : -0.012) }); }));
    g.save(); g.globalAlpha = 1 - out; g.textAlign = 'center'; g.textBaseline = 'alphabetic'; g.lineJoin = 'round'; g.miterLimit = 2; g.font = `${S}px Lucky`;
    const each = (fn) => items.forEach((q) => { g.save(); g.translate(q.x, q.y - S * 0.36); g.rotate(q.r); g.scale(q.k, q.k); g.translate(0, S * 0.36); fn(q.o.w); g.restore(); });
    g.strokeStyle = '#000000'; g.fillStyle = '#000000'; g.lineWidth = S * 0.3; each((w) => g.strokeText(w, 0, S * 0.075)); g.lineWidth = S * 0.27; each((w) => g.strokeText(w, 0, 0)); g.fillStyle = '#ffffff'; each((w) => g.fillText(w, 0, 0)); g.restore(); }
}

// ------------------------------------------------------------------ frame
export function frame(m, t) {
  m.setTransform(1, 0, 0, 1, 0, 0); m.globalAlpha = 1; m.globalCompositeOperation = 'source-over'; picture(t, m); captions(m, t);
  // loop: the pot's light opens like an iris onto the first shot, which is already moving
  const LP = 0.46, p = (t - (DUR - LP)) / LP; if (p <= 0) return;
  const q = E.inQ(clamp(p * 1.03)), [gx, gy] = loopGate, R = q * 1720, cx = lerp(gx, 540, q), cy = lerp(gy, 960, q); into(bB, s1, t - DUR); captions(bB.getContext('2d'), t - DUR); m.save(); const n = 72, path = (rr) => { m.beginPath(); for (let k = 0; k <= n; k++) { const a = (k / n) * TAU, w = 1 + 0.05 * sin(a * 7 + t * 14) * (1 - q), x = cx + cos(a) * rr * w, y = cy + sin(a) * rr * w; k ? m.lineTo(x, y) : m.moveTo(x, y); } m.closePath(); };
  for (const [w, col] of [[90, '#0d4a1e'], [62, '#5dff3c'], [26, '#f0ffc0']]) { path(R + w * (1 - q * 0.7)); m.fillStyle = col; m.fill(); } path(R); m.clip(); m.drawImage(bB, 0, 0); m.restore();
}
export async function start() {
  const q = new URLSearchParams(location.search), cv = document.getElementById('film'), m = cv.getContext('2d', { alpha: false }); cv.width = W; cv.height = H;
  await document.fonts.load('100px Lucky'); const T = await (await fetch('../audio/timing.json')).json(); buildCaptions(T.words);
  window.seek = (t) => frame(m, t); window.DUR = DUR; window.seek(0); window.ready = 1;
  if (q.get('render')) return; // preview player: click to play / pause, arrows step a frame
  const a = new Audio('../audio/mix.wav'); let on = 0; const loop = () => { if (!on) return; window.seek(a.currentTime % DUR); requestAnimationFrame(loop); }; cv.onclick = () => { on = !on; if (on) { a.play(); loop(); } else a.pause(); }; onkeydown = (e) => { const d = { ArrowRight: 1, ArrowLeft: -1 }[e.code]; if (d) { a.currentTime = clamp(a.currentTime + d / FPS, 0, DUR); window.seek(a.currentTime); } };
}
