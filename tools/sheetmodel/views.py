# モデルを 7 方向（色つき・白一色）から 撮って 1 枚に 並べる。前の版と 並べる、歩く・走る・ゲームの カメラも 撮れる。
#   python3 tools/sheetmodel/views.py --model games/07-touge-juku                  → tools/out/<out>-views.png（全身。上が 色つき、下が 白一色）
#   ... --focus body                     → 調整室の ?focus=body（胴まわりに 寄る。head・hand・foot も）→ <out>-views-body.png
#   ... --before HEAD                    → いちばん上に 前の版（色つき）の 段を 足す（持ち主に 見せる 前と今の 絵）
#   ... --move                           → <out>-move.png も 作る（歩く・走る を 横と ななめ前から、ゲームの カメラ（うしろ ななめ上）から）
#   ... --tag v2                         → 名前の うしろに -v2 を つける（直す前と あとを 残すとき）
# yaw は 0 が 正面、1.57 が 人の 左横、3.14 が うしろ。pitch は 見下ろす 角度。
import argparse, os, sys
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import Model, shot, font, Before, OUT, REPO

ap = argparse.ArgumentParser()
ap.add_argument('--model', required=True); ap.add_argument('--focus'); ap.add_argument('--before')
ap.add_argument('--move', action='store_true'); ap.add_argument('--tag', default='')
a = ap.parse_args(); m = Model(a.model); os.makedirs(OUT, exist_ok=True)
YAWS = [('正面', 0), ('ななめ前（左）', .8), ('左横', 1.57), ('ななめうしろ（左）', 2.4), ('うしろ', 3.14), ('ななめうしろ（右）', -2.4), ('右横', -1.57)]
if a.focus: size, crop = '360x480', None                   # 寄るときは そのまま
else: size, crop = '520x720', (80, 0, 440, 720)           # 全身は まん中の はば 360
tmp = os.path.join(OUT, 'views-shot.png'); F = font(22)
def row(white=False):
    tiles = []
    for _, y in YAWS:
        q = f'ui=0&yaw={y}&pitch=0.15&move=0' + (f'&focus={a.focus}' if a.focus else '') + ('&m=white' if white else '')
        t = shot(m, q, tmp, size); tiles.append(t.crop(crop) if crop else t)
    return tiles
rows = []
if a.before:
    with Before(m, a.before): rows.append(('前', row()))
rows += [('今' if a.before else '色', row()), ('今\n白一色' if a.before else '白一色', row(True))]
tw, th = rows[0][1][0].size; L = 110
g = Image.new('RGB', (L + tw * len(YAWS), 36 + th * len(rows)), (216, 212, 204)); d = ImageDraw.Draw(g)
for i, (l, _) in enumerate(YAWS): d.text((L + i * tw + 10, 8), l, fill=(40, 40, 40), font=F)
for r, (lab, tiles) in enumerate(rows):
    d.multiline_text((12, 36 + r * th + th // 2 - 20), lab, fill=(40, 40, 40), font=F, spacing=6)
    for i, t in enumerate(tiles): g.paste(t, (L + i * tw, 36 + r * th))
name = f'{m.out}-views' + (f'-{a.focus}' if a.focus else '') + (f'-{a.tag}' if a.tag else '') + '.png'
g.save(os.path.join(OUT, name)); print('絵:', 'tools/out/' + name)
if a.move:
    MV = [('歩く（横）', 'yaw=1.4&pitch=0.1&move=0.45'), ('走る（横）', 'yaw=1.4&pitch=0.1&move=1'), ('走る（ななめ前）', 'yaw=0.7&pitch=0.12&move=1'),
          ('ゲームのカメラ（歩く）', 'yaw=3.14&pitch=0.35&move=0.45')]
    tiles = [shot(m, 'ui=0&' + q, tmp, '520x720').crop((50, 0, 470, 720)) for _, q in MV]
    g = Image.new('RGB', (420 * len(MV), 40 + 720), (216, 212, 204)); d = ImageDraw.Draw(g)
    for i, ((l, _), t) in enumerate(zip(MV, tiles)): g.paste(t, (i * 420, 40)); d.text((i * 420 + 12, 8), l, fill=(40, 40, 40), font=F)
    name = f'{m.out}-move' + (f'-{a.tag}' if a.tag else '') + '.png'; g.save(os.path.join(OUT, name)); print('絵:', 'tools/out/' + name)
if os.path.exists(tmp): os.remove(tmp)
