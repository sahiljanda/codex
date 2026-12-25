// lib.js — drawing + timing toolkit. Everything is a pure function of time: no Math.random, no timers.
export const W = 1080, H = 1920, TAU = Math.PI * 2, PI = Math.PI;
export let c = null;
export const setCtx = (x) => { const p = c; c = x; return p; };

// ------------------------------------------------------------ math + easing
export const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
export const lerp = (a, b, t) => a + (b - a) * t;
export const lp = (p, q, t) => p.map((v, i) => (typeof v === 'number' ? lerp(v, q[i], t) : v));
export const lpts = (A, B, t) => A.map((p, i) => lp(p, B[i], t));
export const prog = (t, a, b) => clamp((t - a) / (b - a));
export const fract = (x) => x - Math.floor(x);
export const sin = Math.sin, cos = Math.cos, abs = Math.abs, max = Math.max, min = Math.min;
export const E = {
  inQ: (t) => t * t, outQ: (t) => 1 - (1 - t) ** 2, inC: (t) => t ** 3, outC: (t) => 1 - (1 - t) ** 3,
  ioC: (t) => (t < 0.5 ? 4 * t ** 3 : 1 - (-2 * t + 2) ** 3 / 2),
  ioQ: (t) => (t < 0.5 ? 2 * t * t : 1 - (-2 * t + 2) ** 2 / 2),
  outE: (t) => (t >= 1 ? 1 : 1 - 2 ** (-10 * t)), inE: (t) => (t <= 0 ? 0 : 2 ** (10 * t - 10)),
  ioS: (t) => -(Math.cos(PI * t) - 1) / 2,
  outB: (t, s = 1.9) => 1 + (s + 1) * (t - 1) ** 3 + s * (t - 1) ** 2,
  inB: (t, s = 1.7) => (s + 1) * t * t * t - s * t * t,
};
export const ss = (t, a, b) => { const p = prog(t, a, b); return p * p * (3 - 2 * p); };
export const ease = (t, a, b, f = E.ioC) => f(prog(t, a, b));
// closed-form damped spring step (0 -> 1), t in seconds since the step
export function spring(t, k = 260, d = 13) {
  if (t <= 0) return 0;
  const w0 = Math.sqrt(k), z = d / (2 * w0);
  if (z < 1) { const wd = w0 * Math.sqrt(1 - z * z); return 1 - Math.exp(-z * w0 * t) * (Math.cos(wd * t) + (z * w0 / wd) * Math.sin(wd * t)); }
  return 1 - Math.exp(-w0 * t) * (1 + w0 * t);
}
export const ring = (t, f = 4, d = 6) => (t < 0 ? 0 : Math.exp(-d * t) * Math.sin(TAU * f * t));
export const wob = (t, f = 4, d = 6) => (t < 0 ? 0 : Math.exp(-d * t) * Math.cos(TAU * f * t));
export function kf(t, keys, e = E.ioC) {
  if (t <= keys[0][0]) return keys[0][1];
  for (let i = 1; i < keys.length; i++) if (t <= keys[i][0]) {
    const [a, v] = keys[i - 1], [b, w, f] = keys[i], p = (f || e)((t - a) / (b - a));
    return Array.isArray(v) ? v.map((x, k) => lerp(x, w[k], p)) : lerp(v, w, p);
  }
  return keys[keys.length - 1][1];
}
export function hash(i, s = 1) {
  let a = (i * 374761393 + s * 668265263) | 0; a = (a + 0x6D2B79F5) | 0;
  let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
  return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
}
export const hr = (i, s, a, b) => a + (b - a) * hash(i, s);
export function noise(x, s = 1) { const i = Math.floor(x), f = x - i, u = f * f * (3 - 2 * f); return lerp(hash(i, s), hash(i + 1, s), u) * 2 - 1; }
// eyelid closure 0..1, guaranteed to blink at least about every 2 s
export function blinkAt(t, s = 1) {
  const p = 1.5 + hash(s, 77) * 0.9, u = t + hash(s, 78) * p, k = Math.floor(u / p), x = u - k * p - hash(k, s + 5) * 0.4;
  return x > 0 && x < 0.17 ? Math.sin(PI * x / 0.17) ** 0.7 : 0;
}

// ------------------------------------------------------------ colour
export const rgb = (h) => { const n = parseInt(h.slice(1), 16); return h.length === 4 ? [((n >> 8) & 15) * 17, ((n >> 4) & 15) * 17, (n & 15) * 17] : [n >> 16, (n >> 8) & 255, n & 255]; };
const mc = new Map();
export function mix(a, b, t) {
  t = clamp(t); const k = a + b + ((t * 200) | 0); let v = mc.get(k);
  if (!v) { const A = rgb(a), B = rgb(b); v = '#' + A.map((x, i) => Math.round(lerp(x, B[i], t)).toString(16).padStart(2, '0')).join(''); mc.set(k, v); }
  return v;
}
export const al = (h, a) => { const [r, g, b] = rgb(h); return `rgba(${r},${g},${b},${clamp(a)})`; };
export const dk = (h, k = 0.25) => mix(h, '#0c0820', k), lt = (h, k = 0.3) => mix(h, '#ffffff', k);
export function vgrad(y0, y1, stops) { const g = c.createLinearGradient(0, y0, 0, y1); stops.forEach(([o, k]) => g.addColorStop(o, k)); return g; }
export function lgrad(x0, y0, x1, y1, stops) { const g = c.createLinearGradient(x0, y0, x1, y1); stops.forEach(([o, k]) => g.addColorStop(o, k)); return g; }
export function rgrad(x, y, r0, r1, stops) { const g = c.createRadialGradient(x, y, r0, x, y, r1); stops.forEach(([o, k]) => g.addColorStop(o, k)); return g; }

// ------------------------------------------------------------ paths
export const OUT = '#150e20';
export const ell = (x, y, rx, ry = rx, r = 0) => { const p = new Path2D(); p.ellipse(x, y, max(0.01, rx), max(0.01, ry), r, 0, TAU); return p; };
export const rr = (x, y, w, h, r = 0) => { const p = new Path2D(); p.roundRect(x, y, w, h, r); return p; };
export const uni = (...ps) => { const p = new Path2D(); ps.forEach((q) => p.addPath(q)); return p; };
// Catmull-Rom through points; a third element truthy makes that point a sharp corner.
export function blob(pts, closed = true, k = 1 / 6) {
  const p = new Path2D(), n = pts.length, g = (i) => (closed ? pts[(i + n) % n] : pts[clamp(i, 0, n - 1)]);
  p.moveTo(pts[0][0], pts[0][1]);
  for (let i = 0; i < (closed ? n : n - 1); i++) {
    const a = g(i - 1), b = g(i), d = g(i + 1), e = g(i + 2);
    const x1 = b[2] ? b[0] + (d[0] - b[0]) * 0.12 : b[0] + (d[0] - a[0]) * k, y1 = b[2] ? b[1] + (d[1] - b[1]) * 0.12 : b[1] + (d[1] - a[1]) * k;
    const x2 = d[2] ? d[0] - (d[0] - b[0]) * 0.12 : d[0] - (e[0] - b[0]) * k, y2 = d[2] ? d[1] - (d[1] - b[1]) * 0.12 : d[1] - (e[1] - b[1]) * k;
    p.bezierCurveTo(x1, y1, x2, y2, d[0], d[1]);
  }
  if (closed) p.closePath();
  return p;
}
export const curve = (pts) => blob(pts, false);
export function poly(pts, closed = true) { const p = new Path2D(); pts.forEach(([x, y], i) => (i ? p.lineTo(x, y) : p.moveTo(x, y))); if (closed) p.closePath(); return p; }
// polygon with rounded corners
export function soft(pts, r = 10) {
  const p = new Path2D(), n = pts.length, m = (a, b) => [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2], s = m(pts[n - 1], pts[0]);
  p.moveTo(s[0], s[1]);
  for (let i = 0; i < n; i++) { const a = pts[i], b = pts[(i + 1) % n], e = m(a, b); p.arcTo(a[0], a[1], e[0], e[1], a[2] !== undefined ? a[2] : r); p.lineTo(e[0], e[1]); }
  p.closePath(); return p;
}
// dense Catmull-Rom sampling of a spine: returns n+1 points
export function dens(pts, n = 24) {
  const out = [], m = pts.length - 1, g = (i) => pts[clamp(i, 0, m)];
  for (let j = 0; j <= n; j++) {
    const u = (j / n) * m, i = min(Math.floor(u), m - 1), t = u - i, a = g(i - 1), b = g(i), d = g(i + 1), e = g(i + 2);
    out.push([0, 1].map((k) => 0.5 * (2 * b[k] + (d[k] - a[k]) * t + (2 * a[k] - 5 * b[k] + 4 * d[k] - e[k]) * t * t + (3 * b[k] - a[k] - 3 * d[k] + e[k]) * t ** 3)));
  }
  return out;
}
export function frame(sp, i) { // tangent + normal at a dense spine sample
  const a = sp[max(0, i - 1)], b = sp[min(sp.length - 1, i + 1)], l = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1;
  const tx = (b[0] - a[0]) / l, ty = (b[1] - a[1]) / l; return { tx, ty, nx: -ty, ny: tx };
}
// tapered ribbon along a spine. wf(s) or array = half width. Rounded caps.
export function ribbon(pts, wf, n = 16, capA = 0.9, capB = 0.9) {
  const sp = pts.length > 6 ? pts : dens(pts, n), m = sp.length - 1;
  const w = typeof wf === 'function' ? wf : (s) => { const u = s * (wf.length - 1), i = min(Math.floor(u), wf.length - 2); return lerp(wf[i], wf[i + 1], u - i); };
  const L = [], R = [];
  for (let i = 0; i <= m; i++) { const f = frame(sp, i), h = w(i / m); L.push([sp[i][0] + f.nx * h, sp[i][1] + f.ny * h]); R.push([sp[i][0] - f.nx * h, sp[i][1] - f.ny * h]); }
  const a = frame(sp, 0), b = frame(sp, m), wa = w(0), wb = w(1);
  return blob([...L, [sp[m][0] + b.tx * wb * capB, sp[m][1] + b.ty * wb * capB], ...R.reverse(), [sp[0][0] - a.tx * wa * capA, sp[0][1] - a.ty * wa * capA]]);
}

// ------------------------------------------------------------ ink + paint
export function ink(p, fill, lw = 7, col = OUT) {
  c.lineJoin = 'round'; c.lineCap = 'round';
  if (lw) { c.strokeStyle = col; c.lineWidth = lw * 2; c.stroke(p); }
  if (fill) { c.fillStyle = fill; c.fill(p); }
}
export const fillP = (p, f) => { c.fillStyle = f; c.fill(p); };
export function line(p, col, w = 6, cap = 'round') { if (Array.isArray(p)) p = curve(p); c.lineJoin = 'round'; c.lineCap = cap; c.strokeStyle = col; c.lineWidth = w; c.stroke(p); }
export function inside(p, fn) { c.save(); c.clip(p); fn(); c.restore(); }
// outline-then-colour stroke limb: rubber hose with blocky width
export function hose(pts, w, col, lw = 7, out = OUT, cap = 'round') { const p = curve(pts); line(p, out, w + lw * 2, cap); line(p, col, w, cap); }
export function at(x, y, o, fn) {
  if (typeof o === 'function') { fn = o; o = {}; }
  c.save(); c.translate(x, y); if (o.r) c.rotate(o.r);
  if (o.k) c.transform(1, 0, o.k, 1, 0, 0);
  const s = o.s ?? 1; c.scale(s * (o.sx ?? 1), s * (o.sy ?? 1)); if (o.a !== undefined) c.globalAlpha *= clamp(o.a); fn(); c.restore();
}
export const op = (m, fn) => { const p = c.globalCompositeOperation; c.globalCompositeOperation = m; fn(); c.globalCompositeOperation = p; };
export const alpha = (a, fn) => { if (a <= 0) return; const p = c.globalAlpha; c.globalAlpha = p * min(1, a); fn(); c.globalAlpha = p; };

// soft radial light sprite, cached per colour
const gs = new Map();
function gsprite(col) {
  let s = gs.get(col);
  if (!s) {
    s = document.createElement('canvas'); s.width = s.height = 256; const g = s.getContext('2d'), r = g.createRadialGradient(128, 128, 0, 128, 128, 128), k = rgb(col).join(',');
    for (let i = 0; i <= 10; i++) { const u = i / 10; r.addColorStop(u, `rgba(${k},${((1 - u) ** 2.2).toFixed(4)})`); }
    g.fillStyle = r; g.fillRect(0, 0, 256, 256); gs.set(col, s);
  }
  return s;
}
export function glow(x, y, r, col, a = 1, ry = r, mode = 'lighter') {
  if (a <= 0.003 || r <= 0) return;
  const pm = c.globalCompositeOperation, pa = c.globalAlpha; c.globalCompositeOperation = mode; c.globalAlpha = pa * min(1, a);
  c.drawImage(gsprite(col), x - r, y - ry, r * 2, ry * 2); c.globalCompositeOperation = pm; c.globalAlpha = pa;
}
export const puff = (x, y, r, col, a = 1, ry = r) => glow(x, y, r, col, a, ry, 'source-over');
export function glowLine(p, col, w = 5, a = 1, core = '#ffffff') {
  if (a <= 0.01) return; if (Array.isArray(p)) p = poly(p, false);
  op('lighter', () => { for (let i = 0; i < 11; i++) { const u = i / 10; line(p, al(col, (0.022 + 0.09 * u ** 3) * a), w * (1.35 + 6.2 * (1 - u) ** 1.35)); } });
  line(p, al(mix(col, core, 0.45), a), w);
}
// first `k` (0..1) of a polyline
export function part(pts, k) {
  if (k >= 1) return pts; const ls = []; let L = 0;
  for (let i = 1; i < pts.length; i++) { const l = Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]); ls.push(l); L += l; }
  let d = L * max(0, k); const out = [pts[0]];
  for (let i = 1; i < pts.length; i++) { if (d >= ls[i - 1]) { out.push(pts[i]); d -= ls[i - 1]; } else { const u = d / ls[i - 1]; out.push(lp(pts[i - 1], pts[i], u)); break; } }
  return out;
}

// ------------------------------------------------------------ layers
const LAY = new Map();
export function layer(key, w, h, draw) { // static art, painted once per page and reused
  let l = LAY.get(key);
  if (!l) { l = document.createElement('canvas'); l.width = w; l.height = h; const p = setCtx(l.getContext('2d')); draw(w, h); setCtx(p); LAY.set(key, l); }
  return l;
}
const pool = []; let depth = 0;
// draw into an offscreen group; `after` paints on top of only the drawn pixels (lighting / tint)
export function group(draw, after, a = 1, mode = 'source-over', filter = null) {
  const s = pool[depth] || (pool[depth] = Object.assign(document.createElement('canvas'), { width: W, height: H })); depth++;
  const g = s.getContext('2d'), prev = c; g.setTransform(1, 0, 0, 1, 0, 0); g.globalAlpha = 1; g.globalCompositeOperation = 'source-over'; g.clearRect(0, 0, W, H);
  g.setTransform(prev.getTransform()); setCtx(g); g.save(); draw(); g.restore();
  if (after) { g.save(); g.setTransform(1, 0, 0, 1, 0, 0); g.globalCompositeOperation = 'source-atop'; after(); g.restore(); }
  setCtx(prev); depth--; prev.save(); prev.setTransform(1, 0, 0, 1, 0, 0); prev.globalAlpha = a; prev.globalCompositeOperation = mode; if (filter) prev.filter = filter; prev.drawImage(s, 0, 0); prev.restore();
}
export const cover = (f) => { c.fillStyle = f; c.fillRect(-500, -500, W + 1000, H + 1000); };
export const box = (f, x, y, w, h) => { c.fillStyle = f; c.fillRect(x, y, w, h); };

// ------------------------------------------------------------ camera
// world point (x, y) lands at the frame's focus; p = parallax factor of the layer (1 = action plane)
export function cam(o, p, fn) {
  const { x = 540, y = 960, z = 1, r = 0, fx = 540, fy = 960 } = o;
  c.save(); c.translate(fx, fy); c.rotate(r); const k = 1 + (z - 1) * lerp(0.35, 1, clamp(p)) * (p > 1 ? p : 1);
  c.scale(k, k); c.translate(-(fx + (x - fx) * p), -(fy + (y - fy) * p)); fn(); c.restore();
}
export const quake = (t, a, f = 22, s = 3) => [a * noise(t * f, s), a * noise(t * f, s + 9), a * 0.0006 * noise(t * f * 0.8, s + 17)];

// ------------------------------------------------------------ particles
// closed-form burst: fn(x, y, u(life 0..1), i, vx, vy, age)
export function burst(t, t0, o, fn) {
  const { n = 20, s = 1, x = 0, y = 0, v = [300, 700], a = [0, TAU], g = 900, life = [0.6, 1.1], drag = 0, delay = 0 } = o, dt = t - t0; if (dt < 0) return;
  for (let i = 0; i < n; i++) {
    const age = dt - hash(i, s + 4) * delay, L = hr(i, s, life[0], life[1]); if (age < 0 || age > L) continue;
    const an = hr(i, s + 1, a[0], a[1]), sp = hr(i, s + 2, v[0], v[1]), k = drag ? (1 - Math.exp(-drag * age)) / drag : age;
    fn(x + Math.cos(an) * sp * k, y + Math.sin(an) * sp * k + 0.5 * g * age * age, age / L, i, Math.cos(an) * sp, Math.sin(an) * sp + g * age, age);
  }
}
// endless stream: fn(u(life 0..1), i, cycle, rnd)
export function stream(t, n, s, per, fn) { for (let i = 0; i < n; i++) { const L = hr(i, s, per[0], per[1]), q = t / L + hash(i, s + 3), k = Math.floor(q); fn(q - k, i, k, (m) => hash(i * 131 + k * 17 + m, s + 11)); } }
export function star(x, y, r, col, rot = 0, k = 0.28, n = 4) { const p = []; for (let i = 0; i < n * 2; i++) { const a = rot + (i / (n * 2)) * TAU, q = i % 2 ? r * k : r; p.push([x + Math.sin(a) * q, y - Math.cos(a) * q]); } fillP(poly(p), col); }

// film finish: vignette + a breath of noise (kills banding in the dark scenes)
let NOISE = null;
export function finish(t, vig = 0.45, tintCol = '#05030c', grain = 0.05) {
  c.fillStyle = rgrad(540, 900, 620, 1280, [[0, al(tintCol, 0)], [0.55, al(tintCol, vig * 0.35)], [1, al(tintCol, vig)]]); c.fillRect(0, 0, W, H);
  if (!NOISE) { NOISE = document.createElement('canvas'); NOISE.width = NOISE.height = 256; const g = NOISE.getContext('2d'), d = g.createImageData(256, 256); for (let i = 0; i < 65536; i++) { const v = (hash(i, 9) * 255) | 0; d.data[i * 4] = d.data[i * 4 + 1] = d.data[i * 4 + 2] = v; d.data[i * 4 + 3] = 255; } g.putImageData(d, 0, 0); }
  const f = Math.round(t * 30); c.save(); c.globalAlpha = grain; c.globalCompositeOperation = 'overlay'; c.translate(-((f * 97) % 256), -((f * 57) % 256)); c.fillStyle = c.createPattern(NOISE, 'repeat'); c.fillRect(0, 0, W + 256, H + 256); c.restore();
}
