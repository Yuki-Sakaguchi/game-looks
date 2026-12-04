// できたモデルの 3 面図を 撮る（形の調整室の「3 面図」を、持ち主の 3 面図と 同じ 1264×848 の わくで）。turn_compare.py から使う
//   node game-looks-17/blender/turn_sheet_shot.mjs <出力フォルダ> [仕上げ turn|turnd] [ポーズ A|T|stand|hips|wave]
//   出す物: sheet-tex.png（テクスチャ）・sheet-white.png（白＋ポリゴンの線）… どちらも 2 倍（2528×1696）
//           sheet-mask.png（白い かげ絵、黒地）… 等倍（1264×848。絵の 画素と ぴったり 重なる）
// 用意する物は tools/cap.mjs と同じ（playwright と Chromium。three.js の CDN に届かないときは tools/node_modules/three）。
import { createRequire } from 'node:module';
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url)), REPO = path.resolve(HERE, '../..');
const [outDir, model = 'turn', pose = 'A'] = process.argv.slice(2);
if (!outDir) { console.error('使い方: node game-looks-17/blender/turn_sheet_shot.mjs <出力フォルダ> [turn|turnd] [A|T|stand|hips|wave]'); process.exit(2); }
fs.mkdirSync(outDir, { recursive: true });

let chromium = null;
for (const from of [REPO + '/tools/', REPO + '/', '/']) { try { chromium = createRequire(from)('playwright').chromium; break; } catch { /* 次をためす */ } }
if (!chromium) { console.error('playwright が見つかりません'); process.exit(2); }
const MIME = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.glb': 'model/gltf-binary', '.png': 'image/png' };
const server = http.createServer((req, res) => {
  const p = path.join(REPO, decodeURIComponent(req.url.split('?')[0]));
  if (!p.startsWith(REPO) || !fs.existsSync(p) || fs.statSync(p).isDirectory()) { res.writeHead(404); res.end(); return; }
  res.writeHead(200, { 'content-type': MIME[path.extname(p)] || 'application/octet-stream' }); res.end(fs.readFileSync(p));
});
await new Promise(r => server.listen(0, '127.0.0.1', r));
const base = `http://127.0.0.1:${server.address().port}/game-looks-17/hero-lab.html?view=ortho&ui=0&m=${model}&pose=${pose}`;
const THREE_DIR = path.join(REPO, 'tools/node_modules/three'), CDN = /^https:\/\/cdn\.jsdelivr\.net\/npm\/three@0\.160\.0\//;
const browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
let bad = 0;
for (const [name, qs, scale] of [['sheet-tex', '&paint=tex', 2], ['sheet-white', '&paint=white&wire=1', 2], ['sheet-mask', '&paint=mask', 1]]) {
  const ctx = await browser.newContext({ viewport: { width: 1264, height: 848 }, deviceScaleFactor: scale });
  const page = await ctx.newPage();
  page.on('pageerror', e => { bad++; console.log('   pageerror: ' + e.message); });
  if (fs.existsSync(THREE_DIR)) await page.route(CDN, route => {   // 手元に three があれば、CDN の代わりに読ませる
    const f = path.join(THREE_DIR, route.request().url().replace(CDN, ''));
    if (fs.existsSync(f)) route.fulfill({ status: 200, contentType: 'text/javascript', body: fs.readFileSync(f), headers: { 'access-control-allow-origin': '*' } });
    else route.fulfill({ status: 404, body: '' });
  });
  await page.goto(base + qs);
  await page.waitForSelector('body[data-ready="1"]', { timeout: 60000 });
  await page.screenshot({ path: path.join(outDir, name + '.png') });
  console.log('撮った: ' + path.join(outDir, name + '.png'));
  await ctx.close();
}
await browser.close(); server.close();
process.exit(bad ? 1 : 0);
