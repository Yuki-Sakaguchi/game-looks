# モデルを 3 面図と ならべた絵を作る（持ち主に見せる絵と、自分で 形を たしかめる絵）。
#   python3 games/07-touge-juku/tools/compare.py                     → tools/out/hero-compare-head.png（上から 3 面図・モデル・白一色。左から 正面・横・うしろの 頭）
#   python3 games/07-touge-juku/tools/compare.py --region body       → 体ぜんぶ
#   python3 games/07-touge-juku/tools/compare.py --view              → 「使った絵の向き」の段も足す（赤 正面・緑 左横・黄 右横・青 うしろ。うすい色は 1 色にした面）
#   python3 games/07-touge-juku/tools/compare.py --before HEAD       → 指定した版の モデル（前）と 白一色（前）の段も足す。前と今を くらべる
#   python3 games/07-touge-juku/tools/compare.py --angles            → tools/out/hero-angles.png（ななめ 4 方向。上が 色つき、下が 白一色）
# 撮るのは tools/cap.mjs shot。調整室 hero-lab.html の ?v=sheet は 上に 3 面図、下に 同じ ならび・同じ 大きさの 正投影の モデルを 出す。
import argparse, os, subprocess, shutil, tempfile
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..')); REPO = os.path.abspath(os.path.join(ROOT, '..', '..'))
OUT = os.path.join(REPO, 'tools', 'out'); PAGE = 'games/07-touge-juku/hero-lab.html'
REGIONS = {   # 3 面図の 画素で、正面・横・うしろ の 切りだす所
    'head': [(180, 30, 370, 215), (585, 30, 775, 215), (975, 30, 1165, 215)],
    'body': [(40, 20, 520, 740), (560, 20, 820, 740), (830, 20, 1300, 740)],
}
SH = 756   # 3 面図の 高さ（?v=sheet では この下に モデルが 出る）
ap = argparse.ArgumentParser()
ap.add_argument('--region', default='head', help='head・body か、x0,y0,x1,y1/x0,y0,x1,y1/x0,y0,x1,y1')
ap.add_argument('--view', action='store_true'); ap.add_argument('--before'); ap.add_argument('--angles', action='store_true')
ap.add_argument('--k', type=float, default=0, help='のばす倍率（既定は 大きさに 合わせる）')
a = ap.parse_args()

def shot(q, out, size='1344x1512'):
    r = subprocess.run(['node', 'tools/cap.mjs', 'shot', f'{PAGE}?{q}', out, size], cwd=REPO, capture_output=True, text=True)
    print(r.stdout.strip())
    if r.returncode: raise SystemExit(r.stdout + r.stderr)
    return Image.open(out).convert('RGB')
def font(sz):
    for f in ('/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc', '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc', '/System/Library/Fonts/ヒラギノ角ゴシック W3.ttc'):
        if os.path.exists(f): return ImageFont.truetype(f, sz)
    return ImageFont.load_default()
os.makedirs(OUT, exist_ok=True)
rows = []
cur = shot('v=sheet&ui=0', os.path.join(OUT, 'cmp-tex.png')); white = shot('v=sheet&m=white&ui=0', os.path.join(OUT, 'cmp-white.png'))
rows.append(('3面図', cur, 0))
if a.before:   # 前の版の hero.json・hero.png に いちど 入れかえて 撮り、かならず もどす
    tmp = tempfile.mkdtemp(); keep = {}
    try:
        for f in ('hero.json', 'hero.png'):
            p = os.path.join(ROOT, f); keep[f] = os.path.join(tmp, f); shutil.copy(p, keep[f])
            data = subprocess.run(['git', 'show', f'{a.before}:games/07-touge-juku/{f}'], cwd=REPO, capture_output=True, check=True).stdout
            open(p, 'wb').write(data)
        old = shot('v=sheet&ui=0', os.path.join(OUT, 'cmp-old.png')); oldw = shot('v=sheet&m=white&ui=0', os.path.join(OUT, 'cmp-oldw.png'))
    finally:
        for f, k in keep.items(): shutil.copy(k, os.path.join(ROOT, f))
        shutil.rmtree(tmp)
    rows += [('前', old, SH), ('今', cur, SH), ('前\n白一色', oldw, SH), ('今\n白一色', white, SH)]
else:
    rows += [('モデル', cur, SH), ('白一色', white, SH)]
if a.view: rows.append(('使った\n絵の向き', shot('v=sheet&m=view&ui=0', os.path.join(OUT, 'cmp-view.png')), SH))

boxes = REGIONS.get(a.region) or [tuple(map(int, b.split(','))) for b in a.region.split('/')]
k = a.k or min(2.0, 1100 / sum(b[2] - b[0] for b in boxes))
lab = 100; cws = [int((b[2] - b[0]) * k) for b in boxes]; ch = int(max(b[3] - b[1] for b in boxes) * k)
img = Image.new('RGB', (lab + sum(cws), ch * len(rows)), 'white'); d = ImageDraw.Draw(img); f = font(22)
for j, (name, im, dy) in enumerate(rows):
    d.multiline_text((8, j * ch + ch // 2 - 24), name, fill=(0, 0, 0), font=f, spacing=6); x = lab
    for b, cw in zip(boxes, cws):
        img.paste(im.crop((b[0], b[1] + dy, b[2], b[3] + dy)).resize((cw, int((b[3] - b[1]) * k)), Image.LANCZOS), (x, j * ch)); x += cw
name = a.region if a.region in REGIONS else 'custom'
out = os.path.join(OUT, f'hero-compare-{name}.png'); img.save(out); print('くらべる絵:', os.path.relpath(out, REPO))

if a.angles:   # 調整室の 回して見る（focus=head で 頭に よる）。yaw は 0 が 正面
    yaws = ['0.6', '-0.7', '2.5', '3.14']; foc = '&focus=head' if a.region == 'head' else ''
    tiles = []
    for m in ('', '&m=white'):
        for y in yaws:
            tiles.append(shot(f'ui=0{foc}&yaw={y}&pitch=0.15&move=0{m}', os.path.join(OUT, 'cmp-angle.png'), '480x480').crop((40, 40, 440, 440)))
    g = Image.new('RGB', (400 * 4, 800))
    for i, t in enumerate(tiles): g.paste(t, ((i % 4) * 400, (i // 4) * 400))
    out = os.path.join(OUT, 'hero-angles.png'); g.save(out); print('ななめの絵:', os.path.relpath(out, REPO))
for f in ('cmp-tex.png', 'cmp-white.png', 'cmp-old.png', 'cmp-oldw.png', 'cmp-view.png', 'cmp-angle.png'):
    p = os.path.join(OUT, f)
    if os.path.exists(p): os.remove(p)
