// 見回し：決めたカメラの位置はそのままで、ドラッグでカメラの向きだけを回して、場面のまわりの世界を見る。
// ページの作りは変えない。ページが毎コマ決めるカメラ（cam.position・cam.lookAt）の上に、描く直前だけ「首を回した分」を足し、描いたら元に戻す。
// だから、場面の動き・カメラの動き・サムネイル（回していない絵）はそのまま。
//
// 使い方（K.stage のすぐあとに 1 行）:
//   <script src="look-around.js"></script>
//   const { scene, cam, renderer, onResize } = K.stage({ … }); LOOK_AROUND(THREE, renderer, cam);
//
// 操作: ドラッグ（指でもマウスでも）で見回す。横は 1 周できる。たては ±80° まで。
//       ダブルクリック・ダブルタップ・「もどす」ボタン・R キーで、元の向きへゆっくり戻る。矢印キーでも回せる。
function LOOK_AROUND(THREE, renderer, cam) {
  const el = renderer.domElement, D = Math.PI / 180, LIM = 80 * D;
  let yaw = 0, pitch = 0, cy = 0, cp = 0, last = performance.now(), drag = null, down = null;
  const pts = new Map(), keys = new Set();
  el.style.touchAction = 'none'; el.style.cursor = 'grab';

  // 「もどす」ボタン。回しているときだけ出す
  const btn = document.createElement('button');
  btn.textContent = '↺ もどす';
  btn.style.cssText = 'position:fixed;right:12px;top:10px;z-index:9;font:12px/1.5 ui-monospace,Menlo,monospace;color:#fffaf0;background:rgba(0,0,0,.45);border:1px solid rgba(255,250,240,.5);border-radius:4px;padding:4px 10px;cursor:pointer;display:none';
  btn.addEventListener('click', () => { yaw = pitch = 0; });
  document.body.appendChild(btn);
  const cap = document.getElementById('cap'); if (cap) cap.textContent += '・ドラッグで見回す';

  // 1 ピクセル動かすと何度回るか：指の下の物が、だいたい指について来る量
  const perPx = () => cam.fov * D / innerHeight;
  el.addEventListener('pointerdown', e => {
    pts.set(e.pointerId, e); if (pts.size > 1) { drag = null; return; }   // 2 本指は見回さない
    drag = { x: e.clientX, y: e.clientY }; down = { x: e.clientX, y: e.clientY }; el.setPointerCapture(e.pointerId); el.style.cursor = 'grabbing';
  });
  el.addEventListener('pointermove', e => {
    if (!drag || !pts.has(e.pointerId)) return; const k = perPx();
    yaw += (e.clientX - drag.x) * k; pitch += (e.clientY - drag.y) * k; drag = { x: e.clientX, y: e.clientY };
  });
  const up = e => { pts.delete(e.pointerId); if (!pts.size) { drag = null; el.style.cursor = 'grab'; } };
  el.addEventListener('pointerup', up); el.addEventListener('pointercancel', up);
  el.addEventListener('dblclick', () => { yaw = pitch = 0; });
  let tap = 0; el.addEventListener('pointerup', e => { if (e.pointerType !== 'touch' || !down || Math.hypot(e.clientX - down.x, e.clientY - down.y) > 10) return; const n = performance.now(); if (n - tap < 300) { yaw = pitch = 0; tap = 0; } else tap = n; });
  addEventListener('keydown', e => { if (e.key === 'r' || e.key === 'R' || e.key === '0') yaw = pitch = 0; else if (e.key.startsWith('Arrow')) { keys.add(e.key); e.preventDefault(); } });
  addEventListener('keyup', e => keys.delete(e.key)); addEventListener('blur', () => keys.clear());

  const qY = new THREE.Quaternion(), qP = new THREE.Quaternion(), q0 = new THREE.Quaternion(), fwd = new THREE.Vector3();
  const AY = new THREE.Vector3(0, 1, 0), AX = new THREE.Vector3(1, 0, 0);
  const render = renderer.render.bind(renderer);
  renderer.render = (scene, camera) => {
    if (camera !== cam) return render(scene, camera);
    const n = performance.now(), dt = Math.min(.1, Math.max(0, (n - last) / 1000)); last = n;
    const kv = 1.4 * dt; if (keys.has('ArrowLeft')) yaw += kv; if (keys.has('ArrowRight')) yaw -= kv; if (keys.has('ArrowUp')) pitch += kv; if (keys.has('ArrowDown')) pitch -= kv;
    // たては、ページが向けた角度と合わせて ±80° をこえない（真上・真下で ひっくり返らない）
    cam.updateMatrixWorld(); cam.getWorldDirection(fwd); const base = Math.asin(Math.max(-1, Math.min(1, fwd.y)));
    pitch = Math.max(-LIM - base, Math.min(LIM - base, pitch));
    const a = 1 - Math.exp(-dt * (drag ? 30 : 6)); cy += (yaw - cy) * a; cp += (pitch - cp) * a;   // 指で回すときは すぐ、戻るときは ゆっくり
    if (Math.abs(yaw) < 1e-4 && Math.abs(pitch) < 1e-4 && Math.abs(cy) < 1e-3 && Math.abs(cp) < 1e-3) { yaw = pitch = cy = cp = 0; }
    btn.style.display = yaw || pitch ? 'block' : 'none';
    if (!cy && !cp) return render(scene, camera);
    // 横は 世界のたての軸で、たては カメラの横の軸で回す（ページがつけた かたむき（ロール）はそのまま）
    q0.copy(cam.quaternion); qY.setFromAxisAngle(AY, cy); qP.setFromAxisAngle(AX, cp);
    cam.quaternion.premultiply(qY).multiply(qP); cam.updateMatrixWorld();
    render(scene, camera);
    cam.quaternion.copy(q0); cam.updateMatrixWorld();
  };
}
