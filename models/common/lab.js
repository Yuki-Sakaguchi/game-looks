// 調整室（どの 人でも 同じ）。models/lab.html?m=<id>（id は models/list.json）か、人の フォルダの lab.html から 開く。名前と 書き出しの 名前は その フォルダの sheetmodel.json から。
//   「見る」… 昔の 3D ゲーム機の 見え方で 回して 見る（立つ・歩く・走る）。「動かす」… 遺跡の 草原（field.js）を 3 人称の カメラで 操作する（立つ・歩く・走る・跳ぶ）
//   「動きを 調整」… 動きの 設定（rig.js の RIG.MOTION）を つまみで かえる。きほん ← 性格の ひな形 ← この人だけの 数。この ブラウザに 残り、「設定を コピー」の 中身を models/motions.json に 入れると みんなに きく
//   見え方: 粗い 画面を そのまま 大きく（1 ドットは 約 2.5px、スマホの 大きさでは 約 1.67px。映る ものは かわらない）／頂点を 画素に そろえる（ふるえる）／人の テクスチャは 半分の 大きさで 遠近の 直しなし（ゆがむ）／色 15 bit と 4×4 の ディザ
//   ?play=1（動かす から 始める）・?move=0〜1・?yaw=・?fx=0（ふつうの 見え方）・?ui=0（ボタンを 消す）・?demo=1（動かす を 自動で 遊ばせる。撮る とき）・?cam=side（真横から 追う。足の すべりを 見る）
//   ?type=elder など（性格の ひな形を ためす）・?tune=1（調整を ひらいて 始める）
import * as THREE from 'three';
import { LOAD } from './loading.js';
const q = new URLSearchParams(location.search), $ = id => document.getElementById(id), S = Math.sin, C = Math.cos, TAU = Math.PI * 2, clamp = (v, a, b) => Math.max(a, Math.min(b, v)), wrap = a => Math.atan2(S(a), C(a));
document.head.insertAdjacentHTML('beforeend', `<style>
html,body{margin:0;height:100%;background:#15120f;overflow:hidden;font:14px/1.6 sans-serif;color:#efe6d4;overscroll-behavior:none;-webkit-user-select:none;user-select:none;-webkit-touch-callout:none}
canvas{position:fixed;left:50%;top:50%;transform:translate(-50%,-50%);image-rendering:pixelated;touch-action:none}
.bar{position:fixed;left:0;right:0;display:flex;gap:8px;justify-content:center;flex-wrap:wrap;pointer-events:none}
#top{top:max(10px,env(safe-area-inset-top));justify-content:flex-start;padding:0 12px}#fx{margin-left:auto}#bot{bottom:max(12px,env(safe-area-inset-bottom))}
button{font:inherit;color:inherit;background:#2c241cd9;border:1px solid #8a765a;border-radius:4px;padding:6px 14px;min-height:44px;pointer-events:auto;touch-action:manipulation}
#tune{position:fixed;right:max(12px,env(safe-area-inset-right));top:66px;max-height:calc(100vh - 142px);width:min(300px,calc(100vw - 24px));overflow:auto;background:#1a1510ee;border:1px solid #8a765a;border-radius:4px;padding:10px 14px;box-sizing:border-box;overscroll-behavior:contain}
#tune select,#tune input[type=range]{width:100%;font:inherit;accent-color:#3b9a92;margin:0}#tune select{color:inherit;background:#2c241c;border:1px solid #8a765a;border-radius:4px;min-height:40px;padding:0 8px}
#tune summary{cursor:pointer;padding:8px 0;font-weight:700}#tune details{border-top:1px solid #8a765a55}#tune label{display:block;margin:0 0 8px}#tune label span{display:flex;justify-content:space-between}#tune label.mod output{color:#ffd98a}#tune input[type=range]{height:26px;touch-action:pan-y}
#tune .row{display:flex;gap:8px;margin:10px 0 4px}#tune .row button{flex:1;padding:6px 4px}#tune p{margin:8px 0;color:#c9bda6;font-size:12px}
@media (max-width:600px){#top{gap:6px}#top button,#top a{padding:6px 9px;font-size:13px}#tune{left:12px;right:12px;width:auto;top:auto;bottom:calc(72px + env(safe-area-inset-bottom));max-height:none;height:36vh}#tune.p{bottom:calc(166px + env(safe-area-inset-bottom));height:30vh}}
a.b{color:inherit;text-decoration:none;background:#2c241cd9;border:1px solid #8a765a;border-radius:4px;padding:6px 14px;min-height:44px;box-sizing:border-box;line-height:30px;pointer-events:auto}
button.on{background:#2a6f69;color:#fff}button:focus-visible{outline:2px solid #ffd98a;outline-offset:2px}
#help{transition:opacity .8s;padding:4px 12px;background:#1a1510c0;border-radius:4px}
#stick,#jump{position:fixed;bottom:calc(28px + env(safe-area-inset-bottom));border-radius:50%;border:2px solid #efe6d499;background:#1a151066;touch-action:none}
#stick{left:24px;width:124px;height:124px}#stick i{position:absolute;left:37px;top:37px;width:50px;height:50px;border-radius:50%;background:#efe6d4aa}
#jump{right:28px;width:88px;height:88px;padding:0;font-size:16px}
[hidden]{display:none!important}
</style>`);
document.body.insertAdjacentHTML('beforeend', `<div id="top" class="bar"><a class="b" id="list">一覧</a><button id="mV">見る</button><button id="mP">動かす</button><button id="tn">動きを調整</button><button id="fx">昔の 見え方</button></div>
<div id="bot" class="bar"><button data-m="0">立つ</button><button data-m=".5">歩く</button><button data-m="1">走る</button><span id="help" hidden>WASD・矢印: 歩く　＋Shift: 走る　Space: 跳ぶ　ドラッグ: カメラ</span></div>
<div id="stick" hidden><i></i></div><button id="jump" hidden>跳ぶ</button><div id="tune" hidden></div>`);
const DEMO = q.get('demo') === '1', TOUCH = matchMedia('(pointer: coarse)').matches || q.get('touch') === '1', UI = q.get('ui') !== '0'; if (!UI) document.head.insertAdjacentHTML('beforeend', '<style>.bar,#stick,#jump,#tune{display:none!important}</style>');
let mode = 'view', move = +(q.get('move') ?? .5), fx = q.get('fx') !== '0', yaw = +(q.get('yaw') ?? .6), drag = null; const spin = q.get('yaw') === null;

// ---- 人 ----
const START = q.get('play') === '1' || DEMO ? .45 : 1;   // すぐ「動かす」なら、人の ぶんは 棒の 半分より 手前
await LOAD.to(.3 * START, '人を 読んで います');
const got1 = new Map(), script = u => { if (!got1.has(u)) got1.set(u, new Promise((ok, ng) => { const s = document.createElement('script'); s.src = new URL('../../' + u, import.meta.url).href; s.onload = ok; s.onerror = () => { got1.delete(u); ng(new Error(u + ' を 読めません')); }; document.head.appendChild(s); })); return got1.get(u); };   // 読めた 物は 2 度 読まない（もう一度 の とき）
const json = u => fetch(new URL('../' + u, import.meta.url), { cache: 'no-cache' }).then(r => r.json()), [LIST, MOTIONS] = await Promise.all([json('list.json'), json('motions.json'), script('models/common/rig.js')]);
const ROOT = new URL('../../', import.meta.url).href, HERE = decodeURIComponent(location.href.split(/[?#]/)[0].replace(/[^/]*$/, '')), ITEM = q.get('m') ? LIST.find(x => x.id === q.get('m')) : LIST.find(x => x.dir && ROOT + x.dir + '/' === HERE) || { id: HERE.slice(ROOT.length), dir: HERE.slice(ROOT.length, -1) };
$('list').href = ROOT + 'models/index.html'; if (!ITEM) { $('top').insertAdjacentHTML('beforeend', '<span id="help">この モデルは 見つかりません。一覧から えらんで ください</span>'); await LOAD.close(); throw new Error('モデルが ない: ' + q.get('m')); }
const renderer = new THREE.WebGLRenderer({ antialias: false }); document.body.prepend(renderer.domElement); const cv = renderer.domElement; renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFShadowMap;
let H; if (ITEM.clip) H = await (await import('./clip-rig.js')).CLIP(THREE, ROOT + ITEM.clip); else { const D = ROOT + ITEM.dir + '/', CFG = await (await fetch(D + 'sheetmodel.json')).json(); ITEM.name ||= CFG.name; H = await RIG(THREE, D + (CFG.out || 'model') + '.json', { face: false, ...CFG.rig }); H.height = (H.json.sheet.GROUND - H.json.sheet.top) * H.json.sheet.s; }
await LOAD.to(.7 * START); window.__H = H; document.title = ITEM.name + 'の 調整室'; let img = H.image; if (!img) { img = new Image(); img.src = ROOT + ITEM.dir + '/' + H.json.texture; await img.decode(); }
// 動きの 設定: リポジトリの models/motions.json。この ブラウザで いじった 物が あれば そちら
const KEY = 'model-motion:' + ITEM.id, clone = o => JSON.parse(JSON.stringify(o || {})); let spec = clone(MOTIONS[ITEM.id]), HT = H.height; try { const s = localStorage.getItem(KEY); if (s && !DEMO) spec = JSON.parse(s); } catch { } if (q.get('type')) spec = { type: q.get('type') };
const V = {};   // 歩き・走りの 速さ（m/秒）と 進む 長さ、跳ぶ 速さ
function applyMotion() { H.setMotion(spec); [V.SW, V.SR] = H.stride; [V.WALK, V.RUN] = H.pace; V.V0 = H.jump.v0; V.GR = H.jump.g; HT = H.height * H.obj.scale.y; }
applyMotion();
const tex = k => { const c = document.createElement('canvas'); c.width = Math.round(img.width * k); c.height = Math.round(img.height * k); const g = c.getContext('2d'); g.imageSmoothingEnabled = false; g.drawImage(img, 0, 0, c.width, c.height);
  const t = new THREE.CanvasTexture(c); t.magFilter = t.minFilter = THREE.NearestFilter; t.generateMipmaps = false; t.colorSpace = THREE.NoColorSpace; t.flipY = H.flipY ?? true; return t; };
const TX = [tex(1), tex(.5)], U = { map: { value: TX[1] }, fx: { value: 1 }, res: { value: new THREE.Vector2(320, 240) } };
const BAYER = `float bayer(vec2 p){ vec2 a = mod(p, 2.), b = mod(floor(p * .5), 2.); return (4. * mod(2. * a.x + 3. * a.y, 4.) + mod(2. * b.x + 3. * b.y, 4.)) / 16.; }`;
const VS = `uniform float fx; uniform vec2 res; varying vec3 vUv; varying vec3 vCol; varying float vZ;
#ifdef GROUND
attribute vec3 color;
#endif
#include <skinning_pars_vertex>
void main(){
#include <skinbase_vertex>
#include <begin_vertex>
#include <skinning_vertex>
  vec4 p = projectionMatrix * modelViewMatrix * vec4(transformed, 1.); vZ = p.w;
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
  vec4 tx = texture2D(map, vUv.xy / vUv.z); c = tx.rgb;
#ifdef CUT
  if (tx.a < .5) discard;
#endif
#endif
  if (fx > .5) c = floor(c * 31. + bayer(floor(gl_FragCoord.xy))) / 31.;
  gl_FragColor = vec4(c, 1.); }`;
const mat = new THREE.ShaderMaterial({ uniforms: U, vertexShader: VS, fragmentShader: FS, ...(H.cut ? { defines: { CUT: 1 }, side: THREE.DoubleSide } : {}) }); for (const m of H.meshes) { m.material = mat; m.castShadow = false; }

// ---- 見る: 無地の 床の 上で 回す ----
const vScene = new THREE.Scene(), vCam = new THREE.PerspectiveCamera(28, 4 / 3, .1, 30); let ground;
{ const pos = [], col = [], uv = [], N = 14, s = .5; let r = 7; const rnd = () => (r = r * 16807 % 2147483647) / 2147483647;
  for (let i = -N; i < N; i++) for (let j = -N; j < N; j++) { const k = .30 + rnd() * .07, c = [k * 1.18, k, k * .8], a = [i * s, 0, j * s], b = [i * s + s, 0, j * s], d = [i * s, 0, j * s + s], e = [i * s + s, 0, j * s + s];
    for (const v of [a, d, b, b, d, e]) { pos.push(...v); col.push(...c); uv.push(0, 0); } }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('color', new THREE.Float32BufferAttribute(col, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
  ground = new THREE.Mesh(g, new THREE.ShaderMaterial({ uniforms: U, vertexShader: VS, fragmentShader: FS, defines: { GROUND: 1 } })); ground.position.y = -.01; vScene.add(ground); vScene.background = new THREE.Color().setRGB(.60, .50, .40, THREE.SRGBColorSpace); }
const shadowMat = new THREE.MeshBasicMaterial({ color: 0x1a140f, transparent: true, opacity: .5, depthWrite: false }), blob = new THREE.Mesh(new THREE.CircleGeometry(H.height * .23, 10), shadowMat); blob.rotation.x = -Math.PI / 2;

// ---- 動かす: 押した ときに はじめて フィールドを 読む ----
const pCam = new THREE.PerspectiveCamera(46, 4 / 3, .15, 520); let F = null, loading = null;
const loadField = () => loading ||= (async () => { const say = '草原の 部品を 読んで います'; let n = 0; const got = () => LOAD.to(.02 + ++n * .024, say); await LOAD.to(.02, say); await script('game-looks-7/kit.js'); await got(); await script('game-looks-7/retro.js'); await got(); await Promise.all(['game-looks-8/pack-ruins.js', 'game-looks-8/pack-fantasy-town.js', 'game-looks-10/giant-colossus.js'].map(u => script(u).then(got)));
  const f = await (await import('./field.js')).FIELD(THREE, v => LOAD.to(.14 + v * .2, '草原を 組み立てて います')), seen = new Set();   // フィールドの 材質にも 同じ 色の 段と ディザを かける
  f.scene.traverse(o => { for (const m of [o.material].flat()) if (m && !seen.has(m)) { seen.add(m); const f0 = m.onBeforeCompile, k0 = m.customProgramCacheKey(); m.onBeforeCompile = (sh, r) => { f0.call(m, sh, r); sh.uniforms.psFx = U.fx; if (m.alphaTest > 0) sh.fragmentShader = sh.fragmentShader.replace('#include <normal_fragment_begin>', THREE.ShaderChunk.normal_fragment_begin.replace('gl_FrontFacing ? 1.0 : - 1.0', '1.0'));   /* 草の 板は うらも 同じ 明るさ */ sh.fragmentShader = 'uniform float psFx;\n' + BAYER + '\n' + sh.fragmentShader.replace('#include <dithering_fragment>', '#include <dithering_fragment>\nif (psFx > .5) gl_FragColor.rgb = floor(gl_FragColor.rgb * 31. + bayer(floor(gl_FragCoord.xy))) / 31.;'); }; m.customProgramCacheKey = () => k0 + '|ps'; m.needsUpdate = true; } });
  return f; })();

// ---- 画面の 大きさと ボタン ----
const DOT = 2.5, DOT_S = 5 / 3, PHONE = 500;   // 昔の 見え方の 1 ドットの 大きさ（CSS の px）。画面の 大きさに よらず 同じ 荒さに する。短い 辺が PHONE まで（スマホ）は 細かく（2.5px だと 人が つぶれる。持ち主が 2 つに 分けると 決めた）
function fit() { const w = innerWidth, h = innerHeight, d = devicePixelRatio || 1, phone = Math.min(w, h) <= PHONE; let W, Ht, k = Math.max(1, Math.round((phone ? DOT_S : DOT) * d)) / d;   // k … 1 ドット。画面の 画素の ちょうど 整数倍（だから 2.5 は 2.4〜3px に なる）
  if (mode === 'view') { const s = Math.min(w / 320, h / 240), z = s >= 1 ? Math.floor(s * 2) / 2 : s; if (phone) k = z; W = Math.round(320 * z / k); Ht = Math.round(240 * z / k); }   // 4:3 の 窓。スマホは 窓が 小さいので、いつも 320×240 ドット
  else { W = Math.ceil(w / k); Ht = Math.ceil(h / k); }   // 画面 いっぱい
  const cw = W * k, ch = Ht * k;
  if (fx) renderer.setPixelRatio(1), renderer.setSize(W, Ht, false); else renderer.setPixelRatio(Math.min(2, d)), renderer.setSize(cw, ch, false);
  const low = innerWidth <= 600 && !$('tune').hidden; $('tune').classList.toggle('p', mode === 'play' && TOUCH); cv.style.top = low && mode === 'view' ? '32%' : '';   // スマホで 調整を ひらいたら、人を 上へ
  cv.style.width = cw + 'px'; cv.style.height = ch + 'px'; U.res.value.set(W, Ht); if (F) F.R.U.snap.value.set(fx ? W / 2 : 0, fx ? Ht / 2 : 0);
  vCam.aspect = cw / ch; vCam.updateProjectionMatrix(); pCam.aspect = cw / ch; pCam.fov = pCam.aspect < 1 ? 60 : 46; if (low) pCam.setViewOffset(W, Ht, 0, Ht * .22, W, Ht); else pCam.clearViewOffset(); pCam.updateProjectionMatrix(); }
const bs = [...document.querySelectorAll('[data-m]')];
function ui() { const P = mode === 'play'; bs.forEach(b => { b.hidden = P; b.classList.toggle('on', +b.dataset.m === move); }); $('mV').classList.toggle('on', !P); $('mP').classList.toggle('on', P); $('fx').classList.toggle('on', fx); $('help').hidden = !P || TOUCH; $('stick').hidden = $('jump').hidden = !P || !TOUCH; $('stick').style.marginBottom = $('jump').style.marginBottom = ''; U.fx.value = fx ? 1 : 0; U.map.value = TX[fx ? 1 : 0]; fit(); }
// 動かす 前に、フィールドの 物を 全部 1 回 描いて おく。はじめて 画面に 入った ときに シェーダーの 準備と 絵の 送りを すると、そこで 画面が 止まる（遠くの 物・砂けむり・水の 次の 絵 など）
//   少しずつ 分けて、あいだに よみこみ画面を 進める。隠すのは layers で（visible だと 子も 消え、灯りの 数が 変わると シェーダーが 別の 物に なる）
async function warm() { const say = '描く 準備を して います', things = [], back = [], maps = new Set([...F.textures, ...TX]); F.tick(0, 0, st);
  F.scene.traverse(o => { back.push([o, o.frustumCulled, o.visible, o.layers.mask]); o.visible = true; if (!o.geometry) return; things.push(o); o.frustumCulled = false; for (const m of [o.material].flat()) if (m?.map) maps.add(m.map); });
  try { let n = 0; for (const t of maps) { renderer.initTexture(t); await LOAD.to(.34 + .08 * ++n / maps.size, say); }
    await renderer.compileAsync(F.scene, pCam); await LOAD.to(.62, say);
    for (const o of things) o.layers.mask = 0;
    for (let i = 0; i < things.length; i += 16) { const part = things.slice(i, i + 16); for (const o of part) o.layers.mask = 1; renderer.render(F.scene, pCam); for (const o of part) o.layers.mask = 0; await LOAD.to(.62 + .37 * (i + 16) / things.length, say); }
  } finally { for (const [o, f, v, l] of back) { o.frustumCulled = f; o.visible = v; o.layers.mask = l; } } renderer.render(F.scene, pCam); }
// よみこみ画面で 走る 絵: えらんだ 人の 走りの 1 周を 横から 描いて、コマを 横に ならべる
function runStrip(n = 10, z = 112) { const c = document.createElement('canvas'), g = c.getContext('2d'), cam = new THREE.PerspectiveCamera(20, 1, .1, 40), bg = vScene.background, h = HT; c.width = n * z; c.height = z;
  renderer.setPixelRatio(1); renderer.setSize(z, z, false); U.res.value.set(z, z); U.fx.value = 1; U.map.value = TX[1]; vScene.add(H.obj); blob.removeFromParent(); ground.visible = false; vScene.background = new THREE.Color('#15120f'); H.obj.position.set(0, 0, 0); H.obj.rotation.y = 0;
  cam.position.set(-h * 3.75, h * .75, h * 1.3); cam.lookAt(0, h * .53, 0); for (let i = 0; i < n; i++) { H.pose(i * .056, { move: 1, phase: i / n * TAU }); renderer.render(vScene, cam); g.drawImage(cv, i * z, 0); }
  ground.visible = true; vScene.background = bg; return c; }
let busy = false;   // よみこみ中。ふつうの 毎コマの 絵は 休む
async function setMode(m) { if (busy) return; if (m === 'play' && !F) { busy = true; LOAD.open(ITEM.name, TOUCH ? '左の 輪: 歩く・走る　右の 丸: 跳ぶ　ドラッグ: カメラ' : 'WASD・矢印: 歩く　＋Shift: 走る　Space: 跳ぶ　ドラッグ: カメラ');
    try { LOAD.runner(runStrip(), 10); const f = await loadField(); F = f; st.y = F.floor(st.x, st.z, 9); mode = 'play'; F.scene.add(H.obj, blob); fit(); await warm(); }
    catch (e) { console.error(e); F = loading = null; mode = 'view'; busy = false; LOAD.fail('草原を 読みこめませんでした。つながりを 確かめて ください', () => setMode('play'), () => setMode('view')); return; } busy = false; }
  mode = m; (m === 'play' ? F.scene : vScene).add(H.obj, blob); H.obj.position.set(0, 0, 0); H.obj.rotation.y = 0; if (m === 'view') blob.position.set(0, -.004, 0), blob.scale.setScalar(H.obj.scale.y); keys.clear(); stick.x = stick.y = 0; ui(); if (LOAD.on) LOAD.close(); }
bs.forEach(b => b.onclick = () => { move = +b.dataset.m; ui(); }); $('fx').onclick = () => { fx = !fx; ui(); }; $('mV').onclick = () => setMode('view'); $('mP').onclick = () => setMode('play'); addEventListener('resize', fit);
document.querySelectorAll('button').forEach(b => b.addEventListener('click', () => b.blur()));   // Space が ボタンを 押さない ように

// ---- 動きを 調整 ----
const GROUPS = [['body', '体つき', { height: '身長', lean: '背の 丸め', head: 'あご（下を 向く）', arms: 'わきの 開き' }], ['idle', '立つ', { pace: 'せわしなさ', breath: '息の 大きさ', sway: '体重の うつしかえ', look: '見まわす' }],
  ...[['walk', '歩く'], ['run', '走る']].map(([g, n]) => [g, n, { tempo: '足の 速さ', step: '歩はば', lift: '足を 高く 上げる', bounce: 'ひざの 沈み', arm: 'うでの ふり', lean: '前かがみ', twist: '体の ひねり', sway: '左右の ゆれ' }]), ['jump', '跳ぶ', { height: '高さ', air: '空中の 長さ', crouch: 'ための 深さ', arm: 'うでの ふり上げ' }]], MO = RIG.MOTION, DEGK = new Set(['lean', 'head', 'arms']);
function tidy(o) { const r = {}; for (const [k, v] of Object.entries(o)) if (typeof v !== 'object') { if (v) r[k] = v; } else if (Object.keys(v).length) r[k] = v; return r; }   // 空の 所を すてる
const show = (g, k, v) => g === 'body' && k === 'height' ? (v || H.height).toFixed(2) + ' m' : DEGK.has(k) ? Math.round(v) + '°' : v.toFixed(2) + ' 倍', isHeight = (g, k) => g === 'body' && k === 'height';
function save() { spec = tidy(spec); try { if (JSON.stringify(spec) === JSON.stringify(tidy(clone(MOTIONS[ITEM.id])))) localStorage.removeItem(KEY); else localStorage.setItem(KEY, JSON.stringify(spec)); } catch { } }
function marks() { const el = $('tune'); for (const i of el.querySelectorAll('input[type=range]')) { const [g, k] = i.name.split('.'), v = H.motion[g][k]; i.value = isHeight(g, k) ? v || H.height : v; const l = i.closest('label'); l.classList.toggle('mod', !!spec[g] && k in spec[g]); l.querySelector('output').textContent = show(g, k, v); } $('sp').textContent = `歩き ${V.WALK.toFixed(1)} m/秒・走り ${V.RUN.toFixed(1)} m/秒`; $('ty').value = spec.type || ''; }
function buildTune() { const el = $('tune'), ok = (g, k) => !H.tunes || H.tunes.includes(g + '.' + k);
  el.innerHTML = `<b>${ITEM.name}</b><label><span>性格の ひな形</span><select id="ty"><option value="">きほん</option>${Object.entries(MO.TYPES).map(([k, t]) => `<option value="${k}">${t.name}</option>`).join('')}</select></label><p id="sp"></p>` + (H.tunes ? '<p>この モデルは 動きの 形が ファイルに 入って いるので、身長・速さ・跳び方だけ 変えられます。</p>' : '') +
    GROUPS.map(([g, n, ks]) => { const r = Object.entries(ks).filter(([k]) => ok(g, k)); return r.length ? `<details name="tn" data-g="${g}"><summary>${n}</summary>${r.map(([k, l]) => { const [a, b] = MO.range(g, k); return `<label><span>${l}<output></output></span><input type="range" name="${g}.${k}" min="${a}" max="${b}" step="${DEGK.has(k) ? 1 : .01}"></label>`; }).join('')}</details>` : ''; }).join('') +
    '<div class="row"><button id="rs">もとに もどす</button><button id="cp">設定を コピー</button></div><p>変えた ことは この ブラウザに 残ります。つまみを 2 回 押すと、その 1 つだけ もとに もどります。</p>';
  $('ty').onchange = e => { const h = spec.body?.height; spec = e.target.value ? { type: e.target.value } : {}; if (h) spec.body = { height: h }; applyMotion(); save(); marks(); };   // ひな形を かえたら、身長の ほかは ひな形の まま から
  el.addEventListener('input', e => { const i = e.target; if (i.type !== 'range') return; const [g, k] = i.name.split('.'); (spec[g] ||= {})[k] = +i.value; applyMotion(); save(); marks(); });
  el.addEventListener('dblclick', e => { const i = e.target; if (i.type !== 'range') return; const [g, k] = i.name.split('.'); if (spec[g]) delete spec[g][k]; applyMotion(); save(); marks(); });
  el.addEventListener('toggle', e => { const g = e.target.dataset?.g; if (e.target.open && mode === 'view' && { idle: 1, walk: 1, run: 1 }[g]) { move = { idle: 0, walk: .5, run: 1 }[g]; ui(); } }, true);   // 「歩く」を ひらいたら 歩かせる
  $('rs').onclick = () => { spec = clone(MOTIONS[ITEM.id]); applyMotion(); save(); marks(); };
  $('cp').onclick = async () => { const tx = `"${ITEM.id}": ${JSON.stringify(tidy(spec))}`, b = $('cp'); try { await navigator.clipboard.writeText(tx); b.textContent = 'コピーしました'; } catch { prompt('この 文字を コピーして ください', tx); } setTimeout(() => { b.textContent = '設定を コピー'; }, 1600); };
  marks(); }
buildTune(); $('tn').onclick = () => { $('tune').hidden = !$('tune').hidden; $('tn').classList.toggle('on', !$('tune').hidden); ui(); }; if (q.get('tune') === '1') $('tn').onclick();

// ---- 入力 ----
const keys = new Set(), stick = { x: 0, y: 0, id: null }, view = { yaw: 0, pitch: .13, hold: 0 }; let jumpBuf = 0;
addEventListener('keydown', e => { if (mode !== 'play' || e.target.closest?.('#tune select')) return; if (/^(Arrow|Space)/.test(e.code)) e.preventDefault(); if (e.code === 'Space' && !e.repeat) jumpBuf = .14; keys.add(e.code); });
addEventListener('keyup', e => keys.delete(e.code)); addEventListener('blur', () => keys.clear());
const knob = $('stick').firstElementChild, moveKnob = e => { const r = $('stick').getBoundingClientRect(); let x = (e.clientX - r.left - r.width / 2) / 46, y = (e.clientY - r.top - r.height / 2) / 46; const l = Math.max(1, Math.hypot(x, y)); stick.x = x / l; stick.y = y / l; knob.style.transform = `translate(${stick.x * 40}px,${stick.y * 40}px)`; };
$('stick').addEventListener('pointerdown', e => { stick.id = e.pointerId; $('stick').setPointerCapture(e.pointerId); moveKnob(e); }); $('stick').addEventListener('pointermove', e => { if (e.pointerId === stick.id) moveKnob(e); });
for (const n of ['pointerup', 'pointercancel']) $('stick').addEventListener(n, () => { stick.id = null; stick.x = stick.y = 0; knob.style.transform = ''; });
$('jump').addEventListener('pointerdown', e => { e.preventDefault(); jumpBuf = .14; }); addEventListener('contextmenu', e => e.preventDefault());
cv.addEventListener('pointerdown', e => { if (drag) return; drag = { id: e.pointerId, x: e.clientX, y: e.clientY }; cv.setPointerCapture(e.pointerId); });
cv.addEventListener('pointermove', e => { if (!drag || e.pointerId !== drag.id) return; const dx = e.clientX - drag.x, dy = e.clientY - drag.y; drag.x = e.clientX; drag.y = e.clientY; if (mode === 'view') yaw += dx * .01; else { view.yaw -= dx * .006; view.pitch = clamp(view.pitch + dy * .005, -.25, 1.1); view.hold = 1.6; } });
for (const n of ['pointerup', 'pointercancel']) cv.addEventListener(n, e => { if (drag && e.pointerId === drag.id) drag = null; });

// ---- 主役の 動き ----
//   速さは 人ごと（H.pace。足が すべらない 長さ H.stride と 足の 速さから 出る）。跳ぶ 高さは きほんで 約 .8 m
const RAD = .26;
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
  const want = stand ? 0 : m * (run ? V.RUN : V.WALK) * (wet ? .6 : 1); st.sp += (want - st.sp) * Math.min(1, dt * (st.s === 'air' ? 2.2 : want > st.sp ? 6 : 10)); if (m < .05 && st.sp < .06) st.sp = 0;
  if (m > .05) st.ry += wrap(dir - st.ry) * Math.min(1, dt * (st.s === 'air' ? 3.5 : 11));
  const p = { x: st.x + S(st.ry) * st.sp * dt, z: st.z + C(st.ry) * st.sp * dt }; F.push(p, RAD, st.y); const go = Math.hypot(p.x - st.x, p.z - st.z) / (dt || 1); st.x = p.x; st.z = p.z; if (go < st.sp * .5) st.sp = Math.max(go, st.sp - dt * 14);   // かべに 当たったら 足も 止まる
  const g = F.floor(st.x, st.z, st.y);
  // 跳ぶ: ため（短い）→ ふみきり → 空中（放物線）→ 着地。ふちから 落ちる ときは 空中の 下りから
  const ready = st.s === 'ground' || (st.s === 'land' && st.p > 3.5) || (st.s === 'air' && st.air < .1 && st.fell);
  if (jumpBuf > 0 && ready) { jumpBuf = 0; const c = ((st.ph / TAU + .5) % 1 + 1) % 1; st.run = clamp((st.sp - .8) / (V.RUN * .55), 0, 1); st.lead = c < .5 ? 'L' : 'R'; st.s = 'pre'; st.jt = 0; st.fell = false; }
  if (st.s === 'pre') { const T = L(.13, .06, st.run); st.jt += dt; st.p = Math.min(1, st.jt / T); st.w = Math.max(st.w, Math.min(1, st.p * 1.6)); const edge = st.y - g > STEPDOWN; if (!edge) st.y = g; if (st.jt >= T || edge) {   /* ための あいだに ふちを こえたら、落とさずに すぐ ふみきる */ st.s = 'air'; st.vy = V.V0; st.air = 0; st.p = 1; puff(4); } }
  else if (st.s === 'air') { st.air += dt; st.vy -= V.GR * dt; st.y += st.vy * dt; st.w = Math.min(1, st.w + dt * 9); st.p = st.vy > 0 ? 2 - Math.min(1, st.vy / V.V0) : 2 + Math.min(.98, -st.vy / V.V0);
    if (st.vy <= 0 && st.y <= g) { st.hit = clamp(-st.vy / V.V0, .3, 1.3); st.y = g; st.vy = 0; st.s = 'land'; st.jt = 0; st.p = 3; st.w = Math.min(1, st.w * Math.min(1, st.hit)); if (st.run > .3) st.ph = st.lead === 'R' ? -Math.PI : 0; puff(6); } }   // 着いた 足から 走りの つづきへ
  else { if (st.s === 'land') { const T = L(.42, .2, st.run); st.jt += dt; st.p = 3 + 2 * Math.min(1, st.jt / T); if (st.p > 3.8) st.w = Math.min(st.w, 1 - (st.p - 3.8) / 1.2); if (st.jt >= T) { st.s = 'ground'; st.w = 0; } }
    if (st.y - g > STEPDOWN) { st.s = 'air'; st.air = 0; st.vy = 0; st.fell = true; st.run = clamp(st.sp / (V.RUN * .7), 0, 1); st.w = 0; st.p = 2; st.lead = ((st.ph / TAU + .5) % 1 + 1) % 1 < .5 ? 'L' : 'R'; } else st.y = g; }
  st.vis = st.s === 'air' ? st.y : st.vis + (st.y - st.vis) * Math.min(1, dt * 20);   // 段を のぼる とき 体を なめらかに
  const sp = st.sp, mv = sp <= V.WALK ? .5 * sp / V.WALK : .5 + .5 * Math.min(1, (sp - V.WALK) / (V.RUN - V.WALK)), stride = mv <= .5 ? V.SW : L(V.SW, V.SR, (mv - .5) * 2); if (st.s !== 'air') st.ph += sp / stride * dt;
  H.obj.position.set(st.x, st.vis, st.z); H.obj.rotation.y = st.ry; H.pose(t, { move: mv, phase: st.ph, jump: st.w > 0 ? { p: st.p, w: st.w, run: st.run, lead: st.lead } : undefined });
  const fl = F.floor(st.x, st.z, st.y); blob.position.set(st.x, fl + .03, st.z); blob.scale.setScalar(H.obj.scale.y * clamp(1 - (st.y - fl) * .22, .45, 1)); shadowMat.opacity = .5;
  if (st.s === 'ground' && sp > V.RUN * .6 && (st.dust += dt) > .13) { st.dust = 0; puff(1); } }
const STEPDOWN = .42, L = (a, b, k) => a + (b - a) * k;
function puff(n) { for (let i = 0; i < n; i++) F.fx.emit('puff', st.x - S(st.ry) * .2, st.y + .06, st.z - C(st.ry) * .2, { size: .2, life: .4, vy: .3, grow: 1.2, spread: n > 1 ? .3 : .08, tint: '#ecd9b4' }); }
const look = new THREE.Vector3(st.x, 1, st.z), cp = new THREE.Vector3(); let dist = 3.6;
function camera(dt) { view.hold = Math.max(0, view.hold - dt); if (!drag && !view.hold && st.sp > .4) { const d = wrap(st.ry + Math.PI - view.yaw); if (Math.abs(d) < 2.5) view.yaw += d * Math.min(1, dt * (st.sp > V.WALK * 1.2 ? 1.3 : .8)); }   // さわって いない ときは ゆっくり うしろへ 回る
  const k = Math.min(1, dt * 14), ky = Math.min(1, dt * (st.s === 'air' ? 5 : 9)); look.x += (st.x - look.x) * k; look.z += (st.z - look.z) * k; look.y += (st.y + HT * .8 - look.y) * ky;
  const D = (pCam.aspect < 1 ? 2.75 : 2.55) * HT, cy = q.get('cam') === 'side' ? st.ry + Math.PI / 2 : view.yaw, cx = S(cy) * C(view.pitch), cz = C(cy) * C(view.pitch), sy = S(view.pitch); let far = D;
  for (let i = 1; i <= 14; i++) { const d = D * i / 14; if (d > .7 && F.blocked(look.x + cx * d, look.y + sy * d, look.z + cz * d)) { far = Math.max(.9, d - D / 14); break; } }
  dist += (far - dist) * Math.min(1, dt * (far < dist ? 18 : 3)); cp.set(look.x + cx * dist, look.y + sy * dist, look.z + cz * dist); pCam.position.copy(cp); pCam.lookAt(look.x, look.y + .12, look.z); }

// ---- 毎コマ ----
if (q.get('at')) { const a = q.get('at').split(',').map(Number); st.x = a[0]; st.z = a[1]; if (a[2] !== undefined) { st.ry = a[2] * Math.PI / 180; view.yaw = st.ry + Math.PI; } look.set(st.x, 1, st.z); }   // ?at=x,z,向き（度）… 始める 所
if (START < 1) await setMode('play'); else await setMode('view');
st.vis = st.y; look.y = st.y + HT * .8;
let last = performance.now(), ph = 0, mv = move, gz = 0;
requestAnimationFrame(function loop(now) {
  const dt = Math.min(.05, Math.max(0, now - last) / 1000), t = now / 1000; last = now; if (busy) return requestAnimationFrame(loop);
  if (mode === 'play') { step(t, dt); camera(dt); F.tick(t, dt, st); renderer.render(F.scene, pCam); }
  else { mv += (move - mv) * Math.min(1, dt * 8); if (Math.abs(mv - move) < .002) mv = move; const sp = mv <= .5 ? V.WALK * mv * 2 : L(V.WALK, V.RUN, mv * 2 - 1); ph += sp / (mv <= .5 ? V.SW : L(V.SW, V.SR, mv * 2 - 1)) * dt; H.pose(t, { move: mv, phase: ph });
    gz = (gz + dt * sp) % 1; ground.position.z = -gz; if (spin && !drag) yaw += dt * .4;   // 地面を うしろへ 流す（足の 速さと 同じ）
    const h = Math.max(HT, H.height); vCam.position.set(S(yaw) * h * 2.3, h * .8, C(yaw) * h * 2.3); vCam.lookAt(0, h * .487, 0); renderer.render(vScene, vCam); }
  requestAnimationFrame(loop);
});
