// 3 面図から 作った人（作りスクリプトが 書き出す <out>.json と <out>.png）を 読み、部品を 関節で つないだ人にする。
// 部品: 腰（root）→ 胴 torso → 頭 head・上うで upper{R,L} → 前うで fore{R,L} → 手 hand{R,L}、腰 → もも thigh{R,L} → すね shin{R,L}（ブーツ・足を ふくむ）。
//   ほかの 部品（マント cape・かばん bag・すそ skirt など）は 親に ついて 動く。cape・bag・skirt は 歩く・走ると ゆれる。ない 部品は とばす。
// 使い方:
//   const H = await RIG(THREE, 'model.json', { pixel: 1 });   // pixel: テクスチャを 粗くする倍率（1＝そのまま）
//   scene.add(H.obj); H.pose(t, { move: 0〜1（0 立ち・0.5 歩く・1 走る）, phase（足の 運びの 位相。進んだ 道のりから 決める）, air（ジャンプ中なら 0〜1） });
//   H.parts[名前] … 関節（Object3D）。H.meshes … 部品の メッシュ。H.json … 読んだ json（sheet に 3 面図の 寸法）。H.hipRun … 走りの 1 周の 腰の 高さの 表（確かめ用）
//   足首の 位置は すねの 形から はかる。ずれて いたら RIG(THREE, url, { ankle: [y, z] })（すねの 関節＝ひざ から 見た m）で 決める
// 向き: 人は +z を向く。足の裏が y=0。
// 走りは 見本の 主人公（games/07-touge-juku/hero.js）と 同じ 作り。作り方は .claude/skills/natural-motion/（走りの 実例は reference/run.md）
window.RIG = async (THREE, url, opt = {}) => {
  const base = url.replace(/[^/]*$/, ''), J = await (await fetch(url)).json();
  const img = await new Promise((ok, ng) => { const im = new Image(); im.onload = () => ok(im); im.onerror = ng; im.src = base + J.texture; });
  const k = opt.pixel || 1, cv = document.createElement('canvas'); cv.width = Math.round(img.width / k); cv.height = Math.round(img.height / k);
  cv.getContext('2d').drawImage(img, 0, 0, cv.width, cv.height);
  const tex = new THREE.CanvasTexture(cv); tex.colorSpace = THREE.SRGBColorSpace; tex.magFilter = k > 1 ? THREE.NearestFilter : THREE.LinearFilter; tex.minFilter = THREE.LinearFilter; tex.generateMipmaps = false;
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

  // ---- 走る: キーの 形を なめらかに つないだ 1 周（2 歩）----
  // 走りの 4 つの 形（接地 → 沈み込み → けり出し → 空中）を 右足の キーに し、左足は 半周 ずらして 同じ 物を 使う。
  // c は 右足の 周期（0＝右足が 地面に つく、.5＝左足が つく）。[c, もも（前へ ＋）, ひざ（曲げ ＋）, 足首（つま先を 下へ ＋）]
  // 地面に ついて いる あいだの 足首は「足の うらの 地面に 対する 角度 g」から 決めた（足首 ＝ もも − ひざ ＋ g）。g＝0 で 足の うらが 平ら
  const RUN_LEG = [
    [0.00, .40, .20, .15],     // 接地: 足は 腰の 少し 前。ひざは ほぼ のびる。つま先を 少し 上げて 足の うら全体で つく（g −.05）
    [0.06, .22, .52, -.30],    // 沈み込み: ひざで 体重を 受けとめる。足の うらは 平ら（g 0）
    [0.13, -.14, .44, -.46],   // 足は 腰の 真下を こえて うしろへ。かかとが 上がりはじめる（g .12）
    [0.22, -.58, .14, .03],    // けり出し: 足を うしろへ のばし きり、つま先で 地面を 押す（g .75）
    [0.32, -.50, 1.28, .30],   // 空中: かかとが 上がる。つま先は まだ のびて いる
    [0.45, -.04, 2.18, -.15],  // かかとを おしりへ たたみ、ひざから 前へ 運ぶ。つま先を 上げて 地面を こすらない
    [0.60, .60, 2.00, -.35],   // ひざを 前へ 高く（もう 片方の 足が 地面に ついて いる あいだは、すねを たたんだ まま）
    [0.71, .88, 1.45, -.30],   // ひざが いちばん 高い（けり出しと 同じ とき）
    [0.81, .86, .78, -.12],    // 空中で すねを 前へ ひらく。つま先を 上げる
    [0.91, .62, .30, .20]];    // 足を 前へ のばし、ももを 少し 引いて 着地に そなえる（g −.12）
  const TOE = .22, BOUNCE = .018 * hip0 / .49;   // 右足が 地面に ついて いるのは c 0〜.22。空中で 腰が 上がる ぶん（m。腰の 高さ .49 m の 人で 1.8 cm）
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
    r.hyaw = .09 * cw(c - .8);                                  // 腰は 前へ 出す 足の がわが 前へ
    r.tyaw = -.15 * cw(c - .84); r.lean = .27 + .035 * cw(2 * (c - .07));   // むねは 腰と 逆に ひねる（うでの ふりと 同じ 向き）。前かがみ 15°、沈み込みで 少し 深く
    // うで: ひじを 直角ほどに 曲げ、足と 逆に 前後へ ふる。前へ ふる ときは 手が むねの 高さで 体の 中心へ よる。うしろへ ふる ときは ひじが 少し 外へ 出る
    //   ふりは 胴に 対して 前へ 24°、うしろへ 68°（胴が 前へ 15° かたむく ので、まっすぐ 立った 向きでは 前へ 39°・うしろへ 52°）。ひじは 前で 97°、うしろで 74° 曲げる
    for (const [S, d] of [['R', 0], ['L', .5]]) { const f = cw(c - .32 - d);   // f＝1 で いちばん 前、−1 で いちばん うしろ（足より 少し おくれる）
      r['s' + S] = .8 * f - .38; r['e' + S] = 1.5 + .2 * f; r['in' + S] = .22 * Math.max(0, f); r['out' + S] = .13 * Math.max(0, -f); }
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
    ankle[n] = { a, p0, w, sole, ank, th: 0 }; }
  function bendAnkle(n, th) { const A = ankle[n]; if (!A || Math.abs(A.th - th) < 1e-4) return; A.th = th; const c = C(th), s = S(th), r = A.a.array, p0 = A.p0, [ay, az] = A.ank;
    for (let i = 0; i < A.w.length; i++) { const w = A.w[i], j = i * 3; if (!w) continue; const y = p0[j + 1] - ay, z = p0[j + 2] - az;
      r[j + 1] = L(p0[j + 1], y * c - z * s + ay, w); r[j + 2] = L(p0[j + 2], y * s + z * c + az, w); }
    A.a.needsUpdate = true; }
  // 腰の 高さの 表: その形で 地面に ついている 足の うらが ちょうど 地面に のる 高さ。空中は 放物線で つなぐ
  const RUN_N = 120, hipRun = new Float32Array(RUN_N).fill(hip0), wv = new THREE.Vector3();
  if (ankle.shinR && ankle.shinL && P.thighR && P.thighL) { const low = [[], []];
    for (let i = 0; i < RUN_N; i++) { const r = runPose(i / RUN_N); hips.position.set(r.hx, 0, 0); hips.rotation.set(0, r.hyaw, r.roll);
      P.thighR.rotation.set(-r.aR, 0, 0); P.thighL.rotation.set(-r.aL, 0, 0); P.shinR.rotation.set(r.kR, 0, 0); P.shinL.rotation.set(r.kL, 0, 0); bendAnkle('shinR', r.fR); bendAnkle('shinL', r.fL); obj.updateMatrixWorld(true);
      ['shinR', 'shinL'].forEach((n, k) => { const A = ankle[n]; let m = 1e9; for (const j of A.sole) m = Math.min(m, wv.fromArray(A.a.array, j * 3).applyMatrix4(P[n].matrixWorld).y); low[k][i] = -m; }); }
    const I = c => Math.round(c * RUN_N) % RUN_N;
    for (const [k, c0] of [[0, 0], [1, .5]]) { const a = I(c0), b = I(c0 + TOE), e = I(c0 + .5);
      for (let i = a; i !== b; i = (i + 1) % RUN_N) hipRun[i] = low[k][i];   // 地面に ついて いる あいだ
      const y0 = low[k][b], y1 = low[1 - k][e], n = (e - b + RUN_N) % RUN_N;
      for (let s = 0; s <= n; s++) { const u = s / n; hipRun[(b + s) % RUN_N] = L(y0, y1, u) + 4 * BOUNCE * u * (1 - u); } }   // 空中
    for (let pass = 0; pass < 3; pass++) { const c = hipRun.slice(); for (let i = 0; i < RUN_N; i++) hipRun[i] = (c[(i + RUN_N - 1) % RUN_N] + 2 * c[i] + c[(i + 1) % RUN_N]) / 4; }   // かどを ならす
    hips.position.set(0, hip0, 0); hips.rotation.set(0, 0, 0); bendAnkle('shinR', 0); bendAnkle('shinL', 0); }
  const hipAt = c => { const x = (((c % 1) + 1) % 1) * RUN_N, i = Math.floor(x), f = x - i; return L(hipRun[i % RUN_N], hipRun[(i + 1) % RUN_N], f); };

  // ---- 1 コマの 形: 歩き と 走りを、速さで まぜる ----
  const Q = {}, put = (n, x, y, z, k) => { const q = Q[n] || (Q[n] = [0, 0, 0]); q[0] = L(q[0], x, k); q[1] = L(q[1], y, k); q[2] = L(q[2], z, k); };
  function pose(t, o = {}) {
    const mv = o.move || 0, ph = o.phase || 0, air = o.air || 0, run = Math.max(0, mv * 2 - 1), walk = Math.min(1, mv * 2);
    const sw = S(ph), sw2 = S(ph * 2), A = .5 * walk;
    const breathe = S(t * 2.1) * (1 - walk) * .012;
    // 歩き（と 立ち）
    let hy = hip0 + Math.abs(C(ph)) * .03 * walk - .02 * walk + breathe * .5, hx = 0, hyaw = sw * .08 * walk, roll = 0, fR = 0, fL = 0;
    put('torso', .06 * walk, -sw * .12 * walk, 0, 1); put('head', -.05 * walk, sw * .1 * walk, 0, 1);
    put('thighR', -sw * A, 0, 0, 1); put('thighL', sw * A, 0, 0, 1);
    put('shinR', Math.max(0, C(ph + .6)) * .7 * walk, 0, 0, 1); put('shinL', Math.max(0, -C(ph + .6)) * .7 * walk, 0, 0, 1);
    const aw = .45 * walk; put('upperR', sw * aw, 0, 0, 1); put('upperL', -sw * aw, 0, 0, 1);
    put('foreR', -.25 * walk + Math.min(0, sw) * .2 * walk, 0, 0, 1); put('foreL', -.25 * walk + Math.min(0, -sw) * .2 * walk, 0, 0, 1);
    put('handR', 0, 0, 0, 1); put('handL', 0, 0, 0, 1);
    put('cape', .12 * walk + S(t * 1.3) * .03 + sw2 * .04 * walk, 0, 0, 1); put('bag', 0, 0, -sw2 * .06 * walk, 1); put('skirt', 0, 0, 0, 1);
    // 走り（位相 ph の 右ももが いちばん 前の 所 π/2 を、キーの c .75 に 合わせる）
    if (run > 0) { const c = ph / TAU + .5, r = runPose(c), k = run;
      hy = L(hy, hipAt(c), k); hx = L(hx, r.hx, k); hyaw = L(hyaw, r.hyaw, k); roll = L(roll, r.roll, k); fR = r.fR * k; fL = r.fL * k;
      const bob = hipAt(c) - hipAt(c - .04);   // 腰が 上下する 向き（頭は 少し おくれて 逆に うなずき、目線を 保つ）
      put('torso', r.lean, r.tyaw - r.hyaw, -r.roll * 1.25, k); put('head', -r.lean * .6 + bob * 2.5, -r.tyaw * .7, r.roll * .3, k);
      put('thighR', -r.aR, 0, 0, k); put('thighL', -r.aL, 0, 0, k); put('shinR', r.kR, 0, 0, k); put('shinL', r.kL, 0, 0, k);
      put('upperR', -r.sR, r.inR, .1 - r.outR, k); put('upperL', -r.sL, -r.inL, -.1 + r.outL, k);
      put('foreR', -r.eR, 0, 0, k); put('foreL', -r.eL, 0, 0, k); put('handR', .25, 0, 0, k); put('handL', .25, 0, 0, k);
      // マント・かばん・すそは 体の ゆれに 少し おくれて ついてくる
      put('cape', .34 + .07 * S(TAU * 2 * (c - .14)) + S(t * 1.3) * .02, -r.tyaw * .4, 0, k);
      put('bag', .05 * S(TAU * 2 * (c - .12)), 0, .08 * cw(c - .2), k);
      put('skirt', -.3 * Math.max(0, Math.max(r.aR, r.aL) - .2), 0, 0, k); }
    hips.position.set(hx, hy, 0); hips.rotation.set(0, hyaw, roll); bendAnkle('shinR', fR); bendAnkle('shinL', fL);
    for (const n in Q) { const q = Q[n]; set(n, q[0], q[1], q[2]); }
    // ジャンプ（空中）は 上から 足す
    const add = (n, x, z = 0) => { if (P[n]) { P[n].rotation.x += x; P[n].rotation.z += z; } };
    if (air) { add('thighR', -air * .7); add('thighL', -air * .2); add('shinR', air * 1.1); add('shinL', air * .5);
      add('upperR', -air * .5, air * .2); add('upperL', -air * .5, -air * .2); add('cape', air * .4); }
    if (P.torso) P.torso.rotation.x += breathe;
  }
  pose(0);
  return { obj, parts, pose, meshes, material, json: J, texture: tex, hipRun };
};
