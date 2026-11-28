// 第 15 集のゲームボーイふう（携帯機）の案で使い回す物。pix2d.js の PIX2D({ machine: 'gb' }) を作ってから const G = PACK_GB(P)。
// 4 段の色だけで描くための道具：文字の行で打つ小さな絵、3 つの向きの人、体力のバー、メニューの窓とカーソル、
// 画面ぜんたいの段のおきかえ（点滅＝反転、白へ・黒へのフェード）、切りかえの すだれ、小さな記号（ハート・かぎ・星）。
window.PACK_GB = P => {
  const G = {}, ctx = P.ctx, C = P.GB;
  // ---- 行で打つ：'.'＝すけ、'0'〜'3'＝mat の段。map で文字ごとに [素材, 段] を決められる ----
  G.pix = (rows, mat = 'ink', map = {}) => { const S = P.surface(Math.max(...rows.map(r => r.length)), rows.length);
    rows.forEach((r, y) => [...r].forEach((ch, x) => { if (map[ch]) S.set(x, y, map[ch][0], map[ch][1]); else if (ch >= '0' && ch <= '3') S.set(x, y, mat, +ch); }));
    return S.toCanvas(); };
  G.flipY = c => { const f = document.createElement('canvas'); f.width = c.width; f.height = c.height; const g = f.getContext('2d'); g.translate(0, c.height); g.scale(1, -1); g.drawImage(c, 0, 0); return f; };

  // ---- 人（16×16。下・上・横の 3 つの向きと、足の 2 コマ。第 15 集の村の人と同じ形） ----
  const BODY = ['...kcccCCccck...', '..kscccccccsk...', '..kkcccccccckk..', '...kppppppppk...'];
  const DOWN = ['......kkkk......', '....kkhhhhkk....', '...khhhHHhhhk...', '..khhHHhhhhhhk..', '..khhhhhhhhhhk..', '..khsshhhhsshk..', '..kssssssssssk..', '..kssksssskssk..', '...kssssssssk...', '....kkSSSSkk....', ...BODY];
  const UP = ['......kkkk......', '....kkhhhhkk....', '...khhhHHhhhk...', '..khhHHhhhhhhk..', '..khhhhhhhhhhk..', '..khhhhhhhhhhk..', '..khhhhhhhhhhk..', '..khhhhhhhhhhk..', '...khhhhhhhhk...', '....kkSSSSkk....', ...BODY];
  const SIDE = ['......kkkkk.....', '....kkhhhhhk....', '...khhhHHhhhk...', '...khhhhhhHhhk..', '...khhhhhhhhhk..', '...khhhhhsssk...', '...khhhhssssk...', '...khhhssskssk..', '....khssssssk...', '.....kkSSSkk....', '....kccCCcck....', '....kcccccsk....', '....kkcccckk....', '....kppppppk....'];
  const LEGS = { d: [['....kpk..kpk....', '...kbbk..kbbk...'], ['...kpk....kpk...', '...kbk....kbbk..']], s: [['....kpk.kpk.....', '....kbbkkbbk....'], ['.....kppk.......', '.....kbbk.......']] };
  G.person = (cols, rows = {}) => { const f = (r, legs) => P.sprite([...r, ...legs], cols), dn = rows.down || DOWN, up = rows.up || UP, sd = rows.side || SIDE;
    const d = [f(dn, LEGS.d[0]), f(dn, LEGS.d[1])], u = [f(up, LEGS.d[0]), f(up, LEGS.d[1])], r = [f(sd, LEGS.s[0]), f(sd, LEGS.s[1])]; return { d, u, r, l: r.map(P.flip) }; };
  G.ROWS = { DOWN, UP, SIDE, BODY };

  // ---- 体力のバー：黒いふち、中は明るく、残りは暗い段。少ないときは点滅 ----
  G.bar = (x, y, w, h, k, t = 0) => { k = Math.max(0, Math.min(1, k)); ctx.fillStyle = C[0]; ctx.fillRect(x, y, w, h); ctx.fillStyle = C[3]; ctx.fillRect(x + 1, y + 1, w - 2, h - 2);
    const f = Math.round((w - 2) * k); if (k < .3 && Math.floor(t * 6) % 2) return; ctx.fillStyle = k < .3 ? C[1] : C[0]; ctx.fillRect(x + 1, y + 1, f, h - 2); if (h > 3) { ctx.fillStyle = C[1]; ctx.fillRect(x + 1, y + h - 2, f, 1); } };
  // ---- カーソル（右向きの 3 角、4×7） ----
  G.cursor = (x, y, col = C[0]) => { ctx.fillStyle = col; for (let i = 0; i < 4; i++) ctx.fillRect(Math.round(x) + i, Math.round(y) + i, 1, 7 - 2 * i); };
  // ---- メニューの窓：items を たてに並べ、sel にカーソル。blink で えらんだ時の点滅 ----
  G.menu = (x, y, w, items, sel, op = {}) => { const lh = op.lh || 12, pad = 6, h = pad * 2 + lh * items.length - (lh - 10) + (op.title ? lh : 0);
    P.window(x, y, w, h); let yy = y + pad - 1; if (op.title) { P.text(op.title, x + pad, yy); yy += lh; ctx.fillStyle = C[1]; ctx.fillRect(x + 4, yy - 2, w - 8, 1); }
    items.forEach((s, i) => { const on = i === sel; if (!(on && op.blink)) P.text(s, x + pad + 6, yy); if (on && !(op.cursorBlink && Math.floor(op.cursorBlink * 4) % 2)) G.cursor(x + pad - 1, yy + 2); yy += lh; }); return h; };

  // ---- 画面ぜんたいの段のおきかえ（4 色だけなので、色を段に読みもどしてから並べかえる） ----
  const RGB = C.map(c => [parseInt(c.slice(1, 3), 16), parseInt(c.slice(3, 5), 16), parseInt(c.slice(5, 7), 16)]), IDX = {}; RGB.forEach((c, i) => { IDX[c[1]] = i; });
  G.remap = (f, x = 0, y = 0, w = P.W, h = P.H, g = ctx) => { x = Math.round(x); y = Math.round(y); const im = g.getImageData(x, y, w, h), d = im.data; for (let i = 0; i < d.length; i += 4) { const k = IDX[d[i + 1]]; if (k === undefined) continue; const n = RGB[Math.max(0, Math.min(3, f(k)))]; d[i] = n[0]; d[i + 1] = n[1]; d[i + 2] = n[2]; } g.putImageData(im, x, y); };
  G.invert = (x, y, w, h, g) => G.remap(k => 3 - k, x, y, w, h, g);   // はんいと g（別の canvas の 2d）を わたすと、そこだけ反転（当たった部品の点滅など。すけた所は そのまま）
  G.toWhite = n => { if (n > 0) G.remap(k => k + n); };
  G.toBlack = n => { if (n > 0) G.remap(k => k - n); };
  // 切りかえの すだれ：8 ドットの帯が、左右から交互に のびて画面を閉じる（k＝0〜1）
  G.blinds = (k, col = C[0]) => { ctx.fillStyle = col; for (let y = 0; y < P.H; y += 8) { const w = Math.round(P.W * Math.min(1, k * 1.25 - (y / P.H) * .25)); if (w <= 0) continue; if ((y >> 3) % 2) ctx.fillRect(P.W - w, y, w, 8); else ctx.fillRect(0, y, w, 8); } };

  // ---- 数字の字（5×7 のドット。上の表示・とくてん・ダメージに。端末の字より 0 と 8 が読みやすい） ----
  const DG = { 0: '.###.#...##..###.#.###..##...#.###.', 1: '..#...##....#....#....#....#...###.', 2: '.###.#...#....#...#...#...#....#####', 3: '####.....#....#.###.....#....#####.',
    4: '...#...##..#.#.#..#.#####...#....#.', 5: '######....####.....#....##...#.###.', 6: '.###.#....#....####.#...##...#.###.', 7: '#####....#...#...#...#....#....#...',
    8: '.###.#...##...#.###.#...##...#.###.', 9: '.###.#...##...#.####....#....#.###.', '×': '.....#...#.#.#...#...#.#.#...#.....', '-': '...............#####...............', '+': '.......#....#..#####..#....#.......' };
  G.num = (str, x, y, col = C[0], edge) => { x = Math.round(x); y = Math.round(y); [...String(str)].forEach((ch, i) => { const g = DG[ch]; if (!g) return;
    if (edge) { ctx.fillStyle = edge; for (let k = 0; k < 35; k++) if (g[k] === '#') ctx.fillRect(x + i * 6 + (k % 5) - 1, y + ((k / 5) | 0) - 1, 3, 3); }
    ctx.fillStyle = col; for (let k = 0; k < 35; k++) if (g[k] === '#') ctx.fillRect(x + i * 6 + (k % 5), y + ((k / 5) | 0), 1, 1); }); };
  // ---- 小さな記号（窓や上の数字の表示で使う） ----
  G.ICON = {
    heart: G.pix(['.00.00.', '0330220', '0332220', '0222220', '.02220.', '..020..', '...0...'], 'red'),
    heartE: G.pix(['.00.00.', '0330330', '0333330', '0333330', '.03330.', '..030..', '...0...'], 'red'),
    key: G.pix(['.000.....', '03330000.', '030333330', '03330030.', '.000..00.'], 'ink'),
    star: G.pix(['...0...', '..010..', '0001000', '0111110', '.01110.', '.01010.', '.0...0.'], 'ink'),
    starE: G.pix(['...0...', '..030..', '0003000', '0333330', '.03330.', '.03030.', '.0...0.'], 'ink'),
    note: G.pix(['..000', '..030', '..0.0', '000..', '000..'], 'ink'),
  };
  // 吹き出しの「！」（人の上に出す）
  G.BANG = G.pix(['.00000000.', '0333333330', '0333003330', '0333003330', '0333003330', '0333333330', '0333003330', '0333333330', '.00000000.', '...030....', '...00.....'], 'ink');
  return G;
};
