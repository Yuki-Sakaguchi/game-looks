// 人の 動き（走る・歩く など）を 数と 動画で 確かめる 道具。作り方は .claude/skills/natural-motion/SKILL.md
//
//   node tools/motion.mjs gait <調整室の ページ> [--move 1] [--n 24]
//       1 周（位相 0〜2π）を n コマに 分けて、腰の 高さ・左右の 足の うらの 高さ・頭の 高さ・右手の 前後と 高さを 表に する。
//       地面に ついて いる 足の うらが 0 か（うく・しずむ が ないか）、腰と 頭の 山と 谷が どこか、上下の はばを 見る。
//       ページは window.__H（RIG・HERO が 返す 物: pose・meshes・parts）を 出して いること（見本の hero-lab.html と tools/sheetmodel/check.html?dir=<人の フォルダ> は 出す）。
//       例: node tools/motion.mjs gait games/07-touge-juku/hero-lab.html --move 1
//   node tools/motion.mjs idle <調整室の ページ> [--secs 30] [--step .05]
//       立ち（待機）を 時間で 動かし、1 秒ごとの 腰の 横・高さ・かたむき、左右の 足の うらの 高さ、ひざの 曲げ、頭の 向きを 表に する。
//       足の すべり（地面に ついた 頂点が 次の コマで 横へ 動いた 長さ）の 合計と、いちばん 速い 所（何秒め か）も 出す。0 なら 足は 地面の 同じ 所に ある。
//       例: node tools/motion.mjs idle games/07-touge-juku/hero-lab.html --secs 60
//   node tools/motion.mjs video <ページ> <出力.mp4> [--secs 6] [--slow 1] [--size 640x480] [--fps 30]
//       ページを 仮想の 時計で 進めて 撮る。--slow 2 で 1/2 の 速さ（細かい 動きを 見る）。遅い 機械でも 動画の 速さは 正しい。
//       例: node tools/motion.mjs video "games/07-touge-juku/hero-lab.html?ui=0&move=1&yaw=1.57" tools/out/run-side.mp4 --slow 2
//   node tools/motion.mjs stack <出力.mp4> <動画1> <動画2> … [--label 前,後] [--cols 2]
//       動画を 横に（--cols で 折り返して）ならべ、左上に 名前を 入れる。前と 後を くらべるときに 使う。
//
// three.js は tools/node_modules から わたす（cap.mjs と 同じ）。ffmpeg を 使う。
import { createRequire } from 'node:module';
import http from 'http'; import fs from 'fs'; import path from 'path'; import os from 'os'; import { execFileSync } from 'child_process';
const { chromium } = createRequire(import.meta.url)('playwright');
const REPO = path.resolve(path.dirname(new URL(import.meta.url).pathname), '..');
const args = process.argv.slice(2), opt = (k, d) => { const i = args.indexOf(k); if (i < 0) return d; const v = args[i + 1]; args.splice(i, 2); return v; };
const cmd = args.shift();
const FONT = ['/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf', '/usr/share/fonts/truetype/fonts-japanese-gothic.ttf'].find(f => fs.existsSync(f));

async function open(rel, W, H) {   // ページを 仮想の 時計で 開く
  const MIME = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.mjs': 'text/javascript', '.json': 'application/json', '.png': 'image/png', '.jpg': 'image/jpeg' };
  const server = http.createServer((req, res) => { const p = path.join(REPO, decodeURIComponent(req.url.split('?')[0])); if (!p.startsWith(REPO) || !fs.existsSync(p) || fs.statSync(p).isDirectory()) { res.writeHead(404); res.end(); return; }
    res.writeHead(200, { 'content-type': MIME[path.extname(p)] || 'application/octet-stream' }); res.end(fs.readFileSync(p)); });
  await new Promise(r => server.listen(0, '127.0.0.1', r));
  const browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const page = await (await browser.newContext({ viewport: { width: W, height: H }, deviceScaleFactor: 1 })).newPage(); page.setDefaultTimeout(0);
  const errs = []; page.on('pageerror', e => errs.push(e.message)); page.on('console', m => { if (m.type() === 'error') errs.push(m.text()); });
  const TD = path.join(REPO, 'tools/node_modules/three'), CDN = /^https:\/\/cdn\.jsdelivr\.net\/npm\/three@0\.160\.0\//;
  if (fs.existsSync(TD)) await page.route(CDN, route => route.fulfill({ status: 200, contentType: 'text/javascript', body: fs.readFileSync(path.join(TD, route.request().url().replace(CDN, ''))), headers: { 'access-control-allow-origin': '*' } }));
  await page.addInitScript(() => {
    let now = 0, q = [], id = 0; const D0 = Date.now(); performance.now = () => now; Date.now = () => D0 + now;
    window.requestAnimationFrame = f => { q.push([++id, f]); return id; }; window.cancelAnimationFrame = i => { q = q.filter(e => e[0] !== i); };
    window.__adv = ms => { now += ms; const cur = q; q = []; for (const [, f] of cur) f(now); };   // 時計を ms 進めて 1 コマ 描く
  });
  await page.goto(`http://127.0.0.1:${server.address().port}/${rel}`); await page.waitForLoadState('networkidle'); await page.waitForFunction(() => !document.documentElement.dataset.loading, null, { polling: 50, timeout: 60000 }); await page.waitForTimeout(300);
  for (let i = 0; i < 30; i++) await page.evaluate(() => __adv(1000 / 60));
  return { page, errs, close: async () => { await browser.close(); server.close(); } };
}

if (cmd === 'gait') {
  const MOVE = +opt('--move', 1), N = +opt('--n', 24), [rel] = args;
  if (!rel) { console.log('使い方: node tools/motion.mjs gait <調整室の ページ> [--move 1] [--n 24]'); process.exit(1); }
  const { page, errs, close } = await open(rel + (rel.includes('?') ? '&' : '?') + 'ui=0&move=0', 400, 300);
  await page.waitForFunction(() => window.__H);
  const res = await page.evaluate(async ([MOVE, N]) => {
    const THREE = await import('three'); const H = __H, v = new THREE.Vector3();
    const low = n => { const m = H.meshes.find(k => k.name === n); if (!m) return NaN; const g = m.geometry.attributes.position; let lo = 1e9; for (let i = 0; i < g.count; i++) lo = Math.min(lo, v.fromBufferAttribute(g, i).applyMatrix4(m.matrixWorld).y); return lo; };
    const wp = n => H.parts[n] ? H.parts[n].getWorldPosition(new THREE.Vector3()) : new THREE.Vector3(NaN, NaN, NaN);
    const out = [];
    for (let i = 0; i < N; i++) { const ph = i / N * Math.PI * 2; H.pose(0, { move: MOVE, phase: ph }); H.obj.updateMatrixWorld(true);
      const hip = H.parts.root.position.y, hd = wp('hand' + 'R'), hp = wp('root');
      out.push([ph, (ph / (2 * Math.PI) + .5) % 1, hip, low('shinR'), low('shinL'), wp('head').y, hd.z - hp.z, hd.y]); }
    // 足の すべり: 地面に ついた 足の、いちばん 低い 点が、次の 小さな 位相で どれだけ うしろへ 動くか（体は 前へ 進まない ので、これが 足を 止めて おく ための 進む 速さ）
    const M = 240, dph = Math.PI * 2 / M, sp = []; let on = 0;
    const pt = n => { const m = H.meshes.find(k => k.name === n); if (!m) return null; const g = m.geometry.attributes.position; let lo = 1e9, j = -1; for (let i = 0; i < g.count; i++) { const y = v.fromBufferAttribute(g, i).applyMatrix4(m.matrixWorld).y; if (y < lo) { lo = y; j = i; } } return { m, j, lo }; };
    for (let i = 0; i < M; i++) { H.pose(0, { move: MOVE, phase: i * dph }); H.obj.updateMatrixWorld(true);
      const ft = ['shinR', 'shinL'].map(pt).filter(f => f && f.lo < .008).map(f => ({ ...f, z: v.fromBufferAttribute(f.m.geometry.attributes.position, f.j).applyMatrix4(f.m.matrixWorld).z }));
      if (!ft.length) continue; on++; H.pose(0, { move: MOVE, phase: (i + 1) * dph }); H.obj.updateMatrixWorld(true);
      for (const f of ft) sp.push(-(v.fromBufferAttribute(f.m.geometry.attributes.position, f.j).applyMatrix4(f.m.matrixWorld).z - f.z) / dph); }
    return { out, sp, ground: on / M }; }, [MOVE, N]);
  const r = res.out, { sp, ground } = res;
  await close();
  const f = x => (x >= 0 ? ' ' : '') + x.toFixed(3);
  console.log(`move ${MOVE}　位相 ph（ゲームの 位相。0〜2π で 2 歩）、c（走りの キーの 周期。0＝右足が つく）`);
  console.log('   ph      c     腰     右足   左足    頭    右手前後 右手高さ');
  for (const l of r) console.log(l.map(f).join('  '));
  const col = j => r.map(l => l[j]).filter(x => !isNaN(x)), rng = j => { const a = col(j); return [Math.min(...a), Math.max(...a)]; };
  const [h0, h1] = rng(2), [e0, e1] = rng(5), sole = r.map(l => Math.min(l[3], l[4]));
  const at = (j, x) => r.find(l => l[j] === x)[1].toFixed(2);
  console.log(`腰の はば ${((h1 - h0) * 100).toFixed(1)} cm（低い c ${at(2, h0)}・高い c ${at(2, h1)}）　頭の はば ${((e1 - e0) * 100).toFixed(1)} cm`);
  console.log(`低い ほうの 足の うら: いちばん しずむ ${(Math.min(...sole) * 100).toFixed(1)} cm、いちばん うく ${(Math.max(...sole) * 100).toFixed(1)} cm（空中の コマは うく。地面に ついた コマで 0 に 近いか を 見る）`);
  const [a0, a1] = rng(6); console.log(`右手の 前後の ふり ${((a1 - a0) * 100).toFixed(1)} cm`);
  if (sp.length) { const m = sp.reduce((a, b) => a + b, 0) / sp.length, mn = Math.min(...sp), mx = Math.max(...sp);
    console.log(`地面に ついた 足が うしろへ 動く 速さ: 平均 ${m.toFixed(3)} m／位相 1 rad（${mn.toFixed(3)}〜${mx.toFixed(3)}）。どちらかの 足が ついて いるのは 1 周の ${Math.round(ground * 100)}%`);
    console.log(`  → 足が すべらない 進む 速さ ＝ ${m.toFixed(3)} × 位相の 速さ（rad/秒）。速く 進めすぎると 足が 前へ すべり、おそいと うしろへ すべる`); }
  if (errs.length) { console.log('エラー:', errs.join(' / ')); process.exit(1); }
} else if (cmd === 'idle') {
  const SECS = +opt('--secs', 30), STEP = +opt('--step', .05), [rel] = args;
  if (!rel) { console.log('使い方: node tools/motion.mjs idle <調整室の ページ> [--secs 30] [--step .05]'); process.exit(1); }
  const { page, errs, close } = await open(rel + (rel.includes('?') ? '&' : '?') + 'ui=0&move=0', 400, 300);
  await page.waitForFunction(() => window.__H);
  const res = await page.evaluate(async ([SECS, STEP]) => {
    const THREE = await import('three'); const H = __H, v = new THREE.Vector3(), P = H.parts;
    const foot = n => { const m = H.meshes.find(k => k.name === n); const g = m.geometry.attributes.position, out = []; for (let i = 0; i < g.count; i++) out.push(v.fromBufferAttribute(g, i).applyMatrix4(m.matrixWorld).clone()); return out; };
    const yawOf = n => { const q = P[n].getWorldQuaternion(new THREE.Quaternion()), d = new THREE.Vector3(0, 0, 1).applyQuaternion(q); return Math.atan2(d.x, d.z); };
    const rows = [], slide = { shinR: 0, shinL: 0 }, slideMax = { shinR: 0, shinL: 0 }, slideAt = { shinR: 0, shinL: 0 }; let prev = null;
    for (let t = 0; t <= SECS + 1e-6; t += STEP) { H.pose(t, { move: 0 }); H.obj.updateMatrixWorld(true);
      const F = { shinR: foot('shinR'), shinL: foot('shinL') };
      if (prev) for (const n in F) { let mx = 0; F[n].forEach((p, i) => { const q = prev[n][i]; if (p.y < .003 && q.y < .003) mx = Math.max(mx, Math.hypot(p.x - q.x, p.z - q.z)); }); slide[n] += mx; if (mx / STEP > slideMax[n]) { slideMax[n] = mx / STEP; slideAt[n] = t; } }
      prev = F; const lo = n => Math.min(...F[n].map(p => p.y)), hd = P.head.getWorldPosition(new THREE.Vector3());
      rows.push([t, P.root.position.x, P.root.position.y, P.root.rotation.z, lo('shinR'), lo('shinL'), P.shinR.rotation.x, P.shinL.rotation.x, yawOf('head'), hd.x, hd.y]); }
    return { rows, slide, slideMax, slideAt }; }, [SECS, STEP]);
  await close();
  const r = res.rows, col = j => r.map(l => l[j]), rg = j => { const a = col(j); return [Math.min(...a), Math.max(...a)]; }, cm = x => (x * 100).toFixed(1), dg = x => (x * 180 / Math.PI).toFixed(1);
  console.log(`立ち（待機）${SECS} 秒。1 秒ごと:`);
  console.log('   秒   腰の横 腰の高さ 腰の傾き°  右足の底 左足の底  右ひざ° 左ひざ°  頭の向き°');
  for (const l of r) if (Math.abs(l[0] - Math.round(l[0])) < STEP / 2) console.log([l[0].toFixed(0).padStart(4), cm(l[1]).padStart(6), cm(l[2]).padStart(7), dg(l[3]).padStart(8), cm(l[4]).padStart(9), cm(l[5]).padStart(8), dg(l[6]).padStart(8), dg(l[7]).padStart(7), dg(l[8]).padStart(9)].join(' '));
  const [x0, x1] = rg(1), [y0, y1] = rg(2), [z0, z1] = rg(3), [hy0, hy1] = rg(8), [ex0, ex1] = rg(9), [ey0, ey1] = rg(10), low = r.map(l => Math.min(l[4], l[5]));
  console.log(`腰: 横 ${cm(x0)}〜${cm(x1)} cm、高さの はば ${cm(y1 - y0)} cm、かたむき ${dg(z0)}〜${dg(z1)}°　頭: 向き ${dg(hy0)}〜${dg(hy1)}°、横 ${cm(ex1 - ex0)} cm・上下 ${cm(ey1 - ey0)} cm`);
  console.log(`低い ほうの 足の うら: ${cm(Math.min(...low))}〜${cm(Math.max(...low))} cm（0 なら うきも しずみも しない）　ひざの 曲げ: 右 ${dg(Math.max(...col(6)))}°・左 ${dg(Math.max(...col(7)))}° まで`);
  console.log(`足の すべり（地面に ついた 頂点が 横へ 動いた 長さの 合計）: 右 ${cm(res.slide.shinR)} cm・左 ${cm(res.slide.shinL)} cm、いちばん 速い 所 右 ${cm(res.slideMax.shinR)}（${res.slideAt.shinR.toFixed(2)} 秒）・左 ${cm(res.slideMax.shinL)} cm/秒（${res.slideAt.shinL.toFixed(2)} 秒）`);
  if (errs.length) { console.log('エラー:', errs.join(' / ')); process.exit(1); }
} else if (cmd === 'video') {
  const SECS = +opt('--secs', 6), SLOW = +opt('--slow', 1), FPS = +opt('--fps', 30), [W, H] = opt('--size', '640x480').split('x').map(Number), [rel, out] = args;
  if (!rel || !out) { console.log('使い方: node tools/motion.mjs video <ページ> <出力.mp4> [--secs 6] [--slow 1] [--size 640x480] [--fps 30]'); process.exit(1); }
  const { page, errs, close } = await open(rel, W, H), tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'motion-')), n = Math.round(SECS * FPS);
  for (let i = 0; i < n; i++) { await page.evaluate(ms => __adv(ms), 1000 / FPS / SLOW); await page.screenshot({ path: path.join(tmp, `f${String(i).padStart(5, '0')}.jpg`), type: 'jpeg', quality: 92 }); }
  await close();
  execFileSync('ffmpeg', ['-y', '-loglevel', 'error', '-framerate', String(FPS), '-i', path.join(tmp, 'f%05d.jpg'), '-c:v', 'libx264', '-crf', '20', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', path.resolve(REPO, out)]);
  fs.rmSync(tmp, { recursive: true }); console.log(`できた ${out}（${SECS} 秒ぶん${SLOW !== 1 ? `、1/${SLOW} の 速さ` : ''}）`);
  if (errs.length) { console.log('エラー:', errs.join(' / ')); process.exit(1); }
} else if (cmd === 'stack') {
  const LAB = (opt('--label', '') || '').split(',').filter(Boolean), COLS0 = +opt('--cols', 0), [out, ...ins] = args, COLS = COLS0 || ins.length;   // 引数は 先に 取り出す
  if (!out || ins.length < 2) { console.log('使い方: node tools/motion.mjs stack <出力.mp4> <動画1> <動画2> … [--label 前,後] [--cols 2]'); process.exit(1); }
  const esc = s => s.replace(/[\\:']/g, m => '\\' + m);
  const lab = ins.map((_, i) => LAB[i] && FONT ? `[${i}:v]drawtext=fontfile=${FONT}:text='${esc(LAB[i])}':x=14:y=10:fontsize=28:fontcolor=white:box=1:boxcolor=black@0.45:boxborderw=6[v${i}]` : `[${i}:v]null[v${i}]`);
  const lay = ins.map((_, i) => `${i % COLS === 0 ? '0' : Array.from({ length: i % COLS }, (_, k) => `w${Math.floor(i / COLS) * COLS + k}`).join('+')}_${Math.floor(i / COLS) === 0 ? '0' : Array.from({ length: Math.floor(i / COLS) }, (_, k) => `h${k * COLS}`).join('+')}`).join('|');
  const fc = lab.join(';') + ';' + ins.map((_, i) => `[v${i}]`).join('') + `xstack=inputs=${ins.length}:layout=${lay}:shortest=1[o]`;
  execFileSync('ffmpeg', ['-y', '-loglevel', 'error', ...ins.flatMap(f => ['-i', path.resolve(REPO, f)]), '-filter_complex', fc, '-map', '[o]', '-c:v', 'libx264', '-crf', '22', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', path.resolve(REPO, out)]);
  console.log('できた', out);
} else {
  console.log('使い方: node tools/motion.mjs gait|idle|video|stack …（くわしくは ファイルの 先頭）'); process.exit(1);
}
