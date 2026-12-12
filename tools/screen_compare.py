# ページを 参考の絵と 同じ 大きさで 撮り、並べた絵と 線を 重ねた絵を 作る（場面を 参考の絵の 構図・色に 合わせるとき）。
#   python3 tools/screen_compare.py "games/07-touge-juku/town.html?ui=0" games/07-touge-juku/ref/screen.png
#       → tools/out/<名前>-side.png（左 参考・右 今）
#         tools/out/<名前>-edge.png（今の 絵に、参考の絵の 線を 赤で 重ねる。家の かど・道の ふち・人の 位置を 合わせる）
#   --box x0,y0,x1,y1 [--k 2] … その所だけ 拡大して 並べる（<名前>-box.png。参考の絵の 画素で 書く）
#   --name town               … 出す 絵の 名前（既定は ページの ファイル名）
#   --shot tools/out/a.png    … 撮らずに その 絵を 使う（同じ 絵で 何度も 拡大するとき）
# 撮るのは tools/cap.mjs shot（エラーが あれば 出す）。今の 絵は tools/out/<名前>-now.png に 残る。
import argparse, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')); OUT = os.path.join(REPO, 'tools', 'out')
ap = argparse.ArgumentParser()
ap.add_argument('page'); ap.add_argument('ref'); ap.add_argument('--name'); ap.add_argument('--shot')
ap.add_argument('--box'); ap.add_argument('--k', type=float, default=2)
a = ap.parse_args(); os.makedirs(OUT, exist_ok=True)
name = a.name or os.path.splitext(os.path.basename(a.page.split('?')[0]))[0]
ref = Image.open(os.path.join(REPO, a.ref) if not os.path.isabs(a.ref) else a.ref).convert('RGB'); W, H = ref.size
now_p = os.path.join(OUT, f'{name}-now.png')
if a.shot: now = Image.open(a.shot).convert('RGB')
else:
    r = subprocess.run(['node', 'tools/cap.mjs', 'shot', a.page, now_p, f'{W}x{H}'], cwd=REPO, capture_output=True, text=True)
    if r.returncode: sys.exit(r.stdout + r.stderr)
    print(r.stdout.strip().splitlines()[-1]); now = Image.open(now_p).convert('RGB')
now = now.resize((W, H)) if now.size != (W, H) else now

def label(im, t):
    d = ImageDraw.Draw(im); d.rectangle([0, 0, 8 + 9 * len(t), 20], fill=(0, 0, 0)); d.text((4, 4), t, fill=(255, 255, 255)); return im

side = Image.new('RGB', (W * 2 + 8, H), (20, 20, 20)); side.paste(label(ref.copy(), 'ref'), (0, 0)); side.paste(label(now.copy(), 'now'), (W + 8, 0))
side.save(os.path.join(OUT, f'{name}-side.png')); print('並べた絵:', f'tools/out/{name}-side.png')

g = np.array(ref.convert('L').filter(ImageFilter.GaussianBlur(1.2)).filter(ImageFilter.FIND_EDGES)).astype(int)
e = g > 22; base = np.array(now).astype(int) // 2 + 60
base[e] = [255, 40, 40]
Image.fromarray(base.clip(0, 255).astype(np.uint8)).save(os.path.join(OUT, f'{name}-edge.png')); print('線を重ねた絵:', f'tools/out/{name}-edge.png')

if a.box:
    x0, y0, x1, y1 = map(int, a.box.split(',')); k = a.k; sz = (int((x1 - x0) * k), int((y1 - y0) * k))
    b = Image.new('RGB', (sz[0] * 2 + 8, sz[1]), (20, 20, 20))
    b.paste(ref.crop((x0, y0, x1, y1)).resize(sz, Image.LANCZOS), (0, 0)); b.paste(now.crop((x0, y0, x1, y1)).resize(sz, Image.LANCZOS), (sz[0] + 8, 0))
    b.save(os.path.join(OUT, f'{name}-box.png')); print('拡大:', f'tools/out/{name}-box.png')
