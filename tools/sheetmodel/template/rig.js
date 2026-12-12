// 3 面図から 作った人（作りスクリプトが 書き出す <out>.json と <out>.png）を 読み、部品を 関節で つないだ人にする。
// 部品: 腰（root）→ 胴 torso → 頭 head・上うで upper{R,L} → 前うで fore{R,L} → 手 hand{R,L}、腰 → もも thigh{R,L} → すね shin{R,L}。
//   ほかの 部品（マント cape・かばん bag など）は 親に ついて 動く。cape と bag は 歩くと 少し ゆれる。ない 部品は とばす。
// 使い方:
//   const H = await RIG(THREE, 'model.json', { pixel: 1 });   // pixel: テクスチャを 粗くする倍率（1＝そのまま）
//   scene.add(H.obj); H.pose(t, { move: 0〜1（0 立ち・0.5 歩く・1 走る）, phase（足の 運びの 位相。進んだ 道のりから 決める）, air（ジャンプ中なら 0〜1） });
//   H.parts[名前] … 関節（Object3D）。H.meshes … 部品の メッシュ。H.json … 読んだ json（sheet に 3 面図の 寸法）
// 向き: 人は +z を向く。足の裏が y=0。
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
  const hip0 = hips.position.y;
  function pose(t, o = {}) {
    const mv = o.move || 0, ph = o.phase || 0, air = o.air || 0, run = Math.max(0, mv * 2 - 1), walk = Math.min(1, mv * 2);
    const sw = S(ph), sw2 = S(ph * 2), A = .5 * walk + .35 * run;        // もも の ふり
    const breathe = S(t * 2.1) * (1 - walk) * .012;
    hips.position.y = hip0 + Math.abs(C(ph)) * .03 * walk - .02 * walk - .04 * run + breathe * .5;
    hips.rotation.set(0, sw * .08 * walk, 0);
    set('torso', .06 * walk + .14 * run, -sw * .12 * walk, 0); if (P.torso) P.torso.rotation.x += breathe;
    set('head', -.05 * walk - .1 * run, sw * .1 * walk, 0);
    set('thighR', -sw * A - air * .7, 0, 0); set('thighL', sw * A - air * .2, 0, 0);
    set('shinR', Math.max(0, C(ph + .6)) * (.7 * walk + .6 * run) + air * 1.1, 0, 0); set('shinL', Math.max(0, -C(ph + .6)) * (.7 * walk + .6 * run) + air * .5, 0, 0);
    const aw = .45 * walk + .45 * run;
    set('upperR', sw * aw - air * .5, 0, -.08 * run + air * .2); set('upperL', -sw * aw - air * .5, 0, .08 * run - air * .2);
    set('foreR', -(.25 + .6 * run) * walk + Math.min(0, sw) * .2 * walk, 0, 0); set('foreL', -(.25 + .6 * run) * walk + Math.min(0, -sw) * .2 * walk, 0, 0);
    set('handR'); set('handL');
    set('cape', .12 * walk + .32 * run + air * .4 + S(t * 1.3) * .03 + sw2 * .04 * walk, 0, 0);
    set('bag', 0, 0, -sw2 * .06 * walk);
  }
  pose(0);
  return { obj, parts, pose, meshes, material, json: J, texture: tex };
};
