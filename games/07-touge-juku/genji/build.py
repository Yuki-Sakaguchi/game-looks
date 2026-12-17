# 新しい人の 作りスクリプト（ひな形。tools/sheetmodel/new.py が この フォルダに 写した 物）。
#   python3 <この フォルダ>/build.py [--check]   → <out>.json と <out>.png（three.js で 読む 形と テクスチャ）。--check で tools/out/<out>-check.png（形を 3 面図に 重ねた 線）
# はじめは 3 面図の りんかくから あらい人（頭・胴・もも・すね・上うで・前うで・手）を 組むだけ。
# ここから 部品ごとに 作りこむ（手順は .claude/skills/lowpoly-model/SKILL.md。見本は games/07-touge-juku/tools/hero_build.py）。
# 寸法と 関節の 点は sheetmodel.json に 書く（3 面図の 画素。関節は 正面の絵の 人の 右がわ＝絵の 左がわ で 書き、左は 左右を うつす）。
# 向き: X は 人の 左が +、Y は うしろが +、Z は 上（単位は 3 面図の 画素。書き出しで m に なおす）。
import os, sys, math
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
def _lib(d):   # 上へ たどって tools/sheetmodel を 見つける（フォルダの 深さに よらない）
    while d != os.path.dirname(d):
        p = os.path.join(d, 'tools', 'sheetmodel')
        if os.path.exists(os.path.join(p, 'sheetlib.py')): return p
        d = os.path.dirname(d)
    raise SystemExit('tools/sheetmodel/sheetlib.py が 見つからない')
sys.path.insert(0, _lib(HERE))
import sheetlib; sheetlib.load(HERE)
from sheetlib import *

J = CFG['joints']
NECK, HIP = J['neck'], CFG['root_y']               # 頭と 胴の さかいの 行、腰（ももの つけ根）の 行
S, E, W, T = (tuple(J[k]) for k in ('shoulder', 'elbow', 'wrist', 'finger'))   # 肩・ひじ・手首・指先（正面の絵の 人の 右）
ARM_Y = J.get('arm_y', [0, 0, 0, 0])               # 肩・ひじ・手首・指先の 前後（Y。横の絵で はかる。+ が うしろ）
KNEE = J['knee']                                   # ひざの 行
LEG_X = J['leg_x']                                 # 人の 右足の まん中の 列（腰・ひざ・足首）
FL, FR = VIEWX['front']; SL, SR = VIEWX['side']
def mirror(p): return (2 * CXF - p[0], p[1])
def rows(y0, y1, n): return [float(y) for y in np.linspace(y0, y1, n)]


# ---- 頭: はだの頭（はげ頭・顔・あご・首）＋ 鼻・耳（白い 髪の 輪・まゆ・ひげは 次の「髪」の 段）----
# 顔は 輪の はばからは 作らず、3 面図の 陰影の 面の切りかわりを 読んで 点を 置く（.claude/skills/lowpoly-model/reference/face-hair.md）。
#   正面の絵（行ごとの はだ・白い 髪の はば。中心は x 275.5）: 頭の 上 y 59。y 100 で はだ 220〜331（±55.5）。白い 髪の 輪は y 108 から 横に
#     （y 120 で 211〜221・329〜339）。顔の はだの ふち: y 112〜160 で ±53、172 で ±48、180 で ±45、188 で ±40（その下は ひげ）。
#     耳は y 136〜180、外の はし ±74（y 148）。まゆ y 122〜134（x 232〜264・287〜321）、目 y 141〜153、鼻は はしら x 262〜290 から 先の 玉（y 160〜180）、
#     小鼻 x 256〜296（y 176〜180）。口ひげ y 178〜198、下くちびる y 196〜208（x 254〜298）、あごひげの 先 y 243。
#   横の絵（Y = x − 680）: 頭の 前 −69（y 104）・−73（118）・まゆの 骨 −76（126〜134）・目の 前 −66・鼻の はしら −72（y 140）→ 鼻先 −88（y 170〜176）
#     → 鼻の 下 −76（y 180）。上くちびる（口ひげの 中）−72・下くちびる −70（y 198）・−64（y 202）・あご −60（y 210）。
#     頭の うしろ（はだ）60（y 106）・64（118）。髪の 輪の うしろ 67（y 130）→ 59（158）→ 44（178）→ 36（186）。耳 Y −6〜20（y 134〜182）。
#     首の 前 −28（y 226、ひげの うしろ）、うなじ 35（y 198）。うしろの絵で 首の はば ±31（y 202）。
#   頭の うしろの 下（y 151〜186）は 白い 髪の 輪の 中。輪の うしろ（横の絵）と はば（うしろの絵 ±55・y 154 → ±38・y 178）から 輪の 厚みを 引いて 細く した。
head = part('head', 'torso', (0, 6, GROUND - NECK))
FACE_C = 0      # 顔の 中心の ずれ（正面の絵。この 3 面図は 顔も 体も x 276 前後）
FACE_L = 1.0
def skull_row(W, F, B):   # はげ頭の 上の 段（12 点の 半分。てっぺん から 見て まるい）
    return [(0, -F), (.28 * W, -.97 * F), (.52 * W, -.9 * F), (.72 * W, -.77 * F), (.86 * W, -.6 * F), (.95 * W, -.4 * F), (W, -.16 * F),
            (W, .06 * B), (.98 * W, .26 * B), (.9 * W, .5 * B), (.55 * W, .85 * B), (0, B)]
NECK_RING = [(0, -27), (10, -26), (18, -22), (24, -15), (28, -8), (30, 0), (31, 8), (30, 15), (28, 22), (23, 28), (12, 32), (0, 34)]   # 首（横で 前 −28・うしろ 35、うしろの絵で ±31）
# 1 段 12 点（半分）: 0 前の まん中、1〜3 顔の面、4 顔の ふち、5〜6 こめかみ・ほおの横、7〜8 耳の つけ根（前・うしろ）、9 耳の うしろ、10 うしろの横、11 うしろの まん中
SKIN_ROWS = [   # (絵の行 y, 半分の点, 顔の段か)
    # はげ頭の 上: 3 面図の 頭の 面は 20 px ほどの 大きな 面なので、段は 4 つ（こまかく すると 白一色で つるつるの 玉に 見えた）
    (63, skull_row(18, 20, 16), 0), (71, skull_row(35, 43.5, 36), 0), (83, skull_row(48.5, 56, 49), 0), (97, skull_row(55, 67, 58), 0),
    (108, [(0, -70), (16, -68.5), (31, -63), (43, -54), (50, -43), (54.5, -30), (56, -14), (56, 0), (56, 22), (54, 38), (36, 55), (0, 61.5)], 1),   # おでこ（しわの 上）
    (118, [(0, -73), (16, -71.5), (31, -66), (43, -57), (50, -45), (54.5, -31), (56, -15), (56, -2), (56, 22), (55, 40), (37, 58), (0, 64)], 1),
    (128, [(0, -75), (16, -74), (31, -69), (43, -58), (50, -46), (54, -32), (55, -16), (55, -4), (55, 22), (55, 40), (37, 58), (0, 64)], 1),      # まゆの 骨
    (140, [(0, -71), (16, -67), (32, -61.5), (44, -51), (50, -38), (53.5, -24), (54.5, -12), (55, -6), (55, 20), (55, 36), (38, 55), (0, 61)], 1),   # 目の 上・鼻の 根もと（目の 所は まゆの 骨より 7〜8 px 奥）
    (151, [(0, -71), (16, -67.5), (32, -63), (44, -51.5), (50, -37), (53, -23), (54, -12), (54, -6), (53, 20), (52, 34), (36, 52), (0, 58)], 1),       # 目の 下
    (163, [(0, -72), (16, -69.5), (32, -65), (43, -54), (49, -37), (51.5, -23), (52, -11), (52, -6), (50, 18), (47, 30), (33, 46), (0, 52)], 1),    # ほお骨（目の 下で 前へ 張る）
    (175, [(0, -73), (16, -70), (30, -63), (40, -51), (46, -37), (48, -23), (49, -11), (49, -5), (46, 16), (42, 26), (29, 39), (0, 43)], 1),      # 小鼻・耳の 下
    (186, [(0, -73), (15, -70), (28, -63), (37, -51), (41, -38), (43, -24), (44, -12), (44, -4), (42, 12), (38, 22), (26, 30), (0, 33)], 1),      # 上くちびる・ほおの 下
    (197, [(0, -71), (14, -68), (26, -61), (34, -50), (37, -38), (38, -25), (38, -12), (37, -2), (36, 12), (34, 24), (25, 32), (0, 35)], 1),      # 口
    (205, [(0, -65), (12, -63), (22, -57), (29, -47), (32, -36), (32, -24), (32, -12), (32, -2), (32, 10), (32, 22), (24, 31), (0, 34)], 1),      # 下くちびるの 下
    (214, [(0, -59), (9, -57), (17, -52), (22, -44), (25, -34), (27, -23), (29, -12), (30, -2), (30, 10), (30, 20), (22, 30), (0, 33)], 1),       # あご
    (222, [(0, -47), (8, -46), (15, -42), (20, -36), (24, -29), (27, -20), (29, -11), (30, -2), (30, 9), (29, 20), (21, 29), (0, 33)], 0),        # あごの 下
    (232, NECK_RING, 0), (246, NECK_RING, 0), (262, NECK_RING, 0),   # 首（頭と つながった 1 つの面。下は 胴の えりの 中に 入る。前の えりぐりは y 249 なので 262 まで のばす。246 で 止めると 首と 胴の あいだから 胴の 中が 見えた）
]
SKIN = []; rings = []
for row in SKIN_ROWS:
    y, half, face = row[:3]; pts = []
    fc, fl = (FACE_C, FACE_L) if face == 1 else face if face else (0, 1)
    for k, (x, yy) in enumerate(half):            # 前の まん中 → 左 → うしろの まん中
        pts.append((x * (fl if k <= 4 else 1) + (fc if k <= 4 else 0), yy, GROUND - y))
    for k in range(len(half) - 2, 0, -1):         # うしろ → 右 → 前（まん中の 2 点は 1 回だけ）
        x, yy = half[k]; pts.append((-x + (fc if k <= 4 else 0), yy, GROUND - y))
    rings.append(pts); SKIN.append((y, np.array([p[:2] for p in pts], float)))
f0 = len(head['f'])
top = len(head['v']); head['v'].append((0, -2, GROUND - 59))   # てっぺん
o = len(head['v']); loft(head, rings, cap0=False)
n0 = len(rings[0])
orient_vote(head, f0, np.array([0, 0, GROUND - 150.]))
for k in range(n0):   # てっぺんの 扇（loft と 巻きが ちがうので、1 枚ずつ 外へ 向ける。まとめて 多数決に すると 頭の 上に 穴が あいた）
    f = [top, o + k, o + (k + 1) % n0]; A, B, C = (np.array(head['v'][i], float) for i in f)
    if np.dot(np.cross(B - A, C - A), (A + B + C) / 3 - np.array([0, 0, GROUND - 150.])) < 0: f[1], f[2] = f[2], f[1]
    head['f'].append(f); head['fixed'].add(len(head['f']) - 1)
HEAD_LOFT = range(f0, len(head['f']))
SKIN_RS = [r for _, r in SKIN]; SKIN_YS = [y for y, _ in SKIN]
def skin_r(y, d):
    """高さ y で、軸から 向き d（XY）へ 進んだ はだの 半径"""
    R = ring_at(SKIN_RS, SKIN_YS, min(max(y, SKIN_YS[0]), SKIN_YS[-1])); best = 0
    for p, q in zip(R, np.roll(R, -1, 0)):   # 光線と 輪の 辺の 交わり
        e = q - p; den = d[0] * e[1] - d[1] * e[0]
        if abs(den) < 1e-9: continue
        t = (p[0] * e[1] - p[1] * e[0]) / den; u = (p[0] * d[1] - p[1] * d[0]) / den
        if t > 0 and -1e-6 <= u <= 1 + 1e-6: best = max(best, t)
    return best
def face_y(X, y):
    """顔の 前の 面の Y（高さ y・横 X）"""
    return surf_y(ring_at(SKIN_RS, SKIN_YS, y), X, True)

# 鼻: 大きな だんご鼻。眉間から 鼻先へ 稜線、先は 玉（上・左右・先・下）。小鼻は 横へ 張る。
#   正面の絵: はしら x 266〜285（y 140〜150）、玉 x 262〜290（y 160〜180）、小鼻 x 256〜296（y 176〜180）、鼻の 下の 影 y 180〜183。
#   横の絵: はしら −72（y 140）→ −80（y 154）→ 鼻先 −88（y 170〜176）→ 下 −84（y 178）→ 小鼻の うら −76（y 181）
NZ = lambda y: GROUND - y
NOSE = {   # 名前: (X, Y, 絵の行)。Y が None なら 顔の 面の 1 px 内
    'T': (0, None, 138), 'BL': (9, None, 152), 'BR': (-9, None, 152), 'U': (0, -84, 162),
    'SL': (12, -80, 172), 'SR': (-12, -80, 172), 'P': (0, -89, 173), 'AL': (20, None, 179), 'AR': (-20, None, 179),
    'WL': (17, -76, 176), 'WR': (-17, -76, 176), 'N': (0, -78, 182)}
nk = list(NOSE); o = len(head['v'])
for k in nk:
    X, Y, y = NOSE[k]
    if Y is None: Y = face_y(X, y) + 1
    head['v'].append((X, Y, NZ(y)))
ni = {k: o + i for i, k in enumerate(nk)}
f0 = len(head['f'])
for a, b, c in (('T', 'BL', 'U'), ('T', 'U', 'BR'), ('BL', 'SL', 'U'), ('BR', 'U', 'SR'), ('U', 'SL', 'P'), ('U', 'P', 'SR'),
                ('BL', 'WL', 'SL'), ('BR', 'SR', 'WR'), ('BL', 'AL', 'WL'), ('BR', 'WR', 'AR'),
                ('P', 'SL', 'N'), ('P', 'N', 'SR'), ('SL', 'WL', 'N'), ('SR', 'N', 'WR'), ('WL', 'AL', 'N'), ('WR', 'N', 'AR')):
    head['f'].append([ni[a], ni[b], ni[c]])
head.setdefault('oref', {}).update({i: np.array([0, -50, NZ(165)]) for i in range(f0, len(head['f']))})
NOSE_F = set(range(f0, len(head['f'])))
# 耳: 頭の横から 外へ 張り出す 大きな 板（正面の絵で 外の はし ±74・y 136〜180、横の絵で Y −6〜20、耳たぶ y 182）。
#   ふちは 横の絵の C の 形（上が まるく、うしろの ふち Y 18〜20、下に 耳たぶ）に 点を 6 つ。まん中は 少し 頭へ くぼむ
EAR = [(53, -6, 136), (66, -3, 133), (72, 6, 137), (74, 16, 147), (72, 19, 159), (67, 16, 171), (59, 8, 183), (49, -2, 181)]   # 根もと（前の 上）→ ふち → 根もと（下）
EAR_C = (59, 7, 156)
for sg in (1, -1):
    o = len(head['v']); head['v'] += [(sg * x, yy, NZ(y)) for x, yy, y in EAR + [EAR_C]]; f0 = len(head['f']); c = o + len(EAR)
    head['f'] += [[o + k, o + (k + 1) % len(EAR), c] for k in range(len(EAR))]
    head.setdefault('oref', {}).update({i: np.array([0, 6, NZ(158)]) for i in range(f0, len(head['f']))})
    head.setdefault('twoside', []).extend(range(f0, len(head['f'])))

# ---- 白い 髪の 輪: こめかみ → 耳の 上 → 頭の うしろ → 反対の こめかみ。顔とは 別の 殻（耳は 輪から 外へ 出る）----
#   上の ふち（横の絵）: 耳の 上で y 106〜108、前へ 下がって こめかみ y 121（Y −20）、うしろへ 下がって まん中 y 121（うしろの絵。小さな なみ）。
#   下の ふち: もみあげ（耳の 前 Y −16〜−7）は y 181 で あごひげへ。耳の 上は 耳の 上はし y 133。耳の うしろ y 172〜180、うしろの まん中 y 188（なみ）。
#   ふくらみ: 正面の絵で y 120 の はば ±65（頭の 横 ±56 から 9 px）、うしろの絵で y 124〜136 が ±63 と いちばん 広く、下ほど うすい（y 160 で ±53）。
#     横の絵で うしろは 67（y 130）→ 59（158）→ 44（178）。列ごとに 頭の はだから の 厚みを 決め、上の ふちは 厚み 1/3（絵の ふちの 線の 段）。
#   方位 az は 前が 0・人の 左が 90・うしろが 180（右は 360 − az）。
HAIR_COLS = [   # (az, 上の ふちの 行, 下の ふちの 行, 厚み)
    (72, 122, 190, 3.5), (77, 116, 189, 4.5), (82, 112, 186, 5),                       # もみあげ（下は あごひげの 上の 段に もぐる。181 で 止めると、横から ひげとの あいだに はだの すきまが 出た）
    (87, 109, 133, 7), (97, 107, 134, 9), (107, 106, 137, 9),                          # 耳の 上
    (117, 106, 174, 8.5), (128, 107, 179, 7.5), (140, 110, 182, 6.5), (152, 114, 183, 6), (164, 119, 185, 5.5), (172, 117, 184, 5), (180, 121, 188, 5)]   # 耳の うしろ → うしろ
HAIR_LEV = [(0, .35), (.4, 1.0), (.78, .5), (1.0, .3)]   # (上の ふち → 下の ふち の 割合, 厚みの 割合)。さいごに うら（はだの 2 px 内）
def rad_pt(az, y, off):
    d = np.array([math.sin(math.radians(az)), -math.cos(math.radians(az))])
    return (*(d * (skin_r(min(max(y, SKIN_YS[0]), SKIN_YS[-1]), d) + off)), NZ(y))
cols = []
for az, yt, yb, t in HAIR_COLS + [(360 - a, yt, yb, t) for a, yt, yb, t in HAIR_COLS[-2::-1]]:
    col = [rad_pt(az, yt + (yb - yt) * f, t * k) for f, k in HAIR_LEV]
    col.append(rad_pt(az, yb - 4, -2)); cols.append(col)
f_hair = len(head['f']); o = len(head['v'])
loft(head, [list(r) for r in zip(*cols)], closed=False, cap0=False, cap1=False)
nl = len(cols[0]); nc = len(cols)
head['under'] = set(range(f_hair + (nl - 2) * 2 * (nc - 1), f_hair + (nl - 1) * 2 * (nc - 1)))   # 下の ふちの うら
for j in (0, nc - 1):   # もみあげの 前の 切り口: 列の 点の 扇
    c = len(head['v']); head['v'].append(tuple(np.mean([cols[j][i] for i in range(nl)], 0)))
    for i in range(nl): head['f'].append([o + i * nc + j, o + ((i + 1) % nl) * nc + j, c])
orient_vote(head, f_hair, np.array([0, 0, NZ(150)]))
head['hair'] = set(range(f_hair, len(head['f'])))

# ---- まゆ: 白く 太い まゆの かたまり（顔の 面の 上に のる 4 角の 断面の 筒。外の はしは 下がって とがる）----
#   正面の絵（人の右）: 内の はし x 264（X 11）y 124〜133、上の ふち y 121〜122（X 19〜37）、下の ふち y 133、外の はし x 228〜232（X 44〜48）y 128〜137。
#   人の左も ほぼ 同じ（x 287〜321）。横の絵で まゆは Y −71〜−47（y 122〜134）、顔の 前の はしより 少し うしろ。
BROW = [(11, 124.5, 133), (19, 122, 133.5), (28, 121, 133.5), (37, 122, 134), (44, 126.5, 135.5)]   # (X, 上の 行, 下の 行)
BROW_TIP = (48.5, 136.5)
def face_pt(X, y, off):
    """顔の 面の 点（X, 高さ y）から、頭の 中心から の 向きに off だけ 外"""
    d = np.array([X, face_y(X, y)]); d /= np.linalg.norm(d)
    return (*(d * (skin_r(y, d) + off)), NZ(y))
for sg in (1, -1):
    rings_b = []; cens = []
    for X, yt, yb in BROW:
        x = sg * X
        rings_b.append([face_pt(x, yt, -.8), face_pt(x, yt + 2.5, 5.5), face_pt(x, (yt + yb) / 2 + 1, 7.0), face_pt(x, yb - 1.5, 5.0), face_pt(x, yb, -.8)])
        cens.append(np.array(face_pt(x, (yt + yb) / 2, -3)))
    f0 = len(head['f']); o = len(head['v'])
    loft(head, rings_b, cap0=True, cap1=False)
    tip = len(head['v']); head['v'].append(face_pt(sg * BROW_TIP[0], BROW_TIP[1], 3.0)); last = o + (len(BROW) - 1) * 5
    for k in range(5): head['f'].append([last + k, last + (k + 1) % 5, tip])
    for j in range(f0, len(head['f'])): head['oref'][j] = cens[min(len(cens) - 1, (j - f0) // 10)]
    head['hair'].update(range(f0, len(head['f'])))

# ---- 口ひげ: 鼻の 下から 口の はしへ 下がる かたまり（正面の絵 x 245〜305・y 178〜198、先は 口の はし x 244・306 の y 200）。
#   横の絵で 前は Y −81〜−75（y 182）→ −73（y 190）。まん中の 下は 分け目で 少し 上がる（y 191）----
MOUS = [(0, 180, 191, 6.5), (4, 179.5, 193, 6.5), (11, 178.5, 195, 6.5), (19, 178.5, 196.5, 5.5), (26, 180.5, 199, 4.5), (32, 185, 202, 3)]   # (|X|, 上, 下, 厚み)
mc = [(-X, a, b, t) for X, a, b, t in MOUS[:0:-1]] + MOUS[:1] + MOUS[1:]
rings_m = [[face_pt(X, a, -1.0), face_pt(X, a + 3, t), face_pt(X, b - 2, t * .8), face_pt(X, b, 1)] for X, a, b, t in mc]
f0 = len(head['f']); o = len(head['v'])
loft(head, rings_m, cap0=True, cap1=True)
for j in range(f0, len(head['f'])): head['oref'][j] = np.array([0, -55, NZ(188)])
head['hair'].update(range(f0, len(head['f']))); MOUS_F = set(range(f0, len(head['f'])))

# ---- あごひげ: ほお・あごを つつみ、あごの 下へ たれて 先が とがる かたまり。輪（前の U と うちの 1 点）を 上から 下へ ----
#   正面の絵の はば: y 192 で ±54.5、200 で ±54、208 で ±48、216 で ±40.5、224 で ±34.5、231 で ±24、237 で ±15、先 y 243。
#   横の絵: 前 Y −69〜−71（y 206〜222）→ −64（y 238）、うしろの ふち −6（y 194）→ −18（210）→ −32（222）→ −44（230）→ −51（238）。先 (−60, y 243)。
#   下くちびる（正面の絵 x 254〜298・y 196〜208）は ひげの 前の 面に 絵で のる（面は はだの 1.5 px 外）。
#   y 187 までは 前を 小さく して ほおに 沿わせる（正面の絵で ほおの はだが y 190 まで 見える。U の まま 前へ 出すと、ほおの 上に 白い くさびが 出た）。
#   上の 段（y 181）は はだの 1 px 内（もみあげの 下はし）。まゆ・口ひげも 上の ふちを はだの 内に 置く（はだの すぐ 外だと、ふちの 細い たなが 灰色の かけらに 見えた）。ここを 広く すると、白一色で あごの まわりに たなが 出て えりまきに 見えた
BEARD = [(181, 46, -55, -9), (187, 52, -58, -7), (194, 54.5, -73, -6), (200, 54, -72.5, -12), (208, 48, -71, -17), (216, 40.5, -71, -25),
         (224, 34.5, -70, -34), (231, 24, -67, -44), (237, 15, -64.5, -51)]   # (行, 半分の はば, 前, うしろの ふち)
BEARD_TIP = (0, -60, 243)
def beard_ring(y, W, F, Yb):
    hang = y >= 220   # あごの 下へ たれる 段: うしろは 首の 前の 平らな 面
    Yc = (F + Yb) / 2 if hang else Yb - 6
    half = []
    for th in (0, 20, 40, 60, 78, 90):
        t_ = math.radians(th); half.append(np.array([W * sup(math.sin(t_), 2.3), Yc - (Yc - F) * sup(math.cos(t_), 2.3)]))
    half.append(np.array([.88 * W, Yb]))
    if y >= 200:   # 毛の 房: 点 1 つ おきに 外・内へ（段ごとに ずらす）。3 面図の ひげの りんかくの きざみと 房の 面
        for i in range(1, 6): half[i] = half[i] * (1 + (1 if (i + int(y) // 7) % 2 else -1) * 2.2 / max(8, np.linalg.norm(half[i])))
    if y <= SKIN_YS[-1]:
        for i, q in enumerate(half):   # はだの 2.2 px 外より 内に 入らない（1.5 では はだの 三角形の 折れ目で ほおが ひげの 外へ 出た）
            r = np.linalg.norm(q); rs = skin_r(y, q / r) + 2.2
            if r < rs or y == BEARD[0][0]: half[i] = q * (rs - (3.2 if y == BEARD[0][0] else 0)) / r   # 上の 段は はだの 1 px 内（ふたが 見えない。ひげは はだから 生える）
    Yin = Yb + 2 if hang else Yb + 10
    pts = [half[0]] + half[1:] + [np.array([0., Yin])] + [np.array([-q[0], q[1]]) for q in half[:0:-1]]
    return [(q[0], q[1], NZ(y)) for q in pts]
rings_bd = [beard_ring(*b) for b in BEARD]; cens = [(0, (b[2] + b[3]) / 2, NZ(b[0])) for b in BEARD]
f0 = len(head['f']); o = len(head['v'])
loft_c(head, rings_bd, cens, cap0=True, cap1=False)
tip = len(head['v']); head['v'].append((BEARD_TIP[0], BEARD_TIP[1], NZ(BEARD_TIP[2]))); n_ = len(rings_bd[0]); last = o + (len(rings_bd) - 1) * n_
for k in range(n_): head['f'].append([last + k, last + (k + 1) % n_, tip]); head['oref'][len(head['f']) - 1] = np.array(cens[-1])
BEARD_F = set(range(f0, len(head['f']))); head['hair'].update(BEARD_F)   # 髪として 絵を えらぶ（前を 向く 面は GenjiRules で 正面の絵）

NECK_F = (160, 108, 84)      # 首の前（ひげの かげ。正面の絵 x 262〜290・y 232〜244）
NECK_S = (176, 124, 98)      # 首の 横・うしろ（横の絵の 首 x 670〜690・y 206〜214）
def head_solid(fi):
    """はだの頭の loft の面が 首なら その色（段と 点の番号で 決める）"""
    j = fi - HEAD_LOFT.start; n = 22
    if j < 0 or j >= (len(SKIN_ROWS) - 1) * 2 * n: return None
    i, k = j // (2 * n), (j % (2 * n)) // 2; y0 = SKIN_ROWS[i][0]
    hk = lambda q: q if q <= 11 else 22 - q
    a, b = sorted((hk(k), hk((k + 1) % n)))
    if y0 >= 232: return NECK_F if b <= 3 else NECK_S
    return None

# ---- 胴: 首から 腰まで。正面の はばは 肩の 外まで（うでが 体に つく 行で 広がりすぎない ように）----
torso = part('torso', 'root', (0, 0, GROUND - HIP))
SHW = CXF - S[0] + 6
# 胴の 上は 首の 付け根の 輪 T0 から 肩・胸へ（見本は おかみの build.py）。T0 は うしろと 横で ベストの えりの 上の ふち（2 px 内）、
#   前は シャツの えりぐり（正面の絵 y 249、首の 前の 2 px 外）。えりは 首の うしろで 首から 8 px はなれて 立つ（うしろの絵 ±40・y 203、首 ±31）。
#   横の絵の えりの 上の ふち: (Y 42, y 200) → (25, 203) → (10, 207) → (0, 211) → (−10, 217) → (−20, 225) → (−30, 235) → (−35, 245)。
def half_ring(pts, n=10):
    """前の まん中から 人の左を 通って うしろの まん中への 線 (X, Y, 行) を、ring() と 同じ 方位（前から 人の左へ）で n 点の 輪に する（左右 対称）"""
    P = np.array(pts, float); az = np.arctan2(P[:, 0], -P[:, 1]); out = []
    for k in range(n):
        t = 2 * math.pi * (k + .5) / n; tt = t if t <= math.pi else 2 * math.pi - t; sg = 1 if t <= math.pi else -1
        i = min(max(np.searchsorted(az, tt) - 1, 0), len(P) - 2); u = (tt - az[i]) / (az[i + 1] - az[i]); q = P[i] + (P[i + 1] - P[i]) * u
        out.append((sg * q[0], q[1], GROUND - q[2]))
    return out
T0 = half_ring([(0, -29, 249.5), (12, -28, 249), (21, -25, 247), (28, -19, 240), (33, -11, 230), (36, -2, 221), (37, 9, 212), (35, 21, 206),
                (30, 31, 203), (19, 39, 202), (0, 42, 202)], 14)
# 肩: 正面の絵の 外の はば y 220 で ±70、226 で ±85、232 で ±93（そでの 肩）。うしろの絵 y 217 で ±60、223 で ±76、229 で ±91。
#   横の絵の うしろ（ベストの 背）: y 226 で 60、232 で 63、244 で 67、256 で 71。前（胸）: y 244 で −35、250 で −43、256 で −46、262 で −48。
T1 = half_ring([(0, -35, 255), (16, -34, 254), (30, -30, 251), (41, -23, 245), (49, -13, 236), (53, -1, 228), (54, 11, 222), (51, 25, 219),
                (42, 37, 217), (25, 46, 216), (0, 50, 216)], 14)
T2 = half_ring([(0, -45, 266), (24, -44, 265), (46, -39, 260), (64, -30, 251), (78, -18, 240), (86, -4, 231), (88, 10, 228), (82, 27, 226),
                (66, 43, 225), (37, 55, 225), (0, 59, 225)], 14)
# 胸から ベストの すそまで: 正面の絵の はば（y 330〜380 で ±86、すそへ 広がって y 460 で ±104）と、横の絵の 前・うしろ
#   （帯の 所 y 383〜406 で うしろが 9 px しまる: y 370 で Y 75 → 394 で 65）。帯の 上・まん中・下に 輪を 置いて しまりを 形に する。
#   すそは 正面 y 470・うしろ y 467 で ほぼ 平ら。すその 中は 開いた 布で、2.5 px 内へ 折り返して 中へ 9 px（暗い 1 色）
def inset_ring(R, d, row):
    c = np.mean(np.array(R, float), 0); out = []
    for q in R:
        v = np.array(q, float) - c; v[2] = 0; L = np.linalg.norm(v); out.append((q[0] - v[0] / L * d, q[1] - v[1] / L * d, GROUND - row))
    return out
tz = [278, 305, 335, 362, 383, 394, 406, 428, 450, 468]
TR = [T0, T1, T2] + body_rings(tz, lambda y: front_span(y, int(CXF - SHW), int(CXF + SHW)), lambda y: side_span(y, SL, SR), 14, 2.2)
TR[-1] = inset_ring(TR[-1], -4, 468)   # すその 輪は ズボンの 上（正面の絵 y 470 で ±90）より 4 px 外（同じ はばだと ももが すそから 出て、白い ぎざぎざに 見えた）
f0 = len(torso['f']); loft(torso, TR, cap0=False, cap1=False); TORSO_BODY = range(f0, len(torso['f']))
HEM_R = TR[-1]; f1 = len(torso['f'])
loft(torso, [HEM_R, inset_ring(HEM_R, 2.5, 465), inset_ring(HEM_R, 9, 452)], cap0=False, cap1=True)
VEST_HEM_IN = set(range(f1, len(torso['f']))); VEST_IN, VEST_HEM = (58, 46, 36), (92, 70, 52)   # ベストの すその 中（うしろの絵の すその 下の 影 x 1067・y 470 より 暗く）
torso.setdefault('solid', {}).update({j: (VEST_IN if j >= f1 + 2 * len(HEM_R) else VEST_HEM) for j in VEST_HEM_IN})
_V = np.array(torso['v'], float)
for j in VEST_HEM_IN:   # すその 中: 軸の ほう（うら）・おくの ふたは 下を 向ける
    m = _V[torso['f'][j]].mean(0); torso.setdefault('oref', {})[j] = np.array([0, 5, m[2] + 40.]) if j >= f1 + 2 * 2 * len(HEM_R) else np.array([m[0] * 2, 5 + (m[1] - 5) * 2, m[2] + 2])
# 内がわ: T0 から 首の 面へ 6 行 下りる（えりの 中の 暗い 所。うしろは えりが 首から はなれて いる）
def neck_pt(X, Y, z, m=1.0):
    r = np.array([X, Y], float); r /= np.linalg.norm(r); y = GROUND - z; rs = skin_r(min(max(y, SKIN_YS[0]), SKIN_YS[-1]), r)
    return r * (rs - m)
f1 = len(torso['f']); loft(torso, [T0, [(*neck_pt(X, Y, z - 6), z - 6) for X, Y, z in T0]], cap0=False, cap1=False)
torso.setdefault('oref', {}).update({i: np.array([0, 0, GROUND - 420.]) for i in range(f1, len(torso['f']))})
TORSO_LIP = set(range(f1, len(torso['f'])))

# ---- ベストの えり: 首の うしろで 立ち、首の 横から 胸へ 下りて 前の あわせ（えりの 折り返し）に つながる 帯。胴の 面の 2.5 px 外に のせる ----
#   正面の絵: 折り返しの 外の 線 (x 228, y 215) → (232, 250) → (237, 300)（X −48 → −44 → −39）、内の ふち（ベストの 前の はし）X −31（y 245 から 下）。
#   うしろの絵: えりの 帯 y 203〜217、はば ±40。横の絵: 上の ふちの 7 px 下に 2 本目の 線（帯の 下の ふち）。
#   点は (|X|, Y, 行) の 上の ふち / 山 / 下の ふち。方位だけ 使い、胴の 面に 光線を 当てて その 外に 置く。前の はしは y 265（下は 服の 段で つなぐ）
COLLAR = [((0, 43, 202), (0, 47, 208), (0, 51, 216)), ((14, 41, 202), (15, 45, 208), (17, 49, 216)), ((26, 35, 203), (28, 39, 209), (31, 44, 217)),
          ((33, 24, 205), (37, 28, 211), (42, 32, 219)), ((37, 8, 210), (42, 11, 215), (48, 14, 223)), ((37, -4, 216), (43, -3, 221), (50, -1, 228)),
          ((36, -15, 223), (42, -15, 228), (49, -13, 234)), ((34, -25, 231), (40, -25, 236), (47, -23, 241)), ((32, -32, 241), (38, -32, 245), (45, -31, 249)),
          ((31, -37, 251), (37, -37, 254), (44, -36, 257)), ((31, -41, 264), (37, -41, 265), (43, -40, 267))]
def _tri_hits(V, F, o, d):
    """o から d へ の 光線が 面に 当たる 距離の 一覧"""
    A, B, C = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]; e1, e2 = B - A, C - A; pv = np.cross(d, e2); det = (e1 * pv).sum(1)
    ok = np.abs(det) > 1e-9; inv = np.where(ok, 1 / np.where(ok, det, 1), 0); tv = o - A; u = (tv * pv).sum(1) * inv
    qv = np.cross(tv, e1); v = (d * qv).sum(1) * inv; t = (e2 * qv).sum(1) * inv
    m = ok & (u >= -1e-6) & (v >= -1e-6) & (u + v <= 1 + 1e-6) & (t > 0); return t[m]
TV = np.array(torso['v'], float); TF = np.array([torso['f'][i] for i in TORSO_BODY])
def on_torso(X, Y, row, lift):
    """(X, Y) の 方位で、首の 軸から 横に 進んで 胴の 面に 当たった 所の lift px 外（と 1.5 px 内）"""
    o = np.array([0, 5, GROUND - row], float); d = np.array([X, Y - 5, 0], float); d /= np.linalg.norm(d)
    h = _tri_hits(TV, TF, o, d); t = (h.max() if len(h) else np.hypot(X, Y - 5)) + lift; return o + d * t, o + d * (t - lift - 1.5)
CL = []   # 帯の 線: 人の右の 前の はし → うしろ → 人の左の 前の はし。点ごとに (上の ふち, 山, 下の ふち, 上の ふちの 下, 下の ふちの 下)
for sg in (-1, 1):
    seq = COLLAR[::-1] if sg < 0 else COLLAR[1:]
    for trio in seq:
        pts = [on_torso(sg * x if x else 0.0, y, r, lift) for (x, y, r), lift in zip(trio, (2.0, 3.2, 2.0))]
        CL.append([pts[0][0], pts[1][0], pts[2][0], pts[0][1], pts[2][1]])
f2 = len(torso['f']); o = len(torso['v'])
for c in CL: torso['v'] += [tuple(q) for q in c]
nC = len(CL); COLLAR_TOP, COLLAR_IN, COLLAR_OUT = set(), set(), set()
for i in range(nC - 1):
    a, b = o + 5 * i, o + 5 * (i + 1)
    for (p_, q_), S_ in (((0, 1), COLLAR_TOP), ((1, 2), COLLAR_TOP), ((3, 0), COLLAR_IN), ((2, 4), COLLAR_OUT)):
        for f in ([a + p_, a + q_, b + q_], [a + p_, b + q_, b + p_]): torso['f'].append(f); S_.add(len(torso['f']) - 1)
for e in (0, nC - 1):   # 前の はしの 切り口
    a = o + 5 * e
    for f in ([a + 3, a + 0, a + 1], [a + 3, a + 1, a + 2], [a + 3, a + 2, a + 4]): torso['f'].append(f); COLLAR_OUT.add(len(torso['f']) - 1)
TVn = np.array(torso['v'], float)
for fi in range(f2, len(torso['f'])):
    f = torso['f'][fi]; A, B, C = TVn[f]; n = np.cross(B - A, C - A); m = (A + B + C) / 3
    if fi in COLLAR_IN: want = np.array([0, 5, m[2] + 30]) - m   # 内の かべ: 首の ほう・上
    elif fi in COLLAR_OUT: want = m - np.array([0, 5, m[2] + 30])
    else: want = m - np.array([0, 5, m[2]])
    if np.dot(n, want) < 0: f[1], f[2] = f[2], f[1]
torso.setdefault('fixed', set()).update(range(f2, len(torso['f'])))
COLLAR_F = set(range(f2, len(torso['f'])))

# ---- ベストの 前の ふち（えりの 折り返しから すそまで の こい 茶の 帯）: シャツより 3 px 高い 段で、ベストが シャツの 上に 重なる 所を 形に する ----
#   正面の絵で シャツは |X| < 25〜27、こい 帯は その 外 (y 290 で X 26〜43、320 で 24〜43、430 で 27〜51、450 で 31〜55)。帯の 下で 外へ 広がる。
#   帯は 内の ふちで 3 px、外の ふちで 1.2 px 胴より 外（外の ふちは ベストの 面と ほぼ つながる）。帯（ベルト）の 下に かくれる 所は 作らない
def front_hit(Xt, row, lift):
    """正面の 胴の 面で X = Xt の 点を、首の 軸から 横に 進む 光線で さがし、lift px 外の 点を かえす"""
    lo, hi = 0.0, 1.45
    for _ in range(30):
        a = (lo + hi) / 2; q, _q = on_torso(math.sin(a) * 50, 5 - math.cos(a) * 50, row, 0)
        if abs(q[0]) < Xt: lo = a
        else: hi = a
    q, _q = on_torso(math.sin(a) * 50, 5 - math.cos(a) * 50, row, lift); return q
VEST_BAND = [[(264, 31, 43), (290, 26, 43), (320, 25, 43), (350, 25, 44), (383, 26, 46)],
             [(406, 27, 48), (430, 27, 51), (450, 30, 55), (468, 31, 57)]]
BAND_F, BAND_WALL = set(), set()
BAND_D = (64, 50, 40)   # 帯の かべ（正面の絵の 帯の 内の ふちの 線 x 250・y 330）
for sg in (-1, 1):
    for seg in VEST_BAND:
        rs, cs = [], []
        for row, xi, xo in seg:
            a, b, c, d = front_hit(xi, row, -3), front_hit(xi, row, 3.0), front_hit(xo, row, 1.2), front_hit(xo, row, -3)
            pts = [a, b, c, d]
            pts = pts[::-1] if sg > 0 else [(-q[0], q[1], q[2]) for q in pts]   # 人の右は 左右を うつす（巻きを そろえる）
            rs.append([tuple(q) for q in pts]); cs.append((sg * (xi + xo) / 2, 5 - 0, GROUND - row))
        a0 = len(torso['f']); loft_c(torso, rs, cs, cap0=False, cap1=(seg is VEST_BAND[1]), closed=False); BAND_F.update(range(a0, len(torso['f'])))
        for j in range(a0, a0 + 6 * (len(rs) - 1)):
            if (j - a0) % 6 not in (2, 3): BAND_WALL.add(j)   # 1 段 3 つの 四角: 内の かべ・上・外の かべ
# ---- 帯（ベルト）: y 384〜405 の まわりを 巻く 帯。胴より 3.5 px 外、内の かべは 胴の 2 px 中から ----
#   正面の絵で はば ±85、横の絵で Y −71〜65（うしろは しまる）。色は 正面 (90, 70, 50)、影 (60, 46, 34)
BELT_C, BELT_D = (92, 70, 50), (58, 44, 32)
BELT_TOP, BELT_BOT = 384, 405
nB = 18; bo = len(torso['v']); BELT_OUT, BELT_WALL = set(), set()
for k in range(nB):
    t = 2 * math.pi * (k + .5) / nB; X, Y = math.sin(t) * 50, 5 - math.cos(t) * 50
    for row, lift in ((BELT_TOP, -2), (BELT_TOP, 3.5), (BELT_BOT, 3.5), (BELT_BOT, -2)):
        torso['v'].append(tuple(on_torso(X, Y, row, lift)[0]))
for k in range(nB):
    a, b = bo + 4 * k, bo + 4 * ((k + 1) % nB)
    for (p_, q_), S_ in (((0, 1), BELT_WALL), ((1, 2), BELT_OUT), ((2, 3), BELT_WALL)):
        for f in ([a + p_, a + q_, b + q_], [a + p_, b + q_, b + p_]): torso['f'].append(f); S_.add(len(torso['f']) - 1)
TVn = np.array(torso['v'], float); b0 = min(BELT_OUT | BELT_WALL)
for fi in range(b0, len(torso['f'])):
    f = torso['f'][fi]; A, B, C = TVn[f]; n = np.cross(B - A, C - A); m = (A + B + C) / 3; out = m - np.array([0, 5, m[2]])
    want = out if fi in BELT_OUT else np.array([0, 0, 1.]) if m[2] > GROUND - (BELT_TOP + BELT_BOT) / 2 else np.array([0, 0, -1.])
    if np.dot(n, want) < 0: f[1], f[2] = f[2], f[1]
torso['fixed'].update(range(b0, len(torso['f'])))
torso['solid'].update({j: BELT_D for j in BELT_WALL}); torso['solid'].update({j: BAND_D for j in BAND_WALL})

# ---- 足: 正面は 人の 右の かたまり（まん中の 列より 左）、横は 両足が かさなった かたまり。すねの 下は 地面まで（足の 甲は 横の絵の 前へ のびる）----
def leg_rings(sign, zs, n=8):
    rs = []
    for y in zs:
        xc = interp([(HIP, LEG_X[0]), (KNEE, LEG_X[1]), (GROUND, LEG_X[2])], y)
        if sign > 0: xc = 2 * CXF - xc
        lo, hi = (FL, CXF - 1) if sign < 0 else (CXF + 1, FR)
        r = run_at('front', y, xc, lo, hi) or (xc - 20, xc + 20)
        cx, hw = (r[0] + r[1]) / 2 - CXF, max(4, (r[1] - r[0]) / 2)
        f, b = side_span(y, SL, SR)
        rs.append(ring(cx, 0, GROUND - y, hw, hw, CXS - f, b - CXS, n, 2.4))
    return rs
# ---- 足: はだしの 足と わらの ぞうり（底・はなお・かかとの ひも）。人の右足で 測り、左足は 左右を うつす。すねの 部品に 入れる ----
#   3 面図（人の右足。X は 人の左が +、Y は うしろが +）:
#   ・足首（はだ）: ズボンの すその 下 y 645〜680 で 正面 X −73〜−33、横 Y −15〜25。
#   ・足: 正面の絵で 外へ ふくらむ（y 685 で X −83〜−30、695 で −91〜−29、705 で −96〜−29）。横の絵の 甲の 線は (Y −15, y 668) → (−25, 678) →
#     (−35, 685) → (−50, 692) → (−62, 700)、つま先 Y −68（y 703）。かかとの うしろ Y 28〜30（y 690〜708）。
#   ・ぞうりの 底: y 708〜719 の 平らな 板。正面の絵で X −99〜−27、横の絵で Y −70〜38。わらの 編み目は 絵で のる。
#   ・はなお: 正面の絵で 親指と 人さし指の あいだ (X −60, y 700) から 外 (−86, 690)・内 (−31, 690) へ V 字に 上がり、横の絵で 足の 横を 下がって
#     Y −5 ほどで 底へ。かかとの ひもは 底の 横 Y 5 から うしろ上へ 足首の うしろ (Y 30, y 680) へ（横の絵の ななめの 帯）。
SOLE_TOP, SOLE_BOT = 708, 719
STRAW_TOP = (176, 150, 102)   # ぞうりの 上（見えるのは 足の まわりの ふち。正面の絵の 底の 上の ふち x 183・y 709）
STRAW_BOT = (96, 78, 52)      # ぞうりの うら
ANKLE_G = [(634, -53, 20.5, 20.5, 9, 22), (656, -53, 20, 20, 9, 22), (680, -54, 21, 22, 10, 24), (700, -56, 22, 24, 8, 25)]   # (行, X 中心, 外の 半分, 内の 半分, Y 中心, 前後の 半分)。
#   横の絵で 足首は Y −13〜31（すねの 前の 線 x 667・うしろ x 711 が まっすぐ 下りる）、かかとで うしろへ 35
FOOT_G = [   # (Y, 内の X, 外の X, 上の 行)。かかと → つま先。上の 行は 横の絵の 甲の 線（足首の 中では かくれる）
    (34, -40, -68, 690), (20, -33, -76, 683), (0, -30, -82, 675), (-20, -29, -86, 674), (-34, -29, -89, 683),
    (-50, -29, -94, 692), (-63, -33, -95, 700), (-68, -42, -88, 703)]
SOLE_G = [(-50, 39), (-35, 34), (-27, 12), (-27, -30), (-29, -58), (-42, -70), (-70, -70), (-94, -60), (-99, -30), (-96, 0), (-88, 22), (-70, 37)]
STRAPS = [   # はなお・かかとの ひもの 線（X, Y, 行）。足の 面に 光線で のせる
    [(-60, -58, 701), (-76, -43, 691), (-88, -24, 693), (-92, -6, 703), (-93, 1, 709)],   # はなお（外）
    [(-60, -58, 701), (-44, -43, 690), (-32, -24, 693), (-29, -6, 703), (-28, 1, 709)],   # はなお（内）
    [(-92, 3, 708), (-86, 16, 695), (-72, 27, 684), (-54, 32, 680), (-36, 27, 684), (-30, 16, 695), (-29, 3, 708)],   # かかとの ひも
]
STRAP_C, STRAP_D = (170, 134, 90), (112, 84, 54)
FOOT_TOP, FOOT_SIDE = (214, 162, 128), (198, 145, 114)   # 足の はだ（正面の絵の 甲 x 205・y 700、横の絵の 足首の 影 x 690・y 695）   # はなおの 上・横（正面の絵の はなお x 195・y 688、横の絵の ひもの 影 x 695・y 682）
FOOT_SKIN, STRAP_F = {}, {}
def foot(P, sign, nm):
    """はだしの 足と わらの ぞうり。足首と 足は はだの 絵、底と ひもは 1 色（ひもの 形は 3 面図の 線から。絵の ひもは 足の 面に 写さない）"""
    mx = lambda X: -sign * X
    f0 = len(P['f'])
    # 足首（ズボンの すその 中から 足の 中へ）
    RS = [ring(mx(cx), yc, GROUND - r, (ro if sign < 0 else ri), (ri if sign < 0 else ro), hf, hf, 8, 2.4) for r, cx, ro, ri, yc, hf in ANKLE_G]
    loft_c(P, RS, [tuple(np.mean(r, 0)) for r in RS], cap0=False, cap1=False)
    # 足: Y を 一定に した 7 点の 輪（底の 中・外の かべ・上の 3 点・内の かべ・底の 中）を かかとから つま先へ
    rings, cens = [], []; g0 = len(P['f'])
    for Y, xi, xo, top in FOOT_G:
        w = xi - xo; so = top + .55 * (SOLE_TOP - top); si = top + .35 * (SOLE_TOP - top)
        pts = [(xo, SOLE_TOP + 1), (xo, so), (xo + .25 * w, top + 2.5), (xo + .55 * w, top), (xo + .85 * w, top + 1.5), (xi, si), (xi, SOLE_TOP + 1)]
        rings.append([(mx(X), Y, GROUND - r) for X, r in pts]); cens.append((mx(xo + .5 * w), Y, GROUND - (top + SOLE_TOP) / 2))
    loft_c(P, rings, cens, col=True)
    nV = len(P['v']); P['v'][nV - 2] = (mx(-54), 36.5, GROUND - 700); P['v'][nV - 1] = (mx(-64), -70, GROUND - 706)   # かかとの うしろ・つま先の 前の ふたを 外へ 出す（丸く）
    FOOT_SKIN[nm] = set(range(f0, len(P['f'])))
    FV = np.array(P['v'], float); FF = np.array(P['f'][g0:], int)
    # ぞうりの 底
    top_ = [(mx(X), Y, GROUND - SOLE_TOP) for X, Y in SOLE_G]; bot_ = [(mx(X), Y, GROUND - SOLE_BOT) for X, Y in SOLE_G]
    loft_c(P, [top_, bot_], [(mx(-62), -16, GROUND - 700), (mx(-62), -16, GROUND - 727)], col=True)
    k0 = len(P['f']) - 2 * len(SOLE_G)   # ふた（上・下）
    P.setdefault('solid', {}).update({j: STRAW_TOP for j in range(k0, k0 + len(SOLE_G))}); P['solid'].update({j: STRAW_BOT for j in range(k0 + len(SOLE_G), len(P['f']))})
    # はなお・かかとの ひも: 足の 面に のせた 厚み 2.2・はば 4.5 の 帯。底の 面（足に うまる）は 作らない 開いた 輪（上と 両横の 3 面）
    s0 = len(P['f'])
    for path in STRAPS:
        pts, nrms = [], []
        for X, Y, r in path:
            c = np.array([mx(-60), Y, GROUND - 700.]); q0 = np.array([mx(X), Y, GROUND - r], float); d = q0 - c; d /= np.linalg.norm(d)
            h = _tri_hits(FV, FF, c, d); t = h.max() if len(h) else np.linalg.norm(q0 - c); pts.append(c + d * (t + .3)); nrms.append(d)
        rs, cs = [], []
        for i, q in enumerate(pts):
            tg = pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]; tg /= np.linalg.norm(tg); n3 = nrms[i] - tg * np.dot(nrms[i], tg); n3 /= np.linalg.norm(n3)
            sd = np.cross(n3, tg); sd /= np.linalg.norm(sd)
            rs.append([tuple(q + sd * 2.25 - n3 * .8), tuple(q + sd * 2.25 + n3 * 2.2), tuple(q - sd * 2.25 + n3 * 2.2), tuple(q - sd * 2.25 - n3 * .8)]); cs.append(tuple(q - n3 * 10))
        a0 = len(P['f']); loft_c(P, rs, cs, cap0=False, cap1=False, closed=False)
        for j in range(a0, len(P['f'])): P['solid'][j] = STRAP_C if (j - a0) % 6 in (2, 3) else STRAP_D   # 1 段 3 つの 四角: 横・上・横
    STRAP_F[nm] = set(range(s0, len(P['f'])))
for sign, nm in ((-1, 'R'), (1, 'L')):
    hx = sign * abs(LEG_X[0] - CXF); kx = sign * abs(LEG_X[1] - CXF)
    th = part('thigh' + nm, 'root', (hx, 0, GROUND - HIP)); RT = leg_rings(sign, rows(HIP - 4, KNEE, 5))
    loft(th, [inset_ring(RT[0], 4, 446)] + RT)   # 上は ベストの すその 中（y 452 より 上）へ 入れる
    sh = part('shin' + nm, 'thigh' + nm, (kx, 0, GROUND - KNEE)); RS = leg_rings(sign, rows(KNEE, 638, 6)); RS = [inset_ring(RS[0], 3, KNEE - 12)] + RS; loft_c(sh, RS, [tuple(np.mean(r, 0)) for r in RS])   # ズボンの すそ（y 640）まで（服の 段で 作り直す）。
    #   面の 向きは 輪の 中心から（部品の 点の 平均は 足の 分だけ 下・前へ ずれ、ズボンの 面が うらがえって すきまに なった）。
    #   上は ひざの 12 px 上（ももの 中）から 始める（立ちで ひざが 少し まがると、もも と すねの あいだに すきまが 出た）
    foot(sh, sign, 'shin' + nm)
    for P in (th, sh): P['noview'] = {'left'} if sign < 0 else {'right'}   # 足の 内がわは 横の絵には ない（そこには 手前の 足が 描いてある）

# ---- うで: 長そでの そで（上うで・前うで）と、そで口から 出る 手 ----
# 上うでの そで: 正面の絵の 外の ふちは (175, 250) → (122, 330) の まっすぐな 線。内がわは ベストの そでぐりの 下に かくれる（見える はばが せまい）ので、
#   前うでの そでの 軸と 太さを 上へ のばして 置く。横の絵で y 260〜320 は Y −18〜48（まん中 15・半分 33）。上の 輪は ベストの 肩の 中
UPPER_SLV = [(196, 252, 22, 30, 15), (186, 268, 25, 33, 15), (174, 290, 27, 33, 15), (161, 313, 29, 32, 12), (150, 332, 30, 30, 10),
             (145, 341, 29, 29, 8)]   # さいごは 前うでの そでの 中（ひじを まげても すきまが 出ない）
# 前うでの そで（正面の絵で 軸に 直角に はかった はば・中心。横の絵の 前後）: 半分は どこも 30〜32 px と 太く、そで口で 1.5 px ふくらむ 帯（正面の絵で
#   y 372〜410 の 暗い 帯）。そで口は 軸に 直角で (82, 378)〜(138, 410)、横の絵で Y −32〜25。口は 開いて いて、2.5 px の ふちから 中へ 暗い 1 色
FORE_SLV = [   # (x, y, 左右の 半分, 前後の 半分, 前後の 中心 Y)
    (150, 332, 30, 30, 10),      # ひじ（横の絵 y 330 で Y −20〜40）
    (138, 352, 30.5, 29, 4),     # （横 y 350 で −25〜32）
    (126, 371, 32, 29, 0),       # そで口の 帯の 上
    (118, 384, 33.5, 30.5, -2),  # そで口の 帯（ふくらみ）
    (112, 395, 32, 29, -3.5),    # そで口
]
SLEEVE_IN = (68, 62, 44)   # そで口の 中（正面の絵 x 128・y 402）
def inward(P, fs, axis_pt):
    """うら（口の ふち・中）の 面を、軸から 外の 点を もとに して 軸の ほうへ 向ける（axis_pt(m) は 面の 中点 m に いちばん 近い 軸の 点）"""
    o = P.setdefault('oref', {}); V = np.array(P['v'], float)
    for j in fs:
        m = V[P['f'][j]].mean(0); a = np.array(axis_pt(m), float); o[j] = m + (m - a)
def open_sleeve(P, sg, spec, lip=2.5, depth=14, n=10, p=2.4):
    """spec の 輪の 筒（limb_mesh と 同じ 読み）で、さいごの 口を 開ける。口の ふちは lip の 厚みで 中へ 折り返し、depth の 奥で 閉じる（中は 暗い 1 色）"""
    pts = [(-sg * (x - CXF), GROUND - y) for x, y, *_ in spec]; rings, cens = [], []
    def ring_at_(i, hx, hy, yc, back=0.):
        a, b = np.array(pts[max(i - 1, 0)]), np.array(pts[min(i + 1, len(pts) - 1)]); d = (b - a) / np.linalg.norm(b - a)
        sx, sz = d[1], -d[0]; X, Z = np.array(pts[i]) - d * back
        return [(X + sx * hx * sup(math.cos(t), p), yc + hy * sup(math.sin(t), p), Z + sz * hx * sup(math.cos(t), p))
                for t in (2 * math.pi * (k + .5) / n for k in range(n))], np.array([X, yc, Z]), d
    for i, (x, y, hx, hy, yc) in enumerate(spec):
        r, c, d = ring_at_(i, hx, hy, yc); rings.append(r); cens.append(c)
    i = len(spec) - 1; _, _, hx, hy, yc = spec[-1]
    for inset, back in ((lip, 1.), (lip + 1, depth)):
        r, c, d = ring_at_(i, hx - inset, hy - inset, yc, back); rings.append(r); cens.append(c)
    f0 = len(P['f']); loft_c(P, rings, cens, cap0=True, cap1=True); m = len(rings)
    inner = list(range(f0 + (m - 3) * 2 * n, len(P['f'])))
    A0 = np.array(cens[0], float); dd = np.array(cens[m - 3], float) - A0; dd /= np.linalg.norm(dd)
    inward(P, [j for j in inner if j < f0 + (m - 1) * 2 * n], lambda q: A0 + dd * np.dot(q - A0, dd))
    for j in range(f0 + (m - 1) * 2 * n + n, len(P['f'])): P['oref'][j] = np.array(cens[-1], float) - dd * 20   # 奥の ふた: 口の ほうへ 向ける
    P.setdefault('solid', {}).update({j: SLEEVE_IN for j in inner if j >= f0 + (m - 2) * 2 * n})   # ふちの 折り返しは 絵（そで口の 色）、その 奥は 暗い 1 色
    return range(f0, len(P['f']))
# 手: 正面の絵で 手首 x 95〜118（y 395）、手の 甲 82〜118（y 410）、指の かたまり 64〜94（y 448）・64〜87（y 463）、指先 68〜80（y 476）。
#   横の絵で 手は 前後に 50 px（y 430 で Y −50〜6、y 450 で −47〜3）、指先 Y −35〜−10（y 478）。おかみより 手の 中心が 8 px 前。
#   親指は 正面の絵で 体がわに はなれ（x 100〜115、先 (108, 451)）、横の絵で 前（先 Y −52・y 445）
HAND = [
    (107, 392, 11.5, 16, -9),    # 手首（そでの 中）
    (100, 410, 17, 22, -12),     # 手の 甲（横 Y −35〜10）
    (87, 430, 15, 27, -21),      # 指の つけ根（正面 x 72〜100、横 Y −50〜6）
    (79, 448, 13, 25, -22),      # 指（正面 x 64〜94、横 Y −47〜3）
    (76, 463, 11, 24, -22),      # （正面 x 64〜87）
    (74, 475, 5.5, 13, -22),     # 指先（正面 x 68〜80、横 Y −35〜−10）。とがらせず 平らに 閉じる
]
THUMB = [(100, 420, 7, 7, -34), (106, 434, 7, 7, -44), (108, 444, 6, 6, -48), (108, 450, 4, 4, -49)]   # 根もとは 手の 中。先は 太いまま
AR = J.get('arm_r', [26, 22, 18, 14])   # 肩・ひじ・手首・指先の 太さ（半分）の 上限
SLEEVE_F = {}
for nm, sg in (('R', -1), ('L', 1)):
    s, e, w, t = (S, E, W, T) if nm == 'R' else (mirror(S), mirror(E), mirror(W), mirror(T))
    YS, YE, YW, YT = ARM_Y
    ua = part('upper' + nm, 'torso', (s[0] - CXF, YS, GROUND - s[1]))
    limb_mesh(ua, sg, UPPER_SLV, n=10)
    fa = part('fore' + nm, 'upper' + nm, (e[0] - CXF, YE, GROUND - e[1]))
    SLEEVE_F[nm] = set(open_sleeve(fa, sg, FORE_SLV))
    hd = part('hand' + nm, 'fore' + nm, (w[0] - CXF, YW, GROUND - w[1]))
    limb_mesh(hd, sg, HAND); limb_mesh(hd, sg, THUMB, n=6)
    for P in (ua, fa, hd): P['noview'] = {'left'} if sg < 0 else {'right'}   # 体の むこうの うでは 横の絵には 描いてない


# ---- 色の 決まり: はじめは 共通の 決まりだけ。直す所が 出たら Rules を 受けついで prep・pre・special などを 書く（見本の HeroRules）----
CHEEK_C = (222, 164, 130)     # ひげの 下の はだ（正面の絵の 小鼻の 横の ほお x 240・y 176 と 口ひげの 横 x 236・y 186 の あいだ）
HAIR_UNDER = (112, 108, 108)
COLLAR_C = (124, 98, 76)     # ベストの えりの 前（あごひげの 横。正面の絵の えりの 外 x 215・y 222 と 横の絵の えり x 700・y 222）
COLLAR_DARK = (78, 62, 50)   # えりの 内の かべ（首との あいだの 影。うしろの絵の えりの 下の 線 x 1067・y 216 より 少し 暗く）
BEARD_BACK = (140, 136, 134)  # あごひげの うら（横の絵の ひげの うしろの ふちの 影 x 640・y 225）   # 髪の 輪の うら（うしろの絵の 輪の 下の ふちの 影 x 1060・y 186）
class GenjiRules(Rules):
    def prep(self, R):
        # 髪・ひげは 白〜灰（彩度 30 未満・明るさ 105 より 上）。ひな形の 決まり（暗くて 赤い 所）は この 人には 合わない
        t = R.tex; R.HAIRM[...] = (t.max(-1) - t.min(-1) < 30) & (t.mean(-1) > 105)
        self.under_uv = R.add_swatch(HAIR_UNDER)
    def special(self, F, R):
        if F.nm == 'head' and F.fi in BEARD_F and F.vn == 'front' and F.n[1] < -.3 and (R.hair_frac(F.xs, F.ys) >= .5 or abs(float(np.mean(F.V[:, 0]))) < 26):
            return True   # あごひげの 前の 面は 正面の絵の まま（下くちびるの はだも 絵で のる。髪の 決まりで 1 色に しない）
        if F.nm == 'head' and F.fi in F.P.get('under', ()):
            F.xs = [self.under_uv[0]] * 3; F.ys = [self.under_uv[1]] * 3; return True
        return False
    def pre(self, F, R):
        if (F.nm[:5] == 'thigh' or (F.nm[:4] == 'shin' and F.fi < min(FOOT_SKIN[F.nm]))) and F.P.get('solid', {}).get(F.fi) is None:
            # ズボン: 足の 軸の まわりの 方位で 絵を 分ける（前 ±50°・うしろ ±50°・横）。点数で えらぶと、ももの うしろに 横の絵と
            #   うしろの絵の 四角が まじった。横の絵の y 486 より 上は 手が 前に ある ので、前・うしろの絵を はば 85 % で 写す
            sg = 1 if F.nm[-1] == 'L' else -1; m = F.V.mean(0); row = GROUND - m[2]
            cx = -sg * (interp([(HIP, LEG_X[0]), (KNEE, LEG_X[1]), (GROUND, LEG_X[2])], row) - CXF)
            def ka(v, back):
                a = abs(math.degrees(math.atan2(v[0] - cx, -v[1]))); a = 180 - a if back else a
                return 1 if a <= 50 else max(.85, 1 - .15 * (a - 50) / 40)
            az = abs(math.degrees(math.atan2(m[0] - cx, -m[1])))
            if az <= 50 or (az < 90 and row < 486): F.vn, F.xs = 'front', [CXF + cx + ka(v, False) * (v[0] - cx) for v in F.V]
            elif az >= 130 or row < 486: F.vn, F.xs = 'back', [CXB - cx - ka(v, True) * (v[0] - cx) for v in F.V]
            else:
                side = 'left' if m[0] - cx > 0 else 'right'
                if side in F.P.get('noview', ()): F.vn, F.xs = ('front', [CXF + cx + ka(v, False) * (v[0] - cx) for v in F.V]) if m[1] < 0 else ('back', [CXB - cx - ka(v, True) * (v[0] - cx) for v in F.V])
                else: F.vn, F.xs = side, [CXS + v[1] for v in F.V]
            F.ys = [GROUND - v[2] for v in F.V]; F.cos = 1; return
        if F.nm in FOOT_SKIN and F.fi in FOOT_SKIN[F.nm] and F.cos < .3:
            # 足の 甲・足首の 内がわ（どの 絵にも ほぼ 横向きの 面）は、1 色に すると 絵の ひもを まぜて 茶色の まだらに なった。はだの 1 色
            F.sol = FOOT_TOP if F.n[2] > .5 else FOOT_SIDE; return
        if F.nm[:4] == 'fore' and F.fi in SLEEVE_F[F.nm[4:]] and F.vn == 'back' and abs(float(F.n[0])) > .45 and F.P.get('solid', {}).get(F.fi) is None:
            # そでの 外がわ（横を 向く 面）が うしろの絵の そで口の 暗い 帯を 写すと、横から 見て 暗い 四角に なった。横の絵に そろえる
            F.vn = 'left' if float(np.mean(F.V[:, 0])) >= 0 else 'right'; F.xs = [CXS + v[1] for v in F.V]; F.ys = [GROUND - v[2] for v in F.V]
            F.cos = abs(float(F.n[0]))
        if F.nm[:4] == 'fore' and F.fi in SLEEVE_F[F.nm[4:]] and F.vn in ('left', 'right') and float(np.mean(F.V[:, 1])) > 0 and F.P.get('solid', {}).get(F.fi) is None:
            # そで口の うしろ半分を 横の絵で 写すと、横の絵の そで口の 中（x 685〜700・y 385〜400 の 暗い 所）を 拾って 暗い 四角に なった。そで口の 線の 上を 写す
            F.ys = [min(y, 381.) for y in F.ys]
        if F.nm == 'torso' and F.fi in COLLAR_F:
            # ベストの えりは 首の まわりの 方位で 絵を 分ける（うしろ ±55°・横・前）。点数で えらぶと、うしろの えりに 横の絵の
            #   りんかくの 暗い 三角が まじった。前でも y 243 より 上は 正面の絵で あごひげに かくれて いるので 横の絵
            if F.fi in COLLAR_IN: F.sol = COLLAR_DARK; return
            m = F.V.mean(0); az = math.degrees(math.atan2(m[0], -(m[1] - 5))); row = GROUND - m[2]
            if abs(az) < 60 and row < 243:
                F.sol = COLLAR_C; return   # あごひげの 横の えり: 正面の絵は ひげ、横の絵は 首の はだと えりの 線の さかいで、どちらも 色が まじった
            vn = 'back' if abs(az) >= 125 else 'front' if abs(az) < 50 and row >= 243 else 'left' if az > 0 else 'right'
            vd = {'front': (0, -1, 0), 'back': (0, 1, 0), 'left': (1, 0, 0), 'right': (-1, 0, 0)}[vn]
            F.vn = vn; F.cos = max(.3, float(np.dot(F.n, vd))); F.ys = [GROUND - v[2] + (2 if vn != 'front' else 0) for v in F.V]
            F.xs = [CXF + v[0] for v in F.V] if vn == 'front' else [CXB - v[0] for v in F.V] if vn == 'back' else [CXS + v[1] for v in F.V]
            return
        if F.nm == 'torso' and (F.fi in TORSO_BODY or F.fi in BELT_OUT or F.fi in BAND_F) and F.P.get('solid', {}).get(F.fi) is None:
            # 胴（ベスト・シャツ）・帯の 外・ベストの 前の ふちは、胴の まわりの 方位で 絵を 分ける（前 ±55°・うしろ ±55°）。点数で えらぶと、
            #   1 つの 四角の 2 つの 三角形が 横の絵と うしろの絵に 分かれ、陰影の ちがう 四角が せなかの 下に 出た。
            #   横は、横の絵では うで（そで・手）が 胴の 前に ある ので、前半分は 正面の絵、うしろ半分は うしろの絵を はば 8 割で 写す（見本の おかみ）
            #   8 割に する かどうかを 面ごとに 決めると、となりの 面と 写す 所が ずれて、ベストの 横が やぶれた 紙の ように ぎざぎざに なった。
            #   はばの 倍率は 点ごとに 方位から 決める（前・うしろ ±50° で 1、真横で 0.8）ので、となりの 面と つながる
            m = F.V.mean(0)
            def kx(v, back):
                a = abs(math.degrees(math.atan2(v[0], -(v[1] - 5)))); a = 180 - a if back else a
                return 1 if a <= 50 else max(.8, 1 - .2 * (a - 50) / 40)
            if F.fi in BAND_F or m[1] < 5: F.vn, F.xs = 'front', [CXF + (1 if F.fi in BAND_F else kx(v, False)) * v[0] for v in F.V]
            else: F.vn, F.xs = 'back', [CXB - kx(v, True) * v[0] for v in F.V]
            F.ys = [GROUND - v[2] for v in F.V]; F.cos = 1; return
        if F.nm == 'torso' and F.fi in TORSO_LIP:
            F.sol = COLLAR_DARK; return
        if F.nm == 'head' and F.fi in BEARD_F and F.n[1] > .4:
            F.sol = BEARD_BACK; return   # あごひげの うら（首を 向く 面）。どの 絵にも ほぼ 写らない ので 影の 1 色
        if F.nm == 'head' and F.fi in BEARD_F and F.vn == 'back':
            # あごひげの 横を うしろの絵で 写すと、うしろの絵の 首・耳の はだと ひげの ふちが まじった。横の絵に する
            F.vn = 'left' if float(np.mean(F.V[:, 0])) >= 0 else 'right'; F.xs = [CXS + v[1] for v in F.V]; F.ys = [GROUND - v[2] for v in F.V]
            F.cos = max(.3, abs(float(F.n[0])))
        if F.nm == 'head' and F.fi in BEARD_F and F.n[1] < -.3 and -F.n[1] < abs(float(F.n[0])) and abs(float(np.mean(F.V[:, 0]))) >= 26:
            # あごひげの 横に 近い 面（前より 横を 向く）は 横の絵。正面の絵では ひげの ふちの 影を 写し、横から 見て 暗い すじに なった
            F.vn = 'left' if float(np.mean(F.V[:, 0])) >= 0 else 'right'; F.xs = [CXS + v[1] for v in F.V]; F.ys = [GROUND - v[2] for v in F.V]
            F.cos = abs(float(F.n[0])); return
        if F.nm == 'head' and ((F.fi in BEARD_F and F.n[1] < -.3) or F.fi in NOSE_F):
            # あごひげの 前を 向く 面と 鼻は 正面の絵。横の絵を えらぶと、ひげの 前に 横の絵の 下くちびる・ほおの はだが 帯に なった。
            #   鼻の 横の 面は 横の絵の 影で、鼻すじに 明るさの 段が ついた
            F.vn = 'front'; F.xs = [CXF + v[0] for v in F.V]; F.ys = [GROUND - v[2] for v in F.V]; F.cos = max(.3, -float(F.n[1])); return
        if F.nm == 'head' and F.fi in HEAD_LOFT and F.n[1] < -.6 and head_solid(F.fi) is None:
            # 前を 向く はだの 面（ほお・口の まわり）は 正面の絵。四角ごとに 点数を 足すと 横の絵に なる 所が あり、
            #   横の絵の 口ひげの 線が ほおに 暗い 三角で 出た
            F.vn = 'front'; F.xs = [CXF + v[0] for v in F.V]; F.ys = [GROUND - v[2] for v in F.V]; F.cos = -float(F.n[1]); return
        if F.nm == 'head' and F.fi in HEAD_LOFT and GROUND - float(np.mean(F.V[:, 2])) > 172 and head_solid(F.fi) is None and R.hair_frac(F.xs, F.ys) > .3:
            # 口ひげ・あごひげの 下の はだの 面は、3 面図の ひげの 絵を 拾うと、形の ひげの すきまから 白い かけらが 見えた。はだの 1 色
            F.sol = CHEEK_C; return
        if F.nm == 'head':
            sol = head_solid(F.fi)
            if sol is not None: F.sol = sol
            elif F.fi in HEAD_LOFT and GROUND - float(np.mean(F.V[:, 2])) < 135:
                # はげ頭（まゆより 上）は、頭の まわりの 方位で 写す 絵を 分ける（前 ±50°・うしろ ±50°・横）。点数（見え方）や 面の 向きで えらぶと、
                #   こまかい 面ごとに 横の絵と うしろの絵が まじり、となりと ちがう 絵を 写した 四角が 頭の 上・うしろに 出た（絵ごとに 陰影が ちがう）
                m = F.V.mean(0); az = math.degrees(math.atan2(m[0], -(m[1] + 4)))
                vn = 'front' if abs(az) <= 50 else 'back' if abs(az) >= 130 else 'left' if az > 0 else 'right'
                vd = {'front': (0, -1, 0), 'back': (0, 1, 0), 'left': (1, 0, 0), 'right': (-1, 0, 0)}[vn]
                F.vn = vn; F.cos = max(.3, float(np.dot(F.n, vd))); F.ys = [GROUND - v[2] for v in F.V]
                F.xs = [CXF + v[0] for v in F.V] if vn == 'front' else [CXB - v[0] for v in F.V] if vn == 'back' else [CXS + v[1] for v in F.V]
                if np.mean(F.ys) < 72: F.ys = [y + 5 for y in F.ys]   # てっぺんの 面は どの 絵でも りんかくの 上。少し 下（頭の 中）を 写す
            elif F.fi in HEAD_LOFT and F.cos < .35:
                # ほぼ 横向きで 写る 面（1 色に なり、りんかくの 線を 拾う）は、もっと 正面を 向く 絵が あれば そちらを 写す
                c = R.CAND[(F.nm, F.fi)]; vn = max(c, key=lambda v: c[v][4], default=None)
                if vn and c[vn][4] >= .35: _, F.vn, F.xs, F.ys, F.cos, F.inocc, F.inhand = c[vn]

finish(GenjiRules())
