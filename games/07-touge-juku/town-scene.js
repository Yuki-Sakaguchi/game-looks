// 峠の宿場町の 場面（空・光・町家・水路・地面・山・林・町の人・荷馬車・主人公）。
// town.html（生成した絵と 並べる 止め絵）と index.html（遊ぶ）の 両方が 使う。
//   const S = await TOWN_SCENE(THREE, K, R, scene, renderer, { hero: 'hero.json' });
//   S.H …… 主人公（hero.js）。S.woman S.child S.elder S.horse S.cartRig …… 町の人と 荷馬車（人は 3 面図から 作った rig.js の 人。S.okami S.take S.genji が その RIG）
//   S.person(フォルダ, 大きさ) …… ほかの 町の人を 作る（RIG。影つき）。S.pose(人, t, { move など }) …… userData の 顔・口ぱく・目線を そえて 形を 作る
//   読みこむ 物: face.js・okami/rig.js（5 人の rig.js は 同じ）・town.js の あと
//   S.tick(t, dt, { child: false }) …… 毎コマ。水・けむり・鳥・馬・掃く 女の人・すわる 老人（child: true なら 子どもも その場で 走る）
//   S.AL S.AR S.LEFT S.RIGHT S.CANAL S.BRIDGES S.groundH S.toW S.toL …… 当たり判定を 組むための 配置（左右の 家並みは 台ごと 少し 回してある）
window.TOWN_SCENE = async (THREE, K, R, scene, renderer, o = {}) => {
  const T = R.tex, WA = PACK_WA2(THREE, K, R), A = PACK_SAND1(THREE, K, R), F = PACK_FTOWN(THREE, K, R), MO = RETRO_MOTIONS(THREE, R), TW = TOWN(THREE, K, R, WA);
  // ---- 空・かすみ・光 ----
  // 空の色は 絵から 取った（上 青むらさき → 山の うしろ もも色）。画面の 上の はしが 仰角 19° なので、ぐらでの 終わり 2 割に 色を つめる
  scene.add(R.skyDome([[0, '#5a6a98'], [.72, '#7686ae'], [.8, '#8696b6'], [.86, '#a2a6bc'], [.9, '#c2b2b4'], [.94, '#d8bea8'], [1, '#e4c4a8']], { r: 2600 }));
  scene.fog = new THREE.Fog('#aaa6b6', 30, 360);
  const { hemi, sun } = K.lights(scene, renderer, { sky: '#e0cece', ground: '#6c6470', amb: 2.3, sun: '#ffc49a', power: .95, pos: [-30, 12, -20], range: 34, map: 1024 });
  sun.castShadow = false;   // 絵には 長い 影が ない（夕日は 山の むこう）。軒下の 暗さは かべの 頂点の 色で つける
  // ---- 町の 配置 ----
  // 生成した絵は 奥ほど 通りが 細くなる（左の 家並みと 水路は 約 4.5° 内へ すぼまり、右は ほぼ まっすぐ。右の 提灯の 大きさと 位置から 測った）。左右を それぞれ 1 つの 台に のせて 少し 回す
  const AL = -4.5 * Math.PI / 180, AR = .6 * Math.PI / 180;
  const rigL = new THREE.Group(), rigR = new THREE.Group(); rigL.rotation.y = AL; rigR.rotation.y = AR; scene.add(rigL, rigR);
  const CANAL = { x0: -2.05, x1: -1.2, z0: 8, z1: -21 };   // 水路の 水の はば（rigL の 中）。通りは x = -1.2 〜 2.7、水路の 左は 石がき、その 左の 地面は 0.12 m 高い
  // 町家。front は 通りがわの かべの x、z0〜z1 は 通りに そった 範囲。提灯・柱・看板・煙突の 位置は 世界の z で 書く
  //   bays は 左の 家なら 手前→奥、右の 家なら 奥→手前 の ならび
  const LEFT = [
    { front: -4.95, z0: 3.0, z1: -7.8, h2: 1.85, bays: [['wall', 1.4], ['lattice', 1.6], ['wall', 1.2], ['noren', 1.5], ['door', 1.7], ['lattice', 1.6], ['wall', .8], ['door', 1.0]], hisashi: { posts: [1.4, -2.6, -7.5], lanterns: [-2.9, -7.2], ly: 1.42 }, noren: '#8a6656', chimney: { z: -4.6 }, seed: 1 },
    { front: -4.5, z0: -8.2, z1: -15.0, h2: 2.35, bays: [['lattice', 1.6], ['noren', 1.5], ['wall', 1.0], ['lattice', 1.7]], hisashi: { lanterns: [-10.4, -13.6], ly: 1.32 }, sign: { z: -8.7 }, chimney: { z: -12.5 }, noren: '#7a6a8a', seed: 2 },
    { front: -5.6, z0: -15.4, z1: -21.0, h2: 2.0, bays: [['wall', 1.2], ['door', 1.6], ['lattice', 1.5]], hisashi: { posts: [-15.6, -20.8], lanterns: [-17.4], ly: 1.25 }, seed: 3 },
    { front: -5.2, z0: -21.4, z1: -27.0, h2: 1.9, bays: [['lattice', 1.6], ['noren', 1.5]], hisashi: { lanterns: [-23], ly: 1.2 }, seed: 4 },
    { front: -4.6, z0: -27.5, z1: -33.0, h2: 2.3, bays: [['door', 1.5], ['lattice', 1.6]], hisashi: { lanterns: [-29], ly: 1.15 }, chimney: { z: -31 }, seed: 13 },
    { front: -4.2, z0: -33.5, z1: -39.0, h2: 2.0, bays: [['lattice', 1.6], ['door', 1.5]], hisashi: { lanterns: [] }, seed: 14 },
  ];
  const RIGHT = [
    { front: 4.2, z0: 3.4, z1: -4.6, h2: 1.85, bays: [['wall', .9], ['lattice', 1.6], ['noren', 1.5], ['wall', .8], ['lattice', 1.8], ['wall', 1.4]], hisashi: { lanterns: [-4.2], ly: 1.45 }, noren: '#e2d4b6', seed: 5 },
    { front: 3.85, z0: -5.0, z1: -10.8, h2: 2.35, bays: [['lattice', 1.5], ['noren', 1.5], ['wall', 1.2], ['door', 1.6]], hisashi: { lanterns: [-8.0], ly: 1.38 }, sign: { z: -5.5 }, chimney: { z: -7.5 }, noren: '#d8c8a8', seed: 6 },
    { front: 4.1, z0: -11.2, z1: -16.6, h2: 2.0, bays: [['door', 1.5], ['lattice', 1.6], ['noren', 1.4]], hisashi: { lanterns: [-12.6, -15.6], ly: 1.3 }, sign: { z: -11.6 }, seed: 7 },
    { front: 3.95, z0: -17.0, z1: -22.6, h2: 2.1, bays: [['lattice', 1.6], ['wall', 1.4], ['door', 1.5]], hisashi: { lanterns: [-18.2, -21.2], ly: 1.25 }, seed: 8 },
    { front: 3.0, z0: -30.0, z1: -35.5, h2: 2.5, bays: [['lattice', 1.6], ['noren', 1.5]], hisashi: { lanterns: [-31], ly: 1.2 }, chimney: { z: -33 }, seed: 9 },
    { front: 3.4, z0: -36.0, z1: -41.5, h2: 2.4, bays: [['door', 1.5], ['lattice', 1.6]], hisashi: { lanterns: [] }, seed: 10 },
    { front: 2.7, z0: -42.0, z1: -48.0, h2: 2.6, bays: [['lattice', 1.6], ['door', 1.5]], hisashi: { lanterns: [-43] }, chimney: { z: -46 }, seed: 11 },
    { front: 2.4, z0: -48.5, z1: -55.0, h2: 2.2, bays: [['door', 1.5], ['lattice', 1.6]], hisashi: { lanterns: [] }, seed: 12 },
  ];
  const lanterns = [], smokes = [], toMerge = [];
  const place = (o, side, rig) => { const w = Math.abs(o.z0 - o.z1), d = o.d || 5.4, zc = (o.z0 + o.z1) / 2, lx = z => side > 0 ? zc - z : z - zc, hs = o.hisashi;
    const m = TW.machiya({ w, d, h1: 2.15, h2: o.h2, pitch: .58, eave: .62, lintel: .45, koshiH: .7, ...o,
      hisashi: hs && { depth: 1.1, drop: .32, ...hs, posts: hs.posts && hs.posts.map(lx), lanterns: (hs.lanterns || []).map(lx) },
      sign: o.sign && { x: lx(o.sign.z) }, chimney: o.chimney && { x: lx(o.chimney.z) } });
    m.position.set(o.front - side * d / 2, 0, zc); m.rotation.y = side * Math.PI / 2; rig.add(m); toMerge.push(m); };
  LEFT.forEach(o => place(o, 1, rigL)); RIGHT.forEach(o => place(o, -1, rigR));
  // ---- 水路・橋（rigL） ----
  const canal = TW.canal({ ...CANAL, water: -.18, top: .3, posts: [[.1, .5], [-.8, .48], [-1.5, .5], [-2.2, .46], [-4.4, .5], [-6.0, .46], [-8.0, .5], [-10.8, .46], [-13.6, .5]], posts2: [[.9, .14], [-.3, .14], [-2.1, .12], [-5.6, .14]], c: '#3e6680' }); rigL.add(canal); toMerge.push(canal);
  for (const b of [TW.bridge({ x0: -2.75, x1: -1.0, z: -3.0, w: 1.3, y0: .5, y1: .18, c: '#94704c' }), TW.bridge({ x0: -2.75, x1: -1.0, z: -9.4, w: 1.1, y0: .5, y1: .18, c: '#94704c' }), TW.bridge({ x0: -2.75, x1: -1.0, z: -16.5, w: 1.0, y0: .5, y1: .18, c: '#94704c' })]) { rigL.add(b); toMerge.push(b); }
  scene.updateMatrixWorld(true);
  for (const m of toMerge) { for (const L of m.userData.lanterns || []) { const p = new THREE.Vector3(); L.getWorldPosition(p); lanterns.push(p.setY(p.y + L.userData.mid)); }
    for (const s of m.userData.smoke || []) smokes.push(new THREE.Vector3(...s).applyMatrix4(m.matrixWorld)); }
  // ---- 地面（通りと右、水路の左、奥の 3 枚。通りと 左は rigL に のせ、境目を 水路に そろえる） ----
  const ishi = TW.tex.ishi({ c: '#a8a092', gap: '#857a6c' }), dirt = T.dirt({ c: '#7a6a54' }), grass = T.grass({ c: '#6a8044', flowers: 0 }), grassF = T.grass({ c: '#4c6040', flowers: 0 });
  const nz = (x, z, s = 1) => .5 + (Math.sin(x * 1.7 * s + z * .9) + Math.sin(z * 2.3 * s - x * 1.1)) * .25, cl01 = v => Math.min(1, Math.max(0, v));
  const toW = (x, z) => [x * Math.cos(AL) + z * Math.sin(AL), -x * Math.sin(AL) + z * Math.cos(AL)];        // rigL の 中 → 世界
  const rEdge = zw => 2.7 + zw * Math.tan(AR) * 1.1;                                                      // 通りの 右の ふち（世界）
  const gA = R.ground({ w: 30.4, d: 38, cell: .4, cx: 14, cz: -11, layers: [ishi, dirt, grass],
    mix: (x, z) => { const [xw, zw] = toW(x, z), e = xw - rEdge(zw); return [cl01(e / .9 + .4 + (nz(x, z) - .5) * .8), cl01(Math.max((e - .6) / 1.2 * nz(x * 2, z, 1.3) * 1.6, x < -.95 ? .5 + (nz(x, z * 2) - .5) : 0))]; } });
  const gB = R.ground({ w: 27.6, d: 38, cell: .4, cx: -16, cz: -11, H: () => .12, layers: [ishi, dirt, grass],
    mix: (x, z) => [x > -2.5 ? 0 : cl01((x < -3.9 ? .1 : .7) + (nz(x, z) - .5) * .8), cl01((x > -3.3 ? .8 : x > -3.9 ? .45 : .1) + (nz(x, z * 1.3) - .5) * 1.2)] });   // 水路ぞいは 草、家の 前は 石だたみ
  // 水路の 終わり（z −21）から 先の、通りと 左の 地面の あいだを うめる 細い 地面
  const gD = R.ground({ w: 2.4, d: 9.6, cell: .4, cx: -1.6, cz: -25.6, H: () => .06, layers: [ishi, dirt], mix: (x, z) => [cl01(.5 + (nz(x, z) - .5) * 1.2)] });
  rigL.add(gA.mesh, gB.mesh, gD.mesh);
  // 奥は 谷: 道は 左へ 曲がって 林へ のぼり、谷の まん中は 少し 右。地面（gC）と 林の 丘（ridge）は 同じ 高さの 式
  const roadX = z => .9 - Math.pow(Math.max(0, -z - 46) * .1, 1.6) * 1.5, valX = z => 3 + Math.max(0, -z - 44) * .02;
  const terrain = (x, z) => { const back = Math.max(0, -z - 44), sd = Math.max(0, Math.abs(x - valX(z)) - 5), f = cl01((470 + z) / 140);
    return (Math.min(8, Math.pow(back * .05, 1.3)) + Math.min(sd * .45, back * .2, 14 + Math.max(0, -z - 150) * .04) + (Math.sin(x * .09 + z * .05) + Math.sin(x * .21 - z * .07) * .5) * Math.min(1, back / 30) * 1.5) * f - (1 - f) * 6; };
  const hillH = (x, z) => (z > -30 ? -.03 : 0) + terrain(x, z);
  const gC = R.ground({ w: 100, d: 78, cell: 1, cx: 0, cz: -67, H: hillH, layers: [ishi, dirt, grassF],
    mix: (x, z) => { const dx = Math.abs(x - roadX(z)); return [cl01((dx - 1.3) / .8), cl01((dx - 2.2) / 1.2)]; } });
  scene.add(gC.mesh);
  // ---- 遠くの 雪山・林の 丘・松 ----
  scene.add(TW.peaks([
    { x: -170, z: -700, h: 182, r: 330, shape: 1.15, seed: 1, snow: .6, light: [1, .3, .5] },
    { x: -60, z: -780, h: 120, r: 220, shape: 1.1, seed: 5, snow: .6, light: [1, .3, .5] },
    { x: 178, z: -745, h: 170, r: 320, shape: 1.15, seed: 2, snow: .6, sx: 1.3, light: [-1, .3, .5] },
    { x: 330, z: -800, h: 120, r: 260, shape: 1.1, seed: 6, snow: .62, light: [-1, .3, .5] },
    { x: 118, z: -1300, h: 222, r: 380, shape: 1.1, seed: 3, snow: .45, haze: .45, light: [-1, .3, .5] },
    { x: -10, z: -1150, h: 150, r: 330, shape: 1.1, seed: 4, snow: .55, haze: .35 },
  ], { haze: '#b4aab8' }));
  // 林の 丘（gC の 先。色を 焼きこみ、かすみを かける）
  scene.add(TW.ridge({ x0: -300, x1: 300, z0: -102, z1: -470, n: 50, m: 24, h: (x, z) => terrain(x, z) - .25, lit: '#56664a', dark: '#323e38', haze: '#8c94a2', hz0: 30, hz1: 300 }));
  const pines = [];
  // 木の 先は カメラから 仰角 6.5° より 上に 出さない（絵では 林は 山すその 帯。高い 松が 山に かぶらない）
  const capH = (x, y, z, h) => Math.min(h, Math.hypot(x, z - 4.69) * (Math.abs(x - 1) < 7 && z > -130 ? .06 : .114) + 2.21 - y);   // 道の 先の まわりは 3.4° まで
  const pineAt = (x, z, h, sd, c) => { const y = hillH(x, z), hh = capH(x, y, z, h); if (hh > 2.4) { const t = R.tree({ kind: 'pine', h: hh, seed: sd, c }); t.position.set(x, y - .3, z); pines.push(t); } };
  for (let i = 0; i < 380; i++) { const z = -50 - R.hash(i, 2) * 210, x = valX(z) + (R.hash(i, 1) - .5) * (60 + -z * .9); if (Math.abs(x - roadX(z)) < 3) continue; pineAt(x, z, 5 + R.hash(i, 3) * 4 + -z * .02, i, R.hash(i, 4) < .5 ? '#2e4636' : '#36503c'); }
  // 町の 奥の 林: 左の 家並みの うしろと、右の 家並みの うしろに 低めの 針葉樹
  for (let i = 0; i < 160; i++) { const z = -30 - R.hash(i, 12) * 26, L = R.hash(i, 11) < .55, x = L ? -7 - R.hash(i, 13) * 22 : 8.5 + R.hash(i, 13) * 22;
    if (!L && z > -46 && x < 9) continue; pineAt(x, z, 3.8 + R.hash(i, 14) * 2.8, i + 500, R.hash(i, 15) < .5 ? '#2e4636' : '#3a5440'); }
  for (const [x, z, h] of [[-9, -33, 5.5], [-12, -38, 6], [-7.5, -41, 5], [10, -46, 5.5], [13, -50, 6]]) { const t = R.tree({ kind: 'round', h, seed: x | 0, c: '#5a7a48' }); t.position.set(x, hillH(x, z) - .1, z); pines.push(t); }
  // ---- 町の 入り口の 先（うしろ。z 8 から 先）: 通りは 土の 道に なって 畑の 中を ゆるく 曲がり、むこうは 林の 丘 ----
  //   ふだんの カメラは 通りの 奥しか 見ないが、話す ときの カメラは 横や うしろも 向く。そのとき 世界の はし（地面の 切れめと 空）が 見えない ように
  //   town.html の カメラ（z 4.69）より うしろなので、生成した絵と 並べる 止め絵は 変わらない
  const backRoad = z => .8 + Math.sin((z - 8) * .045) * 3, backH = (x, z) => { const b = Math.max(0, z - 14), r = Math.abs(x - backRoad(z));
    return Math.min(12, Math.pow(b * .045, 1.5)) + Math.min(r * .04, b * .03) + (Math.sin(x * .08 + z * .05) + Math.sin(x * .19 - z * .06) * .5) * Math.min(1, b / 25) * 1.2 - .02; };
  const gE = R.ground({ w: 120, d: 112, cell: 1, cx: 0, cz: 63.9, H: backH, layers: [ishi, dirt, grassF],
    mix: (x, z) => { const r = Math.abs(x - backRoad(z)), near = cl01((12 - z) / 4); return [cl01(1 - near + (r - 2.2) / .6), cl01((r - 1.5 - near * 2.5) / 1 + (nz(x, z) - .5) * .8)]; } });
  scene.add(gE.mesh);
  { const rg = TW.ridge({ x0: -300, x1: 300, z0: -118, z1: -420, n: 50, m: 22, h: (x, z) => backH(-x, -z) + Math.max(0, -z - 118) * .05 - .25, lit: '#56664a', dark: '#323e38', haze: '#8c94a2', hz0: 20, hz1: 260 }); rg.rotation.y = Math.PI; scene.add(rg); }
  for (let i = 0; i < 220; i++) { const z = 20 + R.hash(i, 22) * 95, x = backRoad(z) + (R.hash(i, 21) - .5) * (40 + z * 1.2); if (Math.abs(x - backRoad(z)) < 3.5) continue;
    const t = R.tree({ kind: 'pine', h: 4 + R.hash(i, 23) * 3.5 + z * .02, seed: i + 900, c: R.hash(i, 24) < .5 ? '#2e4636' : '#36503c' }); t.position.set(x, backH(x, z) - .3, z); pines.push(t); }
  for (const [x, z, h] of [[-8, 11, 4.5], [-12.5, 15, 5.5], [9.5, 12, 5], [14, 17, 4.6], [-6.5, 19, 4.2]]) { const t = R.tree({ kind: 'round', h, seed: (x * 3) | 0, c: '#5a7a48' }); t.position.set(x, backH(x, z) - .1, z); pines.push(t); }
  scene.add(R.merge([rigL, rigR, ...pines]));
  scene.remove(rigL, rigR);
  const water = canal.userData.water;
  // ---- 提灯の あかり（近い 4 つだけ 光を 置く） ----
  lanterns.sort((a, b) => b.z - a.z).slice(0, 5).forEach(p => { const L = new THREE.PointLight('#ffb060', 2.6, 5.5, 1.5); L.position.copy(p); scene.add(L); });
  // ---- けむり ----
  const smk = smokes.map((p, i) => { const s = TW.smoke({ x: p.x, y: p.y, z: p.z, s: .7, rise: 3.4 }); scene.add(s); return s; });
  // ---- 町の人（3 面図から 作った 人。rig.js と face.js）・荷馬車・小物（位置は 絵から 逆算した 地面の 点） ----
  //   5 人とも 身長 1.5 m の 図なので、ゲームで 大きさを 変える（たけは 子ども）。人の 色は 主人公と 同じく 夕方の 光に そめる
  //   ob.userData.rig … RIG の 人。ob.userData の face（表情）・talk（口ぱく 0〜1）・aim（頭を むける 向き）・gaze（目線）は game.js が 話す ときに 書く
  const props = [], put = (o, x, y, z, ry = 0) => { o.position.set(x, y, z); o.rotation.y = ry; props.push(o); return o; };
  const blobs = [], person = async (dir, sc) => { const P = await RIG(THREE, dir + '/' + dir + '.json', { renderer }); P.obj.scale.setScalar(sc); P.material.color.set('#f2e2d6');
    P.sc = sc; P.head = P.eye * sc + .12; P.obj.userData.rig = P; const b = R.blob(.3 * sc); b.userData.of = P.obj; blobs.push(b); scene.add(b); return P; };
  const pose = (ob, t, op = {}) => { const u = ob.userData; u.rig.pose(t, { face: u.face, talk: u.talk, aim: u.aim || 0, gaze: u.gaze, look: u.aim ? .2 : 1, ...op }); };
  const [okami, take, genji] = await Promise.all([person('okami', .96), person('take', .74), person('genji', .95)]);
  const woman = put(okami.obj, 2.3, 0, -3.3, -.6); woman.userData.face = 'ほほえみ';   // おかみの おせん: 宿の 前を 掃く
  const broom = new THREE.Group(), Bg = R.parts(); Bg.g(T.planks({ c: '#8a6a44' })).loft(5, [[0, .018, .018, 0, 1], [1.2, .016, .016, 1, 1]], {}); Bg.g(T.thatch({ c: '#c8a860' }), { side: true }).loft(4, [[-.38, .17, .05, 0, .8], [-.06, .05, .035, 1, 1], [0, .03, .03, 1, 1]], { cap: 'bot' });
  broom.add(Bg.group()); scene.add(broom);
  // 掃く: 立ちの 待機の 上に、体を 前へ たおし、両手で 柄を にぎって 体を 左右に ひねる（足は 待機の まま）。k: 1 掃く → 0 ほうきを 持って 立つ（話す とき）
  //   うでの 角度は、手が 柄の 線（右前の 地面 → 右手 → 左手）に のる 所を 数で さがした（右手 低く 本人の 右前、左手 高く むねの 前）
  //   うでの 向きは rig.js と 同じ（x の − で 前へ。z は 右うでの ＋・左うでの − で 内へ。y は 右の −・左の ＋ で 内へ ひねる）
  const sweep = (t, k) => { const P = okami.parts, s = Math.sin(t * 2.6), add = (n, x, y, z) => { P[n].rotation.x += x; P[n].rotation.y += y; P[n].rotation.z += z; };
    add('torso', .1 + .1 * k, .16 * s * k, 0); add('head', -.06 - .06 * k, -.1 * s * k, 0);
    add('upperR', -.5, -.1, .6); add('foreR', 0, 0, 0); add('handR', .15, 0, 0);
    add('upperL', -.6, -1.1, -.7); add('foreL', -1.3, 0, 0); add('handL', .15, 0, 0); return s * k; };
  // ほうきは 毎コマ、両手の 間を 通って 右前の 地面に つくように 向ける（掃く ときは 地面の 点も 左右へ）
  const v3 = new THREE.Vector3(), handAt = side => okami.parts['hand' + side].localToWorld(new THREE.Vector3(0, -.05, .01));
  const holdBroom = sw => { woman.updateMatrixWorld(true); const h = handAt('R').add(handAt('L')).multiplyScalar(.5), g = woman.localToWorld(v3.set(-.39 + .14 * sw, .02, .51)), u = h.clone().sub(g).normalize();
    broom.position.copy(g).addScaledVector(u, .38); broom.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), u); };
  const child = put(take.obj, 1.55, 0, -3.5, -1.35); child.userData.face = 'ほほえみ';   // 孫の たけ
  const elder = put(genji.obj, 3.05, 0, -1.45, -Math.PI / 2);   // げんじい: ベンチに すわる
  { const P = genji.parts.root, y0 = (genji.pose(0, { idle: 0 }), P.position.y); genji.pose(0, { sit: 1, idle: 0 }); genji.sitHead = genji.head - (y0 - P.position.y) * genji.sc; }   // すわった ときの 顔の 高さ（会話の カメラ）
  const bench = put(R.bench({ w: 1.5, c: '#7a5a3c' }), 3.12, 0, -1.75, -Math.PI / 2); bench.scale.y = genji.seat * genji.sc / .49;   // 座面（.49 m）を げんじいの 座面の 高さへ（足の 短い 5 頭身なので 低い ベンチ）
  const cartRig = put(new THREE.Group(), 1.83, 0, -6.24, 1.82), cart = R.cart({}); cartRig.add(cart);
  for (const [x, y, z, s, r] of [[-.42, .6, .02, .42, .05], [.12, .6, -.04, .4, -.08], [-.36, 1.02, .04, .36, .2], [.16, 1.0, 0, .3, -.15]]) { const c = R.crate({ s }); c.position.set(x, y, z); c.rotation.y = r; cart.add(c); }   // 木箱は 2 段に 4 つ
  const horse = A.horse({ c: '#7a4a2e', mane: '#3a2418', s: .72 }); horse.position.set(1.75, 0, 0); horse.rotation.y = Math.PI / 2; cartRig.add(horse);
  put(R.barrel({ h: .8, r: .3 }), -3.85, .12, -2.4); put(R.barrel({ h: .62, r: .25 }), -2.95, .12, -5.6); put(R.barrel({ h: .4, r: .34, c: '#8a6a44' }), 3.4, 0, -5.4);
  for (const [x, y, z, s] of [[-3.15, .12, -8.6, 1.5], [-3.5, .12, -8.9, 1.2], [-2.9, .12, -8.95, 1.0], [4.0, 0, -8.0, 1.5], [4.3, 0, -8.4, 1.2]]) put(R.tuft({ kind: 'bush', s }), x, y, z);   // 低い しげみ
  for (const [x, z, k] of [[-2.6, 1.2, 'grass'], [-2.7, -1.2, 'grass'], [-3.4, .4, 'grass'], [2.9, -.4, 'grass'], [3.1, 1.3, 'grass'], [-2.6, -4.2, 'grass'], [2.85, -5.6, 'grass']]) put(R.tuft({ kind: k, s: .5 }), x, x < 0 ? .12 : 0, z);
  props.forEach(o => scene.add(o));
  // 鳥（夕方の 空を わたる 4 羽）
  const birds = [[-4, 9.5, -30], [-2.6, 10.2, -31], [-1.2, 9.2, -29], [-3.3, 8.6, -28]].map((p, i) => { const b = R.bird({ c: '#4a4450', s: .8 }); b.position.set(...p); b.rotation.y = -Math.PI / 2 + .3; scene.add(b); return b; });
  // ---- 主人公 ----
  const H = await HERO(THREE, o.hero || 'hero.json', { pixel: 1, renderer }); H.obj.rotation.y = Math.PI; H.obj.position.set(.1, 0, 0); scene.add(H.obj);
  for (const m of H.meshes) m.material.color.set('#f2e2d6');
  const BRIDGES = [{ x0: -2.75, x1: -1.0, z: -3.0, w: 1.3 }, { x0: -2.75, x1: -1.0, z: -9.4, w: 1.1 }, { x0: -2.75, x1: -1.0, z: -16.5, w: 1.0 }];
  // 世界 ↔ rigL の 中（左の 家並み・水路・左の 地面は rigL の 中の 座標で 書いてある）
  const toL = (x, z) => [x * Math.cos(AL) - z * Math.sin(AL), x * Math.sin(AL) + z * Math.cos(AL)];
  // 地面の 高さ（主人公の 足もと）。左の 地面は 0.12 高く、橋は 左の 0.5 から 通りの 0.18 へ 下がる
  const groundH = (x, z) => { const [lx, lz] = toL(x, z);
    for (const b of BRIDGES) if (Math.abs(lz - b.z) < b.w / 2 && lx > b.x0 && lx < b.x1) return .5 + (.18 - .5) * (lx - b.x0) / (b.x1 - b.x0);
    if (z < -28) return hillH(x, z); return lx < -1.2 ? .12 : 0; };
  const tick = (t, dt, op = {}) => {
    R.flip(water, canal.userData.frames, t, 4);
    smk.forEach(s => s.userData.tick(t));
    if (op.child) pose(child, t, { move: .75, phase: t * 12.5 });   // その場で 走る（止め絵の town.html）
    pose(elder, t, { sit: 1 });
    const wu = woman.userData; wu.sw = (wu.sw ?? 1) + ((wu.busy ? 0 : 1) - (wu.sw ?? 1)) * Math.min(1, dt * 4); pose(woman, t, { look: wu.busy ? 0 : .3 }); holdBroom(sweep(t, wu.sw));
    for (const b of blobs) { const p = b.userData.of.position; b.position.set(p.x, .03, p.z); }   // 影は 地面に（たけが はねても）
    A.pose(horse, 'stand', t);
    birds.forEach((b, i) => { R.birdPose(b, 'fly', t * 1.4 + i); b.position.x += dt * .6; if (b.position.x > 8) b.position.x -= 14; });
  };
  return { H, woman, child, elder, okami, take, genji, person, pose, bench, horse, cartRig, broom, props, birds, sun, hemi, MO, A, F, TW, tick, groundH, toL, toW, AL, AR, LEFT, RIGHT, CANAL, BRIDGES, hillH, lanterns };
};
