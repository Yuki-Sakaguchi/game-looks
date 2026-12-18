// 主人公の 顔（表情）。テクスチャ（3 面図の 正面）に 描かれた 目・まゆ・口を 切り出し、動かして 描き直す。hero.js より 先に 読みこむ。
// ふつうの 顔は 元の 絵と 1 ドットも 変わらない（どの 動きも 0 なら、どの 画素も 元の 画素を そのまま 取る）。
// 作り:
//   1. 目・まゆ・口の 画素を 列ごとに 見つける（目: 上の まつげの 帯・白目と 黒目・下の はし。まゆ: 暗い 帯。口: 線と 下くちびるの かげ）
//   2. それらを 取りのぞいた「はだだけの 顔」を 作る（まわりの はだから なめらかに うめる。かみの 毛の 画素は 使わない）
//   3. 描くたびに、はだだけの 顔の 上へ まゆ → 目 → 口 を 動かして 重ねる。列ごとに 上下へ ずらすので、まつげ・まゆ・口の 線は 元の 絵の まま 曲がる。
//      1 画素を 8 点で しらべて 平均する（ずらした ふちが ぎざぎざに ならない）
// 動かし方（値。ふつうは eo 1・mw 1・es 1、ほかは 0）:
//   目  eo 上まぶた（1 ふつう、0 閉じる、1.15 見ひらく） el 下まぶたを 上げる（0〜1、笑い目） ea 閉じた 線を ∩ に（0〜1、にっこり）
//       et まぶたの かたむき（＋ 目がしらを 下げる＝きつい、− 目じりを 下げる＝こまる） es 黒目の 大きさ  gx gy 目線（−1〜1。gx ＋ は 本人の 左、gy ＋ は 下）
//   まゆ br 上げる（ドット） bi 目がしらの がわを 上げる（ドット。− で 下げる＝きつい） ba 右の まゆだけ 上げる（− で 左）
//   口  ms 両はしを 上げる（−1〜1） mo 開く（0〜1） mw はば（1 ふつう） mt 歯を 見せる（0〜1） mk 口を かたむける（＋ で 絵の 右が 上がる。片方だけ 笑う・考える）
// 使い方（hero.js が する）: const F = HERO_FACE(img); F.tick(t, { face: '笑う', talk: 0〜1, blink, gaze: [x, y], turn, snap }) → 描き直したら true。F.canvas が 顔の 範囲（F.box）の 絵
window.HERO_FACE = (img, cfg) => {
  const C = cfg || HERO_FACE.HERO, [X0, Y0, W, HH] = C.box, N = W * HH;
  const cv = document.createElement('canvas'); cv.width = W; cv.height = HH;
  const g2 = cv.getContext('2d', { willReadFrequently: true }); g2.drawImage(img, -X0, -Y0);
  const im = g2.getImageData(0, 0, W, HH), out = im.data, O = new Uint8ClampedArray(out);   // O: 元の 絵（この 範囲だけ）
  const I = (x, y) => (y - Y0) * W + x - X0;                                                   // テクスチャの 座標 → 画素の 番号
  const lum = i => .3 * O[i * 4] + .59 * O[i * 4 + 1] + .11 * O[i * 4 + 2];
  const WRB = C.wrb || 40;   // 白目の 赤−青の 上限（白い ねずみの クリーム色の 毛は 25 ほどで、40 では 白目に 入った。人ごとに sheetmodel.json の face.wrb）
  const dark = (x, y) => lum(I(x, y)) < 130, white = (x, y) => { const i = I(x, y); return O[i * 4] - O[i * 4 + 2] < WRB && lum(i) > 150; };
  const hole = new Uint8Array(N), mark = (x, a, b) => { for (let y = a; y <= b; y++) hole[I(x, y)] = 1; };
  const cl = (v, a, b) => v < a ? a : v > b ? b : v;

  // ---- まゆ: 下から 上へ さがして 暗い 帯。u は 0 外の はし（かみの 毛に つながる。動かさない）→ 1 目がしらの がわ ----
  const browBot = new Int16Array(W).fill(-99);   // 列ごとの まゆの 下の はし（目は ここより 下で さがす）
  const brows = C.brows.map(b => {
    const n = b.x1 - b.x0 + 1, top = new Int16Array(n).fill(-1), bot = new Int16Array(n), u = new Float32Array(n); let ymin = 1e9, ymax = -1;
    const grey = (x, y) => { const i = I(x, y); return O[i * 4] - O[i * 4 + 2] < 40 && lum(i) > 100; };
    for (let j = 0; j < n; j++) { const x = b.x0 + j, th = b.th || 9; let y, bb;
      if (b.light) {   // light: 白い まゆ。上（yb − th）から 下へ、最初の 白い 画素から、白・灰・暗い 画素（下の かげの 線ごと 動かす）が 続く 所まで。2 行までの すき間は つなぐ
        y = b.yb - th; while (y <= b.yb && !white(x, y)) y++; if (y > b.yb) continue;
        bb = y; for (let k = y + 1; k <= b.yb && k - bb <= 3; k++) if (dark(x, k) || grey(x, k)) bb = k;
      } else { y = b.yb; while (y > b.yb - 12 && !dark(x, y)) y--; if (!dark(x, y)) continue;
        bb = y; while (y > bb - th + 1) { if (dark(x, y - 1)) y--; else if (y - 2 >= bb - th + 1 && dark(x, y - 2)) y -= 2; else break; } }   // 1 行の すき間は つなぐ
      top[j] = y; bot[j] = bb; mark(x, y - 1, bb + 1); ymin = Math.min(ymin, y); ymax = Math.max(ymax, bb); browBot[x - X0] = bb;
      u[j] = cl((x - b.out) / (b.in - b.out), 0, 1); }
    return { ...b, n, top, bot, u, ymin, ymax, s: new Float32Array(n) };
  });

  // ---- 目: 列ごとに 上の はし top・まつげの 帯の 下 lb（ここから 白目と 黒目）・下の はし bot ----
  const IR = new Uint8Array(N);   // 黒目の 画素。目の 1 列は top − 1 〜 bot + 3（top − 1 〜 lb − 1 が まつげの 帯、lb 〜 bot + 3 が 開いた 所）。（まつげの 帯に かくれる 上の ほうも ふくむ。目線で 動かす）
  const eyes = C.eyes.map(e => {
    const n = e.x1 - e.x0 + 1, top = new Int16Array(n).fill(-1), lb = new Int16Array(n), bot = new Int16Array(n), sc = [], kind = new Uint8Array(n);   // kind 1 白目の 列、2 黒目の 列、3 目の はし
    for (let j = 0; j < n; j++) { const x = e.x0 + j; let a = -1, b = -1;
      const sk = e.skip && x >= e.skip[0] && x <= e.skip[2] ? e.skip[3] + 1 : -99;   // skip: 目に かかる かみの 毛すじ（その 箱の 中は さがさない）
      for (let y = Math.max(e.y0, browBot[x - X0] + 2, sk); y <= e.y1; y++) if (dark(x, y) || white(x, y)) { if (a < 0) a = y; b = y; }
      if (a < 0) continue; let r = a; while (r <= b && dark(x, r)) r++;
      top[j] = a; bot[j] = b; mark(x, a - 1, b + 3);   // 下の はしは 白目が はだへ とける 所まで（3 行）
      if (r - a <= 6 && r < b) { lb[j] = r; kind[j] = 1; sc.push(j); } }   // まつげの 帯は 6 ドットまで。それより 下まで 暗い 列は 黒目か 目の はし
    for (let j = 0; j < n; j++) if (top[j] >= 0 && !kind[j]) { let a = -1, b = -1; for (const k of sc) { if (k < j) a = k; if (k > j && b < 0) b = k; }
      if (a >= 0 && b >= 0) { lb[j] = Math.round(lb[a] + (lb[b] - lb[a]) * (j - a) / (b - a)); kind[j] = 2; }   // 黒目の 列: まつげの 帯の 下は 両どなりの 白目の 列から
      else { lb[j] = bot[j] + 4; kind[j] = 3; } }                                                               // 目の はし: 全部 まつげ（開く 所が ない）
    let f = n, l = -1, hmax = 0, ymin = 1e9, ymax = -1, ix0 = 1e9, ix1 = -1, iy0 = 1e9, iy1 = -1;
    for (let j = 0; j < n; j++) if (top[j] >= 0) { f = Math.min(f, j); l = j; ymin = Math.min(ymin, top[j]); ymax = Math.max(ymax, bot[j]); if (kind[j] !== 3) hmax = Math.max(hmax, bot[j] + 2 - lb[j]); }
    for (let j = 0; j < n; j++) if (kind[j] === 2) for (const jj of [j - 1, j, j + 1]) { if (jj < 0 || jj >= n || top[jj] < 0) continue; const x = e.x0 + jj;   // となりの 白目の 列の、黒目の ふちの まじった 画素も
      for (let y = kind[jj] === 2 ? top[jj] : lb[jj]; y <= bot[jj] + 1; y++) if (lum(I(x, y)) < 170) { IR[I(x, y)] = 1; if (kind[jj] === 2) { ix0 = Math.min(ix0, x); ix1 = Math.max(ix1, x); iy0 = Math.min(iy0, lb[jj]); iy1 = Math.max(iy1, y); } } }
    const u = new Float32Array(n); for (let j = 0; j < n; j++) { const v = l > f ? (j - f) / (l - f) : .5; u[j] = e.out < 0 ? v : 1 - v; }   // 0 目じり → 1 目がしら
    let yT = 1e9, yB = -1; for (let j = 0; j < n; j++) if (kind[j] === 1 || kind[j] === 2) { yT = Math.min(yT, lb[j]); yB = Math.max(yB, bot[j] + 1); }   // 開いた 所の 上と 下（閉じた 線の 高さの もと）
    return { ...e, n, top, lb, bot, kind, u, hmax, yT, HE: yB - yT, ymin, ymax, icx: (ix0 + ix1 + 1) / 2, icy: (iy0 + iy1 + 1) / 2, d: new Float32Array(n), r: new Float32Array(n), tp: new Float32Array(n), gx: 0, gy: 0, es: 1 };
  });
  // 白目だけの 絵: 黒目の 画素を、同じ 行の 左右の 白目から うめる（黒目を 動かした あとに 見える）
  const S = new Uint8ClampedArray(O);
  for (const e of eyes) for (let y = e.ymin; y <= e.ymax + 3; y++) for (let x = e.x0; x <= e.x1; x++) { if (!IR[I(x, y)]) continue;
    let a = x - 1, b = x + 1; while (a >= e.x0 && IR[I(a, y)]) a--; while (b <= e.x1 && IR[I(b, y)]) b++; if (a < e.x0) a = b; if (b > e.x1) b = a; if (a < e.x0 || a > e.x1) continue;
    const k = a === b ? 0 : (x - a) / (b - a), i = I(x, y) * 4, ia = I(a, y) * 4, ib = I(b, y) * 4; for (let c = 0; c < 3; c++) S[i + c] = O[ia + c] + (O[ib + c] - O[ia + c]) * k; }

  // ---- 口: 線と、下くちびるの かげ（まわりより 暗い 画素の 帯）----
  const band = (r, th) => { const n = r.x1 - r.x0 + 1, top = new Int16Array(n).fill(-1), bot = new Int16Array(n), mid = new Float32Array(n); let xa = 1e9, xb = -1, ymin = 1e9, ymax = -1;
    for (let j = 0; j < n; j++) { const x = r.x0 + j, ref = (lum(I(x, r.y0)) + lum(I(x, r.y1))) / 2;
      for (let y = r.y0 + 1; y < r.y1; y++) if (lum(I(x, y)) < ref - th) { if (top[j] < 0) top[j] = y; bot[j] = y; }
      if (top[j] >= 0) { mark(x, top[j] - 1, bot[j] + 1); mid[j] = (top[j] + bot[j] + 1) / 2; xa = Math.min(xa, x); xb = Math.max(xb, x); ymin = Math.min(ymin, top[j]); ymax = Math.max(ymax, bot[j]); } }
    return { ...r, n, top, bot, mid, xa, xb, ymin, ymax }; };
  const mouth = band(C.mouth, 8), lip = band(C.lip, 10);
  const M = { cx: (mouth.xa + mouth.xb + 1) / 2, hw: (mouth.xb - mouth.xa + 1) / 2, ms: 0, mo: 0, mw: 1, mt: 0, mk: 0 };

  // ---- はだだけの 顔: 目・まゆ・口の 所を、まわりの はだから うめる（直線で 下書き → まわりの 平均を くりかえして なじませる）----
  const PL = new Uint8ClampedArray(O), use = new Uint8Array(N), list = [];
  for (let i = 0; i < N; i++) { use[i] = hole[i] || (lum(i) > 110 && O[i * 4] - O[i * 4 + 2] > 25); if (hole[i]) list.push(i); }   // かみの 毛（暗い 画素）は 使わない
  const Fv = new Float32Array(N * 3); for (let i = 0; i < N; i++) for (let c = 0; c < 3; c++) Fv[i * 3 + c] = O[i * 4 + c];
  const known = i => use[i] && !hole[i];
  for (const i of list) { const x = i % W, y = (i - x) / W, acc = [0, 0, 0]; let wsum = 0;
    for (const [dx, dy] of [[1, 0], [0, 1]]) { let a = -1, b = -1, da = 0, db = 0;
      for (let s = 1; s < 40; s++) { const xx = x - dx * s, yy = y - dy * s; if (xx < 0 || yy < 0) break; if (known(yy * W + xx)) { a = yy * W + xx; da = s; break; } }
      for (let s = 1; s < 40; s++) { const xx = x + dx * s, yy = y + dy * s; if (xx >= W || yy >= HH) break; if (known(yy * W + xx)) { b = yy * W + xx; db = s; break; } }
      if (a < 0 && b < 0) continue; if (a < 0) { a = b; da = db; } if (b < 0) { b = a; db = da; } const k = da / (da + db), w = 1 / (da + db);
      for (let c = 0; c < 3; c++) acc[c] += (Fv[a * 3 + c] + (Fv[b * 3 + c] - Fv[a * 3 + c]) * k) * w; wsum += w; }
    if (wsum) for (let c = 0; c < 3; c++) Fv[i * 3 + c] = acc[c] / wsum; }
  for (let it = 0; it < 200; it++) for (const i of list) { const x = i % W; let r = 0, g = 0, b = 0, n = 0;
    for (const j of [x > 0 ? i - 1 : -1, x < W - 1 ? i + 1 : -1, i - W, i + W]) if (j >= 0 && j < N && use[j]) { r += Fv[j * 3]; g += Fv[j * 3 + 1]; b += Fv[j * 3 + 2]; n++; }
    if (n) { Fv[i * 3] = r / n; Fv[i * 3 + 1] = g / n; Fv[i * 3 + 2] = b / n; } }
  for (const i of list) for (let c = 0; c < 3; c++) PL[i * 4 + c] = Fv[i * 3 + c];
  const shade = new Float32Array(W); { const y = mouth.ymin - 3 - Y0; let m = 0; for (let x = 0; x < W; x++) m = Math.max(m, shade[x] = lum(y * W + x)); for (let x = 0; x < W; x++) shade[x] /= m; }   // 顔の 明るさ（右半分は かげ）。口の 中と 歯に かける

  // ---- 描く ----
  const c3 = [0, 0, 0], SX = [.25, .75], SY = [.125, .375, .625, .875];
  const get = (A, x, y) => { const i = I(cl(x, X0, X0 + W - 1), cl(y, Y0, Y0 + HH - 1)) * 4; c3[0] = A[i]; c3[1] = A[i + 1]; c3[2] = A[i + 2]; return true; };
  function layer(xa, ya, xb, yb, f) {   // 範囲の 画素に 1 つの 部品を 重ねる。1 画素を 8 点で しらべ、当たった 点の 色と 下の 色を まぜる
    xa = Math.max(xa, X0); ya = Math.max(ya, Y0); xb = Math.min(xb, X0 + W - 1); yb = Math.min(yb, Y0 + HH - 1);
    for (let y = ya; y <= yb; y++) for (let x = xa; x <= xb; x++) { let r = 0, g = 0, b = 0, n = 0;
      for (let p = 0; p < 4; p++) for (let q = 0; q < 2; q++) if (f(x + SX[q], y + SY[p])) { r += c3[0]; g += c3[1]; b += c3[2]; n++; }
      if (!n) continue; const i = I(x, y) * 4, m = 8 - n; out[i] = (r + out[i] * m) / 8; out[i + 1] = (g + out[i + 1] * m) / 8; out[i + 2] = (b + out[i + 2] * m) / 8; } }
  const browF = b => (X, Y) => { const x = X | 0, j = x - b.x0; if (j < 0 || j >= b.n || b.top[j] < 0) return false;
    const sy = Math.floor(Y + b.s[j]); return sy >= b.top[j] - 1 && sy <= b.bot[j] + 1 ? get(O, x, sy) : false; };
  const eyeF = e => (X, Y) => { const x = X | 0, j = x - e.x0; if (j < 0 || j >= e.n || e.top[j] < 0) return false;
    const l = e.lb[j] + e.d[j], Tp = e.tp[j];
    if (Y >= l - Tp && Y < l) return get(O, x, Math.floor(Y - e.d[j]));   // まつげの 帯（上まぶた）。閉じる ときは 上を けずって 下の 細い 線だけ
    const b = e.bot[j] + 4 - e.r[j];
    if (Y >= l && Y < b) {                                                          // 開いた 所: 黒目（目線・大きさで 動かす）か 白目
      const xi = Math.floor(e.icx + (X - e.gx - e.icx) / e.es), yi = Math.floor(e.icy + (Y - e.gy - e.icy) / e.es);
      if (xi >= e.x0 && xi <= e.x1 && yi >= Y0 && yi < Y0 + HH && IR[I(xi, yi)]) return get(O, xi, yi);
      return get(S, x, cl(Math.floor(Y), e.lb[j], e.bot[j] + 3)); }
    const k = (e.r[j] - 2) / 3; if (k > 0 && Y >= b && Y < b + 1) { get(PL, x, Math.floor(Y)); const m = 1 - .1 * Math.min(1, k); c3[0] *= m; c3[1] *= m; c3[2] *= m * .97; return true; }   // 上げた 下まぶたの うすい かげ
    return false; };
  const inner = (x, u, y, H) => { const s = shade[cl(x - X0, 0, W - 1)];   // 口の 中: 上の 歯、おくは 暗く、大きく 開けた ときは 下に 舌の 赤み
    if (y < 1.7 * M.mt && Math.abs(u) < .8) { const k = (1 - .18 * u * u) * s; c3[0] = 238 * k; c3[1] = 228 * k; c3[2] = 216 * k; return; }
    const f = y / H, v = f < .5 ? 0 : (f - .5) * 2, k = v * v * (3 - 2 * v) * Math.min(1, H / 5);
    c3[0] = (58 + 70 * k) * s; c3[1] = (30 + 36 * k) * s; c3[2] = (28 + 30 * k) * s; };
  const mouthF = (X, Y) => { const dx = X - M.cx, u = dx / (M.hw * M.mw); if (u < -1.3 || u > 1.3) return false;
    const xs = Math.floor(M.cx + dx / M.mw), ls = M.ms * (.7 - 3.2 * Math.min(u * u, 1.3)) - M.mk * 1.6 * cl(u, -1.2, 1.2), j = xs - mouth.x0;   // ls: 線を 下へ ずらす 量（笑うと 両はしが 上がる）
    const H = M.mo > .01 ? M.mo * 7.5 * Math.pow(Math.max(0, 1 - u * u), .55) : 0;                             // 開いた 高さ
    if (j >= 0 && j < mouth.n && mouth.top[j] >= 0) {
      if (H > 0) { const y = Y - (mouth.mid[j] + ls); if (y >= 0 && y < H) { inner(X | 0, u, y, H); return true; } }
      const sy = Math.floor(Y - ls); if (sy >= mouth.top[j] - 1 && sy <= mouth.bot[j] + 1) return get(O, xs, sy); }
    const k = xs - lip.x0; if (k >= 0 && k < lip.n && lip.top[k] >= 0) { const sy = Math.floor(Y - ls * .5 - H * .9); if (sy >= lip.top[k] - 1 && sy <= lip.bot[k] + 1) return get(O, xs, sy); }   // 下くちびるの かげは 開いた ぶん 下へ
    return false; };
  for (const b of brows) b.f = browF(b); for (const e of eyes) e.f = eyeF(e);

  function draw(p) {
    out.set(PL);
    brows.forEach((b, k) => { const up = p.br + (k === 0 ? p.ba : -p.ba); for (let j = 0; j < b.n; j++) b.s[j] = up * Math.min(1, b.u[j] * 1.6) + p.bi * b.u[j];
      layer(b.x0, b.ymin - 7, b.x1, b.ymax + 7, b.f); });
    const shut = 1 - p.eo, cs = Math.pow(cl((shut - .35) / .65, 0, 1), 1.2);   // cs: ほぼ 閉じた ときに まつげの 帯を 細い 線に する 量
    for (const e of eyes) { const HE = e.HE;
      for (let j = 0; j < e.n; j++) { if (e.top[j] < 0) continue; const u = e.u[j], bump = 1 - (2 * u - 1) ** 2, ho = e.bot[j] + 4 - e.lb[j];   // ho: 開いた 所の 高さ（目の はしは 0）
        // 閉じた 線（まつげの 帯の 下）の 高さ: ふつうは 目の 下の ほうで ゆるい ∪、ea で ∩（にっこり）。目の はしから はしまで 1 本の 線に なる
        const c = e.yT + HE * ((.55 + .25 * bump) * (1 - p.ea) + (.8 - .55 * Math.pow(bump, .8)) * p.ea);
        let d = shut > 0 ? shut * (c - e.lb[j]) : shut * HE * .9 * (.35 + .65 * bump);
        d += Math.abs(p.et) * .32 * HE * (p.et > 0 ? u : 1 - u);   // まぶたの かたむき
        let r = p.el * (.55 * HE * Math.pow(bump, .6) + 2);           // 下まぶた（笑い目）
        if (shut > 0) r = Math.max(r, ho - d - p.eo * ho * 1.6);     // 閉じきる ときは 下まぶたも 上がって 帯に とどく
        const T = e.lb[j] - e.top[j] + 1; e.d[j] = d; e.r[j] = Math.min(Math.max(ho, 0), r); e.tp[j] = T + (1.3 + 2.2 * Math.sqrt(bump) - T) * cs; }
      e.gx = p.gx * 2.6; e.gy = p.gy * 2; e.es = p.es;
      layer(e.x0, e.ymin - 6, e.x1, e.ymax + 4, e.f); }
    M.ms = p.ms; M.mo = p.mo; M.mw = p.mw; M.mt = p.mt; M.mk = p.mk;
    const hx = M.hw * 1.3 * Math.max(1, p.mw) + 2; layer(Math.floor(M.cx - hx), mouth.ymin - 6, Math.ceil(M.cx + hx), Math.max(lip.ymax, mouth.ymax) + 12, mouthF);   // 下くちびるの かげが ない 顔も ある
    g2.putImageData(im, 0, 0);
  }

  // ---- 動かす: 表情へ なめらかに うつる・まばたき・目線・口ぱく ----
  const N0 = HERO_FACE.N0, KEYS = Object.keys(N0), LIST = HERO_FACE.LIST, cur = { ...N0 }, P = { ...N0 };
  const rnd = i => { const x = Math.sin(i * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x); }, ease = u => { u = cl(u, 0, 1); return u * u * (3 - 2 * u); };
  const blinkAt = s => s < 0 || s > .24 ? 0 : s < .07 ? ease(s / .07) : s < .1 ? 1 : 1 - ease((s - .1) / .14);   // 閉じるのは 速く（.07 秒）、開けるのは 少し ゆっくり（.14 秒）
  const flap = t => { const v = j => rnd(j * 1.91 + 21) < .2 ? 0 : .3 + .7 * rnd(j * 3.33 + 22), i = Math.floor(t / .12), w = j => rnd(j * 5.1 + 23) < .25 ? .1 : 1, J = Math.floor(t / 1.3);   // 口ぱく: .12 秒ごとの 音、1.3 秒ごとに ときどき 息つぎ
    return (v(i) + (v(i + 1) - v(i)) * ease(t / .12 - i)) * (w(J) + (w(J + 1) - w(J)) * ease((t / 1.3 - J - .85) / .15)); };
  let last = null, name = null, chg = -9, prev = '';
  function tick(t, o = {}) {
    const dt = last === null ? 9 : cl(t - last, 0, 2); last = t;
    const f = o.face || 'ふつう', tg = typeof f === 'string' ? LIST[f] || {} : f;
    if (typeof f === 'string' && f !== name) { if (name !== null && (tg.eo ?? 1) > .3) chg = t; name = f; }   // 顔を 変える ときに まばたきを 1 回
    const k = o.snap || dt > 1 ? 1 : 1 - Math.exp(-dt / .09);
    for (const key of KEYS) { cur[key] += ((tg[key] ?? N0[key]) - cur[key]) * k; P[key] = cur[key]; }
    if (o.blink !== false) { let b = 0;   // まばたき: 4 秒の 区切りごとに 1 回（ときどき 2 回 続けて）、表情が 変わる とき、大きく ふり向く とき
      for (let i = Math.floor(t / 4) - 1; i <= Math.floor(t / 4); i++) { const t1 = i * 4 + .3 + 3.3 * rnd(i * 1.37 + 3); b = Math.max(b, blinkAt(t - t1)); if (rnd(i * 2.71 + 9) < .22) b = Math.max(b, blinkAt(t - t1 - .34)); }
      b = Math.max(b, blinkAt(t - chg), o.turn != null ? blinkAt(t - o.turn) : 0);
      P.eo = cur.eo * (1 - b); P.br = cur.br - .5 * b; }   // まばたきでは まゆも ほんの 少し 下がる
    if (o.gaze) { P.gx = cl(cur.gx + o.gaze[0], -1.1, 1.1); P.gy = cl(cur.gy + o.gaze[1], -1.1, 1.1); }
    if (o.talk) { const v = flap(t) * o.talk; P.mo = cur.mo + .55 * v; P.mw = cur.mw * (1 - .08 * v); }
    for (const key of KEYS) P[key] = Math.round(P[key] * 64) / 64;
    const key = KEYS.map(k => P[k]).join(); if (key === prev) return false; prev = key; draw(P); return true; }
  // 確かめ用: ふつうの 顔を 描いて、元の 絵との ちがい（いちばん 大きい 差）を 返す。0 なら 1 ドットも 変わらない
  function test() { draw(N0); let m = 0; for (let i = 0; i < out.length; i++) if ((i & 3) !== 3) m = Math.max(m, Math.abs(out[i] - O[i])); prev = ''; return m; }
  draw(N0);
  return { box: C.box, canvas: cv, tick, draw, test, list: Object.keys(LIST), plate: () => { out.set(PL); g2.putImageData(im, 0, 0); prev = ''; } };
};
HERO_FACE.N0 = { eo: 1, el: 0, ea: 0, et: 0, es: 1, gx: 0, gy: 0, br: 0, bi: 0, ba: 0, ms: 0, mo: 0, mw: 1, mt: 0, mk: 0 };
// 表情（上の 値の 組）。書いて いない 値は ふつうの まま
HERO_FACE.LIST = {
  'ふつう': {},
  'ほほえみ': { eo: .9, el: .3, br: .4, bi: .4, ms: .6, mw: 1.04 },
  '笑う': { eo: .5, el: .55, ea: .4, br: 1.2, bi: .6, ms: 1, mo: .5, mw: 1.12, mt: .7 },
  'にっこり': { eo: 0, ea: 1, br: 1.4, bi: .8, ms: 1, mo: .25, mw: 1.1, mt: .3 },
  'おどろく': { eo: 1.15, es: .78, br: 3, bi: .8, mo: .75, mw: .62 },
  'こまる': { eo: .85, et: -.55, br: .6, bi: 3.6, ms: -.35, mw: .9, mk: -.2 },
  'かなしい': { eo: .62, et: -.7, gy: .7, br: -.2, bi: 3.6, ms: -.6, mw: .85 },
  '真剣': { eo: .82, et: .45, br: -1.2, bi: -2.4, ms: -.12, mw: .95 },
  'おこる': { eo: .95, et: .7, es: .9, br: -1.6, bi: -3.8, ms: -.5, mo: .15, mt: .8, mw: 1.05 },
  '考える': { eo: .78, et: .1, gx: 1, gy: -.9, ba: 2.6, bi: -.8, ms: -.15, mw: .82, mk: .55 },
  '力む': { eo: .4, el: .35, et: .5, br: -1, bi: -3, ms: -.3, mo: .22, mt: 1, mw: 1.15 },
  'ねむい': { eo: .42, et: -.15, br: -.6, bi: .6 },
  'ほっ': { eo: .45, el: .2, br: .2, bi: 1.6, ms: .45, mw: 1.02 },
};
// 町の 人の 顔の 場所は、それぞれの フォルダの sheetmodel.json の face に 書く（rig.js が json から 読む）。brows の light: true は 白い まゆ（げんじい）
// この 主人公の 顔の 場所（games/07-touge-juku/hero.png の 3 面図の 正面。ドット）。目・まゆ・口は この 中を さがす
//   eyes: 目の 範囲（out: 目じりの 向き。−1 は 絵の 左＝本人の 右目。まゆの 下の はしより 下を さがす。skip: [x0, y0, x1, y1] 目に かかる かみの 毛すじ。x0〜x1 の 列は y1 より 下だけ さがす）、brows: yb から 上へ さがす（先に さがす。th: 太さの 上限。右の まゆは 前がみに つながるので 8）。out・in は 外の はし（かみの 毛に つながる）と 目がしらの がわ
HERO_FACE.HERO = {
  box: [222, 116, 110, 96],
  eyes: [{ x0: 232, x1: 263, y0: 141, y1: 161, out: -1 }, { x0: 288, x1: 320, y0: 141, y1: 161, out: 1 }],
  brows: [{ x0: 234, x1: 266, yb: 140, out: 237, in: 265, th: 8 }, { x0: 284, x1: 321, yb: 140, out: 317, in: 285, th: 10 }],
  mouth: { x0: 259, x1: 293, y0: 187, y1: 195 }, lip: { x0: 264, x1: 289, y0: 195, y1: 203 },
};
