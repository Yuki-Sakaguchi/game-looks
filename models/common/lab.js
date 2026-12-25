// 調整室（どの 人でも 同じ）。人の フォルダの lab.html が rig.js の あとに 読む。名前と 書き出しの 名前は その フォルダの sheetmodel.json から。
//   「見る」… 昔の 3D ゲーム機の 見え方で 回して 見る（立つ・歩く・走る）。「動かす」… 遺跡の 草原（field.js）を 3 人称の カメラで 操作する（立つ・歩く・走る・跳ぶ）
//   見え方: 粗い 画面（短い 辺 240）を そのまま 大きく／頂点を 画素に そろえる（ふるえる）／人の テクスチャは 半分の 大きさで 遠近の 直しなし（ゆがむ）／色 15 bit と 4×4 の ディザ
//   ?play=1（動かす から 始める）・?move=0〜1・?yaw=・?fx=0（ふつうの 見え方）・?ui=0（ボタンを 消す）・?demo=1（動かす を 自動で 遊ばせる。撮る とき）・?cam=side（真横から 追う。足の すべりを 見る）
//   sheetmodel.json の stride: [歩き, 走り] … 足が すべらない 進む 長さ（m／位相 1 rad。tools/motion.mjs gait で はかる）
import * as THREE from 'three';
const q = new URLSearchParams(location.search), $ = id => document.getElementById(id), S = Math.sin, C = Math.cos, TAU = Math.PI * 2, clamp = (v, a, b) => Math.max(a, Math.min(b, v)), wrap = a => Math.atan2(S(a), C(a));
document.head.insertAdjacentHTML('beforeend', `<style>
html,body{margin:0;height:100%;background:#15120f;overflow:hidden;font:14px/1.6 sans-serif;color:#efe6d4;overscroll-behavior:none;-webkit-user-select:none;user-select:none;-webkit-touch-callout:none}
canvas{position:fixed;left:50%;top:50%;transform:translate(-50%,-50%);image-rendering:pixelated;touch-action:none}
.bar{position:fixed;left:0;right:0;display:flex;gap:8px;justify-content:center;flex-wrap:wrap;pointer-events:none}
#top{top:max(10px,env(safe-area-inset-top));justify-content:flex-start;padding:0 12px}#fx{margin-left:auto}#bot{bottom:max(12px,env(safe-area-inset-bottom))}
button{font:inherit;color:inherit;background:#2c241cd9;border:1px solid #8a765a;border-radius:4px;padding:6px 14px;min-height:44px;pointer-events:auto;touch-action:manipulation}
button.on{background:#2a6f69;color:#fff}button:focus-visible{outline:2px solid #ffd98a;outline-offset:2px}
#help{transition:opacity .8s;padding:4px 12px;background:#1a1510c0;border-radius:4px}
#stick,#jump{position:fixed;bottom:calc(28px + env(safe-area-inset-bottom));border-radius:50%;border:2px solid #efe6d499;background:#1a151066;touch-action:none}
#stick{left:24px;width:124px;height:124px}#stick i{position:absolute;left:37px;top:37px;width:50px;height:50px;border-radius:50%;background:#efe6d4aa}
#jump{right:28px;width:88px;height:88px;padding:0;font-size:16px}
[hidden]{display:none!important}
</style>`);
document.body.insertAdjacentHTML('beforeend', `<div id="top" class="bar"><button id="mV">見る</button><button id="mP">動かす</button><button id="fx">昔の 見え方</button></div>
<div id="bot" class="bar"><button data-m="0">立つ</button><button data-m=".5">歩く</button><button data-m="1">走る</button><span id="help" hidden>WASD・矢印: 歩く　＋Shift: 走る　Space: 跳ぶ　ドラッグ: カメラ</span></div>
<div id="stick" hidden><i></i></div><button id="jump" hidden>跳ぶ</button>`);
const DEMO = q.get('demo') === '1', TOUCH = matchMedia('(pointer: coarse)').matches || q.get('touch') === '1', UI = q.get('ui') !== '0'; if (!UI) document.head.insertAdjacentHTML('beforeend', '<style>.bar,#stick,#jump{display:none!important}</style>');
let mode = 'view', move = +(q.get('move') ?? .5), fx = q.get('fx') !== '0', yaw = +(q.get('yaw') ?? .6), drag = null; const spin = q.get('yaw') === null;

// ---- 人 ----
const CFG = await (await fetch('sheetmodel.json')).json(), out = CFG.out || 'model'; document.title = CFG.name + 'の 調整室';
const renderer = new THREE.WebGLRenderer({ antialias: false }); document.body.prepend(renderer.domElement); const cv = renderer.domElement; renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFShadowMap;
const H = await RIG(THREE, out + '.json', { face: false }); window.__H = H; const HT = (H.json.sheet.GROUND - H.json.sheet.top) * H.json.sheet.s, hip = H.parts.root.position.y;
const img = new Image(); img.src = out + '.png'; await img.decode();
const tex = k => { const c = document.createElement('canvas'); c.width = Math.round(img.width * k); c.height = Math.round(img.height * k); const g = c.getContext('2d'); g.imageSmoothingEnabled = false; g.drawImage(img, 0, 0, c.width, c.height);
  const t = new THREE.CanvasTexture(c); t.magFilter = t.minFilter = THREE.NearestFilter; t.generateMipmaps = false; t.colorSpace = THREE.NoColorSpace; return t; };
const TX = [tex(1), tex(.5)], U = { map: { value: TX[1] }, fx: { value: 1 }, res: { value: new THREE.Vector2(320, 240) } };
const BAYER = `float bayer(vec2 p){ vec2 a = mod(p, 2.), b = mod(floor(p * .5), 2.); return (4. * mod(2. * a.x + 3. * a.y, 4.) + mod(2. * b.x + 3. * b.y, 4.)) / 16.; }`;
const VS = `uniform float fx; uniform vec2 res; varying vec3 vUv; varying vec3 vCol; varying float vZ;
#ifdef GROUND
attribute vec3 color;
#endif
void main(){ vec4 p = projectionMatrix * modelViewMatrix * vec4(position, 1.); vZ = p.w;
  if (fx > .5 && p.w > 0.) p.xy = (floor(p.xy / p.w * res * .5) + .5) / (res * .5) * p.w;
  float w = fx > .5 ? p.w : 1.; vUv = vec3(uv * w, w); vCol = vec3(1.);
#ifdef GROUND
  vCol = color;
#endif
  gl_Position = p; }`;
const FS = `uniform sampler2D map; uniform float fx; varying vec3 vUv; varying vec3 vCol; varying float vZ;
${BAYER}
void main(){ vec3 c;
#ifdef GROUND
  c = mix(vCol, vec3(.60, .50, .40), smoothstep(3.2, 7., vZ));
#else
  c = texture2D(map, vUv.xy / vUv.z).rgb;
#endif
  if (fx > .5) c = floor(c * 31. + bayer(floor(gl_FragCoord.xy))) / 31.;
  gl_FragColor = vec4(c, 1.); }`;
const mat = new THREE.ShaderMaterial({ uniforms: U, vertexShader: VS, fragmentShader: FS }); for (const m of H.meshes) { m.material = mat; m.castShadow = false; }

// ---- 見る: 無地の 床の 上で 回す ----
const vScene = new THREE.Scene(), vCam = new THREE.PerspectiveCamera(28, 4 / 3, .1, 30); let ground;
{ const pos = [], col = [], uv = [], N = 14, s = .5; let r = 7; const rnd = () => (r = r * 16807 % 2147483647) / 2147483647;
  for (let i = -N; i < N; i++) for (let j = -N; j < N; j++) { const k = .30 + rnd() * .07, c = [k * 1.18, k, k * .8], a = [i * s, 0, j * s], b = [i * s + s, 0, j * s], d = [i * s, 0, j * s + s], e = [i * s + s, 0, j * s + s];
    for (const v of [a, d, b, b, d, e]) { pos.push(...v); col.push(...c); uv.push(0, 0); } }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('color', new THREE.Float32BufferAttribute(col, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
  ground = new THREE.Mesh(g, new THREE.ShaderMaterial({ uniforms: U, vertexShader: VS, fragmentShader: FS, defines: { GROUND: 1 } })); ground.position.y = -.01; vScene.add(ground); vScene.background = new THREE.Color().setRGB(.60, .50, .40, THREE.SRGBColorSpace); }
const shadowMat = new THREE.MeshBasicMaterial({ color: 0x1a140f, transparent: true, opacity: .5, depthWrite: false }), blob = new THREE.Mesh(new THREE.CircleGeometry(HT * .23, 10), shadowMat); blob.rotation.x = -Math.PI / 2;

// ---- 動かす: 押した ときに はじめて フィールドを 読む ----
const pCam = new THREE.PerspectiveCamera(46, 4 / 3, .15, 520); let F = null, loading = null;
const script = u => new Promise((ok, ng) => { const s = document.createElement('script'); s.src = new URL('../../' + u, import.meta.url).href; s.onload = ok; s.onerror = () => ng(new Error(u + ' を 読めません')); document.head.appendChild(s); });
const loadField = () => loading ||= (async () => { await script('game-looks-7/kit.js'); await script('game-looks-7/retro.js'); await Promise.all(['game-looks-8/pack-ruins.js', 'game-looks-8/pack-fantasy-town.js', 'game-looks-10/giant-colossus.js'].map(script));
  const f = (await import('./field.js')).FIELD(THREE), seen = new Set();   // フィールドの 材質にも 同じ 色の 段と ディザを かける
  f.scene.traverse(o => { for (const m of [o.material].flat()) if (m && !seen.has(m)) { seen.add(m); const f0 = m.onBeforeCompile, k0 = m.customProgramCacheKey(); m.onBeforeCompile = (sh, r) => { f0.call(m, sh, r); sh.uniforms.psFx = U.fx; if (m.alphaTest > 0) sh.fragmentShader = sh.fragmentShader.replace('#include <normal_fragment_begin>', THREE.ShaderChunk.normal_fragment_begin.replace('gl_FrontFacing ? 1.0 : - 1.0', '1.0'));   /* 草の 板は うらも 同じ 明るさ */ sh.fragmentShader = 'uniform float psFx;\n' + BAYER + '\n' + sh.fragmentShader.replace('#include <dithering_fragment>', '#include <dithering_fragment>\nif (psFx > .5) gl_FragColor.rgb = floor(gl_FragColor.rgb * 31. + bayer(floor(gl_FragCoord.xy))) / 31.;'); }; m.customProgramCacheKey = () => k0 + '|ps'; m.needsUpdate = true; } });
  return f; })();

// ---- 画面の 大きさと ボタン ----
function fit() { const w = innerWidth, h = innerHeight, d = Math.min(3, devicePixelRatio || 1); let W, Ht, cw, ch;
  if (mode === 'view') { const k = Math.min(w / 320, h / 240), kk = k >= 1 ? Math.floor(k * 2) / 2 : k; cw = 320 * kk; ch = 240 * kk; W = 320; Ht = 240; }
  else { const k = Math.max(1, Math.round(Math.min(w, h) * d / 240)) / d; W = Math.ceil(w / k); Ht = Math.ceil(h / k); cw = W * k; ch = Ht * k; }   // 画面 いっぱい。1 ドットは 画面の 画素の ちょうど 整数倍
  if (fx) renderer.setPixelRatio(1), renderer.setSize(W, Ht, false); else renderer.setPixelRatio(Math.min(2, d)), renderer.setSize(cw, ch, false);
  cv.style.width = cw + 'px'; cv.style.height = ch + 'px'; U.res.value.set(W, Ht); if (F) F.R.U.snap.value.set(fx ? W / 2 : 0, fx ? Ht / 2 : 0);
  pCam.aspect = cw / ch; pCam.fov = pCam.aspect < 1 ? 60 : 46; pCam.updateProjectionMatrix(); }
const bs = [...document.querySelectorAll('[data-m]')];
function ui() { const P = mode === 'play'; bs.forEach(b => { b.hidden = P; b.classList.toggle('on', +b.dataset.m === move); }); $('mV').classList.toggle('on', !P); $('mP').classList.toggle('on', P); $('fx').classList.toggle('on', fx); $('help').hidden = !P || TOUCH; $('stick').hidden = $('jump').hidden = !P || !TOUCH; U.fx.value = fx ? 1 : 0; U.map.value = TX[fx ? 1 : 0]; fit(); }
async function setMode(m) { if (m === 'play' && !F) { $('mP').textContent = '読みこみ中…'; try { F = await loadField(); } catch (e) { loading = null; $('mP').textContent = '読めません（もう一度）'; throw e; } $('mP').textContent = '動かす'; st.y = F.floor(st.x, st.z, 9); }
  mode = m; (m === 'play' ? F.scene : vScene).add(H.obj, blob); H.obj.position.set(0, 0, 0); H.obj.rotation.y = 0; if (m === 'view') blob.position.set(0, -.004, 0); keys.clear(); stick.x = stick.y = 0; ui(); }
bs.forEach(b => b.onclick = () => { move = +b.dataset.m; ui(); }); $('fx').onclick = () => { fx = !fx; ui(); }; $('mV').onclick = () => setMode('view'); $('mP').onclick = () => setMode('play'); addEventListener('resize', fit);
document.querySelectorAll('button').forEach(b => b.addEventListener('click', () => b.blur()));   // Space が ボタンを 押さない ように

// ---- 入力 ----
const keys = new Set(), stick = { x: 0, y: 0, id: null }, view = { yaw: 0, pitch: .13, hold: 0 }; let jumpBuf = 0;
addEventListener('keydown', e => { if (mode !== 'play') return; if (/^(Arrow|Space)/.test(e.code)) e.preventDefault(); if (e.code === 'Space' && !e.repeat) jumpBuf = .14; keys.add(e.code); });
addEventListener('keyup', e => keys.delete(e.code)); addEventListener('blur', () => keys.clear());
const knob = $('stick').firstElementChild, moveKnob = e => { const r = $('stick').getBoundingClientRect(); let x = (e.clientX - r.left - r.width / 2) / 46, y = (e.clientY - r.top - r.height / 2) / 46; const l = Math.max(1, Math.hypot(x, y)); stick.x = x / l; stick.y = y / l; knob.style.transform = `translate(${stick.x * 40}px,${stick.y * 40}px)`; };
$('stick').addEventListener('pointerdown', e => { stick.id = e.pointerId; $('stick').setPointerCapture(e.pointerId); moveKnob(e); }); $('stick').addEventListener('pointermove', e => { if (e.pointerId === stick.id) moveKnob(e); });
for (const n of ['pointerup', 'pointercancel']) $('stick').addEventListener(n, () => { stick.id = null; stick.x = stick.y = 0; knob.style.transform = ''; });
$('jump').addEventListener('pointerdown', e => { e.preventDefault(); jumpBuf = .14; }); addEventListener('contextmenu', e => e.preventDefault());
cv.addEventListener('pointerdown', e => { if (drag) return; drag = { id: e.pointerId, x: e.clientX, y: e.clientY }; cv.setPointerCapture(e.pointerId); });
cv.addEventListener('pointermove', e => { if (!drag || e.pointerId !== drag.id) return; const dx = e.clientX - drag.x, dy = e.clientY - drag.y; drag.x = e.clientX; drag.y = e.clientY; if (mode === 'view') yaw += dx * .01; else { view.yaw -= dx * .006; view.pitch = clamp(view.pitch + dy * .005, -.25, 1.1); view.hold = 1.6; } });
for (const n of ['pointerup', 'pointercancel']) cv.addEventListener(n, e => { if (drag && e.pointerId === drag.id) drag = null; });

// ---- 主役の 動き ----
//   歩きは 1.9 m/s（足の すべらない 速さ）。走りは 位相の 速さ 14.3 rad/秒 で 足が すべらない 速さ。跳ぶ 高さは 約 .8 m
const SW = CFG.stride?.[0] ?? hip * .33, SR = CFG.stride?.[1] ?? hip * .72, WALK = 1.9, RUN = SR * 14.3, V0 = 4.95, GR = 15.2, RAD = .26;
const st = { x: 0, y: 0, z: 5, vy: 0, vis: 0, ry: Math.PI, sp: 0, ph: 0, s: 'ground', jt: 0, w: 0, p: 0, run: 0, lead: 'R', air: 0, dust: 0, moved: 0 }; window.__S = st; window.__V = a => { view.yaw = a; view.hold = 9; };   // 確かめる 道具用
const DEMOS = [[0, 0, 1.5], [1.2, 1.5, 4], [2, 4, 5.6], [0, 5.6, 6.4], [0, 6.4, 7.6]];   // 自動: 立つ → 歩く → 走る（途中で 跳ぶ）→ 止まる → その場で 跳ぶ
let demoT = 0; const demoJump = new Set();
function input(dt) { let x = 0, y = 0, run = false; if (DEMO) { demoT += dt; const a = demoT; if (a > 1.5 && a < 6.2) y = 1; run = a > 3.6; for (const j of [4.6, 7.2]) if (a > j && !demoJump.has(j)) { demoJump.add(j); jumpBuf = .14; } if (a > 9) { demoT = 0; demoJump.clear(); } return [x, y, run]; }
  const k = (...c) => c.some(n => keys.has(n)) ? 1 : 0; x = k('KeyD', 'ArrowRight') - k('KeyA', 'ArrowLeft'); y = k('KeyW', 'ArrowUp') - k('KeyS', 'ArrowDown'); run = !!k('ShiftLeft', 'ShiftRight');
  if (stick.x || stick.y) { x = stick.x; y = -stick.y; const l = Math.hypot(x, y); run = l > .8; const m = run ? 1 : l < .15 ? 0 : clamp(l / .6, .4, 1); x *= m / (l || 1); y *= m / (l || 1); }
  const l = Math.hypot(x, y); return l > 1 ? [x / l, y / l, run] : [x, y, run]; }
function step(t, dt) { const [ix, iy, run] = input(dt), m = Math.hypot(ix, iy); if (m > .1 && (st.moved += dt) > 6) $('help').style.opacity = 0;   // 6 秒 動かしたら 説明を 消す
  const dir = Math.atan2(-S(view.yaw) * iy + C(view.yaw) * ix, -C(view.yaw) * iy - S(view.yaw) * ix), onG = st.s === 'ground' || st.s === 'land' || st.s === 'pre';
  jumpBuf = Math.max(0, jumpBuf - dt); const wet = onG && F.water(st.x, st.z) > st.y + .15, stand = st.s === 'land' && st.run < .3 && st.p < 3.9;   // その場の 着地は 沈む あいだ 動かない
  const want = stand ? 0 : m * (run ? RUN : WALK) * (wet ? .6 : 1); st.sp += (want - st.sp) * Math.min(1, dt * (st.s === 'air' ? 2.2 : want > st.sp ? 6 : 10)); if (m < .05 && st.sp < .06) st.sp = 0;
  if (m > .05) st.ry += wrap(dir - st.ry) * Math.min(1, dt * (st.s === 'air' ? 3.5 : 11));
  const p = { x: st.x + S(st.ry) * st.sp * dt, z: st.z + C(st.ry) * st.sp * dt }; F.push(p, RAD, st.y); const go = Math.hypot(p.x - st.x, p.z - st.z) / (dt || 1); st.x = p.x; st.z = p.z; if (go < st.sp * .5) st.sp = Math.max(go, st.sp - dt * 14);   // かべに 当たったら 足も 止まる
  const g = F.floor(st.x, st.z, st.y);
  // 跳ぶ: ため（短い）→ ふみきり → 空中（放物線）→ 着地。ふちから 落ちる ときは 空中の 下りから
  const ready = st.s === 'ground' || (st.s === 'land' && st.p > 3.5) || (st.s === 'air' && st.air < .1 && st.fell);
  if (jumpBuf > 0 && ready) { jumpBuf = 0; const c = ((st.ph / TAU + .5) % 1 + 1) % 1; st.run = clamp((st.sp - .8) / (RUN * .55), 0, 1); st.lead = c < .5 ? 'L' : 'R'; st.s = 'pre'; st.jt = 0; st.fell = false; }
  if (st.s === 'pre') { const T = L(.13, .06, st.run); st.jt += dt; st.p = Math.min(1, st.jt / T); st.w = Math.max(st.w, Math.min(1, st.p * 1.6)); const edge = st.y - g > STEPDOWN; if (!edge) st.y = g; if (st.jt >= T || edge) {   /* ための あいだに ふちを こえたら、落とさずに すぐ ふみきる */ st.s = 'air'; st.vy = V0; st.air = 0; st.p = 1; puff(4); } }
  else if (st.s === 'air') { st.air += dt; st.vy -= GR * dt; st.y += st.vy * dt; st.w = Math.min(1, st.w + dt * 9); st.p = st.vy > 0 ? 2 - Math.min(1, st.vy / V0) : 2 + Math.min(.98, -st.vy / V0);
    if (st.vy <= 0 && st.y <= g) { st.hit = clamp(-st.vy / V0, .3, 1.3); st.y = g; st.vy = 0; st.s = 'land'; st.jt = 0; st.p = 3; st.w = Math.min(1, st.w * Math.min(1, st.hit)); if (st.run > .3) st.ph = st.lead === 'R' ? -Math.PI : 0; puff(6); } }   // 着いた 足から 走りの つづきへ
  else { if (st.s === 'land') { const T = L(.42, .2, st.run); st.jt += dt; st.p = 3 + 2 * Math.min(1, st.jt / T); if (st.p > 3.8) st.w = Math.min(st.w, 1 - (st.p - 3.8) / 1.2); if (st.jt >= T) { st.s = 'ground'; st.w = 0; } }
    if (st.y - g > STEPDOWN) { st.s = 'air'; st.air = 0; st.vy = 0; st.fell = true; st.run = clamp(st.sp / (RUN * .7), 0, 1); st.w = 0; st.p = 2; st.lead = ((st.ph / TAU + .5) % 1 + 1) % 1 < .5 ? 'L' : 'R'; } else st.y = g; }
  st.vis = st.s === 'air' ? st.y : st.vis + (st.y - st.vis) * Math.min(1, dt * 20);   // 段を のぼる とき 体を なめらかに
  const sp = st.sp, mv = sp <= WALK ? .5 * sp / WALK : .5 + .5 * Math.min(1, (sp - WALK) / (RUN - WALK)), stride = mv <= .5 ? SW : L(SW, SR, (mv - .5) * 2); if (st.s !== 'air') st.ph += sp / stride * dt;
  H.obj.position.set(st.x, st.vis, st.z); H.obj.rotation.y = st.ry; H.pose(t, { move: mv, phase: st.ph, jump: st.w > 0 ? { p: st.p, w: st.w, run: st.run, lead: st.lead } : undefined });
  const fl = F.floor(st.x, st.z, st.y); blob.position.set(st.x, fl + .03, st.z); blob.scale.setScalar(clamp(1 - (st.y - fl) * .22, .45, 1)); shadowMat.opacity = .5;
  if (st.s === 'ground' && sp > RUN * .6 && (st.dust += dt) > .13) { st.dust = 0; puff(1); } }
const STEPDOWN = .42, L = (a, b, k) => a + (b - a) * k;
function puff(n) { for (let i = 0; i < n; i++) F.fx.emit('puff', st.x - S(st.ry) * .2, st.y + .06, st.z - C(st.ry) * .2, { size: .2, life: .4, vy: .3, grow: 1.2, spread: n > 1 ? .3 : .08, tint: '#ecd9b4' }); }
const look = new THREE.Vector3(st.x, 1, st.z), cp = new THREE.Vector3(); let dist = 3.6;
function camera(dt) { view.hold = Math.max(0, view.hold - dt); if (!drag && !view.hold && st.sp > .4) { const d = wrap(st.ry + Math.PI - view.yaw); if (Math.abs(d) < 2.5) view.yaw += d * Math.min(1, dt * (st.sp > WALK * 1.2 ? 1.3 : .8)); }   // さわって いない ときは ゆっくり うしろへ 回る
  const k = Math.min(1, dt * 14), ky = Math.min(1, dt * (st.s === 'air' ? 5 : 9)); look.x += (st.x - look.x) * k; look.z += (st.z - look.z) * k; look.y += (st.y + HT * .8 - look.y) * ky;
  const D = (pCam.aspect < 1 ? 2.75 : 2.55) * HT, cy = q.get('cam') === 'side' ? st.ry + Math.PI / 2 : view.yaw, cx = S(cy) * C(view.pitch), cz = C(cy) * C(view.pitch), sy = S(view.pitch); let far = D;
  for (let i = 1; i <= 14; i++) { const d = D * i / 14; if (d > .7 && F.blocked(look.x + cx * d, look.y + sy * d, look.z + cz * d)) { far = Math.max(.9, d - D / 14); break; } }
  dist += (far - dist) * Math.min(1, dt * (far < dist ? 18 : 3)); cp.set(look.x + cx * dist, look.y + sy * dist, look.z + cz * dist); pCam.position.copy(cp); pCam.lookAt(look.x, look.y + .12, look.z); }

// ---- 毎コマ ----
if (q.get('at')) { const a = q.get('at').split(',').map(Number); st.x = a[0]; st.z = a[1]; if (a[2] !== undefined) { st.ry = a[2] * Math.PI / 180; view.yaw = st.ry + Math.PI; } look.set(st.x, 1, st.z); }   // ?at=x,z,向き（度）… 始める 所
if (q.get('play') === '1' || DEMO) await setMode('play'); else await setMode('view');
st.vis = st.y; look.y = st.y + HT * .8;
let last = performance.now(), ph = 0, mv = move, gz = 0;
requestAnimationFrame(function loop(now) {
  const dt = Math.min(.05, Math.max(0, now - last) / 1000), t = now / 1000; last = now;
  if (mode === 'play') { step(t, dt); camera(dt); F.tick(t, dt, st); renderer.render(F.scene, pCam); }
  else { mv += (move - mv) * Math.min(1, dt * 8); if (Math.abs(mv - move) < .002) mv = move; const sp = mv <= .5 ? WALK * mv * 2 : L(WALK, RUN, mv * 2 - 1); ph += sp / (mv <= .5 ? SW : L(SW, SR, mv * 2 - 1)) * dt; H.pose(t, { move: mv, phase: ph });
    gz = (gz + dt * sp) % 1; ground.position.z = -gz; if (spin && !drag) yaw += dt * .4;   // 地面を うしろへ 流す（足の 速さと 同じ）
    vCam.position.set(S(yaw) * HT * 2.3, HT * .8, C(yaw) * HT * 2.3); vCam.lookAt(0, HT * .487, 0); renderer.render(vScene, vCam); }
  requestAnimationFrame(loop);
});
