// Frame-exact renderer (Playwright Chromium -> ffmpeg).
//   node render.mjs                      full film -> out/video.mp4 (picture only)
//   node render.mjs --at 1.2,3.4 out.png [--cols 5] [--scale .36]   contact sheet of moments
//   node render.mjs --range 9:12 out.mp4  a span, with the mix if it exists
import { createRequire } from 'node:module'; import http from 'node:http'; import fs from 'node:fs'; import path from 'node:path'; import os from 'node:os'; import { spawn, execFileSync } from 'node:child_process';
const { chromium } = createRequire(import.meta.url)('playwright'), ROOT = import.meta.dirname, FPS = 30, av = process.argv.slice(2), opt = (n, d) => { const i = av.indexOf('--' + n); return i < 0 ? d : av[i + 1]; };
const MIME = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json', '.woff2': 'font/woff2', '.wav': 'audio/wav' };
const srv = http.createServer((q, r) => { const p = path.join(ROOT, decodeURIComponent(q.url.split('?')[0])); if (!p.startsWith(ROOT) || !fs.existsSync(p) || fs.statSync(p).isDirectory()) { r.writeHead(404); return r.end(); } r.writeHead(200, { 'Content-Type': MIME[path.extname(p)] || 'application/octet-stream' }); fs.createReadStream(p).pipe(r); }); await new Promise((r) => srv.listen(0, '127.0.0.1', r));
const b = await chromium.launch(), url = `http://127.0.0.1:${srv.address().port}/src/index.html?render=1`;
const open = async () => { const p = await b.newPage({ viewport: { width: 1080, height: 1920 }, deviceScaleFactor: 1 }); p.on('pageerror', (e) => console.error('[page]', e.message)); p.on('console', (m) => { if (m.type() === 'error' && !/404/.test(m.text())) console.error('[page]', m.text()); }); await p.goto(url); await p.waitForFunction(() => window.ready, null, { timeout: 60000 }); return p; };
const shot = async (p, t) => { await p.evaluate((t) => window.seek(t), t); return p.screenshot({ type: 'png' }); };
try {
  if (opt('at')) {
    const ts = opt('at').split(',').map(Number), out = av.find((a) => a.endsWith('.png')), dir = fs.mkdtempSync(path.join(os.tmpdir(), 'sheet-')), n = Math.min(4, ts.length), ps = await Promise.all(Array.from({ length: n }, open)); let k = 0;
    await Promise.all(ps.map(async (p) => { while (k < ts.length) { const i = k++; fs.writeFileSync(path.join(dir, `f${String(i).padStart(3, '0')}.png`), await shot(p, ts[i])); } })); const cols = +opt('cols', Math.min(5, ts.length)), s = +opt('scale', 0.36);
    execFileSync('ffmpeg', ['-hide_banner', '-loglevel', 'error', '-y', '-framerate', '1', '-i', path.join(dir, 'f%03d.png'), '-frames:v', '1', '-vf', `scale=${Math.round(1080 * s / 2) * 2}:-2:flags=area,pad=iw+6:ih+6:3:3:0x777777,tile=${cols}x${Math.ceil(ts.length / cols)}`, out]); fs.rmSync(dir, { recursive: true }); console.log(out);
  } else {
    const DUR = 54.3, [a, z] = (opt('range', `0:${DUR}`)).split(':').map(Number), f0 = Math.round(a * FPS), n = Math.round(z * FPS) - f0, out = av.find((x) => x.endsWith('.mp4')) || path.join(ROOT, 'out/video.mp4'), mix = path.join(ROOT, 'audio/mix.wav'), aud = opt('range') && fs.existsSync(mix) ? ['-ss', String(a), '-t', String(n / FPS), '-i', mix] : [];
    const ff = spawn('ffmpeg', ['-hide_banner', '-loglevel', 'error', '-y', '-f', 'image2pipe', '-framerate', String(FPS), '-c:v', 'png', '-i', '-', ...aud, '-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p', '-c:v', 'libx264', '-preset', opt('preset', 'slow'), '-crf', opt('crf', '17'), '-profile:v', 'high', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv', ...(aud.length ? ['-c:a', 'aac', '-b:a', '256k', '-shortest'] : ['-an']), '-movflags', '+faststart', out], { stdio: ['pipe', 'inherit', 'inherit'] }), done = new Promise((r, j) => ff.on('close', (c) => (c ? j(new Error('ffmpeg ' + c)) : r())));
    const N = +opt('workers', 4), ps = await Promise.all(Array.from({ length: N }, open)), ready = new Map(); let next = 0, wr = 0, wait = []; const t0 = Date.now(); let chain = Promise.resolve();
    const flush = async () => { while (ready.has(wr)) { const x = ready.get(wr); ready.delete(wr++); if (!ff.stdin.write(x)) await new Promise((r) => ff.stdin.once('drain', r)); if (wr % 150 === 0) console.log(`${wr}/${n} frames, ${(wr / ((Date.now() - t0) / 1000)).toFixed(1)} fps`); } const w = wait; wait = []; w.forEach((r) => r()); };
    await Promise.all(ps.map(async (p) => { while (next < n) { while (next - wr > N * 8) await new Promise((r) => wait.push(r)); const i = next++; if (i >= n) break; ready.set(i, await shot(p, (f0 + i) / FPS)); chain = chain.then(flush); } })); await chain; ff.stdin.end(); await done; console.log(`${out}: ${n} frames in ${((Date.now() - t0) / 1000).toFixed(0)}s`);
  }
} finally { await b.close(); srv.close(); }
