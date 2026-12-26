// 調整室の「動かす」モードの フィールド: 草原の 遺跡。部品は retro.js と 追加の pack（廃墟・町・石の巨人）の 物を ならべる。
//   const F = await FIELD(THREE, 0〜1 を 受けとって 画面に ゆずる 関数);   F.scene、F.floor(x, z, y)（その 足もとの 高さ）、F.push(p, r, y)（かべから 押し出す）、F.blocked(x, y, z)（カメラが 物の 中か）、F.tick(t, 主役の 位置)、F.R（材質の ふるえ F.R.U.snap）、F.textures（あとから さしかえる 絵）
//   形と 当たりは いっしょに 置く: solid は 円（r）か 四角（hw・hd・ry）で、上の 面の 高さ top（数か、その場の 座標の 式）
export const FIELD = async (THREE, step = async () => { }) => {
  const K = KIT(THREE), R = RETRO(THREE, K), T = R.tex, PK = PACK_RUINS(THREE, K, R), FT = PACK_FTOWN(THREE, K, R), GC = GIANT_COLOSSUS(THREE, K, R), hash = R.hash;
  const scene = new THREE.Scene(), solids = [], fixed = [], ticks = [], S = Math.sin, C = Math.cos, STEP = .42, EDGE = 62;
  const HAZE = '#dfe6cf', smooth = (a, b, v) => { v = Math.max(0, Math.min(1, (v - a) / (b - a))); return v * v * (3 - 2 * v); };
  // ---- 地形: ゆるい 丘。まん中の 広場と 石段の まわりは 平ら、西に 池、外は 山に かこまれる ----
  const POND = [-19, -5, 8.5], WM = [30, -30], CELL = 2;
  const flat = (x, z) => Math.min(smooth(9, 17, Math.hypot(x, z)), smooth(9, 16, Math.hypot(x, z + 31)), smooth(3.5, 8, Math.abs(x) + Math.max(0, z - 2) + Math.max(0, -26 - z)), smooth(5, 11, Math.hypot(x - WM[0], z - WM[1]) + 1));
  const hill = (x, z) => .9 * S(x * .13 + 1) * C(z * .11) + .6 * S(x * .07 - z * .16 + 2) + .5;
  const H0 = (x, z) => { const r = Math.hypot(x, z), a = Math.atan2(z, x); let h = hill(x, z) * flat(x, z) + 1.6 * smooth(12, 0, Math.hypot(x - WM[0], z - WM[1]));
    h += smooth(46, 78, r) * (5 + 2.4 * S(a * 5) + 1.4 * S(a * 9 + 1)); const d = Math.hypot(x - POND[0], z - POND[1]); return h * smooth(POND[2] - 3, POND[2] + 5, d) - 1.05 * (1 - smooth(POND[2] - 4, POND[2] + 1, d)); };
  // 足もとの 高さは、地面の 三角形と 同じ 面で 出す（式の ままだと 足が うく・しずむ）
  const land_y = (x, z) => { const i = Math.floor(x / CELL), j = Math.floor(z / CELL), fx = x / CELL - i, fz = z / CELL - j, h = (a, b) => H0((i + a) * CELL, (j + b) * CELL); return fx + fz <= 1 ? h(0, 0) + fx * (h(1, 0) - h(0, 0)) + fz * (h(0, 1) - h(0, 0)) : h(1, 1) + (1 - fx) * (h(0, 1) - h(1, 1)) + (1 - fz) * (h(1, 0) - h(1, 1)); };
  const path = (x, z) => Math.min(Math.abs(x - 1.2 * S(z * .18)) + (z > 0 ? 0 : Math.max(0, -21 - z)), Math.abs(z + 1 - 1.5 * S(x * .15)) + Math.max(0, -10 - x) + Math.max(0, x - 40) * .5);   // 南北と 東西の 土の 道
  scene.add(R.ground({ w: 200, d: 200, cell: CELL, H: H0, layers: [T.grass({ c: '#7da35a', flowers: .25, fc: ['#fff6d8', '#f2c14e'] }), T.dirt({ c: '#b99a6c' }), T.cobble({ c: '#b9b2a0', moss: .5 })],
    mix: (x, z) => [1 - smooth(.8, 2.6, path(x, z)) + (1 - smooth(8, 9.6, Math.hypot(x - POND[0], z - POND[1]))), Math.max(1 - smooth(6, 8, Math.hypot(x, z)), 1 - smooth(6.5, 8.5, Math.hypot(x, z + 31)))],
    shade: (x, z) => .92 + .1 * S(x * .21) * C(z * .17) }).mesh);

  await step(0.09);
  // ---- 空・遠く ----
  scene.background = new THREE.Color(HAZE); scene.fog = new THREE.Fog(HAZE, 34, 190);
  scene.add(R.skyDome([[0, '#3f86b4'], [.45, '#7db6c4'], [.8, '#cfe0cc'], [1, '#f4e8c4']], { r: 380 }), R.backdrop({ c: '#6f9a94', haze: '#d6e2cc', r: 240, y: -2 }));
  const clouds = []; for (let i = 0; i < 9; i++) { const c = R.cloud({ s: 46 + hash(i, 8) * 30, c: '#ffffff', shade: '#c4d8dc', seed: i }); c.userData.a = i * .7 + hash(i, 3) * .3; c.userData.y = 58 + hash(i, 9) * 44; clouds.push(c); scene.add(c); }
  ticks.push(t => clouds.forEach(c => { const a = c.userData.a + t * .004; c.position.set(C(a) * 250, c.userData.y, S(a) * 250); c.lookAt(0, 30, 0); }));
  const { sun } = K.lights(scene, { shadowMap: {} }, { sky: 0xdcecf4, ground: 0x9a9468, amb: 1.5, sun: 0xffeecb, power: 2.5, range: 26 });

  await step(0.18);
  // ---- 置く ----
  const put = (o, x, z, ry = 0, y = land_y(x, z)) => { o.position.set(x, y, z); o.rotation.y = ry; fixed.push(o); return o; };
  const circle = (x, z, r, top) => solids.push({ x, z, r, top }), box = (x, z, hw, hd, ry, top) => solids.push({ x, z, hw, hd, c: C(ry), s: S(ry), top });
  const stone = PK.tex.ancient({ c: '#c9bfa6', moss: .4 }), carve = PK.tex.ancient({ kind: 'carve', c: '#c9bfa6', moss: .15 }), floorT = PK.tex.ancient({ c: '#cfc5aa', moss: .18, seed: 1 });
  // 上が 平らな 石の 柱（跳びうつれる）。n 角の 筒を 輪で 組む: 根もとが 少し 太く、上に 飾りの 帯
  const block = (x, z, r, top, o = {}) => { const n = o.n || 8, y0 = Math.min(-1.2, land_y(x, z) - 1.2), B = R.parts(), h = top - y0, G = B.g(stone).smooth(0); G.loft(n, [[y0, r * 1.06, r * 1.06, 0, .72], [top - .34, r * .97, r * .97, (h - .34) / 3, 1]], { ur: Math.max(2, Math.round(r * 2)), rot: o.rot });
    B.g(carve).smooth(0).loft(n, [[top - .34, r * 1.03, r * 1.03, .3, .92], [top, r, r, .42, 1.06]], { ur: Math.max(2, Math.round(r * 2)), rot: o.rot });
    const cap = B.g(floorT), pts = [...Array(n)].map((_, k) => { const a = (k + (o.rot ?? .5)) / n * Math.PI * 2; return [C(a) * r, top, S(a) * r]; }), uv = p => [p[0] / 3 + x / 3, p[2] / 3]; for (let k = 0; k < n; k++) { const a = pts[k], b = pts[(k + 1) % n], m = [0, top, 0]; cap.tri(m, b, a, uv(m), uv(b), uv(a), 1.1); }
    put(B.group(), x, z, 0, 0); circle(x, z, r * .98, top); };
  const column = (x, z, o = {}) => { const c = PK.column({ c: '#c9bfa6', r: .45, h: 5.4, ...o }); put(c, x, z, hash(x, z) * 6); circle(x, z, .62, land_y(x, z) + c.userData.top + .4); };
  await step(0.27);
  // 広場: 柱の 輪と、北の 門
  for (let i = 0; i < 8; i++) { const a = (i + .5) / 8 * Math.PI * 2; if (i === 5) continue; column(C(a) * 9, S(a) * 9, { seed: i, broken: [.0, .65, .3, 0, .8, .4, .5, .72][i] }); }
  const gate = PK.arch({ w: 4.4, h: 6.6, thick: 1.2, d: 1.4, c: '#c9bfa6', moss: .45 }); put(gate, 0, -14.5); for (const s of [-1, 1]) box(s * 2.8, -14.5, .64, .76, 0, 9);
  await step(0.36);
  // 石段と 高い 舞台（上に 旗）
  const ZT = -31, TOP = 1.8; block(0, ZT, 6, TOP, { n: 12 }); put(PK.steps({ w: 5, n: 6, rise: .3, run: .55, c: '#d6ccb2', base: 1 }), 0, ZT + 9.0); box(0, ZT + 9.0 - 1.65, 2.5, 1.65, 0, (lx, lz) => Math.min(TOP, Math.ceil(Math.max(.01, 1.65 - lz) / .55) * .3));
  for (const s of [-1, 1]) { const c = PK.column({ c: '#c9bfa6', r: .42, h: 4.8, seed: s + 1, broken: s > 0 ? .5 : 0 }); put(c, s * 4.4, ZT - 1.5, 0, TOP); circle(s * 4.4, ZT - 1.5, .58, TOP + 6); }
  // 舞台の うしろから、柱を 跳びうつって のぼる 道（1 段 .45 m。間は 1 m ほど）
  [[-3.2, -38.4, 1.35, 2.25], [-6.4, -40, 1.35, 2.7], [-9.7, -39, 1.35, 3.15], [-11.9, -36.2, 1.35, 3.6], [-12.2, -31.9, 1.9, 4.1]].forEach(([x, z, r, y], i) => block(x, z, r, y, { rot: i * .3 }));
  const flagTop = FT.flag({ kind: 'flag', pole: 3.6, w: 1.9, h: 1.2, c: '#d2583c', c2: '#f4e6c0', crest: 'sun' }); put(flagTop, -12.8, -31.2, .4, 4.1);
  await step(0.45);
  // 広場の 東: 低い 石を 跳んで わたる
  [[13, 5, 1.3, .6], [16.4, 7, 1.2, 1.1], [20, 6.2, 1.2, 1.6], [23.4, 8.2, 1.7, 2.1], [27.6, 8.6, 1.2, 1.4]].forEach(([x, z, r, y], i) => block(x, z, r, y + land_y(x, z) * .5, { rot: i * .4 }));
  // 池の 飛び石、くずれた かべ
  [[-12.6, -3.2], [-15.2, -4.6], [-18, -4], [-20.6, -5.6], [-23.4, -5], [-26, -6.4]].forEach(([x, z], i) => block(x, z, .85, .12 + (i % 2) * .16, { n: 7, rot: i }));
  for (const [x, z, ry, len, h, sd] of [[-10, 17, .5, 8, 3.6, 1], [11, 20, -.7, 7, 3, 2], [15, -17, 1.2, 8, 3.4, 3]]) { put(PK.wall({ len, h, fall: .55, thick: .7, tex: stone, rebar: false, seed: sd, base: 1.5 }), x, z, ry); box(x, z, len / 2, .4, ry, 9); }
  await step(0.55);
  // 風車の 丘
  const mill = FT.windmill({ h: 8.5, stone: '#e6dcc4', roof: '#b8553c', c: '#f4ead2' }); put(mill, WM[0], WM[1], -.9); circle(WM[0], WM[1], 2.7, 20);
  await step(0.64);
  // 木・岩・草
  const free = (x, z, r) => path(x, z) > r + 1.2 && Math.hypot(x, z) > 11 + r && Math.hypot(x, z + 33) > 12 + r && Math.hypot(x + 9, z + 37) > 7 + r && Math.hypot(x - POND[0], z - POND[1]) > 10 + r && Math.hypot(x - 20, z - 7) > 10 && Math.hypot(x - WM[0], z - WM[1]) > 6 + r && !solids.some(s => Math.hypot(s.x - x, s.z - z) < (s.r || s.hw) + r + .6);
  for (let i = 0, n = 0; n < 58 && i < 400; i++) { const a = hash(i, 1) * 6.283, r = 14 + hash(i, 2) * 56, x = C(a) * r, z = S(a) * r; if (!free(x, z, 1)) continue; n++;
    await step(.6 + n * .002); put(R.tree({ kind: ['round', 'round', 'tall', 'pine'][i % 4], h: 5 + hash(i, 3) * 3, c: ['#6f9a4c', '#5f8f52', '#86a852'][i % 3], seed: i % 6 }), x, z, i); circle(x, z, .42, 30); }
  for (let i = 0, n = 0; n < 22 && i < 200; i++) { const a = hash(i, 11) * 6.283, r = 12 + hash(i, 12) * 40, x = C(a) * r, z = S(a) * r, s = .5 + hash(i, 13) * .9; if (!free(x, z, s)) continue; n++; put(R.rock({ s, c: '#b0a994', moss: .5, seed: i % 5 }), x, z, i); circle(x, z, s * .95, land_y(x, z) + 9); }
  for (let i = 0; i < 240; i++) { const a = hash(i, 21) * 6.283, r = 7.5 + hash(i, 22) * 34, x = C(a) * r, z = S(a) * r; if (path(x, z) < 1.8 || Math.hypot(x - POND[0], z - POND[1]) < 7.5 || Math.hypot(x, z - ZT) < 8 || solids.some(s => Math.hypot(s.x - x, s.z - z) < (s.r || 1) + .3)) continue;
    const near = Math.hypot(x - POND[0], z - POND[1]) < 10.5; put(R.tuft({ kind: near ? 'reed' : ['grass', 'grass', 'flower', 'bush'][i % 4], s: near ? 1.1 : .5 + hash(i, 23) * .4, c: near ? undefined : '#7da35a', fc: ['#fff6d8', '#f2c14e'], seed: i % 3 }), x, z, i); }
  await step(0.73);
  scene.add(R.merge(fixed));
  await step(0.82);
  // ---- 水・生きもの・遠くの 巨人と 城 ----
  const wt = T.water({ c: '#4fa39c' }), wm = R.mat(wt[0], {}).clone(); wm.transparent = true; wm.opacity = .8; wm.onBeforeCompile = R.mat(wt[0], {}).onBeforeCompile; const wg = new THREE.CircleGeometry(POND[2] + 2, 20); wg.rotateX(-Math.PI / 2); { const u = wg.attributes.uv; for (let i = 0; i < u.count; i++) u.setXY(i, u.getX(i) * 7, u.getY(i) * 7); }
  const water = new THREE.Mesh(wg, wm); water.position.set(POND[0], -.32, POND[1]); scene.add(water); ticks.push(t => { wm.map = wt[Math.floor(t * 4) % wt.length]; });
  const birds = PK.flock({ n: 7, r: 20, h: 5 }); birds.position.set(4, 15, -18); const fly = PK.butterflies({ n: 10, area: [22, 1.4, 22] }); scene.add(birds, fly); ticks.push(t => { birds.userData.tick(t); fly.userData.tick(t); FT.tick(t); });
  [[-27, 6, .6, 'graze'], [-24.5, 8.4, 2.3, 'stand'], [21, -14, -1.2, 'graze']].forEach(([x, z, ry, p], i) => { const d = PK.deer({ antlers: i === 1, spots: true }); d.position.set(x, land_y(x, z), z); d.rotation.y = ry; scene.add(d); ticks.push(t => PK.beastPose(d, p, t + i * 3)); });
  const castle = FT.castle({ s: 1.5, stone: '#d8d0bc', roof: '#4f8f8c', c: '#d2583c' }); castle.position.set(70, 8, -140); castle.rotation.y = -.5; scene.add(castle);
  const col = GC.make({ c: '#a9ab98', moss: '#7da35a' }); scene.add(col); ticks.push(t => { const a = t * .012; const ph = a * 118 / col.userData.stride * Math.PI * 2; col.position.set(S(a - .28) * 118, 4, -C(a - .28) * 118); col.rotation.y = Math.PI / 2 - (a - .28); GC.pose(col, { ph, walk: 1, t, look: S(t * .2) * .3 }); });   // 地平線を ゆっくり 歩く 石の 巨人

  await step(0.91);
  // ---- 当たり ----
  const local = (s, x, z) => { const dx = x - s.x, dz = z - s.z; return s.r !== undefined ? [dx, dz] : [dx * s.c - dz * s.s, dx * s.s + dz * s.c]; };
  const topOf = (s, lx, lz) => typeof s.top === 'function' ? s.top(lx, lz) : s.top;
  const inside = (s, lx, lz, m = 0) => s.r !== undefined ? lx * lx + lz * lz < (s.r + m) ** 2 : Math.abs(lx) < s.hw + m && Math.abs(lz) < s.hd + m;
  const near = (s, x, z) => { const k = (s.r ?? s.hw + s.hd) + 1.5; return Math.abs(x - s.x) < k && Math.abs(z - s.z) < k; };
  const floor = (x, z, y) => { let g = land_y(x, z); for (const s of solids) if (near(s, x, z)) { const [a, b] = local(s, x, z); if (inside(s, a, b, .1)) { const h = topOf(s, a, b); if (h <= y + STEP && h > g) g = h; } } return g; };
  const push = (p, r, y) => { for (let k = 0; k < 2; k++) for (const s of solids) { if (!near(s, p.x, p.z)) continue; let [a, b] = local(s, p.x, p.z); if (!inside(s, a, b, r)) continue;
      if (s.r !== undefined) { if (s.top <= y + STEP) continue; const l = Math.hypot(a, b) || 1, q = (s.r + r) / l; p.x = s.x + a * q; p.z = s.z + b * q; continue; }
      const ca = Math.max(-s.hw, Math.min(s.hw, a)), cb = Math.max(-s.hd, Math.min(s.hd, b)); if (topOf(s, ca, cb) <= y + STEP) continue;
      const ea = s.hw + r - Math.abs(a), eb = s.hd + r - Math.abs(b); if (ea < eb) a = Math.sign(a || 1) * (s.hw + r); else b = Math.sign(b || 1) * (s.hd + r); p.x = s.x + a * s.c + b * s.s; p.z = s.z - a * s.s + b * s.c; }
    const l = Math.hypot(p.x, p.z); if (l > EDGE) { p.x *= EDGE / l; p.z *= EDGE / l; } return p; };
  const blocked = (x, y, z) => y < land_y(x, z) + .25 || solids.some(s => { if (!near(s, x, z)) return false; const [a, b] = local(s, x, z); return inside(s, a, b, .2) && y < topOf(s, a, b) + .2; });
  const fx = K.fx(scene, 40);
  const tick = (t, dt, p) => { for (const f of ticks) f(t); fx.update(dt); sun.position.set(p.x - 26, p.y + 40, p.z + 22); sun.target.position.set(p.x, p.y, p.z); };
  return { scene, R, textures: wt, floor, push, blocked, tick, fx, water: (x, z) => Math.hypot(x - POND[0], z - POND[1]) < POND[2] + 1 ? -.32 : -99 };
};
