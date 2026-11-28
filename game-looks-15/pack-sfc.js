// 第 15 集のスーファミふう（16 ビット機）で何度も使う物。pix2d.js のあとに読み、const X = SFC(P) で使う（P は PIX2D({ machine: 'sfc' })）。
//   16 ビット機らしさ（スキャンラインごとの色・多重スクロール・拡大回転ふうの地面・足し算の半透明の光）を、場面ごとに書かずに済ませる。
//
// ■ 色：X.grad(高さ, [[0〜1, '#hex'], …]) → 1 ドット幅の canvas。1 行ごとに 5 ビットの色（8 刻み）にそろえた空や水のグラデーション
//        X.band(g, y, h, x?, w?) で g の y 行めから h 行を、同じ y の画面へ横へのばして描く（かすみに使える）
// ■ 手で打つ：X.pic(行の配列, { 文字: [素材, 段] }, { outline, seed }) → canvas。'.' と ' ' は空き。k は いつも りんかく
//        X.ball(S, cx, cy, rx, ry, 素材, { lx, ly }) … 光の向きで段 1〜3 を決める玉（大きな物の体・岩・雲を作る）
//        X.ridge(w, h, 素材, seed, { rough, peaks, jag, snow }) … 山なみ（光の当たる面と かげの面）  X.cloud(w, h, seed) … 雲
// ■ 人：X.person({ hair, cloth, pants, boot, skin }) → { d, u, r, l } に足の 2 コマ（村と同じ 16×16）
// ■ 光：X.glow(x, y, 半径, '#hex', 強さ) … 段々の輪の足し算の光（ドットのふち）。X.tint(色, 強さ, 合成) … 画面ぜんたいの色かけ
// ■ 多重スクロール：X.strip(img, ずれ, y) … 横に くり返して描く
// ■ 拡大回転ふう：X.floor(地図 canvas（たて横 2 のべき）, { x, y, a, h, hor, f, fog, fogK }, y0, y1) … 1 行ごとに拡大率を変えて奥へ傾けた地面
// ■ ゲージ：X.gauge(x, y, w, h, 0〜1, '#明', '#暗')
window.SFC = P => {
  const X = {}, ctx = P.ctx, hash = P.hash;
  const rgb = c => { const n = parseInt(c.slice(1), 16); return [n >> 16, (n >> 8) & 255, n & 255]; };
  X.rgb = rgb;
  const q = v => Math.max(0, Math.min(248, Math.round(v / 8) * 8));
  X.q5 = (r, g, b) => `rgb(${q(r)},${q(g)},${q(b)})`;
  X.mix = (a, b, k) => { const A = rgb(a), B = rgb(b); return X.q5(A[0] + (B[0] - A[0]) * k, A[1] + (B[1] - A[1]) * k, A[2] + (B[2] - A[2]) * k); };
  // ---- スキャンラインのグラデーション ----
  X.grad = (h, stops) => { const c = document.createElement('canvas'); c.width = 1; c.height = h; const g = c.getContext('2d');
    for (let y = 0; y < h; y++) { const t = y / Math.max(1, h - 1); let i = 0; while (i < stops.length - 2 && t > stops[i + 1][0]) i++; const [t0, c0] = stops[i], [t1, c1] = stops[i + 1]; g.fillStyle = X.mix(c0, c1, Math.max(0, Math.min(1, (t - t0) / ((t1 - t0) || 1)))); g.fillRect(0, y, 1, 1); }
    return c; };
  X.band = (g, y, h, x = 0, w = P.W) => { ctx.imageSmoothingEnabled = false; h = Math.min(h ?? g.height - y, g.height - y); if (h > 0) ctx.drawImage(g, 0, y, 1, h, x, y, w, h); };
  // ---- 手で打つドット絵 ----
  X.pic = (rows, legend, op = {}) => { const w = Math.max(...rows.map(r => r.length)), S = P.surface(w + 2, rows.length + 2), L = { k: ['outline', 0], ...legend };
    rows.forEach((row, y) => [...row].forEach((ch, x) => { const e = L[ch]; if (e) S.set(x + 1, y + 1, e[0], e[1]); }));
    if (op.outline) S.outline(); if (op.then) op.then(S); return S.toCanvas(op.seed || 0); };
  X.ball = (S, cx, cy, rx, ry, m, op = {}) => { const lx = op.lx ?? -.55, ly = op.ly ?? -.65, lo = op.lo ?? 1;
    S.disc(cx, cy, rx, ry, m, (x, y) => { const nx = (x + .5 - cx) / rx, ny = (y + .5 - cy) / ry, nz = Math.sqrt(Math.max(0, 1 - nx * nx - ny * ny)), d = nx * lx + ny * ly + nz * .55 + (hash(x, y, 17) - .5) * .12; return d > .78 ? 3 : d > .3 ? 2 : lo; }); };
  X.ridge = (w, h, m, seed, op = {}) => { const S = P.surface(w, h), rough = op.rough ?? .5, pk = op.peaks ?? 4, top = [];
    for (let x = 0; x < w; x++) { let v = 0; for (let k = 0; k < pk; k++) { const f = (k + 1) * Math.PI * 2 / w; v += Math.sin(x * f + hash(k, seed) * 9) * (rough / Math.pow(k + 1, op.jag ?? 1)); } top.push(Math.round(h * (.45 - v * .5))); }
    for (let x = 0; x < w; x++) { const t = Math.max(1, top[x]), sl = top[(x + 1) % w] - top[(x + w - 1) % w]; for (let y = t; y < h; y++) { const dep = y - t; let l = sl > 0 ? 3 : sl < -1 ? 1 : 2; if (dep > h * .35) l = Math.min(l, 2); if (op.snow && dep < (h * .34 - t) * .9 + hash(x >> 1, seed) * 3 - 1) S.set(x, y, 'white', dep < 1 ? 3 : 2); else S.set(x, y, m, dep === 0 && l > 1 ? 3 : l); } }
    return S.toCanvas(seed); };
  X.cloud = (w, h, seed, m = 'white') => { const S = P.surface(w, h); const n = 5 + Math.floor(hash(seed, 1) * 4);
    for (let i = 0; i < n; i++) { const t = (i + .5) / n, x = w * (.12 + t * .76), r = h * (.25 + .22 * Math.sin(t * Math.PI) + hash(i, seed) * .12); X.ball(S, x, h - r - 1, r * 1.2, r, m, { lo: 1 }); }
    S.rect(Math.round(w * .08), h - 3, Math.round(w * .84), 2, m, 1); return S.toCanvas(seed); };
  // ---- 人（16×16。下・上・横、足の 2 コマ） ----
  const BODY = ['...kcccCCccck...', '..kscccccccsk...', '..kkcccccccckk..', '...kppppppppk...'];
  const DOWN = ['......kkkk......', '....kkhhhhkk....', '...khhhHHhhhk...', '..khhHHhhhhhhk..', '..khhhhhhhhhhk..', '..khsshhhhsshk..', '..kssssssssssk..', '..kssksssskssk..', '...kssssssssk...', '....kkSSSSkk....', ...BODY];
  const UP = ['......kkkk......', '....kkhhhhkk....', '...khhhHHhhhk...', '..khhHHhhhhhhk..', '..khhhhhhhhhhk..', '..khhhhhhhhhhk..', '..khhhhhhhhhhk..', '..khhhhhhhhhhk..', '...khhhhhhhhk...', '....kkSSSSkk....', ...BODY];
  const SIDE = ['......kkkkk.....', '....kkhhhhhk....', '...khhhHHhhhk...', '...khhhhhhHhhk..', '...khhhhhhhhhk..', '...khhhhhsssk...', '...khhhhssssk...', '...khhhssskssk..', '....khssssssk...', '.....kkSSSkk....', '....kccCCcck....', '....kcccccsk....', '....kkcccckk....', '....kppppppk....'];
  const LEGS = { d: [['....kpk..kpk....', '...kbbk..kbbk...'], ['...kpk....kpk...', '...kbk....kbbk..']], s: [['....kpk.kpk.....', '....kbbkkbbk....'], ['.....kppk.......', '.....kbbk.......']] };
  X.person = cols => { const f = (rows, legs) => P.sprite([...rows, ...legs], cols); const d = [f(DOWN, LEGS.d[0]), f(DOWN, LEGS.d[1])], u = [f(UP, LEGS.d[0]), f(UP, LEGS.d[1])], r = [f(SIDE, LEGS.s[0]), f(SIDE, LEGS.s[1])]; return { d, u, r, l: r.map(P.flip) }; };
  // ---- 光 ----
  const glows = new Map();
  const glowImg = (r, col) => { const key = r + col; if (glows.has(key)) return glows.get(key); const s = Math.ceil(r) * 2 + 1, c = document.createElement('canvas'); c.width = c.height = s; const g = c.getContext('2d'), im = g.createImageData(s, s), [R, G, B] = rgb(col);
    for (let y = 0; y < s; y++) for (let x = 0; x < s; x++) { const d = Math.hypot(x - s / 2 + .5, y - s / 2 + .5) / r; if (d >= 1) continue; const a = Math.ceil((1 - d) * 4) / 4, k = (y * s + x) * 4; im.data[k] = R; im.data[k + 1] = G; im.data[k + 2] = B; im.data[k + 3] = Math.round(a * 255); }
    g.putImageData(im, 0, 0); glows.set(key, c); return c; };
  X.glow = (x, y, r, col, a = .6) => { if (r < 1) return; r = Math.round(r); const img = glowImg(r, col); ctx.save(); ctx.globalCompositeOperation = 'lighter'; ctx.globalAlpha = a; ctx.drawImage(img, Math.round(x - img.width / 2), Math.round(y - img.height / 2)); ctx.restore(); };
  X.tint = (col, a, op = 'source-over') => { ctx.save(); ctx.globalCompositeOperation = op; ctx.globalAlpha = a; ctx.fillStyle = col; ctx.fillRect(0, 0, P.W, P.H); ctx.restore(); };
  // ---- 多重スクロール ----
  X.strip = (img, off, y, x0 = 0, w = P.W) => { const iw = img.width; let x = x0 - (((Math.round(off) % iw) + iw) % iw); for (; x < x0 + w; x += iw) ctx.drawImage(img, x, Math.round(y)); };
  // ---- 拡大回転ふうの地面 ----
  const floors = new WeakMap();
  X.floor = (src, cam, y0, y1) => { let F = floors.get(src); if (!F) { const d = src.getContext('2d').getImageData(0, 0, src.width, src.height).data; F = { d, w: src.width, h: src.height }; floors.set(src, F); }
    const W = P.W, im = ctx.createImageData(W, y1 - y0), o = im.data, ca = Math.cos(cam.a), sa = Math.sin(cam.a), f = cam.f || 160, fog = cam.fog ? rgb(cam.fog) : null, mw = F.w - 1, mh = F.h - 1;
    for (let y = y0; y < y1; y++) { const dy = y - cam.hor + .5; if (dy <= 0) continue; const z = cam.h * f / dy, s = z / f, fwx = sa * z, fwy = -ca * z;
      let wx = cam.x + fwx - ca * s * W / 2, wy = cam.y + fwy - sa * s * W / 2; const sx = ca * s, sy = sa * s;
      // 遠くほど空の色へ（8 段にそろえて、スキャンラインの帯に見せる）
      const fk = fog ? Math.round(Math.min(1, Math.pow(z / (cam.fogK || 900), 1.3)) * 8) / 8 : 0;
      for (let x = 0; x < W; x++, wx += sx, wy += sy) { const k = (((wy | 0) & mh) * F.w + ((wx | 0) & mw)) * 4, j = ((y - y0) * W + x) * 4;
        if (fk) { o[j] = F.d[k] + (fog[0] - F.d[k]) * fk; o[j + 1] = F.d[k + 1] + (fog[1] - F.d[k + 1]) * fk; o[j + 2] = F.d[k + 2] + (fog[2] - F.d[k + 2]) * fk; } else { o[j] = F.d[k]; o[j + 1] = F.d[k + 1]; o[j + 2] = F.d[k + 2]; } o[j + 3] = 255; } }
    ctx.putImageData(im, 0, y0); };
  // 地図の点 → 画面の点（艇の影や町の目じるしを地面に置くため）。見えないときは null
  X.project = (cam, wx, wy) => { const dx = wx - cam.x, dy = wy - cam.y, ca = Math.cos(cam.a), sa = Math.sin(cam.a), z = dx * sa - dy * ca, r = dx * ca + dy * sa; if (z < 4) return null; const f = cam.f || 160; return { x: P.W / 2 + r * f / z, y: cam.hor + cam.h * f / z, k: f / z }; };
  // ---- ゲージ ----
  X.gauge = (x, y, w, h, fr, c1, c2) => { x = Math.round(x); y = Math.round(y); ctx.fillStyle = '#101028'; ctx.fillRect(x, y, w, h); ctx.fillStyle = '#585880'; ctx.fillRect(x + 1, y + h - 1, w - 1, 1); const fw = Math.round((w - 2) * Math.max(0, Math.min(1, fr)));
    if (fw > 0) { for (let j = 0; j < h - 2; j++) { ctx.fillStyle = j === 0 ? X.mix(c1, '#ffffff', .45) : X.mix(c1, c2, j / Math.max(1, h - 3)); ctx.fillRect(x + 1, y + 1 + j, fw, 1); } } };
  return X;
};
