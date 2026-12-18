// 峠の宿場町の 町の部品（テイスト B: game-looks-7/retro.js の上に 作る）。
// 生成した絵（ref/screen.png）の 町家・庇・提灯・水路・橋・遠くの 雪山を、少ない面と 手で打った ドット絵の テクスチャで 作る。
// 使い方:
//   const TW = TOWN(THREE, K, R, WA);          // WA は game-looks-11/pack-wa2.js（提灯に使う）
//   TW.tex.*            … 町の テクスチャ。どれも { c: もとの色, seed }
//   TW.machiya(o)       … 2 階建ての 町家。前（通り側）が +z、棟は x にそう（平入り）。下の「町家の引数」
//                         返す Group の userData: { lanterns: [提灯], smoke: [けむりの出る 点（家の中の座標）] }
//   TW.canal(o)         … 石がきの 水路（z にそう）。{ x0, x1（水の はば）, z0（手前）, z1（奥）, water（水面の高さ） } → Group（userData.water が 水の材質）
//   TW.bridge(o)        … 板の 橋（x にわたす）。{ x0, x1, z, w }
//   TW.stakes(list)     … 水路の くい。[[x, z, 高さ], …]
//   TW.smoke(o)         … 煙突の けむり（ドットの かたまりが のぼって 消える）。{ x, y, z, s } → Group（userData.tick(t)）
//   TW.peaks(list, o)   … 遠くの 雪山。光の向きで 面の色を 焼きこむ（光に 左右されない）。list: [{ x, z, h, r, seed, snow }]
//   TW.ridge(o)         … 町の うしろの 林の 丘（同じく 色を 焼きこむ）
// 町家の引数:
//   w（通りに そった 長さ）, d（奥行き）, h1（1 階の 高さ）, h2（2 階）, pitch（屋根の こう配）, eave（軒の 出）, verge（妻側の 出）
//   bays: [['door'|'noren'|'lattice'|'wall', はば], …]  1 階の 通り側（左から。はばの 合計が w に 足りなければ 'wall' で うめる）
//   win2: [2 階の 窓の ある 柱間の 番号…]（柱間は span2 m ごと）
//   hisashi: { y, depth, drop, posts: [x…], lanterns: [x…] } 1 階の 上の 庇（ひさし）。posts が あれば 前に 柱
//   sign: { x, y }（2 階の かべから 腕を 出して 看板を つるす。看板の 面は 通りに 直角）   chimney: { x, z }   noren: のれんの 色
window.TOWN = (THREE, K, R, WA) => {
  const T = R.tex, memo = new Map(), tex = {};
  const once = (k, o, f) => { const key = k + JSON.stringify(o); if (!memo.has(key)) memo.set(key, f()); return memo.get(key); };
  const H = R.hash, cl = (A, i) => A[Math.max(0, Math.min(A.length - 1, i))];

  // ================= テクスチャ =================
  // かわら（うすい 板がわらの 列。下が 軒）。1 列 8 ドット、1 枚 8 ドット、列ごとに 半分 ずらす。列の 上に 前の 列の 影、下に 明るい へり
  tex.kawara = (o = {}) => once('kawara', o, () => { const P = R.Px(32), A = R.ramp(o.c || '#4c5263'), s = o.seed || 0;
    for (let r = 0; r < 4; r++) for (let k = 0; k < 4; k++) { const x0 = k * 8 + (r % 2) * 4, y0 = r * 8, h = H(k, r, s + 3), b = h < .22 ? 1 : h > .8 ? 3 : 2;
      for (let j = 0; j < 8; j++) for (let i = 0; i < 8; i++) {
        let c = j === 0 ? A[0] : j <= 2 ? cl(A, b - 1) : j === 6 ? cl(A, b + 1) : j === 7 ? cl(A, b + 2) : A[b];
        if (i === 0 && j > 0) c = j === 7 ? cl(A, b) : cl(A, b - 1);
        if (j > 2 && j < 6 && H(x0 + i, y0 + j, s + 9) > .93) c = cl(A, b - 1);    // しみ
        P.set(x0 + i, y0 + j, c); } }
    return T.from(P, { m: 1 }); });
  // 柱・はりの 木（こい茶。たての 木目）
  tex.hashira = (o = {}) => once('hashira', o, () => { const P = R.Px(16, 32), A = R.ramp(o.c || '#5e4432'), s = o.seed || 0;
    P.each((x, y) => { const g = H(x, Math.floor((y + x * 7) / 5), s + 1); return g > .82 ? A[1] : g < .12 ? A[3] : A[2]; });
    for (let k = 0; k < 3; k++) { const x = Math.floor(H(k, 0, s + 4) * 16), y = Math.floor(H(k, 1, s + 4) * 32); P.rect(x, y, 1, 3, A[0]); }   // ふし
    return T.from(P, { m: .6 }); });
  // しっくい（クリーム色。うすい むら と 小さな しみ）
  tex.shikkui = (o = {}) => once('shikkui', o, () => { const P = R.Px(32), A = R.ramp(o.c || '#d9c7a3', 6, { contrast: .55 }), s = o.seed || 0;
    P.each((x, y) => { const a = H(Math.floor(x / 4), Math.floor(y / 3), s + 2), b = H(x, y, s + 5); return a > .78 ? A[2] : a < .16 ? A[4] : b > .9 ? A[2] : A[3]; });
    for (let k = 0; k < 4; k++) { const x = Math.floor(H(k, 2, s) * 32), y = Math.floor(H(k, 3, s) * 32); P.rect(x, y, 2, 2, A[1]); }
    return T.from(P, { m: 1.4 }); });
  // 腰板（たての 板ばり）
  tex.koshi = (o = {}) => once('koshi', o, () => { const P = R.Px(32), A = R.ramp(o.c || '#6a4a32'), s = o.seed || 0;
    P.each((x, y) => { const k = Math.floor(x / 8), i = x % 8, b = H(k, 0, s) > .6 ? 3 : H(k, 1, s) < .25 ? 1 : 2, g = H(x, Math.floor(y / 6 + k), s + 7);
      return i === 0 ? A[0] : i === 1 ? cl(A, b + 1) : g > .85 ? cl(A, b - 1) : A[b]; });
    return T.from(P, { m: .8 }); });
  // 格子（まど 1 つ ぶん。おくは 暗く、たての 桟と 上下の わく）。1 枚を まど 1 つに 引きのばして はる
  tex.koushi = (o = {}) => once('koushi', o, () => { const P = R.Px(32), A = R.ramp(o.c || (o.paper ? '#4a3426' : '#6a4c34')), D = R.ramp(o.dark || '#3a3036'), W = R.ramp(o.paperC || '#dccba6', 6, { contrast: .5 }), n = o.n || 8;
    P.each((x, y) => o.paper ? (y % 11 === 0 ? W[2] : H(x >> 2, y >> 2, 5) > .8 ? W[2] : W[3]) : (y + x) % 7 === 0 ? D[1] : D[0]);
    if (o.lit) P.each((x, y) => y > 4 && y < 28 ? (H(x, y, 3) > .5 ? '#d8b070' : '#c89858') : undefined);   // 中の あかり
    const st = 32 / n; for (let k = 0; k < n; k++) { const x = Math.round(k * st + st / 2) - 1; P.rect(x, 0, 2, 32, A[2]); P.rect(x, 0, 1, 32, o.paper ? A[1] : A[4]); }
    P.rect(0, 0, 32, 3, A[2]); P.rect(0, 0, 32, 1, A[4]); P.rect(0, 29, 32, 3, A[1]); P.rect(0, 29, 32, 1, A[3]);
    P.rect(0, 0, 2, 32, A[1]); P.rect(30, 0, 2, 32, A[1]);
    return T.from(P, { m: 1 }); });
  // のれん（布。たての 切れめ 2 つは 抜き。上に 竿）
  tex.noren = (o = {}) => once('noren', o, () => { const P = R.Px(32, 24), A = R.ramp(o.c || '#e0d0b0'), cuts = [10, 21];
    P.each((x, y) => { const f = (x % 11) < 2 ? 2 : 3; return y > 19 && H(x, 0, 4) > .6 ? A[f - 1] : A[f]; });
    for (const c of cuts) P.rect(c, 5, 1, 19, null);
    P.rect(0, 0, 32, 3, A[1]); P.rect(0, 0, 32, 1, A[2]);
    for (let x = 0; x < 32; x++) if (!cuts.includes(x)) P.set(x, 23, A[1]);
    return T.from(P, { m: 1, cut: true }); });
  // 戸（引き戸 2 枚。わくと 中の さん）
  tex.to = (o = {}) => once('to', o, () => { const P = R.Px(32), A = R.ramp(o.c || '#5e4230');
    P.each((x, y) => { const i = x % 4, g = H(x, Math.floor(y / 5), 8); return i === 0 ? A[1] : g > .8 ? A[1] : g < .2 ? A[3] : A[2]; });
    for (const x of [0, 15, 16, 31]) P.rect(x, 0, 1, 32, A[0]); for (const y of [0, 10, 21, 31]) P.rect(0, y, 32, 1, A[0]); P.rect(0, 1, 32, 1, A[3]);
    P.rect(12, 14, 2, 4, A[0]); P.rect(18, 14, 2, 4, A[0]);   // 手かけ
    return T.from(P, { m: 1 }); });
  // 軒うら（たる木の ならび）
  tex.nokiura = (o = {}) => once('nokiura', o, () => { const P = R.Px(16), A = R.ramp(o.c || '#4a3628');
    P.each((x, y) => { const i = x % 16; return i < 4 ? (i === 0 ? A[1] : A[3]) : i === 4 ? A[0] : (H(x, y, 2) > .85 ? A[1] : A[2]); });
    return T.from(P, { m: .5 }); });
  // 看板（木の 板に 文字に 見えない 印）
  tex.kanban = (o = {}) => once('kanban', o, () => { const P = R.Px(32, 24), A = R.ramp(o.c || '#7a5a3a'), M = R.ramp('#2a2024');
    P.each((x, y) => H(x, Math.floor(y / 3), 6) > .8 ? A[2] : A[3]); P.rect(0, 0, 32, 2, A[1]); P.rect(0, 22, 32, 2, A[1]); P.rect(0, 0, 2, 24, A[1]); P.rect(30, 0, 2, 24, A[1]);
    for (let r = 0; r < 3; r++) for (let k = 0; k < 4; k++) if (H(k, r, o.seed || 0) > .25) { const w = 3 + Math.floor(H(k, r, 9) * 3); P.rect(5 + k * 6, 5 + r * 5, w, 2, M[1]); P.set(5 + k * 6 + w - 1, 7 + r * 5, M[1]); }
    return T.from(P, { m: 1 }); });
  // 戸口の おく（暗い 土間）
  tex.kura = (o = {}) => once('kura', o, () => { const P = R.Px(16), A = R.ramp(o.c || '#2c221e'); P.each((x, y) => y > 11 ? A[2] : H(x, y, 1) > .8 ? A[1] : A[0]); return T.from(P, { m: 1 }); });
  // 石だたみ（平たい 石を 列に しく。石の 上と 左に 光、下と 右に 影、すきまは 土と こけ）
  tex.ishi = (o = {}) => once('ishi', o, () => { const N = 64, P = R.Px(N), A = R.ramp(o.c || '#a39a8c', 6, { contrast: .8 }), G = R.ramp(o.gap || '#7a6e60', 6, { contrast: .7 }), M = R.ramp('#66784a'), s = o.seed || 0, sd = [];
    const rows = 7, cols = 5; for (let r = 0; r < rows; r++) for (let k = 0; k < cols; k++) sd.push([(k + .5 + (r % 2) * .5 + (H(k, r, s + 1) - .5) * .7) * N / cols, (r + .5 + (H(k, r, s + 2) - .5) * .5) * N / rows, k + r * cols]);
    for (let k = 0; k < 6; k++) sd.push([H(k, 9, s) * N, H(k, 10, s) * N, 100 + k]);   // 小さい 石を まぜて ならびを くずす
    const near = (x, y) => { let a = 1e9, b = 1e9, id = 0; for (const p of sd) { let dx = Math.abs(x - p[0]), dy = Math.abs(y - p[1]); dx = Math.min(dx, N - dx); dy = Math.min(dy, N - dy); const d = Math.hypot(dx * .8, dy) * (p[2] >= 100 ? 1.35 : 1); if (d < a) { b = a; a = d; id = p[2]; } else if (d < b) b = d; } return [b - a, id]; };
    const ids = []; for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) { const [e, id] = near(x + .5, y + .5); ids.push(e < 1.0 ? -1 : id); }
    const at = (x, y) => ids[(((y % N) + N) % N) * N + (((x % N) + N) % N)];
    P.each((x, y) => { const id = at(x, y); if (id < 0) return H(x, y, s + 6) > .86 ? M[2] : H(x, y, s + 7) > .5 ? G[2] : G[1];
      const v = H(id, 0, s + 3), b = v < .2 ? 2 : v > .78 ? 4 : 3, up = at(x, y - 1) < 0 || at(x - 1, y) < 0, dn = at(x, y + 1) < 0 || at(x + 1, y) < 0;
      return up ? cl(A, b + 1) : dn ? cl(A, b - 1) : H(x >> 1, y >> 1, s + 8 + id) > .9 ? cl(A, b - 1) : A[b]; });
    return T.from(P, { m: o.m || 2.2 }); });
  // 雪山・丘の けむりの かたまり（ドットの 雲）
  tex.puff = () => once('puff', {}, () => { const P = R.Px(16); P.clip = true; const A = R.ramp('#c8c4c4');
    P.each((x, y) => { const d = Math.hypot(x - 7.5, y - 7.5) + (H(x >> 2, y >> 2, 3) - .5) * 4; return d < 5.5 ? (x + y < 14 ? A[4] : A[3]) : d < 7 ? A[2] : null; });
    return T.from(P, { cut: true }); });

  // ================= 町家 =================
  function machiya(o = {}) {
    const w = o.w || 7, d = o.d || 5.5, h1 = o.h1 || 2.7, h2 = o.h2 ?? 2.3, Ht = h1 + h2, hw = w / 2, hd = d / 2, base = o.base ?? .28, p = o.pitch ?? .55, e = o.eave ?? .7, v = o.verge ?? .4, sd = o.seed || 0;
    const B = R.parts(), Pl = B.g(tex.shikkui({ c: o.wall, seed: sd })), Wd = B.g(tex.hashira({ c: o.wood })), Bd = B.g(tex.koshi({ c: o.koshi })), Rf = B.g(tex.kawara({ c: o.roof || '#646a7c', seed: sd })),
      St = B.g(T.stone({ c: o.stone || '#8e8b84' })), Sf = B.g(tex.nokiura()), Kd = B.g(tex.kura()), Ki = B.g(T.planks({ c: '#a08060' }));
    const ye = Ht - e * p, yr = Ht + hd * p, th = .12, Z = hd;   // 軒先の 高さ、棟の 高さ、屋根の あつみ
    // ---- 石の 土台と、しっくいの 箱（1 階・2 階） ----
    St.box(w + .08, base, d + .08, 0, 0, 0, { m: 1.2 });
    Pl.box(w, h1 - base, d, 0, base, 0, { m: 1.4, top: false, c0: .95, c1: .62 });
    Pl.box(w, h2 + .02, d, 0, h1, 0, { m: 1.4, top: false, c0: .92, c1: .7 });
    // ---- 1 階の 通り側 ----
    const bays = (o.bays || [['wall', w]]).slice(); let tot = bays.reduce((a, b) => a + b[1], 0); if (tot < w - .01) bays.push(['wall', w - tot]);
    const kuro = o.koshiH ?? .8, top1 = h1 - (o.lintel ?? .6); let x = -hw;
    const post = (px, y0 = base, y1 = h1) => Wd.box(.16, y1 - y0, .12, px, y0, Z + .04, { m: .6 });
    for (const [kind, bw] of bays) { const x0 = x, x1 = x + bw, cx = (x0 + x1) / 2; post(x0);
      if (kind === 'wall' || kind === 'lattice') { Bd.quad([x0, base, Z + .02], [x1, base, Z + .02], [x1, base + kuro, Z + .02], [x0, base + kuro, Z + .02], [0, 0, bw / .8, kuro / .8]); Wd.box(bw, .08, .06, cx, base + kuro, Z + .03, { m: .6 }); }
      if (kind === 'lattice') { const L = B.g(tex.koushi({ lit: o.lit })); L.quad([x0 + .12, base + kuro + .12, Z + .05], [x1 - .12, base + kuro + .12, Z + .05], [x1 - .12, top1 - .08, Z + .05], [x0 + .12, top1 - .08, Z + .05], [0, 0, Math.max(1, Math.round(bw / 1.1)), 1]); }
      if (kind === 'door') { const Dr = B.g(tex.to({ c: o.door })); Dr.quad([x0 + .08, base, Z + .03], [x1 - .08, base, Z + .03], [x1 - .08, top1, Z + .03], [x0 + .08, top1, Z + .03], [0, 0, Math.max(1, Math.round(bw / 1.4)), 1]); }
      if (kind === 'noren') { Kd.quad([x0 + .08, base, Z + .02], [x1 - .08, base, Z + .02], [x1 - .08, top1, Z + .02], [x0 + .08, top1, Z + .02], [0, 0, bw, top1 - base]);
        const Nr = B.g(tex.noren({ c: o.noren }), { cut: true, side: true }), nh = .78; Nr.quad([x0 + .04, top1 - nh, Z + .12], [x1 - .04, top1 - nh, Z + .12], [x1 - .04, top1 + .02, Z + .12], [x0 + .04, top1 + .02, Z + .12]);
        Wd.box(bw + .1, .05, .05, cx, top1, Z + .12, { m: .6 });
        St.box(bw * .8, .14, .45, cx, 0, Z + .3, { m: .8 }); }
      if (kind === 'door' || kind === 'noren') St.box(bw * .9, .1, .3, cx, base - .1, Z + .15, { m: .8 });
      x = x1; }
    post(hw);
    Wd.box(w + .12, .2, .14, 0, top1, Z + .06, { m: .6 });                 // 1 階の 上の はり
    // ---- 2 階の 通り側（柱・横の さん・格子の まど） ----
    const sp = o.span2 || 1.05, n2 = Math.max(2, Math.round(w / sp)), s2 = w / n2, win2 = o.win2 || [...Array(n2).keys()].filter(i => i % 3 !== 1);
    for (let i = 0; i <= n2; i++) Wd.box(.12, h2, .08, -hw + i * s2, h1, Z + .04, { m: .6 });
    const wb = h1 + (o.winB ?? .42), wt = Ht - (o.winT ?? .5);
    for (const [yy, hh] of [[h1, .14], [wb - .07, .07], [wt, .07], [Ht - .16, .16]]) Wd.box(w + .1, hh, .09, 0, yy, Z + .05, { m: .6 });
    const L2 = B.g(tex.koushi({ n: 6, paper: o.paper2 ?? true }));
    for (const i of win2) { const x0 = -hw + i * s2 + .17, x1 = x0 + s2 - .34; L2.quad([x0, wb, Z + .06], [x1, wb, Z + .06], [x1, wt, Z + .06], [x0, wt, Z + .06]);
      for (const xx of [x0 - .03, x1 + .03]) Wd.box(.06, wt - wb, .06, xx, wb, Z + .06, { m: .6 }); }
    // ---- 妻側（±x）の 木組みと 三角の かべ ----
    for (const sx of [-1, 1]) { const X = sx * (hw + .02), r = sx > 0;
      const tri = (y0, z0, z1, y1) => { const a = [X, y0, r ? z1 : z0], b = [X, y0, r ? z0 : z1], c = [X, y1, 0], u = q => [q[2] / 1.4, q[1] / 1.4]; Pl.tri(a, b, c, u(a), u(b), u(c)); };
      tri(Ht, -hd, hd, yr - th);
      const sideBox = (zz, yy, ww, hh, dd) => Wd.box(.08, hh, ww, X + sx * .03, yy, zz, { m: .6 });
      for (const zz of [-hd + .06, hd - .06]) sideBox(zz, base, .14, Ht - base);
      const ns = Math.max(2, Math.round(d / 1.4)); for (let i = 1; i < ns; i++) sideBox(-hd + i * d / ns, h1, .1, h2);
      for (const yy of [h1, Ht - .16]) sideBox(0, yy, d, .16);
      sideBox(0, Ht, .1, yr - Ht - .1);                                        // 妻の まん中の 柱
      const ym = Ht + (yr - Ht) * .42, hz = hd * (1 - .42); sideBox(0, ym, hz * 2, .1); }
    // ---- 大屋根（切妻。棟は x にそう） ----
    const X0 = -hw - v, X1 = hw + v, sl = Math.hypot(hd + e, yr - ye), mr = 1, ru = (X1 - X0) / mr, rv = sl / mr;
    Rf.quad([X0, ye, Z + e], [X1, ye, Z + e], [X1, yr, 0], [X0, yr, 0], [0, 0, ru, rv]);
    Rf.quad([X1, ye, -Z - e], [X0, ye, -Z - e], [X0, yr, 0], [X1, yr, 0], [0, 0, ru, rv]);
    Sf.quad([X0, yr - th, 0], [X1, yr - th, 0], [X1, ye - th, Z + e], [X0, ye - th, Z + e], [0, 0, (X1 - X0) / .5, 1]);
    Sf.quad([X1, yr - th, 0], [X0, yr - th, 0], [X0, ye - th, -Z - e], [X1, ye - th, -Z - e], [0, 0, (X1 - X0) / .5, 1]);
    Wd.quad([X0, ye - th - .04, Z + e], [X1, ye - th - .04, Z + e], [X1, ye + .01, Z + e], [X0, ye + .01, Z + e], [0, 0, (X1 - X0) / .6, .2]);      // 鼻かくし
    Wd.quad([X1, ye - th - .04, -Z - e], [X0, ye - th - .04, -Z - e], [X0, ye + .01, -Z - e], [X1, ye + .01, -Z - e], [0, 0, (X1 - X0) / .6, .2]);
    for (const sx of [-1, 1]) { const X = sx * (hw + v), lo = th + .08, hi = .03;               // 破風板
      const qd = (a, b, c, dd) => sx > 0 ? Wd.quad(a, b, c, dd, [0, 0, 1, sl / .6]) : Wd.quad(b, a, dd, c, [0, 0, 1, sl / .6]);
      qd([X, ye - lo, Z + e], [X, yr - lo, 0], [X, yr + hi, 0], [X, ye + hi, Z + e]);
      qd([X, yr - lo, 0], [X, ye - lo, -Z - e], [X, ye + hi, -Z - e], [X, yr + hi, 0]); }
    Rf.box(X1 - X0 + .12, .16, .34, 0, yr - .06, 0, { m: 1, c0: .7, c1: .8 });                      // 棟
    for (const sx of [-1, 1]) Rf.box(.22, .3, .4, sx * (X1 + .02), yr - .08, 0, { m: 1, c0: .6, c1: .7 });   // 棟の はしの かざり
    for (let xx = X0 + .25; xx < X1 - .1; xx += .5) for (const sz of [1, -1]) Ki.box(.08, .08, .3, xx, ye - th - .08, sz * (Z + e - .2), { m: .5 });   // たる木の はな
    // ---- 庇（1 階の 上） ----
    const hs = o.hisashi; const lanterns = [];
    if (hs) { const y = hs.y ?? h1 - .02, dp = hs.depth ?? 1, dr = hs.drop ?? .38, a0 = -hw - .12, a1 = hw + .12, Zf = Z + dp, yf = y - dr, t2 = .1;
      Rf.quad([a0, yf, Zf], [a1, yf, Zf], [a1, y, Z], [a0, y, Z], [0, 0, (a1 - a0) / mr, Math.hypot(dp, dr) / mr]);
      const Fb = B.g(T.planks({ c: '#7a5a40' })); Fb.quad([a0, yf - t2, Zf], [a1, yf - t2, Zf], [a1, yf, Zf], [a0, yf, Zf], [0, 0, (a1 - a0) / 1.5, .12]);
      Sf.quad([a0, y - t2, Z], [a1, y - t2, Z], [a1, yf - t2, Zf], [a0, yf - t2, Zf], [0, 0, (a1 - a0) / .5, 1]);
      Wd.quad([a1, yf - t2, Zf], [a1, y - t2, Z], [a1, y, Z], [a1, yf, Zf]); Wd.quad([a0, y - t2, Z], [a0, yf - t2, Zf], [a0, yf, Zf], [a0, y, Z]);
      if (hs.posts) { for (const px of hs.posts) { Wd.box(.17, yf - t2, .17, px, 0, Zf - .14, { m: .6 }); St.box(.3, .14, .3, px, 0, Zf - .14, { m: .8 }); }
        Wd.box(a1 - a0, .16, .15, 0, yf - t2 - .16, Zf - .14, { m: .6 }); }
      else for (const px of [a0 + .3, 0, a1 - .3]) Wd.quad([px - .05, y - .55, Z + .05], [px + .05, y - .55, Z + .05], [px + .05, yf - t2, Zf - .2], [px - .05, yf - t2, Zf - .2]);
      for (const lx of hs.lanterns || []) { const hy = yf - t2 - (hs.posts ? .16 : 0), lh = .52, cord = Math.max(.06, hy - (hs.ly ?? 1.62) - lh / 2);
        const L = WA.chochin({ c: hs.lc || '#f6c46c', mark: 'none', r: .2, h: lh, cord }); L.position.set(lx, hy, Zf - .28); lanterns.push(L); } }
    // ---- 看板（2 階の かべから 腕を 出して つるす） ----
    if (o.sign) { const sx = o.sign.x ?? 0, sy = o.sign.y ?? h1 + h2 * .62, ln = o.sign.len ?? 1.0, Kb = B.g(tex.kanban({ seed: sd }));
      Wd.box(.08, .08, ln, sx, sy, Z + ln / 2, { m: .6 }); Wd.quad([sx - .03, sy - .55, Z + .02], [sx + .03, sy - .55, Z + .02], [sx + .03, sy, Z + ln * .55], [sx - .03, sy, Z + ln * .55]);
      const bz0 = Z + ln * .3, bz1 = Z + ln * .95, by1 = sy - .12, by0 = by1 - .5, t = .03;
      Kb.quad([sx + t, by0, bz1], [sx + t, by0, bz0], [sx + t, by1, bz0], [sx + t, by1, bz1]); Kb.quad([sx - t, by0, bz0], [sx - t, by0, bz1], [sx - t, by1, bz1], [sx - t, by1, bz0]);
      Wd.box(.07, .03, bz1 - bz0, sx, by0 - .03, (bz0 + bz1) / 2, { m: .6 }); Wd.box(.07, .03, bz1 - bz0, sx, by1, (bz0 + bz1) / 2, { m: .6 });
      for (const zz of [bz0 + .06, bz1 - .06]) Wd.box(.02, .12, .02, sx, by1, zz, { m: .6 }); }
    // ---- 煙突（石。屋根の うしろの 面から 出す） ----
    const smoke = []; if (o.chimney) { const cx = o.chimney.x ?? hw * .5, cz = o.chimney.z ?? -hd * .35, yb = yr - Math.abs(cz) * p - .3, yt = yr + .7;
      St.box(.5, yt - yb, .5, cx, yb, cz, { m: .9 }); St.box(.64, .12, .64, cx, yt, cz, { m: .9, c0: .8 }); smoke.push([cx, yt + .15, cz]); }
    const g = B.group(); for (const L of lanterns) g.add(L); g.userData = { lanterns, smoke, eaveY: ye, ridgeY: yr }; return g; }

  // ================= 水路・橋・くい =================
  function canal(o = {}) { const x0 = o.x0 ?? -2.05, x1 = o.x1 ?? -1.2, z0 = o.z0 ?? 8, z1 = o.z1 ?? -30, wl = o.water ?? -.18, top = o.top ?? .3, cw = o.capW ?? .36, B = R.parts(),
      St = B.g(T.stone({ c: o.stone || '#8a8a84', moss: .4 })), Cp = B.g(T.stone({ c: o.cap || '#a6a49c' })), Wd = B.g(tex.hashira()), ms = 1.1;
    // 左（外がわ）は 水に 面して 高い 石がき。右（通りがわ）は 石だたみが そのまま 水に 落ちる 低い 石の かべ
    St.quad([x0, wl - .2, z0], [x0, wl - .2, z1], [x0, top - .1, z1], [x0, top - .1, z0], [0, 0, (z0 - z1) / ms, (top - wl + .1) / ms]);
    St.quad([x1, wl - .2, z1], [x1, wl - .2, z0], [x1, 0, z0], [x1, 0, z1], [0, 0, (z0 - z1) / ms, (.2 - wl) / ms]);
    let z = z0, k = 0; while (z > z1) { const len = .55 + H(k, 2, 7) * .5, hh = .13 + H(k, 2, 8) * .05; Cp.box(cw, hh, len - .04, x0 - cw / 2 + .03, top - .12, z - len / 2, { m: .7 }); z -= len; k++; }
    z = z0; k = 0; while (z > z1) { const len = .35 + H(k, 4, 7) * .35; Cp.box(.16, .05, len - .03, x1 + .08, -.025, z - len / 2, { m: .5, c1: .9 }); z -= len; k++; }   // 通りがわの ふち石（平ら）
    for (const [zz, hh] of o.posts || []) Wd.box(.12, hh - wl + .1, .12, x0 + .07, wl - .1, zz, { m: .5, taper: .92 });            // 石がきの 前の くい
    for (const [zz, hh] of o.posts2 || []) Wd.box(.12, hh - wl + .1, .12, x1 - .07, wl - .1, zz, { m: .5, taper: .9 });            // 通りがわの みじかい くい
    St.quad([x0, wl - .2, z1], [x1, wl - .2, z1], [x1, top - .1, z1], [x0, top - .1, z1], [0, 0, (x1 - x0) / ms, (top - wl + .1) / ms]);   // おくの はしの 石がき（手前を 向く）
    const Wt = R.geo(), frames = T.water({ c: o.c || '#4c7a92', frames: 4 }), seg = 1.5;
    for (let zz = z0; zz > z1; zz -= seg) { const za = zz, zb = Math.max(z1, zz - seg); Wt.quad([x0, wl, za], [x1, wl, za], [x1, wl, zb], [x0, wl, zb], [x0 / 1.5, -za / 1.5, x1 / 1.5, -zb / 1.5]); }
    const wm = Wt.mesh(frames[0]); wm.castShadow = false;
    const g = B.group(); g.add(wm); g.userData = { water: wm.material, frames }; return g; }
  function bridge(o = {}) { const x0 = o.x0 ?? -2.8, x1 = o.x1 ?? -1.1, z = o.z ?? 0, w = o.w ?? 1.1, y0 = o.y0 ?? .34, y1 = o.y1 ?? .06, B = R.parts(), Pk = B.g(T.planks({ c: o.c || '#7a5a3e', w: 4 })), Wd = B.g(tex.hashira());
    // 板は 水路を わたる 向き（x）に ならべ、左（石がきの 上）から 右（通り）へ ゆるく 下げる
    const len = Math.hypot(x1 - x0, y0 - y1), ang = Math.atan2(y0 - y1, x1 - x0), cx = (x0 + x1) / 2, cy = (y0 + y1) / 2, n = Math.round(w / .22);
    for (let i = 0; i < n; i++) { const z0 = z - w / 2 + i * w / n, z1 = z0 + w / n - .025, dy = (H(i, 3, 1) - .5) * .02; Pk.at(R.TR(cx, cy + dy, (z0 + z1) / 2, 0, 0, -ang)).box(len, .05, z1 - z0, 0, -.025, 0, { uv: [0, i / n, len / 1.6, (i + .9) / n], c0: .75 }).at(null); }
    for (const zz of [z - w / 2 + .1, z + w / 2 - .1]) Wd.at(R.TR(cx, cy, zz, 0, 0, -ang)).box(len - .2, .08, .08, 0, -.11, 0, { m: .6 }).at(null);
    return B.group(); }
  function stakes(list) { const B = R.parts(), Wd = B.g(T.planks({ c: '#6a5038' })); for (const [x, z, h, y0] of list) Wd.box(.13, h, .13, x, y0 ?? -.4, z, { m: .5, taper: .9 }); return B.group(); }

  // ================= けむり =================
  function smoke(o = {}) { const g = new THREE.Group(), n = o.n || 7, s = o.s || .5, list = [], t0 = H(o.x || 0, o.z || 0, 2) * 10;
    for (let i = 0; i < n; i++) { const m = new THREE.SpriteMaterial({ map: tex.puff(), transparent: true, opacity: .8, depthWrite: false, color: o.c || '#d8d0d0' }), sp = new THREE.Sprite(m); g.add(sp); list.push(sp); }
    g.position.set(o.x || 0, o.y || 0, o.z || 0); g.userData.dyn = true;
    g.userData.tick = t => list.forEach((sp, i) => { const f = ((t + t0) * (o.speed || .12) + i / n) % 1, k = s * (.5 + f * 1.4), rise = o.rise || 2.6;
      sp.position.set(f * f * (o.drift ?? 1.2) + Math.sin(i * 2.1 + t * .7) * .08, f * rise, 0); sp.scale.set(k, k, 1); sp.material.opacity = (f < .1 ? f * 8 : 1 - f) * (o.a ?? .85); });
    return g; }

  // ================= 遠くの 雪山と 林の 丘 =================
  // 面ごとに 光の向き（左の 夕日）で 色を 決めて 焼きこむ。ひなたの 雪は もも色、かげは 青むらさき
  const col = c => new THREE.Color(c);
  function bake(G, pts, faceColor) { const P = [], C = []; for (const f of pts) { const [a, b, c] = f, n = new THREE.Vector3().subVectors(b, a).cross(new THREE.Vector3().subVectors(c, a)).normalize(), k = faceColor(n, (a.y + b.y + c.y) / 3, f);
      for (const q of [a, b, c]) { P.push(q.x, q.y, q.z); C.push(k.r, k.g, k.b); } }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('color', new THREE.Float32BufferAttribute(C, 3)); return g; }
  // 山なみ: 峰（{ x, z, h, r, shape, sx }）を 重ねた 高さを ます目の 面にし、尾根の でこぼこを 足す。面ごとに 雪・岩・すその 色を 光の 向きで 焼きこむ
  //   o: { x0, x1, z0, z1, n, m（ます目の 数）, light, haze, snow（雪の 高さ 0〜1。峰ごとの snow が 優先）}
  const vn = (x, z, s) => { const i = Math.floor(x), j = Math.floor(z), fx = x - i, fz = z - j, u = fx * fx * (3 - 2 * fx), v = fz * fz * (3 - 2 * fz), h = (a, b) => H(a, b, s);
    return (h(i, j) * (1 - u) + h(i + 1, j) * u) * (1 - v) + (h(i, j + 1) * (1 - u) + h(i + 1, j + 1) * u) * v; };
  const ridged = (x, z, s) => { let a = 0, f = 1, w = .5; for (let k = 0; k < 4; k++) { a += (1 - Math.abs(vn(x * f, z * f, s + k) * 2 - 1)) * w; f *= 2.1; w *= .5; } return a / .94; };
  function peaks(list, o = {}) {   // 山ごとに light を 持てる（絵では 左の 山は 右の 面、右の 山は 左の 面が 夕日に 染まる）
    const L = new THREE.Vector3(...(o.light || [-1, .25, .35])).normalize(), haze = col(o.haze || '#b8aab4');
    const C = { snowL: col(o.snowLit || '#f0c4ae'), snowD: col(o.snowShade || '#8a92ae'), rockL: col(o.rockLit || '#b09088'), rockD: col(o.rockShade || '#5e6680'), lowL: col(o.lowLit || '#6e7a70'), lowD: col(o.lowShade || '#4c5868') };
    const x0 = o.x0 ?? -1000, x1 = o.x1 ?? 1000, z0 = o.z0 ?? -450, z1 = o.z1 ?? -1700, n = o.n || 80, m = o.m || 44;
    const hAt = (x, z) => { let best = 0, who = null; for (const p of list) { const dx = (x - p.x) / (p.sx || 1), dz = z - p.z, d = Math.hypot(dx, dz) / p.r; if (d >= 1) continue;
        const rg = ridged(x / (p.rs || 90), z / (p.rs || 90), p.seed || 0), hh = p.h * Math.pow(1 - d, p.shape || 1.1) * (.72 + .45 * rg); if (hh > best) { best = hh; who = p; } } return [best, who]; };
    const V = []; for (let j = 0; j <= m; j++) for (let i = 0; i <= n; i++) { const x = x0 + (x1 - x0) * i / n + (H(i, j, 7) - .5) * (x1 - x0) / n * .5, z = z0 + (z1 - z0) * j / m; const [h, p] = hAt(x, z); V.push([new THREE.Vector3(x, h - 2, z), p]); }
    const tris = []; for (let j = 0; j < m; j++) for (let i = 0; i < n; i++) { const a = V[j * (n + 1) + i], b = V[j * (n + 1) + i + 1], c = V[(j + 1) * (n + 1) + i + 1], d = V[(j + 1) * (n + 1) + i];
      if (a[0].y < 0 && b[0].y < 0 && c[0].y < 0 && d[0].y < 0) continue; const k = (i + j) % 2; if (k) tris.push([a, c, b], [a, d, c]); else tris.push([a, d, b], [b, d, c]); }
    const P = [], Cc = []; for (const t of tris) { const [a, b, c] = t.map(q => q[0]), nn = new THREE.Vector3().subVectors(c, a).cross(new THREE.Vector3().subVectors(b, a)).normalize(), p = t[0][1] || t[1][1] || t[2][1];
      if (nn.y < 0) nn.negate(); const lit = nn.dot(p && p.light ? new THREE.Vector3(...p.light).normalize() : L), tt = Math.min(1, Math.max(0, (lit - .02) * 2.4)), yy = (a.y + b.y + c.y) / 3, ph = p ? p.h : 1, hg = yy / ph, sn = p ? (p.snow ?? o.snow ?? .5) : 2, j = (H(Math.round(a.x / 7), Math.round(a.z / 7), 3) - .5) * .16;
      const steep = 1 - nn.y, k = hg > sn + j + steep * .12 ? C.snowD.clone().lerp(C.snowL, tt) : hg > sn * .5 + j ? C.rockD.clone().lerp(C.rockL, tt * .85) : C.lowD.clone().lerp(C.lowL, tt * .7);
      k.lerp(haze, Math.min(.7, (p && p.haze) || 0)); for (const q of [a, b, c]) { P.push(q.x, q.y, q.z); Cc.push(k.r, k.g, k.b); } }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('color', new THREE.Float32BufferAttribute(Cc, 3));
    return new THREE.Mesh(g, new THREE.MeshBasicMaterial({ vertexColors: true, fog: false })); }
  // 林の 丘（町の 左右と 奥）。高さの 関数 h(x,z) を ます目で 面にし、木の 色を 焼きこむ
  function ridge(o = {}) { const { x0, x1, z0, z1, n = 24, m = 18 } = o, hf = o.h, L = new THREE.Vector3(...(o.light || [-1, .6, .3])).normalize(), lit = col(o.lit || '#6e7a50'), dk = col(o.dark || '#3e4a3c'), hz = col(o.haze || '#8e96a0'), tris = [];
    const V = (i, j) => { const x = x0 + (x1 - x0) * i / n, z = z0 + (z1 - z0) * j / m; return new THREE.Vector3(x, hf(x, z), z); };
    for (let j = 0; j < m; j++) for (let i = 0; i < n; i++) { const a = V(i, j), b = V(i + 1, j), c = V(i + 1, j + 1), d = V(i, j + 1); tris.push([a, c, b], [a, d, c]); }
    const geo = bake(null, tris, (nn, y, f) => { const t = Math.min(1, Math.max(0, nn.dot(L)) * 1.4), z = (f[0].z + f[1].z + f[2].z) / 3; return dk.clone().lerp(lit, t).lerp(hz, Math.min(.85, Math.max(0, (-z - (o.hz0 || 40)) / (o.hz1 || 260)))); });
    const me = new THREE.Mesh(geo, new THREE.MeshBasicMaterial({ vertexColors: true, side: THREE.DoubleSide })); return me; }

  // 町の 木戸（峠への 出口）。2 本の 柱と 笠木、小さな かわらの 屋根、しまった 格子の 戸。左右は 板べい。正面 +z、はば w（全体）、gate（戸の はば）
  function kido(o = {}) { const w = o.w ?? 4.4, gw = o.gate ?? 2.6, h = o.h ?? 2.5, B = R.parts(), Hs = B.g(tex.hashira()), Kw = B.g(tex.kawara()), Ks = B.g(tex.koushi({ n: 6 })), Pk = B.g(T.planks({ c: '#6e5238', w: 6 })), Sf = B.g(tex.nokiura());
    for (const sx of [-1, 1]) { Hs.box(.22, h + .25, .22, sx * gw / 2, 0, 0, { m: .6 }); St0(B).box(.36, .16, .36, sx * gw / 2, 0, 0, { m: .8 }); }
    Hs.box(gw + .7, .16, .18, 0, h, 0, { m: .6 }); Hs.box(gw, .12, .14, 0, h - .5, 0, { m: .6 });                     // 笠木と 貫
    const rw = gw / 2 + .55, ry0 = h + .16, ry1 = h + .52, rd = .62;                                                   // 屋根（前と うしろの 2 枚）
    for (const sz of [-1, 1]) { const a = [-rw, ry0, sz * rd], b = [rw, ry0, sz * rd], c = [rw, ry1, 0], d = [-rw, ry1, 0]; if (sz > 0) Kw.quad(a, b, c, d, [0, 0, rw * 2 / 1.1, rd / .9]); else Kw.quad(b, a, d, c, [0, 0, rw * 2 / 1.1, rd / .9]);
      if (sz > 0) Sf.quad(d, c, b, a, [0, 0, rw * 2 / .8, 1]); else Sf.quad(c, d, a, b, [0, 0, rw * 2 / .8, 1]); }
    Hs.box(rw * 2 + .1, .07, .1, 0, ry1 - .02, 0, { m: .5 });                                                         // むね
    for (const sx of [-1, 1]) { const x0 = sx < 0 ? -gw / 2 + .11 : .01, x1 = sx < 0 ? -.01 : gw / 2 - .11; Ks.quad([x0, .12, .04], [x1, .12, .04], [x1, h - .56, .04], [x0, h - .56, .04], [0, 0, 1, 1]); Ks.quad([x1, .12, -.04], [x0, .12, -.04], [x0, h - .56, -.04], [x1, h - .56, -.04], [0, 0, 1, 1]); }
    for (const sx of [-1, 1]) { const a = sx * (gw / 2 + .11), b = sx * w / 2, x0 = Math.min(a, b), x1 = Math.max(a, b), fh = 1.75;   // 板べい
      Pk.box(x1 - x0, fh, .08, (x0 + x1) / 2, 0, 0, { uv: [0, 0, (x1 - x0) / 1.2, fh / 1.2] }); Hs.box(x1 - x0 + .1, .1, .16, (x0 + x1) / 2, fh, 0, { m: .6 }); Hs.box(.14, fh + .05, .14, b, 0, 0, { m: .6 }); }
    return B.group(); }
  const St0 = B => B.g(T.stone({ c: '#8e8b84' }));

  return { tex, machiya, canal, bridge, stakes, smoke, peaks, ridge, kido };
};
