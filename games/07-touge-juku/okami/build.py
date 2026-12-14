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


# ---- 頭: はだの頭（顔）＋ 鼻・耳 ＋ 髪の殻 ＋ まげ（見本は games/07-touge-juku/tools/hero_build.py の 頭）----
# 顔は 輪の はばからは 作らず、3 面図の 陰影の 面の切りかわりを 読んで 点を 置く（reference/face-hair.md）。
#   正面の絵（拡大と 行ごとの はだの はば）: 顔の 中心は x 277（体の 中心 275 より 2 px 右）。目 y 150・鼻先 174・小鼻 178・口 190・あご先 216。
#   まゆは y 128〜135 で 主人公（140）より 高く、おでこは まん中わけの すきまから y 98 まで 見える。
#   顔の ふち（はだの はば）: 人の右 53・人の左 50（目の 高さ）、口の 高さ 48・43、y 198 で 42、206 で 29、210 で 22、214 で 11。
#   横の絵（顔の 前はし、Y = x − 672）: おでこ −65（y 123〜132）・まゆ −64・目 −62・鼻先 −73（y 174）・上くちびる −63・口 −62・
#   下くちびる −60・あご −57（y 204）・−53（y 213）・あご先の下 y 215。首の 前は x 652（Y −20）。耳は x 677〜700（Y 5〜28）、y 137〜177。
head = part('head', 'torso', (0, 2, GROUND - 212))
FACE_C = 2      # 顔の 中心の ずれ（正面の絵）
FACE_L = .94    # 人の左がわの 顔の はばの 倍率（目の 高さで 50/53）
def skull_row(W, F, B):   # 髪の下に かくれる段
    return [(0, -F), (.28 * W, -.98 * F), (.52 * W, -.92 * F), (.72 * W, -.8 * F), (.86 * W, -.62 * F), (.95 * W, -.42 * F), (W, -.18 * F),
            (W, .05 * B), (.98 * W, .25 * B), (.9 * W, .5 * B), (.55 * W, .85 * B), (0, B)]
NECK_RING = [(0, -20), (8, -19), (14, -16), (18, -11), (21, -6), (22, -1), (22, 5), (21, 10), (19, 15), (14, 19), (8, 21), (0, 21)]   # 首（正面で ±22、横で 前は x 652）
# 1 段 12 点（半分）: 0 前の まん中、1〜3 顔の面、4 顔の ふち、5〜6 こめかみ・ほおの横、7〜8 耳の つけ根（前・うしろ）、9 耳の うしろ、10 うしろの横、11 うしろの まん中
SKIN_ROWS = [   # (絵の行 y, 半分の点, 顔の段か)。顔の段は 0〜4 番の点を ずらす: 1 なら (FACE_C, FACE_L)、(ずらし, 人の左の 倍率) も 書ける
    (62, skull_row(24, 22, 28), 0), (74, skull_row(44, 42, 50), 0), (88, skull_row(55, 54, 62), 0),
    (98, [(0, -62), (16, -60), (30, -54), (42, -44), (49, -31), (55, -18), (58, -5), (59, 6), (60, 24), (58, 42), (36, 60), (0, 66)], 1),    # おでこの 上（まん中わけの すきま）
    (108, [(0, -64), (16, -62), (31, -56), (44, -46), (51, -33), (56, -19), (59, -6), (60, 5), (61, 23), (59, 42), (37, 62), (0, 70)], 1),
    (118, [(0, -65), (16, -63), (32, -57), (45, -46), (52, -33), (57, -20), (60, -6), (60, 4), (62, 22), (60, 40), (38, 62), (0, 72)], 1),
    (126, [(0, -65), (16, -63), (32, -57), (45, -46), (53, -32), (57, -20), (60, -6), (60, 2), (62, 22), (61, 38), (38, 62), (0, 72)], 1),
    (133, [(0, -64), (16, -62), (32, -57), (45, -45), (53, -31), (57, -20), (60, -6), (59, 0), (59, 22), (61, 36), (38, 60), (0, 70)], 1),   # まゆ
    (148, [(0, -62), (16, -60), (32, -54), (46, -42), (53, -29), (56, -18), (59, -5), (58, 0), (58, 22), (59, 34), (37, 58), (0, 66)], 1),   # 目
    (163, [(0, -62), (16, -59), (32, -53), (47, -37), (52, -25), (55, -16), (58, -5), (57, 0), (57, 20), (56, 32), (35, 55), (0, 62)], 1),   # 目の下（ほお骨の 横の 折れ目）
    (177, [(0, -62), (16, -59), (32, -52), (46, -36), (50, -22), (53, -14), (56, -4), (54, 2), (55, 16), (53, 28), (32, 50), (0, 56)], 1),   # 小鼻
    (189, [(0, -62), (15, -58), (30, -51), (42, -37), (46, -25), (47, -14), (48, -4), (47, 4), (46, 14), (43, 22), (28, 44), (0, 50)], 1),   # 口。耳の下の あごの角
    # ここから下は あごの線（正面の絵の はだの はばと、主人公と 同じ ななめの 線: y 200 (39,−24)・y 207 (29,−35)・y 214 (14,−41)・あご先 y 216）より
    # うしろを あごの下の面として 首へ すぼめる。横の絵では あごの線は 耳の前に 下がる 房に かくれている
    (200, [(0, -58), (14, -55), (27, -48), (35, -37), (39, -24), (33, -14), (30, -5), (29, 4), (29, 13), (27, 22), (23, 32), (0, 38)], (1.5, 1.0)),   # 下くちびる の 下
    (207, [(0, -56), (10, -54), (19, -49), (25, -43), (29, -35), (27, -25), (26, -14), (26, -4), (26, 7), (24, 17), (19, 25), (0, 29)], (1, 1.0)),
    (214, [(0, -52), (6, -51), (10, -48), (14, -41), (19, -32), (23, -21), (24, -10), (24, -1), (24, 8), (21, 15), (16, 20), (0, 24)], (0, 1.0)),   # あご先の下
    (222, NECK_RING, (0, 1.0)), (236, NECK_RING, (0, 1.0)),   # 首（頭と つながった 1 つの面。下は 胴の えりの 中に 入る）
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
f0 = len(head['f']); loft(head, rings); orient_vote(head, f0, np.array([0, 0, GROUND - 140.])); HEAD_LOFT = range(f0, len(head['f']))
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
def on_face(X, y, off=2):
    """顔の 前の 面の 上の 点の Y（off だけ 前）。髪の 下ふちの 生えぎわに 使う"""
    return surf_y(ring_at(SKIN_RS, SKIN_YS, y), X, True) - off

# ---- 髪の殻（仮。作りこみは 次の「髪」の 段）----
# 外の形（とげを のぞいた ふくらみ）: 正面の絵の はば（体の 中心 275 から）、横の絵の 前・うしろ（まげを のぞく。まげの 下は 見当）
HAIR_ENV = [   # (y, 右, 左, 前, うしろ)
    (52, 12, 12, 12, 16), (56, 24, 24, 22, 32), (62, 37, 38, 36, 50), (70, 48, 49, 50, 62), (80, 57, 57, 64, 72), (92, 65, 65, 70, 78),
    (104, 68, 68, 72, 81), (116, 72, 72, 69, 81), (124, 74, 74, 66, 82), (136, 70, 70, 62, 82), (150, 64, 64, 58, 80), (165, 63, 63, 52, 74),
    (180, 60, 60, 46, 62), (194, 52, 52, 42, 46), (206, 42, 42, 38, 34)]
HP = 2.3
def env_dims(y): return [interp([(r[0], r[i]) for r in HAIR_ENV], y) for i in (1, 2, 3, 4)]
def env_pt(phi, y):
    WR, WL, F, B = env_dims(y); s, c = math.sin(phi), math.cos(phi)
    return np.array([(WL if s >= 0 else WR) * sup(s, HP), -(F if c >= 0 else B) * sup(c, HP)])
def env_phi(X, Y, y):
    WR, WL, F, B = env_dims(y)
    a = math.copysign(abs(X / (WL if X >= 0 else WR)) ** (HP / 2), X); b = math.copysign(abs(Y / (F if Y <= 0 else B)) ** (HP / 2), -Y)
    return math.atan2(a, b)
# 下ふち: 前の まん中から 人の左 → うしろ → 人の右 → 前 へ ひと回り。(X, Y, 絵の行 y)。Y が 'f' なら 顔の 前の 面の すぐ前（生えぎわ）、'b' なら 頭の うしろの 面の すぐ外。
#   生えぎわ（正面の絵）: まん中わけの すきまの 上 (280, 97)。人の左へ y 102 で 299・110 で 305・118 で 309・126 で 312・136 で 317・143 で 325。
#   人の右へ y 102 で 260・110 で 255・118 で 250・126 で 243・134 で 239・138 で 231・142 で 226。耳の前を 通って 耳の 上へ。
#   えりあし（うしろの絵）: まん中 y 200 から 耳の うしろへ V 字に 上がる（y 198 で ±17・190 で ±33・180 で ±47・165 で ±62）。
#   耳の前に 下がる 房（正面の絵で 人の右 x 214〜224・人の左 326〜331、毛先 y 210）は、次の「髪」の 段で 毛束に する。
HAIR_EDGE_L = [(5, 'f', 97), (24, 'f', 102), (30, 'f', 110), (34, 'f', 118), (37, 'f', 126), (42, 'f', 136), (50, 'f', 143),
               (57, -16, 146), (61, -3, 145),                                        # 耳の前
               (67, 6, 137), (70, 20, 136), (66, 30, 148),                           # 耳の 上
               (62, 32, 160), (47, 'b', 180), (33, 'b', 190), (17, 'b', 198)]        # 耳の うしろ → えりあし
HAIR_EDGE_R = [(-15, 'f', 102), (-20, 'f', 110), (-25, 'f', 118), (-32, 'f', 126), (-36, 'f', 134), (-44, 'f', 138), (-50, 'f', 142),
               (-57, -16, 146), (-61, -3, 145),
               (-67, 6, 137), (-70, 20, 136), (-66, 30, 148),
               (-62, 32, 160), (-47, 'b', 180), (-33, 'b', 190), (-17, 'b', 198)]
def edge_y(X, Y, y):
    if Y == 'f': return on_face(X, y, 4)   # 2 px では 毛先の あいだの 辺が 顔の 丸みに もぐり、生えぎわが ぎざぎざに 見えた
    if Y == 'b': return surf_y(ring_at(SKIN_RS, SKIN_YS, y), X, False) + 3
    return Y
HAIR_EDGE = [(x, edge_y(x, Y, y), y) for x, Y, y in HAIR_EDGE_L + [(0, 'b', 200)] + HAIR_EDGE_R[::-1]]
HAIR_RINGS = [(54, 5, 0), (62, 9, .5), (74, 14, 0), (88, 20, .5)]   # (絵の行 y, 点の数, ずらし)。てっぺんの点は y 50
HAIR_T = [(.45, 0), (.85, .5)]   # 88 から 毛先までの 段（割合, 毛先の 出入りに 寄せる 割合）
def under_pt(phi, P, y):
    """毛先 P（XY）の うらの点: 外の形の 法線の 逆へ 進んで、はだに 当たった所の 4 px 奥"""
    tg = env_pt(phi + .02, y) - env_pt(phi - .02, y); n = np.array([tg[1], -tg[0]]); n /= np.linalg.norm(n)
    if np.dot(n, P) < 0: n = -n
    d = -n; yy = min(max(y - 5, SKIN_YS[0]), SKIN_YS[-1])
    if np.linalg.norm(P) <= skin_r(yy, P / np.linalg.norm(P)): return P + d * 4   # すきまの点（はだの 内がわに もう いる）
    R = ring_at(SKIN_RS, SKIN_YS, yy); best = None
    for a, b in zip(R, np.roll(R, -1, 0)):
        e = b - a; den = d[0] * e[1] - d[1] * e[0]
        if abs(den) < 1e-9: continue
        w = a - P; tt = (w[0] * e[1] - w[1] * e[0]) / den; u = (w[0] * d[1] - w[1] * d[0]) / den
        if tt > 0 and -1e-6 <= u <= 1 + 1e-6: best = tt if best is None else min(best, tt)
    return P + d * (4 if best is None else best + 4)
phis = [env_phi(X, Y, y) for X, Y, y in HAIR_EDGE]
uw = np.unwrap(phis); assert np.all(np.diff(uw) > 0), '髪の 下ふちの 方位が ひと回りで 単調に ならんでいない'
f_hair = len(head['f'])
top = len(head['v']); head['v'].append((0, 6, GROUND - 50))   # てっぺん
prev = None
for y, n, off in HAIR_RINGS:
    R = []; fr = len(head['f'])
    for k in range(n):
        phi = -math.pi + 2 * math.pi * (k + off) / n; R.append((len(head['v']), phi)); head['v'].append((*env_pt(phi, y), GROUND - y))
    if prev is None:
        for k in range(n): head['f'].append([top, R[k][0], R[(k + 1) % n][0]])
    else: zip_band(head, prev, R)
    orient_vote(head, fr, np.array([0, 0, GROUND - 130.]))   # 段ごとに 向きを 決める（まとめて 多数決に すると、巻きの ちがう てっぺんの 5 枚が 裏がえり、背景が すけた）
    prev = R
cols = []
for (X, Y, y), phi in zip(HAIR_EDGE, phis):
    P = np.array([X, Y], float); col = []
    for t_, s_ in HAIR_T:
        yy = HAIR_RINGS[-1][0] + (y - HAIR_RINGS[-1][0]) * t_; e = env_pt(phi, yy); col.append((*(e * (1 - s_) + P * s_), GROUND - yy))
    col.append((X, Y, GROUND - y))
    col.append((*under_pt(phi, P, y), GROUND - y + 5))   # うら: はだの 内がわへ 折り返す
    cols.append(col)
o = len(head['v']); f0 = len(head['f']); loft(head, [list(r) for r in zip(*cols)], cap0=False, cap1=False)
nb = len(cols[0]) - 1; nc = len(cols)
zip_band(head, prev, [(o + k, ph) for k, ph in enumerate(phis)])   # 88 の輪と 列の 1 段めを つなぐ
orient_vote(head, f0, np.array([0, 0, GROUND - 130.]))
head['hair'] = set(range(f_hair, len(head['f'])))
head['under'] = set(range(f0 + (nb - 1) * 2 * nc, f0 + nb * 2 * nc))   # 髪の うら: 3 面図では 影の こげ茶
# まげ（仮）: 頭の うしろの 上に のる 玉。横の絵で x 714〜778・y 40〜105、正面・うしろの絵で はば ±30
f0 = len(head['f']); BUN = (1, 76, 71)
brs = [ring(BUN[0], BUN[1], GROUND - (BUN[2] + dz), 29 * k, 29 * k, 30 * k, 31 * k, 8, 2.0, rot=r) for dz, k, r in ((-27, .5, 0), (-15, .87, .5), (0, 1., 0), (15, .87, .5), (27, .5, 0))]
loft_c(head, brs, [(BUN[0], BUN[1], GROUND - BUN[2])] * 5)
head['hair'].update(range(f0, len(head['f'])))
# 鼻: 眉間から 鼻先へ 稜線のある 三角の 出っぱり（正面の絵で 鼻先の 影 x 265〜292・y 172〜180、横の絵で 鼻先 Y −73 y 174）
NZ = lambda y: GROUND - y
nose = [(FACE_C, -61, NZ(145)), (FACE_C - 6, -60.5, NZ(157)), (FACE_C + 6, -60.5, NZ(157)), (FACE_C, -73, NZ(174)), (FACE_C - 11, -60, NZ(178)), (FACE_C + 11, -60, NZ(178)), (FACE_C, -62, NZ(181))]
o = len(head['v']); head['v'] += nose; f0 = len(head['f'])
head['f'] += [[o + a, o + b, o + c] for a, b, c in ((0, 1, 3), (1, 4, 3), (0, 3, 2), (2, 3, 5), (3, 4, 6), (3, 6, 5))]
head.setdefault('oref', {}).update({i: np.array([FACE_C, -40, NZ(165)]) for i in range(f0, len(head['f']))})
# 耳: 頭の横から 少し 外へ 出た 板（横の絵で x 677〜700・y 137〜177。正面の絵で 外の はしは 中心から 72〜75 px）
for sg in (1, -1):
    ear = [(53, -3, NZ(140)), (52, -4, NZ(173)), (68, 10, NZ(137)), (73, 26, NZ(148)), (69, 22, NZ(168)), (60, 12, NZ(177)), (61, 20, NZ(150))]
    o = len(head['v']); head['v'] += [(sg * x, yy, z) for x, yy, z in ear]; f0 = len(head['f'])
    head['f'] += [[o + a, o + b, o + c] for a, b, c in ((0, 2, 1), (2, 3, 1), (3, 4, 1), (4, 5, 1), (2, 6, 3), (3, 6, 4), (4, 6, 5))]
    head.setdefault('oref', {}).update({i: np.array([0, 10, NZ(160)]) for i in range(f0, len(head['f']))})
    head.setdefault('twoside', []).extend(range(f0, len(head['f'])))

JAW_UNDER = (151, 100, 75)   # あごの下の 影（正面の絵の あご先の 下 x 262〜292・y 216〜221）
NECK_F = (151, 100, 75)      # 首の前（あごの 影の 中）
NECK_S = (170, 122, 96)      # 首の 横・うしろ（横の絵の 首 x 655〜690・y 205〜214）
HAIR_UNDER = (62, 42, 32)    # 髪の うら（横の絵の 房の 下の 影）
def head_solid(fi):
    """はだの頭の loft の面が、あごの下・首なら その色か 'side'（横の絵を 写す）。段と 点の番号で 決める（あごの線は 4 番の点）"""
    j = fi - HEAD_LOFT.start; n = 22
    if j < 0 or j >= (len(SKIN_ROWS) - 1) * 2 * n: return None
    i, k = j // (2 * n), (j % (2 * n)) // 2; y0 = SKIN_ROWS[i][0]
    hk = lambda q: q if q <= 11 else 22 - q
    a, b = sorted((hk(k), hk((k + 1) % n)))
    if y0 == 189: return 'side' if a >= 5 and b <= 9 else None   # 耳の下の あごの角の うら
    if y0 in (200, 207): return 'side' if (a >= 4 or (y0 == 207 and a == 3)) and b <= 9 else NECK_S if a >= 9 else None
    if y0 == 214: return JAW_UNDER if b <= 4 else NECK_S   # あご先の下 → 首
    if y0 >= 222: return NECK_F if b <= 3 else NECK_S
    return None

# ---- 胴: 首から 腰まで。正面の はばは 肩の 外まで（うでが 体に つく 行で 広がりすぎない ように）----
torso = part('torso', 'root', (0, 0, GROUND - HIP))
SHW = CXF - S[0] + 6
TORSO_TOP = 218   # 胴の 上は あご先（216）の 下から（首の 行 210 から 組むと、胴の 上の ふたが あごの 前を おおった。えりは「あご・首」の 段で 作る）
tz = rows(TORSO_TOP, HIP, 9)
loft(torso, body_rings(tz, lambda y: front_span(y, int(CXF - SHW), int(CXF + SHW)), lambda y: side_span(y, SL, SR), 10, 2.2))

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
for sign, nm in ((-1, 'R'), (1, 'L')):
    hx = sign * abs(LEG_X[0] - CXF); kx = sign * abs(LEG_X[1] - CXF)
    th = part('thigh' + nm, 'root', (hx, 0, GROUND - HIP)); loft(th, leg_rings(sign, rows(HIP - 4, KNEE, 5)))
    sh = part('shin' + nm, 'thigh' + nm, (kx, 0, GROUND - KNEE)); loft(sh, leg_rings(sign, rows(KNEE, GROUND - 1, 6)))
    for P in (th, sh): P['noview'] = {'left'} if sign < 0 else {'right'}   # 足の 内がわは 横の絵には ない（そこには 手前の 足が 描いてある）

# ---- うで: 肩・ひじ・手首・指先を むすぶ 筒。太さは 正面の絵を 軸に 直角に はかり、上の 数で おさえる ----
AR = J.get('arm_r', [26, 22, 18, 14])   # 肩・ひじ・手首・指先の 太さ（半分）の 上限
for nm, sg in (('R', -1), ('L', 1)):
    s, e, w, t = (S, E, W, T) if nm == 'R' else (mirror(S), mirror(E), mirror(W), mirror(T))
    YS, YE, YW, YT = ARM_Y
    ua = part('upper' + nm, 'torso', (s[0] - CXF, YS, GROUND - s[1]))
    k = [0, .35, .7, 1.05]; arm_tube(ua, seg(s, e, k), [AR[0], AR[0], AR[1], AR[1]], yoffs=segy(YS, YE, k))
    fa = part('fore' + nm, 'upper' + nm, (e[0] - CXF, YE, GROUND - e[1]))
    k = [0, .5, 1.05]; arm_tube(fa, seg(e, w, k), [AR[1], AR[2], AR[2]], yoffs=segy(YE, YW, k))
    hd = part('hand' + nm, 'fore' + nm, (w[0] - CXF, YW, GROUND - w[1]))
    k = [0, .5, 1.0]; arm_tube(hd, seg(w, t, k), [AR[2], AR[3], AR[3] * .7], yoffs=segy(YW, YT, k))
    for P in (ua, fa, hd): P['noview'] = {'left'} if sg < 0 else {'right'}   # 体の むこうの うでは 横の絵には 描いてない


# ---- 色の 決まり: はじめは 共通の 決まりだけ。直す所が 出たら Rules を 受けついで prep・pre・special などを 書く（見本の HeroRules）----
class OkamiRules(Rules):
    def prep(self, R):
        self.under_uv = R.add_swatch(HAIR_UNDER)
    def pre(self, F, R):
        if F.nm == 'head':
            sol = head_solid(F.fi)
            if sol is not None: F.sol = sol
    def special(self, F, R):
        if F.nm == 'head' and F.fi in F.P.get('under', ()):   # 髪の うら: こげ茶 1 色
            F.xs = [self.under_uv[0]] * 3; F.ys = [self.under_uv[1]] * 3; return True
        return False

finish(OkamiRules())
