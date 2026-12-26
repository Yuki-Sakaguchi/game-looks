// 「歩いて 話す」ゲーム（games/07-touge-juku の game.js を 使う 物）を、台本どおりに 自動で 遊ばせて MP4 の 動画に する。
// ブラウザの 時計を 1/60 秒ずつ 進めて 1 コマずつ 撮るので、遅い 機械でも 動画の 速さは ほんとうの 速さに なる（描く 速さの 確かめには ならない）。
//
//   node tools/play_video.mjs <ページ> <出力.mp4> <台本.json> [幅x高さ] [--fps 30] [--crf 24]
//   例: node tools/play_video.mjs "games/07-touge-juku/index.html?step=0&at=.1,0,180" tools/out/touge-play.mp4 games/07-touge-juku/video.json
//
// 台本は 動きの ならび（JSON の 配列）。座標は 世界の x, z。
//   { "wait": 秒 }                         その場で 待つ
//   { "go": [x, z], "run": true }          そこまで 歩く（run で 走る）。かべに 当たって 進めなく なったら 次へ。"m": 0〜1 で スティックを たおす 大きさ（ゆっくり 歩く）
//   { "talk": "名前" }                     その人の ほうへ 歩き、話しかけて、全部の 文を 読みおえるまで 進める（名前の ない 物は "talk": [x, z]）
//   { "card": 秒 }                         まん中の 窓を その秒だけ 見せて とじる
// 文は 1 ページごとに、出きってから hold 秒（既定 1.3）待って 送る。台本の 先頭に { "hold": 秒 } で かえられる。
// ffmpeg（/usr/bin/ffmpeg）を 使う。three.js は tools/node_modules から わたす（cap.mjs と 同じ）。
import { createRequire } from 'node:module';
import http from 'http'; import fs from 'fs'; import path from 'path'; import os from 'os'; import { execFileSync } from 'child_process';
const { chromium } = createRequire(import.meta.url)('playwright');
const REPO = path.resolve(path.dirname(new URL(import.meta.url).pathname), '..');
const args = process.argv.slice(2), opt = k => { const i = args.indexOf(k); if (i < 0) return null; const v = args[i + 1]; args.splice(i, 2); return v; };
const FPS = +(opt('--fps') || 30), CRF = +(opt('--crf') || 24);
const [rel, outFile, planFile, size = '960x720'] = args;
if (!rel || !outFile || !planFile) { console.log('使い方: node tools/play_video.mjs <ページ> <出力.mp4> <台本.json> [幅x高さ] [--fps 30] [--crf 24]'); process.exit(1); }
const [W, Hh] = size.split('x').map(Number), plan = JSON.parse(fs.readFileSync(path.resolve(REPO, planFile), 'utf8'));
const STEP = Math.round(60 / FPS);   // 1 コマ 撮るごとに 進める 1/60 秒の 数

// ---- ページを 出す 小さな サーバー ----
const MIME = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.mjs': 'text/javascript', '.json': 'application/json', '.png': 'image/png', '.jpg': 'image/jpeg', '.gif': 'image/gif', '.glb': 'model/gltf-binary', '.bin': 'application/octet-stream' };
const server = http.createServer((req, res) => { const p = path.join(REPO, decodeURIComponent(req.url.split('?')[0])); if (!p.startsWith(REPO) || !fs.existsSync(p) || fs.statSync(p).isDirectory()) { res.writeHead(404); res.end(); return; }
  res.writeHead(200, { 'content-type': MIME[path.extname(p)] || 'application/octet-stream' }); res.end(fs.readFileSync(p)); });
await new Promise(r => server.listen(0, '127.0.0.1', r)); const base = `http://127.0.0.1:${server.address().port}/`;
const browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const page = await (await browser.newContext({ viewport: { width: W, height: Hh }, deviceScaleFactor: 1 })).newPage(); page.setDefaultTimeout(0);
const errs = []; page.on('pageerror', e => errs.push(e.message)); page.on('console', m => { if (m.type() === 'error') errs.push(m.text()); });
const TD = path.join(REPO, 'tools/node_modules/three'), CDN = /^https:\/\/cdn\.jsdelivr\.net\/npm\/three@0\.160\.0\//;
if (fs.existsSync(TD)) await page.route(CDN, route => route.fulfill({ status: 200, contentType: 'text/javascript', body: fs.readFileSync(path.join(TD, route.request().url().replace(CDN, ''))), headers: { 'access-control-allow-origin': '*' } }));
await page.addInitScript(() => {
  // 仮想の 時計（cap.mjs と 同じ）。最後の 1 コマだけ 絵を 描く
  let now = 0, q = [], id = 0; const D0 = Date.now(); performance.now = () => now; Date.now = () => D0 + now;
  window.requestAnimationFrame = f => { q.push([++id, f]); return id; }; window.cancelAnimationFrame = i => { q = q.filter(e => e[0] !== i); };
  window.__skip = false;
  for (const C of [window.WebGLRenderingContext, window.WebGL2RenderingContext]) if (C) for (const m of ['drawArrays', 'drawElements', 'drawArraysInstanced', 'drawElementsInstanced', 'drawRangeElements', 'clear']) { const f = C.prototype[m]; if (f) C.prototype[m] = function (...a) { if (!window.__skip) return f.apply(this, a); }; }
  window.__step = (n, draw = 1) => { for (let k = 0; k < n; k++) { window.__skip = k < n - draw; now += 1000 / 60; const cur = q; q = []; for (const [, f] of cur) f(now); } window.__skip = false; };
});
await page.goto(base + rel); await page.waitForLoadState('networkidle'); await page.waitForFunction(() => !document.documentElement.dataset.loading, null, { polling: 50, timeout: 60000 }); await page.waitForTimeout(500);
await page.evaluate(() => { window.__inp = null; __touge.input = () => window.__inp; });

// ---- 1 コマ 進めて 撮る ----
const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'play-video-')); let nF = 0;
async function frame(inp = null) {
  const s = await page.evaluate(([inp, n]) => { window.__inp = inp; __step(n); const G = __touge, st = G.state, near = G.near();
    return { x: st.x, z: st.z, talking: !!st.talking, full: st.talking ? st.shown >= st.full.length : false, last: st.talking ? st.page >= st.pages.length - 1 : false,
      near: near ? (near.name || `${near.o.position.x.toFixed(2)},${near.o.position.z.toFixed(2)}`) : null }; }, [inp, STEP]);
  await page.screenshot({ path: path.join(tmp, `f${String(nF++).padStart(5, '0')}.jpg`), type: 'jpeg', quality: 92 });
  return s;
}
const toInput = (dx, dz, run, m = 1) => { const l = (Math.hypot(dx, dz) || 1) / m; return { ix: dx / l, iz: -dz / l, run: !!run }; };   // カメラは 通りの 奥（−z）を 向いた まま
const where = async who => page.evaluate(w => { if (Array.isArray(w)) return { x: w[0], z: w[1] }; const n = __touge.npcs.find(k => k.name === w); return n && { x: n.o.position.x, z: n.o.position.z }; }, who);
const nameOf = who => Array.isArray(who) ? `${(+who[0]).toFixed(2)},${(+who[1]).toFixed(2)}` : who;

let s = await frame(), hold = 1.3;
for (const a of plan) {
  if (a.hold != null) hold = a.hold;
  if (a.wait != null) for (let i = 0; i < a.wait * FPS; i++) s = await frame();
  if (a.go) { let stuck = 0, px = s.x, pz = s.z;
    for (let i = 0; i < 40 * FPS; i++) { const dx = a.go[0] - s.x, dz = a.go[1] - s.z; if (Math.hypot(dx, dz) < .35) break;
      s = await frame(toInput(dx, dz, a.run, a.m ?? 1)); stuck = Math.hypot(s.x - px, s.z - pz) < .01 ? stuck + 1 : 0; px = s.x; pz = s.z; if (stuck > FPS) { console.log('  進めない', a.go, s.x.toFixed(2), s.z.toFixed(2)); break; } } }
  if (a.talk) { const want = nameOf(a.talk);
    for (let k = 0; k < 6; k++) {   // 動く 人（走る 子ども）は、止まる あいだに はなれる ことが あるので、近くに いるまで 追いなおす
      for (let i = 0; i < 20 * FPS && s.near !== want; i++) { const p = await where(a.talk); s = await frame(toInput(p.x - s.x, p.z - s.z, false)); }
      for (let i = 0; i < 6; i++) s = await frame();   // 止まってから 話しかける
      if (s.near === want) break; }
    if (s.near !== want) console.log('  とどかない', want, '近くは', s.near);
    await page.evaluate(() => __touge.act()); s = await frame();
    while (s.talking) { while (s.talking && !s.full) s = await frame(); for (let i = 0; i < hold * FPS; i++) s = await frame(); await page.evaluate(() => __touge.act()); s = await frame(); }
    console.log('  話した', want, '→ 物語', await page.evaluate(() => window.__story ? __story() : '-')); }
  if (a.card != null) { for (let i = 0; i < a.card * FPS; i++) s = await frame(); await page.evaluate(() => __touge.act()); s = await frame(); }
}
console.log('コマ', nF, '秒', (nF / FPS).toFixed(1), 'エラー', errs.length, errs.slice(0, 3));
await browser.close(); server.close();
fs.mkdirSync(path.dirname(path.resolve(REPO, outFile)), { recursive: true });
execFileSync('ffmpeg', ['-y', '-loglevel', 'error', '-framerate', String(FPS), '-i', path.join(tmp, 'f%05d.jpg'), '-c:v', 'libx264', '-preset', 'slow', '-crf', String(CRF), '-pix_fmt', 'yuv420p', '-movflags', '+faststart', path.resolve(REPO, outFile)]);
fs.rmSync(tmp, { recursive: true, force: true });
console.log('できた', outFile, (fs.statSync(path.resolve(REPO, outFile)).size / 1e6).toFixed(1), 'MB');
