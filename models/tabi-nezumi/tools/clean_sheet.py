# 3 面図の 方眼・文字・物差し・銃の図を 消して 白い 背景に する
import numpy as np, sys
from PIL import Image, ImageDraw
src, dst = sys.argv[1], sys.argv[2]
im = np.array(Image.open(src).convert('RGB')).astype(int); H, W = im.shape[:2]
mx, mn = im.max(-1), im.min(-1)
bgl = (mn >= 150) & (mx - mn <= 24)          # 背景・方眼・点線（明るい 灰色）
# 人の 外の 物を 先に 消す: 題・下の 字・右の 銃の図・右下の 札・左の 物差し
kill = np.zeros((H, W), bool)
kill[:100, :] = True            # 題
kill[690:, :] = True            # 下の 字（地面 より 下は あとで 確かめる）
kill[:370, 1185:] = True        # 右上の 銃の図（たて 2 つ）
kill[490:, 1125:] = True        # 右下の 銃の図・字
kill[:, 1230:] = True           # 右はし
kill[:, :70] = True             # 物差し
m = Image.fromarray((bgl | kill).astype(np.uint8) * 255).copy()
for seed in [(5, 110), (W - 5, 110), (5, H - 5), (600, 110), (540, 680), (800, 680), (1150, 400)]:
    if m.getpixel(seed) == 255: ImageDraw.floodfill(m, seed, 128)
bg = np.array(m) == 128
out = im.copy(); out[bg] = 255
Image.fromarray(out.astype(np.uint8)).save(dst)
print('背景', bg.mean())
# 小さな はなれ島（字の きれはし・点）を 消す。人に つながる ひげは 残る
fg = ~bg & ~((out == 255).all(-1))
lab = np.zeros((H, W), np.int32); n = 0; sizes = {}
for y0 in range(H):
    for x0 in np.where(fg[y0] & (lab[y0] == 0))[0]:
        if lab[y0, x0]: continue
        n += 1; st = [(y0, x0)]; lab[y0, x0] = n; cnt = 0; pts = []
        while st:
            y, x = st.pop(); cnt += 1; pts.append((y, x))
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    yy, xx = y + dy, x + dx
                    if 0 <= yy < H and 0 <= xx < W and fg[yy, xx] and not lab[yy, xx]: lab[yy, xx] = n; st.append((yy, xx))
        if cnt < 150:
            ys, xs = zip(*pts)
            for y, x in pts: out[y, x] = 255
            if cnt > 8: print('消した', cnt, min(xs), min(ys), max(xs), max(ys))
Image.fromarray(out.astype(np.uint8)).save(dst)
