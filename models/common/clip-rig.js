// 骨と 動きが 入った glb（第 17 集の 主人公など）を、rig.js の 人と 同じ 使い方に する つなぎ。
//   const H = await CLIP(THREE, 'xxx.glb');  H.pose(t, { move, phase, jump })・H.setMotion・H.stride・H.pace・H.jump は rig.js と 同じ
//   動きの 形は glb の 中の idle・walk・run・jump を そのまま 使う ので、設定で きくのは H.tunes の 物だけ（身長・足の 速さ・待機の せわしなさ・跳ぶ 高さと 長さ）
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
export const CLIP = async (THREE, url) => {
  const g = await new GLTFLoader().loadAsync(url), hero = g.scene, obj = new THREE.Group(), meshes = [], TAU = Math.PI * 2, L = (a, b, k) => a + (b - a) * k; obj.add(hero);
  hero.traverse(o => { if (o.isMesh) { o.frustumCulled = false; meshes.push(o); } });
  const mix = new THREE.AnimationMixer(hero), A = {}; for (const c of g.animations) if (['idle', 'walk', 'run', 'jump'].includes(c.name)) { const a = A[c.name] = mix.clipAction(c); a.play(); a.setEffectiveWeight(0); }
  const D = k => A[k].getClip().duration, hips = hero.getObjectByName('hips'), v = new THREE.Vector3(), ex = hero.getObjectByName('hero-rig').userData.speeds;
  const put = (w, time) => { hero.position.y = 0; for (const k in A) { A[k].setEffectiveWeight(w[k] || 0); A[k].time = Math.min(D(k) - 1e-4, Math.max(0, time[k] || 0)); } mix.update(0); };
  put({ idle: 1 }, {}); hero.updateMatrixWorld(true); const hip0 = hips.getWorldPosition(v).y;
  let top = 0, low = 9; for (const m of meshes) for (let i = 0, n = m.geometry.attributes.position.count; i < n; i++) { m.getVertexPosition(i, v).applyMatrix4(m.matrixWorld); top = Math.max(top, v.y); low = Math.min(low, v.y); }
  // 跳ぶ 形の 番号 p（rig.js と 同じ: .6 ため・1 ふみきり・2 いちばん 高い・3 足が つく・3.6 沈み込み・5 もどり）→ 動きの 時刻（秒）
  const JT = [[0, 0], [.6, .14], [1, .235], [2, .47], [3, .69], [3.6, .76], [5, .933]], jt = p => { let i = 0; while (i < JT.length - 2 && p > JT[i + 1][0]) i++; const [a, s] = JT[i], [b, e] = JT[i + 1]; return L(s, e, Math.max(0, Math.min(1, (p - a) / (b - a)))); };
  let mo; const stride = [0, 0], pace = [0, 0], jump = {}, BASE = [ex.walk * D('walk') / TAU, ex.run * D('run') / TAU];
  function pose(t, o = {}) { const mv = o.move || 0, c = (((o.phase || 0) / TAU + .5) % 1 + 1) % 1, run = Math.max(0, mv * 2 - 1), walk = Math.min(1, mv * 2) - run, jw = o.jump ? Math.min(1, o.jump.w ?? 1) : 0, k = 1 - jw, it = t * mo.idle.pace;
    put({ idle: (1 - walk - run) * k, walk: walk * k, run: run * k, jump: jw }, { idle: it % D('idle'), walk: c * D('walk'), run: c * D('run'), jump: o.jump ? jt(o.jump.p) : 0 });
    if (jw) { hero.updateMatrixWorld(true); const y = hips.getWorldPosition(v).y - obj.getWorldPosition(v).y; hero.position.y = -Math.max(0, y / obj.scale.y - hip0 * 1.05); } }   // 動きの 中の 上下（空中）は 取る。高さは 呼ぶ がわが obj を 動かす
  function setMotion(spec) { mo = RIG.MOTION.merge(spec); const s = mo.body.height ? mo.body.height / top : 1; obj.scale.setScalar(s);
    [stride[0], stride[1]] = BASE.map(x => x * s); pace[0] = ex.walk * Math.sqrt(s) * mo.walk.tempo; pace[1] = ex.run * Math.sqrt(s) * mo.run.tempo; Object.assign(jump, RIG.MOTION.jump(mo)); return mo; }
  setMotion(null);
  const tex = meshes[0].material.map;
  return { obj, meshes, pose, setMotion, stride, pace, jump, height: top, image: tex.image, flipY: false, cut: true, get motion() { return mo; }, tunes: ['body.height', 'idle.pace', 'walk.tempo', 'run.tempo', 'jump.height', 'jump.air'], parts: { root: hips } };
};
