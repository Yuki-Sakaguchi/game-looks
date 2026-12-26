// 調整室の よみこみ画面。lab.html が いちばん先に 読む（three.js より 前に 出すため、ほかの 物は 読まない）。
//   LOAD.open(見出し, 使う 幅の はじめ)、await LOAD.to(0〜1, いま して いる こと)（棒を 進め、ときどき 画面に ゆずる）、LOAD.runner(コマを 横に ならべた canvas, コマ数)、LOAD.close()、LOAD.fail(文, もう一度, もどる)
//   走る 絵は CSS の transform だけで 動かす。重い 準備で JS が ふさがっても、絵は 止まらない
//   開いて いる 間は <html data-loading> が 付く（tools/cap.mjs は これが 消えるまで 待つ）
const root = document.documentElement;
document.head.insertAdjacentHTML('beforeend', `<style>
html,body{background:#15120f}
#load{position:fixed;inset:0;z-index:50;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:14px;padding:24px;box-sizing:border-box;background:#15120f;color:#efe6d4;font:14px/1.6 sans-serif;text-align:center;transition:opacity .22s;touch-action:none}
#load.out{opacity:0}#load[hidden]{display:none}
#load .run{width:168px;height:168px;overflow:hidden}#load .run canvas{position:static;transform:none;display:block;height:100%;image-rendering:pixelated;animation:lrun .56s steps(var(--n)) infinite;will-change:transform}
@keyframes lrun{to{transform:translateX(-100%)}}
#load b{font-size:18px}#load .bar2{width:min(280px,76vw);height:14px;padding:3px;border:1px solid #8a765a;border-radius:3px;box-sizing:content-box;overflow:hidden}
#load .bar2 i{display:block;height:100%;background:#3b9a92;transform-origin:0 50%;transform:scaleX(0)}
#load p{margin:0;min-height:1.6em;color:#c9bda6}#load .keys{font-size:13px}
#load button{font:inherit;color:inherit;background:#2a6f69;border:1px solid #8a765a;border-radius:4px;padding:6px 18px;min-height:44px}
@media (prefers-reduced-motion:reduce){#load .run canvas{animation:none}}
</style>`);
document.body.insertAdjacentHTML('beforeend', `<div id="load" hidden><div class="run" hidden></div><b></b><div class="bar2" role="progressbar" aria-label="よみこみ" aria-valuemin="0" aria-valuemax="100"><i></i></div><p class="now" aria-live="polite"></p><p class="keys"></p><div><button class="again" hidden>もう一度</button> <button class="back" hidden>もどる</button></div></div>`);
const el = document.getElementById('load'), $ = s => el.querySelector(s);
const clock = () => new Date().getTime();   // 確かめる 道具が performance.now と Date.now を 差しかえるので、ふつうの 時計は これで 見る
// 画面を 1 回 描かせる。裏の タブでは requestAnimationFrame が 来ないので、時間でも 先へ 進む
const breathe = () => new Promise(ok => { const t = setTimeout(ok, 60); requestAnimationFrame(() => setTimeout(() => { clearTimeout(t); ok(); })); });
let p = 0, from = 0, last = 0, hint = '', opened = 0;
const paint = () => { $('.bar2 i').style.transform = `scaleX(${p})`; $('.bar2').setAttribute('aria-valuenow', Math.round(p * 100)); };
export const LOAD = {
  get on() { return !el.hidden; },
  open(title, keys = '') { if (el.hidden) { p = 0; root.dataset.loading = '1'; el.hidden = false; el.classList.remove('out'); } from = p; $('b').textContent = title; $('.keys').textContent = keys; $('.now').textContent = ''; $('.again').hidden = $('.back').hidden = true; $('.bar2').hidden = false; opened++; paint(); },
  // v は この open からの 割合。開いた ままで 次の open を した ときは、残りの 幅を 使う（棒は もどらない）
  async to(v, text) { if (!$('.again').hidden) return; p = Math.max(p, from + (1 - from) * Math.min(1, v)); const said = text && text !== hint; if (said) $('.now').textContent = hint = text; paint(); if (said || clock() - last > 40) { await breathe(); last = clock(); } },
  runner(strip, n) { const r = $('.run'); r.replaceChildren(strip); r.style.setProperty('--n', n); r.hidden = false; },
  async close() { p = 1; hint = ''; paint(); el.classList.add('out'); await new Promise(r => setTimeout(r, 230)); el.hidden = true; delete root.dataset.loading; },
  fail(text, retry, back) { $('.now').textContent = hint = text; $('.bar2').hidden = true; $('.run').hidden = true; $('.keys').textContent = ''; const b = $('.again'); b.hidden = false; b.onclick = retry; $('.back').hidden = !back; $('.back').onclick = back; b.focus(); },
};
LOAD.open('よみこみ中'); LOAD.to(.05, '道具を 読んで います');
// はじめの よみこみ（three.js・人）で つまずいたら、だまって 止まらずに 知らせる
const stop = () => { if (LOAD.on && opened === 1 && $('.again').hidden) LOAD.fail('読みこめませんでした。つながりを 確かめて ください', () => location.reload()); };
addEventListener('error', stop, true); addEventListener('unhandledrejection', stop);
