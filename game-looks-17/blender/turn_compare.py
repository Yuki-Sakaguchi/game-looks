# できたモデルの 3 面図を、持ち主の 3 面図（ベースの絵）と くらべる絵を作る ─ 確かめの道具
#   python3 game-looks-17/blender/turn_compare.py <3 面図の絵> [作業フォルダ] [--model turn|turnd] [--pose A] [--no-shot]
#   1) turn_sheet_shot.mjs で、形の調整室の「3 面図」（正投影。ベースと 同じ ならび・同じ 大きさ）を 撮る（--no-shot で 撮りなおさない）
#   2) 作業フォルダに 書く（ベースの絵が 入るので、作業フォルダは リポジトリに入れない）:
#        compare-sheet.png   … 上から ベース・できたモデル（テクスチャ）・できたモデル（白と ポリゴンの線）。同じ 位置・同じ 大きさで ならべる
#        compare-overlay.png … 上は りんかくの 重なり（赤＝モデルだけ、青＝ベースだけ、黄の線＝モデルの りんかく）と 向きごとの 重なりの 割合、
#                              下は ベースと モデルを 半分ずつ 重ねた絵（目・ベルト・ひざ などの 位置の ずれが 見える）
#   りんかくは かげ絵（切りぬきを 入れた 白）で はかる。ベースの りんかくは turn_shape.py の masks.npz（地面の線は 入れない）。
import numpy as np, os, sys, subprocess
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
args = sys.argv[1:]
def opt(name, default):
    if name in args:
        v = args[args.index(name) + 1]; del args[args.index(name):args.index(name) + 2]; return v
    return default
model, pose = opt('--model', 'turn'), opt('--pose', 'A')
no_shot = '--no-shot' in args; args = [a for a in args if a != '--no-shot']
SRC = args[0]; WORK = args[1] if len(args) > 1 else os.path.join(HERE, 'work')
SHOT = os.path.join(WORK, 'sheet')
if not no_shot:
    subprocess.run(['node', os.path.join(HERE, 'turn_sheet_shot.mjs'), SHOT, model, pose], check=True)

ref = Image.open(SRC).convert('RGB')
assert ref.size == (1264, 848), '3 面図の絵は 1264×848 の物（turn_shape.py と 同じ）'
tex = Image.open(os.path.join(SHOT, 'sheet-tex.png')).convert('RGB').resize(ref.size, Image.LANCZOS)
white = Image.open(os.path.join(SHOT, 'sheet-white.png')).convert('RGB').resize(ref.size, Image.LANCZOS)
M = np.asarray(Image.open(os.path.join(SHOT, 'sheet-mask.png')).convert('L')) > 127   # モデルの かげ絵
MK = np.load(os.path.join(WORK, 'masks.npz')); D = MK['front'] | MK['side'] | MK['back']   # ベースの りんかく
M[781:] = False   # 地面より下は くらべない

def font(size):
    for f in ('/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf', '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc', '/System/Library/Fonts/ヒラギノ角ゴシック W3.ttc'):
        if os.path.exists(f): return ImageFont.truetype(f, size)
    return ImageFont.load_default()
F, F2 = font(26), font(20)
Y0, Y1 = 24, 800   # 切りだす たての はんい（かみの上から 地面の少し下まで）
BG, GOLD, PALE = (34, 36, 44), (255, 214, 120), (232, 232, 232)
def stack(rows, path):
    """rows: [(見出し, 絵, 色)]。見出しの帯を付けて たてに ならべる"""
    W = rows[0][1].width; H = sum(r[1].height + 44 for r in rows); out = Image.new('RGB', (W, H), BG); d = ImageDraw.Draw(out); y = 0
    for t, im, col in rows:
        d.text((12, y + 9), t, fill=col, font=F); out.paste(im, (0, y + 44)); y += im.height + 44
    out.save(path); print('書いた:', path, out.size)
crop = lambda im: im.crop((0, Y0, im.width, Y1))

# ---- 1) ならべた絵 ----
stack([('ベース：いただいた 3 面図', crop(ref), PALE),
       (f'できたモデル：テクスチャ（ポーズは 図のまま、正投影）', crop(tex), GOLD),
       ('できたモデル：白と ポリゴンの線', crop(white), GOLD)], os.path.join(WORK, 'compare-sheet.png'))

# ---- 2) 重ねた絵 ----
VIEWS = (('正面', 0, 500), ('横', 500, 800), ('うしろ', 800, 1264)); score = []
for name, x0, x1 in VIEWS:
    a, b = M[:, x0:x1], D[:, x0:x1]
    score.append((name, (a & b).sum() / max(1, (a | b).sum()), int((a & ~b).sum()), int((b & ~a).sum())))
    print('%s  重なり %.3f  モデルだけ %d px  ベースだけ %d px' % score[-1])
vis = np.asarray(ref).astype(float) * .55
vis[M & ~D] = vis[M & ~D] * .35 + np.array([255, 70, 70]) * .65     # モデルだけ（赤）
vis[D & ~M] = vis[D & ~M] * .35 + np.array([70, 160, 255]) * .65    # ベースだけ（青）
edge = M & ~(np.roll(M, 1, 0) & np.roll(M, -1, 0) & np.roll(M, 1, 1) & np.roll(M, -1, 1))
vis[edge] = (255, 230, 90)                                           # モデルの りんかく（黄）
ov = Image.fromarray(vis.clip(0, 255).astype(np.uint8)); d = ImageDraw.Draw(ov)
for (name, iou, mo, bo), (_, x0, x1) in zip(score, VIEWS):
    d.text(((x0 + x1) / 2 - 70, Y0 + 6), f'{name}  重なり {iou * 100:.1f}%', fill=(255, 255, 255), font=F2)
blend = Image.blend(ref, tex, .5)
stack([('りんかくの 重なり　赤＝モデルだけ　青＝ベースだけ　黄の線＝モデルの りんかく', crop(ov), PALE),
       ('ベースと モデルを 半分ずつ 重ねた絵', crop(blend), PALE)], os.path.join(WORK, 'compare-overlay.png'))
