# モデルを 3 面図と ならべた絵を作る（持ち主に見せる絵と、自分で 形を たしかめる絵）。調整室の ?v=sheet を 撮って 切りだす。
#   python3 tools/sheetmodel/compare.py --model games/07-touge-juku                 → tools/out/<out>-compare-head.png（上から 3 面図・モデル・白一色。左から 正面・横・うしろ）
#   ... --region body                     → 体ぜんぶ（切りだす所は sheetmodel.json の regions）
#   ... --region 140,270,420,520/600,270,800,520/920,250,1220,520 → 好きな所（3 面図の 画素。正面/横/うしろ）
#   ... --view                            → 「使った絵の向き」の段も足す（赤 正面・緑 左横・黄 右横・青 うしろ。うすい色は 1 色にした面）
#   ... --before HEAD                     → 指定した版の モデル（前）と 白一色（前）の段も足す。前と今を くらべる
#   ... --k 3                             → のばす 倍率（既定は 大きさに 合わせる）
import argparse, os, sys
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import Model, shot, font, Before, OUT, REPO

ap = argparse.ArgumentParser()
ap.add_argument('--model', required=True, help='モデルの フォルダ（sheetmodel.json の ある所）')
ap.add_argument('--region', default='head', help='regions の 名前か、x0,y0,x1,y1/x0,y0,x1,y1/x0,y0,x1,y1')
ap.add_argument('--view', action='store_true'); ap.add_argument('--before')
ap.add_argument('--k', type=float, default=0)
a = ap.parse_args(); m = Model(a.model)
SW, SH = Image.open(m.sheet).size   # 3 面図の 大きさ（?v=sheet では 同じ 大きさで この下に モデルが 出る）
os.makedirs(OUT, exist_ok=True); tmp = lambda n: os.path.join(OUT, f'cmp-{n}.png')
SIZE = f'{SW}x{2 * SH}'
cur = shot(m, 'v=sheet&ui=0', tmp('tex'), SIZE); white = shot(m, 'v=sheet&m=white&ui=0', tmp('white'), SIZE)
rows = [('3面図', cur, 0)]
if a.before:
    with Before(m, a.before):
        old = shot(m, 'v=sheet&ui=0', tmp('old'), SIZE); oldw = shot(m, 'v=sheet&m=white&ui=0', tmp('oldw'), SIZE)
    rows += [('前', old, SH), ('今', cur, SH), ('前\n白一色', oldw, SH), ('今\n白一色', white, SH)]
else:
    rows += [('モデル', cur, SH), ('白一色', white, SH)]
if a.view: rows.append(('使った\n絵の向き', shot(m, 'v=sheet&m=view&ui=0', tmp('view'), SIZE), SH))

boxes = m.cfg.get('regions', {}).get(a.region) or [tuple(map(int, b.split(','))) for b in a.region.split('/')]
k = a.k or min(2.0, 1100 / sum(b[2] - b[0] for b in boxes))
lab = 100; cws = [int((b[2] - b[0]) * k) for b in boxes]; ch = int(max(b[3] - b[1] for b in boxes) * k)
img = Image.new('RGB', (lab + sum(cws), ch * len(rows)), 'white'); d = ImageDraw.Draw(img); f = font(22)
for j, (name, im, dy) in enumerate(rows):
    d.multiline_text((8, j * ch + ch // 2 - 24), name, fill=(0, 0, 0), font=f, spacing=6); x = lab
    for b, cw in zip(boxes, cws):
        img.paste(im.crop((b[0], b[1] + dy, b[2], b[3] + dy)).resize((cw, int((b[3] - b[1]) * k)), Image.LANCZOS), (x, j * ch)); x += cw
name = a.region if a.region in m.cfg.get('regions', {}) else 'custom'
out = os.path.join(OUT, f'{m.out}-compare-{name}.png'); img.save(out); print('くらべる絵:', os.path.relpath(out, REPO))
for n in ('tex', 'white', 'old', 'oldw', 'view'):
    if os.path.exists(tmp(n)): os.remove(tmp(n))
