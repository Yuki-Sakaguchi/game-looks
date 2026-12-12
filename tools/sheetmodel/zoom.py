# 3 面図を 読むための道具。形を組む前に、陰影の 面の切りかわり・髪の下の線・りんかくを 数で 読む。
#   python3 tools/sheetmodel/zoom.py --model games/07-touge-juku 180,30,370,215                 → tools/out/zoom-180-30.png（4 倍に のばし、10 px ごとの ます目と 絵の座標）
#   ... 180,30,370,215 --k 6 --mask    → 髪（茶）・はだ（肌色）・背景（白）・ほか（灰）に ぬり分けた絵
#   ... 180,30,370,215 --runs 38:212:3 → 行ごとの 前景の かたまり（りんかく）を 出す
#   ... 200,60,350,200 --hairline      → 列ごとに 上から見て はじめて はだになる行（前がみの 毛先と すきま）
#   --model の かわりに --sheet で 絵を じかに えらべる。
# 髪と はだの 分け方: 髪は 明るい面でも 明るさ（RGB の平均）125 まで、はだは 影でも 135 より上（見本の 3 面図で はかった。ほかの 絵では はかり直す）。
import argparse, os
import numpy as np
from PIL import Image, ImageDraw

import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import Model, REPO
ap = argparse.ArgumentParser()
ap.add_argument('box', help='x0,y0,x1,y1（3 面図の 画素）')
ap.add_argument('--model', help='モデルの フォルダ（sheetmodel.json の ある所）'); ap.add_argument('--sheet')
ap.add_argument('--k', type=int, default=4, help='のばす倍率')
ap.add_argument('--mask', action='store_true', help='髪・はだ・背景に ぬり分ける')
ap.add_argument('--runs', help='y0:y1:step の行ごとに 前景の かたまりを 出す')
ap.add_argument('--hairline', action='store_true', help='列ごとに 上から はじめて はだになる行を 出す')
ap.add_argument('--out')
a = ap.parse_args()
if not a.sheet:
    if not a.model: raise SystemExit('--model か --sheet が いる')
    a.sheet = Model(a.model).sheet
x0, y0, x1, y1 = map(int, a.box.split(','))
im = np.array(Image.open(a.sheet).convert('RGB')).astype(int)
R, G, B = im[..., 0], im[..., 1], im[..., 2]; L = im.mean(-1)
bg = (255 - im).max(-1) <= 22
skin = ~bg & (L >= 128) & (R - B > 25)
hair = ~bg & (L < 128) & (R - B > 15)

if a.runs:
    s0, s1, st = map(int, a.runs.split(':'))
    for y in range(s0, s1, st):
        row = ~bg[y, x0:x1]; runs = []; s = None
        for i, v in enumerate(row):
            if v and s is None: s = i
            if not v and s is not None: runs.append((x0 + s, x0 + i - 1)); s = None
        if s is not None: runs.append((x0 + s, x1 - 1))
        print(y, runs)
if a.hairline:
    out = []
    for x in range(x0, x1):
        col = skin[y0:y1, x]; out.append(f'{x}:{y0 + int(np.argmax(col)) if col.any() else "-"}')
    print(' '.join(out))

src = Image.open(a.sheet).convert('RGB')
if a.mask:
    m = np.full(im.shape, 255, np.uint8); m[~bg] = (150, 150, 150); m[skin] = (250, 200, 170); m[hair] = (110, 60, 30); src = Image.fromarray(m)
k = a.k; c = src.crop((x0, y0, x1, y1)).resize(((x1 - x0) * k, (y1 - y0) * k), Image.NEAREST); d = ImageDraw.Draw(c)
for x in range((x0 // 10 + 1) * 10, x1, 10):
    X = (x - x0) * k; d.line([(X, 0), (X, c.height)], fill=(0, 0, 255) if x % 50 == 0 else (180, 180, 255))
    d.text((X + 2, c.height - 12), str(x), fill=(0, 0, 200))
for y in range((y0 // 10 + 1) * 10, y1, 10):
    Y = (y - y0) * k; d.line([(0, Y), (c.width, Y)], fill=(255, 0, 0) if y % 50 == 0 else (255, 180, 180))
    d.text((2, Y + 2), str(y), fill=(200, 0, 0))
out = a.out or os.path.join(REPO, 'tools', 'out', f'zoom-{x0}-{y0}{"-mask" if a.mask else ""}.png')
os.makedirs(os.path.dirname(out), exist_ok=True); c.save(out); print('絵:', os.path.relpath(out, REPO))
