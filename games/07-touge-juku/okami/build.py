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
# 首の 下（えりの 中）: うしろは 横の絵で うなじが 下ほど うしろへ 広がる（y 200 で Y 33 → y 205 で 37 → えりの 上 y 208 で 40）。
#   うしろの絵で 首の はばは ±26（y 200〜209）。前は 首の まま（−20）
NECK_LO = [(0, -20), (8, -19), (14, -16), (18, -11), (21, -6), (22, -1), (23, 6), (23, 14), (21, 23), (16, 31), (8, 36), (0, 38)]
# 1 段 12 点（半分）: 0 前の まん中、1〜3 顔の面、4 顔の ふち、5〜6 こめかみ・ほおの横、7〜8 耳の つけ根（前・うしろ）、9 耳の うしろ、10 うしろの横、11 うしろの まん中
SKIN_ROWS = [   # (絵の行 y, 半分の点, 顔の段か)。顔の段は 0〜4 番の点を ずらす: 1 なら (FACE_C, FACE_L)、(ずらし, 人の左の 倍率) も 書ける
    (62, skull_row(24, 22, 28), 0), (74, skull_row(44, 42, 50), 0), (88, skull_row(55, 54, 62), 0),
    (98, [(0, -62), (16, -60), (30, -54), (42, -44), (49, -31), (55, -18), (58, -5), (59, 6), (60, 24), (58, 42), (36, 60), (0, 66)], 1),    # おでこの 上（まん中わけの すきま）
    (108, [(0, -64), (16, -62), (31, -56), (44, -46), (51, -33), (56, -19), (59, -6), (60, 5), (61, 23), (59, 42), (37, 62), (0, 70)], 1),
    (118, [(0, -65), (16, -63), (32, -57), (45, -46), (52, -33), (57, -20), (60, -6), (60, 4), (62, 22), (60, 40), (38, 62), (0, 72)], 1),
    (126, [(0, -65), (16, -63), (32, -57), (45, -46), (53, -32), (57, -20), (60, -6), (60, 2), (62, 22), (61, 38), (38, 62), (0, 72)], 1),
    (133, [(0, -64), (16, -62), (32, -57), (45, -45), (53, -31), (57, -20), (60, -6), (59, 0), (59, 22), (61, 36), (38, 60), (0, 70)], 1),   # まゆ
    (148, [(0, -62), (16, -60), (32, -54), (46, -42), (53, -29), (55, -18), (58, -5), (58, 0), (58, 22), (59, 34), (37, 58), (0, 66)], 1),   # 目
    (163, [(0, -62), (16, -59), (32, -53), (47, -37), (52, -25), (53, -16), (55, -5),   # 5・6 番は 耳の前の 房の 下（房が うまらない ように 内へ）
           (57, 0), (57, 20), (56, 32), (35, 55), (0, 62)], 1),   # 目の下（ほお骨の 横の 折れ目）
    (177, [(0, -62), (16, -59), (32, -52), (46, -36), (50, -22), (52, -14), (54, -4), (54, 2), (55, 16), (53, 28), (32, 50), (0, 56)], 1),   # 小鼻
    (189, [(0, -62), (15, -58), (30, -51), (42, -37), (46, -25), (47, -14), (48, -4), (47, 4), (46, 14), (43, 22), (28, 44), (0, 50)], 1),   # 口。耳の下の あごの角
    # ここから下は あごの線（正面の絵の はだの はばと、主人公と 同じ ななめの 線: y 200 (39,−24)・y 207 (29,−35)・y 214 (14,−41)・あご先 y 216）より
    # うしろを あごの下の面として 首へ すぼめる。横の絵では あごの線は 耳の前に 下がる 房に かくれている
    (200, [(0, -58), (14, -55), (27, -48), (35, -37), (39, -24), (33, -14), (30, -5), (29, 4), (29, 13), (27, 22), (23, 32), (0, 38)], (1.5, 1.0)),   # 下くちびる の 下
    (207, [(0, -56), (10, -54), (19, -49), (25, -43), (29, -35), (27, -25), (26, -14), (26, -4), (26, 8), (25, 19), (20, 29), (0, 35)], (1, 1.0)),
    (214, [(0, -52), (6, -51), (10, -48), (14, -41), (19, -32), (23, -21), (24, -10), (24, -1), (25, 10), (24, 22), (18, 31), (0, 37)], (0, 1.0)),   # あご先の下
    (222, NECK_LO, (0, 1.0)), (236, NECK_LO, (0, 1.0)),   # 首（頭と つながった 1 つの面。下は 胴の えりの 中に 入る）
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
# 下ふち: 前の まん中から 人の左 → うしろ → 人の右 → 前 へ ひと回り。(X, Y, 絵の行 y)。
#   Y が 'f' なら 前がみの ひさし: 3 面図の 正面では、前がみの 明るい 面の 下に 暗い 帯（ひさしの うら、高さ 6 px）が あり、その下から はだ。
#     ふちは はだの 境の 6 px 上・顔の 面の 7 px 前に 置き、うらは はだの 境へ 下がって もどる（正面から うらの 暗い 帯が 見える）。
#   Y が 'b' なら 頭の うしろの 面の すぐ外。
#   はだの 境（正面の絵）: まん中わけの すきまの 上 (280, 97)。人の左へ y 102 で 299・110 で 305・118 で 309・126 で 312・136 で 317・143 で 325。
#   人の右へ y 102 で 260・110 で 255・118 で 250・126 で 243・134 で 239・138 で 231・142 で 226。耳の前（房の 根もと）を 通って 耳の 上へ。
#   耳の うしろ（横の絵）: 髪は 耳の うらに 沿って y 185 ほどまで 下がり（x 690〜700 = Y 18〜28）、そこから うしろへ 上がる くさびで えりあし (705, 197) に とがる。
#     点は 方位が ひと回りで ふえる 順に なる よう、耳の 上 (66, 30, 148) から 少しずつ うしろへ 置く。
#     ここが 高いと 首の はだの 面が 横の絵の 髪の 所に 出て、耳の うしろに 髪色の かけらが 見えた。
#   えりあし（うしろの絵）: まん中 y 200 から 耳の うしろへ V 字に 上がる（y 198 で ±17・190 で ±33・180 で ±47・165 で ±62。小さな ぎざぎざ）。
HAIR_EDGE_L = [(5, 'p', 97), (24, 'f', 102), (30, 'f', 110), (34, 'f', 118), (37, 'f', 126), (42, 'f', 136), (50, 'f', 143),
               (57, -16, 146), (61, -3, 145),                                        # 耳の前（房の 根もと）
               (67, 6, 137), (70, 20, 136), (66, 30, 148),                           # 耳の 上
               (63, 29, 160), (60, 27, 171), (56, 24, 181), (50, 23, 188), (40, 'b', 190), (33, 'b', 192), (26, 'b', 195), (19, 'b', 198), (12, 'b', 196), (5, 'b', 200)]   # 耳の うしろ → えりあし
HAIR_EDGE_R = [(-15, 'f', 102), (-20, 'f', 110), (-25, 'f', 118), (-32, 'f', 126), (-36, 'f', 134), (-44, 'f', 138), (-50, 'f', 142),
               (-57, -16, 146), (-61, -3, 145),
               (-67, 6, 137), (-70, 20, 136), (-66, 30, 148),
               (-63, 29, 160), (-60, 27, 171), (-56, 24, 181), (-50, 23, 188), (-40, 'b', 190), (-33, 'b', 192), (-26, 'b', 195), (-19, 'b', 198), (-12, 'b', 196), (-5, 'b', 200)]
def edge_pt(X, Y, y):
    """(ふちの点, うらの点 か None)。うらが None なら under_pt で はだの 内がわへ 折り返す"""
    if Y in ('f', 'p'):
        up = 3 if Y == 'p' else 6                     # まん中わけの 房は 先が 下がる（暗い 帯が 短い）
        return (X, on_face(X, y - up, 7), y - up), (X, on_face(X, y, .5), y)
    if Y == 'b': return (X, surf_y(ring_at(SKIN_RS, SKIN_YS, y), X, False) + 3, y), None
    return (X, Y, y), None
EDGE = [edge_pt(*e) for e in HAIR_EDGE_L + [(0, 'b', 201)] + HAIR_EDGE_R[::-1]]
HAIR_EDGE = [e for e, _ in EDGE]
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
for ((X, Y, y), U), phi in zip(EDGE, phis):
    P = np.array([X, Y], float); col = []
    for t_, s_ in HAIR_T:
        yy = HAIR_RINGS[-1][0] + (y - HAIR_RINGS[-1][0]) * t_; e = env_pt(phi, yy); q = e * (1 - s_) + P * s_
        r = np.linalg.norm(q); rs = skin_r(min(max(yy, SKIN_YS[0]), SKIN_YS[-1]), q / r) + 3
        if r < rs: q = q * rs / r   # 毛先へ 寄せた 途中の点が はだの 内に 入らない ように（耳の うしろで 毛先が 低いと、上の 行では はだが 広く、はだが 髪の 外へ 出た）
        col.append((*q, GROUND - yy))
    col.append((X, Y, GROUND - y))
    col.append((U[0], U[1], GROUND - U[2]) if U else (*under_pt(phi, P, y), GROUND - y + 5))   # うら: ひさしは はだの 境へ、ほかは はだの 内がわへ 折り返す
    cols.append(col)
o = len(head['v']); f0 = len(head['f']); loft(head, [list(r) for r in zip(*cols)], cap0=False, cap1=False)
nb = len(cols[0]) - 1; nc = len(cols)
zip_band(head, prev, [(o + k, ph) for k, ph in enumerate(phis)])   # 88 の輪と 列の 1 段めを つなぐ
orient_vote(head, f0, np.array([0, 0, GROUND - 130.]))
head['hair'] = set(range(f_hair, len(head['f'])))
head['under'] = set(range(f0 + (nb - 1) * 2 * nc, f0 + nb * 2 * nc))   # 髪の うら: 3 面図では 影の こげ茶

# まげ: 頭の うしろの 上に のる 玉（横の絵で x 708〜778・y 40〜108、うしろの絵で x 1035〜1100・上の 先 y 37、正面の絵で 頭の 上に 出る はば ±25）。
#   うしろの絵では 上が とがった 面の 集まり（先 1 つから 6〜8 枚）、下に 頭へ 入る 暗い 帯。球の 輪 5 段（8 点、半歩ずつ ずらす）と 上の 先
BUN = (1, 74, 72); BR = (31, 33, 34, 35)   # 中心 (X, Y, 絵の行)、はば（左右・前・うしろ・上下）
f0 = len(head['f']); brs = []; bcs = []
for dz, rot in ((-28, 0), (-16, .5), (0, 0), (16, .5), (30, 0)):
    k = math.sqrt(max(0., 1 - (dz / BR[3]) ** 2)); brs.append(ring(BUN[0], BUN[1], GROUND - (BUN[2] + dz), BR[0] * k, BR[0] * k, BR[1] * k, BR[2] * k, 8, 2.0, rot=rot))
    bcs.append((BUN[0], BUN[1], GROUND - (BUN[2] + dz)))
loft_c(head, brs, bcs, cap0=False)
apex = len(head['v']); head['v'].append((BUN[0], BUN[1] + 2, GROUND - 37))   # 上の 先
o0 = apex - 8 * 5 - 1   # 1 段めの 輪の はじめ（loft_c は 輪の 点の あとに 下の ふたの 中心を 1 つ 足す）
for k in range(8): head['f'].append([apex, o0 + k, o0 + (k + 1) % 8]); head['oref'][len(head['f']) - 1] = np.array([BUN[0], BUN[1], GROUND - BUN[2]])
head['hair'].update(range(f0, len(head['f'])))

# 耳の前に 下がる 房: こめかみの 髪の 下（y 138）から あごの 横（毛先 y 211）へ。断面は ひし形（前・外・うしろ・内）で、先は 1 点。
#   正面の絵: 人の右 x 214〜224（中心 −56〜−57）、毛先 (223, 211)。人の左 x 326〜342（中心 +58〜+59）、毛先 (327, 210)。
#   横の絵: x 652〜668（Y −20〜−4、中心 −12）、毛先 (665, 216)。うしろの絵でも あごの 横に 毛先が 見える。
#   色は 3 面図の 房の 3 色（明るい・ふつう・影）。絵の 房に 少し ずれると はだを 拾うので 絵は 写さない。ほおに 描かれた 房は prep で はだで うめる。
LOCK_LIT, LOCK_MID, LOCK_DARK = (118, 86, 67), (92, 66, 51), (66, 48, 38)
LOCKS = {   # (絵の行 y, X の 中心, Y の 中心, 前後の 半分, 左右の 半分)。さいごは 毛先
    'R': [(138, -59, -11, 8, 4.5), (156, -59, -12, 8, 4), (176, -58, -11, 7, 3.5), (194, -56, -10, 5.5, 3), (204, -54, -9, 4, 2.2), (212, -52, -7)],
    'L': [(138, 60, -11, 8, 5), (156, 60, -12, 8, 4.5), (176, 59, -11, 7, 4), (194, 56, -10, 5.5, 3), (204, 53, -9, 4, 2.2), (211, 51, -7)],
}
LOCK_F = set()
for nm, spec in LOCKS.items():
    sg = -1 if nm == 'R' else 1; f0 = len(head['f']); o = len(head['v']); cens = []
    for y, xc, yc, hd, hw in spec[:-1]:
        head['v'] += [(xc, yc - hd, GROUND - y), (xc + sg * hw, yc, GROUND - y), (xc, yc + hd, GROUND - y), (xc - sg * hw, yc, GROUND - y)]
        cens.append(np.array([xc, yc, GROUND - y], float))
    ty, tx, tyy = spec[-1]; tip = len(head['v']); head['v'].append((tx, tyy, GROUND - ty))
    m = len(spec) - 1
    for i in range(m - 1):
        for k in range(4):
            a_, b_ = o + i * 4 + k, o + i * 4 + (k + 1) % 4; c_, d_ = o + (i + 1) * 4 + (k + 1) % 4, o + (i + 1) * 4 + k
            for f in ([a_, b_, c_], [a_, c_, d_]): head['f'].append(f); head['oref'][len(head['f']) - 1] = (cens[i] + cens[i + 1]) / 2
    for k in range(4): head['f'].append([o + (m - 1) * 4 + k, o + (m - 1) * 4 + (k + 1) % 4, tip]); head['oref'][len(head['f']) - 1] = cens[-1]
    head['f'].append([o, o + 1, o + 2]); head['f'].append([o, o + 2, o + 3])   # 上の ふた（髪の 殻の 中）
    head['oref'][len(head['f']) - 2] = head['oref'][len(head['f']) - 1] = cens[0] - np.array([0, 0, -10.])
    V = np.array(head['v'], float)
    for fi in range(f0, len(head['f'])):   # 面の 向きを 外に そろえ、向きで 3 色に 分ける（光は 前・人の 右・上 から）
        f = head['f'][fi]; A, B, C = V[f]; n = np.cross(B - A, C - A); mm = (A + B + C) / 3
        if np.dot(n, mm - head['oref'][fi]) < 0: f[1], f[2] = f[2], f[1]; n = -n
        n /= np.linalg.norm(n) + 1e-9; lit = -.6 * n[1] + .35 * abs(n[0]) + .45 * n[2]
        head.setdefault('solid', {})[fi] = LOCK_LIT if lit > .45 else LOCK_MID if lit > .05 else LOCK_DARK
    head.setdefault('fixed', set()).update(range(f0, len(head['f']))); LOCK_F.update(range(f0, len(head['f'])))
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
HAIR_UNDER = (74, 50, 37)    # 髪の うら（正面の絵の 前がみの ひさしの 下の 暗い 帯 x 232〜240・y 118〜126）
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
# 胴の 上は 首の 付け根の 輪 T0 から 肩・胸へ。輪の 高さは 方位で ちがう（うしろが 高く 前が 低い。えりと 同じ 坂）。
#   前は 平らな ふたが あごの 前を おおい、肩の 上の ふたの 面に 白い 三角が 出ていたので、ふたは 作らず、T0 から 首へ 内がわを 下ろす。
def half_ring(pts, n=10):
    """前の まん中から 人の左を 通って うしろの まん中への 線 (X, Y, 行) を、ring() と 同じ 方位（前から 人の左へ）で n 点の 輪に する（左右 対称）"""
    P = np.array(pts, float); az = np.arctan2(P[:, 0], -P[:, 1]); out = []
    for k in range(n):
        t = 2 * math.pi * (k + .5) / n; tt = t if t <= math.pi else 2 * math.pi - t; sg = 1 if t <= math.pi else -1
        i = min(max(np.searchsorted(az, tt) - 1, 0), len(P) - 2); u = (tt - az[i]) / (az[i + 1] - az[i]); q = P[i] + (P[i + 1] - P[i]) * u
        out.append((sg * q[0], q[1], GROUND - q[2]))
    return out
def slope_ring(row_b, row_f, hw, f, b, n=10, p=2.2):
    """うしろが row_b、前が row_f の 坂の 輪（はば ±hw、前 −f、うしろ b）"""
    out = []
    for k in range(n):
        t = 2 * math.pi * (k + .5) / n; s_, c_ = math.sin(t), math.cos(t)
        out.append((hw * sup(s_, p), -(f if c_ >= 0 else b) * sup(c_, p), GROUND - (row_b + (row_f - row_b) * (1 + c_) / 2)))
    return out
# T0: えりの 内の ふち（下の 表の R_IN）の 2 px 内・1 行 下。前は 首の 前を 横切る（V の 中の 胸は 胴の 面に 正面の絵の はだが 写る）
T0 = half_ring([(0, -21.5, 227), (12, -19.5, 226.5), (19.5, -14.5, 225.5), (22.5, -7, 223), (23.5, 1, 220), (25, 11, 218.5),
                (27.5, 22, 216.5), (22, 31.5, 213.5), (12, 37, 209), (0, 39, 209)])
# 肩の 坂（正面の絵の 外の はば: y 214 で ±36、220 で 42、226 で 50、232 で 66、238 で 83、244 で 90）。
#   横の絵の 前（胸）: y 238 で −27、250 で −37、256 で −41、262 で −45。うしろ: 226 で 49、238 で 53、250 で 58（えりの 下は 3 px 内）
T1 = slope_ring(228, 238, 58, 27, 46)
T2 = slope_ring(242, 252, 88, 38.5, 54)
# 胸から 腰: (行, 左右の 半分, 前, うしろ)。正面の絵の 胴（わきの 下 y 315 から そでと はなれる）・横の絵の 前（胸）と うしろ・うしろの絵の はば。
#   y 305 で 正面 ±72（わきの 下）、横 Y −73（胸の いちばん 前）〜 60。帯（y 348〜382）は ±68・Y −65〜52、白い ひも（y 383〜397）は ±73.5・Y −68〜57 で
#   帯より 5 px 外へ 出る。帯の 上の ふちは 正面・横の絵で 暗い 線（3 面図の 影）なので、ふちの 1 行 上を 2 px へこませて みぞに する
TORSO_TAB = [(266, 80, 48, 61), (285, 76, 63, 63), (305, 73, 73, 60), (325, 71, 69, 57), (344, 69.5, 66, 56),
             (347, 67.5, 64, 53.5), (348.5, 69.5, 66, 55), (381.5, 68.5, 65.5, 53.5),            # 帯
             (383, 73.5, 68, 57), (396.5, 73.5, 68, 57.5),                                          # 白い ひも（エプロンの ひも）
             (398, 70, 65, 55), (422, 72, 62, 56),                                                  # ひもの 下（着物の すその 中）
             (461, 68, 52, 54), (HIP, 60, 42, 48)]                                                  # 腰（スカートの 中。見えない）
TR = [T0, T1, T2] + [ring(0, 0, GROUND - r, hw, hw, f, b, 10, 2.2) for r, hw, f, b in TORSO_TAB]
f0 = len(torso['f']); loft(torso, TR, cap0=False); TORSO_BODY = range(f0, len(torso['f']))
TORSO_HIDDEN = set(range(f0 + (len(TR) - 4) * 20, len(torso['f'])))   # 422 から 下と 腰の ふた（すそと スカートの 中）
# 内がわ: T0 から 首の 面へ 6 行 下りる（えりの 中の 暗い 所。うしろは えりが 首から 少し はなれて いる）
def neck_pt(X, Y, z, m=1.0):
    r = np.array([X, Y], float); r /= np.linalg.norm(r); y = GROUND - z; rs = skin_r(min(max(y, SKIN_YS[0]), SKIN_YS[-1]), r)
    return r * (rs - m)
f1 = len(torso['f']); loft(torso, [T0, [(*neck_pt(X, Y, z - 6), z - 6) for X, Y, z in T0]], cap0=False, cap1=False)
torso.setdefault('oref', {}).update({i: np.array([0, 0, GROUND - 420.]) for i in range(f1, len(torso['f']))})
TORSO_LIP = set(range(f1, len(torso['f'])))

def inward(P, fs, axis_pt):
    """布の うら（口の ふち・中）の 面を、軸から 外の 点を もとに して 軸の ほうへ 向ける（axis_pt(m) は 面の 中点 m に いちばん 近い 軸の 点）"""
    o = P.setdefault('oref', {}); V = np.array(P['v'], float)
    for j in fs:
        m = V[P['f'][j]].mean(0); a = np.array(axis_pt(m), float); o[j] = m + (m - a)
# ---- 着物の すそ（ひもの 下から 外へ 広がる 短い すそ）: 胴の 外の 口の 開いた 布。うらは 暗い 1 色 ----
#   正面の絵: y 405 で ±81.5、425 で ±89.5、445 で ±90.5（すその 下はし y 447）。うしろの絵も 同じ で、まん中が y 452 まで 下がる。
#   横の絵: うしろが y 405 で Y 65、425 で 73、445 で 80 へ 出る（前は エプロンの 下）
PEP_IN = (80, 46, 50)        # すその うら（うしろの絵の すその 下の 影 x 1000・y 447）
PEP_TAB = [(397, 72.5, 66.5, 56.5), (405, 81.5, 67.5, 65), (425, 89.5, 69.5, 73), (446, 90.5, 71, 80)]
def hem_row(r, k, n=10):   # すその 下はしは うしろの まん中が 5 px 下がる
    c = math.cos(2 * math.pi * (k + .5) / n); return r + 5 * max(0., -c) ** 6
PR = [ring(0, 0, GROUND - r, hw, hw, f, b, 10, 2.2) for r, hw, f, b in PEP_TAB]
r, hw, f, b = PEP_TAB[-1]
PR[-1] = [(x, y, GROUND - hem_row(r, k)) for k, (x, y, z) in enumerate(PR[-1])]
PR.append([(x, y, GROUND - hem_row(r + .5, k)) for k, (x, y, z) in enumerate(ring(0, 0, 0, hw - 2.5, hw - 2.5, f - 2.5, b - 2.5, 10, 2.2))])   # すその あつみ
PR.append(ring(0, 0, GROUND - (r - 10), hw - 3.5, hw - 3.5, f - 3.5, b - 3.5, 10, 2.2))                                                       # すその うら
f2 = len(torso['f']); loft_c(torso, PR, [tuple(np.mean(q, 0)) for q in PR], cap0=False, cap1=False)
PEP_UNDER = range(f2 + (len(PR) - 3) * 20, len(torso['f'])); PEP_OUT = set(range(f2, PEP_UNDER[0]))
inward(torso, PEP_UNDER, lambda m: (0, 0, m[2]))
torso.setdefault('solid', {}).update({j: PEP_IN for j in PEP_UNDER})

# ---- 長い スカート: 着物の すその 下から くるぶしの 上まで 広がる 布（足とは 別の 部品。歩く・走ると すそが ゆれる）----
#   正面の絵の はば（半分）: y 460 で ±94.5、500 で ±103.5、540 で ±109.5、580 で ±115.5、620 で ±122.5、630 で ±124。
#   横の絵: うしろは y 480 で Y 79、520 で 83、560 で 89、600 で 97、640 で 105（前に 張り出す）。前は エプロンの 下で、
#     エプロンより 下（y 590〜640）で Y −80〜−83。上は 着物の すその 中（y 412）から 出る。
#   すその 線: 前の まん中が 低く（正面の絵で y 653、横の絵の 前で 647）、横が 高く（正面の絵の はしで 638、横の絵の まん中で 638）、
#     うしろの まん中が 少し 低い（うしろの絵で 645〜650）。うらは 暗い 1 色（面を 裏返して 足す）
SKIRT_IN = (66, 44, 52)       # スカートの うら（正面の絵の すその 下の かげ x 250・y 650 より 暗く）
SKIRT_LIP = (95, 65, 73)      # すその ふち（正面の絵の すその 暗い 帯 x 350・y 620）
SKIRT_TAB = [(412, 70, 62, 54), (446, 86, 67, 74), (470, 96.5, 71.5, 78.5), (500, 103.5, 74.5, 80), (530, 108, 76.5, 84),
             (560, 112.5, 78.5, 89), (590, 117, 80.5, 94.5), (620, 122.5, 82, 100), ('hem', 125, 83, 104.5)]   # (行, 左右の 半分, 前, うしろ)
SKIRT_NP = 16
def skirt_hem(k, n=SKIRT_NP):   # すその 行（方位で 変わる）
    c = math.cos(2 * math.pi * (k + .5) / n); return 638 + 11 * max(0., c) ** 1.5 + 8 * max(0., -c) ** 1.5
SKIRT_FOLD = 2.5   # たての ひだ（点 1 つ おきに 外・内へ。すそで ±2.5 px、着物の すその 下から 下へ ふえる。正面・うしろの絵の たての 面の 切りかわり）
def skirt_ring(row, hw, f, b, inset=0., up=0.):
    out = []
    for k in range(SKIRT_NP):
        t = 2 * math.pi * (k + .5) / SKIRT_NP; s_, c_ = math.sin(t), math.cos(t); y = (skirt_hem(k) if row == 'hem' else row) - up
        fold = SKIRT_FOLD * (1 if k % 2 else -1) * min(1., max(0., (y - 446) / 195)) ** 1.2
        X, Y = (hw - inset) * sup(s_, 2.1), -((f if c_ >= 0 else b) - inset) * sup(c_, 2.1); r = math.hypot(X, Y)
        out.append((X * (1 + fold / r), Y * (1 + fold / r), GROUND - y))
    return out
skirt = part('skirt', 'torso', (0, 0, GROUND - 405))
SK = [skirt_ring(*q) for q in SKIRT_TAB]
loft_c(skirt, SK, [(0, 0, GROUND - (q[0] if q[0] != 'hem' else 640)) for q in SKIRT_TAB], cap0=False, cap1=False, col=True)
SKIRT_OUT = len(skirt['f'])
loft_c(skirt, [SK[-1], skirt_ring(*SKIRT_TAB[-1], inset=3, up=1.5)], [(0, 0, GROUND - 600)] * 2, cap0=False, cap1=False, solid={0: SKIRT_LIP})   # すその あつみ（内へ 折る）
inward(skirt, range(SKIRT_OUT, len(skirt['f'])), lambda m: (0, 0, m[2] - 40))   # ふちは 下・内を 向く
skirt['twoside'] = list(range(SKIRT_OUT)); skirt['twoside_solid'] = SKIRT_IN
SKIRT_YS = [q[0] if q[0] != 'hem' else 641 for q in SKIRT_TAB]; SKIRT_RS = [np.array(r)[:, :2] for r in SK]

# ---- エプロン: ひもの 下（y 396）から 下がる 前かけ。着物の すそと スカートの 前に そって まがり、下は 少し 前へ はなれる ----
#   正面の絵の はば（半分）: y 400 で ±63.5、420 で ±69、440 で ±73.5、460 で ±77、500 で ±83、540 で ±88.5、571 で ±92。
#     下はしは 浅い V（はしが y 571、まん中が y 585）。まん中に たての 折り目。
#   横の絵の 前: y 400 で Y −65、440 で −73、480 で −77、520 で −83、570 で −88（下ほど スカートから はなれる）。はしは Y −40 あたり
APRON_IN = (172, 162, 150)    # エプロンの うら（正面の絵の エプロンの 影 x 350・y 450 より 暗く）
APRON_W = [(395, 62), (400, 63.5), (420, 69), (440, 73.5), (460, 77), (480, 80), (500, 83), (520, 85.5), (540, 88.5), (560, 90.5), (571, 92)]
APRON_GAP = [(395, 0), (440, 1.5), (480, 3), (520, 5), (571, 7.5), (585, 8)]   # まん中で 下の 布から はなれる 量
APRON_U = [-1, -.66, -.33, 0, .33, .66, 1]
APRON_ROWS = [395, 410, 428, 446, 470, 500, 535, 'hem']   # 446 は 着物の すその 下はし（ここで 折れる）
def apron_hem(u): return 571 + 14 * (1 - abs(u))
def apron_base(row):   # その 行の 下の 布（着物の すそ・スカート）の 輪（XY）
    if row <= 446: return ring_at([np.array(r)[:, :2] for r in PR[:4]], [q[0] for q in PEP_TAB], row)
    return ring_at(SKIRT_RS, SKIRT_YS, row)
def apron_pt(u, row):
    y = apron_hem(u) if row == 'hem' else row; X = u * interp(APRON_W, min(y, 571))
    g = interp(APRON_GAP, y) * (1 - .6 * u * u) + .8 + (1.5 if u == 0 and y > 430 else 0)   # まん中の 折り目は 少し 前へ
    return (X, surf_y(apron_base(y), X, True) - g, GROUND - y)
def apron_row(row):
    """1 段の 点。となりの 点の あいだで 下の 布（着物の すその 角・スカートの 角）が 1.2 px より 前に 出ないよう、前へ 出す"""
    pts = [list(apron_pt(u, row)) for u in APRON_U]
    for _ in range(4):
        for a, b in zip(pts, pts[1:]):
            for t in np.linspace(0, 1, 9):
                X = a[0] + (b[0] - a[0]) * t; y = GROUND - (a[2] + (b[2] - a[2]) * t); Yl = a[1] + (b[1] - a[1]) * t
                Yb = surf_y(apron_base(y), X, True)
                if Yb is not None and Yl > Yb - 1.2: d = Yl - (Yb - 1.2); a[1] -= d; b[1] -= d
    return [tuple(q) for q in pts]
apron = part('apron', 'skirt', (0, -70, GROUND - 398))
loft(apron, [apron_row(r) for r in APRON_ROWS], closed=False)
APRON_N = len(apron['f']); apron.setdefault('oref', {}).update({j: np.array([0, 0, GROUND - 480.]) for j in range(APRON_N)})
apron['twoside'] = list(range(APRON_N)); apron['twoside_solid'] = APRON_IN

# ---- えり: 首の うしろで 立ち、首の 横から 胸へ 下りて V 字に 合わさる 帯（人の左が 上）。胴の 面の 2.5 px 外に のせる ----
#   正面の絵（中心 x 276）: 白い えりの 内（はだとの 境）・外（もも色との 境）・もも色の えりの 外（暗い 線）の はば（半分）
#     行: 内, 白の外, もも色の外。左右で 少し ちがう（人の左の 白は 影）ので ならす
#   横の絵: 白い えりの 上の ふちは うしろ (712, 206) → (700, 210) → (680, 216) → (665, 223) → (655, 230) → (648, 237)、V の 底は 胸の 前 Y −43。
#   うしろの絵: 白い えり y 209〜214（±33）、もも色の えり y 214〜229（±42、横の はしで y 225）。
#   正面の絵で 首の 横に 白が 見えるのは y 212 から。首の 横の えりの 外は、正面の絵の 外の はば（y 214 で ±36、220 で ±42）まで 出す
#   （細いと、白い えりが 外の もも色より 上に 出て、白い ひれに 見えた）
COLLAR_F = [(259, 0, 10, 15), (254, 3, 14.5, 19), (248, 8.5, 17, 24), (242, 13.5, 21.5, 29), (236, 18.5, 26, 33), (230, 21.5, 28.5, 37), (224, 24.5, 30, 38)]
COLLAR_FY = {259: -43, 254: -41, 248: -36, 242: -30, 236: -24, 230: -18, 224: -9}   # 内の ふちの Y の 見当（横の絵）。方位を 決めるのに 使う
COLLAR_B = [((25.5, 1, 219), (33, 1, 221), (44, 0, 225)), ((28, 12, 216.5), (35, 13, 219), (45, 15, 224)), ((31, 24, 215), (37, 26, 218), (45, 30, 226)),
            ((24, 34, 212), (27, 37, 216), (34, 42, 228)), ((13, 39, 208), (14, 41, 214), (18, 46, 229)), ((0, 41, 208), (0, 43, 214), (0, 48, 229))]
def _tri_hits(V, F, o, d):
    """o から d へ の 光線が 面に 当たる 距離の 一覧"""
    A, B, C = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]; e1, e2 = B - A, C - A; pv = np.cross(d, e2); det = (e1 * pv).sum(1)
    ok = np.abs(det) > 1e-9; inv = np.where(ok, 1 / np.where(ok, det, 1), 0); tv = o - A; u = (tv * pv).sum(1) * inv
    qv = np.cross(tv, e1); v = (d * qv).sum(1) * inv; t = (e2 * qv).sum(1) * inv
    m = ok & (u >= -1e-6) & (v >= -1e-6) & (u + v <= 1 + 1e-6) & (t > 0); return t[m]
TV = np.array(torso['v'], float); TF = np.array([torso['f'][i] for i in TORSO_BODY])
def on_torso(X, Y, row, lift):
    """(X, Y) の 方位で、首の 軸から 横に 進んで 胴の 面に 当たった 所の lift px 外"""
    o = np.array([0, 5, GROUND - row], float); d = np.array([X, Y - 5, 0], float); d /= np.linalg.norm(d)
    h = _tri_hits(TV, TF, o, d); t = (h.max() if len(h) else np.hypot(X, Y - 5)) + lift; return o + d * t, o + d * (t - lift - 1.5)
CL = []   # 帯の 線: 人の右の V の 底 → うしろ → 人の左の V の 底。点ごとに (内, 白の外, もも色の外, 内の 下, 外の 下)
for sg in (-1, 1):
    seq = []
    for row, xi, xw, xo in COLLAR_F:
        yi = COLLAR_FY[row]; seq.append(((xi, yi, row), (xw, yi + (xw - xi) * .45, row), (xo, yi + (xo - xi) * .55, row)))
    seq += COLLAR_B
    for trio in (seq if sg < 0 else seq[::-1][1:]):   # 人の右は V の 底 → うしろの まん中、人の左は その 続き（まん中は 重ねない）→ V の 底
        lift = 2.5 + (.8 if sg > 0 and trio[0][2] >= 236 else 0)   # 人の左の 帯が 上（V の 底で かさなる）
        pts = [on_torso(sg * x if x else 0.0, y, r, lift) for x, y, r in trio]
        CL.append([pts[0][0], pts[1][0], pts[2][0], pts[0][1], pts[2][1]])
f2 = len(torso['f']); o = len(torso['v'])
for c in CL: torso['v'] += [tuple(q) for q in c]
nC = len(CL); COLLAR_TOP, COLLAR_IN, COLLAR_OUT = set(), set(), set()
for i in range(nC - 1):
    a, b = o + 5 * i, o + 5 * (i + 1)
    for (p_, q_), S_ in (((0, 1), COLLAR_TOP), ((1, 2), COLLAR_TOP), ((3, 0), COLLAR_IN), ((2, 4), COLLAR_OUT)):
        for f in ([a + p_, a + q_, b + q_], [a + p_, b + q_, b + p_]): torso['f'].append(f); S_.add(len(torso['f']) - 1)
# 向き: 帯の 上と 外の かべは 首の 軸から 外、内の かべは 首の 軸へ（内がわを 向く）
TVn = np.array(torso['v'], float)
for fi in range(f2, len(torso['f'])):
    f = torso['f'][fi]; A, B, C = TVn[f]; n = np.cross(B - A, C - A); m = (A + B + C) / 3
    if fi in COLLAR_IN: want = np.array([0, 5, m[2] + 30]) - m   # 内の かべ: 前では V の 中へ、うしろでは 上を 向く
    elif fi in COLLAR_OUT: want = m - np.array([0, 5, m[2] + 30])   # 外の かべ: 前では 外へ、うしろでは 下を 向く
    else: want = m - np.array([0, 5, m[2]])
    if np.dot(n, want) < 0: f[1], f[2] = f[2], f[1]
torso.setdefault('fixed', set()).update(range(f2, len(torso['f'])))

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
# ---- くつ: はだの 足首と 甲・くつの 上（かかと・横の かべと つま先の 甲）・底。人の右足で 測り、左足は 左右を うつす ----
#   前は すねの 筒を 地面まで のばして いたので、足が 箱に なり、くつの 絵が 筒に 写って いた。
#   3 面図（数は 人の右足。X は 人の左が +、Y は うしろが +）:
#   ・底は y 712〜720 の 平らな 板（横の絵で つま先 Y −65 〜 かかと +42、正面の絵で 内 X −31 〜 外 −92）。
#     つま先は 外へ 開く: 正面の絵で 内がわの かべが X −54〜−31 の はばで 見え、うしろの絵で つま先が かかとの 外へ 23 px はみ出す。
#   ・はき口の ふち: かかとの うしろで y 686、横へ 下がり（Y +28 で 690、+2 で 694）、のどの 横（Y −14）で いちばん 低い 697。
#     のど（甲を おおう 所の うしろの ふち）は まん中が 前（Y −22、y 686）で、横は Y −14 を たてに 692〜697。
#   ・甲の 上の 線（横の絵）: Y −22 で 686、−30 で 688、−40 で 692、−50 で 696、−62 で 700。つま先の 前は たて（Y −64、y 702〜718）。
#   ・はだ: 足首は 正面 X −70〜−33、横 Y −7〜+37。足首の 前から 甲へ 下がる（横の絵で Y −6 の y 676 → Y −22 の y 686）。
SHOE_IN = (66, 45, 36)       # はき口の ふちの 内がわ・のどの ふち（3 面図の 内がわの かげ）
SHOE_SOLE = (84, 61, 48)     # 底（3 面図の 底の 帯）
SHOE_OUT = {   # Y: (内の X, 外の X)。くつの 上の 下はし（底の 上）の りんかく
    39: (-42, -62), 18: (-31, -74), -6.5: (-32, -83), -14: (-33, -86), -36: (-40, -91.5), -54: (-51, -89.5), -63.5: (-58, -80)}
SHOE_TOP = {-36: 690, -54: 697, -63.5: 702}   # 甲の 上（いちばん 高い 所）の 行（横の絵の 甲の 線）
SOLE_R = [(-52, 43), (-36, 38), (-30.5, 18), (-31, -8), (-41, -42), (-58, -65.5), (-80, -65.5),
          (-91, -52), (-91.5, -30), (-85.5, -8), (-75, 18), (-67, 38)]   # 底の りんかく（X, Y）。上の りんかくより 0.7 px ほど 外（正面の絵で 底は 上と ほぼ 同じ はば）
ANKLE = [   # (行, X 中心, 外の 半分, 内の 半分, 前の Y, うしろの Y)。はだの 足首（くつの 中で とじる）
    #   下の 2 つの 内の 半分は 正面の絵の 内の ふち（x −33）より 1〜2 px 広い。8 点の 輪の 角で 内へ 切れて、
    #   正面から 足首の 内と かかとの 内の かべ（うしろへ 外へ 開く）の あいだに 細い すきまが 見えた
    (652, -50.5, 18.5, 18.5, -7, 37), (676, -51.5, 18.5, 18, -6, 37.5), (688, -52.5, 18.5, 20, -7, 37.5), (698, -53, 17, 19, -6, 35)]
def shoe(P, sign):
    """くつの 上は、Y を 一定に した 輪（7 点: 底の中・外の かべの 上・上の 3 点・内の かべの 上・底の中）を かかとから つま先へ つなぐ。
    はき口の 輪の 上の 3 点は、ふちの 内がわ（暗い 1 色の 細い 帯）と、足首の 中（かくれる）または 甲の 上"""
    mx = lambda X: -sign * X   # 人の右足の X を この足の X へ（右足は sign −1 で そのまま）
    rings, cens = [], []
    def add(pts, cen): rings.append([(mx(X), Y, GROUND - r) for X, Y, r in pts]); cens.append((mx(cen[0]), cen[1], GROUND - cen[2]))
    # かかとの うしろ: 上の 5 点を ふちの 線（y 686）に ならべる（うしろの かべは ふたで 作る）
    xi, xo = SHOE_OUT[39]
    add([(xo, 39, 714), (xo, 39, 686), (xo + 4, 40.3, 686), (-52, 41, 686), (xi - 4, 40.3, 686), (xi, 39, 686), (xi, 39, 714)], (-52, 39, 704))
    # 足首の 横: ふち y 692。ふちの 内がわは 2 px 内・2.5 px 下、まん中は 足首の 中
    xi, xo = SHOE_OUT[18]
    add([(xo, 18, 714), (xo, 18, 692), (xo + 2, 18, 694.5), ((xi + xo) / 2, 18, 693), (xi - 2, 18, 694.5), (xi, 18, 692), (xi, 18, 714)], ((xi + xo) / 2, 18, 704))
    # 足首の 前（Y −6.5）: ふち y 696。ふちの 内がわから 足の 横（はだ）が 甲の 上へ 上がる。甲の 上の 点は 足首の 前の 面の 上（y 677）
    #   （2 px 前に 出すと、足首の 前に はだの とがりが 出た）
    xi, xo = SHOE_OUT[-6.5]
    add([(xo, -6.5, 714), (xo, -6.5, 696), (xo + 2, -6.5, 698.5), (-53, -6.5, 677), (xi - 2, -6.5, 698.5), (xi, -6.5, 696), (xi, -6.5, 714)], (-57, -6.5, 704))
    # のど（甲を おおう 所の うしろの ふち）: 横は Y −14 を たてに ふち 697 から 692 まで（横の絵の 暗い 線）、
    #   まん中は 前の Y −21.5 の y 684.5（甲の はだより 1 px 上）
    xi, xo = SHOE_OUT[-14]
    #   点は 3 面図の 線より 1 px うしろ（線の 太さ 2 px が 甲の はだの 面に はみ出して 暗い 点に なった。革の 面に 入れる）
    add([(xo, -13, 714), (xo, -13, 697), (xo + 1.5, -13, 692), (-60, -20.5, 684.5), (xi - 1.5, -13, 692), (xi, -13, 697), (xi, -13, 714)], (-60, -14, 704))
    # 甲と つま先: Y を 一定に した 輪でも、つま先が 外へ 開くので 外の かべは 低く（甲の 線 +7）、内は 高い（+4.5）。いちばん 高い 所は 内寄り
    for Y, top in SHOE_TOP.items():
        xi, xo = SHOE_OUT[Y]; w = xi - xo; X = lambda f: xo + f * w
        add([(xo, Y, 714), (xo, Y, top + 7), (X(.28), Y, top + 2.5), (X(.6), Y, top), (X(.88), Y, top + 2), (xi, Y, top + 4.5), (xi, Y, 714)], (X(.5), Y, 706))
    f0 = len(P['f']); n = 7
    loft_c(P, rings, cens, col=True)
    #   色の 向きを そろえる 縦の 列は、はき口（のどまで）と 甲・つま先で 分ける（1 つの 列に すると、甲の はだの 面が
    #   つま先と 同じ 正面の絵を 使い、のどの 所の 革の 色を 三角に 拾った）
    #   はき口の 3 つの 帯は、帯ごとにも 分ける（のどの 横の 面が、同じ 列の ふちの 内がわの 面に 引かれて 正面の絵を 使い、
    #   正面の絵の くつの 外がわの 暗い 色を 拾って、甲に 暗い 三角が 出た）
    #   甲の 1 つめの 帯（のどの すぐ 前）も 分ける（つま先と 同じ 列だと、のどの 横の 面も 正面の絵に なった）
    for i in range(4):
        gs = {k: new_group() for k in range(n)}
        for k in range(n): P['grp'][f0 + i * 2 * n + 2 * k] = P['grp'][f0 + i * 2 * n + 2 * k + 1] = gs[k]
    # ふたの 中心: かかとの うしろ（Y +41.3。出しすぎると かかとが 4 つの 面の とがりに なった）と つま先の 前（Y −65.5）へ 出す
    nV = len(P['v']); P['v'][nV - 2] = (mx(-52), 41.3, GROUND - 700); P['v'][nV - 1] = (mx(-70), -65.5, GROUND - 708)
    def sol(i, ks):
        for k in ks: P.setdefault('solid', {}).update({f0 + i * 2 * n + 2 * k: SHOE_IN, f0 + i * 2 * n + 2 * k + 1: SHOE_IN})
    sol(0, range(1, 5))        # かかとの 内がわ（足首の うしろ）
    sol(1, (1, 4))             # ふちの 内がわの 細い 帯（足首の 横）。のどの 横は 絵を 写す（3 面図では はだと 暗い 線 1 本。1 色に すると 暗い くさびに なった）
    # ふちの 内がわの 帯（ふち → 2.5 px 下の 内がわ）は、輪の 断面の くぼみ。輪の 中心から 外へ 向けると 下を 向いて 上から 見えず、
    #   正面から 足首の 内がわと かかとの かべの あいだが すけた。かべの 外・下に もとの 点を 置き、上と 足の まん中へ 向ける
    o = P['oref']
    for i in (0, 1):
        for k, kr in ((1, 1), (4, 5)):
            rim = (np.array(rings[i][kr], float) + np.array(rings[i + 1][kr], float)) / 2; cen = (np.array(cens[i], float) + np.array(cens[i + 1], float)) / 2
            ref = rim + np.array([30 * np.sign(rim[0] - cen[0]), 0, -30])
            for j in (0, 1): o[f0 + i * 2 * n + 2 * k + j] = ref
    # 底: 平らな 板（y 712〜720）
    top = [(mx(X), Y, GROUND - 712) for X, Y in SOLE_R]; bot = [(mx(X), Y, GROUND - 720) for X, Y in SOLE_R]
    loft_c(P, [top, bot], [(mx(-61), -10, GROUND - 705), (mx(-61), -10, GROUND - 727)], solid={0: SHOE_SOLE, 'cap': SHOE_SOLE})
# スカートの 中の 足: 3 面図には 描かれて いない（スカートの 中）ので、すその 下の 足（正面の絵 y 660 で x 206〜242、横の絵 y 652 で Y −7〜37）から
#   上へ ふつうの 太さで のばす。前は ひな形の まま 3 面図の りんかくを はかって いたので、ももが スカートの 形（はば ±100）に なって いた
LEG_TAB = [(496, -36, 26, 2, 24), (530, -40, 24, 4, 23), (570, -45, 21.5, 7, 21.5), (610, -49, 19.5, 10, 20.5),
           (628, -49.5, 18.5, 12, 21), (646, -50, 18.5, 14.5, 22)]   # (行, X の 中心（人の右）, 左右の 半分, Y の 中心, 前後の 半分)
THIGH_C = (125, 86, 94)       # もも（スカートの 中。走って ひざが 布を おしても 布の 色に 見える ように スカートの 色）
SHIN_SHADE = (141, 96, 72)    # すねの 上（すその かげの はだ。正面の絵 x 224・y 662）
def leg_tab_rings(sign, tab):
    return [ring(-sign * cx, yc, GROUND - r, hw, hw, fb, fb, 8, 2.4) for r, cx, hw, yc, fb in tab]
ANKLE_LOW = {}   # 足首の いちばん 下の 帯の 面（色は 横の絵を 写す。OkamiRules.pre）
def ankle_rings(sign):
    return [ring(-sign * cx, (yf + yb) / 2, GROUND - r, ro if sign < 0 else ri, ri if sign < 0 else ro, (yb - yf) / 2, (yb - yf) / 2, 8, 2.4)
            for r, cx, ro, ri, yf, yb in ANKLE]
for sign, nm in ((-1, 'R'), (1, 'L')):
    hx = sign * abs(LEG_X[0] - CXF); kx = sign * abs(LEG_X[1] - CXF)
    th = part('thigh' + nm, 'root', (hx, 0, GROUND - HIP)); loft(th, leg_tab_rings(sign, LEG_TAB[:4]))
    th['solid'] = {j: THIGH_C for j in range(len(th['f']))}
    sh = part('shin' + nm, 'thigh' + nm, (kx, 0, GROUND - KNEE)); RS = leg_tab_rings(sign, LEG_TAB[3:]) + ankle_rings(sign)
    fa0 = len(sh['f']); loft_c(sh, RS, [tuple(np.mean(r, 0)) for r in RS])   # 面の 向きは 輪の 中心から 外（部品の 点の 平均は くつで 前へ ずれ、足首の 前の 面が うらがえった）
    kk = len(RS[0]); ANKLE_LOW['shin' + nm] = set(range(fa0 + (len(RS) - 2) * 2 * kk, fa0 + (len(RS) - 1) * 2 * kk))   # 足首の いちばん 下の 帯（くつの 中へ 入る）
    sh.setdefault('solid', {}).update({j: SHIN_SHADE for j in range(fa0, fa0 + 3 * 2 * kk)})   # すねの 上（スカートの 中と すその すぐ 下 y 652 まで。3 面図の その 高さは すその 布）
    shoe(sh, sign)
    for P in (th, sh): P['noview'] = {'left'} if sign < 0 else {'right'}   # 足の 内がわは 横の絵には ない（そこには 手前の 足が 描いてある）

# ---- うで: 肩・ひじ・手首・指先を むすぶ 筒。太さは 正面の絵を 軸に 直角に はかり、上の 数で おさえる ----
# 前うでと 手は 正面と 横の絵の 両方から 読んだ 輪で つなぐ（limb_mesh。人の右の 正面の絵の 列 x・行 y、軸に 直角の 左右の 半分、
#   横の絵の 前後の 半分、前後の 中心 Y）。ひな形の 筒は 手が 指先へ とがり、手首で くびれて 砂時計に 見えた。
#   手のひらは 体を 向く: 正面の絵で 指の かたまりは はば 20 px（x 66〜86、y 434〜474）、横の絵で 手は 前後に 55 px（Y −40〜+15）。
#   親指は 正面の絵で 体がわに はなれ（x 101〜115、先 y 450）、横の絵で 前（Y −38〜−47、y 425〜445）。
#   前うでは 横の絵で 前後に 厚く（y 380 で Y −10〜26、395 で −22〜21）、正面の絵で 軸に 直角に ±15。
FORE = [   # (x, y, 左右の 半分, 前後の 半分, 前後の 中心 Y)。上は そでの 中
    (152, 337, 16, 17, 10),    # ひじ（そでの 中）
    (138, 356, 16, 18, 9),
    (121, 378, 15, 19, 5),     # そでの 口の 下
    (104, 402, 14, 19, -4),    # 手首（手の 1 つめの 輪が 中に 入る）
]
HAND = [
    (106, 399, 13, 18, -5),    # 手首（前うでの 中）
    (92, 418, 15, 26, -9),     # 手の 甲（正面 x 75〜105、横 Y −36〜18）
    (81, 434, 13, 29, -13),    # 指の つけ根（正面 x 67〜93、横 Y −42〜16）
    (74, 450, 10, 27, -15),    # 指（正面 x 63〜83、横 Y −42〜12）
    (74, 463, 9.5, 25, -15),   # （正面 x 65〜84、横 Y −40〜10）
    (72, 474, 5, 14, -15),     # 指先（正面 x 68〜77、横 Y −28〜−2）。とがらせず 平らに 閉じる
]
THUMB = [(99, 418, 7, 7, -30), (106, 434, 7, 7, -38), (108, 444, 6, 6, -41), (109, 450, 4, 4, -41)]   # 根もとは 手の 中。先は 太いまま
# 七分そで: 肩から 広がって 口の 開いた 筒。正面の絵で そでの 外の ふちは 肩の 線の 続き（(184,245) → (106,350)。
#   y 245 から 350 まで ほぼ まっすぐ）、内の ふちは わきの 下 (200,300) から そで口の 内の 角 (152,390)。そで口は 軸に 直角で
#   (105,352)〜(152,390)、はば 59（半分 30）。横の絵では そでは Y −20〜40（前後の 半分 30、まん中 10）で、そで口は うしろが 低い
#   （前の 下 y 362、うしろの 下 y 392）。そで口の あつみは 2.5 px、中は 暗い 1 色（正面の絵の そで口の 中 x 145・y 380）
SLV_S, SLV_C = (190., 265.), (128.5, 371.)
SLV_LO, SLV_LI = ((184., 245.), (106., 350.)), ((200., 300.), (152., 390.))
SLV_T = [(-.12, 29), (.2, 30), (.5, 31), (.8, 32), (1., 32)]   # (肩から そで口への 割合, 前後の 半分)
SLV_YC, SLV_TILT = 10, 14
SLEEVE_IN = (93, 49, 50)
def _cross(P, u, L):   # P + t·u と 線 L の 交わりの t
    (a, b) = np.array(L[0]), np.array(L[1]); v = b - a; M = np.array([[u[0], -v[0]], [u[1], -v[1]]]); return np.linalg.solve(M, a - P)[0]
def sleeve(P, sg, n=10, p=2.2):
    S_, C_ = np.array(SLV_S), np.array(SLV_C); d = (C_ - S_) / np.linalg.norm(C_ - S_); no = np.array([-d[1], d[0]])
    if no[0] > 0: no = -no                                   # 外（人の右の そでは 絵の 左上）へ
    to3 = lambda q, Y: (-sg * (q[0] - CXF), Y, GROUND - q[1])
    def ring_t(t, hy, inset=0., back=0., tilt=0.):
        c = S_ + (C_ - S_) * t; uo, ui = _cross(c, no, SLV_LO), _cross(c, no, SLV_LI); cc = c + no * (uo + ui) / 2; hx = (uo - ui) / 2 - inset; hy = hy - inset
        pts = []
        for k in range(n):
            th = 2 * math.pi * (k + .5) / n; a_, b_ = sup(math.cos(th), p), sup(math.sin(th), p)
            q = cc + no * hx * a_ + d * (tilt * b_ - back); pts.append(to3(q, SLV_YC + hy * b_))
        return pts, to3(cc - d * back, SLV_YC)
    rings, cens = [], []
    for t, hy in SLV_T:
        r_, c_ = ring_t(t, hy, tilt=SLV_TILT if t >= 1 else 0); rings.append(r_); cens.append(c_)
    hy = SLV_T[-1][1]
    for inset, back in ((2.5, 1.), (3.5, 14.)):             # そで口の あつみ・そでの うら
        r_, c_ = ring_t(1., hy, inset, back, SLV_TILT); rings.append(r_); cens.append(c_)
    f0 = len(P['f']); loft_c(P, rings, cens, cap0=True, cap1=True)
    m = len(rings); inner = range(f0 + (m - 3) * 2 * n, len(P['f']))
    A0, A1 = np.array(to3(S_, SLV_YC), float), np.array(to3(C_, SLV_YC), float); dd = (A1 - A0) / np.linalg.norm(A1 - A0)
    inward(P, [j for j in inner if j < f0 + (m - 1) * 2 * n], lambda q: A0 + dd * np.dot(q - A0, dd))
    o = P['oref']
    for j in range(f0 + (m - 1) * 2 * n, len(P['f'])):
        if j >= f0 + (m - 1) * 2 * n + n: o[j] = np.array(cens[-1], float) - dd * 20   # そでの うらの おく の ふた: そで口の ほうへ 向ける
    P.setdefault('solid', {}).update({j: SLEEVE_IN for j in inner})
AR = J.get('arm_r', [26, 22, 18, 14])   # 肩・ひじ・手首・指先の 太さ（半分）の 上限
for nm, sg in (('R', -1), ('L', 1)):
    s, e, w, t = (S, E, W, T) if nm == 'R' else (mirror(S), mirror(E), mirror(W), mirror(T))
    YS, YE, YW, YT = ARM_Y
    ua = part('upper' + nm, 'torso', (s[0] - CXF, YS, GROUND - s[1]))
    sleeve(ua, sg)
    fa = part('fore' + nm, 'upper' + nm, (e[0] - CXF, YE, GROUND - e[1]))
    limb_mesh(fa, sg, FORE)
    hd = part('hand' + nm, 'fore' + nm, (w[0] - CXF, YW, GROUND - w[1]))
    limb_mesh(hd, sg, HAND); limb_mesh(hd, sg, THUMB, n=6)
    for P in (ua, fa, hd): P['noview'] = {'left'} if sg < 0 else {'right'}   # 体の むこうの うでは 横の絵には 描いてない


COLLAR_W_IN = (159, 144, 131)   # 白い えりの ふち（正面の絵の 人の左の 影の 白 x 296〜302・y 230〜238）
COLLAR_EDGE = (152, 97, 102)    # もも色の えりの ふちの 暗い 線（正面の絵 x 233〜238・y 224）
COLLAR_LIP = (112, 98, 90)      # えりの 中（首との あいだの 影）
# ---- 色の 決まり: はじめは 共通の 決まりだけ。直す所が 出たら Rules を 受けついで prep・pre・special などを 書く（見本の HeroRules）----
ARM_SIDE = [(648, 245, 736, 398), (618, 355, 706, 482)]   # 横の絵で そで・前うでと 手が 胴の 前に ある 所 (x0, y0, x1, y1)
def arm_side_frac(xs, ys):
    pts = list(zip(xs, ys)) + [(np.mean(xs), np.mean(ys))]
    return sum(1 for x, y in pts if any(a <= x <= c and b <= y <= d for a, b, c, d in ARM_SIDE)) / len(pts)
INSTEP_PAINT = (644, 668, 668, 686)   # 横の絵の 甲の ふち（x0, y0, x1, y1）。下の 甲の 革（y 686 から）には かからない
LOCK_PAINT = [(206, 146, 232, 216), (320, 146, 346, 214), (646, 146, 676, 220), (994, 168, 1024, 216), (1110, 168, 1142, 216)]   # 房が 描かれた 所（正面 人の右・人の左、横、うしろ 2 つ）。(x0, y0, x1, y1)
class OkamiRules(Rules):
    def prep(self, R):
        self.under_uv = R.add_swatch(HAIR_UNDER)
        # ほお・あごの 横・首の うしろに 描かれた 耳の前の 房を、まわりの はだで うめる（房は 形で 作ったので、絵が 残ると 3/4 から ずれた すじに 見える）
        t = R.tex; L = t.mean(-1); hairish = (L < 120) & (t[..., 0] - t[..., 2] > 10)
        mask = np.zeros(hairish.shape, bool)
        for x0, y0, x1, y1 in LOCK_PAINT: mask[y0:y1, x0:x1] |= hairish[y0:y1, x0:x1]
        for _ in range(2): mask = mask | np.roll(mask, 1, 0) | np.roll(mask, -1, 0) | np.roll(mask, 1, 1) | np.roll(mask, -1, 1)   # ふちの にじみも
        mask &= np.any([(np.arange(mask.shape[1])[None, :] >= x0) & (np.arange(mask.shape[1])[None, :] < x1) & (np.arange(mask.shape[0])[:, None] >= y0) & (np.arange(mask.shape[0])[:, None] < y1) for x0, y0, x1, y1 in LOCK_PAINT], 0)
        diffuse(t, ~mask, 120, ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, -1), (1, -1), (-1, 1)))
        # 髪の色の所を 決め直す（その場で 書きかえる。hair_frac が これを 見る）。
        #   この 3 面図では、耳・あご・首の 影の はだ（R 130〜175・L 108〜125）も「暗くて 赤い」ので 髪に 数えられ、耳の うしろの 髪の 面に はだ色の かけらが 出た。
        #   髪は R−G が 25〜32（髪の 上 y 37〜110 は 全部 38 以下）、影の はだは 45〜64。R−G 38 で 分ける。うめた 房の 所も ここで 髪から 外れる
        R.HAIRM[...] = (t.mean(-1) < 128) & (t[..., 0] - t[..., 2] > 15) & (t[..., 0] - t[..., 1] <= 38)
        # 横の絵: 足首の 前から 甲への はだの ふちの 暗い 線と、その 外（背景を まわりの 色で うめた 所）を、はだで うめる。
        #   ふちの 外は 暗い 線の 色が 広がって いて、甲の 面が 少しでも ふちを またぐと 暗い 点に なった
        x0, y0, x1, y1 = INSTEP_PAINT; sub = IMG[y0:y1, x0:x1].astype(int)
        mask = np.zeros(t.shape[:2], bool); mask[y0:y1, x0:x1] = (sub.mean(-1) < 110) | (sub.min(-1) > 225)
        diffuse(t, ~mask, 120, ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, -1), (1, -1), (-1, 1)))
    def pre(self, F, R):
        if F.nm == 'head':
            sol = head_solid(F.fi)
            if sol is not None: F.sol = sol
        if F.nm == 'torso':   # えりの かべと 中は 1 色（絵を 写すと、細い かべに 首や 着物の 色が すじに なる）
            if F.fi in COLLAR_IN: F.sol = COLLAR_W_IN
            elif F.fi in COLLAR_OUT: F.sol = COLLAR_EDGE
            elif F.fi in TORSO_LIP: F.sol = COLLAR_LIP
            elif F.fi in TORSO_HIDDEN: F.sol = SKIRT_IN   # すそと スカートの 中
        if F.fi in ANKLE_LOW.get(F.nm, ()) and abs(F.n[0]) > .5:
            # 足首の いちばん 下の 帯（y 688〜698）の 横向きの 面は、横の絵を そのまま 写す。正面の絵と 点数が ほぼ 同じで 正面の絵を 使うと、
            #   その 高さは くつの 甲の 革なので、くつの はき口から 少し のぞく 先が 甲の はだの 上の 暗い 三角に なった
            F.sol = 'side'
        if F.nm == 'apron' and F.sol is None:
            # エプロンは 正面の絵だけ（はしの 面は 横を 向くので 横の絵を 選ぶが、横の絵の そこは 手と エプロンの うしろの ふちの 線）。
            #   はばを 少し せまく して 写す（はしの りんかくの 線を 拾わない）
            F.vn = 'front'; F.xs = [CXF + .95 * v[0] for v in F.V]; F.ys = [GROUND - v[2] for v in F.V]; F.cos = 1; return
        if F.nm == 'skirt' and F.sol is None:
            # スカートは 全部 うしろの絵を 写す。正面の絵の エプロンより 上は エプロン、横の絵は エプロン・手・うでの かげ（暗い しみ）が
            #   描かれて いて、布が 見えない（横の絵を 使うと 横に 暗い まだらが 出た）。エプロンより 下の 前だけ 正面の絵に すると、
            #   正面の絵の ほうが 明るく、面の 段に そって 色の 段が ついた。はばを 9 割に して 写す（はしの 暗い りんかくを 拾わない）
            F.vn = 'back'; F.xs = [CXB - .9 * v[0] for v in F.V]; F.ys = [GROUND - v[2] for v in F.V]; F.cos = 1; return
        if F.nm == 'torso' and F.fi in PEP_OUT and F.vn != 'back':
            # すその 前・横は、正面の絵では エプロン、横の絵では 前が エプロン・まん中が 手で、すその 布が 見えない（エプロンの 白と 着物の もも色が
            #   まだらに 写った）。うしろの絵の すそを、はばを 9 割に して 写す（はしの 暗い りんかくを 拾わない）
            F.vn = 'back'; F.xs = [CXB - .9 * v[0] for v in F.V]; F.ys = [GROUND - v[2] for v in F.V]; F.cos = 1; return
        if F.nm == 'torso' and F.vn in ('left', 'right') and F.sol is None and F.fi not in TORSO_LIP and arm_side_frac(F.xs, F.ys) > .3:
            # 横の絵で うで（そで・前うで・手）が 前に ある 所を 写す 胴の 面は、前半分は 正面の絵、うしろ半分は うしろの絵を、はばを 8 割に して 写す
            #   （そで口の 暗い 色・手の はだが、胴の 横・帯・ひもの はしに 写って いた。正面の絵の はしの 色の 1 色に すると、面ごとに 色が ちがう つぎはぎに なった）
            if float(np.mean(F.V[:, 1])) < 0: F.vn = 'front'; F.xs = [CXF + .8 * v[0] for v in F.V]
            else: F.vn = 'back'; F.xs = [CXB - .8 * v[0] for v in F.V]
            F.ys = [GROUND - v[2] for v in F.V]; F.cos = 1
    def special(self, F, R):
        if F.nm == 'head' and F.fi in F.P.get('under', ()):   # 髪の うら: こげ茶 1 色
            F.xs = [self.under_uv[0]] * 3; F.ys = [self.under_uv[1]] * 3; return True
        if F.nm == 'head' and F.fi in F.P.get('hair', ()) and np.mean(F.ys) > 130 and R.hair_frac(F.xs, F.ys) < .95:
            # 髪の 下の ほう（耳の うしろ・えりあし）で、絵の 上で はだを 少しでも 拾う 面は、髪の色の点だけの 1 色
            #   （ふつうは 25 % まで はだを 拾ってよいが、耳の うしろの 面で はだ色の かけらが 出た）
            mx, my = R.swatch((F.xs, F.ys, F.n[2]), True); F.xs = [mx] * 3; F.ys = [my] * 3; return True
        return False

finish(OkamiRules())
