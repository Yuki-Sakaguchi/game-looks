// 峠の宿場町を 歩いて 話す ゲームの 土台（動き・当たり判定・カメラ・会話の 窓）。だれが 何を 話すか（物語）は index.html に 書く。
// 窓と 文字の 決まりは games/06-tale-worlds/core.js と 同じ（持ち主が 直した: 灰色の グラデーションに 銀の 2 本線、しっぽ、
// 文字は ぼかしを 切った ドットの ゴシック体・太さ 400・右下に 1 ドットの 影。文字の 1 ドットは 窓の 2 ドットほど）。
//
//   const G = TOUGE_GAME(THREE, K, R, { scene, cam, renderer, onResize, S, crt, title });
//   G.box(x, z, w, d, ry, low)       見えない 箱の かべ（世界の 座標。ry は 箱の 向き。low: 低い 物で、話す ときの カメラが 上を 通れる）   G.circle(x, z, r)  見えない 円柱
//   G.bounds(x0, x1, z0, z1)         歩ける はんい
//   G.npc(人, { name, r, head, talk: () => [文…], done(), turn: false, prio: () => 0〜1, face })   話せる 人。talk は 話しかける たびに 呼ぶ（物語の 進みで 文を かえる）。prio は 近くに 何人か いる ときの えらびやすさ
//     face: 話して いない ときの 顔（名前か、名前を 返す 関数。なければ 人の userData.face の まま）。head: 顔の 高さ（会話の カメラ。足もとから。目の 高さ ＋ 0.12 ほど）
//   G.thing(x, y, z, { name, talk, done, off })   しらべる 物（見えない 点）。off: true の あいだは しらべられない
//   G.goal(文)  画面の 上の「もくてき」   G.card(題, [文…], done)  まん中の 窓（はじめ・おしまい）
//   G.tick(f)   毎コマ f(t, dt, 主人公の 状態)       G.start(x, z, ry)  はじめの 場所
//   G.input = (t, dt, 状態, 近くの人) => ({ ix, iz, run })   撮影用に 外から 動かす（動画を 撮る tools/play_video.mjs が 使う）
//   主人公の 顔（表情。名前は face.js の HERO_FACE.LIST）: 話す 文の 頭に〔笑う〕のように 書くと、その 文の あいだ その 顔（次に 書くまで 続く）。
//     話す 相手（町の人）も 同じ 顔に なる。ちがう 顔に するときは〔主人公の 顔／相手の 顔〕（〔／真剣〕なら 主人公は 前の まま）
//     相手の 人の userData に、face（顔）・talk（文が 出て いる あいだ 1。口ぱく）・aim（頭を 主人公へ むける 向き）・gaze（目線）を 毎コマ 書く。形を 作る 所（town-scene.js の S.pose）が 読む
//     G.mood(顔)  立って いる ときの 顔（物語の 進みで 変える）   G.react(顔, 秒)  しばらく その 顔に（できごとの あと）
//     走ると 真剣、14 秒 立った ままだと ねむい。話す ときは カメラが 主人公と 相手の 顔が 両方 見える 斜め横へ 回り、しらべる ときは 主人公の 顔を 斜め前から 見る
// 引数: ?at=x,z,向き（度） はじめの 場所   ?auto=1 自動で 歩いて 話す（撮影用。&wait=秒 で 歩きだしを 待つ、&run=1 で 走る）  ?yaw=度 カメラを まわしておく  ?act=秒,秒 その時刻に「はなす」
window.TOUGE_GAME = (THREE, K, R, o) => {
  const { scene, cam, renderer, S } = o, H = S.H, $ = id => document.getElementById(id), q = new URLSearchParams(location.search), AUTO = !!q.get('auto');
  const boxes = [], circles = [], npcs = [], ticks = []; let BND = null, goalText = '', cardO = null;
  const G = { npcs, S };
  G.box = (x, z, w, d, ry = 0, low = false) => { const b = { x, z, hx: w / 2, hz: d / 2, c: Math.cos(ry), s: Math.sin(ry), low }; boxes.push(b); return b; };   // low: 低い 物（水路・ベンチ）。話す ときの カメラは 上を 通れる
  G.circle = (x, z, r) => { const c = { x, z, r }; circles.push(c); return c; };
  G.bounds = (x0, x1, z0, z1) => { BND = [x0, x1, z0, z1]; };
  G.tick = f => ticks.push(f); G.goal = s => { goalText = s; goalT = 0; };
  G.card = (title, lines, done) => { cardO = { title, lines, done }; };
  // 箱の 中の 座標（箱の 向きを もどす）
  const local = (b, x, z) => { const dx = x - b.x, dz = z - b.z; return [dx * b.c - dz * b.s, dx * b.s + dz * b.c]; };
  function push(P, r) {
    for (const b of boxes) { let [lx, lz] = local(b, P.x, P.z); const ox = b.hx + r - Math.abs(lx), oz = b.hz + r - Math.abs(lz); if (ox <= 0 || oz <= 0) continue;
      if (ox < oz) lx += Math.sign(lx || 1) * ox; else lz += Math.sign(lz || 1) * oz; P.x = b.x + lx * b.c + lz * b.s; P.z = b.z - lx * b.s + lz * b.c; }
    for (const c of circles) { const dx = P.x - c.x, dz = P.z - c.z, d = Math.hypot(dx, dz), m = c.r + r; if (d < m && d > 1e-4) { P.x = c.x + dx / d * m; P.z = c.z + dz / d * m; } }
    for (const n of npcs) { if (n.thing || n.off) continue; const p = n.o.position, dx = P.x - p.x, dz = P.z - p.z, d = Math.hypot(dx, dz), m = n.r + r; if (d < m && d > 1e-4) { P.x = p.x + dx / d * m; P.z = p.z + dz / d * m; } }
    if (BND) { P.x = Math.max(BND[0], Math.min(BND[1], P.x)); P.z = Math.max(BND[2], Math.min(BND[3], P.z)); } }

  // ---- 話せる 人と 物 ----
  G.npc = (ob, d = {}) => { const n = { o: ob, name: d.name || '', r: d.r ?? .32, head: d.head ?? 1.45, talk: d.talk || (() => ['……']), done: d.done, turn: d.turn !== false, prio: d.prio, ry0: ob.rotation.y, talking: false, face: d.face ?? ob.userData.face }; npcs.push(n); return n; };
  G.thing = (x, y, z, d = {}) => { const ob = new THREE.Object3D(); ob.position.set(x, y, z); scene.add(ob); const n = G.npc(ob, { r: 0, head: d.head ?? .3, turn: false, ...d }); n.thing = true; n.off = !!d.off; return n; };

  // ---- 主人公 ----
  const st = { x: .1, y: 0, z: 0, ry: Math.PI, speed: 0, ph: 0, look: 1, talking: null, page: 0, pages: null, full: '', shown: 0, mood: 'ふつう', pageFace: 'ふつう', npcFace: 'ふつう', react: null, reactT: 0, still: 0 }; let goalT = 0;
  // ---- 主人公の 顔: 話す 文の 頭の〔表情〕・できごと（react）・走る・物語の 気分（mood）から えらぶ ----
  const TAG = /^〔(.+?)〕/;
  const setPage = k => { st.page = k; const s = st.pages[k], m = TAG.exec(s); st.full = m ? s.slice(m[0].length) : s; st.shown = 0; if (m) { const [a, b] = m[1].split('／'); if (a) st.pageFace = a; st.npcFace = b || a || st.npcFace; } };
  G.mood = f => { st.mood = f; }; G.react = (f, s = 2.5) => { st.react = f; st.reactT = s; };
  function faceNow(dt) {
    st.reactT -= dt; const still = st.speed < .15 && !st.talking && !cardO; st.still = still ? st.still + dt : 0;
    if (st.talking) return st.pageFace;
    if (st.reactT > 0) return st.react;
    if (st.speed > 4.5) return '真剣';                       // 走る ときは 前を 見すえる
    return st.still > 14 ? 'ねむい' : st.mood; }             // 長く 立って いると ねむそうに
  G.start = (x, z, ry) => { st.x = x; st.z = z; st.ry = ry; };
  const shadow = R.blob(.34); scene.add(shadow); const fx = K.fx(scene, 40); G.fx = fx;

  // ---- 入力（キーボード・タッチの スティック・ボタン・ドラッグで カメラ） ----
  const key = {}, joy = { x: 0, y: 0, on: false, run: false, lock: false }, view = { yaw: (+q.get('yaw') || 0) * Math.PI / 180, drag: 0 };
  addEventListener('keydown', e => { if (e.repeat) { if (['Space', 'ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight'].includes(e.code)) e.preventDefault(); return; } key[e.code] = true;
    if (['Space', 'ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight'].includes(e.code)) e.preventDefault(); if (['KeyE', 'Enter', 'KeyZ', 'Space'].includes(e.code)) act(); });
  addEventListener('keyup', e => { key[e.code] = false; });
  { const cv = renderer.domElement, pts = new Map();
    cv.addEventListener('pointerdown', e => { cv.setPointerCapture(e.pointerId); const left = e.pointerType === 'touch' && e.clientX < innerWidth * .45; pts.set(e.pointerId, { x0: e.clientX, y0: e.clientY, x: e.clientX, y: e.clientY, left, moved: 0 });
      if (left) { joy.on = true; joy.x = joy.y = 0; $('stick').style.display = 'block'; $('stick').style.left = e.clientX - 50 + 'px'; $('stick').style.top = e.clientY - 50 + 'px'; } });
    cv.addEventListener('pointermove', e => { const p = pts.get(e.pointerId); if (!p) return; const dx = e.clientX - p.x; p.x = e.clientX; p.y = e.clientY; p.moved += Math.abs(dx);
      if (p.left) { const ax = (p.x - p.x0) / 50, ay = (p.y - p.y0) / 50, m = Math.hypot(ax, ay), k = m > 1 ? 1 / m : 1; joy.x = ax * k; joy.y = ay * k; joy.run = m > .85; $('knob').style.transform = `translate(${joy.x * 32}px,${joy.y * 32}px)`; }
      else { view.yaw = Math.max(-.75, Math.min(.75, view.yaw - dx * .006)); view.drag = 1.5; } });
    const up = e => { const p = pts.get(e.pointerId); pts.delete(e.pointerId); if (p && p.left) { joy.on = false; joy.x = joy.y = 0; $('stick').style.display = 'none'; $('knob').style.transform = ''; }
      else if (p && p.moved < 6 && (st.talking || cardO)) act(); };   // 窓が 出ている ときは、画面を たたいても 次へ
    cv.addEventListener('pointerup', up); cv.addEventListener('pointercancel', up); }
  const tap = (id, f) => { const b = $(id); if (b) b.addEventListener('pointerdown', e => { e.preventDefault(); e.stopPropagation(); f(); }); };
  tap('bTalk', () => act()); tap('bRun', () => { joy.lock = !joy.lock; $('bRun').classList.toggle('on', joy.lock); });

  // ---- 話す：近くて 前に いる 人を えらぶ。話している あいだは、ボタンで 次の ページへ ----
  let near = null;
  function act() {
    if ($('help') && $('help').style.display === 'block') return;
    if (cardO) { const d = cardO.done; cardO = null; if (d) d(); return; }
    if (st.talking) { if (st.shown < st.full.length) { st.shown = st.full.length; return; }
      if (st.page < st.pages.length - 1) { setPage(st.page + 1); return; }
      const n = st.talking; st.talking = null; n.talking = false; if (st.pageFace !== 'ふつう') G.react(st.pageFace, 2.2); if (n.done) n.done(); return; }   // 話し 終わっても 少し その 顔の まま
    if (near) { const pages = near.talk(); if (!pages || !pages.length) return; st.talking = near; near.talking = true; st.pages = pages; st.pageFace = 'ふつう'; st.npcFace = faceOf(near) || 'ふつう'; setPage(0); talkSide(near); } }
  G.act = act; G.near = () => near;

  // ---- 窓と 文字（粗い 絵の 大きさの canvas に 描き、ドットの まま 引きのばす） ----
  const hud = $('hud'), hx = hud.getContext('2d');
  function wrap(text, w, font) { hx.font = font; const out = []; for (const para of text.split('\n')) { let line = ''; for (const ch of para) { if (hx.measureText(line + ch).width > w && line && !'、。，．！？!?」』）)…ーっゃゅょぁぃぅぇぉ'.includes(ch)) { out.push(line); line = ch; } else line += ch; } out.push(line); } return out; }
  function win(x, y, w, h, tail) { const g = hx.createLinearGradient(0, y, 0, y + h); g.addColorStop(0, '#9aa0ac'); g.addColorStop(.5, '#6c717e'); g.addColorStop(1, '#4a4e5a');
    hx.beginPath(); hx.moveTo(x + 3, y); hx.lineTo(x + w - 3, y); hx.lineTo(x + w, y + 3); hx.lineTo(x + w, y + h - 3); hx.lineTo(x + w - 3, y + h);
    if (tail) { hx.lineTo(tail[0] + 5, y + h); hx.lineTo(tail[0], tail[1]); hx.lineTo(tail[0] - 3, y + h); } hx.lineTo(x + 3, y + h); hx.lineTo(x, y + h - 3); hx.lineTo(x, y + 3); hx.closePath();
    hx.fillStyle = g; hx.fill(); hx.lineWidth = 3; hx.strokeStyle = '#1c1e26'; hx.stroke(); hx.lineWidth = 1; hx.strokeStyle = '#e6e8ee'; hx.stroke();
    hx.fillStyle = 'rgba(255,255,255,.16)'; hx.fillRect(x + 3, y + 2, w - 6, 1); }
  let HS = 1, FS = 10; const glyphs = new Map(), FONT = '"Hiragino Sans","Hiragino Kaku Gothic ProN","Yu Gothic","YuGothic","Meiryo","Noto Sans JP","Noto Sans CJK JP","Source Han Sans JP","IPAGothic","IPAPGothic","TakaoGothic",sans-serif';
  const TK = () => Math.max(1, Math.round(HS / 1.5)), FE = () => (Math.round(FS * HS / TK()) + 1) * TK() / HS;
  function glyph(s, c) { const k0 = s + '|' + c + '|' + FS + '|' + HS; let g = glyphs.get(k0); if (g) return g; if (glyphs.size > 400) glyphs.clear();
    const k = TK(), px = Math.round(FS * HS / k) + 1, sh = 1, m = document.createElement('canvas').getContext('2d', { willReadFrequently: true }); m.font = `400 ${px}px ${FONT}`; const w = Math.ceil(m.measureText(s).width) + sh + 2, h = Math.ceil(px * 1.35) + sh + 2;
    m.canvas.width = w; m.canvas.height = h; m.font = `400 ${px}px ${FONT}`; m.textBaseline = 'top'; m.fillStyle = '#fff'; m.fillText(s, 1, 1);
    const im = m.getImageData(0, 0, w, h), d = im.data, out = new ImageData(w, h), od = out.data, hex = v => [parseInt(v.slice(1, 3), 16), parseInt(v.slice(3, 5), 16), parseInt(v.slice(5, 7), 16)], C = hex(c), D = hex('#14161e');
    for (let y = h - 1; y >= 0; y--) for (let x = w - 1; x >= 0; x--) { const i = (y * w + x) * 4; if (d[i + 3] >= 140) { od[i] = C[0]; od[i + 1] = C[1]; od[i + 2] = C[2]; od[i + 3] = 255; } else if (x >= sh && y >= sh && d[((y - sh) * w + x - sh) * 4 + 3] >= 140) { od[i] = D[0]; od[i + 1] = D[1]; od[i + 2] = D[2]; od[i + 3] = 255; } }
    m.putImageData(out, 0, 0); g = m.canvas; glyphs.set(k0, g); return g; }
  function text(s, x, y, c = '#f4f4f8') { if (!s) return; const g = glyph(s, c), k = TK(), X = Math.round(x * HS / k) * k, Y = Math.round(y * HS / k) * k; hx.drawImage(g, (X - k) / HS, (Y - k) / HS, g.width * k / HS, g.height * k / HS); }
  const tw = s => { hx.font = `400 ${FE()}px ${FONT}`; return hx.measureText(s).width; };
  // 窓の 細かさは、景色の ブラウン管（横 576 ドット）とは べつに、横 320 ドット（たて長は 200）の 粗い絵を もとに する（06 と 同じ 文字の 大きさ）
  function uiSize() { const pr = renderer.getPixelRatio(), bw = Math.round(innerWidth * pr), bh = Math.round(innerHeight * pr), t = innerWidth < innerHeight ? 320 * .62 : 320, sc = Math.max(1, Math.round(bw / t)); return { w: Math.ceil(bw / sc), h: Math.ceil(bh / sc), scale: sc }; }
  const v = new THREE.Vector3();
  function drawHud(t) { const L = uiSize(), W = L.w, Hh = L.h; HS = L.scale % 2 === 0 && L.scale >= 4 ? L.scale / 2 : L.scale;
    if (hud.width !== W * HS || hud.height !== Hh * HS) { hud.width = W * HS; hud.height = Hh * HS; } hx.setTransform(HS, 0, 0, HS, 0, 0); hx.imageSmoothingEnabled = false; hx.clearRect(0, 0, W, Hh);
    FS = W < 260 ? 9 : 10; const fs = FE(), font = `400 ${fs}px ${FONT}`; hx.font = font; hx.textBaseline = 'top';
    text(o.title || '', 6, 5, '#ffe6a8');
    if (goalText) { goalT += 1 / 60; text('もくてき', 6, 7 + fs, '#c8ccd8'); text(goalText, 6 + tw('もくてき') + 6, 7 + fs, goalT < 4 ? '#ffe6a8' : '#f4f4f8'); }   // 目的は 題の 下に 1 行（かわって 4 秒は 黄色）
    if (cardO) { const ww = Math.min(W - 16, fs * 20), all = cardO.lines.flatMap(l => wrap(l, ww - 18, font)), h = 18 + fs + 6 + all.length * (fs + 3) + fs, bx = (W - ww) / 2, by = Math.max(18, (Hh - h) / 2 - Hh * .06);
      win(bx, by, ww, h); text(cardO.title, bx + (ww - tw(cardO.title)) / 2, by + 8, '#ffe6a8'); all.forEach((l, i) => text(l, bx + 9, by + 14 + fs + i * (fs + 3)));
      if (Math.sin(t * 6) > -.3) text('▼', bx + ww - fs - 6, by + h - fs - 4, '#ffe6a8'); return; }
    if (st.talking) { const n = st.talking; v.set(n.o.position.x, n.o.position.y + n.head + .15, n.o.position.z).project(cam); const sx = (v.x * .5 + .5) * W, sy = (-v.y * .5 + .5) * Hh;
      const ww = Math.min(W - 16, fs * 22), lines = wrap(st.full.slice(0, Math.floor(st.shown)), ww - 14, font), all = wrap(st.full, ww - 14, font), nh = n.name ? fs + 4 : 0, h = 10 + nh + all.length * (fs + 3);
      const top = 12 + fs * 2;   // 題と もくてきの 下
      let bx = Math.max(6, Math.min(W - ww - 6, sx - ww / 2)), by = Math.max(top, Math.min(Hh * .55, sy - h - 14)); const tl = v.z < 1 && !n.thing && sy > by + h + 4 ? [Math.max(bx + 10, Math.min(bx + ww - 12, sx)), Math.min(sy - 2, by + h + 18)] : null;
      if (n.thing) { bx = (W - ww) / 2; by = Hh - h - 12; }   // しらべた 物は 画面の 下に
      win(bx, by, ww, h, tl); if (n.name) text(n.name, bx + 7, by + 5, '#ffe6a8'); lines.forEach((l, i) => text(l, bx + 7, by + 6 + nh + i * (fs + 3)));
      if (st.shown >= st.full.length && Math.sin(t * 8) > 0) { hx.fillStyle = '#ffe6a8'; hx.fillRect(bx + ww - 10, by + h - 7, 4, 3); hx.fillRect(bx + ww - 9, by + h - 4, 2, 1); } }
    else if (near) { v.set(near.o.position.x, near.o.position.y + near.head + .32, near.o.position.z).project(cam); const sx = (v.x * .5 + .5) * W, sy = (-v.y * .5 + .5) * Hh;
      if (v.z < 1) { const lb = near.thing ? 'しらべる' : 'はなす', w = tw(lb) + 12, bob = Math.sin(t * 4) * 1.5; win(sx - w / 2, sy - fs - 8 + bob, w, fs + 6); text(lb, sx - w / 2 + 6, sy - fs - 5 + bob); } } }

  // ---- 町の 人の 顔と 目線: 話す あいだは 文の 顔・口ぱく（文が 出て いる あいだ）・頭と 目を 主人公へ（向きを 変えない 人は 頭で 大きく） ----
  const faceOf = n => typeof n.face === 'function' ? n.face() : n.face;
  function personTick(n, dt) { const u = n.o.userData, p = n.o.position, f = n.talking ? st.npcFace : faceOf(n); if (f) u.face = f;
    u.talk = n.talking && st.shown < st.full.length ? 1 : 0; let aim = 0; u.gaze = undefined;
    if (n.talking) { const a = Math.atan2(st.x - p.x, st.z - p.z) - n.o.rotation.y, d = Math.atan2(Math.sin(a), Math.cos(a)); aim = Math.max(-1.2, Math.min(1.2, d)) * (n.turn ? .55 : .85); u.gaze = [Math.max(-.9, Math.min(.9, d * 1.6)), .05]; }
    u.aim = (u.aim || 0) + (aim - (u.aim || 0)) * Math.min(1, dt * 5); }
  // ---- 町の 人：話して いる あいだは 主人公の ほうを 向く。終われば もとの 向きへ ----
  function npcTick(t, dt) { near = null; let best = 1e9;
    for (const n of npcs) { const ob = n.o;
      if (n.turn) { const a = n.talking ? Math.atan2(st.x - ob.position.x, st.z - ob.position.z) + tk.side * tk.chN : n.ry0;   // 話す ときは 主人公より 少し カメラの がわを 向く
        ob.rotation.y += Math.atan2(Math.sin(a - ob.rotation.y), Math.cos(a - ob.rotation.y)) * Math.min(1, dt * 6); }
      if (!n.thing) personTick(n, dt);
      if (n.off) continue;
      const dx = ob.position.x - st.x, dz = ob.position.z - st.z, d = Math.hypot(dx, dz), ahead = (dx * Math.sin(st.ry) + dz * Math.cos(st.ry)) / (d || 1), sc = d - ahead * .6 - (n.prio ? n.prio() : 0);   // prio: 物語で 今 話す べき 人を 少し えらびやすく
      if (d < (n.thing ? 1.3 : 1.7) + n.r && ahead > -.2 && sc < best) { best = sc; near = n; } } }

  // ---- カメラ：生成した 絵と 同じ 位置関係（主人公の うしろ 4.69 m・高さ 2.21 m、10 m 先の 高さ 1.1 m を 見る）で、通りの 奥を 向いた まま 追う ----
  const camP = new THREE.Vector3(), look = new THREE.Vector3(), cpos = new THREE.Vector3(), clook = new THREE.Vector3(); let camInit = false, runK = 0;
  // 話す ときの カメラ: 主人公と 相手を むすぶ 線の 横（斜め）から 2 人の 顔を 見る。2 人とも カメラの がわへ 少し 向く（CHEAT）。しらべる ときは 主人公の 顔を 斜め前から
  //   k: 0 うしろ → 1 横。主人公の まわりを 回って うつる（角度・きょり・高さを まぜる）
  //   置き場は 会話の はじめに 1 回 えらぶ: 左右の がわ × 回す 角度（phi。+ ほど 相手の うしろへ 回り、主人公の 顔が 正面に 近く なる）× 寄る かどうか を 点に して（camCost）、いちばん 良い 所
  //   向きを 変えない 人（すわった げんじい）の 前に まっすぐ 立つと、横からは 2 人とも 横顔に なる。そこで 主人公が 斜め前（相手の 正面から ±35°）へ 1〜2 歩 動く（tk.mark）
  //   2 人の 顔は 画面の よこ 3 割と 7 割（たて長は 25 % と 75 %）、高さは まん中より 少し 下（上の 話す 窓に かくれない）
  const vc = new THREE.PerspectiveCamera(50, 1, .05, 60), vp = new THREE.Vector3();   // 置き場を ためす カメラ
  const CHEAT = .38, tk = { k: 0, side: 1, phi: 0, zm: 1, chH: CHEAT, chN: CHEAT, n: null, mark: null }, tp = new THREE.Vector3(), tl = new THREE.Vector3(), lk = new THREE.Vector3();
  const HERO_FACE_Y = 1.5;   // 主人公の 顔の 高さ（足もとから）
  function talkAxis(n) { const p = n.o.position, ax = p.x - st.x, az = p.z - st.z, d = Math.hypot(ax, az) || 1; return { d, ux: ax / d, uz: az / d }; }
  function talkCam(n, side = tk.side, phi = tk.phi, zm = tk.zm) { const tall = innerWidth < innerHeight, Tv = Math.tan(cam.fov * Math.PI / 360), Th = Tv * cam.aspect, hy = st.y + HERO_FACE_Y;
    if (n.thing) { const f = st.ry + side * phi, D = tall ? 2.4 : 1.9; tp.set(st.x + Math.sin(f) * D, st.y + 1.5, st.z + Math.cos(f) * D); tl.set(st.x, st.y + (tall ? 1.0 : 1.12), st.z); return; }
    const { d, ux, uz } = talkAxis(n), p = n.o.position, c = Math.cos(phi), s = Math.sin(phi), dx = -uz * side * c + ux * s, dz = ux * side * c + uz * s;
    const fn = p.y + n.head - .12, fy = (hy + fn) / 2;
    const D = Math.max(1.1, zm * Math.max(tall ? 1.9 : 1.55, Math.abs(hy - fn) / (.6 * Tv), Math.min(3.4, d * c / 2 / ((tall ? .5 : .4) * Th))));   // 2 人の 顔が 決めた よこの 位置に くる きょり（背の 高さが ちがう ときは、たても 入る きょり）
    const mx = (st.x + p.x) / 2, mz = (st.z + p.z) / 2;
    tp.set(mx + dx * D, fy + .08, mz + dz * D); tl.set(mx, fy + (tall ? .12 : .2) * Tv * D, mz); }
  // 置き場の 点（小さい ほど 良い）: 家・物の 中、ほかの 人や 柱・提灯が 前を ふさぐ、すわった 人の 顔が 見えない、大きく 回る
  function camCost(n) { const P = tp; let sc = 0;
    if (G.camX) { const [a, b] = G.camX(P.z); if (P.x < a - .6 || P.x > b + .6) sc += 50; }
    for (const b of boxes) if (!b.low) { const [lx, lz] = local(b, P.x, P.z); if (Math.abs(lx) < b.hx + .3 && Math.abs(lz) < b.hz + .3) sc += 8; }
    const heads = [[st.x, st.z]]; if (!n.thing) heads.push([n.o.position.x, n.o.position.z]);
    const occ = npcs.filter(m => m !== n && !m.thing && !m.off).map(m => [m.o.position.x, m.o.position.z, m.r]).concat(circles.map(c => [c.x, c.z, c.r]));
    for (const [ox, oz, r] of occ) { if (Math.hypot(ox - P.x, oz - P.z) < r + .5) sc += 12;
      for (const [x, z] of heads) { const ex = x - P.x, ez = z - P.z, L = ex * ex + ez * ez, t = ((ox - P.x) * ex + (oz - P.z) * ez) / L; if (t > 0 && t < .9 && Math.hypot(P.x + ex * t - ox, P.z + ez * t - oz) < r + .14) sc += 6; } }
    for (const [x, z] of heads) if (Math.hypot(x - P.x, z - P.z) < 1.1) sc += 4;
    // 手前に 大きく うつる 人・物（話す 2 人より ずっと カメラに 近く、画面に 入る）: 2 人の 顔を ふさがなくても、画面の はしを 大きく ふさぐ（すわった げんじいの 頭、はねる たけの 手）
    //   その 置き場の カメラで 腰と 頭の 高さの 点を 画面へ 写して 決める（はばの ぶん 画面の 外へ 少し ひろげる）。近い ほど 点を 多く
    { vc.fov = cam.fov; vc.aspect = cam.aspect; vc.updateProjectionMatrix(); vc.position.copy(P); vc.lookAt(tl); vc.updateMatrixWorld();
      const Th = Math.tan(cam.fov * Math.PI / 360) * cam.aspect, dm = Math.min(...heads.map(([x, z]) => Math.hypot(x - P.x, z - P.z)));
      const near = npcs.filter(m => m !== n && !m.thing && !m.off).map(m => [m.o.position.x, m.o.position.z, m.r, m.o.position.y, m.head]).concat(circles.map(c => [c.x, c.z, c.r, 0, 1.3]));
      for (const [ox, oz, r, oy, h] of near) { const d = Math.hypot(ox - P.x, oz - P.z); if (d > .8 * dm || d < 1e-3) continue;
        for (const hh of [h * .55, h]) { const p = vp.set(ox, oy + hh, oz).project(vc); if (p.z < 1 && Math.abs(p.x) < 1 + (r + .1) / (d * Th) && Math.abs(p.y) < 1.1) { sc += 3 + 8 * (1 - d / dm); break; } } } }
    // のき下の 提灯（たて長で カメラが のき下に 入ると、2 人の 顔の 前に さがる）: 顔への 線を ふさぐ、または カメラの すぐ 前で 画面に 入る
    if (S.lanterns) { const f3 = [[st.x, st.y + HERO_FACE_Y, st.z]]; if (!n.thing) { const p = n.o.position; f3.push([p.x, p.y + n.head - .12, p.z]); }
      const v = lk.copy(tl).sub(P).normalize(), Tv = Math.tan(cam.fov * Math.PI / 360), Th = Tv * cam.aspect, rx = -v.z, rz = v.x, rl = Math.hypot(rx, rz) || 1;
      for (const L of S.lanterns) { const wx = L.x - P.x, wy = L.y - P.y, wz = L.z - P.z; if (wx * wx + wy * wy + wz * wz > 25) continue;
        for (const [x, y, z] of f3) { const ex = x - P.x, ey = y - P.y, ez = z - P.z, l2 = ex * ex + ey * ey + ez * ez, t = (wx * ex + wy * ey + wz * ez) / l2;
          if (t > 0 && t < 1 && Math.hypot(wx - ex * t, wy - ey * t, wz - ez * t) < .34) sc += 8; }
        const dp = wx * v.x + wy * v.y + wz * v.z, sx = Math.abs(wx * rx + wz * rz) / rl, sy = Math.abs(wy - v.y * dp);
        if (dp > 0 && dp < 1.6 && sx < Th * dp + .2 && sy < Tv * dp + .25) sc += 5 * (1.6 - dp); } }
    if (!n.thing && !n.turn) { const w = Math.atan2(P.x - n.o.position.x, P.z - n.o.position.z) - n.ry0; sc += 3 * Math.max(0, .5 - Math.cos(w)); }
    const a0 = Math.atan2(cpos.x - st.x, cpos.z - st.z), a1 = Math.atan2(P.x - st.x, P.z - st.z); sc += .4 * Math.abs(Math.atan2(Math.sin(a1 - a0), Math.cos(a1 - a0)));
    return sc; }
  function talkSide(n) {   // 会話の はじめに、主人公の 立ち位置と カメラの 置き場を えらぶ
    const tall = innerWidth < innerHeight, phis = n.thing ? [.7, .95, 1.2] : tall ? [-.3, .2, .45, .7, .95] : [-.5, -.25, 0, .25, .5], pref = n.thing ? .95 : tall ? .6 : .2;
    const x0 = st.x, z0 = st.z, spots = [[x0, z0]];
    if (!n.thing && !n.turn) { const p = n.o.position, d0 = Math.max(.95, Math.min(1.3, Math.hypot(x0 - p.x, z0 - p.z)));
      for (const sg of [1, -1]) { const a = n.ry0 + sg * .62, S2 = { x: p.x + Math.sin(a) * d0, z: p.z + Math.cos(a) * d0 }, sx = S2.x, sz = S2.z; push(S2, .28); if (Math.hypot(S2.x - sx, S2.z - sz) < .05) spots.push([sx, sz]); }
      if (spots.length > 1) spots.shift(); }   // 斜め前に 立てる ときは、まっすぐ 前（今の 所）は 使わない
    let best = 1e9; tk.mark = null;
    for (const [hx, hz] of spots) { st.x = hx; st.z = hz; const walk = Math.hypot(hx - x0, hz - z0);
      for (const side of [1, -1]) for (const phi of phis) for (const zm of n.thing ? [1] : [1, .72]) { talkCam(n, side, phi, zm); const sc = camCost(n) + 1.5 * Math.abs(phi - pref) + walk + (1 - zm) * 2.5;   // zm: せまい 所では 少し 寄る
        if (sc < best) { best = sc; tk.side = side; tk.phi = phi; tk.zm = zm; tk.mark = walk > .05 ? { x: hx, z: hz } : null; } } }
    st.x = x0; st.z = z0; tk.chH = CHEAT + Math.max(0, -tk.phi) * .7; tk.chN = CHEAT + Math.min(.4, Math.max(0, tk.phi) * .8); }   // カメラが 主人公の うしろへ 回る ほど 主人公を、相手の うしろへ 回る ほど 相手を、カメラへ 向ける
  function camera(dt) { const tall = innerWidth < innerHeight, yaw = view.yaw, c = Math.cos(yaw), s = Math.sin(yaw), back = (tall ? 3.3 : 4.69) * (1 + .12 * runK), up = tall ? 1.95 : 2.21;
    const ox = -.1, oz = back, lx = .13, lz = -5.31, ly = tall ? .5 : 1.106;   // 主人公（x .1）から 見た カメラと 見る点（たて長は 空を へらして 主人公を 上へ）
    const tx = st.x - .1, tz = st.z;
    camP.set(tx + ox * c + oz * s, st.y * .6 + up, tz - ox * s + oz * c); look.set(tx + lx * c + lz * s, st.y * .6 + ly, tz - lx * s + lz * c);
    if (G.camX) { const [a, b] = G.camX(camP.z); if (a < b) { const nx = Math.max(a, Math.min(b, camP.x)); look.x += nx - camP.x; camP.x = nx; } }
    if (!camInit) { cpos.copy(camP); clook.copy(look); camInit = true; } cpos.lerp(camP, Math.min(1, dt * 5)); clook.lerp(look, Math.min(1, dt * 5));
    cam.position.copy(cpos); cam.lookAt(clook);
    if (st.talking) tk.n = st.talking; tk.k = Math.max(0, Math.min(1, tk.k + (st.talking ? dt / .9 : -dt / .8)));
    if (tk.k > 0 && tk.n) { talkCam(tk.n); const e = tk.k * tk.k * (3 - 2 * tk.k), px = st.x, pz = st.z;
      const a0 = Math.atan2(cpos.x - px, cpos.z - pz), a1 = Math.atan2(tp.x - px, tp.z - pz), r0 = Math.hypot(cpos.x - px, cpos.z - pz), r1 = Math.hypot(tp.x - px, tp.z - pz), da = Math.atan2(Math.sin(a1 - a0), Math.cos(a1 - a0));
      cam.position.set(px + Math.sin(a0 + da * e) * (r0 + (r1 - r0) * e), cpos.y + (tp.y - cpos.y) * e, pz + Math.cos(a0 + da * e) * (r0 + (r1 - r0) * e)); cam.lookAt(lk.copy(clook).lerp(tl, e)); }
    if (SIDE) { cam.position.set(st.x - 2.6, st.y + .7, st.z + .3); cam.lookAt(st.x, st.y + .5, st.z + .15); } }   // ?cam=side … 左横（水路の 上）から 追う。足が すべって いないかを 見る 確かめ用
  const SIDE = q.get('cam') === 'side';

  // ---- 速さ → 足の 運び ----
  // 地面に ついた 足が すべらない ように、位相の 速さ（rad/秒）× 1 rad で 足が うしろへ 動く 長さ ＝ 進む 速さ に する。
  // WALK_K は 歩きの 形の 大きさ（move）ごとの「1 rad で 足が うしろへ 動く 長さ（m）」。node tools/motion.mjs gait games/07-touge-juku/hero-lab.html --move … で はかった
  //   （歩きの キー hero.js の WALK_LEG を 変えたら はかり直す）。全力の 歩き（move .5）は .159 m なので、足の 回りを 前と ほぼ 同じ 11.95 rad/秒に して 1.9 m/s
  // ゆっくり 歩く ときは、足の 回りを 速さの 平方根で ゆっくりに し、足りない ぶんは 歩はば（move）を 小さく する。走りは 06 で 決めた 回り（7 ＋ 速さ）の まま（少し すべる。持ち主は OK）
  const WALK_V = 1.9, RUN_V = 7.4, WALK_K = [[.25, .040], [.3, .056], [.375, .096], [.45, .134], [.5, .159]], WALK_R = WALK_V / WALK_K[WALK_K.length - 1][1];
  function gait(v) {
    if (v < .15) return { move: 0, rate: 0 };
    if (v > WALK_V) { const u = Math.min(1, (v - WALK_V) / (RUN_V - WALK_V)); return { move: .5 + .5 * u, rate: WALK_R + (7 + RUN_V - WALK_R) * u }; }   // 歩きと 走りの あいだ（足の 回りは 歩きの 11.95 から 走りの 14.4 rad/秒へ）
    const rate = WALK_R * Math.sqrt(v / WALK_V), k = v / rate; let move = .25;
    for (let i = 1; i < WALK_K.length; i++) { const [m0, k0] = WALK_K[i - 1], [m1, k1] = WALK_K[i]; if (k >= k0) move = k >= k1 ? m1 : m0 + (m1 - m0) * (k - k0) / (k1 - k0); }
    return { move, rate: k < WALK_K[0][1] ? v / WALK_K[0][1] : rate };   // とても おそい ときは 形を それ以上 小さく せず、足の 回りを おとす
  }
  G.gait = gait;

  // ---- 自動で 歩く（撮影・確かめ用）: 道すじの 点を めぐり、近くの 人に 話しかける ----
  let tour = null, tourI = 0, lastAct = 0; G.tour = pts => { tour = pts; };

  // ---- 毎コマ ----
  G.run = () => {
    if (q.get('at')) { const a = q.get('at').split(',').map(Number); st.x = a[0]; st.z = a[1]; st.ry = (a[2] ?? 180) * Math.PI / 180; }
    st.y = S.groundH(st.x, st.z); let dust = 0; const acts = (q.get('act') || '').split(',').filter(Boolean).map(Number);   // ?act=秒,秒 … その時刻に「はなす」を 押す（確かめる用）
    K.loop((dt, t) => {
      let ix = 0, iz = 0, running = false; const help = $('help') && $('help').style.display === 'block';
      if (!st.talking && !cardO && !help) { ix = (key.KeyD || key.ArrowRight ? 1 : 0) - (key.KeyA || key.ArrowLeft ? 1 : 0); iz = (key.KeyW || key.ArrowUp ? 1 : 0) - (key.KeyS || key.ArrowDown ? 1 : 0); running = !!(key.ShiftLeft || key.ShiftRight || joy.lock);
        if (joy.on) { ix = joy.x; iz = -joy.y; running = running || joy.run; }
        if (G.input) { const v = G.input(t, dt, st, near); if (v) { ix = v.ix || 0; iz = v.iz || 0; running = !!v.run; } }   // 撮影用: 外から 入力を わたす（{ ix 右, iz 前, run }）
        if (AUTO && tour && t > (+q.get('wait') || 0)) { let [wx, wz] = tour[tourI % tour.length]; if (Math.hypot(wx - st.x, wz - st.z) < .5) { tourI++; [wx, wz] = tour[tourI % tour.length]; }
          const dx = wx - st.x, dz = wz - st.z, l = Math.hypot(dx, dz) || 1; ix = (dx * Math.cos(view.yaw) - dz * Math.sin(view.yaw)) / l; iz = -(dx * Math.sin(view.yaw) + dz * Math.cos(view.yaw)) / l; running = !!q.get('run'); } }
      if (key.KeyQ) view.yaw = Math.min(.75, view.yaw + dt * 1.5); if (key.KeyC) view.yaw = Math.max(-.75, view.yaw - dt * 1.5);
      // 入力 → 世界の 向き（カメラの 前は −z を yaw だけ まわした 向き）。歩く 1.9 m/s、走る 7.4 m/s
      //   走りは 06 で 持ち主が 決めた 速さ。歩きは 06 では 3.0 m/s だったが、07 で 足が すべらない 速さ（下の WALK_K）に 下げた（持ち主が えらんだ）
      let toMark = false; if (st.talking && tk.mark) { const ex = tk.mark.x - st.x, ez = tk.mark.z - st.z, l = Math.hypot(ex, ez), mm = Math.min(.6, l * 4) / (l || 1);   // 話す はじめに 斜め前の 立ち位置へ 1〜2 歩
        if (l > .06) { toMark = true; ix = (ex * Math.cos(view.yaw) - ez * Math.sin(view.yaw)) * mm; iz = -(ex * Math.sin(view.yaw) + ez * Math.cos(view.yaw)) * mm; } else tk.mark = null; }
      const m = Math.min(1, Math.hypot(ix, iz)), fX = -Math.sin(view.yaw), fZ = -Math.cos(view.yaw), rX = Math.cos(view.yaw), rZ = -Math.sin(view.yaw);
      const dirX = fX * iz + rX * ix, dirZ = fZ * iz + rZ * ix, want = m * (running ? RUN_V : WALK_V);
      st.speed += (want - st.speed) * Math.min(1, dt * 10);
      if (st.talking && !st.talking.thing && !toMark) { const p = st.talking.o.position, a = Math.atan2(p.x - st.x, p.z - st.z) - tk.side * tk.chH; st.ry += Math.atan2(Math.sin(a - st.ry), Math.cos(a - st.ry)) * Math.min(1, dt * 8); }   // 話す あいだは 相手の ほうを 向く（少し カメラの がわへ。頭と 目で 相手を 見る）
      if (m > .05) { const a = Math.atan2(dirX, dirZ); st.ry += Math.atan2(Math.sin(a - st.ry), Math.cos(a - st.ry)) * Math.min(1, dt * 12); }
      const P = { x: st.x + (m > .05 ? Math.sin(st.ry) * st.speed * dt : 0), z: st.z + (m > .05 ? Math.cos(st.ry) * st.speed * dt : 0) };
      push(P, .28); st.x = P.x; st.z = P.z; const g = S.groundH(st.x, st.z); st.y += (g - st.y) * Math.min(1, dt * 18);
      if (m <= .05) st.speed *= Math.max(0, 1 - dt * 12);
      // 動き: move 0 立ち・0.5 歩く・1 走る。足の 運び（位相の 速さ）と 形の 大きさ（move）を、速さから 決める（gait() は 上）
      const G2 = gait(st.speed); st.ph += dt * G2.rate;
      st.look += ((st.talking ? 0 : 1) - st.look) * Math.min(1, dt * 2.5);   // 話す あいだは 見まわさず、相手を 見る
      let aim = 0, gaze; if (st.talking && !st.talking.thing) { const p = st.talking.o.position, dl = Math.atan2(p.x - st.x, p.z - st.z) - st.ry, dd = Math.atan2(Math.sin(dl), Math.cos(dl)); aim = dd * .55; gaze = [Math.max(-.9, Math.min(.9, dd * 1.6)), .1]; }   // 頭と 目で 相手を 見る
      H.obj.position.set(st.x, st.y, st.z); H.obj.rotation.y = st.ry; H.pose(t, { move: G2.move, phase: st.ph, look: st.look, aim, gaze, face: faceNow(dt) });
      shadow.position.set(st.x, st.y + .03, st.z);
      if (st.speed > 4.5 && (dust += dt) > .11) { dust = 0; fx.emit('smoke', st.x - Math.sin(st.ry) * .3, st.y + .05, st.z - Math.cos(st.ry) * .3, { size: .18, life: .35, vy: .35, grow: 1.2, spread: .08, tint: '#c8bca4' }); }
      fx.update(dt);
      runK += (Math.max(0, Math.min(1, (st.speed - 3.4) / 3.5)) - runK) * Math.min(1, dt * 3);
      camera(dt);
      npcTick(t, dt); for (const f of ticks) f(t, dt, st);
      if (st.talking) st.shown = Math.min(st.full.length, st.shown + dt * 28);
      while (acts.length && t >= acts[0]) { acts.shift(); act(); }
      if (AUTO) { if ((st.talking || cardO) && t - lastAct > 1.6) { lastAct = t; act(); } else if (!st.talking && !cardO && near && t - lastAct > 3) { lastAct = t; act(); } }
      if ($('bTalk')) $('bTalk').classList.toggle('on', !!near && !st.talking);
      o.crt.render(scene, cam, t); drawHud(t);
    });
  };
  G.state = st; G.cam = cam; window.__touge = G;   // __touge・G.cam は 確かめる用
  return G;
};
