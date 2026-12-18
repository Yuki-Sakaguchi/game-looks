# 3 面図の 帯（肩ひも・ベルト・ふちどり など）の 中心の 線を 1 行ずつ 測る。目で 2 点を 取ると ずれる（見本の 肩ひもは 上で 10 px ずれた）。
#   python3 tools/sheetmodel/band.py --model games/07-touge-juku --box 990,262,1160,404 --step 6 --rule "(r-b>45)&(r>120)" --fit 280:370
#   --rule: 帯の 色の 決まり（r, g, b は 0〜255 の 配列。numpy の 式）。見本の 肩ひも（茶）は (r-b>45)&(r>120)
#   --fit y0:y1: その 行の 間の 中心を まっすぐな 線 x = a + b·(y − y0) に 合わせ、線に 直角な はばも 出す
#   絵: tools/out/band.png（3 倍。測った 中心は 赤、合わせた 線は 青）
import argparse, os, sys, math
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import Model, OUT

ap = argparse.ArgumentParser()
ap.add_argument('--model'); ap.add_argument('--sheet'); ap.add_argument('--box', required=True)
ap.add_argument('--step', type=int, default=6); ap.add_argument('--rule', required=True); ap.add_argument('--fit')
a = ap.parse_args(); sheet = a.sheet or Model(a.model).sheet
x0, y0, x1, y1 = map(int, a.box.split(','))
im = np.asarray(Image.open(sheet).convert('RGB')).astype(int)
r, g, b = im[..., 0], im[..., 1], im[..., 2]; mask = eval(a.rule, {'np': np}, {'r': r, 'g': g, 'b': b})
rows = []
for y in range(y0, y1, a.step):
    xs = np.nonzero(mask[y, x0:x1])[0] + x0
    if len(xs): rows.append((y, int(xs.min()), int(xs.max()), float(xs.mean()), len(xs))); print(y, xs.min(), xs.max(), round(xs.mean(), 1), len(xs))
    else: print(y, '-')
fit = None
if a.fit:
    f0, f1 = map(int, a.fit.split(':')); sel = [q for q in rows if f0 <= q[0] <= f1]
    Y = np.array([q[0] for q in sel], float); X = np.array([q[3] for q in sel]); B, A = np.polyfit(Y - f0, X, 1)
    wx = np.mean([q[2] - q[1] + 1 for q in sel]); w = wx * math.cos(math.atan(B))
    fit = (f0, f1, A, B); print(f'線: x = {A:.1f} + {B:.4f}·(y − {f0})（y {f0} で x {A:.1f}、y {f1} で x {A + B * (f1 - f0):.1f}）  x の はば {wx:.1f} → 線に 直角な はば {w:.1f}')
k = 3; c = Image.open(sheet).convert('RGB').crop((x0, y0, x1, y1)).resize(((x1 - x0) * k, (y1 - y0) * k), Image.NEAREST); d = ImageDraw.Draw(c)
for y, lo, hi, cx, _ in rows: d.ellipse([(cx - x0) * k - 3, (y - y0) * k - 3, (cx - x0) * k + 3, (y - y0) * k + 3], fill=(255, 0, 0))
if fit:
    f0, f1, A, B = fit; d.line([((A - x0) * k, (f0 - y0) * k), ((A + B * (f1 - f0) - x0) * k, (f1 - y0) * k)], fill=(0, 80, 255), width=2)
os.makedirs(OUT, exist_ok=True); c.save(os.path.join(OUT, 'band.png')); print('絵: tools/out/band.png')
