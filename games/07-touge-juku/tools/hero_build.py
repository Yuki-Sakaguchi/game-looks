# 峠の宿場町の主人公を、3 面図（ref/hero-sheet.png。画像生成 AI で作った 正面・横・うしろ）から作る。
#   python3 games/07-touge-juku/tools/hero_build.py            → hero.json（部品ごとの 点・UV・面・関節）と hero.png（テクスチャ）
#   python3 games/07-touge-juku/tools/hero_build.py --check    → さらに tools/out/hero-check.png（形を 3 面図に重ねた絵）
#
# 形の作り方（第 17 集の turn_shape.py と同じ考え）:
#   胴・もも は、高さごとに「正面の絵の はば」と「横の絵の おくゆき」で 少ない角の輪（超だ円）を置き、上下に つなぐ。
#   胴は 胸が 細く（正面の絵で ±70）、ベルトの下は すその 中の 腰。チュニックの すそは べつの 布（前の 逆 V の 切れ目、
#   下へ ひろがる すそ、横が 上がる すそ線、折り返しの ふち）。ベルトは 胴に 巻いた 帯と 前の バックルの 板。
#   頭は 3 面図の 陰影の 面の切りかわりを 見て 点を置いた はだの頭に、べつの 髪の殻を かぶせる
#   （殻の 下ふちは 前がみ・耳の前の房・えりあしの 毛先、うらは はだの 内がわへ 折り返す。とげは 三角すい）。
#   あごの線（あご先から 耳の下へ ななめに 上がる）より うしろは 首へ すぼめ、首は はだの頭の 下の段として つなぐ。
#   胴の上は ずきんの えり: うしろが 高く 前が 低い 坂の ふちと、首の まわりへ 下がる 内がわ。
#   腕は 上腕の筒と、正面・横の絵の 両方から 読んだ 輪で つなぐ 前腕（手袋の 折り返し）・手（指の塊と 親指）。
#   ブーツは 折り返し（V 字の 切れ目）・すね・足（かかと→つま先の 軸に 直角な 輪）・底の 板。
#   かばんは マントの 左うしろに のせた 角を落とした箱（ふたの 板と 留め金。ゲームの 絵の 向き）。肩ひもは 絵の 線に そった 帯。
#   肩かけは すそが W 字の 円すいの 布、ずきんは 首の うしろの 袋、マントは 背中がわ半分の膜（前の はしは 足の うしろに 引く）。
#   マントの うしろは かばんを 消した 専用の 絵（テクスチャの 下に 足す）を 貼る。
#   部品は 関節で 回せるよう べつべつに出す（昔の 3D ゲーム機の人と同じ「部品を つないだ人」。骨と 重みは 使わない）。
# 色: 面ごとに、正面・左横・右横（横の絵を うらがえして使う）・うしろ のうち、いちばん正面から見えて ほかの部品に かくれていない向きを選び、
#   その絵の 位置を そのまま UV にする（テクスチャは 3 面図の絵そのもの。背景の白は まわりの色で うめる）。
#   髪の面は 絵の 髪の色の所からだけ 取る（はだに 当たるなら 髪の色の 1 色）。
# 単位は 絵の画素（px）。X＝人の左手がわ（正面の絵の右）、Y＝うしろ（前は −）、Z＝上。地面 Z=0。書き出すときに m にする。
import numpy as np, json, math, sys, os
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..')
SRC = os.path.join(ROOT, 'ref', 'hero-sheet.png')
IMG = np.array(Image.open(SRC).convert('RGB')); IH, IW = IMG.shape[:2]
GROUND = 720; CXF, CXB, CXS = 275, 1068, 672      # 地面の行、正面・うしろの 中心の列、横の 体の軸の列
HEIGHT_M = 1.5 / (GROUND - 40)                    # 1 px → m（頭のてっぺんまで 1.5 m）
FG = (255 - IMG.astype(int)).max(-1) > 22          # 背景（白）でない所
VIEWX = {'front': (40, 520), 'side': (560, 820), 'back': (830, 1300)}

def rows_run(view, y, lo, hi):
    """view の絵の y 行で、列 lo〜hi の 前景の かたまり（はじめ, おわり）の一覧"""
    x0, x1 = VIEWX[view]; lo, hi = max(lo, x0), min(hi, x1); row = FG[int(y), lo:hi]; out = []; x = 0
    while x < len(row):
        if row[x]:
            s = x
            while x < len(row) and row[x]: x += 1
            out.append((lo + s, lo + x - 1))
        else: x += 1
    return out
def run_at(view, y, x, lo, hi):
    """x を ふくむ（なければ いちばん近い）かたまり"""
    rs = rows_run(view, y, lo, hi)
    if not rs: return None
    return min(rs, key=lambda r: 0 if r[0] <= x <= r[1] else min(abs(x - r[0]), abs(x - r[1])))
def interp(tab, z):
    tab = sorted(tab)
    if z <= tab[0][0]: return tab[0][1]
    for (z0, v0), (z1, v1) in zip(tab, tab[1:]):
        if z <= z1: return v0 + (v1 - v0) * (z - z0) / (z1 - z0)
    return tab[-1][1]

PARTS = {}   # 名前 → {'v': [...], 'f': [...], 'parent', 'pivot', 'tex': 'project' か 写す箱}
def part(name, parent, pivot, tex='project'):
    PARTS[name] = dict(v=[], f=[], parent=parent, pivot=pivot, tex=tex); return PARTS[name]
def sup(c, p): return math.copysign(abs(c) ** (2 / p), c)
def ring(cx, cy, z, rxl, rxr, ryf, ryb, n, p=2.3, rot=.5):
    pts = []
    for k in range(n):
        t = 2 * math.pi * (k + rot) / n; s, c = math.sin(t), math.cos(t)
        pts.append((cx + (rxr if s >= 0 else rxl) * sup(s, p), cy - (ryf if c >= 0 else ryb) * sup(c, p), z))
    return pts
GROUP_N = [0]
def new_group(): GROUP_N[0] += 1; return GROUP_N[0]
def loft(P, rings, closed=True, cap0=True, cap1=True):
    o = len(P['v']); n = len(rings[0])
    for r in rings: P['v'].extend(r)
    m = len(rings); kk = n if closed else n - 1
    for i in range(m - 1):
        for k in range(kk):
            a, b = o + i * n + k, o + i * n + (k + 1) % n; c, d = o + (i + 1) * n + (k + 1) % n, o + (i + 1) * n + k
            P['f'] += [[a, b, c], [a, c, d]]; g = new_group(); P.setdefault('grp', {}).update({len(P['f']) - 2: g, len(P['f']) - 1: g})
    def cap(base):
        cx = np.mean([P['v'][base + k] for k in range(n)], 0); ci = len(P['v']); P['v'].append(tuple(cx))
        for k in range(n): P['f'].append([base + k, base + (k + 1) % n, ci])
    if closed and cap0: cap(o)
    if closed and cap1: cap(o + (m - 1) * n)

# ---- 頭（かみごと）: 正面・横の かたまりで 輪。顔は 前へ、かみは うしろへ ふくらむ ----
def body_rings(zs, fspec, sspec, n, p=2.3):
    """fspec(y) → (左はし, 右はし)（正面の絵の列）、sspec(y) → (前はし, うしろはし)（横の絵の列）。人の左右で 対称にする"""
    rings = []
    for y in zs:
        a, b = fspec(y); f, bk = sspec(y); hw = max(CXF - a, b - CXF)
        rings.append(ring(0, 0, GROUND - y, hw, hw, CXS - f, bk - CXS, n, p))
    return rings
def front_span(y, lo, hi):
    r = run_at('front', y, CXF, lo, hi); return r if r else (CXF - 4, CXF + 4)
def side_span(y, lo, hi, x=CXS):
    r = run_at('side', y, x, lo, hi); return r if r else (CXS - 4, CXS + 4)
def half_left(y, lo):   # 正面の絵の 左半分（人の右がわ）だけで はばを はかる（左は かばんが かさなるので）
    r = run_at('front', y, CXF, lo, CXF + 1); return (r[0], 2 * CXF - r[0]) if r else (CXF - 4, CXF + 4)

head = part('head', 'torso', (0, 8, GROUND - 210))
# 頭は 輪の はばからは作らず、3 面図の 陰影の 面の切りかわりを 見て 点を置く（持ち主「顔の造形が 全然ちがう。陰影を見て ポリゴンを組んで」）。
#   ・顔の まん中に 縦の線（鼻の下から あごまで、左右の面が 少し 角度を つけて 合わさる）。
#   ・ほおの 縦の 折れ目（顔の中心から 31 px）、顔の ふち（目の外、あごへ V 字にすぼまる）、耳の前で 横へ まがる。
#   ・顔の面の 前後は 鼻を のぞいた 横顔の線（眉 610・目 612・口 612・あご先 619）。鼻は 下で べつの 三角の 出っぱりにする。
#   ・正面の絵の 顔の中心は x=279（体の中心より 4 px 右）。顔の 点は そこに合わせる。
# 髪は はだの頭に かぶせる べつの殻にする（持ち主「髪の毛も 同じ感じで 直そう」。前は 髪と顔を 1 つの輪で つないでいて、きのこの かさのようだった）。
# はだの頭: 1 段 12 点（半分）: 0 前の まん中、1〜3 顔の面、4 顔の ふち、5〜6 こめかみ・ほおの横、7〜8 耳の つけ根（前・うしろ）、
#   9 耳の うしろ、10 うしろの横、11 うしろの まん中。X は 左（+）がわ、Y は 前が −。髪の下に かくれる所（頭の上・うしろ）は 小さめ。
FACE_C = 4
FACE_L = .88   # 人の左がわの 顔の はばの 倍率
def skull_row(W, F, B):   # 髪の下に かくれる段
    return [(0, -F), (.28 * W, -.98 * F), (.52 * W, -.92 * F), (.72 * W, -.8 * F), (.86 * W, -.62 * F), (.95 * W, -.42 * F), (W, -.18 * F),
            (W, .05 * B), (.98 * W, .25 * B), (.9 * W, .5 * B), (.55 * W, .85 * B), (0, B)]
NECK = [(0, -23), (9, -22), (16, -18), (20, -13), (23, -7), (24, -1), (24, 5), (23, 11), (21, 16), (16, 20), (9, 22), (0, 22)]   # 首の 輪（正面の絵で はば ±24、横の絵で 前は x≈650）
SKIN_ROWS = [   # (絵の行 y, 半分の点, 顔の段か)。顔の段は 0〜4 番の点を ずらす: 1 なら (FACE_C, FACE_L)、(ずらし, 人の左の 倍率) も 書ける
    (60, skull_row(26, 24, 26), 0), (72, skull_row(46, 44, 46), 0), (86, skull_row(56, 54, 60), 0),
    (100, [(0, -60), (16, -58), (30, -52), (41, -42), (48, -30), (54, -18), (57, -5), (58, 6), (60, 24), (58, 42), (36, 60), (0, 68)], 1),   # おでこ（前がみの すきまから 見える）
    (112, [(0, -62), (16, -60), (31, -54), (43, -44), (50, -32), (55, -19), (58, -6), (59, 5), (61, 23), (59, 42), (37, 62), (0, 70)], 1),
    (124, [(0, -63), (16, -61), (31, -55), (44, -45), (51, -32), (56, -20), (59, -6), (59, 4), (61, 22), (60, 40), (38, 62), (0, 72)], 1),
    (132, [(0, -63), (16, -61), (31, -55), (44, -45), (52, -31), (56, -20), (59, -6), (59, 2), (61, 22), (60, 38), (38, 62), (0, 72)], 1),
    (140, [(0, -62), (16, -60), (31, -55), (44, -44), (52, -30), (56, -20), (59, -6), (58, 0), (58, 22), (60, 36), (38, 60), (0, 70)], 1),   # 眉
    (152, [(0, -60), (16, -58), (31, -53), (44, -41), (51, -28), (55, -18), (58, -5), (57, 0), (57, 22), (58, 34), (36, 58), (0, 66)], 1),   # 目
    (166, [(0, -61), (16, -58), (31, -52), (45, -36), (50, -24), (54, -16), (57, -5), (56, 0), (56, 20), (55, 32), (34, 55), (0, 62)], 1),   # 目の下（ほお骨の 横の 折れ目）
    (178, [(0, -62), (16, -59), (31, -52), (44, -36), (48, -22), (52, -14), (55, -4), (53, 2), (54, 16), (52, 28), (31, 50), (0, 56)], 1),   # 小鼻
    (190, [(0, -60), (15, -57), (30, -50), (40, -36), (43, -24), (45, -14), (46, -4), (46, 4), (45, 14), (42, 22), (27, 44), (0, 50)], 1),   # 口。耳の下の あごの角（正面の絵の はば 46、横の絵で Y≈0）
    # ここから下は あごの線（正面の絵の はだの はばと、横の絵の 明るい面の 前はしを 合わせた線: y200 (34,-24)・y207 (26,-36)・y213 (13,-50)・あご先 y216）より うしろを
    # あごの下の面として 首へ すぼめる（前は 耳の下の y200〜207 が 幅 30 px 以上 はり出して、正面の絵の フードの内がわの 黒を 拾い、ヒゲのように 見えた）。
    # 顔の 下半分の 中心は 正面の絵で x 276（上の顔は 279）なので、ずらしを 小さくする。
    (200, [(0, -57), (14, -54), (26, -47), (31, -36), (34, -24), (30, -14), (28, -5), (27, 4), (27, 13), (26, 22), (22, 32), (0, 38)], (1.5, 1.0)),   # 下くちびる
    (207, [(0, -53), (9, -51), (17, -46), (22, -41), (26, -35), (25, -25), (25, -14), (25, -4), (25, 7), (23, 17), (18, 25), (0, 29)], (1, 1.0)),
    (215, [(0, -50), (5, -49), (9, -46), (13, -39), (18, -31), (22, -20), (24, -10), (24, -1), (24, 8), (21, 15), (16, 20), (0, 24)], (0, 1.0)),   # あご先の下
    (224, NECK, (0, 1.0)), (238, NECK, (0, 1.0)),   # 首（頭と つながった 1 つの面。下は フードの えりの中に 入る）
]
SKIN = []   # (y, 輪の点（XY）)。髪の うらがわの 点を はだの内がわに 置くのに使う
rings = []
for row in SKIN_ROWS:
    y, half, face = row[:3]; pts = []
    fc, fl = (FACE_C, FACE_L) if face == 1 else face if face else (0, 1)
    for k, (x, yy) in enumerate(half):            # 前の まん中 → 左 → うしろの まん中（正面の絵の 顔は 人の左がわが せまい: ふちが 中心から 43 px。右は 51 px）
        pts.append((x * (fl if k <= 4 else 1) + (fc if k <= 4 else 0), yy, GROUND - y))
    for k in range(len(half) - 2, 0, -1):         # うしろ → 右 → 前（まん中の 2 点は 1 回だけ）
        x, yy = half[k]; pts.append((-x + (fc if k <= 4 else 0), yy, GROUND - y))
    rings.append(pts); SKIN.append((y, np.array([p[:2] for p in pts], float)))
def orient_vote(P, i0, ref):
    """i0 から あとの面（1 つの loft で 巻きが そろっている）を、ref から 外向きが 多い向きに そろえて 決める"""
    V = np.array(P['v'], float); s = 0
    for i in range(i0, len(P['f'])):
        a, b, c = V[P['f'][i]]; m = (a + b + c) / 3; s += np.dot(np.cross(b - a, c - a), m - ref)
    if s < 0:
        for i in range(i0, len(P['f'])): f = P['f'][i]; f[1], f[2] = f[2], f[1]
    P.setdefault('fixed', set()).update(range(i0, len(P['f'])))
f0 = len(head['f']); loft(head, rings); orient_vote(head, f0, np.array([0, 0, GROUND - 130.])); HEAD_LOFT = range(f0, len(head['f']))

def skin_r(y, d):
    """高さ y で、軸から 向き d（XY）へ 進んだ はだの 半径"""
    y = min(max(y, SKIN[0][0]), SKIN[-1][0])
    for (y0, A), (y1, B) in zip(SKIN, SKIN[1:]):
        if y <= y1: R = A + (B - A) * (y - y0) / (y1 - y0); break
    best = 0
    for p, q in zip(R, np.roll(R, -1, 0)):   # 光線と 輪の 辺の 交わり
        e = q - p; den = d[0] * e[1] - d[1] * e[0]
        if abs(den) < 1e-9: continue
        t = (p[0] * e[1] - p[1] * e[0]) / den; u = (p[0] * d[1] - p[1] * d[0]) / den
        if t > 0 and -1e-6 <= u <= 1 + 1e-6: best = max(best, t)
    return best

# ---- 髪の殻 ----
# 外の形（とげを のぞいた なめらかな ふくらみ）: 高さごとに 人の右・左の はば（正面の絵）、前・うしろ（横の絵）
HAIR_ENV = [   # (y, 右, 左, 前, うしろ)
    (47, 16, 16, 14, 18), (53, 30, 25, 21, 26), (59, 42, 35, 40, 40), (65, 54, 50, 51, 54), (74, 64, 58, 63, 62), (86, 71, 67, 69, 73),
    (98, 74, 72, 75, 79), (110, 78, 76, 76, 82), (122, 81, 80, 74, 85), (131, 82, 82, 72, 87), (140, 74, 74, 68, 86), (150, 67, 67, 64, 83),
    (165, 66, 66, 60, 79), (180, 62, 62, 56, 73), (194, 54, 54, 52, 62), (207, 46, 46, 48, 54)]
HP = 2.3
def env_dims(y):
    return [interp([(r[0], r[i]) for r in HAIR_ENV], y) for i in (1, 2, 3, 4)]
def env_pt(phi, y):
    WR, WL, F, B = env_dims(y); s, c = math.sin(phi), math.cos(phi)
    return np.array([(WL if s >= 0 else WR) * sup(s, HP), -(F if c >= 0 else B) * sup(c, HP)])
def env_phi(X, Y, y):
    WR, WL, F, B = env_dims(y)
    a = math.copysign(abs(X / (WL if X >= 0 else WR)) ** (HP / 2), X); b = math.copysign(abs(Y / (F if Y <= 0 else B)) ** (HP / 2), -Y)
    return math.atan2(a, b)
# 下ふち: 前の まん中から 人の左 → うしろ → 人の右 → 前 へ ひと回り。(X, Y, 絵の行 y)。
#   正面の絵の 髪の下の線（毛先は 下へ とがる、すきまの おでこは 上へ とがる）と、横の絵の 同じ線から 読んだ。すきまの点は はだの すぐ前に置く。
HAIR_EDGE = [
    (9, -72, 117), (13, -72, 124),                    # 前がみ: まん中の房の 下の ふち、小さい毛先
    (30, -55, 107), (45, -50, 133), (49, -34, 116),   # すきま（おでこ）、左の房の 毛先（眉の上）、すきま（こめかみ）
    (56, -26, 146), (58, -17, 142), (60, -10, 171), (63, 1, 168),   # 耳の前に 下がる房（横の絵で 2 つの 毛先）
    (64, 7, 136), (85, 16, 133), (68, 28, 137),      # 耳の上: 横へ はねる毛先（正面の絵の 右の とげ）
    (62, 30, 172), (52, 36, 186), (46, 40, 201), (36, 47, 195), (24, 52, 204), (10, 55, 197),   # 耳の うしろ〜えりあし
    (-4, 56, 207), (-18, 55, 198), (-30, 52, 205), (-35, 48, 193), (-40, 44, 202), (-50, 38, 189), (-56, 32, 180),
    (-70, 28, 137), (-87, 14, 139), (-66, 7, 136),   # 耳の上: 横へ はねる毛先（正面の絵の 左の 下の とげ）
    (-63, 1, 166), (-56, -12, 173), (-56, -18, 145), (-52, -27, 150),   # 耳の前に 下がる房
    (-40, -55, 137), (-23, -57, 114), (-19, -70, 133), (-4, -72, 127),   # こめかみの房の 毛先、すきま、まん中の房の 毛先
]
# 頭の上は 3 面図の髪の 面の大きさ（横・うしろの絵で 40〜60 px の 三角）に合わせて、上ほど 点の少ない 輪にする。
#   輪どうしは 点の数が ちがうので、方位の順に 三角形で つなぐ（ジオデシックの ドームのように 半歩ずつ ずらす）。
HAIR_RINGS = [(47, 5, 0), (56, 9, .5), (69, 14, 0), (84, 20, .5)]   # (絵の行 y, 点の数, ずらし)。てっぺんの点は y 43
HAIR_T = [(.45, 0), (.85, .5)]   # 84 から 毛先までの 段（割合, 毛先の 出入りに 寄せる 割合）。ここからは 下ふちの 点ごとの 列
def under_pt(phi, P, y):
    """毛先 P（XY）の うらの点: 外の形の 法線の 逆へ 進んで、はだに 当たった所の 4 px 奥（軸へ 寄せると、正面から 横へ ずれて うらが 見えた）"""
    tg = env_pt(phi + .02, y) - env_pt(phi - .02, y); n = np.array([tg[1], -tg[0]]); n /= np.linalg.norm(n)
    if np.dot(n, P) < 0: n = -n
    d = -n; yy = min(max(y - 5, SKIN[0][0]), SKIN[-1][0])
    if np.linalg.norm(P) <= skin_r(yy, P / np.linalg.norm(P)): return P + d * 4   # すきまの点（はだの 内がわに もう いる）
    for (y0, A), (y1, B) in zip(SKIN, SKIN[1:]):
        if yy <= y1: R = A + (B - A) * (yy - y0) / (y1 - y0); break
    best = None
    for a, b in zip(R, np.roll(R, -1, 0)):   # P から d へ 進む 光線と 輪の 辺
        e = b - a; den = d[0] * e[1] - d[1] * e[0]
        if abs(den) < 1e-9: continue
        w = a - P; tt = (w[0] * e[1] - w[1] * e[0]) / den; u = (w[0] * d[1] - w[1] * d[0]) / den
        if tt > 0 and -1e-6 <= u <= 1 + 1e-6: best = tt if best is None else min(best, tt)
    if best is None: return P + d * 4
    return P + d * (best + 4)
def zip_band(P, A, B):
    """輪 A と 輪 B（どちらも (点の番号, 方位) の一覧で 方位の順）を 三角形で つなぐ。点の数が ちがってよい"""
    a0 = min(range(len(A)), key=lambda i: A[i][1]); b0 = min(range(len(B)), key=lambda i: B[i][1])
    A = A[a0:] + A[:a0]; B = B[b0:] + B[:b0]
    ang = lambda L, i: L[i % len(L)][1] + 2 * math.pi * (i // len(L))
    i = j = 0
    while i < len(A) or j < len(B):
        if j >= len(B) or (i < len(A) and ang(A, i + 1) <= ang(B, j + 1)):
            P['f'].append([A[i % len(A)][0], A[(i + 1) % len(A)][0], B[j % len(B)][0]]); i += 1
        else:
            P['f'].append([A[i % len(A)][0], B[(j + 1) % len(B)][0], B[j % len(B)][0]]); j += 1
f_hair = len(head['f'])
top = len(head['v']); head['v'].append((0, 2, GROUND - 43))   # てっぺん
prev = None
for y, n, off in HAIR_RINGS:
    R = []
    for k in range(n):
        phi = -math.pi + 2 * math.pi * (k + off) / n; R.append((len(head['v']), phi)); head['v'].append((*env_pt(phi, y), GROUND - y))
    if prev is None:
        for k in range(n): head['f'].append([top, R[k][0], R[(k + 1) % n][0]])
    else: zip_band(head, prev, R)
    prev = R
f0 = len(head['f']); orient_vote(head, f_hair, np.array([0, 0, GROUND - 120.]))
cols = []
for X, Y, y in HAIR_EDGE:
    phi = env_phi(X, Y, y); P = np.array([X, Y], float); col = []
    for t_, s in HAIR_T:
        yy = HAIR_RINGS[-1][0] + (y - HAIR_RINGS[-1][0]) * t_; e = env_pt(phi, yy); col.append((*(e * (1 - s) + P * s), GROUND - yy))
    col.append((X, Y, GROUND - y))
    col.append((*under_pt(phi, P, y), GROUND - y + 5))   # うら: はだの 内がわへ 折り返す
    cols.append(col)
o = len(head['v']); f0 = len(head['f']); loft(head, [list(r) for r in zip(*cols)], cap0=False, cap1=False)
nb = len(cols[0]) - 1; nc = len(cols)
zip_band(head, prev, [(o + k, env_phi(X, Y, y)) for k, (X, Y, y) in enumerate(HAIR_EDGE)])   # 84 の輪と 列の 1 段めを つなぐ
orient_vote(head, f0, np.array([0, 0, GROUND - 120.]))
head['hair'] = set(range(f_hair, len(head['f'])))                                 # 髪の面（向きの 重みを 変える）
head['under'] = set(range(f0 + (nb - 1) * 2 * nc, f0 + nb * 2 * nc))              # 髪の うら（下ふちから 内へ 折り返す 帯）: 3 面図では 影の こげ茶
# 飛び出た房（とがった 三角すい）: (先, 根もとの点…)。根もとは 殻の 内がわ
TUFTS = [
    ((14, 16, 39), [(14, 10, 60), (30, 14, 60), (20, 30, 60)]),               # てっぺんの 細い とげ（3 面図 すべてで 上に 立つ）
    ((-47, -22, 41), [(8, 2, 48), (-4, -12, 53), (-30, -6, 59), (2, 14, 52)]),  # てっぺんから 人の右へ 寝て はねる房
    ((-86, 8, 86), [(-38, 2, 62), (-66, -8, 96), (-66, 22, 96)]),             # 右の 上の 横の 房（正面の絵で 先から 頭の 左上の ふちへ まっすぐ）
]
for tip, base in TUFTS:
    pts = [(x, yy, GROUND - y) for x, yy, y in [tip] + base]; o = len(head['v']); head['v'] += pts
    c = np.mean(np.array(pts, float), 0); n = len(base); f0 = len(head['f'])
    for k in range(n): head['f'].append([o, o + 1 + k, o + 1 + (k + 1) % n])
    head['f'].append([o + 1 + k for k in range(n)][:3])
    head.setdefault('oref', {}).update({i: c for i in range(f0, len(head['f']))}); head['hair'].update(range(f0, len(head['f'])))
# 鼻: 眉間から 鼻先へ 稜線のある 三角の 出っぱり。左右の 面と 下の面（正面の絵で 下は 影）
NZ = lambda y: GROUND - y
nose = [(FACE_C, -59, NZ(146)), (FACE_C - 6, -58.5, NZ(158)), (FACE_C + 6, -58.5, NZ(158)), (FACE_C, -72, NZ(173)), (FACE_C - 11, -58, NZ(178)), (FACE_C + 11, -58, NZ(178)), (FACE_C, -61, NZ(181))]
o = len(head['v']); head['v'] += nose; f0 = len(head['f'])
head['f'] += [[o + a, o + b, o + c] for a, b, c in ((0, 1, 3), (1, 4, 3), (0, 3, 2), (2, 3, 5), (3, 4, 6), (3, 6, 5))]
head.setdefault('oref', {}).update({i: np.array([FACE_C, -40, NZ(165)]) for i in range(f0, len(head['f']))})
# 耳: 頭の横から 少し 外へ 出た 板（横の絵で x 673〜700、y 137〜183。正面・うしろの絵で 外の はしは 中心から 72 px）。前の ふちは 頭に つき、うしろの ふちが 外へ ひらく
for sg in (1, -1):
    ear = [(53, -3, NZ(140)), (52, -4, NZ(178)), (68, 10, NZ(137)), (73, 26, NZ(149)), (69, 22, NZ(172)), (60, 12, NZ(182)), (61, 20, NZ(152))]
    o = len(head['v']); head['v'] += [(sg * x, yy, z) for x, yy, z in ear]; f0 = len(head['f'])
    head['f'] += [[o + a, o + b, o + c] for a, b, c in ((0, 2, 1), (2, 3, 1), (3, 4, 1), (4, 5, 1), (2, 6, 3), (3, 6, 4), (4, 6, 5))]
    head.setdefault('oref', {}).update({i: np.array([0, 10, NZ(160)]) for i in range(f0, len(head['f']))})
    head.setdefault('twoside', []).extend(range(f0, len(head['f'])))   # 耳は 板なので 裏も 足す（向きを そろえたあと）
# 首は はだの頭の 下の段（224・238）に つないだ（前は べつの 8 角の柱で、あごの下に 箱のように 見えた）

def loft_c(P, rings, cens, cap0=True, cap1=True, col=False, solid=None, closed=True):
    """輪を つなぎ、面の 向きの もとを 輪の 中心に する（ふたは 隣の 輪の 中心から 外へ）。
    col: 縦の 列（同じ 方位の 四角形）ごとに 使う絵の向きを 1 つに そろえる（段ごとに 決めると、ななめの面で 横と うしろの絵が まだらに 入った）。
    solid: {段の番号 または 'cap': 色}。その段の面を 1 色にする"""
    f0 = len(P['f']); n = len(rings[0]); m = len(rings); kk = n if closed else n - 1   # kk: 1 段の 四角形の 数
    loft(P, rings, closed=closed, cap0=cap0, cap1=cap1); o = P.setdefault('oref', {})
    if col:
        gs = [new_group() for _ in range(kk)]
        for i in range(m - 1):
            for k in range(kk): P['grp'][f0 + i * 2 * kk + 2 * k] = P['grp'][f0 + i * 2 * kk + 2 * k + 1] = gs[k]
    for key, colr in (solid or {}).items():
        fs = range(f0 + (m - 1) * 2 * kk, len(P['f'])) if key == 'cap' else range(f0 + key * 2 * kk, f0 + (key + 1) * 2 * kk)
        P.setdefault('solid', {}).update({j: colr for j in fs})
    for j in range(f0, len(P['f'])):
        q = j - f0; i = q // (2 * kk)
        if i < m - 1: o[j] = (np.array(cens[i], float) + np.array(cens[i + 1], float)) / 2
        else: o[j] = np.array(cens[1] if (cap0 and q - (m - 1) * 2 * kk < n) else cens[-2], float)
# ---- 胴: 肩かけ（ずきん つき）から チュニックの すそまで。肩かけより下は はばを チュニックに 限る ----
torso = part('torso', 'root', (0, 0, GROUND - 497))
TUNIC_LO = lambda y: 140 if y < 288 else 196
zs = [207, 230, 242, 260, 276, 288, 294, 310, 340, 380, 405, 440, 470, 497]   # 上は ずきんの えりの ふち（うしろは あごの うしろに 立ち上がり、前は 首の下へ 下がる）
def torso_side(y):
    f, b = side_span(y, 595, 800, 640)
    if y > 292: b = min(b, 722)        # 肩かけより下の うしろは 体（マントは べつの膜）
    if y < 218: f = max(f, CXS - 30)   # えりの前は 首の前より 出さない（横の絵の この高さの 前は あご）
    return f, b
trings = body_rings([211] + zs[1:], lambda y: half_left(y, TUNIC_LO(y)), torso_side, 10, 2.2)   # ふちの はばは y 211 で はかる（y 207 の行は x 243 に 1 px の 白い 切れめが あり、あごの はば 31 を はかって、首から 肩へ 細長い ひれが 出ていた）
# 肩かけ・ずきんの 下の 体（肩と 胸）。肩かけと ずきんは べつの 殻にする（前は 胴の 輪が 肩かけと ずきんの はばまで 広がり、
#   その下で 水平に すぼまって、肩かけの すそが 平らな かさ（白一色で ランプの かさ）になり、ずきんは 絵だけだった）
CORE = {230: (None, None, 55), 242: (60, -36, 44), 260: (80, -42, 48), 276: (86, -46, 48), 288: (82, -50, 48)}   # y: (X 半分, 前の Y, うしろの Y)。None は 今のまま
# 胸から 下: 正面の絵で チュニックの 横は 腕の 内がわで まっすぐ ±70（前は 袖の 外まで ±79 で 箱に 見え、腕との あいだの マントの 内の 暗さが なかった）。
#   ベルトより 下は すそ（べつの 布）の 中の 腰で、ももの 根元（y 497 で ±76）へ つなぐ
CORE.update({294: (78, -54, 48), 310: (73, -58, 48), 340: (70, -58, 48), 380: (69, -56, 48), 405: (67, -54, 47), 440: (68, -52, 45), 470: (72, -48, 42), 497: (76, -40, 38)})
for i, y in enumerate([211] + zs[1:]):
    if y in CORE:
        r = trings[i]; hw0 = max(abs(q[0]) for q in r); yf0 = min(q[1] for q in r)
        hw, yf, yb = CORE[y]; trings[i] = ring(0, 0, GROUND - y, hw or hw0, hw or hw0, -(yf or yf0), yb, 10, 2.2)
# えりの ふち: 横の絵で ずきんの 上の ふちは うしろが y 207、前へ 下がって 首の前で y 222（前は 平らな ふたが あごの高さに あり、
# うしろの絵の 髪の色を 拾って あごの下が ヒゲのように 見えた）
YC = np.mean([q[1] for q in trings[0]])
trings[0] = [(x, yy, GROUND - (207 + 15 * max(0., (YC - yy) / (YC - min(q[1] for q in trings[0]))) ** 1.5)) for x, yy, _ in trings[0]]
f0 = len(torso['f']); loft(torso, trings, cap0=False); TORSO_BAND = range(f0, f0 + 2 * 10)   # ふちの すぐ下の 帯
# ふちの内がわ: ふちの上（ずきんの 灰色）→ 首の まわりへ 下がる 内がわ（暗い）→ 底。首の 輪より 4 px 外
def neck_out(X, Y, z, m=4):
    a = math.atan2(X, -Y); s_, c_ = math.sin(a), math.cos(a)
    r = np.array([24 * sup(s_, 2.3), -(23 if c_ >= 0 else 22) * sup(c_, 2.3)]); d = r / np.linalg.norm(r)
    return r + d * m
R0 = trings[0]; lip, inner = [], []
for X, Y, z in R0:
    nk = neck_out(X, Y, z); lip.append((*(nk + (np.array([X, Y]) - nk) * .45), z)); inner.append((*nk, GROUND - 238))
f1 = len(torso['f']); loft(torso, [R0, lip, inner], cap0=False)
torso.setdefault('oref', {}).update({i: np.array([0, 0, GROUND - 420.]) for i in range(f1, len(torso['f']))})
TORSO_LIP = range(f1, f1 + 2 * 10); TORSO_IN = range(f1 + 2 * 10, len(torso['f']))

# ---- 肩かけ: 首から 肩の先へ 広がる 円すいの 布。すそは 正面の絵で W 字（肩の先 y 277 → 胸の 左右 y 300 → 留め金 y 266）----
#   はばは 正面の絵の りんかく（y 244: ±104、y 260: ±118、肩の先 ±129）、前後は 横の絵の 前はし。すそは 内へ 折り返して うらを 暗い 1 色にする。
MANTLE_A = [0, 28, 60, 90, 125, 155, 180, 205, 235, 270, 300, 332]   # 輪の 方位（度。0 が 前、90 が 人の左）
MANTLE_HEM = {0: 266, 28: 300, 60: 292, 90: 278, 125: 294, 155: 300, 180: 302}   # すその y（左右 同じ。28 度が 胸の いちばん 下）
MANTLE = [(228, 78, -30, 46), (244, 104, -42, 56), (260, 118, -48, 64), ('hem', 129, -51, 74)]   # (y, X 半分, 前の Y, うしろの Y)
MANTLE_UNDER = (45, 44, 41)   # すその うら（横の絵の すその 暗い 線）
def mantle_ring(y, hx, yf, yb, inset=0, up=0):
    pts = []
    for a in MANTLE_A:
        t = math.radians(a); s_, c_ = math.sin(t), math.cos(t)
        yy = (MANTLE_HEM[a if a <= 180 else 360 - a] if y == 'hem' else y) - up
        Y = (yf + inset) * sup(c_, 2.2) if c_ >= 0 else -(yb - inset) * sup(c_, 2.2)
        pts.append(((hx - inset) * sup(s_, 2.2), Y, GROUND - yy))
    return pts
mantle = part('mantle', 'torso', (0, 0, GROUND - 260))
mr = [mantle_ring(*m_) for m_ in MANTLE]
loft_c(mantle, mr, [(0, (yf + yb) / 2, GROUND - (y if y != 'hem' else 285)) for y, _, yf, yb in MANTLE], cap0=False, cap1=False, col=True)
loft_c(mantle, [mr[-1], mantle_ring(*MANTLE[-1], inset=7, up=3)], [(0, 10, GROUND - 240), (0, 10, GROUND - 240)], cap0=False, cap1=False, solid={0: MANTLE_UNDER})

# ---- ずきん（うしろに たおした フード）: 首の うしろの 袋。うしろの絵で 上は ±62（y 207）、いちばん 広い所 ±85（y 225）、
#   下は V 字に すぼまって y 290 で とがる。横の絵で うしろへ Y 93 まで ふくらむ（y 240〜262）。前がわは 胴と 肩かけの 中 ----
HOOD = [(210, 58, 28, 60), (222, 82, 30, 84), (240, 80, 34, 92), (258, 62, 40, 93), (274, 34, 46, 84), (288, 8, 54, 68)]   # (y, X 半分, 前の Y, うしろの Y)
hood = part('hood', 'torso', (0, 50, GROUND - 240))
loft_c(hood, [ring(0, (yf + yb) / 2, GROUND - y, hx, hx, (yb - yf) / 2, (yb - yf) / 2, 8, 2.2) for y, hx, yf, yb in HOOD],
       [(0, (yf + yb) / 2, GROUND - y) for y, hx, yf, yb in HOOD], cap0=False, col=True)

# ---- ベルト: 腰の 帯（正面の絵で y 381〜405、左はし ±70）。胴より 3 px 外。上下の ふちは 内へ 折る ----
#   前の 留め金は 3.5 px 出た 板（絵の 留め金 x 258〜292、y 382〜410）。色は 絵（前）と、横・うしろは 測った 茶 1 色
BELT_COL, TUNIC_SIDE, STRAP_COL, TRIM_COL, SKIRT_IN = (88, 64, 48), (100, 110, 116), (110, 80, 61), (150, 145, 134), (52, 58, 64)
belt = part('belt', 'torso', (0, 0, GROUND - 393)); belt['side_fill'] = BELT_COL
def belt_ring(y, d): return ring(0, 0, GROUND - y, 69 + d, 69 + d, 56 + d, 48 + d, 16, 2.2)
loft_c(belt, [belt_ring(381, -1), belt_ring(380, 3), belt_ring(406, 3), belt_ring(405, -1)], [(0, -4, GROUND - y) for y in (381, 380, 406, 405)], cap0=False, cap1=False)
BELT_BAND = range(0, len(belt['f']))
def buckle_ring(Y, ins):
    return [(x - math.copysign(ins, x), Y, GROUND - (y + (ins if y < 396 else -ins))) for x, y in ((-17, 382), (17, 382), (17, 410), (-17, 410))]
loft_c(belt, [buckle_ring(-57, 0), buckle_ring(-61, 0), buckle_ring(-62.5, 2)], [(0, -57, GROUND - 396), (0, -61, GROUND - 396), (0, -62.5, GROUND - 396)], cap0=False, cap1=True)

# ---- すそ: チュニックの ベルトより 下の 布（両面）。前は 逆 V 字に あく（正面の絵で ベルトの下 y 410 から すそ y 495 で ±19）。
#   はばは 正面の絵で y 410 の ±75 から すその ±92 へ 広がる。前後は 横の絵の 前はし（Y −60〜−64）。
#   すそは 横が 上がる（正面の絵で 横 y 475 → 前の あわせ y 495。横の絵の 横 y 488 との あいだを 取って 480）。うらは 暗い 1 色 ----
SKIRT = [(405, 70, 57, 49), (420, 75, 60, 51), (445, 83, 62, 54), (470, 89, 63, 57), ('hem', 92, 64, 58)]   # (y, X 半分, 前の Y, うしろの Y)
SKIRT_HEM = [(0, 495), (30, 490), (60, 483), (90, 479), (125, 481), (155, 482), (180, 482)]   # (方位, すその y)
SKIRT_A = [30, 60, 90, 125, 155, 180, 205, 235, 270, 300, 330]
def skirt_ring(y, hw, yf, yb, inset=0, up=0):
    ow = max(0., ((495 if y == 'hem' else y) - 410) / 85 * 19)   # 前の あきの はばの 半分
    a0 = math.degrees(math.asin(min(1., (ow / hw) ** 1.1))); pts = []
    for a in [a0] + SKIRT_A + [360 - a0]:
        t = math.radians(a); s_, c_ = math.sin(t), math.cos(t)
        yy = (interp(SKIRT_HEM, a if a <= 180 else 360 - a) if y == 'hem' else y) - up
        Y = -(yf - inset) * sup(c_, 2.2) if c_ >= 0 else -(yb - inset) * sup(c_, 2.2)
        pts.append(((hw - inset) * sup(s_, 2.2), Y, GROUND - yy))
    return pts
skirt = part('skirt', 'torso', (0, 0, GROUND - 405)); skirt['side_fill'] = TUNIC_SIDE
loft_c(skirt, [skirt_ring(*q) for q in SKIRT], [(0, 0, GROUND - (q[0] if q[0] != 'hem' else 485)) for q in SKIRT], cap0=False, cap1=False, col=True, closed=False)
SKIRT_N = len(skirt['f'])
loft_c(skirt, [skirt_ring(*SKIRT[-1]), skirt_ring(*SKIRT[-1], inset=5, up=3)], [(0, 0, GROUND - 450)] * 2, cap0=False, cap1=False, closed=False, solid={0: TRIM_COL})   # すその 折り返し
skirt['twoside'] = list(range(SKIRT_N))   # うら（面を 裏返して 足す。足したあとの 番号に 暗い色）

# ---- マント: 背中がわ 半分の膜（両面）。はばは うしろの絵、うしろへの ふくらみは 横の絵 ----
#   うしろの絵で マントの 左右の はしは 腕との あいだの 白い すきまの 内がわ: y 335 で ±84 → y 545 で ±127、すみは y 554 で ±128。
#   すそは まん中が y 539 まで 上がり、すみだけが 下がる。横の絵で すその 前の はしは Y 59（足との あいだに 白い すきま）、うしろは Y 118。
#   （前は はばを 腕の 上から 測って 広すぎ、前の はしが Y 0 で 足の うしろ半分を おおい、いちばん下の 輪は 足を 拾って はばが つぶれていた）
cape = part('cape', 'torso', (0, 0, GROUND - 290))
zs = [290, 320, 360, 400, 440, 480, 520, 'hem']
CAPE_HW = [(290, 82), (335, 84), (365, 88), (395, 94), (425, 101), (455, 108), (485, 115), (515, 121), (545, 127), (554, 128)]
CAPE_EDGE = [(290, 20), (335, 30), (400, 42), (480, 54), (553, 59)]   # はしの Y（前の はし）
def cape_back(y):
    if y == 'hem': return 118
    rs = [r for r in rows_run('side', y, 700, 810) if r[1] > 722]
    return (max(r[1] for r in rs) if rs else 760) - CXS
rings = []
for y in zs:
    bk = cape_back(y); m = 9; pts = []
    for k in range(m):
        t = math.radians(-90 + 180 * k / (m - 1)); s, c = math.sin(t), math.cos(t)
        yy = 539 + 15 * abs(s) ** 4 if y == 'hem' else y
        hw = interp(CAPE_HW, yy); ye = interp(CAPE_EDGE, yy)
        pts.append((hw * sup(s, 2.2), ye + (bk - ye) * sup(c, 2.2), GROUND - yy))
    rings.append(pts)
loft(cape, rings, closed=False); CAPE_RINGS = [np.array(r) for r in rings]
cape['noview'] = {'right'}   # 右横（うらがえした 横の絵）は 使わない: 左横の絵の マントは 腕と かばんの うしろで、うつすと 袖の 青や 手の 色の かたまりに なった

# ---- 足: もも〜ひざ と すね〜ブーツ。正面は それぞれの かたまり、横は 両足が かさなった かたまり ----
def leg_rings(sign, zs, n=8):
    rings = []
    for y in zs:
        yy = max(y, 560)                                   # マントの すそより上は マントと くっつくので 560 の はばを使う
        lo, hi = (150, CXF - 1) if sign < 0 else (CXF + 1, 400)
        r = run_at('front', yy, CXF + sign * 50, lo, hi) or (CXF - 75, CXF - 25)
        cxl = (r[0] + r[1]) / 2 - CXF if sign < 0 else (r[0] + r[1]) / 2 - CXF; hw = (r[1] - r[0]) / 2
        f, b = side_span(y, 595, 735, 675)
        rings.append(ring(cxl, 0, GROUND - y, hw, hw, CXS - f, b - CXS, n, 2.4))
    return rings
# ---- ブーツ: 折り返し・すね（かかとまで）・足の甲と つま先・底。3 面図の 人の右足で 測り、左足は 左右を うつす ----
#   前は すねの輪を 底まで のばし、足も 輪の はば（横の絵で つま先から かかとまで）で 作っていたので、甲が 平らな 板になり、
#   つま先の上に 白っぽい 色が 写っていた。
#   ・折り返し: 下へ 少し 広がる 帯（正面 はば 66→74、横 73→80）。前の まん中に V 字の 切れ目（下はしが y 600 まで 上がる）。
#     うしろの まん中の 下はしは 少し 上がる。上と 下は 内へ 折り返して すねに つなぐ。
#   ・すね: 折り返しの 下から 底まで（足首に 少し ふくらむ 帯、その下は かかと）。
#   ・足: 正面の絵で つま先は 外へ 開く（かかと X −53 → つま先 −72）ので、かかとから つま先への 軸に 直角な 輪で 作る。
#     横の絵で 甲は 足首（Y −16, y 673）から つま先（Y −62, y 694）へ 下がり、つま先の 前の面は ほぼ 縦（y 694〜712）。
#   ・底: 足と かかとの りんかくより 少し 大きい 平らな 板（y 712〜719）。すねと 足の 下はしは 底の 中（y 714）まで のばす。
BOOT_SOLE = (68, 52, 41)     # 底（3 面図の 底の 帯）
BOOT_UNDER = (64, 37, 23)    # 折り返しの 下・V 字の 切れ目の 中（正面の絵の 切れ目の 中の 影）
BOOT_RIM = (92, 63, 42)      # 折り返しの 上の ふち（ズボンの 下に ほぼ かくれる）
BOOT_O, BOOT_D = (-53., 40.), (-.175, -.985)   # かかとの 中心（X, Y）と つま先への 向き（人の右足）
BOOT_E = (-.985, .175)                           # 外がわへの 向き（右足では −X。BOOT_D に 直角）
CUFF = [   # (y, 前の まん中の y, うしろの まん中の y, X 中心, X 半分, Y 中心, Y 半分)
    (591, 591, 591, -50, 28, 12, 30),       # 上の 折り返し（ズボンの下へ）
    (588, 588, 588, -50, 33, 11.5, 36.5),   # 上はし
    (622, 600, 618, -51, 37, 12.5, 39.5),   # 下はし（前に V 字の 切れ目）
    (624, 624, 624, -51.5, 27, 14, 30),     # 下の 折り返し（すねへ）
]
CUFF_A = [0, 7, 45, 90, 135, 180, 225, 270, 315, 353]   # 折り返しの 輪の 方位（度。0 が 前）。前の ±7 度は V 字の 切れ目の 下の 角（正面の絵で はば 18 px）
SHAFT = [(590, -50, 27, -19, 44), (626, -51, 28, -17, 45), (662, -52, 25, -15, 43),
         (669, -52, 27.5, -17, 45.5), (677, -52, 25, -15, 44), (714, -53, 26, -12, 46)]   # (y, X 中心, X 半分, 前の Y, うしろの Y)
FOOT = [(35, 24, 668), (57, 26, 673), (75, 26, 683), (95, 23, 691), (110, 19, 697)]
#   ↑ (軸の 長さ s, 半分の はば, 上の y)。下は 底の 中（y 714）。つま先の 内がわは 正面の絵の つま先の 面の はし（x 225）に 合わせる（はみ出すと 絵の 線が 甲に すじで 写った）
FOOT_Q = [(-1, 0), (1, 0), (1, .55), (.45, 1), (-.45, 1), (-1, .55)]   # 足の 輪の 形（はば, 高さの 割合）。下は 平ら
SOLE = [(-7, -16), (-7, 16), (-2, 26), (60, 28), (85, 28), (100, 25), (112, 8),
        (112, -8), (100, -25), (85, -28), (60, -28), (-2, -26)]   # 底の りんかく（s, 外への はば）
def foot_xy(s_, t):
    return (BOOT_O[0] + s_ * BOOT_D[0] + t * BOOT_E[0], BOOT_O[1] + s_ * BOOT_D[1] + t * BOOT_E[1])
def boot(P, sign):
    mx = lambda X: -sign * X   # 人の右足の X を この足の X へ
    rings, cens = [], []
    for i, (y, yf, yb, cx, hx, cy, hy) in enumerate(CUFF):
        r = []
        for k, a in enumerate(CUFF_A):
            t = math.radians(a); sn, cs = math.sin(t), math.cos(t)
            yy = yf if a == 0 else yb if a == 180 else y
            r.append((mx(cx + hx * sup(sn, 3)), cy - hy * sup(cs, 3), GROUND - yy))
        rings.append(r); cens.append((mx(cx), cy, GROUND - (612 if i == 0 else 605)))   # 上の 折り返しは 上向き、下の 折り返しは 下向きに なるように
    loft_c(P, rings, cens, cap0=False, cap1=False, col=True, solid={0: BOOT_RIM, 2: BOOT_UNDER})
    rings = [ring(mx(cx), (yf + yb) / 2, GROUND - y, hx, hx, (yb - yf) / 2, (yb - yf) / 2, 8, 2.4) for y, cx, hx, yf, yb in SHAFT]
    loft_c(P, rings, [(mx(cx), (yf + yb) / 2, GROUND - y) for y, cx, hx, yf, yb in SHAFT], cap0=False, cap1=False, col=True)   # 上は 折り返しの中、下は 底の中
    rings, cens = [], []
    for s_, hx, yt in FOOT:
        r = []
        for t, h in FOOT_Q:
            X, Y = foot_xy(s_, t * hx); r.append((mx(X), Y, GROUND - (714 - h * (714 - yt))))
        X, Y = foot_xy(s_, 0); rings.append(r); cens.append((mx(X), Y, GROUND - (714 + yt) / 2))
    loft_c(P, rings, cens, col=True)
    top = [(mx(foot_xy(a, b)[0]), foot_xy(a, b)[1], GROUND - 712) for a, b in SOLE]   # 底の 厚みは 3 面図の 帯（y 712〜719）
    bot = [(x, y, GROUND - 719) for x, y, _ in top]
    X, Y = foot_xy(50, 0)
    loft_c(P, [top, bot], [(mx(X), Y, GROUND - 705), (mx(X), Y, GROUND - 724)], solid={0: BOOT_SOLE, 'cap': BOOT_SOLE})
for sign, nm in ((-1, 'R'), (1, 'L')):
    th = part('thigh' + nm, 'root', (sign * 48, 4, GROUND - 497))
    loft(th, leg_rings(sign, [492, 520, 560, 584]) + [ring(-sign * -50, 12, GROUND - 598, 27, 27, 30, 30, 8, 2.4)])   # 下はしは 折り返しの 中へ すぼめる
    sh = part('shin' + nm, 'thigh' + nm, (sign * 52, 4, GROUND - 598))
    boot(sh, sign)
    sh['noview'] = {'left'} if sign < 0 else {'right'}   # 足の 内がわ（両足の あいだ）は 横の絵には ない（左横の絵の そこには 手前の 左足が 描いてあり、つま先に 黒い すじが 出た）

# ---- 腕: 肩・ひじ・手首・指先を むすぶ筒。太さは 正面の絵を 軸に直角に はかる ----
ARM = {'R': [(188, 288), (150, 345), (104, 398), (92, 470)]}   # 肩・ひじ・手首（手袋の 折り返しの 下はし の 中心）・指先
ARM['L'] = [(2 * CXF - x, y) for x, y in ARM['R']]
ARM_DEPTH_Y = 8
ARM_Y = [22, 14, -2, -12]   # 肩・ひじ・手首・指先の 前後（横の絵で はかった。下へ行くほど 前）
def width_perp(p, d, lim):
    """正面の絵で 点 p から 軸 d に直角に 前景が つづく はば（左右の 合計の半分）"""
    nx, ny = -d[1], d[0]; tot = 0
    for sgn in (1, -1):
        k = 0
        while k < lim and 0 <= int(p[1] + sgn * ny * k) < IH and FG[int(p[1] + sgn * ny * k), int(p[0] + sgn * nx * k)]: k += 1
        tot += k
    return tot / 2
def arm_tube(P, pts, rclamp, n=8, yoffs=None, flat=1.0):
    A = [np.array(q, float) for q in pts]; rings = []; yoffs = yoffs or [ARM_DEPTH_Y] * len(pts)
    for i, c in enumerate(A):
        d = A[min(i + 1, len(A) - 1)] - A[max(i - 1, 0)]; d /= np.linalg.norm(d)
        r = min(width_perp(c, d, 60), rclamp[i]); X = c[0] - CXF; Z = GROUND - c[1]
        dx, dz = d[0], -d[1]; sx, sz = dz, -dx                   # 軸に直角（X Z 面の中）
        rings.append([(X + sx * r * math.cos(t), yoffs[i] + r * flat * math.sin(t), Z + sz * r * math.cos(t))
                      for t in (2 * math.pi * (k + .5) / n for k in range(n))])
    loft(P, rings)
# 手: 指を そろえた 塊と、べつの 親指（どちらも 人の右手の 正面の絵の 列 x・行 y で 書く。左手は 左右を うつす）。
#   手のひらは 体を向く: 横の絵で 前後に 64〜70 px、正面の絵で 左右に 24 px（指）。前は 断面が 90 度 まわった 板で、
#   指先へ 太さ 16 の 点まで すぼめていたので、横から見ると とげに 見えた。先は 丸めずに 平らに 閉じる。
HAND = [   # (x, y, 左右の 半分, 前後の 半分, 前後の 中心 Y)。正面の絵の 行ごとの はば と、横の絵の 手の 前はし・うしろはし から
    (106, 394, 15, 19, -2),    # 手首（手袋の 折り返しの 中に かくれる）
    (95, 416, 19, 23, -5),     # 手の甲
    (82, 434, 15, 26, -8),     # 指の つけ根
    (75, 452, 12, 29, -11),    # 指（人さし指が 前へ 出る）
    (74, 466, 11, 27, -11),
    (72, 476, 6, 21, -11),     # 指先（内へ 曲がる）
]
THUMB = [(108, 414, 8, 8, -24), (109, 432, 7, 7, -34), (108, 446, 6, 6, -37), (108, 451, 4, 3, -37)]   # 親指（正面の絵で 体がわに はなれて 見える。横の絵では 前。先は 太いまま）
# 前腕: ひじがわの はだ と、手首へ すぼまる 手袋の 折り返し（円すい台）。正面の絵で 折り返しの 上はしは (106,344)〜(152,372)、
#   下はしは (88,392)〜(118,406)。前は 手首を 15 px 外に 置いていたので、手との あいだに すき間と 段が 出ていた。
FORE = [
    (152, 340, 20, 16, 13),    # はだ（上腕の 中から）
    (139, 351, 19, 16, 12),    # はだ（折り返しの 中へ）
    (129, 358, 27, 26, 9),     # 折り返しの 上はし（広がる）
    (116, 378, 22, 24, 5),
    (104, 398, 17, 20, -2),    # 折り返しの 下はし（手首）
]
def limb_mesh(P, sg, spec, n=8, p=2.4):
    """spec の 輪を つないだ 筒（両はしは 平らに 閉じる）。面の 向きは 筒の 軸から 外へ"""
    pts = [(-sg * (x - CXF), GROUND - y) for x, y, *_ in spec]; rings, cen = [], []
    for i, (x, y, hx, hy, yc) in enumerate(spec):
        a, b = np.array(pts[max(i - 1, 0)]), np.array(pts[min(i + 1, len(pts) - 1)]); d = (b - a) / np.linalg.norm(b - a)
        sx, sz = d[1], -d[0]; X, Z = pts[i]
        rings.append([(X + sx * hx * sup(math.cos(t), p), yc + hy * sup(math.sin(t), p), Z + sz * hx * sup(math.cos(t), p))
                      for t in (2 * math.pi * (k + .5) / n for k in range(n))]); cen.append(np.array([X, yc, Z]))
    f0 = len(P['f']); loft(P, rings); m = len(rings)
    for j in range(f0, len(P['f'])):
        q = j - f0; i = q // (2 * n)
        P.setdefault('oref', {})[j] = (cen[i] + cen[i + 1]) / 2 if i < m - 1 else (cen[1] if j < len(P['f']) - n else cen[-2])
def seg(a, b, ts): return [(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t) for t in ts]
def segy(a, b, ts): return [a + (b - a) * t for t in ts]
for nm in ('R', 'L'):
    S, E, W, H = ARM[nm]; sg = -1 if nm == 'R' else 1
    YS, YE, YW, YH = ARM_Y
    ua = part('upper' + nm, 'torso', (S[0] - CXF, YS, GROUND - S[1]))
    t = [0, .35, .7, 1.05]; arm_tube(ua, seg(S, E, t), [26, 26, 24, 22], yoffs=segy(YS, YE, t))
    fa = part('fore' + nm, 'upper' + nm, (E[0] - CXF, YE, GROUND - E[1]))
    limb_mesh(fa, sg, FORE)
    hd = part('hand' + nm, 'fore' + nm, (W[0] - CXF, YW, GROUND - W[1]))
    limb_mesh(hd, sg, HAND); limb_mesh(hd, sg, THUMB, n=6)

# ---- かばん: マントの 左うしろの 上に のせた 箱。外の 面（ふたと 留め金）は 外うしろへ 70 度、はばの 半分 53、厚みの 半分 20。
#   ゲームの 絵（うしろ ななめ上）で かばんは マントの 上に のり、ふたが ほぼ 真うしろを 向く（はしの 面は ふたの 1/7 ほど）。
#   3 面図の 横の絵の 位置（Y 16〜106）に 置くと、マント（腰で Y 86〜104 まで ふくらむ）の 中に うまり、うしろから 下半分が 消えた。
#   70 度は マントの うしろの 面の 向き（腰で X 30〜90 の 間 傾き 0.4）と ほぼ 同じなので、箱の 内の 面が マントに そって のる。
#   マントは 下へ ひろがるので、箱も 下ほど 外へ（y 1 px ごとに 0.21）。位置は マントの 外 1.5 px（はかって 決めた）。
#   3 つの 絵とも ふたと 留め金が 見えるが、1 つの 箱では そろわない。ゲームの 絵と うしろの絵に 合わせ、
#   ふたと 留め金は 外の 面に 1 つだけ 置く（前は 3 つの 絵を 3 つの 面に 写し、ななめから 留め金が 2 つ 見えた）。
#   絵は うしろの絵の ふたの 面（x 937〜1015）と はしの 面（x 1015〜1041）を はばの 向きに 合わせて 写す。
#   底は 角を 落として 丸める。ふたは 上を 回って 外の 面に かぶさる 板で、下の はしは うしろの絵の ふたの 線（x 945 で y 415、x 985〜 で y 425）
BAG_T = math.radians(70); BN = np.array([math.cos(BAG_T), math.sin(BAG_T)]); BT = np.array([-math.sin(BAG_T), math.cos(BAG_T)])   # 外の 面の 向き、はばの 向き（前の はし → うしろの はし）
BAG_C, BAG_W, BAG_H, BAG_K = np.array([77., 90.5]), 53., 20., .21   # 上（y 373）の 中心（X, Y）、はばの 半分、厚みの 半分、下への 外への 傾き
BAG_TOP_C, BAG_BOT_C, BAG_IN_C = (140, 107, 74), (70, 48, 28), (96, 68, 44)
def bag_pt(u, v, y): q = BAG_C + BT * u + BN * (v + BAG_K * (y - 373)); return (float(q[0]), float(q[1]), GROUND - y)
def bag_local(P):   # 点 → (u, v, y)。bag_pt の 逆
    y = GROUND - P[2]; d = np.array(P[:2], float) - BAG_C; return float(d @ BT), float(d @ BN) - BAG_K * (y - 373), y
def bag_ring(y, ins, ch):
    W, H = BAG_W - ins, BAG_H - ins
    return [bag_pt(u, v, y) for u, v in ((-W + ch, -H), (W - ch, -H), (W, -H + ch), (W, H - ch), (W - ch, H), (-W + ch, H), (-W, H - ch), (-W, -H + ch))]
bag = part('bag', 'torso', bag_pt(0, 0, 372), tex='bag')
BAG_Y = [(373, 3, 6), (378, 0, 6), (456, 0, 6), (468, 4, 9), (476, 11, 9)]   # (y, 内へ, 角の 落とし)
loft_c(bag, [bag_ring(*q) for q in BAG_Y], [bag_pt(0, 0, q[0]) for q in BAG_Y])
BAG_X = lambda u: 937 + (u + BAG_W) / (2 * BAG_W) * 78   # 外の 面の はば → うしろの絵の x
def flap_slice(u):
    yb = 425 - 10 * min(1., max(0., (12 - u) / 54))
    return [bag_pt(u, v, y) for v, y in ((-BAG_H + 3, 370.5), (BAG_H + 1, 369.5), (BAG_H + 3, 374), (BAG_H + 3, yb), (BAG_H + .5, yb), (-BAG_H + 3, 374))]
FU = [-BAG_W - 1, -BAG_W / 2, 0, 12, BAG_W / 2, BAG_W + 1]
loft_c(bag, [flap_slice(u) for u in FU], [bag_pt(u, 6, 385) for u in FU])
CL_U0, CL_U1 = -15, 7   # 留め金（金具と 革の 舌）: うしろの絵で x 965〜981、y 411〜440
def clasp_ring(v, ins):
    cu = (CL_U0 + CL_U1) / 2
    return [bag_pt(u - math.copysign(ins, u - cu), v, y + (ins if y < 425 else -ins)) for u, y in ((CL_U0, 410), (CL_U1, 410), (CL_U1, 440), (CL_U0, 440))]
loft_c(bag, [clasp_ring(BAG_H + 2, 0), clasp_ring(BAG_H + 5, 0), clasp_ring(BAG_H + 6, 1.2)], [bag_pt((CL_U0 + CL_U1) / 2, BAG_H + q, 425) for q in (2, 5, 6)], cap0=False)
bag['side_fill'] = BAG_IN_C

# ---- 肩ひも: 胸（右肩 → 左腰）と 背中（マントの 上）の 帯。厚み 3。絵の ひもの 線に そって、胴・マントの 面の 2.5 px 外。
#   帯の 向き（はばの 向き）は 面の 向きから 決める（前は 横に 寝かせて しまい、うしろから ひもが 細い 線に 見えた）
#   正面の絵: 肩かけの 下 (247, 288) → かばんの 上 (333, 378)、はば 16。
#   うしろの絵: ひもの 中心は (1104.5, 280) から (1051, 364) へ まっすぐ（1 行ずつ はかった）、x の はば 20 → 線に 直角に 17。
#   そのまま かばんの 右上の 角（うしろの はしの 上）へ まっすぐ 入る（ゲームの 絵も 同じ）
def surf_y(R, X, front, normal=False):
    """輪（点の 並び）の 辺と、X の 縦線の 交わりの Y（front なら いちばん 前、でなければ いちばん うしろ）。normal なら その 辺の 外向きの 向きも"""
    hit = []
    for a, b in zip(R, np.roll(R, -1, 0)):
        if (a[0] - X) * (b[0] - X) <= 0 and a[0] != b[0]:
            t = b - a; nv = np.array([t[1], -t[0]]); nv /= np.linalg.norm(nv)
            hit.append((a[1] + (b[1] - a[1]) * (X - a[0]) / (b[0] - a[0]), nv))
    if not hit: return None
    Y, nv = (min if front else max)(hit, key=lambda h: h[0])
    if nv[1] * (-1 if front else 1) < 0: nv = -nv
    return (Y, nv) if normal else Y
def ring_at(RS, YS, y):   # 高さ y で、上下の 輪を 点ごとに まぜた 輪
    for (y0, A), (y1, B) in zip(zip(YS, RS), zip(YS[1:], RS[1:])):
        if y0 <= y <= y1: t = (y - y0) / (y1 - y0); return A * (1 - t) + B * t
    return RS[0] if y < YS[0] else RS[-1]
TR = [np.array(r)[:, :2] for r in trings]; TY = [211] + zs[1:]
CR = [r[:, :2] for r in CAPE_RINGS]; CY = [290, 320, 360, 400, 440, 480, 520, 539]
def strap_band(P, path, nrm, w, th=3.):
    path = np.array(path, float); rings, cens = [], []
    for i, q in enumerate(path):
        t = path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]; t /= np.linalg.norm(t)
        n3 = np.array([*nrm[i], 0.]); sd = np.cross(n3, t); sd /= np.linalg.norm(sd); n3 = np.cross(t, sd); n3 /= np.linalg.norm(n3)
        if np.dot(n3[:2], nrm[i]) < 0: n3 = -n3
        rings.append([tuple(q + sd * w / 2 + n3 * th / 2), tuple(q - sd * w / 2 + n3 * th / 2), tuple(q - sd * w / 2 - n3 * th / 2), tuple(q + sd * w / 2 - n3 * th / 2)]); cens.append(tuple(q - n3 * 20))
    loft_c(P, rings, cens)
strap = part('strap', 'torso', (0, 0, GROUND - 330)); strap['side_fill'] = STRAP_COL
path, nrm = [], []
for X, y in [(247 + (y - 288) * 86 / 90 - CXF, y) for y in (286, 296, 306, 316, 326, 336, 346, 356)] + [(54, 364), (63, 370)]:   # 胸。正面の絵の ひもの 線。そのあと 胴の 左の 横へ まわる（横の絵の ひもは 手袋の うしろへ 入る）
    Y, nv = surf_y(ring_at(TR, TY, y), X, True, True); path.append((X, Y - 2.5, GROUND - y)); nrm.append(nv)
for q, nv in (((71.5, 0, GROUND - 373), (1., 0.)), ((80, 24, GROUND - 375), (1., -.25)), ((94, 41, GROUND - 377), (1., -.4)), (bag_pt(-BAG_W + 5, -8, 382), (1., -.4))):
    path.append(q); nrm.append(np.array(nv) / math.hypot(*nv))   # 胴の 横に そって（腕との 間）、マントの 前の はし (90, 37) の 外を まわって、かばんの 前の はしの 上へ
strap_band(strap, path, nrm, 16)
path, nrm = [], []
strap_x = lambda y: CXB - (1104.5 - (y - 280) * 53.5 / 84)   # うしろの絵の ひもの 中心の 線 → X
for y in range(282, 373, 7):   # 背中（マントの 上）
    X = strap_x(y); Y, nv = surf_y(ring_at(CR, CY, y), X, False, True); path.append((X, Y + 2.5, GROUND - y)); nrm.append(nv)
y = 382; v = (strap_x(y) - BAG_C[0] - BT[0] * (BAG_W - 3)) / BN[0] - BAG_K * (y - 373)   # かばんの うしろの はしの 上から 箱の 中へ
path.append(bag_pt(BAG_W - 3, v, y)); nrm.append(nrm[-1])
strap_band(strap, path, nrm, 17)

# ---- 面の向きを外にそろえる（部品の中心から 外へ）----
for P in PARTS.values():
    V = np.array(P['v'], float); c = V.mean(0); cl = P is cape; fixed = P.get('fixed', set()); oref = P.get('oref', {})
    for fi, f in enumerate(P['f']):
        if fi in fixed: continue   # 1 つの loft ごとに もう そろえた面
        a, b, cc = V[f]; n = np.cross(b - a, cc - a); m = (a + b + cc) / 3
        ref = (m - np.array([0, -60, m[2]])) if cl else (m - oref[fi]) if fi in oref else (m - c)
        if np.dot(n, ref) < 0: f[1], f[2] = f[2], f[1]

for P in PARTS.values():
    P['f'] += [[P['f'][i][0], P['f'][i][2], P['f'][i][1]] for i in P.get('twoside', [])]
n_ = len(skirt['f']) - len(skirt['twoside']); skirt.setdefault('solid', {}).update({n_ + k: SKIRT_IN for k in range(len(skirt['twoside']))})   # すその うら
# マントの裏: 表の面を 裏返して 足す（裏は 正面の絵の 暗い所から 色を取る。両面の材質は 使わない）
cape['f'] += [[f[0], f[2], f[1]] for f in list(cape['f'])]

# ---- 見える向きを調べる（向きごとの Z バッファ）----
VIEWS = {   # 名前: (絵, 絵の上の x を 求める式, 人から カメラへの向き（面の法線と くらべる）, 奥行き（大きいほど手前）)
    'front': ('front', lambda X, Y: CXF + X, np.array([0, -1, 0]), lambda X, Y: -Y),
    'back': ('back', lambda X, Y: CXB - X, np.array([0, 1, 0]), lambda X, Y: Y),
    'left': ('side', lambda X, Y: CXS + Y, np.array([1, 0, 0]), lambda X, Y: X),
    'right': ('side', lambda X, Y: CXS + Y, np.array([-1, 0, 0]), lambda X, Y: -X),
}
ALL = [(nm, i) for nm, P in PARTS.items() for i in range(len(P['f']))]
def world(P):   # 部品の点（ここでは まだ 動かしていないので そのまま）
    return np.array(P['v'], float)
ZB, ZD = {}, {}
for vn, (_, fx, _, dep) in VIEWS.items():
    zb = np.full((IH, IW), -1e9); owner = np.full((IH, IW), -1, np.int64)
    for gi, (nm, fi) in enumerate(ALL):
        P = PARTS[nm]; V = world(P)[P['f'][fi]]
        xs = np.array([fx(v[0], v[1]) for v in V]); ys = GROUND - V[:, 2]; ds = np.array([dep(v[0], v[1]) for v in V])
        x0, x1 = int(max(0, xs.min())), int(min(IW - 1, xs.max()) + 1); y0, y1 = int(max(0, ys.min())), int(min(IH - 1, ys.max()) + 1)
        if x1 <= x0 or y1 <= y0: continue
        gx, gy = np.meshgrid(np.arange(x0, x1) + .5, np.arange(y0, y1) + .5)
        (ax, ay), (bx_, by_), (cx_, cy_) = zip(xs, ys)
        den = (by_ - cy_) * (ax - cx_) + (cx_ - bx_) * (ay - cy_)
        if abs(den) < 1e-9: continue
        w0 = ((by_ - cy_) * (gx - cx_) + (cx_ - bx_) * (gy - cy_)) / den; w1 = ((cy_ - ay) * (gx - cx_) + (ax - cx_) * (gy - cy_)) / den; w2 = 1 - w0 - w1
        inside = (w0 >= -.01) & (w1 >= -.01) & (w2 >= -.01); d = w0 * ds[0] + w1 * ds[1] + w2 * ds[2]
        sub = zb[y0:y1, x0:x1]; so = owner[y0:y1, x0:x1]; upd = inside & (d > sub); sub[upd] = d[upd]; so[upd] = gi
    ZB[vn] = owner; ZD[vn] = zb
HAND_SIDE = (640, 328, 760, 488)   # 横の絵で 左手（手袋と 指）が 前に ある所。胴・ベルト・すそ・肩ひもの 横の 面に 手袋の 茶が 写り、正面から すじに 見えた
BAG_RECT = {'front': (328, 372, 408, 478), 'left': (688, 372, 778, 472), 'right': (688, 372, 778, 472), 'back': (932, 362, 1042, 478)}   # かばん以外の部品は、この所の絵を 使わない

# ---- テクスチャ: 3 面図の絵。背景の白は まわりの前景の色で うめる（ふちに 白が にじまないように）----
tex = IMG.astype(np.float32).copy()
pale = Image.fromarray(((255 - IMG.astype(int)).max(-1) <= 40).astype(np.uint8) * 255).copy()   # 白っぽい所（copy しないと 塗りつぶしが 効かない）
ImageDraw.floodfill(pale, (0, 0), 128); bgm = np.array(pale) == 128                        # そのうち 外の白と つながった所だけが 背景（白目は 残る）
for _ in range(2): bgm = bgm | np.roll(bgm, 1, 0) | np.roll(bgm, -1, 0) | np.roll(bgm, 1, 1) | np.roll(bgm, -1, 1)   # ふちの にじみも 背景に
known = ~bgm
for _ in range(400):
    if known.all(): break
    acc = np.zeros_like(tex); cnt = np.zeros(known.shape, np.float32)
    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, -1), (1, -1), (-1, 1)):
        sk = np.roll(np.roll(known, dy, 0), dx, 1); st = np.roll(np.roll(tex, dy, 0), dx, 1)
        acc += st * sk[..., None]; cnt += sk
    grow = (~known) & (cnt > 0); tex[grow] = acc[grow] / cnt[grow][:, None]; known |= grow
SWATCH = []   # ほぼ横向きの面の 1 色（テクスチャの下に 8×8 の色見本として足す）
TL = tex.mean(-1)
HAIRM = (TL < 128) & (tex[..., 0] - tex[..., 2] > 15)   # 髪の色の所（髪は 明るい面でも L 125 まで。はだは 影でも 135 より上）
BW = ((1/3, 1/3), (.6, .2), (.2, .6), (.2, .2), (.45, .45), (.1, .45), (.45, .1))
def hair_frac(xs, ys):
    return np.mean([HAIRM[min(IH - 1, max(0, int(ys[0] * a + ys[1] * b + ys[2] * (1 - a - b)))), min(IW - 1, max(0, int(xs[0] * a + xs[1] * b + xs[2] * (1 - a - b))))] for a, b in BW])
def swatch(view_fx_pts, hair=False):
    """絵の上の 三角形（xs, ys）の中の いくつかの点の 平均の色を 色見本にして、その まん中の位置を返す。hair なら 髪の色の点だけ"""
    xs, ys = view_fx_pts[:2]; nz = view_fx_pts[2] if len(view_fx_pts) > 2 else 0; cols = []
    if abs(nz) > .3:   # 下向きの面（前がみの うら など）は 上の ふちの 物の色、上向きの面（肩の上 など）は 下の ふちの 物の色
        k = int(np.argmin(ys)) if nz < 0 else int(np.argmax(ys)); xs = [xs[i] * .25 + xs[k] * .75 for i in range(3)]; ys = [ys[i] * .25 + ys[k] * .75 for i in range(3)]
    for w0, w1 in BW:
        x = xs[0] * w0 + xs[1] * w1 + xs[2] * (1 - w0 - w1); y = ys[0] * w0 + ys[1] * w1 + ys[2] * (1 - w0 - w1)
        yi, xi = min(IH - 1, max(0, int(y))), min(IW - 1, max(0, int(x)))
        if not hair or HAIRM[yi, xi]: cols.append(tex[yi, xi])
    SWATCH.append(np.mean(cols, 0) if cols else np.array([105., 71, 49])); i = len(SWATCH) - 1; per = IW // 8
    return 4 + 8 * (i % per), IH + 4 + 8 * (i // per)
uv_out = {}; dbg = {}
# 正面の絵の かばんの所: かばんは 外うしろへ 向けたので、正面から 見える 胴・すそ・ベルトの 左の 横は、絵では かばんの うしろ。
#   体の 左右を うつした 所（x' = 2·CXF − x）の 絵で うめる（そのままだと すその 横に かばんの 茶の きれはしが 出た）。
#   かばん自身の 前の 面は、もとの 絵を 別に とっておいて（bfpatch）使う
for yy in range(284, 373):   # 横の絵: 胴の 横の 肩ひも（茶。はだは 明るいので 入れない）を まわりの チュニックから にじませて 消す
    for xx in range(600, 656):
        q = IMG[yy, xx].astype(int)
        if q[0] - q[2] > 25 and q[0] < 170: tex[yy, xx] = -1
sk = tex[..., 0] < 0
for _ in range(40):
    if not sk.any(): break
    known = ~sk; acc = np.zeros_like(tex); cnt = np.zeros(sk.shape, np.float32)
    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        kk_ = np.roll(np.roll(known, dy, 0), dx, 1); acc += np.roll(np.roll(tex, dy, 0), dx, 1) * kk_[..., None]; cnt += kk_
    grow = sk & (cnt > 0); tex[grow] = acc[grow] / cnt[grow][:, None]; sk &= ~grow
BF_X0, BF_Y0, BF_X1, BF_Y1 = 326, 368, 412, 482
bfpatch = tex[BF_Y0:BF_Y1, BF_X0:BF_X1].copy()
bx0_, by0_, bx1_, by1_ = BAG_RECT['front']
for yy in range(by0_, by1_ + 1):
    for xx in range(bx0_, bx1_ + 1): tex[yy, xx] = tex[yy, 2 * CXF - xx]
BAG_FRONT = set()
# マントの うしろ専用の 絵: うしろの絵の マントの所を 写し、かばんの所は まわりの マントの 色から にじませて うめる。
#   前は かばんに かくれた 面を 1 色で うめて ぎざぎざの 影に、左右を うつした 絵で うめて 肩ひもの 切れはしや、まわりより 明るい 四角に 見えた
CP_X0, CP_Y0, CP_X1, CP_Y1 = 920, 280, 1220, 560
cpatch = tex[CP_Y0:CP_Y1, CP_X0:CP_X1].copy(); cknown = np.ones(cpatch.shape[:2], bool)
bx0_, by0_, bx1_, by1_ = BAG_RECT['back']
for yy in range(max(by0_, CP_Y0), min(by1_ + 1, CP_Y1)):
    for xx in range(max(bx0_, CP_X0), min(bx1_ + 1, CP_X1)):
        cknown[yy - CP_Y0, xx - CP_X0] = False
for _ in range(200):
    if cknown.all(): break
    acc = np.zeros_like(cpatch); cnt = np.zeros(cknown.shape, np.float32)
    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        sk = np.roll(np.roll(cknown, dy, 0), dx, 1); st = np.roll(np.roll(cpatch, dy, 0), dx, 1); acc += st * sk[..., None]; cnt += sk
    grow = (~cknown) & (cnt > 0); cpatch[grow] = acc[grow] / cnt[grow][:, None]; cknown |= grow
CAPE_BACK = set()
SWATCH.append(np.array([70., 45, 30])); UNDER_UV = (4 + 8 * ((len(SWATCH) - 1) % (IW // 8)), IH + 4 + 8 * ((len(SWATCH) - 1) // (IW // 8)))   # 髪の うらの色（耳の上の はねの下・えりあしの 影を はかった）
# あごの下・首・えりの内がわは 3 面図で はかった 1 色にする（絵を 写すと、正面の絵の フードの内がわの 黒や、うしろの絵の 髪が 写った）
JAW_UNDER = (124, 82, 62)    # あごの下の影（横の絵 x640〜665, y203〜210）
NECK_F = (124, 87, 67)       # 首の前（正面の絵の 首の まん中。あごの影の中）
NECK_S = (146, 106, 82)      # 首の横・うしろ（横の絵の 首）
HOOD_TOP = (113, 103, 93)    # ずきんの えりの 上（うしろ・横の絵）
HOOD_IN = (53, 49, 44)       # ずきんの 内がわ（正面の絵の 首の 両がわ）
SOLID_UV = {}
def solid_uv(col):
    if col not in SOLID_UV:
        SWATCH.append(np.array(col, float)); i = len(SWATCH) - 1; SOLID_UV[col] = (4 + 8 * (i % (IW // 8)), IH + 4 + 8 * (i // (IW // 8)))
    return SOLID_UV[col]
def head_solid(fi):
    """はだの頭の loft の面が、あごの下・首なら その色か 'side'（横の絵を 写す）。段と 点の番号で 決める（あごの線は 4 番の点）。
    あごの うらは 横の絵を そのまま 写す: 横の絵には あごの線の 明るい面と 影が 描いてあり、面の さかいが あごの線に 合わなくても 線は 絵の通りに出る
    （1 色にすると、さかいが 段の 横一直線に なった）"""
    j = fi - HEAD_LOFT.start; n = 22
    if j < 0 or j >= (len(SKIN_ROWS) - 1) * 2 * n: return None
    i, k = j // (2 * n), (j % (2 * n)) // 2; y0 = SKIN_ROWS[i][0]
    hk = lambda q: q if q <= 11 else 22 - q
    a, b = sorted((hk(k), hk((k + 1) % n)))
    if y0 == 190: return 'side' if a >= 5 and b <= 9 else None   # 耳の下の あごの角の うら
    if y0 in (200, 207): return 'side' if (a >= 4 or (y0 == 207 and a == 3)) and b <= 9 else NECK_S if a >= 9 else None
    if y0 == 215: return JAW_UNDER if b <= 4 else NECK_S   # あご先の下（下を向く。横の絵では 線にしか 見えない）→ 首
    if y0 >= 224: return NECK_F if b <= 3 else NECK_S
    return None
VIEW_W = {'front': 1.35, 'back': 1.1, 'left': 1.0, 'right': .7}   # 正面の絵を いちばん 信じる
HAIR_W = {'front': 1.0, 'back': 1.0, 'left': 1.0, 'right': .85}   # 髪は いちばん 向いている絵を使う（正面を 強くすると、横から見た 前がみに 正面の絵が 引きのばされた）
#   顔は VIEW_W のまま（頭だけ 横の絵を 強くすると、正面の 目と 鼻に 横の絵が まざって 悪くなった）
# 1 回め: 面ごと・向きごとの 点数。2 回め: 四角形（2 つの三角形）ごとに 点数を足して 向きを 1 つに決める（三角形ごとに 決めると はしご状の すじになる）
CAND = {}
for gi, (nm, fi) in enumerate(ALL):
    P = PARTS[nm]; V = world(P)[P['f'][fi]]; n = np.cross(V[1] - V[0], V[2] - V[0]); n /= (np.linalg.norm(n) + 1e-9)
    CAND[(nm, fi)] = {}
    for vn, (_, fx, vd, _) in VIEWS.items():
        if vn in P.get('noview', ()): continue
        cos = float(np.dot(n, vd))       # 面が その向きの カメラを向く度合い（vd は 人から カメラへの向き）
        if cos <= .02: continue
        xs = [fx(v[0], v[1]) for v in V]; ys = [GROUND - v[2] for v in V]; pts = list(zip(xs, ys)) + [(np.mean(xs), np.mean(ys))]
        if nm == 'cape' and vn == 'left' and np.mean(ys) < 485: continue   # 横の絵の マントは かばんより 下だけ 見える（上は 腕と かばんの うしろで、袖の 紺や 白い すきまを 拾った）
        if vn == 'right':   # 右横は 横の絵を うらがえして使う。左右を入れかえた面が 左横の絵で 見えているか（奥行きで くらべる）
            hairf = fi in P.get('hair', ())   # 髪は 左右で 形が ちがう: 左横の絵で 見えている面と 同じ深さ（±6 px）の所だけ 使う
            vis = sum(1 for (x, y), v in zip(pts, list(V) + [V.mean(0)]) if 0 <= int(y) < IH and 0 <= int(x) < IW and -v[0] >= ZD['left'][int(y), int(x)] - 3
                      and (not hairf or -v[0] <= ZD['left'][int(y), int(x)] + 6)) / len(pts)
        else:
            vis = sum(1 for x, y in pts if 0 <= int(y) < IH and 0 <= int(x) < IW and ZB[vn][int(y), int(x)] == gi) / len(pts)
        br = BAG_RECT[vn] if not (vn == 'front' and nm in ('torso', 'skirt', 'belt')) else (0, 0, -1, -1)   # 胴・すそ・ベルトは うめた 絵を 使う
        inbag = sum(1 for x, y in pts if br[0] <= x <= br[2] and br[1] <= y <= br[3]) / len(pts)
        hr = HAND_SIDE; inhand = sum(1 for x, y in pts if hr[0] <= x <= hr[2] and hr[1] <= y <= hr[3]) / len(pts) if vn in ('left', 'right') and 'side_fill' in P and nm != 'bag' else 0
        inbag = max(inbag, inhand)
        if nm != 'bag' and (vn == 'right' or vis < .5): vis = vis * (1 - inbag)
        k_bag = .25 if nm != 'bag' and inbag > .3 else 1
        if nm == 'bag': vis = 1.0
        sc = max(cos * k_bag, 0) ** 1.5 * (.1 + vis) * (HAIR_W if fi in P.get('hair', ()) else VIEW_W)[vn]
        if fi in P.get('hair', ()): sc *= (.05 + .95 * hair_frac(xs, ys)) ** 2   # 髪の面は 絵の 髪の色の所から取る（左右で 髪の形が ちがうので、うらがえした 横の絵では はだに 当たる所がある）
        CAND[(nm, fi)][vn] = (sc, vn, xs, ys, cos, inbag, inhand)
GSUM = {}
for (nm, fi), c in CAND.items():
    g = (nm, PARTS[nm].get('grp', {}).get(fi, -1 - fi))
    for vn, t in c.items(): GSUM.setdefault(g, {}).setdefault(vn, 0); GSUM[g][vn] += t[0]
for gi, (nm, fi) in enumerate(ALL):
    P = PARTS[nm]; V = world(P)[P['f'][fi]]; n = np.cross(V[1] - V[0], V[2] - V[0]); n /= (np.linalg.norm(n) + 1e-9)
    g = (nm, P.get('grp', {}).get(fi, -1 - fi)); c = CAND[(nm, fi)]; best = None
    if c:
        vn = max((v for v in GSUM[g] if v in c), key=lambda v: GSUM[g][v], default=None) or max(c, key=lambda v: c[v][0]); best = c[vn]
    if best is None:   # どの向きからも 裏（ほぼ ない）
        vn = 'front'; xs = [CXF + v[0] for v in V]; ys = [GROUND - v[2] for v in V]; best = (0, vn, xs, ys, 0, 0, 0)
    _, vn, xs, ys, cos, inbag, inhand = best
    if nm == 'belt' and vn != 'front' and fi in BELT_BAND: sol = BELT_COL
    if nm == 'strap' and vn in ('left', 'right'): sol = STRAP_COL   # 横の絵の 肩ひもは 消したので 1 色   # ベルトの 横・うしろ（横の絵は 手袋の うしろ、うしろの絵は マント）
    sol = head_solid(fi) if nm == 'head' else P.get('solid', {}).get(fi)
    if nm == 'torso' and (fi in TORSO_LIP or fi in TORSO_IN):   # えりの ふちの上（灰色）と 内がわ（暗い）。首の 前の ふちの上は 正面の絵で 内がわの 暗い色に 見える
        sol = HOOD_IN if fi in TORSO_IN or np.mean(V[:, 1]) < -20 else HOOD_TOP
    if nm == 'torso' and fi in TORSO_BAND and np.mean(V[:, 1]) < -5 and abs(n[1]) > abs(n[0]):   # えりの 前の 帯: 正面の絵（横の絵を 使うと、正面で ずきんの 灰色が すじに なった）
        vn = 'front'; xs = [CXF + v[0] for v in V]; ys = [GROUND - v[2] for v in V]; cos = float(-n[1])
    if sol == 'side':   # 横の絵を そのまま 写す（右がわは うらがえし）
        vn = 'left' if np.mean(V[:, 0]) >= 0 else 'right'; xs = [CXS + v[1] for v in V]; ys = [GROUND - v[2] for v in V]; cos = 1
    elif sol is not None:
        mx, my = solid_uv(sol); xs = [mx] * 3; ys = [my] * 3; cos = 0
    elif fi in P.get('under', ()):   # 髪の うら: 3 面図の 毛先の 下の 影の色（こげ茶）1 色
        xs = [UNDER_UV[0]] * 3; ys = [UNDER_UV[1]] * 3
    elif nm == 'cape' and vn == 'back' and cos < .3:   # マントの 横向きの はしの面: 専用の 絵の 少し 内がわ（はしは 白い すきまに かかる）の 1 色
        cols = []
        for w0, w1 in BW:
            x = xs[0] * w0 + xs[1] * w1 + xs[2] * (1 - w0 - w1); y = ys[0] * w0 + ys[1] * w1 + ys[2] * (1 - w0 - w1); x += 12 if x < CXB else -12
            cols.append(cpatch[min(CP_Y1 - CP_Y0 - 1, max(0, int(y) - CP_Y0)), min(CP_X1 - CP_X0 - 1, max(0, int(x) - CP_X0))])
        mx, my = solid_uv(tuple(int(round(c_)) for c_ in np.mean(cols, 0))); xs = [mx] * 3; ys = [my] * 3
    elif nm == 'cape' and vn == 'back':   # マントの うしろは 専用の 絵（上の cpatch）
        CAPE_BACK.add((nm, fi))
    elif inhand > .3:   # 横の絵で 手袋が 前に ある所: その 部品の 横の 色 1 色
        mx, my = solid_uv(P['side_fill']); xs = [mx] * 3; ys = [my] * 3; cos = 0
    elif nm != 'bag' and inbag > .3:   # 絵では かばんが 前にある所: かばんの すぐ外（前は 左、横と うしろは 右）の色 1 色にする
        br = BAG_RECT[vn]; my = min(max(float(np.mean(ys)), br[1] + 4), br[3] - 4); mx = br[0] - 6 if vn == 'front' else br[2] + 8; xs = [mx] * 3; ys = [my] * 3
    elif fi in P.get('hair', ()) and hair_frac(xs, ys) < .75:   # 髪の面なのに 絵では はだ（毛先の ふちの 細い三角形など）: 髪の色の点だけの 1 色
        mx, my = swatch((xs, ys, n[2]), True); xs = [mx] * 3; ys = [my] * 3
    elif cos < .3 and nm != 'bag':   # ほぼ横向きの面は、絵を 引きのばさず 1 色にする
        mx, my = swatch((xs, ys, n[2]), fi in P.get('hair', ())); xs = [mx] * 3; ys = [my] * 3   # 絵の上の 細い三角形の中の 平均の色
    dbg[(nm, fi)] = ['front', 'back', 'left', 'right'].index(vn) + (4 if cos < .3 else 0)
    if nm == 'bag':   # かばん: 面の 向きで 外（ふた）・前の はし・うしろの はし・上・底・内 を 決め、箱の 中の 位置（はば u、厚み v、高さ）で 絵へ 写す
        L = [bag_local(v_) for v_ in V]
        a_, b_ = float(np.dot(n[:2], BN)), float(np.dot(n[:2], BT))
        if n[2] > .6: kind = 'top'
        elif n[2] < -.6: kind = 'bot'
        elif a_ > .5: kind = 'out'
        elif a_ < -.5: kind = 'in'
        else: kind = 'endA' if b_ < 0 else 'endB'
        if kind == 'out':     # 外の 面（ふた・留め金）: うしろの絵の ふたの 面（x 937〜1015）を はばの 向きに
            xs = [max(BAG_X(u), 941 + max(0., 395 - y) * .7) for u, v, y in L]; ys = [y for u, v, y in L]   # 左上は 絵の ふたの 角が 丸いので、角の 外（手袋・白地）を 取らない
        elif kind == 'endB':  # うしろの はし: うしろの絵の かばんの 右の 面（x 1015〜1041）
            xs = [1015 + (BAG_H - v) / (2 * BAG_H) * 26 for u, v, y in L]; ys = [min(max(y, 380), 474) for u, v, y in L]
        elif kind == 'endA':  # 前の はし: 正面の絵の ふたの 左半分（x 352〜376。留め金 x 380〜392 は 入れない。入れると 横から 留め金が 2 つ 見える）
            xs = [352 + (v + BAG_H) / (2 * BAG_H) * 24 for u, v, y in L]; ys = [min(max(y, 376), 472) for u, v, y in L]; BAG_FRONT.add((nm, fi))
        elif kind == 'in':    # 内の 面（正面から 胴の 横に 見える）: 正面の絵の かばんの 左の 暗い 面（x 328〜352）
            xs = [max(328., 352 - (u + BAG_W) / BAG_W * 24) for u, v, y in L]; ys = [min(max(y, 376), 472) for u, v, y in L]; BAG_FRONT.add((nm, fi))
        else:
            mx, my = solid_uv({'top': BAG_TOP_C, 'bot': BAG_BOT_C}[kind]); xs = [mx] * 3; ys = [my] * 3
        dbg[(nm, fi)] = {'out': 1, 'endA': 0, 'in': 0, 'endB': 1}.get(kind, 4)
    uv_out[(nm, fi)] = list(zip(xs, ys))

# 色見本を テクスチャの下に足して 書き出す。UV は 0〜1 に
per = IW // 8; TS = IH + 8 * ((len(SWATCH) + per - 1) // per); TH = TS + (CP_Y1 - CP_Y0)
full = np.zeros((TH, IW, 3), np.float32); full[:IH] = tex; full[TS:TH, :CP_X1 - CP_X0] = cpatch
BF_AT = CP_X1 - CP_X0 + 4; full[TS:TS + BF_Y1 - BF_Y0, BF_AT:BF_AT + BF_X1 - BF_X0] = bfpatch   # かばんの 前の もとの 絵（マントの 絵の 右）
for k_ in CAPE_BACK: uv_out[k_] = [(x - CP_X0, y - CP_Y0 + TS) for x, y in uv_out[k_]]
for k_ in BAG_FRONT: uv_out[k_] = [(x - BF_X0 + BF_AT, y - BF_Y0 + TS) for x, y in uv_out[k_]]
for i, c in enumerate(SWATCH): full[IH + 8 * (i // per): IH + 8 * (i // per) + 8, 8 * (i % per): 8 * (i % per) + 8] = c
Image.fromarray(full.clip(0, 255).astype(np.uint8)).save(os.path.join(ROOT, 'hero.png'))
for k_, v_ in uv_out.items(): uv_out[k_] = [(x / IW, 1 - y / TH) for x, y in v_]


# ---- 書き出し: 部品ごとに 関節（pivot）からの 位置。three.js の向き（x＝人の左、y＝上、z＝前）・m ----
def to3(p): return [round(p[0] * HEIGHT_M, 4), round(p[2] * HEIGHT_M, 4), round(-p[1] * HEIGHT_M, 4)]
ROOT_PIVOT = (0, 0, GROUND - 497)   # 腰
out = {'texture': 'hero.png', 'parts': []}; tris = 0
for nm, P in PARTS.items():
    piv = np.array(P['pivot'], float); pos, uv = [], []
    for fi, f in enumerate(P['f']):
        for k, vi in enumerate(f):
            pos += to3(np.array(P['v'][vi]) - piv); uv += [round(c, 5) for c in uv_out[(nm, fi)][k]]
    pp = PARTS[P['parent']]['pivot'] if P['parent'] in PARTS else ROOT_PIVOT
    out['parts'].append({'name': nm, 'parent': P['parent'], 'at': to3(np.array(P['pivot'], float) - np.array(pp, float)), 'pos': pos, 'uv': uv, 'view': [dbg[(nm, fi)] for fi in range(len(P['f']))]})
    tris += len(P['f'])
out['root'] = to3(ROOT_PIVOT); out['tris'] = tris
out['sheet'] = dict(src='ref/hero-sheet.png', W=IW, H=IH, CXF=CXF, CXS=CXS, CXB=CXB, GROUND=GROUND, s=HEIGHT_M)
json.dump(out, open(os.path.join(ROOT, 'hero.json'), 'w'), separators=(',', ':'))
print('三角形', tris, '部品', len(PARTS))

if '--check' in sys.argv:   # 形を 3 面図に重ねた絵（正面・横・うしろ の 面の線）
    im = Image.fromarray(IMG).convert('RGB'); d = ImageDraw.Draw(im)
    for nm, P in PARTS.items():
        V = np.array(P['v'])
        for f in P['f']:
            for vn, col in (('front', (255, 0, 0)), ('left', (0, 0, 255)), ('back', (0, 160, 0))):
                fx = VIEWS[vn][1]; pts = [(fx(V[i][0], V[i][1]), GROUND - V[i][2]) for i in f]; d.polygon(pts, outline=col)
    os.makedirs(os.path.join(ROOT, '..', '..', 'tools', 'out'), exist_ok=True)
    im.save(os.path.join(ROOT, '..', '..', 'tools', 'out', 'hero-check.png'))
