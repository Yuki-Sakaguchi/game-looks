// 3 面図から 作った人（作りスクリプトが 書き出す <out>.json と <out>.png）を 読み、部品を 関節で つないだ人にする。
// 部品: 腰（root）→ 胴 torso → 頭 head・上うで upper{R,L} → 前うで fore{R,L} → 手 hand{R,L}、腰 → もも thigh{R,L} → すね shin{R,L}（ブーツ・足を ふくむ）。
//   ほかの 部品（マント cape・かばん bag・すそ skirt など）は 親に ついて 動く。cape・bag・skirt は 歩く・走ると ゆれる。ない 部品は とばす。
//   長い すそ（skirt）は、足に おされた 所だけ 布を 外へ おし出す（下の skirtPush。すその 子の 部品も いっしょに）
// 使い方:
//   const H = await RIG(THREE, 'model.json', { pixel: 1 });   // pixel: テクスチャを 粗くする倍率（1＝そのまま）
//   scene.add(H.obj); H.pose(t, { move: 0〜1（0 立ち・0.5 歩く・1 走る）, phase（足の 運びの 位相。進んだ 道のりから 決める）, air（ジャンプ中なら 0〜1）, look（0 で 見まわさない。話す ときなど）, idle（0 で 図と 同じ まっすぐの 立ち姿） });
//   立って いる ときは 時間 t で 待機の 動き（体重を 片足に のせ、数秒ごとに 反対の 足へ。息。ときどき 見まわす）
//   H.parts[名前] … 関節（Object3D）。H.meshes … 部品の メッシュ。H.json … 読んだ json（sheet に 3 面図の 寸法）。H.hipRun・H.hipWalk … 走り・歩きの 1 周の 腰の 高さの 表（確かめ用）。H.walkFit … 体に 合わせた 歩はばと つま先の 数（下の「体に 合わせる」）
//   顔（face.js を 先に 読みこむ。json に face（顔の 場所）が ある 人だけ）: H.pose(t, { face: '笑う' など（H.faces に 名前）, talk: 0〜1（口ぱく）, gaze: [x, y]（目線）, blink: false, faceSnap: true })
//     顔の 場所は sheetmodel.json の face に 書く（build.py が json へ 写す）。書き方は face.js の HERO_FACE.HERO と 同じ。H.useRenderer(renderer) で 描き直した 所だけ 送る
//   aim: 立って いる ときに 頭を むける 向き（rad。＋ で 本人の 左。むねも 少し。話す 相手を 見る ときなど）
//   jump: { p, w, run, lead } で 跳ぶ 形（p 0 立ち・1 ふみきり・2 いちばん 高い・3 着地・5 もどり、w まぜる 強さ、run 0 その場〜1 走りながら、lead 前へ 出す 足 'R'/'L'）。上下の 移動は obj.position.y で
//   sit: 1 で すわる（ももを 前へ、すねを 下へ、足の うらは 地面に 平ら）。H.seat が その ときの 座面の 高さ（m。いすや ベンチを ここに 合わせる）
//   H.eye … 目の 高さ（m。顔の 場所から）。ゲームで 大きさを 変えたら かける
//   足首の 位置は すねの 形から はかる。ずれて いたら RIG(THREE, url, { ankle: [y, z] })（すねの 関節＝ひざ から 見た m）で 決める
// 動きの 設定（下の RIG.MOTION）: 共通の「きほん」← 性格の ひな形（type）← その人だけの 数、の 順に 重ねる。書いて いない 所は きほんの まま
//   RIG(THREE, url, { motion: { type: 'elder', walk: { arm: .8 } } })、あとから H.setMotion({...})。その人の 設定は models/motions.json
//   H.stride … [歩き, 走り] 足が すべらない 進む 長さ（m／位相 1 rad。設定に 合わせて はかり直す）。H.pace … [歩き, 走り] の 速さ（m/秒）。位相は 進んだ 道のり ÷ stride で 進める。H.jump … { v0, g }（跳ぶ 初めの 速さと 重力）
//   すその 短い 上着の 人は { skirtLegs: false }（すね・足で すそを おさない。sheetmodel.json の rig に 書く）
// 向き: 人は +z を向く。足の裏が y=0。
// 歩き・走り・立ち（待機）は 見本の 主人公（games/07-touge-juku/hero.js）と 同じ 作り（走りの うで・前かがみ・歩はばは、2026-12-26 に こちらだけ 組み直した。見本は 前の まま）。作り方は .claude/skills/natural-motion/（実例は reference/run.md と reference/walk.md）
window.RIG = async (THREE, url, opt = {}) => {
  const base = url.replace(/[^/]*$/, ''), J = await (await fetch(url)).json();
  const img = await new Promise((ok, ng) => { const im = new Image(); im.onload = () => ok(im); im.onerror = ng; im.src = base + J.texture; });
  const k = opt.pixel || 1, cv = document.createElement('canvas'); cv.width = Math.round(img.width / k); cv.height = Math.round(img.height / k);
  cv.getContext('2d').drawImage(img, 0, 0, cv.width, cv.height);
  const tex = new THREE.CanvasTexture(cv); tex.colorSpace = THREE.SRGBColorSpace; tex.magFilter = k > 1 ? THREE.NearestFilter : THREE.LinearFilter; tex.minFilter = THREE.LinearFilter; tex.generateMipmaps = false;
  // 顔（表情）: face.js が 読みこまれて いて、顔の 場所が あれば、テクスチャの 目・まゆ・口を 動かす（見本の 主人公 hero.js と 同じ）
  const FC = opt.face === false ? null : opt.face || J.face, F = window.HERO_FACE && FC ? HERO_FACE(img, FC) : null, fTex = F && new THREE.Texture(F.canvas), v2 = new THREE.Vector2(); let rend = opt.renderer || null;
  function faceUp() { const [x, y, w, h] = F.box; cv.getContext('2d').drawImage(F.canvas, x / k, y / k, w / k, h / k);
    if (rend && k === 1) rend.copyTextureToTexture(v2.set(x, cv.height - y - h), fTex, tex); else tex.needsUpdate = true; }
  const material = new THREE.MeshBasicMaterial({ map: tex, side: THREE.FrontSide });
  const obj = new THREE.Group(), hips = new THREE.Group(); hips.position.fromArray(J.root); obj.add(hips);
  const parts = { root: hips }, meshes = [];
  for (const p of J.parts) { const g = new THREE.Group(); g.position.fromArray(p.at); parts[p.name] = g; }
  for (const p of J.parts) {
    (parts[p.parent] || hips).add(parts[p.name]);
    const geo = new THREE.BufferGeometry(); geo.setAttribute('position', new THREE.Float32BufferAttribute(p.pos, 3)); geo.setAttribute('uv', new THREE.Float32BufferAttribute(p.uv, 2)); geo.computeVertexNormals();
    geo.userData.view = p.view;
    const m = new THREE.Mesh(geo, material); m.name = p.name; m.castShadow = true; parts[p.name].add(m); meshes.push(m);
  }
  const P = parts, S = Math.sin, C = Math.cos;
  // 立ち姿: 3 面図は ふつう A 字なので、うでを 体へ 寄せる（肩→ひじが 下から 0.25 rad に なるまで）
  const down = n => { const f = P['fore' + n]; return f ? Math.max(0, Math.atan2(Math.abs(f.position.x), -f.position.y) - .25) : 0; };
  const REST = { upperR: [0, 0, down('R')], upperL: [0, 0, -down('L')], foreR: [-.12, 0, .05], foreL: [-.12, 0, -.05], handR: [0, 0, -.08], handL: [0, 0, .08] };
  const set = (n, x = 0, y = 0, z = 0) => { if (!P[n]) return; const r = REST[n] || [0, 0, 0]; P[n].rotation.set(r[0] + x, r[1] + y, r[2] + z); };
  const hip0 = hips.position.y, L = (a, b, k) => a + (b - a) * k;
  // うでを 骨の 向きから 回す: 図は A 字で、上うでも 前うでも 休みの 形で 斜め 外（20〜40°）を 向いて いる。その まま 体の 横の 軸で ひじを 曲げると、前うでが 外へ 開いた まま 前へ 出る。
  //   そこで、いったん 真下へ のばした 形に そろえ、そこで ひじを 曲げ（−x の まわり）、上うでを ひねり（inn: 手を 体の 中心へ）、わきを 開き（out）、前へ ふる（s）。put に わたす 角度（休みの 形からの 足し分）で 返す
  const DOWN = new THREE.Vector3(0, -1, 0), AX = new THREE.Vector3(1, 0, 0), AY = new THREE.Vector3(0, 1, 0), AZ = new THREE.Vector3(0, 0, 1), bone = {}, qA = new THREE.Quaternion(), qB = new THREE.Quaternion(), eA = new THREE.Euler();
  for (const n of ['R', 'L']) { const f = P['fore' + n], h = P['hand' + n]; if (!P['upper' + n] || !f) continue; const u = f.position.clone().normalize(), w = h ? h.position.clone().normalize() : u;
    bone[n] = { up: new THREE.Quaternion().setFromUnitVectors(u, DOWN), fo: new THREE.Quaternion().setFromUnitVectors(w, DOWN), sg: n === 'R' ? 1 : -1 }; }
  const less = (n, q) => { const r = REST[n]; eA.setFromQuaternion(q, 'XYZ'); return [eA.x - r[0], eA.y - r[1], eA.z - r[2]]; };
  function armAt(n, s, e, inn, out) { const b = bone[n]; if (!b) return null;
    qA.setFromAxisAngle(AX, -s).multiply(qB.setFromAxisAngle(AZ, -b.sg * out)).multiply(qB.setFromAxisAngle(AY, b.sg * inn)).multiply(b.up); const u = less('upper' + n, qA);
    qA.copy(b.up).invert().multiply(qB.setFromAxisAngle(AX, -e)).multiply(b.fo); return [u, less('fore' + n, qA)]; }

  // ---- 動きの 設定 ----
  let mo = RIG.MOTION.merge(null), quiet = false; const DEG = Math.PI / 180, hump = (c, a, b) => { c = ((c % 1) + 1) % 1; return c > a && c < b ? S(Math.PI * (c - a) / (b - a)) ** 2 : 0; };
  // 足の 1 行（もも a・ひざ k・足首 f）に 設定を かける。step 歩はば、lift うかせた 足を 高く、bounce 体重を 受ける ひざの 曲げ。足首は 足の うらの 角度が 変わらない ように 直す
  function tune(m, a, k, f, up, down) { const a1 = a * m.step + .3 * (m.lift - 1) * up, k1 = Math.max(0, k * (1 + .4 * (m.lift - 1) * up) * (1 + .7 * (m.bounce - 1) * down)); return [a1, k1, f + (a1 - a) - (k1 - k)]; }

  // ---- 走る: キーの 形を なめらかに つないだ 1 周（2 歩）----
  // 走りの 4 つの 形（接地 → 沈み込み → けり出し → 空中）を 右足の キーに し、左足は 半周 ずらして 同じ 物を 使う。
  // c は 右足の 周期（0＝右足が 地面に つく、.5＝左足が つく）。[c, もも（前へ ＋）, ひざ（曲げ ＋）, 足首（つま先を 下へ ＋）]
  // 地面に ついて いる あいだの 足首は「足の うらの 地面に 対する 角度 g」から 決めた（足首 ＝ もも − ひざ ＋ g）。g＝0 で 足の うらが 平ら
  // ももの 角度は まっすぐ 立った 向きから（腰の かたむきは 含まない。関節へは legs と pose で 腰の かたむきを 足して わたす）
  const RUN_LEG = [
    [0.00, .42, .22, .15],     // 接地: 足は 腰の 少し 前。ひざは ほぼ のびる。つま先を 少し 上げて 足の うら全体で つく（g −.05）
    [0.06, .23, .60, -.37],    // 沈み込み: ひざで 体重を 受けとめる。足の うらは 平ら（g 0）
    [0.13, -.16, .48, -.52],   // 足は 腰の 真下を こえて うしろへ。かかとが 上がりはじめる（g .12）
    [0.22, -.68, .10, .07],    // けり出し: 足を うしろへ のばし きり、つま先で 地面を 押す（g .85）。足・腰・背中が 1 本の 線に なる
    [0.32, -.58, 1.24, .34],   // 空中: かかとが 上がる。つま先は まだ のびて いる
    [0.45, -.02, 2.22, -.10],  // かかとを おしりへ たたみ、ひざから 前へ 運ぶ。つま先を 上げて 地面を こすらない
    [0.60, .72, 2.04, -.32],   // ひざを 前へ 高く（もう 片方の 足が 地面に ついて いる あいだは、すねを たたんだ まま）
    [0.71, 1.08, 1.70, -.30],  // ひざが いちばん 高い（けり出しと 同じ とき）
    [0.81, 1.00, 1.08, -.16],  // 空中で すねを 前へ ひらく。つま先を 上げる
    [0.91, .68, .38, .16]];    // 足を 前へ のばし、ももを 少し 引いて 着地に そなえる（g −.12）
  // 走りの 右うで: [c, 上うで（胴に 対して 前へ ＋）, ひじの 曲げ, 手を 体の 中心へ よせる（上うでの ひねり）, わきの 開き]。左うでは 半周 ずらす
  //   胴が 前へ 19° かたむくと、うでは その ぶん うしろを 向く。まっすぐ 立った 向きでは「上うで − 19°」（前へ 28°・うしろへ 62°）、前うでは「上うで ＋ ひじ − 19°」
  //   ひじは 前と うしろの はしで 深く、わき腹の 横を 通る ときに 少し ほどける。前では こぶしが むねの 高さ、うしろでは 手が 腰の 横（前うでが 真下へ ぶら下がらない）
  const RUN_ARM = [
    [0.00, .10, 1.56, .22, .13],    // 右足が つく: ひじを たたんだ まま、わき腹の 横を 前へ
    [0.12, .56, 1.70, .30, .13],
    [0.25, .82, 1.84, .36, .14],    // 前へ ふり きる（右足の けり出し・左ひざが いちばん 高い ときと 同じ）
    [0.37, .66, 1.76, .33, .13],
    [0.50, .10, 1.50, .20, .13],    // 左足が つく: 下へ 打つ。ひじが いちばん ほどける
    [0.62, -.46, 1.46, .08, .25],
    [0.75, -.76, 1.62, .06, .32],   // ひじを うしろへ 高く 引き きる
    [0.88, -.50, 1.66, .10, .25]];
  const TOE = .22, BOUNCE = .021 * hip0 / .49;   // 右足が 地面に ついて いるのは c 0〜.22。空中で 腰が 上がる ぶん（m。腰の 高さ .49 m の 人で 2.1 cm）
  // 周期の キーを なめらかに つなぐ（Catmull-Rom）。K の 各行 [c, 値…] の j 番めの 値
  function cyc(K, c, j) {
    const n = K.length; c = ((c % 1) + 1) % 1; let i = n - 1; for (let k = 0; k < n; k++) if (K[k][0] <= c) i = k;
    const at = k => K[((k % n) + n) % n], tk = k => at(k)[0] + Math.floor(k / n), v = k => at(k)[j];
    const t0 = tk(i), t1 = tk(i + 1), h = t1 - t0, u = (c - t0) / h, m0 = (v(i + 1) - v(i - 1)) / (t1 - tk(i - 1)) * h, m1 = (v(i + 2) - v(i)) / (tk(i + 2) - t0) * h;
    const u2 = u * u, u3 = u2 * u; return (2 * u3 - 3 * u2 + 1) * v(i) + (u3 - 2 * u2 + u) * m0 + (-2 * u3 + 3 * u2) * v(i + 1) + (u3 - u2) * m1; }
  const TAU = Math.PI * 2, cw = x => Math.cos(TAU * x);
  function runPose(c) {   // 走りの 関節の 角度（休みの 形からの 足し分）と 腰の ゆれ
    const r = { aR: cyc(RUN_LEG, c, 1), kR: cyc(RUN_LEG, c, 2), fR: cyc(RUN_LEG, c, 3), aL: cyc(RUN_LEG, c + .5, 1), kL: cyc(RUN_LEG, c + .5, 2), fL: cyc(RUN_LEG, c + .5, 3) };
    const m = mo.run; for (const [n, d] of [['R', 0], ['L', .5]]) [r['a' + n], r['k' + n], r['f' + n]] = tune(m, r['a' + n], r['k' + n], r['f' + n], hump(c + d, .25, .95), hump(c + d, 0, .22));
    r.roll = -.04 * cw(c - .11); r.hx = -.012 * cw(c - .11);   // 地面に ついた 足の ほうへ 体重を のせ、うかせた 足の がわの 腰が 少し 下がる
    r.hyaw = .10 * cw(c - .77);                                 // 腰は 前へ 出す 足の がわが 前へ
    r.tyaw = -.18 * cw(c - .78);                                // むねは 腰と 逆に ひねる（前へ ふる うでの 肩が 前へ 出る）
    // 前かがみ: 腰から 7° かたむけ、背中は 合わせて 19°（腰を まっすぐの まま むねだけ かたむけると、くの字に 折れて 見える）。沈み込みで 少し 深く
    r.pitch = .12; r.lean = .33 + .03 * cw(2 * (c - .07));
    for (const [S, d] of [['R', 0], ['L', .5]]) { const v = j => cyc(RUN_ARM, c + d, j); r['s' + S] = .08 + (v(1) - .08) * m.arm; r['e' + S] = v(2); r['in' + S] = v(3); r['out' + S] = v(4); }
    r.roll *= m.sway; r.hx *= m.sway; r.hyaw *= m.twist; r.tyaw *= m.twist; r.lean += m.lean * DEG;
    return r; }
  // 足首: すねの メッシュの うち 足の 部分（足首より 下）を、足首を 軸に 曲げる。頂点を 直接 動かす（光を 使わない 材質なので 法線は 要らない）
  //   足首の 高さは すねの 長さの 21%（足の うらから）。前後は、その 少し 上（すねの 長さの 30〜45%）の 輪の 前と うしろの まん中（見本の 主人公で はかった 割合）
  const sm = (a, b, x) => { const u = Math.max(0, Math.min(1, (x - a) / (b - a))); return u * u * (3 - 2 * u); }, ankle = {};
  for (const n of ['shinR', 'shinL']) { const me = meshes.find(m => m.name === n); if (!me) continue;
    const a = me.geometry.attributes.position, p0 = a.array.slice(), w = new Float32Array(a.count), sole = [];
    let y0 = 1e9; for (let i = 0; i < a.count; i++) y0 = Math.min(y0, p0[i * 3 + 1]);
    const Ls = -y0, kk = Ls / .267; let zl = 1e9, zh = -1e9;   // Ls: すねの 長さ（ひざから 足の うらまで）。kk: 見本（.267 m）との 比
    for (let i = 0; i < a.count; i++) { const h = p0[i * 3 + 1] - y0; if (h > .3 * Ls && h < .45 * Ls) { zl = Math.min(zl, p0[i * 3 + 2]); zh = Math.max(zh, p0[i * 3 + 2]); } }
    const ank = opt.ankle || [y0 + .21 * Ls, zl < zh ? (zl + zh) / 2 : 0];
    for (let i = 0; i < a.count; i++) { const y = p0[i * 3 + 1]; w[i] = sm(ank[0] + .045 * kk, ank[0] - .005 * kk, y); if (y < ank[0] + .03 * kk) sole.push(i); }   // 足首の 上 5 cm で すねから 足へ なめらかに うつる
    let ax = 0, nx = 0; for (let i = 0; i < a.count; i++) if (p0[i * 3 + 1] < ank[0] - .005 * kk) { ax += p0[i * 3]; nx++; }
    ankle[n] = { a, p0, w, sole, ank, kk, ax: nx ? ax / nx : 0, q: new THREE.Quaternion(0, 0, 0, 0) }; }   // ax: 足の まん中の 横の 位置（回す 軸を 通す）
  // th: つま先を 下へ（＋）。q を わたすと、足首で その 向きに 回す（立ちで 使う: 腰や ももを 回しても 足の うらを 地面に 平らに、向きを 変えずに 保つ）
  const X1 = new THREE.Vector3(1, 0, 0), qT = new THREE.Quaternion(), mR = new THREE.Matrix4();
  function bendAnkle(n, th, q) { const A = ankle[n]; if (!A) return; if (!q) q = qT.setFromAxisAngle(X1, th); if (Math.abs(A.q.dot(q)) > 1 - 1e-10) return; A.q.copy(q);
    const e = mR.makeRotationFromQuaternion(q).elements, r = A.a.array, p0 = A.p0, [ay, az] = A.ank;
    for (let i = 0; i < A.w.length; i++) { const w = A.w[i], j = i * 3; if (!w) continue; const x = p0[j] - A.ax, y = p0[j + 1] - ay, z = p0[j + 2] - az;
      r[j] = L(p0[j], e[0] * x + e[4] * y + e[8] * z + A.ax, w); r[j + 1] = L(p0[j + 1], e[1] * x + e[5] * y + e[9] * z + ay, w); r[j + 2] = L(p0[j + 2], e[2] * x + e[6] * y + e[10] * z + az, w); }
    A.a.needsUpdate = true; }
  // 足の うらの いちばん 低い 点の 高さ（腰の 高さを 0 と した とき）。腰から すねまでの 今の 向きと 足首の 曲げで はかる
  const mH = new THREE.Matrix4(), canGround = !!(ankle.shinR && ankle.shinL && P.thighR && P.thighL);
  function footLow(n) { const A = ankle['shin' + n], sh = P['shin' + n]; mH.identity();
    for (let o = sh; o && o !== obj; o = o.parent) { o.updateMatrix(); mH.premultiply(o.matrix); }   // すね → … → 腰 の 順に かける（間に 関節が あっても よい）
    const e = mH.elements, r = A.a.array; let m = 1e9;
    for (const j of A.sole) { const y = e[1] * r[j * 3] + e[5] * r[j * 3 + 1] + e[9] * r[j * 3 + 2] + e[13]; if (y < m) m = y; }
    return m; }
  // 地面に ついた 足が ちょうど 地面に のる 腰の 高さ（両足の うち 低い ほうが 地面に つく）。腰の 横の ずれ・回りは 今の まま、高さだけ 0 に して はかる
  function ground() { if (!canGround) return hip0; const y = hips.position.y; hips.position.y = 0; const g = -Math.min(footLow('R'), footLow('L')); hips.position.y = y; return g; }
  const g0 = ground();   // 立った 形での 値（hip0 と ほぼ 同じ。差を 消すのに 使う）
  const legs = (r, fR, fL) => { hips.position.set(r.hx, 0, 0); hips.rotation.set(r.pitch || 0, r.hyaw, r.roll); P.thighR.rotation.set(-r.aR - (r.pitch || 0), 0, 0); P.thighL.rotation.set(-r.aL - (r.pitch || 0), 0, 0);
    if (P.shinR) P.shinR.rotation.set(r.kR, 0, 0); if (P.shinL) P.shinL.rotation.set(r.kL, 0, 0); bendAnkle('shinR', fR); bendAnkle('shinL', fL); };

  // 腰の 高さの 表: その形で 地面に ついている 足の うらが ちょうど 地面に のる 高さ。空中は 放物線で つなぐ
  const RUN_N = 120, hipRun = new Float32Array(RUN_N).fill(hip0);
  function fitRun() { if (!canGround) return; const low = [[], []];
    for (let i = 0; i < RUN_N; i++) { const r = runPose(i / RUN_N); legs(r, r.fR, r.fL); low[0][i] = -footLow('R'); low[1][i] = -footLow('L'); }
    const I = c => Math.round(c * RUN_N) % RUN_N;
    for (const [k, c0] of [[0, 0], [1, .5]]) { const a = I(c0), b = I(c0 + TOE), e = I(c0 + .5);
      for (let i = a; i !== b; i = (i + 1) % RUN_N) hipRun[i] = low[k][i];   // 地面に ついて いる あいだ
      const y0 = low[k][b], y1 = low[1 - k][e], n = (e - b + RUN_N) % RUN_N;
      for (let s = 0; s <= n; s++) { const u = s / n; hipRun[(b + s) % RUN_N] = L(y0, y1, u) + 4 * BOUNCE * mo.run.bounce * u * (1 - u); } }   // 空中
    for (let pass = 0; pass < 3; pass++) { const c = hipRun.slice(); for (let i = 0; i < RUN_N; i++) hipRun[i] = (c[(i + RUN_N - 1) % RUN_N] + 2 * c[i] + c[(i + 1) % RUN_N]) / 4; } }   // かどを ならす
  fitRun();
  const tab = T => c => { const x = (((c % 1) + 1) % 1) * RUN_N, i = Math.floor(x), f = x - i; return L(T[i % RUN_N], T[(i + 1) % RUN_N], f); };
  const hipAt = tab(hipRun);

  // ---- 歩く: キーの 形を なめらかに つないだ 1 周（2 歩）----
  // 1 歩の 形（接地 → 沈み込み → 通過 → けり出し）を 右足の キーに し、左足は 半周 ずらす。c は 走りと 同じ（0＝右の かかとが つく）。
  // 右足が 地面に ついて いるのは c 0〜.62 ほど。両足が つくのは 0〜.12 と .5〜.62。空中は ない ので、腰の 高さは 毎コマ 足から 出す（ground）
  // [c, もも（前へ ＋）, ひざ（曲げ ＋）, 足の うらの 地面に 対する 角度 g（つま先を 下へ ＋）]。足首の 曲げは そこから 出す（足首 ＝ もも − ひざ ＋ g）。
  // g で 書くのは、足（ブーツ）が 脚に くらべて 大きい 人でも、うかせた 足の つま先が 地面に ささらない ように。両足が つく ときは、前の かかとと うしろの つま先が 同じ 高さに なるように 決めた
  const WALK_LEG = [
    [0.00, .58, .07, -.34],    // 接地: 足を 前へ のばし、かかとから つく。つま先は 上がって いる。腰が いちばん 低い
    [0.06, .49, .32, -.05],    // 沈み込み: ひざを 曲げて 体重を 受けとめ、足の うらを 地面へ おろす
    [0.12, .39, .36, .00],     // 足の うら全体が つく。うしろの 足が はなれる
    [0.22, .18, .18, .00],     // 腰が 足の 上へ のぼる
    [0.30, .02, .03, .00],     // 通過: 足が のびて、もう 片方の 足が 横を 通る。腰が いちばん 高い
    [0.40, -.17, .10, .08],    // 足が うしろへ。かかとが 少し 上がる
    [0.50, -.36, .44, .40],    // もう 片方の 足が かかとから つく。こちらは ひざを 曲げ、つま先で 地面を 押す
    [0.56, -.34, .70, .72],
    [0.62, -.18, .96, .70],    // つま先が はなれる
    [0.70, .14, 1.16, .18],    // ひざを 曲げて 足を 前へ 運ぶ。足の うらは ほぼ 平らで、地面を こすらない（2 cm 以上 はなす）
    [0.80, .48, .92, .05],     // ももを 前へ
    [0.90, .61, .38, -.16],    // すねを 前へ のばし、つま先を 上げる
    [0.95, .59, .14, -.32]];   // 着地に そなえる
  const SC = hip0 / .49;   // 腰の 横の ゆれは 体の 大きさに 合わせる（見本は 腰の 高さ .49 m）
  // 体に 合わせる 2 つの 数（下で 決める）。WS: 歩はば（ももの 角度に かける）。WD: けり出す 足の つま先を 立てる 角度から 引く 量（c .41〜.65 の 山形）
  let WS = 1, WD = 0; const toeOff = c => { const x = ((c % 1) + 1) % 1 - .53; return Math.abs(x) < .12 ? C(Math.PI * x / .24) : 0; };
  function walkPose(c, ef = 1) {   // 歩きの 関節の 角度（休みの 形からの 足し分）と 腰の ゆれ。ef: 速さに よる 上半身の ゆれの 大きさ（1＝全力の 歩き）
    const r = { aR: WS * cyc(WALK_LEG, c, 1), kR: cyc(WALK_LEG, c, 2), aL: WS * cyc(WALK_LEG, c + .5, 1), kL: cyc(WALK_LEG, c + .5, 2) };
    r.gR = cyc(WALK_LEG, c, 3) - WD * toeOff(c); r.gL = cyc(WALK_LEG, c + .5, 3) - WD * toeOff(c + .5); r.fR = r.aR - r.kR + r.gR; r.fL = r.aL - r.kL + r.gL;   // 足首
    const m = mo.walk; for (const [n, d] of [['R', 0], ['L', .5]]) [r['a' + n], r['k' + n], r['f' + n]] = tune(m, r['a' + n], r['k' + n], r['f' + n], hump(c + d, .6, 1), hump(c + d, 0, .3));
    r.hx = -.014 * SC * cw(c - .27); r.roll = -.035 * cw(c - .22);   // 地面に ついた 足の 上へ 体重を うつし、うかせた 足の がわの 腰が 少し 下がる（歩きは 走りより 大きく よせる）
    // 腰と むねの ひねりは 小さく（腰 ±1.7°、むね ±2°。持ち主に「歩く スピードに しては 体が ねじれすぎ」と 言われ、±4°・±5° から 下げた）。ゆっくり ほど 小さく
    r.hyaw = .03 * ef * cw(c - .97);   // 腰は 前へ 出す 足の がわが 前へ（かかとが つく ときに いちばん 前）
    r.tyaw = -.035 * ef * cw(c - .99); r.lean = .07 + .015 * cw(2 * (c - .06));   // むねは 腰と 逆に ひねる。前かがみ 4°、体重を 受ける ときに 少し 深く
    // うで: 足と 逆に、小さく ふる（ゆっくり ほど 小さく）。ひじは 少し 曲げ、前へ ふる ときに 深く 曲げる。足より 少し おくれる
    for (const [S, d] of [['R', 0], ['L', .5]]) { const f = cw(c - .53 - d) * ef * m.arm;   // f＝1 で いちばん 前、−1 で いちばん うしろ
      r['s' + S] = .25 * f + .01; r['e' + S] = .28 + .14 * f; r['in' + S] = .05 * Math.max(0, f); }
    r.roll *= m.sway; r.hx *= m.sway; r.hyaw *= m.twist; r.tyaw *= m.twist; r.lean += m.lean * DEG;
    return r; }
  // 体に 合わせる: かかとが つく とき（c 0）に、前の 足の かかとと うしろの 足の つま先が 両方 地面に つくように する。
  //   キーは 見本の 主人公（かかとが 足首の うしろへ 7 cm 出た ブーツ）で 決めた ので、かかとの 短い 足では 前の 足が 地面に とどかず、着地が おくれる。
  //   そのときは うしろの 足の つま先を 立てる 角度を へらし（WD）、腰が 下がりすぎる（上下が 腰の 高さの 5.5% を こえる）なら 歩はばも せまく する（WS）。
  //   見本の 主人公では 何も 変えない（WS 1・WD 0）。決めた 値は H.walkFit。RIG(THREE, url, { walkFit: [WS, WD] }) で 決めても よい
  const gap = (s, d) => { WS = s; WD = d; const r = walkPose(0); legs(r, r.fR, r.fL); return footLow('R') - footLow('L'); };   // 前の 足が うしろの 足より 高い ぶん
  const bobOf = () => { let lo = 1e9, hi = -1e9; for (let i = 0; i < 24; i++) { const r = walkPose(i / 48); legs(r, r.fR, r.fL); const g = ground(); lo = Math.min(lo, g); hi = Math.max(hi, g); } return hi - lo; };
  //   歩はば（WS）は きほんの 動きで 1 回だけ 決める（設定の step は その 上に かかる）。設定を 変えて 足が とどかなく なったら、つま先の 角度（WD）だけ 決め直す
  let fit0 = null;
  function fitWalk() { const my = mo; if (!fit0) { mo = RIG.MOTION.merge(null);
      if (opt.walkFit) [WS, WD] = opt.walkFit;
      else if (canGround && gap(1, 0) > .01) { let best = null;
        for (const s of [1, .9, .8, .7, .6]) { let a = 0, b = .8; for (let i = 0; i < 16; i++) { const m = (a + b) / 2; if (gap(s, m) > .005) a = m; else b = m; }
          const d = (a + b) / 2; gap(s, d); const bob = bobOf(); if (!best || bob < best.bob) best = { s, d, bob }; if (bob < .055 * hip0) { best = { s, d, bob }; break; } }
        WS = best.s; WD = best.d; }
      else { WS = 1; WD = 0; }
      fit0 = [WS, WD]; mo = my; }
    [WS, WD] = fit0; if (canGround && !opt.walkFit && gap(WS, WD) > .012) { const s = WS; let a = WD, b = .8; for (let i = 0; i < 16; i++) { const m = (a + b) / 2; if (gap(s, m) > .005) a = m; else b = m; } WS = s; WD = (a + b) / 2; }
    if (canGround) for (let i = 0; i < RUN_N; i++) { const r = walkPose(i / RUN_N); legs(r, r.fR, r.fL); hipWalk[i] = ground(); } }   // 確かめ用と、頭の うなずき用
  const hipWalk = new Float32Array(RUN_N).fill(hip0); fitWalk();
  const walkAt = tab(hipWalk);
  hips.position.set(0, hip0, 0); hips.rotation.set(0, 0, 0); for (const n of ['thighR', 'thighL', 'shinR', 'shinL']) if (P[n]) P[n].rotation.set(0, 0, 0); bendAnkle('shinR', 0); bendAnkle('shinL', 0);

  // ---- 立つ（待機）: 体重を 片足に のせ、数秒ごとに ゆっくり 反対の 足へ うつす。息を し、ときどき ゆっくり 見まわす（見本の 主人公 hero.js と 同じ 作り）----
  // どれも 時間 t だけで 決まる。いつ 何を するかは、t を 区切った 区間ごとの 乱数で 決める（決まった 周期で ずっと ゆれると 機械に 見える）
  const rnd = i => { const x = S(i * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x); };   // 0〜1 の 乱数（i で 決まる）
  const ease = u => { u = Math.max(0, Math.min(1, u)); return u * u * u * (u * (u * 6 - 15) + 10); };   // 動き出しと 止まりが ゆっくり
  // 予定: 区間 i は (i ± 1/4) × span 秒に 始まり、そこから d 秒で 前の 値 val(i − 1) から val(i) へ うつる。あとは 止まって いる
  const segAt = (t, span, seed) => { const st = i => (i + .5 * (rnd(i * 7.3 + seed) - .5)) * span; let i = Math.floor(t / span) + 1; while (st(i) > t) i--; return [i, st(i)]; };   // 今の 区間と、その 始まりの 時刻
  function plan(t, span, d, val, seed) { const [i, s] = segAt(t, span, seed); return L(val(i - 1), val(i), ease((t - s) / d)); }
  const IDLE = { span: 6.5, shift: 1.7, hx: .022 * SC, roll: .05, yaw: .045, heel: 0, look: 4.2, turn: 1.1, breath: 3.6 };   // 体重を うつす 間（秒）と かかる 秒、腰を よせる 長さ（m）・かたむき・ひねり（rad）、休める 足の かかとの 上げ（rad）、見まわす 間と かかる 秒、息の 周期
  const wVal = i => (i & 1 ? 1 : -1) * (rnd(i * 3.1 + 1) < .2 ? .3 : .65 + .35 * rnd(i * 5.7 + 2));   // 体重（＋ 右足、− 左足）。左右 かわりばんこ。ときどき 両足に 近い
  const yawVal = i => rnd(i * 2.3 + 5) < .45 ? .08 * (rnd(i * 4.1 + 6) - .5) : (rnd(i * 6.7 + 7) < .5 ? -1 : 1) * (.25 + .35 * rnd(i * 8.9 + 8));   // 見る 向き（半分 ちかくは 前へ もどる）
  const pitchVal = i => .1 * (rnd(i * 9.7 + 9) - .4);
  const breath = t => { const u = ((t / IDLE.breath) % 1 + 1) % 1; return u < .4 ? ease(u / .4) : 1 - ease((u - .4) / .6); };   // 0〜1。吸う（4 割）→ はく（6 割）
  // 足を 地面の 同じ 所に 置いた まま 腰を 動かす: もも（前後 a・横 z）と ひざ k を、足の 目じるしの 点が ねらいの 所に 来るように 決める（ニュートン法。点は 本物の 頂点から）
  const vP = new THREE.Vector3(), vQ = new THREE.Vector3(), mF = new THREE.Matrix4(), qG = new THREE.Quaternion(), qI = new THREE.Quaternion(), qW = new THREE.Quaternion();
  const chain = n => { mF.identity(); for (let o = P['shin' + n]; o && o !== obj; o = o.parent) { o.updateMatrix(); mF.premultiply(o.matrix); } return mF; };   // すねから 人の 根もとまでの 回りと 位置
  const mk = {};   // 目じるし（すねの 中、足首を 曲げる 前）: mid＝足の 部分の 頂点の まん中、toe＝足の うらの いちばん 前
  if (canGround) for (const n of ['R', 'L']) { const A = ankle['shin' + n], p = A.p0, yb = A.ank[0] - .005 * A.kk; let sx = 0, sy = 0, sz = 0, c = 0, lo = 1e9, toe = null;
    for (let i = 0; i < p.length; i += 3) if (p[i + 1] < yb) { sx += p[i]; sy += p[i + 1]; sz += p[i + 2]; c++; lo = Math.min(lo, p[i + 1]); }
    for (let i = 0; i < p.length; i += 3) if (p[i + 1] < lo + .02 * A.kk && (!toe || p[i + 2] > toe[2])) toe = [p[i], p[i + 1], p[i + 2]];
    mk[n] = { mid: [sx / c, sy / c, sz / c], toe }; }
  function legAt(n, a, z, k, g, m) {   // その 角度での 目じるしの 位置（腰の 高さを 0 と して）。hips は 呼ぶ 前に 置いて おく
    // ももは 腰の ひねりを もどす（ひざが 前を 向く）。足は 地面に 対して つま先を g だけ 下げ、横の かたむき・向きは 立った 形の まま（footFlat）
    const A = ankle['shin' + n]; P['thigh' + n].rotation.set(-a, -hips.rotation.y, z); P['shin' + n].rotation.set(k, 0, 0);
    vP.set(A.ax, A.ank[0], A.ank[1]).applyMatrix4(chain(n));
    const c = C(g), s = S(g), y = m[1] - A.ank[0], w = m[2] - A.ank[1]; return vP.add(vQ.set(m[0] - A.ax, y * c - w * s, y * s + w * c)); }
  function footFlat(n, g, out) { return out.setFromRotationMatrix(chain(n)).invert().multiply(qG.setFromAxisAngle(X1, g)); }   // 足首の 回り: 足が 地面に 対して つま先を g だけ 下げ、横の かたむきも ひねりも ない 向きに なる ように
  function linSolve(A, b) { const n = b.length, M = A.map((r, i) => [...r, b[i]]);   // 小さな 連立方程式（ガウスの 消去法）
    for (let c = 0; c < n; c++) { let p = c; for (let r = c + 1; r < n; r++) if (Math.abs(M[r][c]) > Math.abs(M[p][c])) p = r; [M[c], M[p]] = [M[p], M[c]];
      for (let r = c + 1; r < n; r++) { const f = M[r][c] / M[c][c]; for (let k = c; k <= n; k++) M[r][k] -= f * M[c][k]; } }
    const x = Array(n).fill(0); for (let r = n - 1; r >= 0; r--) { let s = M[r][n]; for (let k = r + 1; k < n; k++) s -= M[r][k] * x[k]; x[r] = s / M[r][r]; } return x; }
  function solve(fn, x, tgt, lo, hi, it = 4) {   // fn(x) → 位置の 配列。x を 動かして tgt に 合わせる（未知数と 式の 数が 同じ）。lo・hi は x の 範囲
    for (let r = 0; r < it; r++) { const f0 = fn(x), e = f0.map((v, i) => tgt[i] - v), J = f0.map(() => []);
      for (let j = 0; j < x.length; j++) { const x1 = x.slice(); x1[j] += 1e-4; const f1 = fn(x1); for (let i = 0; i < f0.length; i++) J[i][j] = (f1[i] - f0[i]) / 1e-4; }
      const d = linSolve(J, e); for (let j = 0; j < x.length; j++) if (isFinite(d[j])) x[j] = Math.max(lo[j], Math.min(hi[j], x[j] + d[j])); }
    return x; }
  const home = {}; let sole0 = 0;
  if (canGround) { hips.position.set(0, 0, 0);
    for (const n of ['R', 'L']) home[n] = { mid: legAt(n, 0, 0, 0, 0, mk[n].mid).clone(), toe: legAt(n, 0, 0, 0, 0, mk[n].toe).clone() };   // 立った 形での 足の 置き場所
    for (const n of ['R', 'L']) { P['thigh' + n].rotation.set(0, 0, 0); P['shin' + n].rotation.set(0, 0, 0); }
    sole0 = footLow('R'); hips.position.set(0, hip0, 0); }   // 立った 形の 足の うらの 高さ（腰の 高さ 0 で）
  const KS = .02, legOut = { R: [0, 0, 0, 0], L: [0, 0, 0, 0] };   // KS: 体重を のせた 足の ひざ（ほぼ のばす）
  function idleLegs(w, hx, hyaw, roll) {   // 体重 w（＋ 右足、− 左足）。腰を 動かしても 両足が 立った 形と 同じ 所に ある ような [もも 前後, もも 横, ひざ, 足の うらの 角度]
    hips.position.set(hx, 0, 0); hips.rotation.set(0, hyaw, roll);
    const s = w >= 0 ? 'R' : 'L', f = w >= 0 ? 'L' : 'R', g = IDLE.heel * Math.abs(w), bend = (n, g) => bendAnkle('shin' + n, 0, footFlat(n, g, qI));
    // 体重を のせた 足: ひざは ほぼ のばし、足の うらは 平ら。足の まん中が 元の 所に 来る ように、ももを 前後・横へ 回す
    const hs = home[s].mid, xs = solve(x => { const p = legAt(s, x[0], x[1], KS, 0, mk[s].mid); return [p.x, p.z]; }, [0, 0], [hs.x, hs.z], [-.6, -.5], [.6, .5]);
    legAt(s, xs[0], xs[1], KS, 0, mk[s].mid); bend(s, 0); const ys = footLow(s);
    // 休める 足: つま先を 元の 所に 置いた まま、腰が 下がった ぶん ひざが 前へ 曲がる（ひざ k を 解く）。足の いちばん 低い 所が、体重を のせた 足と 同じ 高さに なる ように 2 回 合わせる
    const ht = home[f].toe; let ty = ys + ht.y - sole0, xf = [.1, 0, .2];
    for (let r = 0; r < 2; r++) { xf = solve(x => { const p = legAt(f, x[0], x[1], x[2], g, mk[f].toe); return [p.x, p.y, p.z]; }, xf, [ht.x, ty, ht.z], [-.6, -.5, KS], [.9, .5, 1.2]);
      legAt(f, xf[0], xf[1], xf[2], g, mk[f].toe); bend(f, g); ty += ys - footLow(f); }
    legOut[s] = [xs[0], xs[1], KS, 0]; legOut[f] = [xf[0], xf[1], xf[2], g]; return legOut; }
  function idle(t, amt, look, aim = 0, sit = 0) {   // 待機の 形を put で 置く（重み 1）。腰の 動きと 足の うらの 角度、目線を 返す。足の 形が はかれない 人と すわった 人は、上半身だけ。aim: 頭を その 向きへ
    const m = mo.idle; t *= m.pace; look *= m.look; const w = m.sway * plan(t, IDLE.span, IDLE.shift, wVal, 1) * amt, wl = m.sway * plan(t - .4, IDLE.span, IDLE.shift, wVal, 1) * amt;   // wl: 少し おくれて ついてくる 物（マント・かばん）用
    const sway = 1 + .25 * S(t * .83) + .15 * S(t * 1.31 + 2);   // 体重を のせた 足の 上での 小さな ゆれ。体重の 向きに かける（休める 足の がわへ 腰が 出ると、その 足が とどかない）
    const G = canGround && !sit ? 1 : 0, hx = -IDLE.hx * w * sway * G, roll = -IDLE.roll * w * G, hyaw = -IDLE.yaw * w * G;   // 腰は 体重を のせた 足の 上へ よせ、休める 足の がわが 下がって 少し 前へ 出る
    const lg = G ? idleLegs(w, hx, hyaw, roll) : null, b = breath(t) * amt * m.breath, lk = look * amt;
    const ly = plan(t, IDLE.look, IDLE.turn, yawVal, 2) * lk, lp = plan(t, IDLE.look, IDLE.turn, pitchVal, 2) * lk, ly2 = plan(t - .25, IDLE.look, IDLE.turn * 1.3, yawVal, 2) * lk;   // ly2: むねは 頭より おくれて 少しだけ ついてくる
    // 目は 頭より 先に 動く（少し 先の 向きとの 差）。ほかに 小さく 目を 動かす。大きく ふり向く ときは まばたき
    const lead = plan(t + .3, IDLE.look, IDLE.turn, yawVal, 2) * lk - ly, [li, ls] = segAt(t, IDLE.look, 2);
    const gaze = [Math.max(-1, Math.min(1, lead * 2.4)) + .2 * lk * plan(t, 1.9, .05, i => rnd(i * 3.9 + 31) - .5, 3), .12 * lk * plan(t, 2.3, .05, i => rnd(i * 4.3 + 37) - .5, 4)];
    const turn = Math.abs(yawVal(li) - yawVal(li - 1)) * lk > .25 ? ls : null;
    const tz = -roll * 1.6, tilt = roll + tz, rl = -IDLE.roll * wl * G;   // むねは 腰と 逆に かたむける（肩は 腰と 逆へ）。tilt は むねの 見た目の かたむき
    put('torso', .012 - .014 * b, -hyaw * .7 + ly2 * .22 + aim * .2 * amt, tz, 1);   // 息を 吸うと むねが 起きる。腰の ひねりは むねで もどす
    put('head', lp + .012 * b + .015 * S(t * .71) * amt, ly * .78 + aim * .8 * amt + .02 * S(t * .53) * amt, -tilt * .6 + .06 * ly, 1);   // 頭は まっすぐ 近くに 保つ。横を 見る ときは 少し かしげる
    if (lg) for (const n of ['R', 'L']) { const q = lg[n]; put('thigh' + n, -q[0], -hyaw, q[1], 1); put('shin' + n, q[2], 0, 0, 1); }   // ももは 腰の ひねりを もどす（足の 向きが 変わらない）
    // うで: むねが かたむいても 下へ たれる。息で 少し 開く。ひじは ゆるく 曲げる
    put('upperR', .015 * S(t * .9 + 1) * amt, 0, -tilt * .8 - .012 * b, 1); put('upperL', .015 * S(t * .9 + 2.5) * amt, 0, -tilt * .8 + .012 * b, 1);
    put('foreR', -(.05 + .02 * S(t * .61)) * amt, 0, 0, 1); put('foreL', -(.05 + .02 * S(t * .61 + 1.7)) * amt, 0, 0, 1);
    // マント・かばん・すそは、体の かたむきに おくれて ついてくる（下へ たれる）
    put('cape', .02 + .03 * S(t * 1.3), -hyaw * .3, .6 * rl, 1); put('bag', 0, 0, .6 * rl, 1);
    if (lg) put('skirt', -.25 * Math.max(0, Math.max(lg.R[0], lg.L[0]) - .1), 0, 0, 1);
    return { hx, hyaw, roll, gR: lg ? lg.R[3] : 0, gL: lg ? lg.L[3] : 0, fa: { gaze, turn } }; }

  // ---- すわる: 上体を 少し 前へ、ももを 前へ、すねは ほぼ たてに 下ろして 足の うらを 地面に 平らに。腰の 高さは 足から（ground）----
  //   SIT.a: ももを 前へ 上げる 角度（1.57 で 水平。低い いすほど 大きく）。すねは ももより SIT.f だけ 少なく 曲げ、足を ひざより 少し 前へ 出す。SIT.k: ひざを 開く
  //   手は ももの 上に おく（上うでを 前へ、ひじを 曲げる）。座面の 高さ H.seat は、ももの うらの いちばん 低い 所（腰の 関節から はかる）
  const SIT = { a: 1.2, f: .12, k: .1, lean: .12, arm: -.22, elbow: -.42, in: .3 };
  function sitLegs() { for (const [n, s] of [['R', -1], ['L', 1]]) { put('thigh' + n, -SIT.a, 0, s * SIT.k, 1); put('shin' + n, SIT.a - SIT.f, 0, -s * SIT.k, 1); } }
  function sitUpper() { put('torso', SIT.lean, 0, 0, 1); put('head', -SIT.lean * .6, 0, 0, 1);
    for (const [n, s] of [['R', -1], ['L', 1]]) { put('upper' + n, SIT.arm, 0, -s * SIT.in, 1); put('fore' + n, SIT.elbow, 0, 0, 1); put('hand' + n, .3, 0, 0, 1); } }

  // ---- 長い すそ（skirt）: 足に おされた 所だけ、すそを 外へ おし出す ----
  // すそを 1 枚の 板として かたむける だけでは、前へ 出た ひざと、うしろへ けり上げた 足の 両方は よけられない（走ると うしろから 足が 出た）。
  //   足の 点（もも・ひざ・すね・足首・かかと・つま先）が 布の 中に 入ったら、その 方位・深さで 入った ぶん だけ 布を 外へ 出す。
  //   出す 量は、当たった 深さの 12 cm 上から なめらかに ふえ、そこから 下は 同じ（布が 足に かぶさって たれる）。
  //   腰を ちょうつがいに して 列ごと 回すと、けり上げた 足で すその うしろが 帆の ように 大きく 開いた。
  //   となりの 方位へ なだらかに ひろげ、足が はなれたら ゆっくり もどす。すその 子の 部品（エプロン など）も 同じ だけ 動かす（布の 前に のった まま）
  const skirtPush = (() => {
    const sk = meshes.find(m => m.name === 'skirt'); if (!sk || !canGround) return null;
    const NB = 48, ND = 40, rel = o => { const m = new THREE.Matrix4(); for (; o && o !== P.skirt; o = o.parent) { o.updateMatrix(); m.premultiply(o.matrix); } return m; };
    const cloth = meshes.filter(m => { for (let o = m.parent; o; o = o.parent) if (o === P.skirt) return true; return false; }).map(m => {
      const a = m.geometry.attributes.position, p0 = a.array.slice(), M = rel(m), R = new THREE.Matrix3().setFromMatrix4(M).invert(), v = new THREE.Vector3();
      const az = new Float32Array(a.count), d = new Float32Array(a.count);   // すその 関節から 見た 方位と 深さ
      for (let i = 0; i < a.count; i++) { v.fromArray(p0, i * 3).applyMatrix4(M); az[i] = Math.atan2(v.x, v.z); d[i] = Math.max(0, -v.y); }
      m.frustumCulled = false; return { a, p0, az, d, R }; });
    // 布の 立った 形の 半径の 表（方位 × 深さ）。腰の 軸から 水平に 光を 出して 三角形に 当てる。dmax: その 方位の すその 深さ
    const sp = sk.geometry.attributes.position.array, M0 = rel(sk), tri = [], v = new THREE.Vector3();
    for (let i = 0; i < sp.length; i += 9) tri.push([0, 3, 6].map(k => v.fromArray(sp, i + k).applyMatrix4(M0).toArray()));
    let D = 0; for (const t of tri) for (const q of t) D = Math.max(D, -q[1]);
    const r0 = new Float32Array(NB * ND), dmax = new Float32Array(NB);
    for (let b = 0; b < NB; b++) { const A = (b + .5) / NB * TAU - Math.PI, ux = S(A), uz = C(A);
      for (let k = 0; k < ND; k++) { const y = -(k + .5) / ND * D; let best = 0;
        for (const [p, q, r] of tri) {   // 水平の 半直線 (ux, uz)·t と 三角形
          const e1 = [q[0] - p[0], q[1] - p[1], q[2] - p[2]], e2 = [r[0] - p[0], r[1] - p[1], r[2] - p[2]];
          const h = [-e2[1] * uz, e2[0] * uz - e2[2] * ux, e2[1] * ux], det = e1[0] * h[0] + e1[1] * h[1] + e1[2] * h[2]; if (Math.abs(det) < 1e-12) continue;
          const sv = [-p[0], y - p[1], -p[2]], u = (sv[0] * h[0] + sv[1] * h[1] + sv[2] * h[2]) / det; if (u < 0 || u > 1) continue;
          const qv = [sv[1] * e1[2] - sv[2] * e1[1], sv[2] * e1[0] - sv[0] * e1[2], sv[0] * e1[1] - sv[1] * e1[0]], w = (ux * qv[0] + uz * qv[2]) / det; if (w < 0 || u + w > 1) continue;
          const t = (e2[0] * qv[0] + e2[1] * qv[1] + e2[2] * qv[2]) / det; if (t > best) best = t; }
        r0[b * ND + k] = best; if (best > 0) dmax[b] = (k + 1) / ND * D; } }
    const rAt = (A, d) => { const b = ((Math.floor((A + Math.PI) / TAU * NB) % NB) + NB) % NB, k = Math.min(ND - 1, Math.max(0, Math.round(d / D * ND - .5))); return d <= dmax[b] ? r0[b * ND + k] : 0; };
    // 足の 点: [部品, その 部品の 中の 点, 太さ（m。布との すきまを ふくむ）]。かかと・つま先は すねの メッシュの 頂点（足首の 曲げで 動く）
    const pts = [];
    for (const n of ['R', 'L']) { const th = P['thigh' + n], sh = P['shin' + n], A = ankle['shin' + n], kn = sh.position.toArray(), ak = [A.ax, A.ank[0], A.ank[1]];
      pts.push([th, [0, 0, 0], .065], [th, kn.map(x => x * .5), .062], [sh, [0, 0, 0], .058]);
      // ももは メッシュの 点を ほぼ 全部（160 まで）使う（はばの 広い 半ズボンでは、腰と ももの なかほどの 2 つの 球より ももが 太く、
      //   前へ 上げた ももの 外が 短い すその 横を つきぬけた。点を 4 つに 1 つに へらすと、輪の 間の 点が ぬけて まだ つきぬけた）
      const tm = meshes.find(m => m.name === 'thigh' + n);
      if (tm) { const a = tm.geometry.attributes.position.array, seenT = new Set(), ti = [];
        for (let i = 0; i < a.length; i += 3) { const key = [a[i], a[i + 1], a[i + 2]].map(x => Math.round(x * 200)).join(); if (!seenT.has(key)) { seenT.add(key); ti.push(i); } }
        const stT = Math.max(1, Math.ceil(ti.length / 160)); for (let j = 0; j < ti.length; j += stT) pts.push([th, [a[ti[j]], a[ti[j] + 1], a[ti[j] + 2]], .012]); }
      if (opt.skirtLegs === false) continue;   // すそが ひざより 上の 短い 上着では、足は すその 下を くぐるだけ（入れると、けり上げた 足を 布が 追いかけて うしろが 三角に とがった）
      for (const f of [.33, .66, 1]) pts.push([sh, ak.map(x => x * f), .054]);
      // 足（足首より 下）は 面の 点を 24 ほど 選ぶ（かかと・つま先の 2 点では、けり上げた くつの 角が 布を つきぬけた）
      const p0 = A.p0, seen = new Map();
      for (let i = 0; i < p0.length / 3; i++) if (p0[i * 3 + 1] < A.ank[0] - .005 * A.kk) { const key = p0.slice(i * 3, i * 3 + 3).map(x => Math.round(x * 500)).join(); if (!seen.has(key)) seen.set(key, i); }
      const fi = [...seen.values()], st = Math.max(1, Math.ceil(fi.length / 24)); for (let i = 0; i < fi.length; i += st) pts.push([sh, fi[i], .022]); }
    const HB = .16, dsp = new Float32Array(NB * ND), tgt = new Float32Array(NB * ND), mS = new THREE.Matrix4(), mP = new THREE.Matrix4(), toObj = o => { const m = new THREE.Matrix4(); for (; o && o !== obj; o = o.parent) { o.updateMatrix(); m.premultiply(o.matrix); } return m; };
    let tPrev = null;
    return t => {
      mS.copy(toObj(P.skirt)).invert(); tgt.fill(0);
      for (const [o, q, rad] of pts) {
        if (typeof q === 'number') { const r = ankle['shin' + (o === P.shinR ? 'R' : 'L')].a.array; v.set(r[q * 3], r[q * 3 + 1], r[q * 3 + 2]); } else v.fromArray(q);
        v.applyMatrix4(mP.copy(mS).multiply(toObj(o)));
        const d = -v.y; if (d < .02) continue;
        const r = Math.hypot(v.x, v.z), A = Math.atan2(v.x, v.z), R0 = rAt(A, d); if (!R0) continue;
        const ex = r + rad - R0; if (ex <= 0) continue;
        const wd = Math.atan2(rad, Math.max(r, rad)) + .06, h = Math.max(0, d - HB), h1 = Math.max(h + .01, d - .04);   // 足の はばの 方位は そのまま、外は なだらかに。h から ふやし、当たる 4 cm 上で いっぱい（布の 点は 輪の 段にしか ないので、段の あいだの 面が 足に ささらない ように）
        for (let b = 0; b < NB; b++) { let da = Math.abs((b + .5) / NB * TAU - Math.PI - A); if (da > Math.PI) da = TAU - da;
          const g = da < wd ? 1 : Math.exp(-(((da - wd) / .38) ** 2)); if (g < .02) continue;
          for (let k = 0; k < ND; k++) { const dk = (k + .5) / ND * D, e = (ex * 1.1 + .005) * g * sm(h, h1, dk); if (e > tgt[b * ND + k]) tgt[b * ND + k] = e; } } }
      const dt = tPrev === null ? 1 : t - tPrev; tPrev = t;
      for (let i = 0; i < NB * ND; i++) dsp[i] = dt > 0 && dt < .2 ? Math.max(tgt[i], dsp[i] - .35 * dt) : tgt[i];   // ひろがる ときは すぐ、もどる ときは ゆっくり（m/秒）
      const at = (b, x) => { const k = Math.min(ND - 1.001, Math.max(0, x / D * ND - .5)), k0 = Math.floor(k); return L(dsp[b * ND + k0], dsp[b * ND + k0 + 1], k - k0); };
      for (const c of cloth) { const r = c.a.array;
        for (let i = 0; i < c.az.length; i++) { const j = i * 3, d = c.d[i]; if (!d) { r[j] = c.p0[j]; r[j + 1] = c.p0[j + 1]; r[j + 2] = c.p0[j + 2]; continue; }
          const f = ((c.az[i] + Math.PI) / TAU * NB - .5 + NB) % NB, b0 = Math.floor(f), b1 = (b0 + 1) % NB, e = L(at(b0, d), at(b1, d), f - b0);
          v.set(S(c.az[i]) * e, 0, C(c.az[i]) * e).applyMatrix3(c.R);
          r[j] = c.p0[j] + v.x; r[j + 1] = c.p0[j + 1] + v.y; r[j + 2] = c.p0[j + 2] + v.z; }
        c.a.needsUpdate = true; } }; })();

  // ---- 1 コマの 形: 立ち・歩き・走りを、速さで まぜる ----
  const Q = {}, put = (n, x, y, z, k) => { const q = Q[n] || (Q[n] = [0, 0, 0]); q[0] = L(q[0], x, k); q[1] = L(q[1], y, k); q[2] = L(q[2], z, k); };
  const JOINTS = ['torso', 'head', 'thighR', 'thighL', 'shinR', 'shinL', 'upperR', 'upperL', 'foreR', 'foreL', 'handR', 'handL', 'cape', 'bag', 'skirt'];
  const q0 = n => Q[n] ? Q[n][0] : 0;
  // ---- 跳ぶ: 名前の 付く 形（ため → ふみきり → いちばん 高い 所 → 着地の まえ → 着地の 沈み込み → もどり）を 時刻 p で つなぐ ----
  //   p: 0 立ち → .6 ため → 1 ふみきり（足が はなれる）→ 2 いちばん 高い → 3 足が つく → 3.6 沈み込み → 5 もどり。上下の 移動（放物線）は 呼ぶ がわが obj を 動かす
  //   [p, 前かがみ, 前の足の もも（前へ ＋）, ひざ, 足の うらの 角度 g（つま先を 下へ ＋）, うしろの足の もも, ひざ, g, 前の足がわの うで（前へ ＋）, 反対の うで, うでを 外へ, ひじ]
  const JUMP_STAND = [   // その場で: 両足を そろえて しゃがみ、うでを うしろから 前上へ ふり上げる
    [0.0, .02, .02, .06, .00, .02, .06, .00, .05, .05, .05, .20],
    [0.6, .42, .80, 1.35, .00, .74, 1.28, .00, -.85, -.80, .16, .25],
    [1.0, .06, -.10, .08, .72, -.14, .10, .78, 1.55, 1.45, .22, .45],
    [1.4, .04, .22, .60, .55, .05, .55, .70, 1.75, 1.60, .35, .55],
    [2.0, .16, .72, 1.20, .30, .48, 1.10, .45, 1.15, 1.05, .60, .60],
    [2.6, .14, .46, .70, .12, .28, .66, .22, .85, .75, .70, .55],
    [3.0, .14, .30, .34, .08, .20, .36, .12, .70, .62, .62, .50],
    [3.6, .44, .84, 1.42, .00, .78, 1.36, .00, .10, .05, .40, .55],
    [4.3, .16, .32, .56, .00, .30, .54, .00, .02, .02, .15, .30],
    [5.0, .02, .02, .06, .00, .02, .06, .00, .05, .05, .05, .20]];
  const JUMP_RUN = [     // 走りながら: うしろの足で けり、前の足の ひざを 高く 上げて またぐ。うでは 足と 逆
    [0.0, .24, .10, 1.20, .10, .10, .30, .00, -.30, .40, .10, 1.20],
    [0.6, .30, .45, 1.70, .10, -.02, .62, .05, -.10, .10, .12, 1.25],
    [1.0, .14, 1.05, 1.45, -.10, -.55, .14, .80, -.95, 1.05, .16, 1.25],
    [1.4, .14, 1.15, 1.25, -.10, -.72, .50, .95, -1.00, 1.15, .28, 1.10],
    [2.0, .20, 1.00, .95, -.05, -.55, .95, .80, -.70, .90, .42, .95],
    [2.6, .22, .78, .50, -.10, -.20, 1.15, .60, -.35, .55, .42, .95],
    [3.0, .24, .46, .24, -.08, .05, 1.25, .40, -.20, .35, .34, 1.05],
    [3.6, .36, .22, .66, .00, .45, 1.65, .10, .10, .05, .20, 1.15],
    [4.3, .28, -.15, .45, .15, .70, 1.60, -.05, .45, -.35, .12, 1.25],
    [5.0, .26, -.40, .20, .50, .85, 1.45, -.10, .60, -.50, .10, 1.25]];
  function keyAt(K, p) { let i = 0; while (i < K.length - 2 && p > K[i + 1][0]) i++; const a = K[i], b = K[i + 1], z = K[Math.max(0, i - 1)], d = K[Math.min(K.length - 1, i + 2)], h = b[0] - a[0], u = Math.max(0, Math.min(1, (p - a[0]) / h)), u2 = u * u, u3 = u2 * u;
    return a.map((v, j) => { const m0 = (b[j] - z[j]) / (b[0] - z[0]) * h, m1 = (d[j] - v) / (d[0] - a[0]) * h; return v * (2 * u3 - 3 * u2 + 1) + m0 * (u3 - 2 * u2 + u) + b[j] * (3 * u2 - 2 * u3) + m1 * (u3 - u2); }); }
  function jumpPose(p, run, lead, k) { const a = keyAt(JUMP_STAND, p), b = keyAt(JUMP_RUN, p), r = a.map((v, i) => L(v, b[i], run)), m = mo.jump, dip = 1 + (m.crouch - 1) * (hump(p / 5, 0, .24) + hump(p / 5, .6, .92)), F = lead, B = lead === 'R' ? 'L' : 'R', sg = n => n === 'R' ? -1 : 1, fall = Math.max(0, Math.min(1, p - 1.6)) * (p < 3.3 ? 1 : Math.max(0, (4.3 - p)));
    for (const i of [1, 2, 3, 5, 6]) r[i] *= dip; r[8] *= m.arm; r[9] *= m.arm; r[10] *= m.arm;
    put('torso', r[1], 0, 0, k); put('head', -r[1] * .55 + (p > 2 && p < 3.4 ? .10 : 0), 0, 0, k);   // 降りる ときは 地面を 見る
    put('thigh' + F, -r[2], 0, 0, k); put('shin' + F, r[3], 0, 0, k); put('thigh' + B, -r[5], 0, 0, k); put('shin' + B, r[6], 0, 0, k);
    // うで: 走りながら 跳ぶ ときは、走りと 同じ 骨の 向きからの 回し方（armAt）へ うつす（前うでが 外へ 開かない）
    for (const [n, s] of [[F, r[8]], [B, r[9]]]) { const u = [-s, 0, sg(n) * r[10]], f = [-r[11], 0, 0], q = run > 0 ? armAt(n, s, r[11], .25, r[10]) : null; if (q) for (let i = 0; i < 3; i++) { u[i] = L(u[i], q[0][i], run); f[i] = L(f[i], q[1][i], run); }
      put('upper' + n, ...u, k); put('fore' + n, ...f, k); }
    put('cape', .1 + .5 * fall, 0, 0, k); put('bag', -.05 * fall, 0, 0, k); put('skirt', -.12 * Math.max(0, r[2] - .2), 0, 0, k);   // 布と 荷物は おくれて、落ちる ときに うく
    return { ['g' + F]: r[4], ['g' + B]: r[7], air: p <= 1 ? 0 : p < 3 ? 1 : Math.max(0, 1 - (p - 3) / .25) }; }

  function pose(t, o = {}) {
    const mv = o.move || 0, ph = o.phase || 0, air = o.air || 0, run = Math.max(0, mv * 2 - 1), walk = Math.min(1, mv * 2);
    const c = ph / TAU + .5;   // 位相 ph の 右ももが いちばん 前の 所 π/2 が、キーの c .75
    let hx = 0, hyaw = 0, roll = 0, pitch = 0, gR = 0, gL = 0, fa = null;   // pitch: 腰の 前かがみ（走りだけ）。fa: 待機の 目線と ふり向き（顔へ）。g: 足の うらの 地面に 対する 角度（つま先を 下へ ＋）。歩きと 走りは この 角度で まぜる（足首の 曲げで まぜると、まぜた 形で つま先立ちに なる）
    // 立ち（待機）。idle: 0 で 図と 同じ まっすぐの 立ち姿、look: 0 で 見まわさない（話して いる とき など）
    for (const n of JOINTS) put(n, 0, 0, 0, 1);
    const sit = o.sit ? 1 : 0; if (sit) { sitLegs(); sitUpper(); }   // すわる ときは 足を すわった 形に して、上半身の 待機（息・見まわす）を 上から 足す
    const amt = o.idle ?? 1; if (walk < 1 && amt > 0) ({ hx, hyaw, roll, gR, gL, fa } = sit ? addIdle(t, amt, o.look ?? 1, o.aim || 0) : idle(t, amt * (1 - walk), o.look ?? 1, o.aim || 0));   // 歩き出すと 待機の 形を 小さく して まぜる（2 乗で 消える）
    // 歩き（ゆっくり 歩く ときは、形を 小さく して まぜる）
    if (walk > 0) { const r = walkPose(c, walk), k = walk, bob = walkAt(c) - walkAt(c - .04);   // 上半身の ゆれは 形の 大きさ k と ef（＝k）で 2 乗に 小さく なる
      hx = L(hx, r.hx, k); hyaw = L(hyaw, r.hyaw, k); roll = L(roll, r.roll, k);
      gR = L(gR, r.gR * k, k); gL = L(gL, r.gL * k, k);   // ゆっくり 歩く ときは 足の うらの 角度を もっと 小さく（歩はばに 対して つま先を 上げすぎると、かかとが 地面に ささって 腰が 上がる）
      put('torso', r.lean, r.tyaw - r.hyaw, -r.roll * 1.2, k); put('head', -r.lean * .5 + bob * 2, -r.tyaw * .6, r.roll * .3, k);
      put('thighR', -r.aR, 0, 0, k); put('thighL', -r.aL, 0, 0, k); put('shinR', r.kR, 0, 0, k); put('shinL', r.kL, 0, 0, k);
      put('upperR', -r.sR, r.inR, 0, k); put('upperL', -r.sL, -r.inL, 0, k);
      put('foreR', -r.eR, 0, 0, k); put('foreL', -r.eL, 0, 0, k); put('handR', .08, 0, 0, k); put('handL', .08, 0, 0, k);
      // マント・かばん・すそは 体の ゆれに 少し おくれて ついてくる
      put('cape', .12 + .03 * S(TAU * 2 * (c - .15)) + S(t * 1.3) * .03, -r.tyaw * .3, 0, k);
      put('bag', .02 * S(TAU * 2 * (c - .12)), 0, .05 * cw(c - .25), k);
      put('skirt', -.25 * Math.max(0, Math.max(r.aR, r.aL) - .25), 0, 0, k); }
    // 走り
    if (run > 0) { const r = runPose(c), k = run;
      hx = L(hx, r.hx, k); hyaw = L(hyaw, r.hyaw, k); roll = L(roll, r.roll, k); pitch = r.pitch * k; gR = L(gR, r.kR - r.aR + r.fR, k * k); gL = L(gL, r.kL - r.aL + r.fL, k * k);   // 足の 角度は 走りの 強さの 2 乗で（まぜた 形で つま先立ちに なり、体が 上がりすぎない ように）
      const bob = hipAt(c) - hipAt(c - .04);   // 腰が 上下する 向き（頭は 少し おくれて 逆に うなずき、目線を 保つ）
      put('torso', r.lean - r.pitch, r.tyaw - r.hyaw, -r.roll * 1.25, k); put('head', -r.lean * .72 + bob * 2.5, -r.tyaw * .7, r.roll * .3, k);
      put('thighR', -r.aR - r.pitch, 0, 0, k); put('thighL', -r.aL - r.pitch, 0, 0, k); put('shinR', r.kR, 0, 0, k); put('shinL', r.kL, 0, 0, k);
      for (const n of ['R', 'L']) { const q = armAt(n, r['s' + n], r['e' + n], r['in' + n], r['out' + n]); if (q) { put('upper' + n, ...q[0], k); put('fore' + n, ...q[1], k); } put('hand' + n, 0, 0, 0, k); }
      put('cape', .34 + .07 * S(TAU * 2 * (c - .14)) + S(t * 1.3) * .02, -r.tyaw * .4, 0, k);
      put('bag', .05 * S(TAU * 2 * (c - .12)), 0, .08 * cw(c - .2), k);
      put('skirt', -.3 * Math.max(0, Math.max(r.aR, r.aL) - .2), 0, 0, k); }
    // ジャンプ（o.jump）: 立ち・歩き・走りの 形の 上に、跳ぶ 形を 強さ w で まぜる
    const jw = o.jump ? Math.min(1, o.jump.w ?? 1) : 0, jp = jw > 0 ? jumpPose(o.jump.p, o.jump.run || 0, o.jump.lead || 'R', jw) : null;
    if (jp) { hx *= 1 - jw; hyaw *= 1 - jw; roll *= 1 - jw; pitch *= 1 - jw; gR = L(gR, jp.gR, jw); gL = L(gL, jp.gL, jw); }
    // 体つき（設定の body）: 背の 丸め・あご・わきの 開きは どの 動きにも 足す。背を 丸めても、うでは 下へ たれる
    const bd = mo.body, bl = bd.lean * DEG, ba = bd.arms * DEG; if (bl || bd.head || ba) { put('torso', q0('torso') + bl, Q.torso[1], Q.torso[2], 1); put('head', q0('head') - bl * .6 + bd.head * DEG, Q.head[1], Q.head[2], 1);
      for (const [n, s] of [['upperR', -1], ['upperL', 1]]) put(n, Q[n][0] - bl * .8, Q[n][1], Q[n][2] + s * ba, 1); }
    for (const n in Q) { const q = Q[n]; set(n, q[0], q[1], q[2]); }
    hips.position.set(hx, 0, 0); hips.rotation.set(pitch, hyaw, roll);
    for (const [n, g] of [['R', gR], ['L', gL]]) { const th = -q0('thigh' + n) - pitch - q0('shin' + n) + g;   // 足首 ＝ もも − ひざ ＋ g
      if (canGround && walk < 1 && amt > 0) bendAnkle('shin' + n, th, footFlat(n, g, qI).slerp(qW.setFromAxisAngle(X1, th), walk));   // 立ちは 足の うらを 地面に 平らに、向きを 変えずに（歩きへ うつる ほど 歩きの 足首へ）
      else bendAnkle('shin' + n, th); }
    // 腰の 高さは 足から: 今の 形で 足が 地面に つく 高さ。走る ときは、走りの 表の 高さ（空中で 上がる）の ほうが 高ければ、走りの 強さだけ そちらへ よせる（足は 地面に ささらない）
    const gb = ground(); hips.position.y = hip0 - g0 + gb + Math.max(0, hipAt(c) - gb) * run * (1 - jw);
    if (jp) hips.position.y = L(hips.position.y, Math.max(hips.position.y, hip0), jp.air * jw);   // 空中: 足を たたんでも 腰は 下げない（足が 上がる）
    // ジャンプ（空中）は 上から 足す
    const add = (n, x, z = 0) => { if (P[n]) { P[n].rotation.x += x; P[n].rotation.z += z; } };
    if (air) { add('thighR', -air * .7); add('thighL', -air * .2); add('shinR', air * 1.1); add('shinL', air * .5);
      add('upperR', -air * .5, air * .2); add('upperL', -air * .5, -air * .2); add('cape', air * .4); }
    if (quiet) return;
    if (skirtPush) skirtPush(t);
    // 顔: 表情（o.face）へ なめらかに うつる。まばたき・目線（o.gaze か 待機の 目線）・口ぱく（o.talk）
    if (F && F.tick(t, { face: o.face, talk: o.talk, blink: o.blink, snap: o.faceSnap, gaze: o.gaze || (fa && fa.gaze), turn: fa && fa.turn })) faceUp();
  }
  // すわった 形の 上に 待機の 上半身（息・見まわす・目線）を 足す。足は すわった 形の まま
  function addIdle(t, amt, look, aim) { const keep = {}, LEG = /^(thigh|shin)/;
    for (const n of JOINTS) { keep[n] = Q[n].slice(); if (!LEG.test(n)) put(n, 0, 0, 0, 1); }
    const r = idle(t, amt, look, aim, 1);
    for (const n of JOINTS) { const q = Q[n], k0 = keep[n]; for (let i = 0; i < 3; i++) q[i] = LEG.test(n) ? k0[i] : q[i] + k0[i]; }
    return r; }
  // 座面の 高さ: すわった 形で 足を 地面に つけた ときの、ももの うらの 低い 所（腰がわ 45% の 中で。ひざの ほうは 座面の 前の はしより 先に 出る）
  function seatAt() { pose(0, { sit: 1, idle: 0 }); obj.updateMatrixWorld(true); let m = 1e9; const v = new THREE.Vector3();
    for (const n of ['R', 'L']) { const me = meshes.find(x => x.name === 'thigh' + n); if (!me) continue; const a = me.geometry.attributes.position, kl = P['shin' + n].position.y;
      for (let i = 0; i < a.count; i++) { v.fromBufferAttribute(a, i); if (v.y < .45 * kl) continue; v.applyMatrix4(me.matrixWorld); m = Math.min(m, v.y); } }
    return m; }
  const seat = canGround ? seatAt() : 0; pose(0);

  // 足が すべらない 進む 長さ: 地面に ついた 足の うらの 点が、位相 1 rad で うしろへ 動く 長さの 平均（体は 前へ 進まない ので、これだけ 前へ 進めれば 足が 止まる）
  function strideOf(move) { if (!canGround) return hip0 * (move > .5 ? .7 : .3); const N = 72, d = TAU / N; let prev = null, sum = 0, cnt = 0;
    for (let i = 0; i <= N; i++) { pose(0, { move, phase: i * d }); const now = {};
      for (const n of ['R', 'L']) { const A = ankle['shin' + n], e = chain(n).elements, a = A.a.array, q = now[n] = []; for (const j of A.sole) { const x = a[j * 3], y = a[j * 3 + 1], z = a[j * 3 + 2]; q.push(e[1] * x + e[5] * y + e[9] * z + e[13], e[2] * x + e[6] * y + e[10] * z + e[14]); }
        if (prev) { let v = 0, c = 0; for (let k = 0; k < q.length; k += 2) if (q[k] < .015 && prev[n][k] < .015) { v += prev[n][k + 1] - q[k + 1]; c++; } if (c) { sum += v / c / d; cnt++; } } }
      prev = now; }
    return cnt ? sum / cnt : hip0 * (move > .5 ? .7 : .3); }
  const stride = [0, 0], pace = [0, 0], jump = { v0: 5, g: 15 }; quiet = true; const walk0 = strideOf(.5), tempo0 = [Math.min(11, 1.9 / walk0), 13.2]; quiet = false;   // きほんの 足の 速さ（位相 rad/秒）: 歩きは 1.9 m/s まで、走りは 13.2（歩はばを 広げた ぶん ゆっくりに して、進む 速さは 前と 同じ 6.4 m/s ほど）
  // 動きの 設定を かえる。返すのは 重ねた あとの 全部の 数。height（m）は 体 全体の 大きさ（足の 運びは 大きい ほど ゆっくり）
  function setMotion(spec) { mo = RIG.MOTION.merge(spec); fitRun(); fitWalk(); const J0 = J.sheet, h0 = J0 ? (J0.GROUND - J0.top) * J0.s : 1.5, k = mo.body.height ? mo.body.height / h0 : 1; obj.scale.setScalar(k);
    quiet = true; [stride[0], stride[1]] = [strideOf(.5) * k, strideOf(1) * k]; quiet = false; pose(0);
    pace[0] = stride[0] * tempo0[0] * mo.walk.tempo / Math.sqrt(k); pace[1] = stride[1] * tempo0[1] * mo.run.tempo / Math.sqrt(k);
    Object.assign(jump, RIG.MOTION.jump(mo)); return mo; }
  setMotion(opt.motion);
  const eye = J.face && J.sheet ? (J.sheet.GROUND - J.face.eyes.reduce((a, e) => a + (e.y0 + e.y1) / 2, 0) / J.face.eyes.length) * J.sheet.s : 0;   // 目の 高さ（m。テクスチャの 縦は 3 面図と 同じ）
  return { setMotion, stride, pace, jump, get motion() { return mo; },
    obj, parts, pose, meshes, material, json: J, texture: tex, hipRun, hipWalk, walkFit: [WS, WD], keys: { WALK_LEG, RUN_LEG, RUN_ARM }, seat, SIT, eye,   // keys は キーの 表（書きかえると 形が 変わる。調整用）。seat: すわった ときの 座面の 高さ（m）。SIT: すわる 形の 数。eye: 目の 高さ（会話の カメラ など）
    face: F, faces: F ? F.list : [], useRenderer: r => { rend = r; } };   // face: 顔（face.js）。faces: 表情の 名前。useRenderer: 顔を 描き直した 所だけ 送る ために、あとから renderer を わたす
};

// ---- 動きの 設定の 共通の 土台（どの 人でも 同じ。ここを 変えると、書きかえて いない 人 全員に きく）----
//   数は「きほんの 何倍か」（1 で そのまま）。角度は 度、身長は m
RIG.MOTION = {
  DEFAULT: {
    body: { height: 0, lean: 0, head: 0, arms: 0 },                                        // 身長（0 は 作った まま）、背の 丸め、あご（＋で 下を 向く）、わきの 開き
    idle: { pace: 1, breath: 1, sway: 1, look: 1 },                                        // 動きの せわしなさ、息の 大きさ、体重の うつしかえ、見まわし
    walk: { tempo: 1, step: 1, lift: 1, bounce: 1, arm: 1, lean: 0, twist: 1, sway: 1 },   // 足の 速さ、歩はば、足を 上げる 高さ、体重を 受ける ひざの 沈み、うでの ふり、前かがみ、腰と むねの ひねり、左右の ゆれ
    run: { tempo: 1, step: 1, lift: 1, bounce: 1, arm: 1, lean: 0, twist: 1, sway: 1 },
    jump: { height: 1, air: 1, crouch: 1, arm: 1 } },                                      // 高さ、空中の 長さ、ための 深さ、うでの ふり上げ
  RANGE: { 'body.height': [.6, 2.6], 'body.lean': [-10, 35], head: [-20, 20], arms: [-5, 30], pace: [.4, 2], breath: [0, 3], look: [0, 1.6], 'idle.sway': [0, 1.6], tempo: [.5, 1.6], step: [.5, 1.25], lift: [.4, 1.8], bounce: [0, 2], arm: [0, 1.8], lean: [-10, 20], twist: [0, 2.5], sway: [0, 2.5], 'jump.height': [.4, 2], air: [.7, 1.5], crouch: [.4, 1.25], 'jump.arm': [0, 1.3] },
  // 性格の ひな形（きほんとの ちがいだけ）
  TYPES: {
    lively: { name: '元気', idle: { pace: 1.35, breath: 1.2, look: 1.3 }, walk: { tempo: 1.12, step: 1.08, lift: 1.35, bounce: 1.4, arm: 1.6, lean: -2 }, run: { tempo: 1.04, lift: 1.15, bounce: 1.4, arm: 1.15 }, jump: { height: 1.25, air: 1.08, crouch: 1.1, arm: 1.1 } },
    easy: { name: 'のんびり', body: { head: -3 }, idle: { pace: .7, breath: 1.3, sway: 1.3 }, walk: { tempo: .8, step: 1, lift: .85, arm: .8, lean: -3, sway: 1.6 }, run: { tempo: .86, step: .88, lift: .8, arm: .8, lean: -5 }, jump: { height: .85, crouch: .85, arm: .8 } },
    heavy: { name: 'どっしり', body: { arms: 10 }, idle: { pace: .75, breath: 1.7, sway: .7, look: .8 }, walk: { tempo: .84, step: .98, bounce: 1.4, arm: 1.1, twist: 2, sway: 2 }, run: { tempo: .86, step: .92, lift: .8, bounce: .7, lean: -4, twist: 1.3, sway: 2 }, jump: { height: .75, air: .9, crouch: 1.15, arm: .9 } },
    elder: { name: 'お年より', body: { lean: 14, head: -2 }, idle: { pace: .8, breath: 1.4, look: .7 }, walk: { tempo: .88, step: .85, lift: .7, bounce: .8, arm: .5 }, run: { tempo: .85, step: .7, lift: .6, bounce: .5, arm: .5, lean: -10 }, jump: { height: .5, air: .8, crouch: .75, arm: .5 } } },
  range(g, k) { return this.RANGE[g + '.' + k] || this.RANGE[k]; },
  // きほん ← ひな形 ← その人だけの 数。知らない 名前や 数で ない 物は すてる。はばの 外は はしに そろえる
  merge(spec) { const D = this.DEFAULT, o = {}, T = (spec && this.TYPES[spec.type]) || {};
    for (const g in D) { o[g] = { ...D[g] }; for (const src of [T[g], spec && spec[g]]) if (src) for (const k in D[g]) if (Number.isFinite(src[k])) { const [a, b] = this.range(g, k); o[g][k] = k === 'height' && g === 'body' && !src[k] ? 0 : Math.max(a, Math.min(b, src[k])); } }
    return o; },
  jump(m) { const h = .806 * m.jump.height, t = .651 * m.jump.air; return { v0: 4 * h / t, g: 8 * h / t / t }; } };   // 跳ぶ 高さ .8 m・空中 .65 秒が きほん
