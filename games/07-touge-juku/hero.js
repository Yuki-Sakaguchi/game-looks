// 峠の宿場町の主人公（3 面図から tools/hero_build.py で作った hero.json と hero.png）を読み、部品を関節でつないだ人にする。
// 部品: 腰（root）→ 胴 torso → 頭 head・肩かけ mantle・ずきん hood・マント cape・ベルト belt・すそ skirt・肩ひも strap・かばん bag・上うで upper{R,L} → 前うで fore{R,L} → 手 hand{R,L}、腰 → もも thigh{R,L} → すね shin{R,L}
// 使い方:
//   const H = await HERO(THREE, 'hero.json', { pixel: 1 });   // pixel: テクスチャを 粗くする倍率（1＝そのまま。2 なら 1/2 の大きさに縮めて ドットに）
//   scene.add(H.obj); H.pose(t, { move: 0〜1（0 立ち・0.5 歩く・1 走る）, phase（足の運びの位相。進んだ道のりから決める）, air（ジャンプ中なら 0〜1）, look（0 で 見まわさない。話す ときなど）, idle（0 で 図と 同じ まっすぐの 立ち姿） });
//   立って いる ときは 時間 t で 待機の 動き（体重を 片足に のせ、数秒ごとに 反対の 足へ。息。ときどき 見まわす）
//   顔（face.js を 先に 読みこむ）: H.pose(t, { face: '笑う' など（H.faces に 名前）, talk: 0〜1（口ぱく）, gaze: [x, y]（目線 −1〜1）, blink: false（まばたき しない）, faceSnap: true（すぐ その 顔に） })
//     { renderer } を opt に わたすか H.useRenderer(renderer) で、描き直した 顔の 所だけを 送る（ないと 毎回 テクスチャ全体）
//   aim: 立って いる ときに 頭を むける 向き（rad。＋ で 本人の 左。むねも 少し）
//   H.material … 全部品で 1 つの材質（白一色の確かめなどに）。H.parts[名前] … 関節（Object3D）。H.hipRun・H.hipWalk … 走り・歩きの 1 周の 腰の 高さの 表（確かめ用）
//   歩き・走りの 作り方（キーの 形・足から 決める 上下・足首）は .claude/skills/natural-motion/（実例は reference/run.md・reference/walk.md）。3 面図の 人の 共通 models/common/rig.js も 同じ 歩き・走り（走りの キー RUN_LEG・RUN_ARM と armAt を 変えたら 両方に）
// 向き: 人は +z を向く。足の裏が y=0。
window.HERO = async (THREE, url, opt = {}) => {
  const base = url.replace(/[^/]*$/, ''), J = await (await fetch(url)).json();
  const img = await new Promise((ok, ng) => { const im = new Image(); im.onload = () => ok(im); im.onerror = ng; im.src = base + J.texture; });
  const k = opt.pixel || 1, cv = document.createElement('canvas'); cv.width = Math.round(img.width / k); cv.height = Math.round(img.height / k);
  cv.getContext('2d').drawImage(img, 0, 0, cv.width, cv.height);
  const tex = new THREE.CanvasTexture(cv); tex.colorSpace = THREE.SRGBColorSpace; tex.magFilter = k > 1 ? THREE.NearestFilter : THREE.LinearFilter; tex.minFilter = THREE.LinearFilter; tex.generateMipmaps = false;
  // 顔（表情）: face.js が 読みこまれて いれば、テクスチャの 目・まゆ・口を 動かす。描き直した 所だけ 送る（renderer が あれば。なければ テクスチャ全体）
  const F = window.HERO_FACE && opt.face !== false ? HERO_FACE(img, opt.face) : null, fTex = F && new THREE.Texture(F.canvas), v2 = new THREE.Vector2(); let rend = opt.renderer || null;
  function faceUp() { const [x, y, w, h] = F.box; cv.getContext('2d').drawImage(F.canvas, x / k, y / k, w / k, h / k);
    if (rend && k === 1) rend.copyTextureToTexture(v2.set(x, cv.height - y - h), fTex, tex); else tex.needsUpdate = true; }
  const material = new THREE.MeshBasicMaterial({ map: tex, side: THREE.FrontSide });
  const material2 = new THREE.MeshBasicMaterial({ map: tex, side: THREE.DoubleSide });
  const obj = new THREE.Group(), hips = new THREE.Group(); hips.position.fromArray(J.root); obj.add(hips);
  const parts = { root: hips }, meshes = [];
  for (const p of J.parts) { const g = new THREE.Group(); g.position.fromArray(p.at); g.userData.at = g.position.clone(); parts[p.name] = g; }
  for (const p of J.parts) {
    (parts[p.parent] || hips).add(parts[p.name]);
    const geo = new THREE.BufferGeometry(); geo.setAttribute('position', new THREE.Float32BufferAttribute(p.pos, 3)); geo.setAttribute('uv', new THREE.Float32BufferAttribute(p.uv, 2)); geo.computeVertexNormals();
    geo.userData.view = p.view;
    const m = new THREE.Mesh(geo, material); m.name = p.name; m.castShadow = true; parts[p.name].add(m); meshes.push(m);
  }
  const P = parts, S = Math.sin, C = Math.cos;
  // 立ち姿: 図は A 字なので、うでを 体へ 少し寄せる
  const REST = { upperR: [0, 0, .32], upperL: [0, 0, -.32], foreR: [-.12, 0, .05], foreL: [-.12, 0, -.05], handR: [0, 0, -.08], handL: [0, 0, .08] };
  const set = (n, x = 0, y = 0, z = 0) => { const r = REST[n] || [0, 0, 0]; P[n].rotation.set(r[0] + x, r[1] + y, r[2] + z); };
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
  const TOE = .22, BOUNCE = .021;   // 右足が 地面に ついて いるのは c 0〜.22。空中で 腰が 上がる ぶん（m）
  // 周期の キーを なめらかに つなぐ（Catmull-Rom）。K の 各行 [c, 値…] の j 番めの 値
  function cyc(K, c, j) {
    const n = K.length; c = ((c % 1) + 1) % 1; let i = n - 1; for (let k = 0; k < n; k++) if (K[k][0] <= c) i = k;
    const at = k => K[((k % n) + n) % n], tk = k => at(k)[0] + Math.floor(k / n), v = k => at(k)[j];
    const t0 = tk(i), t1 = tk(i + 1), h = t1 - t0, u = (c - t0) / h, m0 = (v(i + 1) - v(i - 1)) / (t1 - tk(i - 1)) * h, m1 = (v(i + 2) - v(i)) / (tk(i + 2) - t0) * h;
    const u2 = u * u, u3 = u2 * u; return (2 * u3 - 3 * u2 + 1) * v(i) + (u3 - 2 * u2 + u) * m0 + (-2 * u3 + 3 * u2) * v(i + 1) + (u3 - u2) * m1; }
  const TAU = Math.PI * 2, cw = x => Math.cos(TAU * x);
  function runPose(c) {   // 走りの 関節の 角度（休みの 形からの 足し分）と 腰の ゆれ
    const r = { aR: cyc(RUN_LEG, c, 1), kR: cyc(RUN_LEG, c, 2), fR: cyc(RUN_LEG, c, 3), aL: cyc(RUN_LEG, c + .5, 1), kL: cyc(RUN_LEG, c + .5, 2), fL: cyc(RUN_LEG, c + .5, 3) };
    r.roll = -.04 * cw(c - .11); r.hx = -.012 * cw(c - .11);   // 地面に ついた 足の ほうへ 体重を のせ、うかせた 足の がわの 腰が 少し 下がる
    r.hyaw = .10 * cw(c - .77);                                 // 腰は 前へ 出す 足の がわが 前へ
    r.tyaw = -.18 * cw(c - .78);                                // むねは 腰と 逆に ひねる（前へ ふる うでの 肩が 前へ 出る）
    // 前かがみ: 腰から 7° かたむけ、背中は 合わせて 19°（腰を まっすぐの まま むねだけ かたむけると、くの字に 折れて 見える）。沈み込みで 少し 深く
    r.pitch = .12; r.lean = .33 + .03 * cw(2 * (c - .07));
    for (const [S, d] of [['R', 0], ['L', .5]]) { const v = j => cyc(RUN_ARM, c + d, j); r['s' + S] = v(1); r['e' + S] = v(2); r['in' + S] = v(3); r['out' + S] = v(4); }
    return r; }
  // 足首: すねの メッシュの うち ブーツの 足の 部分（足首より 下）を、足首を 軸に 曲げる。頂点を 直接 動かす（光を 使わない 材質なので 法線は 要らない）
  const ANK = [-.21, -.025], ankle = {}, sm = (a, b, x) => { const u = Math.max(0, Math.min(1, (x - a) / (b - a))); return u * u * (3 - 2 * u); };   // 足首の 位置（すねの 中の y, z）
  for (const n of ['shinR', 'shinL']) { const a = meshes.find(m => m.name === n).geometry.attributes.position, p0 = a.array.slice(), w = new Float32Array(a.count), sole = [];
    for (let i = 0; i < a.count; i++) { w[i] = sm(-.165, -.215, p0[i * 3 + 1]); if (p0[i * 3 + 1] < -.18) sole.push(i); }   // 足首の 上 5 cm で すねから 足へ なめらかに うつる
    let ax = 0, nx = 0; for (let i = 0; i < a.count; i++) if (p0[i * 3 + 1] < -.215) { ax += p0[i * 3]; nx++; }
    ankle[n] = { a, p0, w, sole, q: new THREE.Quaternion(0, 0, 0, 0), ax: ax / nx }; }   // ax: 足の まん中の 横の 位置（回す 軸を 通す）
  // th: つま先を 下へ（＋）。q を わたすと、足首で その 向きに 回す（立ちで 使う: 腰や ももを 回しても 足の うらを 地面に 平らに、向きを 変えずに 保つ）
  const X1 = new THREE.Vector3(1, 0, 0), qT = new THREE.Quaternion(), mR = new THREE.Matrix4();
  function bendAnkle(n, th, q) { const A = ankle[n]; if (!q) q = qT.setFromAxisAngle(X1, th); if (Math.abs(A.q.dot(q)) > 1 - 1e-10) return; A.q.copy(q);
    const e = mR.makeRotationFromQuaternion(q).elements, r = A.a.array, p0 = A.p0;
    for (let i = 0; i < A.w.length; i++) { const w = A.w[i], j = i * 3; if (!w) continue; const x = p0[j] - A.ax, y = p0[j + 1] - ANK[0], z = p0[j + 2] - ANK[1];
      r[j] = L(p0[j], e[0] * x + e[4] * y + e[8] * z + A.ax, w); r[j + 1] = L(p0[j + 1], e[1] * x + e[5] * y + e[9] * z + ANK[0], w); r[j + 2] = L(p0[j + 2], e[2] * x + e[6] * y + e[10] * z + ANK[1], w); }
    A.a.needsUpdate = true; }
  // 足の うらの いちばん 低い 点の 高さ（腰の 高さを 0 と した とき）。腰・もも・すねの 今の 向きと 足首の 曲げで はかる
  const mH = new THREE.Matrix4();
  function footLow(n) { const A = ankle['shin' + n]; hips.updateMatrix(); P['thigh' + n].updateMatrix(); P['shin' + n].updateMatrix();
    const e = mH.multiplyMatrices(hips.matrix, P['thigh' + n].matrix).multiply(P['shin' + n].matrix).elements, r = A.a.array; let m = 1e9;
    for (const j of A.sole) { const y = e[1] * r[j * 3] + e[5] * r[j * 3 + 1] + e[9] * r[j * 3 + 2] + e[13]; if (y < m) m = y; }
    return m; }
  // 地面に ついた 足が ちょうど 地面に のる 腰の 高さ（両足の うち 低い ほうが 地面に つく）。腰の 横の ずれ・回りは 今の まま、高さだけ 0 に して はかる
  function ground() { const y = hips.position.y; hips.position.y = 0; const g = -Math.min(footLow('R'), footLow('L')); hips.position.y = y; return g; }
  const g0 = ground();   // 立った 形での 値（hip0 と ほぼ 同じ。差を 消すのに 使う）

  // 腰の 高さの 表: その形で 地面に ついている 足の うらが ちょうど 地面に のる 高さ。空中は 放物線で つなぐ
  const RUN_N = 120, hipRun = new Float32Array(RUN_N);
  const legs = (r, fR, fL) => { hips.position.set(r.hx, 0, 0); hips.rotation.set(r.pitch || 0, r.hyaw, r.roll); P.thighR.rotation.set(-r.aR - (r.pitch || 0), 0, 0); P.thighL.rotation.set(-r.aL - (r.pitch || 0), 0, 0); P.shinR.rotation.set(r.kR, 0, 0); P.shinL.rotation.set(r.kL, 0, 0); bendAnkle('shinR', fR); bendAnkle('shinL', fL); };
  { const low = [[], []];
    for (let i = 0; i < RUN_N; i++) { const r = runPose(i / RUN_N); legs(r, r.fR, r.fL); low[0][i] = -footLow('R'); low[1][i] = -footLow('L'); }
    const I = c => Math.round(c * RUN_N) % RUN_N;
    for (const [k, c0] of [[0, 0], [1, .5]]) { const a = I(c0), b = I(c0 + TOE), e = I(c0 + .5);
      for (let i = a; i !== b; i = (i + 1) % RUN_N) hipRun[i] = low[k][i];   // 地面に ついて いる あいだ
      const y0 = low[k][b], y1 = low[1 - k][e], n = (e - b + RUN_N) % RUN_N;
      for (let s = 0; s <= n; s++) { const u = s / n; hipRun[(b + s) % RUN_N] = L(y0, y1, u) + 4 * BOUNCE * u * (1 - u); } }   // 空中
    for (let pass = 0; pass < 3; pass++) { const c = hipRun.slice(); for (let i = 0; i < RUN_N; i++) hipRun[i] = (c[(i + RUN_N - 1) % RUN_N] + 2 * c[i] + c[(i + 1) % RUN_N]) / 4; }   // かどを ならす
  }
  const tab = T => c => { const x = (((c % 1) + 1) % 1) * RUN_N, i = Math.floor(x), f = x - i; return L(T[i % RUN_N], T[(i + 1) % RUN_N], f); };
  const hipAt = tab(hipRun);

  // ---- 歩く: キーの 形を なめらかに つないだ 1 周（2 歩）----
  // 1 歩の 形（接地 → 沈み込み → 通過 → けり出し）を 右足の キーに し、左足は 半周 ずらす。c は 走りと 同じ（0＝右の かかとが つく）。
  // 右足が 地面に ついて いるのは c 0〜.62 ほど。両足が つくのは 0〜.12 と .5〜.62。空中は ない ので、腰の 高さは 毎コマ 足から 出す（ground）。上下は 腰で 2.3 cm（低いのは かかとが つく とき、高いのは 通過）
  // [c, もも（前へ ＋）, ひざ（曲げ ＋）, 足の うらの 地面に 対する 角度 g（つま先を 下へ ＋）]。足首の 曲げは そこから 出す（足首 ＝ もも − ひざ ＋ g）。
  // この 人は 足（ブーツ）が 脚に くらべて 大きいので、g で 書かないと うかせた 足の つま先が 地面に ささる。両足が つく ときは、前の かかとと うしろの つま先が 同じ 高さに なるように 決めた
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
  function walkPose(c, ef = 1) {   // 歩きの 関節の 角度（休みの 形からの 足し分）と 腰の ゆれ。ef: 速さに よる 上半身の ゆれの 大きさ（1＝全力の 歩き）
    const r = { aR: cyc(WALK_LEG, c, 1), kR: cyc(WALK_LEG, c, 2), aL: cyc(WALK_LEG, c + .5, 1), kL: cyc(WALK_LEG, c + .5, 2) };
    r.gR = cyc(WALK_LEG, c, 3); r.gL = cyc(WALK_LEG, c + .5, 3); r.fR = r.aR - r.kR + r.gR; r.fL = r.aL - r.kL + r.gL;   // 足首
    r.hx = -.014 * cw(c - .27); r.roll = -.035 * cw(c - .22);   // 地面に ついた 足の 上へ 体重を うつし、うかせた 足の がわの 腰が 少し 下がる（歩きは 走りより 大きく よせる）
    // 腰と むねの ひねりは 小さく（腰 ±1.7°、むね ±2°。持ち主に「歩く スピードに しては 体が ねじれすぎ」と 言われ、±4°・±5° から 下げた）。ゆっくり ほど 小さく
    r.hyaw = .03 * ef * cw(c - .97);   // 腰は 前へ 出す 足の がわが 前へ（かかとが つく ときに いちばん 前）
    r.tyaw = -.035 * ef * cw(c - .99); r.lean = .07 + .015 * cw(2 * (c - .06));   // むねは 腰と 逆に ひねる。前かがみ 4°、体重を 受ける ときに 少し 深く
    // うで: 足と 逆に、小さく ふる（ゆっくり ほど 小さく）。ひじは 少し 曲げ、前へ ふる ときに 深く 曲げる。足より 少し おくれる
    for (const [S, d] of [['R', 0], ['L', .5]]) { const f = cw(c - .53 - d) * ef;   // f＝1 で いちばん 前、−1 で いちばん うしろ
      r['s' + S] = .25 * f + .01; r['e' + S] = .28 + .14 * f; r['in' + S] = .05 * Math.max(0, f); }
    return r; }
  const hipWalk = new Float32Array(RUN_N);
  for (let i = 0; i < RUN_N; i++) { const r = walkPose(i / RUN_N); legs(r, r.fR, r.fL); hipWalk[i] = ground(); }   // 確かめ用と、頭の うなずき用
  const walkAt = tab(hipWalk);
  hips.position.set(0, hip0, 0); hips.rotation.set(0, 0, 0); for (const n of ['thighR', 'thighL', 'shinR', 'shinL']) P[n].rotation.set(0, 0, 0); bendAnkle('shinR', 0); bendAnkle('shinL', 0);

  // ---- 立つ（待機）: 体重を 片足に のせ、数秒ごとに ゆっくり 反対の 足へ うつす。息を し、ときどき ゆっくり 見まわす ----
  // どれも 時間 t だけで 決まる（同じ t なら 同じ 形）。いつ 何を するかは、t を 区切った 区間ごとの 乱数で 決める（決まった 周期で ずっと ゆれると 機械に 見える）
  const rnd = i => { const x = S(i * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x); };   // 0〜1 の 乱数（i で 決まる）
  const ease = u => { u = Math.max(0, Math.min(1, u)); return u * u * u * (u * (u * 6 - 15) + 10); };   // 動き出しと 止まりが ゆっくり
  // 予定: 区間 i は (i ± 1/4) × span 秒に 始まり、そこから d 秒で 前の 値 val(i − 1) から val(i) へ うつる。あとは 止まって いる
  const segAt = (t, span, seed) => { const st = i => (i + .5 * (rnd(i * 7.3 + seed) - .5)) * span; let i = Math.floor(t / span) + 1; while (st(i) > t) i--; return [i, st(i)]; };   // 今の 区間と、その 始まりの 時刻
  function plan(t, span, d, val, seed) { const [i, s] = segAt(t, span, seed); return L(val(i - 1), val(i), ease((t - s) / d)); }
  const IDLE = { span: 6.5, shift: 1.7, hx: .022, roll: .05, yaw: .045, heel: 0, look: 4.2, turn: 1.1, breath: 3.6 };   // 体重を うつす 間（秒）と かかる 秒、腰を よせる 長さ（m）・かたむき・ひねり（rad）、休める 足の かかとの 上げ（rad）、見まわす 間と かかる 秒、息の 周期
  const wVal = i => (i & 1 ? 1 : -1) * (rnd(i * 3.1 + 1) < .2 ? .3 : .65 + .35 * rnd(i * 5.7 + 2));   // 体重（＋ 右足、− 左足）。左右 かわりばんこ。ときどき 両足に 近い
  const yawVal = i => rnd(i * 2.3 + 5) < .45 ? .08 * (rnd(i * 4.1 + 6) - .5) : (rnd(i * 6.7 + 7) < .5 ? -1 : 1) * (.25 + .35 * rnd(i * 8.9 + 8));   // 見る 向き（半分 ちかくは 前へ もどる）
  const pitchVal = i => .1 * (rnd(i * 9.7 + 9) - .4);
  const breath = t => { const u = ((t / IDLE.breath) % 1 + 1) % 1; return u < .4 ? ease(u / .4) : 1 - ease((u - .4) / .6); };   // 0〜1。吸う（4 割）→ はく（6 割）
  // 足を 地面の 同じ 所に 置いた まま 腰を 動かす: もも（前後 a・横 z）と ひざ k を、足の 目じるしの 点が ねらいの 所に 来るように 決める（ニュートン法。点は 本物の 頂点から）
  const mk = {};   // 目じるし（すねの 中、足首を 曲げる 前）: mid＝足の 部分の 頂点の まん中、toe＝足の うらの いちばん 前
  for (const n of ['R', 'L']) { const p = ankle['shin' + n].p0; let sx = 0, sy = 0, sz = 0, c = 0, lo = 1e9, toe = null;
    for (let i = 0; i < p.length; i += 3) if (p[i + 1] < -.215) { sx += p[i]; sy += p[i + 1]; sz += p[i + 2]; c++; lo = Math.min(lo, p[i + 1]); }
    for (let i = 0; i < p.length; i += 3) if (p[i + 1] < lo + .02 && (!toe || p[i + 2] > toe[2])) toe = [p[i], p[i + 1], p[i + 2]];
    mk[n] = { mid: [sx / c, sy / c, sz / c], toe }; }
  const vP = new THREE.Vector3(), vQ = new THREE.Vector3(), mF = new THREE.Matrix4(), qG = new THREE.Quaternion(), qI = new THREE.Quaternion(), qW = new THREE.Quaternion();
  function legAt(n, a, z, k, g, m) {   // その 角度での 目じるしの 位置（腰の 高さを 0 と して）。hips は 呼ぶ 前に 置いて、matrix を 更新して おく
    // ももは 腰の ひねりを もどす（ひざが 前を 向く）。足は 地面に 対して つま先を g だけ 下げ、横の かたむき・向きは 立った 形の まま（footFlat）。
    // だから 目じるしは「足首の 位置 ＋ 足首から 目じるしへの 向きを g だけ 回した 物」
    const T = P['thigh' + n], Sh = P['shin' + n], A = ankle['shin' + n]; T.rotation.set(-a, -hips.rotation.y, z); Sh.rotation.set(k, 0, 0); T.updateMatrix(); Sh.updateMatrix();
    vP.set(A.ax, ANK[0], ANK[1]).applyMatrix4(Sh.matrix).applyMatrix4(T.matrix).applyMatrix4(hips.matrix);
    const c = C(g), s = S(g), y = m[1] - ANK[0], w = m[2] - ANK[1]; return vP.add(vQ.set(m[0] - A.ax, y * c - w * s, y * s + w * c)); }
  function footFlat(n, g, out) {   // 足首の 回り（すねの 中で）: 足が 地面に 対して つま先を g だけ 下げ、横の かたむきも ひねりも ない 向きに なる ように、腰・もも・すねの 回りを もどす
    hips.updateMatrix(); P['thigh' + n].updateMatrix(); P['shin' + n].updateMatrix(); mF.multiplyMatrices(hips.matrix, P['thigh' + n].matrix).multiply(P['shin' + n].matrix);
    return out.setFromRotationMatrix(mF).invert().multiply(qG.setFromAxisAngle(X1, g)); }
  function linSolve(A, b) { const n = b.length, M = A.map((r, i) => [...r, b[i]]);   // 小さな 連立方程式（ガウスの 消去法）
    for (let c = 0; c < n; c++) { let p = c; for (let r = c + 1; r < n; r++) if (Math.abs(M[r][c]) > Math.abs(M[p][c])) p = r; [M[c], M[p]] = [M[p], M[c]];
      for (let r = c + 1; r < n; r++) { const f = M[r][c] / M[c][c]; for (let k = c; k <= n; k++) M[r][k] -= f * M[c][k]; } }
    const x = Array(n).fill(0); for (let r = n - 1; r >= 0; r--) { let s = M[r][n]; for (let k = r + 1; k < n; k++) s -= M[r][k] * x[k]; x[r] = s / M[r][r]; } return x; }
  function solve(fn, x, tgt, lo, hi, it = 4) {   // fn(x) → 位置の 配列。x を 動かして tgt に 合わせる（未知数と 式の 数が 同じ）。lo・hi は x の 範囲
    for (let r = 0; r < it; r++) { const f0 = fn(x), e = f0.map((v, i) => tgt[i] - v), J = f0.map(() => []);
      for (let j = 0; j < x.length; j++) { const x1 = x.slice(); x1[j] += 1e-4; const f1 = fn(x1); for (let i = 0; i < f0.length; i++) J[i][j] = (f1[i] - f0[i]) / 1e-4; }
      const d = linSolve(J, e); for (let j = 0; j < x.length; j++) if (isFinite(d[j])) x[j] = Math.max(lo[j], Math.min(hi[j], x[j] + d[j])); }
    return x; }
  hips.position.set(0, 0, 0); hips.updateMatrix();
  const home = {}; for (const n of ['R', 'L']) home[n] = { mid: legAt(n, 0, 0, 0, 0, mk[n].mid).clone(), toe: legAt(n, 0, 0, 0, 0, mk[n].toe).clone() };   // 立った 形での 足の 置き場所
  for (const n of ['R', 'L']) { P['thigh' + n].rotation.set(0, 0, 0); P['shin' + n].rotation.set(0, 0, 0); }
  const sole0 = footLow('R'); hips.position.set(0, hip0, 0);   // 立った 形の 足の うらの 高さ（腰の 高さ 0 で）
  const KS = .02, legOut = { R: [0, 0, 0, 0], L: [0, 0, 0, 0] };   // KS: 体重を のせた 足の ひざ（ほぼ のばす）
  function idleLegs(w, hx, hyaw, roll) {   // 体重 w（＋ 右足、− 左足）。腰を 動かしても 両足が 立った 形と 同じ 所に ある ような [もも 前後, もも 横, ひざ, 足の うらの 角度]
    hips.position.set(hx, 0, 0); hips.rotation.set(0, hyaw, roll); hips.updateMatrix();
    const s = w >= 0 ? 'R' : 'L', f = w >= 0 ? 'L' : 'R', g = IDLE.heel * Math.abs(w), bend = (n, g) => bendAnkle('shin' + n, 0, footFlat(n, g, qI));
    // 体重を のせた 足: ひざは ほぼ のばし、足の うらは 平ら。足の まん中が 元の 所に 来る ように、ももを 前後・横へ 回す
    const hs = home[s].mid, xs = solve(x => { const p = legAt(s, x[0], x[1], KS, 0, mk[s].mid); return [p.x, p.z]; }, [0, 0], [hs.x, hs.z], [-.6, -.5], [.6, .5]);
    legAt(s, xs[0], xs[1], KS, 0, mk[s].mid); bend(s, 0); const ys = footLow(s);
    // 休める 足: つま先を 元の 所に 置いた まま、かかとを ほんの 少し 上げる。腰が 下がった ぶん、ひざが 前へ 曲がる（ひざ k を 解く）。
    // かかとを 上げすぎると、足首が 上がる ぶん ひざを 大きく 曲げる ことに なる（この 人は 足が 大きい）。足の いちばん 低い 所が、体重を のせた 足と 同じ 高さに なる ように 2 回 合わせる
    const ht = home[f].toe; let ty = ys + ht.y - sole0, xf = [.1, 0, .2];
    for (let r = 0; r < 2; r++) { xf = solve(x => { const p = legAt(f, x[0], x[1], x[2], g, mk[f].toe); return [p.x, p.y, p.z]; }, xf, [ht.x, ty, ht.z], [-.6, -.5, KS], [.9, .5, 1.2]);
      legAt(f, xf[0], xf[1], xf[2], g, mk[f].toe); bend(f, g); ty += ys - footLow(f); }
    legOut[s] = [xs[0], xs[1], KS, 0]; legOut[f] = [xf[0], xf[1], xf[2], g]; return legOut; }
  function idle(t, amt, look, aim = 0) {   // aim: 頭を その 向きへ（rad。＋ で 本人の 左。話す 相手を 見る ときなど）   // 待機の 形を put で 置く（重み 1）。腰の 動きと 足の うらの 角度を 返す
    const w = plan(t, IDLE.span, IDLE.shift, wVal, 1) * amt, wl = plan(t - .4, IDLE.span, IDLE.shift, wVal, 1) * amt;   // wl: 少し おくれて ついてくる 物（マント・かばん）用
    const sway = 1 + .25 * S(t * .83) + .15 * S(t * 1.31 + 2);   // 体重を のせた 足の 上での 小さな ゆれ（周期の ちがう 2 つを 重ねる）。体重の 向きに かける（休める 足の がわへ 腰が 出ると、その 足が とどかない）
    const hx = -IDLE.hx * w * sway, roll = -IDLE.roll * w, hyaw = -IDLE.yaw * w;   // 腰は 体重を のせた 足の 上へ よせ、休める 足の がわが 下がって 少し 前へ 出る
    const lg = idleLegs(w, hx, hyaw, roll), b = breath(t) * amt, lk = look * amt;
    const ly = plan(t, IDLE.look, IDLE.turn, yawVal, 2) * lk, lp = plan(t, IDLE.look, IDLE.turn, pitchVal, 2) * lk, ly2 = plan(t - .25, IDLE.look, IDLE.turn * 1.3, yawVal, 2) * lk;   // ly2: むねは 頭より おくれて 少しだけ ついてくる
    // 目は 頭より 先に 動く（少し 先の 向きとの 差）。ほかに 小さく 目を 動かす。大きく ふり向く ときは まばたき
    const lead = plan(t + .3, IDLE.look, IDLE.turn, yawVal, 2) * lk - ly, [li, ls] = segAt(t, IDLE.look, 2);
    const gaze = [Math.max(-1, Math.min(1, lead * 2.4)) + .2 * lk * plan(t, 1.9, .05, i => rnd(i * 3.9 + 31) - .5, 3), .12 * lk * plan(t, 2.3, .05, i => rnd(i * 4.3 + 37) - .5, 4)];
    const turn = Math.abs(yawVal(li) - yawVal(li - 1)) * lk > .25 ? ls : null;
    const tz = -roll * 1.6, tilt = roll + tz, rl = -IDLE.roll * wl;   // むねは 腰と 逆に かたむける（肩は 腰と 逆へ）。tilt は むねの 見た目の かたむき
    put('torso', .012 - .014 * b, -hyaw * .7 + ly2 * .22 + aim * .2 * amt, tz, 1);   // 息を 吸うと むねが 起きる。腰の ひねりは むねで もどす
    put('head', lp + .012 * b + .015 * S(t * .71) * amt, ly * .78 + aim * .8 * amt + .02 * S(t * .53) * amt, -tilt * .6 + .06 * ly, 1);   // 頭は まっすぐ 近くに 保つ。横を 見る ときは 少し かしげる
    for (const n of ['R', 'L']) { const q = lg[n]; put('thigh' + n, -q[0], -hyaw, q[1], 1); put('shin' + n, q[2], 0, 0, 1); }   // ももは 腰の ひねりを もどす（足の 向きが 変わらない）
    // うで: むねが かたむいても 下へ たれる。息で 少し 開く。ひじは ゆるく 曲げる
    put('upperR', .015 * S(t * .9 + 1) * amt, 0, -tilt * .8 - .012 * b, 1); put('upperL', .015 * S(t * .9 + 2.5) * amt, 0, -tilt * .8 + .012 * b, 1);
    put('foreR', -(.05 + .02 * S(t * .61)) * amt, 0, 0, 1); put('foreL', -(.05 + .02 * S(t * .61 + 1.7)) * amt, 0, 0, 1);
    // マント・かばん・すそは、体の かたむきに おくれて ついてくる（下へ たれる）
    put('cape', .02 + .03 * S(t * 1.3), -hyaw * .3, .6 * rl, 1);   // むねの かたむき（−.6 × 腰の かたむき）を、おくれて もどす
    put('bag', 0, 0, .6 * rl, 1);
    put('skirt', -.25 * Math.max(0, Math.max(lg.R[0], lg.L[0]) - .1), 0, 0, 1);
    return { hx, hyaw, roll, gR: lg.R[3], gL: lg.L[3], fa: { gaze, turn } }; }

  // ---- 1 コマの 形: 立ち・歩き・走りを、速さで まぜる ----
  const Q = {}, put = (n, x, y, z, k) => { const q = Q[n] || (Q[n] = [0, 0, 0]); q[0] = L(q[0], x, k); q[1] = L(q[1], y, k); q[2] = L(q[2], z, k); };
  const JOINTS = ['torso', 'head', 'thighR', 'thighL', 'shinR', 'shinL', 'upperR', 'upperL', 'foreR', 'foreL', 'handR', 'handL', 'cape', 'bag', 'skirt'];
  function pose(t, o = {}) {
    const mv = o.move || 0, ph = o.phase || 0, air = o.air || 0, run = Math.max(0, mv * 2 - 1), walk = Math.min(1, mv * 2);
    const c = ph / TAU + .5;   // 位相 ph の 右ももが いちばん 前の 所 π/2 が、キーの c .75
    let hx = 0, hyaw = 0, roll = 0, pitch = 0, gR = 0, gL = 0, fa = null;   // pitch: 腰の 前かがみ（走りだけ）。fa: 待機の 目線と ふり向き（顔へ）   // g: 足の うらの 地面に 対する 角度（つま先を 下へ ＋）。歩きと 走りは この 角度で まぜる（足首の 曲げで まぜると、まぜた 形で つま先立ちに なる）
    // 立ち（待機）。idle: 0 で 図と 同じ まっすぐの 立ち姿、look: 0 で 見まわさない（話して いる とき など）
    for (const n of JOINTS) put(n, 0, 0, 0, 1);
    const amt = o.idle ?? 1; if (walk < 1 && amt > 0) ({ hx, hyaw, roll, gR, gL, fa } = idle(t, amt * (1 - walk), o.look ?? 1, o.aim || 0));   // 歩き出すと 待機の 形を 小さく して まぜる（2 乗で 消える。ゆっくり 歩きで 片ひざだけ 曲がらない）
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
      hx = L(hx, r.hx, k); hyaw = L(hyaw, r.hyaw, k); roll = L(roll, r.roll, k); pitch = r.pitch * k; gR = L(gR, r.kR - r.aR + r.fR, k * k); gL = L(gL, r.kL - r.aL + r.fL, k * k);   // 足の 角度は 走りの 強さの 2 乗で（まぜた 形で つま先が 長く なり、つま先立ちで 体が 上がりすぎない ように）
      const bob = hipAt(c) - hipAt(c - .04);   // 腰が 上下する 向き（頭は 少し おくれて 逆に うなずき、目線を 保つ）
      put('torso', r.lean - r.pitch, r.tyaw - r.hyaw, -r.roll * 1.25, k); put('head', -r.lean * .72 + bob * 2.5, -r.tyaw * .7, r.roll * .3, k);
      put('thighR', -r.aR - r.pitch, 0, 0, k); put('thighL', -r.aL - r.pitch, 0, 0, k); put('shinR', r.kR, 0, 0, k); put('shinL', r.kL, 0, 0, k);
      for (const n of ['R', 'L']) { const q = armAt(n, r['s' + n], r['e' + n], r['in' + n], r['out' + n]); if (q) { put('upper' + n, ...q[0], k); put('fore' + n, ...q[1], k); } put('hand' + n, 0, 0, 0, k); }
      put('cape', .34 + .07 * S(TAU * 2 * (c - .14)) + S(t * 1.3) * .02, -r.tyaw * .4, 0, k);
      put('bag', .05 * S(TAU * 2 * (c - .12)), 0, .08 * cw(c - .2), k);
      put('skirt', -.3 * Math.max(0, Math.max(r.aR, r.aL) - .2), 0, 0, k); }
    for (const n in Q) { const q = Q[n]; if (P[n]) set(n, q[0], q[1], q[2]); }
    hips.position.set(hx, 0, 0); hips.rotation.set(pitch, hyaw, roll);
    for (const [n, g] of [['R', gR], ['L', gL]]) { const th = -Q['thigh' + n][0] - pitch - Q['shin' + n][0] + g;   // 足首 ＝ もも − ひざ ＋ g
      if (walk < 1 && amt > 0) bendAnkle('shin' + n, th, footFlat(n, g, qI).slerp(qW.setFromAxisAngle(X1, th), walk));   // 立ちは 足の うらを 地面に 平らに、向きを 変えずに（歩きへ うつる ほど 歩きの 足首へ）
      else bendAnkle('shin' + n, th); }
    // 腰の 高さは 足から: 今の 形で 足が 地面に つく 高さ。走る ときは、走りの 表の 高さ（空中で 上がる）の ほうが 高ければ、走りの 強さだけ そちらへ よせる（足は 地面に ささらない）
    const gb = ground(); hips.position.y = hip0 - g0 + gb + Math.max(0, hipAt(c) - gb) * run;
    // ジャンプ（空中）は 上から 足す
    if (air) { P.thighR.rotation.x -= air * .7; P.thighL.rotation.x -= air * .2; P.shinR.rotation.x += air * 1.1; P.shinL.rotation.x += air * .5;
      P.upperR.rotation.x -= air * .5; P.upperL.rotation.x -= air * .5; P.upperR.rotation.z += air * .2; P.upperL.rotation.z -= air * .2; P.cape.rotation.x += air * .4; }
    // 顔: 表情（o.face）へ なめらかに うつる。まばたき・目線（o.gaze か 待機の 目線）・口ぱく（o.talk）
    if (F && F.tick(t, { face: o.face, talk: o.talk, blink: o.blink, snap: o.faceSnap, gaze: o.gaze || (fa && fa.gaze), turn: fa && fa.turn })) faceUp();
  }
  pose(0);
  return { obj, parts, pose, meshes, material, material2, json: J, texture: tex, hipRun, hipWalk, keys: { WALK_LEG, RUN_LEG, RUN_ARM },   // keys は キーの 表（書きかえると 形が 変わる。調整用）
    face: F, faces: F ? F.list : [], useRenderer: r => { rend = r; } };   // face: 顔（face.js）。faces: 表情の 名前。useRenderer: 顔を 描き直した 所だけ 送る ために、あとから renderer を わたす
};
