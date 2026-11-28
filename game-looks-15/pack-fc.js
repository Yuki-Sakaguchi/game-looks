// 第 15 集の「ファミコンふう（古い 8 ビット機）」で何案かが使い回す物。pix2d.js のあとに読み、const F = PACKFC(P) で使う。
// pix2d.js は変えない（3 人が同時に作るため）。ここの物も、色は P.surface の「素材と段 0〜3」で打ち、黒いりんかく・平らな色・2 コマの動きを守る。
//
// ■ F.pat(行の配列, { 文字: [素材, 段] }, { outline }) → canvas。'.' は すき間。手で打つドット絵（敵・物・アイコン）に使う
// ■ F.tile(f) → 16×16 の canvas。f(lx, ly) が [素材, 段] を返す。地面やかべのタイル
// ■ F.person(色) → { d, u, r, l } それぞれ足の 2 コマ。01 の村と同じ形の人（16×16、3 色）
// ■ F.step(t, ず) → 0 か 1。古い機械の人は いつも足ぶみ（1 秒に 4 コマ）
// ■ F.track(かぎの配列, t) → { x, y, dir, act, i }。かぎは [時刻, x, y, 向き, しぐさ]。時刻のあいだは まっすぐ動く
// ■ F.hearts(x, y, 体力, 最大)   F.cursor(x, y)   F.tiny('HP', x, y)（小さな英字）   F.pad(数, けた)   F.puff(コマ) → canvas（敵を たおしたときの はじけ）
// ■ F.blink(t, 速さ) → true / false。古い機械の「点滅」は 半透明にせず、描くコマと描かないコマを交互にする
window.PACKFC = P => {
  const F = {}, ctx = P.ctx;
  P.mat('heart', '#e83848');
  // 行の文字 → 素材と段。outline: true で外がわに黒いりんかくを足す
  F.pat = (rows, map, op = {}) => { const pad = op.outline ? 1 : 0, S = P.surface(rows[0].length + pad * 2, rows.length + pad * 2);
    rows.forEach((row, y) => [...row].forEach((ch, x) => { const e = map[ch]; if (e) S.set(x + pad, y + pad, e[0], e[1]); }));
    if (op.outline) S.outline(); return S.toCanvas(op.seed || 0); };
  F.tile = (f, w = 16, h = 16) => { const S = P.surface(w, h); S.each(f); return S.toCanvas(1); };

  // ---- 人（01 の村と同じ作り。かみは黒、服の色が光になる） ----
  const BODY = ['...kcccCCccck...', '..kscccccccsk...', '..kkcccccccckk..', '...kppppppppk...'];
  const DOWN = ['......kkkk......', '....kkhhhhkk....', '...khhhHHhhhk...', '..khhHHhhhhhhk..', '..khhhhhhhhhhk..', '..khsshhhhsshk..', '..kssssssssssk..', '..kssksssskssk..', '...kssssssssk...', '....kkSSSSkk....', ...BODY];
  const UP = ['......kkkk......', '....kkhhhhkk....', '...khhhHHhhhk...', '..khhHHhhhhhhk..', '..khhhhhhhhhhk..', '..khhhhhhhhhhk..', '..khhhhhhhhhhk..', '..khhhhhhhhhhk..', '...khhhhhhhhk...', '....kkSSSSkk....', ...BODY];
  const SIDE = ['......kkkkk.....', '....kkhhhhhk....', '...khhhHHhhhk...', '...khhhhhhHhhk..', '...khhhhhhhhhk..', '...khhhhhsssk...', '...khhhhssssk...', '...khhhssskssk..', '....khssssssk...', '.....kkSSSkk....', '....kccCCcck....', '....kcccccsk....', '....kkcccckk....', '....kppppppk....'];
  const LEGS = { d: [['....kpk..kpk....', '...kbbk..kbbk...'], ['...kpk....kpk...', '...kbk....kbbk..']], s: [['....kpk.kpk.....', '....kbbkkbbk....'], ['.....kppk.......', '.....kbbk.......']] };
  F.ROWS = { BODY, DOWN, UP, SIDE, LEGS };
  F.person = (cols, rows = {}) => { const f = (r, legs) => P.sprite([...r, ...legs], cols), D = rows.DOWN || DOWN, U = rows.UP || UP, R = rows.SIDE || SIDE;
    const d = [f(D, LEGS.d[0]), f(D, LEGS.d[1])], u = [f(U, LEGS.d[0]), f(U, LEGS.d[1])], r = [f(R, LEGS.s[0]), f(R, LEGS.s[1])]; return { d, u, r, l: r.map(P.flip) }; };
  F.step = (t, k = 0) => Math.floor(t * 4 + k) % 2;
  F.blink = (t, hz = 15) => Math.floor(t * hz) % 2 === 0;

  // ---- 時間のかぎで動かす（自動で遊ぶ画面のため） ----
  F.track = (keys, t) => { let i = 0; while (i < keys.length - 1 && keys[i + 1][0] <= t) i++; const a = keys[i], b = keys[i + 1] || a, k = b[0] > a[0] ? Math.max(0, Math.min(1, (t - a[0]) / (b[0] - a[0]))) : 0;
    const x = a[1] + (b[1] - a[1]) * k, y = a[2] + (b[2] - a[2]) * k, mv = (b[1] !== a[1] || b[2] !== a[2]) && k < 1;
    let dir = a[3]; if (mv && !dir) dir = Math.abs(b[1] - a[1]) > Math.abs(b[2] - a[2]) ? (b[1] > a[1] ? 'r' : 'l') : (b[2] > a[2] ? 'd' : 'u');
    return { x, y, dir: dir || 'd', act: a[4] || '', i, k, t0: a[0], moving: mv }; };

  // ---- ハート（8×8。まんたん・半分・から） ----
  const HR = ['.kk.kk..', 'khhkhhk.', 'khHhhhk.', 'khhhhhk.', '.khhhk..', '..khk...', '...k....', '........'];
  const HH = { k: ['outline', 0], h: ['heart', 2], H: ['white', 3] };
  F.HEART = [F.pat(HR.map(r => r.replace(/[hH]/g, 'e')), { k: ['outline', 0], e: ['heart', 1] }), F.pat(HR.map(r => r.slice(0, 4).replace(/e/g, 'h') + r.slice(4).replace(/[hH]/g, 'e')), { ...HH, e: ['heart', 1] }), F.pat(HR, HH)];
  F.hearts = (x, y, hp, max) => { for (let i = 0; i < max; i++) { const v = Math.max(0, Math.min(2, Math.round((hp - i) * 2))); ctx.drawImage(F.HEART[v], x + i * 9, y); } };
  // カーソル（白い三角。窓の中の文字と同じく ドットで打つ）
  F.cursor = (x, y, col = '#fcfcfc') => { ctx.fillStyle = col; for (let i = 0; i < 4; i++) ctx.fillRect(Math.round(x) + i, Math.round(y) + i, 1, 7 - i * 2); };
  // 小さな英字（5×7 のドット。端末の字では M などが くずれるので、窓の見出しの英字だけ 手で打つ）
  const TINY = { H: ['1...1', '1...1', '1...1', '11111', '1...1', '1...1', '1...1'], M: ['1...1', '11.11', '1.1.1', '1.1.1', '1...1', '1...1', '1...1'], P: ['1111.', '1...1', '1...1', '1111.', '1....', '1....', '1....'],
    L: ['1....', '1....', '1....', '1....', '1....', '1....', '11111'], V: ['1...1', '1...1', '1...1', '1...1', '.1.1.', '.1.1.', '..1..'], G: ['.111.', '1...1', '1....', '1.111', '1...1', '1...1', '.111.'], E: ['11111', '1....', '1....', '1111.', '1....', '1....', '11111'] };
  F.tiny = (s, x, y, col = '#fcfcfc') => { ctx.fillStyle = col; [...s].forEach((ch, i) => { const g = TINY[ch]; if (g) g.forEach((r, yy) => [...r].forEach((v, xx) => { if (v === '1') ctx.fillRect(Math.round(x) + i * 6 + xx, Math.round(y) + yy, 1, 1); })); }); };
  F.pad = (n, w, ch = '0') => String(Math.max(0, Math.round(n))).padStart(w, ch);
  // 敵を たおしたときの はじけ（2 コマ。白と黄の星）
  const PF = [['................', '.......w........', '...w...w...w....', '....w..y..w.....', '.....w.y.w......', '......yyy.......', '.wwyyyywyyyyww..', '......yyy.......', '.....w.y.w......', '....w..y..w.....', '...w...w...w....', '.......w........', '................'],
    ['.w.....w.....w..', '..w..........w..', '................', '....y.....y.....', '................', '................', 'w.y.........y.w.', '................', '................', '....y.....y.....', '................', '..w..........w..', '.w.....w.....w..']];
  const PM = { w: ['white', 3], y: ['yellow', 3] };
  F.PUFF = PF.map(r => F.pat(r, PM));
  F.puff = k => F.PUFF[Math.max(0, Math.min(1, k))];
  return F;
};
