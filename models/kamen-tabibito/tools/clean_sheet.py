# わたされた 3 面図の 灰色の 背景・地面の 線・足もとの 影を 白に して、横の 絵を 左右 うらがえす（道具は 顔が 絵の 左を 向く 横の絵を 使う）。
#   python3 tools/clean_sheet.py ref/sheet-orig.png ref/tabibito-sheet.png
#   うらがえすので、横の絵は「人の 右横を うつした 物」に なる（右腰の かばん 2 つが 見え、左腰の ランプは ない）。左右で ちがう 物は build.py で 分ける。
import numpy as np, sys
from PIL import Image, ImageDraw
SIDE = (540, 800)   # 横の絵の 列（この 中だけ うらがえす。新しい x = 540 + 799 − x）
src, dst = sys.argv[1], sys.argv[2]
im = np.array(Image.open(src).convert('RGB')).astype(int); H, W = im.shape[:2]
r, g, b = im[..., 0], im[..., 1], im[..., 2]
bg = (b >= r - 3) & (abs(r - g) < 14) & (im.min(-1) > 105)          # 背景・影・地面の 線（赤みの ない 灰色）。人の 外の りんかくは 黒い 線で 閉じている
m = Image.fromarray((bg * 255).astype(np.uint8)).copy()
for x in range(0, W, 4):
    for y in (2, H - 3):
        if m.getpixel((x, y)) == 255: ImageDraw.floodfill(m, (x, y), 128)
out = np.array(m) == 128
# ふちの にじみ（背景と 線の 中間色）も 1 画素 けずる
light = im.min(-1) > 120
for d, ax in ((1, 0), (-1, 0), (1, 1), (-1, 1)): out |= np.roll(np.array(m) == 128, d, ax) & light & (b >= r - 12)
# ランプの 光の にじみ（うすい 灰色）と 取っ手の 穴に 残った 背景
for x0, y0, x1, y1 in ((355, 335, 415, 435), (930, 335, 990, 435)):
    k = (im[y0:y1, x0:x1].min(-1) > 185) & (im[y0:y1, x0:x1].max(-1) - im[y0:y1, x0:x1].min(-1) < 26); out[y0:y1, x0:x1] |= k
# はなれ島（影の きれはし）を 消す
lab = Image.fromarray((~out * 255).astype(np.uint8)).copy(); arr = np.array(lab)
while True:
    ys, xs = np.where(arr == 255)
    if not len(ys): break
    ImageDraw.floodfill(lab, (int(xs[0]), int(ys[0])), 7); arr = np.array(lab); k = arr == 7
    if k.sum() < 4000: out |= k; print('消した', k.sum(), xs[0], ys[0])
    arr[k] = 0; lab = Image.fromarray(arr).copy()
res = im.copy(); res[out] = 255
res[:, SIDE[0]:SIDE[1]] = res[:, SIDE[0]:SIDE[1]][:, ::-1]
Image.fromarray(res.astype(np.uint8)).save(dst)
