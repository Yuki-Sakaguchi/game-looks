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


# ---- 頭: はだの頭（顔）＋ 鼻・耳 ＋ 髪の殻（見本は おかみ okami/build.py・げんじい genji/build.py の 頭）----
# 顔は 輪の はばからは 作らず、3 面図の 陰影の 面の切りかわりを 読んで 点を 置く（reference/face-hair.md）。
#   面の 折れ方（前の 平らな 面 → ほおの 横へ 折れる 点の ならび）は おかみの 顔と 同じで、はば・前後を たけの 3 面図で 測った 値に 合わせた。
#   正面の絵（中心 x 276）: まゆ y 135〜141（x 229〜260・291〜322）、目 y 149〜172（中心 y 160）、鼻先 y 186、口 y 200（x 257〜294）、
#     あご先 y 222、あごの下 225。顔の ふち（はだの はば）: y 192 で ±52、198 で ±49、204 で ±47、210 で ±40、216 で ±32、222 で ±20。
#     耳は 顔の 横に 大きく 出る（X ±64〜76、y 152〜190）。首は y 230 で ±27。
#   横の絵（顔の 前はし、Y = x − 688）: おでこ −80（前がみの 下）・まゆ −81・目 −78・鼻先 −91（y 182）・鼻の 下 −86・上くちびる −83（y 192）・
#     口 −81・あご −75（y 210）・−70（y 222）・あご先の 下 y 225。首は y 234 で Y −25〜14。耳は Y −8〜12、y 149〜190。
head = part('head', 'torso', (0, -4, GROUND - NECK))
FACE_C = 0      # 顔の 中心の ずれ（正面の絵。鼻は x 276）
FACE_L = 1.0
def skull_row(W, F, B):   # 髪の下に かくれる段
    return [(0, -F), (.28 * W, -.98 * F), (.52 * W, -.92 * F), (.72 * W, -.8 * F), (.86 * W, -.62 * F), (.95 * W, -.42 * F), (W, -.18 * F),
            (W, .05 * B), (.98 * W, .25 * B), (.9 * W, .5 * B), (.55 * W, .85 * B), (0, B)]
# 首: 正面で ±27、横で のど Y −34・うなじ 21（横の絵 y 228〜240 の りんかくは x 652〜709）
NECK_T = [(0, -34), (11, -33), (18, -29), (23, -22), (26, -13), (27, -4), (27, 5), (26, 12), (23, 17), (17, 20), (9, 22), (0, 22)]
# 1 段 12 点（半分）: 0 前の まん中、1〜3 顔の面、4 顔の ふち、5〜6 こめかみ・ほおの横、7〜8 耳の つけ根（前・うしろ）、9 耳の うしろ、10 うしろの横、11 うしろの まん中
SKIN_ROWS = [   # (絵の行 y, 半分の点, 顔の段か)
    (64, skull_row(28, 30, 34), 0), (76, skull_row(48, 56, 56), 0), (90, skull_row(58, 72, 66), 0),
    (104, [(0.0, -80.0), (16.0, -77.4), (30.0, -69.7), (42.0, -56.8), (49.0, -40.0), (55.0, -23.2), (58.0, -6.5), (59.0, 6.5), (60.0, 26.2), (58.0, 45.8), (36.0, 65.5), (0.0, 72.0)], 1),
    (116, [(0.0, -81.0), (16.0, -78.5), (31.0, -70.9), (44.0, -58.2), (51.0, -41.8), (56.0, -24.0), (59.0, -7.6), (60.0, 5.1), (61.0, 23.7), (59.0, 43.2), (37.0, 63.8), (0.0, 72.0)], 1),
    (126, [(0.0, -81.0), (15.7, -78.5), (31.5, -71.0), (44.3, -57.3), (51.2, -41.1), (56.1, -24.9), (59.0, -7.5), (59.0, 4.0), (61.0, 22.0), (59.0, 40.0), (37.4, 62.0), (0.0, 72.0)], 1),
    (132, [(0.0, -81.0), (15.7, -78.5), (31.5, -71.0), (44.3, -57.3), (52.1, -39.9), (56.1, -24.9), (59.0, -7.5), (59.0, 1.9), (61.0, 21.4), (60.0, 36.9), (37.4, 60.3), (0.0, 70.0)], 1),
    (138, [(0.0, -81.0), (16.0, -78.5), (32.0, -72.1), (45.0, -57.0), (53.0, -39.2), (57.0, -25.3), (60.0, -7.6), (59.0, 0.0), (59.0, 22.0), (61.0, 36.0), (38.0, 60.0), (0.0, 70.0)], 1),   # まゆ
    (160, [(0.0, -79.0), (16.3, -76.5), (32.5, -68.8), (46.8, -53.5), (53.9, -37.0), (55.9, -22.9), (59.0, -6.4), (59.0, 0.0), (59.0, 22.0), (60.0, 34.0), (37.6, 58.0), (0.0, 66.0)], 1),   # 目
    (173, [(0.0, -80.0), (16.6, -76.1), (33.1, -68.4), (48.6, -47.7), (53.8, -32.3), (54.9, -20.6), (56.9, -6.5), (59.0, 0.0), (59.0, 19.4), (58.0, 31.0), (36.2, 53.2), (0.0, 60.0)], 1),   # 目の下（ほお骨）
    (186, [(0.0, -83.0), (16.3, -79.0), (32.6, -69.6), (46.8, -48.2), (50.9, -29.5), (52.9, -18.7), (55.0, -5.4), (55.0, 1.9), (56.0, 14.9), (54.0, 26.0), (32.6, 46.4), (0.0, 52.0)], 1),   # 鼻の 下
    (200, [(0.0, -81.0), (15.9, -75.8), (31.9, -66.6), (44.6, -48.3), (48.9, -32.7), (49.9, -18.3), (46.0, -5.0), (42.0, 4.0), (40.0, 13.0), (38.0, 21.0), (27.0, 40.0), (0.0, 46.0)], 1),   # 口。あごの角（5）より うしろは 耳たぶの 下で 首へ すぼみ はじめる
    # ここから下は あごの線より うしろを あごの下の面として 首へ すぼめる。
    #   あごの線（3D）は 正面の絵の 顔の はばと 横の絵の 明るい 面の 下はしを 合わせた 線: (X 47, Y −20, y 204) → (40, −31, 210) → (32, −43, 216) → (20, −56, 222) → あご先 (16, −66, 226)。
    #   段ごとに、あごの線の 点（206 は 5、213 は 4、220・226 は 3）より 前は 顔の 面、うしろは あごの下の 面（首へ すぼむ）。
    #   横の絵で あご先の 下は y 226 で ほぼ 水平（Y −68〜−36）、そこから のどが まっすぐ 下がる（Y −34）。
    (206, [(0.0, -79.0), (16.0, -75.0), (32.0, -66.0), (43.0, -49.0), (47.0, -33.0), (46.0, -20.0), (37.0, -7.0), (33.0, 4.0), (32.0, 14.0), (30.0, 24.0), (25.0, 33.0), (0.0, 38.0)], 1),
    (213, [(0.0, -76.0), (14.0, -73.0), (27.0, -65.0), (36.0, -52.0), (39.0, -38.0), (33.0, -25.0), (29.0, -10.0), (28.0, 3.0), (28.0, 13.0), (27.0, 21.0), (22.0, 28.0), (0.0, 31.0)], 1),
    (220, [(0.0, -72.0), (10.0, -70.0), (19.0, -64.0), (24.0, -54.0), (25.0, -42.0), (25.0, -30.0), (26.0, -14.0), (27.0, 0.0), (27.0, 10.0), (25.0, 18.0), (19.0, 23.0), (0.0, 25.0)], 1),
    (226, [(0.0, -67.0), (8.0, -66.0), (14.0, -62.0), (17.0, -55.0), (19.0, -45.0), (22.0, -36.0), (25.0, -24.0), (27.0, -8.0), (27.0, 6.0), (25.0, 16.0), (18.0, 22.0), (0.0, 24.0)], 1),   # あご先の下
    (232, NECK_T, 0), (250, NECK_T, 0), (264, NECK_T, 0),   # 首（下は 胴の えりの 中に 入る）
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
f0 = len(head['f']); loft(head, rings); orient_vote(head, f0, np.array([0, 0, GROUND - 150.])); HEAD_LOFT = range(f0, len(head['f']))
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

# ---- 髪の殻: はだの頭に かぶせる 別の 殻（見本は 主人公 hero_build.py の とがった 髪）----
# 外の形（とげを のぞいた ふくらみ）: 正面の絵の はば（中心 276 から）、横の絵の 前・うしろ（横の絵の りんかく: 前は y 112 で Y −95、うしろは y 142 で 74）
HAIR_ENV = [   # (y, 右, 左, 前, うしろ)
    (54, 16, 16, 22, 20), (60, 34, 34, 52, 30), (70, 56, 56, 76, 50), (80, 64, 62, 82, 54), (92, 70, 68, 88, 60), (104, 75, 73, 93, 66),
    (116, 79, 77, 95, 69), (128, 80, 78, 95, 72), (140, 78, 76, 91, 74), (154, 76, 75, 84, 72), (170, 72, 72, 70, 67), (186, 66, 66, 56, 60),
    (200, 54, 54, 44, 46), (212, 44, 44, 36, 36)]
HP = 2.3
def env_dims(y): return [interp([(r[0], r[i]) for r in HAIR_ENV], y) for i in (1, 2, 3, 4)]
def env_pt(phi, y):
    WR, WL, F, B = env_dims(y); s, c = math.sin(phi), math.cos(phi)
    return np.array([(WL if s >= 0 else WR) * sup(s, HP), -(F if c >= 0 else B) * sup(c, HP)])
def env_phi(X, Y, y):
    WR, WL, F, B = env_dims(y)
    a = math.copysign(abs(X / (WL if X >= 0 else WR)) ** (HP / 2), X); b = math.copysign(abs(Y / (F if Y <= 0 else B)) ** (HP / 2), -Y)
    return math.atan2(a, b)
# 下ふち: 前の まん中から 人の左 → うしろ → 人の右 → 前 へ ひと回り。(X, Y, 絵の行 y)。Y が ('f', d) なら 顔の 面の d px 前。
#   1 つの 点は 正面の絵の 線（X と 行）と 横の絵の 線（Y と 行）の 両方に 合わせた。左右の 髪は 同じで ないので、それぞれ 読んだ。
#   前がみ（正面の絵の 髪の 下の 線 --hairline）: 毛先は 下へ とがり、すきまの おでこは 上へ とがる。
#     人の右: こめかみの 房の 毛先 (x 220, y 146) → すきま (250, 116) → まん中の 右の 房の 毛先 (257, 141。横の絵で いちばん 前の 毛先 Y −88)
#     人の左: すきま (285, 115) → 細い 房の 毛先 (286, 127) → すきま (305, 109) → 房の 毛先 (321, 136。横の絵 Y −61) → こめかみの 房 (330, 151。横の絵 Y −39)
#   耳の 前に 下がる 房（正面の絵で X ±63 を y 170 まで、横の絵で Y −28〜−10、毛先 Y −24・y 177）→ 耳の 上 → 耳の うしろの 上で 横へ はねる 毛先
#     （うしろの絵 (988, 158)・(1150, 158)、正面の絵 y 154 で X −81・+79）。
#   耳の うしろ（横の絵）: 髪の 前の ふちは Y 14 で y 222 近くまで 下がる。えりあし（うしろの絵）: 毛先 X 19・y 224、X 0〜−8・y 226、X −20・y 225、
#     すきま X 34・y 214、X 10・y 219、X −14・y 220、X −32・y 217。
F_ = lambda d: ('f', d)
HAIR_EDGE_L = [(0, F_(7), 122), (9, F_(1.5), 115), (10, F_(7), 127), (29, F_(1.5), 109), (45, F_(5), 136), (49, F_(2), 131), (54, F_(4), 150),
               (58, -30, 146), (62, -24, 174), (64, -12, 166), (67, -7, 150),        # こめかみ → 耳の 前の 房 → 耳の 前の 上
               (72, 2, 146), (80, 12, 157), (67, 14, 165),                           # 耳の 上 → 横へ はねる 毛先 → 耳の うしろ
               (59, 15, 190), (51, 18, 204), (43, 24, 211), (34, 29, 214), (26, 31, 219), (19, 31, 224), (10, 33, 219)]   # 耳の うしろ → えりあし
HAIR_EDGE_C = [(-3, 31, 226)]
HAIR_EDGE_R = [(-14, 32, 220), (-20, 31, 225), (-32, 30, 217), (-42, 25, 211), (-51, 18, 204), (-59, 15, 190),
               (-67, 14, 165), (-82, 12, 157), (-72, 2, 146), (-67, -7, 150), (-64, -12, 166), (-63, -24, 172),
               (-56, F_(4), 146), (-26, F_(1.5), 116), (-19, F_(10), 141)]
def edge_pt(X, Y, y):
    """(ふちの点, うらの点 か None)。うらが None なら under_pt で はだの 内がわへ 折り返す"""
    if isinstance(Y, tuple): return (X, on_face(X, y, Y[1]), y), None
    return (X, Y, y), None
EDGE = [edge_pt(*e) for e in HAIR_EDGE_L + HAIR_EDGE_C + HAIR_EDGE_R]
HAIR_EDGE = [e for e, _ in EDGE]
HAIR_RINGS = [(57, 6, 0), (64, 10, .5), (76, 14, 0), (92, 20, .5)]   # (絵の行 y, 点の数, ずらし)。てっぺんの点は y 52
HAIR_T = [(.45, 0), (.85, .5)]   # 92 から 毛先までの 段（割合, 毛先の 出入りに 寄せる 割合）
def under_pt(phi, P, y):
    """毛先 P（XY）の うらの点: 外の形の 法線の 逆へ 進んで、はだに 当たった所の 4 px 奥"""
    tg = env_pt(phi + .02, y) - env_pt(phi - .02, y); n = np.array([tg[1], -tg[0]]); n /= np.linalg.norm(n)
    if np.dot(n, P) < 0: n = -n
    d = -n; yy = min(max(y - 5, SKIN_YS[0]), SKIN_YS[-1])
    if np.linalg.norm(P) <= skin_r(yy, P / np.linalg.norm(P)): return P + d * 4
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
top = len(head['v']); head['v'].append((0, -6, GROUND - 52))   # てっぺん
prev = None
for y, n, off in HAIR_RINGS:
    R = []; fr = len(head['f'])
    for k in range(n):
        phi = -math.pi + 2 * math.pi * (k + off) / n; R.append((len(head['v']), phi)); head['v'].append((*env_pt(phi, y), GROUND - y))
    if prev is None:
        for k in range(n): head['f'].append([top, R[k][0], R[(k + 1) % n][0]])
    else: zip_band(head, prev, R)
    orient_vote(head, fr, np.array([0, 0, GROUND - 140.]))
    prev = R
cols = []
for ((X, Y, y), U), phi in zip(EDGE, phis):
    P = np.array([X, Y], float); col = []
    for t_, s_ in HAIR_T:
        yy = HAIR_RINGS[-1][0] + (y - HAIR_RINGS[-1][0]) * t_; e = env_pt(phi, yy); q = e * (1 - s_) + P * s_
        r = np.linalg.norm(q); rs = skin_r(min(max(yy, SKIN_YS[0]), SKIN_YS[-1]), q / r) + 3
        if r < rs: q = q * rs / r
        col.append((*q, GROUND - yy))
    col.append((X, Y, GROUND - y))
    col.append((U[0], U[1], GROUND - U[2]) if U else (*under_pt(phi, P, y), GROUND - y + 5))
    cols.append(col)
o = len(head['v']); f0 = len(head['f']); loft(head, [list(r) for r in zip(*cols)], cap0=False, cap1=False)
nb = len(cols[0]) - 1; nc = len(cols)
zip_band(head, prev, [(o + k, ph) for k, ph in enumerate(phis)])
orient_vote(head, f0, np.array([0, 0, GROUND - 140.]))
head['hair'] = set(range(f_hair, len(head['f'])))
head['under'] = set(range(f0 + (nb - 1) * 2 * nc, f0 + nb * 2 * nc))   # 髪の うら: 影の こげ茶

# 飛び出た 房（とがった 三角すい）: (先, 根もとの点…)。根もとは 殻の 内がわ。先は 3 面図の 3 つの 向き すべての 位置に 合わせた
TUFTS = [
    # 3 面図の とげは 細い 角では なく、頭に 寝た 房の 先が 出た くさび。根もとを 房の 長さ だけ 殻の 上に 広げる
    #   （根もとを 小さく まとめると、白一色で 頭に 刺さった 角に 見えた）
    ((17, 10, 41), [(14, 10, 64), (32, 14, 64), (24, 28, 64)]),                 # てっぺんの とげ（正面 x 293・y 42 → y 58 で x 296〜308、横 x 698 → y 58 で 702〜714、うしろ x 1050・y 41）
    ((-37, 12, 46), [(6, 6, 58), (-14, -10, 60), (-30, 8, 62), (-12, 24, 62)]),  # てっぺんから 人の右へ 立つ 広い 房（正面 y 52 で x 242〜281、うしろ x 1103・y 47。横では とげと 重なる）
    ((-4, -86, 68), [(-18, -56, 66), (12, -56, 66), (-3, -68, 84)]),           # 前の 上で 前へ はねる 房（横 x 603・y 66）
    ((64, 52, 72), [(36, 24, 64), (56, 24, 82), (42, 46, 88)]),                # 人の左 うしろ上の とげ（正面 x 340・y 72、横 x 742・y 72 で 根もとは x 715〜735、うしろ x 1003・y 73）
    ((-80, 15, 76), [(-40, 0, 64), (-58, -8, 84), (-58, 26, 86)]),            # 人の右 上の とげ（正面 x 196・y 76、上の ふちは x 230・y 65 から、うしろ x 1147・y 76）
    ((88, 18, 136), [(66, -8, 108), (64, 34, 112), (72, 12, 144)]),            # 人の左 横の とげ（正面 x 363・y 136、上の ふちは y 112 から、うしろ x 979・y 137）
    ((-93, 12, 130), [(-66, -12, 100), (-66, 30, 104), (-72, 8, 140)]),        # 人の右 横の とげ（正面 x 183・y 130、上の ふちは y 100 から、うしろ x 1159・y 130）
]
def on_shell(X, Y, y, inset=4):
    """(X, Y) を 同じ 方位の 外の形の 面へ 移し、inset px 内へ もどした 点（房の 根もとを 殻の 面の すぐ下に 置く）"""
    e = env_pt(env_phi(X, Y, y), y); r = np.linalg.norm(e); return (*(e * (r - inset) / r), y)
TUFT_F = set()
for tip, base in TUFTS:
    pts = [(x, yy, GROUND - y) for x, yy, y in [tip] + [on_shell(*b) for b in base]]; o = len(head['v']); head['v'] += pts
    c = np.mean(np.array(pts, float), 0); n = len(base); f0 = len(head['f'])
    for k in range(n): head['f'].append([o, o + 1 + k, o + 1 + (k + 1) % n])
    head.setdefault('oref', {}).update({i: c for i in range(f0, len(head['f']))}); head['hair'].update(range(f0, len(head['f']))); TUFT_F.update(range(f0, len(head['f'])))

# 鼻: 目の あいだから 鼻先へ 小さな 三角の 出っぱり（正面の絵で 鼻の 影 x 267〜285・y 180〜188、横の絵で 鼻先 Y −91 y 182、鼻すじ −84 y 170）
NZ = lambda y: GROUND - y
nose = [(0, -79.5, NZ(160)), (-5, -79.5, NZ(170)), (5, -79.5, NZ(170)), (0, -91, NZ(182)), (-9, -81, NZ(186)), (9, -81, NZ(186)), (0, -84, NZ(189))]
o = len(head['v']); head['v'] += nose; f0 = len(head['f'])
head['f'] += [[o + a, o + b, o + c] for a, b, c in ((0, 1, 3), (1, 4, 3), (0, 3, 2), (2, 3, 5), (3, 4, 6), (3, 6, 5))]
head.setdefault('oref', {}).update({i: np.array([0, -55, NZ(176)]) for i in range(f0, len(head['f']))}); NOSE_F = set(range(f0, len(head['f'])))
# 耳: 頭の横から 外へ 大きく 出た 板（正面の絵で 外の はしは X ±76、y 152〜190。横の絵で Y −8〜12・y 149〜190）
for sg in (1, -1):
    ear = [(57, -8, NZ(152)), (55, -6, NZ(188)), (70, -4, NZ(150)), (77, 6, NZ(160)), (73, 8, NZ(182)), (63, 2, NZ(191)), (66, 2, NZ(166))]
    o = len(head['v']); head['v'] += [(sg * x, yy, z) for x, yy, z in ear]; f0 = len(head['f'])
    head['f'] += [[o + a, o + b, o + c] for a, b, c in ((0, 2, 1), (2, 3, 1), (3, 4, 1), (4, 5, 1), (2, 6, 3), (3, 6, 4), (4, 6, 5))]
    head.setdefault('oref', {}).update({i: np.array([0, 10, NZ(170)]) for i in range(f0, len(head['f']))})
    head.setdefault('twoside', []).extend(range(f0, len(head['f'])))

# あごの下・首の 色（3 面図で はかる）
JAW_UNDER = (156, 102, 76)   # あごの下の 影（横の絵 x 645〜660・y 215〜222、正面の絵の あご先の 下 x 262〜290・y 229〜236 は (154, 99, 74)）
NECK_S = (189, 135, 105)     # 首の 横（横の絵 x 660〜672・y 228〜236）
NECK_F = (198, 148, 118)     # 首の 前（正面の絵 x 255〜300・y 236〜246）
def head_solid(fi):
    """はだの頭の loft の面が、あごの下・首なら その色（段と 点の番号で 決める。あごの線は 220・226 の段で 3 番の点）"""
    j = fi - HEAD_LOFT.start; n = 22
    if j < 0 or j >= (len(SKIN_ROWS) - 1) * 2 * n: return None
    i, k = j // (2 * n), (j % (2 * n)) // 2; y0 = SKIN_ROWS[i][0]
    hk = lambda q: q if q <= 11 else 22 - q
    a, b = sorted((hk(k), hk((k + 1) % n)))
    if y0 == 220: return JAW_UNDER if a >= 3 and b <= 6 else None
    if y0 == 226: return JAW_UNDER if b <= 6 else NECK_S
    if y0 >= 232: return NECK_F if b <= 3 else NECK_S   # 首（正面の絵を 写すと、縦長の 面ごとに 明るさが ちがう すじに なった）
    return None

# ---- 胴: 首から 腰まで（見本は げんじい・おかみの build.py の 胴の 上）----
torso = part('torso', 'root', (0, 0, GROUND - HIP))
SHW = CXF - S[0] + 6
def half_ring(pts, n=10):
    """前の まん中から 人の左を 通って うしろの まん中への 線 (X, Y, 行) を、ring() と 同じ 方位（前から 人の左へ）で n 点の 輪に する（左右 対称）"""
    P = np.array(pts, float); az = np.arctan2(P[:, 0], -P[:, 1]); out = []
    for k in range(n):
        t = 2 * math.pi * (k + .5) / n; tt = t if t <= math.pi else 2 * math.pi - t; sg = 1 if t <= math.pi else -1
        i = min(max(np.searchsorted(az, tt) - 1, 0), len(P) - 2); u = (tt - az[i]) / (az[i + 1] - az[i]); q = P[i] + (P[i + 1] - P[i]) * u
        out.append((sg * q[0], q[1], GROUND - q[2]))
    return out
def inward(P, fs, axis_pt):
    """布の うら（口の ふち・中）の 面を、軸から 外の 点を もとに して 軸の ほうへ 向ける（axis_pt(m) は 面の 中点 m に いちばん 近い 軸の 点）"""
    o = P.setdefault('oref', {}); V = np.array(P['v'], float)
    for j in fs:
        m = V[P['f'][j]].mean(0); a = np.array(axis_pt(m), float); o[j] = m + (m - a)
def inset_ring(R, d, row):
    c = np.mean(np.array(R, float), 0); out = []
    for q in R:
        v = np.array(q, float) - c; v[2] = 0; L = np.linalg.norm(v); out.append((q[0] - v[0] / L * d, q[1] - v[1] / L * d, GROUND - row))
    return out
# 胴の 上の ふち T0 は えりぐり（えりの 帯の 内の ふち）。正面の絵: y 236 で ±36、244 で ±33、250 で ±28、254 で ±20、まん中 y 258（その下は V の 切れこみ）。
#   横の絵: えりの 上の ふち (Y 24, y 236) → (12, 234) → (−8, 235) → (−23, 238) → (−33, 243)。うしろの絵: まん中 y 231、首（±26）から 4 px はなれる。
T0 = half_ring([(0, -47, 258), (12, -46, 257), (20, -44, 254), (28, -40, 250), (33, -34, 244), (36, -25, 239), (37, -12, 236), (35, 2, 234),
                (31, 13, 233), (23, 21, 232), (12, 25, 231), (0, 26, 231)], 14)
# 肩: 正面の絵の 外の はば y 240 で ±57、246 で ±75、252 で ±86、258 で ±91（そでの 肩）。うしろの絵も 同じ（y 246 で ±75、252 で ±85）。
#   横の絵の うしろ: y 240 で 30、246 で 33、252 で 35、258 で 37、270 で 41。前（胸）: y 246 で −37、252 で −43、258 で −51、264 で −54、270 で −57。
T1 = half_ring([(0, -52, 263), (18, -51, 262), (32, -47, 258), (44, -40, 252), (54, -30, 246), (60, -16, 242), (62, -2, 241), (60, 12, 241),
                (52, 22, 241), (36, 29, 240), (18, 31, 240), (0, 32, 240)], 14)
T2 = half_ring([(0, -57, 271), (26, -56, 270), (50, -50, 265), (68, -40, 258), (80, -26, 253), (86, -10, 251), (87, 6, 251), (82, 22, 252),
                (68, 33, 253), (40, 38, 255), (0, 40, 256)], 14)
# 胸から 帯まで: 正面の絵の 胴（y 346 から うでと 分かれる: ±71、364 ±74、376 ±77.5、帯 388〜400 ±71）。うでが つく y 340 より 上は わきの 線 ±74。
#   横の絵: 前 −65（292）・−70（310）・−74（340）・−79（364）・−82（376。帯の 上で ふくらむ）・帯で −76、うしろ 44（292）・41（340）・44（376）・帯で 35（しまる）。
#   帯から 下は すそ（別の 部品）の 中で、半ズボンの 腰（暗い 1 色）に 細く なって 閉じる
TORSO_TAB = [(285, 74, -65, 44), (310, 74, -70, 43), (340, 72, -74, 41), (364, 74, -79, 42), (378, 77, -82, 44),
             (388, 72, -78, 36), (396, 71, -76, 35.5), (404, 70, -74, 36), (422, 70, -70, 35), (446, 78, -66, 35)]
TR = [T0, T1, T2] + [ring(0, 0, GROUND - r, hw, hw, f_ * -1, b_, 14, 2.2) for r, hw, f_, b_ in TORSO_TAB]
f0 = len(torso['f']); loft_c(torso, TR, [(0, -4, float(np.mean(np.array(r)[:, 2]))) for r in TR], cap0=False, cap1=True); TORSO_BODY = range(f0, len(torso['f']))   # 面の 向きは 輪ごとの 中心から（帯の 下の 1 点から 向けると、肩の うしろの 面が うらがえった）
SHORTS_IN = (50, 34, 22)   # 半ズボンの 中・腰（正面の絵の また x 272・y 505）
_V = np.array(torso['v'], float)
TORSO_LOW = {j for j in TORSO_BODY if _V[torso['f'][j]].mean(0)[2] < GROUND - 402}   # すその 中（帯より 下）
torso.setdefault('solid', {}).update({j: SHORTS_IN for j in TORSO_LOW})
# えりぐりの 内がわ: T0 から 首の 面へ 6 行 下りる（正面の絵で えりぐりの 中に 見える 胸の 上の はだ）
def neck_pt(X, Y, z, m=1.0):
    r = np.array([X, Y], float); r /= np.linalg.norm(r); y = GROUND - z; rs = skin_r(min(max(y, SKIN_YS[0]), SKIN_YS[-1]), r)
    return r * (rs - m)
f1 = len(torso['f']); loft(torso, [T0, [(*neck_pt(X, Y, z - 6), z - 6) for X, Y, z in T0]], cap0=False, cap1=False)
torso.setdefault('oref', {}).update({i: np.array([0, 0, GROUND - 420.]) for i in range(f1, len(torso['f']))})
TORSO_LIP = set(range(f1, len(torso['f'])))
_V = np.array(torso['v'], float)
for j in TORSO_LIP:   # えりぐりの 内の はだは 1 色（前は 首の 前、横・うしろは 首の 横。絵を 写すと、うめた 帯の まわりの 色が まじった）
    m = _V[torso['f'][j]].mean(0); torso.setdefault('solid', {})[j] = (198, 148, 118) if abs(math.degrees(math.atan2(m[0], -(m[1] + 4)))) < 60 else (189, 135, 105)

# ---- えりの 帯（クリーム色の ふち）: 首の うしろから 肩の 上を 通って 前の えりぐりへ、そこから V の 切れこみの 両がわを 下りて y 302 で 合わさる ----
#   内の ふち（えりぐり・切れこみ）と 外の ふち（クリームと 青緑の さかい）の 組を、首の 軸から 横に 進む 光線で 胴の 面に のせる。
#   正面の絵の 外の ふち: y 236 で ±48、250 で ±43、256 で ±37、262 で ±28、270 で ±20、280 で ±14、290 で ±8、300 で ±2、先 y 302。
#   切れこみ（はだ）: y 262 で ±6、270 で ±4.5、280 で ±3 → y 290 で 0。うしろの絵: 帯は y 231〜247（まん中）、はしは y 240 で ±47。横の絵の 外の ふち: (Y 25, y 243) → (2, 246) → (−18, 250) → (−38, 256)。
TRIM = [((0, 26, 231), (0, 34, 247)), ((12, 25, 231), (20, 32, 246)), ((23, 21, 232), (34, 28, 243)), ((31, 13, 233), (44, 20, 241)),
        ((35, 2, 234), (48, 8, 240)), ((37, -12, 236), (48, -6, 240)), ((36, -25, 239), (47, -18, 242)), ((33, -34, 244), (44, -29, 247)),
        ((28, -40, 250), (38, -38, 252)), ((20, -44, 254), (30, -46, 258)), ((12, -46, 257), (22, -51, 264)), ((6.5, -47, 259), (17, -54, 272)),
        ((5, -49, 268), (12, -56, 281)), ((3, -51, 280), (7, -57, 292)), ((.8, -52, 290), (1.8, -58, 301))]
def _tri_hits(V, F, o, d):
    """o から d へ の 光線が 面に 当たる 距離の 一覧"""
    A, B, C = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]; e1, e2 = B - A, C - A; pv = np.cross(d, e2); det = (e1 * pv).sum(1)
    ok = np.abs(det) > 1e-9; inv = np.where(ok, 1 / np.where(ok, det, 1), 0); tv = o - A; u = (tv * pv).sum(1) * inv
    qv = np.cross(tv, e1); v = (d * qv).sum(1) * inv; t = (e2 * qv).sum(1) * inv
    m = ok & (u >= -1e-6) & (v >= -1e-6) & (u + v <= 1 + 1e-6) & (t > 0); return t[m]
TV = np.array(torso['v'], float); TF = np.array([torso['f'][i] for i in TORSO_BODY])
def on_torso(X, Y, row, lift):
    """(X, Y) の 方位で、首の 軸から 横に 進んで 胴の 面に 当たった 所の lift px 外（と 1.5 px 内）"""
    o = np.array([0, -4, GROUND - row], float); d = np.array([X, Y + 4, 0], float); d /= np.linalg.norm(d)
    h = _tri_hits(TV, TF, o, d); t = (h.max() if len(h) else np.hypot(X, Y + 4)) + lift; return o + d * t, o + d * (t - lift - 1.5)
TN = np.cross(TV[TF[:, 1]] - TV[TF[:, 0]], TV[TF[:, 2]] - TV[TF[:, 0]]); TN /= np.linalg.norm(TN, axis=1)[:, None]
def on_trim(X, Y, row, lift):
    """帯の 点: 肩の 上（上を 向く 面）は 真上からの 光線で (X, Y) の 真下の 面に 置く。横からの 光線では、ゆるい 坂の 肩で
    当たる 所が 外へ ずれ、正面から 帯が 3 面図より 15 px 広く 見えた。胸（立った 面）は 首の 軸から 横に 進む 光線"""
    o = np.array([X, Y, GROUND - row + 30.]); d = np.array([0, 0, -1.])
    A, B, C = TV[TF[:, 0]], TV[TF[:, 1]], TV[TF[:, 2]]; e1, e2 = B - A, C - A; pv = np.cross(d, e2); det = (e1 * pv).sum(1)
    ok = np.abs(det) > 1e-9; inv = np.where(ok, 1 / np.where(ok, det, 1), 0); tv = o - A; u = (tv * pv).sum(1) * inv
    qv = np.cross(tv, e1); v = (d * qv).sum(1) * inv; t = (e2 * qv).sum(1) * inv
    m = ok & (u >= -1e-6) & (v >= -1e-6) & (u + v <= 1 + 1e-6) & (t > 0)
    if m.any():
        i = np.where(m)[0][np.argmin(t[m])]; n = TN[i] * np.sign(TN[i][2]); hit = o + d * t[i]
        if n[2] > .5 and abs((GROUND - hit[2]) - row) < 10: return hit + n * lift, hit - n * 1.5
    return on_torso(X, Y, row, lift)
CL = []   # 帯の 線: 人の右の V の 先 → うしろ → 人の左の V の 先。点ごとに (内の ふち, まん中, 外の ふち, 内の ふちの 下, 外の ふちの 下)
for sg in (-1, 1):
    seq = TRIM[::-1] if sg < 0 else TRIM[1:]
    for (xi, yi, ri), (xo, yo, ro) in seq:
        a = on_trim(sg * xi if xi else 0.0, yi, ri, 1.6); c = on_trim(sg * xo if xo else 0.0, yo, ro, 1.6)
        mx, my, mr = (xi + xo) / 2, (yi + yo) / 2, (ri + ro) / 2; b = on_trim(sg * mx if mx else 0.0, my, mr, 2.0)
        CL.append([a[0], b[0], c[0], a[1], c[1]])
f2 = len(torso['f']); o = len(torso['v'])
for c in CL: torso['v'] += [tuple(q) for q in c]
nC = len(CL); TRIM_TOP, TRIM_IN, TRIM_OUT = set(), set(), set()
for i in range(nC - 1):
    a, b = o + 5 * i, o + 5 * (i + 1)
    for (p_, q_), S_ in (((0, 1), TRIM_TOP), ((1, 2), TRIM_TOP), ((3, 0), TRIM_IN), ((2, 4), TRIM_OUT)):
        for f in ([a + p_, a + q_, b + q_], [a + p_, b + q_, b + p_]): torso['f'].append(f); S_.add(len(torso['f']) - 1)
for e in (0, nC - 1):   # V の 先の 切り口
    a = o + 5 * e
    for f in ([a + 3, a + 0, a + 1], [a + 3, a + 1, a + 2], [a + 3, a + 2, a + 4]): torso['f'].append(f); TRIM_OUT.add(len(torso['f']) - 1)
TVn = np.array(torso['v'], float)
for fi in range(f2, len(torso['f'])):
    f = torso['f'][fi]; A, B, C = TVn[f]; n = np.cross(B - A, C - A); m = (A + B + C) / 3; out = m - np.array([0, -4, m[2]])
    want = -out + np.array([0, 0, 20]) if fi in TRIM_IN else out
    if np.dot(n, want) < 0: f[1], f[2] = f[2], f[1]
torso.setdefault('fixed', set()).update(range(f2, len(torso['f'])))
TRIM_F = set(range(f2, len(torso['f'])))
TRIM_C, TRIM_D = (212, 200, 172), (128, 112, 92)   # 帯の 上（正面の絵 x 262〜268・y 268〜280）、帯の かべ（えりぐりの こい 線）
torso.setdefault('solid', {}).update({j: (TRIM_D if j in TRIM_IN | TRIM_OUT else TRIM_C) for j in TRIM_F})   # 帯は 1 色（絵の 帯を 写すと、肩の 面に クリームの すじが 出た）

# ---- なわの 帯: 3 面図の なわの 行（前は 結び目へ 下がる）に そって 巻く 帯。胴・すその 外より 2.5 px 外、内の かべは 2 px 中から（見本は げんじい genji/build.py の 帯）----
#   正面の絵で はば ±71（x 205〜347、y 391〜402）、うしろの絵も 同じ。横の絵で うしろは Y 35〜37（帯で しまる）
ROPE_D = (110, 85, 55)   # なわの かべ（正面の絵の 帯の 下の かげ x 260・y 401 より 明るく）
# なわの 行は 3 面図の とおりに 曲げる。正面の絵では 結び目へ むけて 下がる（x 210 で y 393〜397、x 242 で 397〜404、x 274〜298 で 399〜405、
#   x 338 で 395〜399）。うしろの絵は まっすぐ y 391〜397。まっすぐな 帯（391〜401）では 絵の なわと 行が ずれ、帯の 上に 細い 線が 出た
ROPE_FRONT = [(-66, 393, 397), (-58, 394, 399), (-50, 396, 402), (-34, 397, 404), (-18, 398, 405), (6, 399, 405), (22, 399, 405), (54, 396, 400), (62, 395, 399)]   # (正面の絵の X, 上, 下)
ROPE_BACK = (391, 397)
SKIRT_TAB = [(392, 73, 77.5, 37.5), (404, 74, 77.5, 39.5), (418, 79, 78.5, 44.5), (436, 84, 80, 49.5), (454, 88.5, 82, 52.5),
             (466, 91, 83, 54.5), (477, 92.5, 84, 55.5)]   # すその (行, 左右の 半分, 前, うしろ)。帯は 胴と すその 外の 方に のせる
_sk = {'v': [], 'f': []}; loft(_sk, [ring(0, 0, GROUND - r, hw, hw, f_, b_, 16, 2.2) for r, hw, f_, b_ in SKIRT_TAB], closed=True, cap0=False, cap1=False)
SKV, SKF = np.array(_sk['v'], float), np.array(_sk['f'])
def on_body(X, Y, row, lift):
    o = np.array([0, -4, GROUND - row], float); d = np.array([X, Y + 4, 0], float); d /= np.linalg.norm(d)
    h = np.concatenate([_tri_hits(TV, TF, o, d), _tri_hits(SKV, SKF, o, d)]); return o + d * ((h.max() if len(h) else np.hypot(X, Y + 4)) + lift)
def sheet_kx(v, back):   # 胴の まわりの 方位で 絵の はばを しぼる（±50° で 1、真横で 0.8）。帯の 行と 色の 写し方で 同じ物を 使う
    a = abs(math.degrees(math.atan2(v[0], -(v[1] + 4)))); a = 180 - a if back else a
    return 1 if a <= 50 else max(.8, 1 - .2 * (a - 50) / 40)
nB = 24; bo = len(torso['v']); BELT_OUT, BELT_WT, BELT_WB = set(), set(), set()
for k in range(nB):
    t = 2 * math.pi * (k + .5) / nB; X, Y = math.sin(t) * 50, -4 - math.cos(t) * 50
    c = on_body(X, Y, 396, 0)
    if c[1] < -4: xs_ = sheet_kx(c, False) * c[0]; top, bot = interp([(a, b) for a, b, _ in ROPE_FRONT], xs_), interp([(a, b) for a, _, b in ROPE_FRONT], xs_)
    else: top, bot = ROPE_BACK
    for row, lift in ((top - .5, -2), (top - .5, 2.5), (bot + 1, 2.5), (bot + 1, -2)):
        torso['v'].append(tuple(on_body(X, Y, row, lift)))
for k in range(nB):
    a, b = bo + 4 * k, bo + 4 * ((k + 1) % nB)
    for (p_, q_), S_ in (((0, 1), BELT_WT), ((1, 2), BELT_OUT), ((2, 3), BELT_WB)):
        for f in ([a + p_, a + q_, b + q_], [a + p_, b + q_, b + p_]): torso['f'].append(f); S_.add(len(torso['f']) - 1)
BELT_WALL = BELT_WT | BELT_WB
TVn = np.array(torso['v'], float); b0 = min(BELT_OUT | BELT_WALL)
for fi in range(b0, len(torso['f'])):
    f = torso['f'][fi]; A, B, C = TVn[f]; n = np.cross(B - A, C - A); m = (A + B + C) / 3; out = m - np.array([0, -4, m[2]])
    want = out if fi in BELT_OUT else np.array([0, 0, 1.]) if fi in BELT_WT else np.array([0, 0, -1.])
    if np.dot(n, want) < 0: f[1], f[2] = f[2], f[1]
torso['fixed'].update(range(b0, len(torso['f'])))
torso['solid'].update({j: ROPE_D for j in BELT_WALL})
# 結び目: 正面の絵で 人の左寄り x 300〜325（X 24〜49）、y 389〜411 の かたまり。横の絵で 前へ 8〜10 px 出る
KNOT_X = 36.5
def front_y(X, row, V, F):   # 正面から まっすぐ うしろへ 進む 光線が 面に 当たる Y
    h = _tri_hits(V, F, np.array([X, -300., GROUND - row]), np.array([0, 1., 0])); return -300 + h.min() if len(h) else None
_KY = front_y(KNOT_X, 396, TV, TF)
KNOT = [(388, 6, 2), (392, 11.5, 7), (400, 12.5, 9.5), (407, 10, 8), (412, 5, 3.5)]   # (行, 左右の 半分, 前へ 出る 量)
kr = [ring(KNOT_X, _KY - d / 2 + 1, GROUND - r, hw, hw, d / 2 + 2, d / 2 + 2, 8, 2.2) for r, hw, d in KNOT]
f3 = len(torso['f']); loft_c(torso, kr, [(KNOT_X, _KY + 1, GROUND - r) for r, _, _ in KNOT]); KNOT_F = set(range(f3, len(torso['f'])))

# ---- すそ: 帯の 中（y 392）から 下へ 広がる チュニックの 布（足とは 別の 部品。rig.js が 足に おされた 所だけ 外へ 出す）----
#   正面の絵の はば（半分）: y 406 で ±73.5、418 で ±78、436 で ±83、454 で ±87.5、466 で ±90.5、472 で ±91.5、すそ y 476。うしろの絵も 同じ。
#   横の絵: うしろは 412 で Y 41、436 で 49、454 で 52、472 で 55。前は なわの はしの うしろで、412 で −76、436 で −79、454 で −81、472 で −83。
#   うらは 暗い 1 色（面を 裏返して 足す）、すそは 2.5 px 内へ 折り返して 暗い ふち
SKIRT_IN, SKIRT_LIP = (40, 56, 58), (62, 88, 90)
skirt = part('skirt', 'torso', (0, 0, GROUND - 396))
SK = [ring(0, 0, GROUND - r, hw, hw, f_, b_, 16, 2.2) for r, hw, f_, b_ in SKIRT_TAB]
loft_c(skirt, SK, [(0, 0, GROUND - r) for r, *_ in SKIRT_TAB], cap0=False, cap1=False, col=True)
SKIRT_OUT = len(skirt['f'])
r_, hw_, f_, b_ = SKIRT_TAB[-1]
loft_c(skirt, [SK[-1], ring(0, 0, GROUND - (r_ - 1.5), hw_ - 2.5, hw_ - 2.5, f_ - 2.5, b_ - 2.5, 16, 2.2)], [(0, 0, GROUND - 440.)] * 2, cap0=False, cap1=False, solid={0: SKIRT_LIP})   # すその あつみ（内へ 折る）
inward(skirt, range(SKIRT_OUT, len(skirt['f'])), lambda m: (0, 0, m[2] - 40))   # ふちは 下・内を 向く
skirt['twoside'] = list(range(SKIRT_OUT)); skirt['twoside_solid'] = SKIRT_IN
# なわの はし 2 本: 結び目の 下から すその 前に そって たれる（すその 子。足に おされても 布の 前に のった まま）。
#   正面の絵: 1 本めは x 307 → 300（y 410 → 459）、2 本めは x 318 → 333（y 410 → 452）。はば 9〜10 px
SV = np.array(skirt['v'], float); SF = np.array(skirt['f'][:SKIRT_OUT])
ROPE_ENDS = [[(30, 410), (28, 434), (25.5, 458)], [(45, 410), (49, 430), (53.5, 451)]]
rope = part('rope', 'skirt', (KNOT_X, _KY, GROUND - 410))
for path in ROPE_ENDS:
    spec = []
    for X, r in path:
        Ys = front_y(X, r, SV, SF); spec.append((CXF - X, r, 4.8, 4.2, Ys - 3.6))
    limb_mesh(rope, 1, spec, n=6)
ROPE_PAINT = (294, 404, 344, 466)   # なわの はしが 描かれた 所（正面の絵）
ROPE_COPY = 214   # なわの はしの 絵を 正面の絵の 右の 空き（x 510〜556）に 写して 使う（もとの 所は すその 青緑で うめる）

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
# ---- くつ: はだの 足首と、かかとの 低い くつ（かかと・横の かべ・甲・つま先・底）。見本は おかみ okami/build.py の shoe。人の右足で 測り、左足は 左右を うつす ----
#   3 面図（数は 人の右足。X は 人の左が +、Y は うしろが +）:
#   ・底は y 711〜720 の 平らな 板（横の絵で つま先 Y −82 〜 かかと +29、正面の絵で 内 X −29 〜 外 −95）。
#     つま先は 外へ 開く: 正面の絵の 甲の いちばん 高い 所は X −66〜−58（足首の まん中 −52 より 外）、うしろの絵で つま先が かかとの 外へ はみ出す（X −94）。
#   ・はき口の ふち: かかとの うしろで y 684（横の絵 x 712・うしろの絵 686）、横へ 下がり（Y +18 で 685、+4 で 688）、足首の 前の 横で 690。
#   ・のど（甲を おおう 所の うしろの ふち）は 足首の 前に ぴたりと つく: 横の絵で Y −17 を たてに 690 から 680、上は Y −24 の y 676。
#     正面の絵では、のどの 内がわが X −40 の y 688 まで くぼみ、内の かべの ふちは X −33 の y 682。
#   ・甲の 上の 線（横の絵の 前の りんかく）: Y −31 で 676、−37 で 680、−43 で 684、−50 で 688、−63 で 692、−75 で 696。つま先の 前は たて（Y −82、y 704〜716）。
#   ・はだの 足首: 正面 X −69〜−34（y 660、まん中 −51.5）、横 Y −21〜20（y 664）。
SHOE_IN = (70, 48, 32)       # はき口の ふちの 内がわ（横の絵の かかとの 内の かげ x 700〜712・y 684〜688）
SHOE_SOLE = (100, 78, 56)    # 底（横の絵の 底の 帯 x 650・y 715）
SHOE_OUT = {   # Y: (内の X, 外の X)。くつの 上の 下はし（底の 上）の りんかく
    26: (-36, -69), 8: (-30, -75), -8: (-29, -81), -17: (-29, -85), -35: (-30, -90), -52: (-35, -95), -66: (-45, -94), -78: (-57, -88)}
VAMP = {   # Y: (外の かべの 上, 外寄りの 点 (X, y), 尾根 (X, y), 内寄りの 点 (X, y), 内の かべの 上)。甲の 断面（正面の絵の 甲の 上の 線・横の絵の 前の りんかく）
    -35: (698, (-80, 688), (-63, 679), (-45, 681), 688),
    -52: (702, (-84, 694), (-66, 688), (-50, 690), 696),
    -66: (705, (-84, 698), (-70, 693), (-57, 695), 701),
    -78: (707, (-80, 701), (-73, 698), (-66, 699), 704)}
SOLE_R = [(-52.5, 29.7), (-35.3, 26), (-29.3, 8), (-28.3, -8), (-28.3, -17), (-29.3, -35), (-34.3, -52), (-44.3, -66), (-56.3, -78),
          (-64, -82.7), (-80, -82.7), (-88.7, -78), (-94.7, -66), (-95.7, -52), (-90.7, -35), (-85.7, -17), (-81.7, -8), (-75.7, 8), (-69.7, 26)]   # 底の りんかく（X, Y）。上の りんかくより 0.7 px 外
ANKLE = [   # (行, X 中心, 外の 半分, 内の 半分, 前の Y, うしろの Y)。はだの 足首（くつの 中で とじる）。前は のどの 下で 少し うしろへ
    (664, -51.5, 17.5, 17.5, -21, 20), (678, -52, 19, 18.5, -21.5, 21.5), (688, -52.5, 18, 19, -16, 21.5), (698, -53, 16, 18, -13, 20)]
def shoe(P, sign):
    """くつの 上は、Y を 一定に した 輪（7 点: 底の中・外の かべの 上・上の 3 点・内の かべの 上・底の中）を かかとから つま先へ つなぐ。
    はき口の 輪の 上の 3 点は、ふちの 内がわ（暗い 1 色の 細い 帯）と、足首の 中（かくれる）。のどの 輪から 前は 甲の 断面"""
    mx = lambda X: -sign * X
    rings, cens = [], []
    def add(pts, cen): rings.append([(mx(X), Y, GROUND - r) for X, Y, r in pts]); cens.append((mx(cen[0]), cen[1], GROUND - cen[2]))
    xi, xo = SHOE_OUT[26]   # かかとの うしろ: 上の 5 点を ふちの 線（y 684）に ならべる（うしろの かべは ふたで 作る）
    add([(xo, 26, 714), (xo, 26, 684), (xo + 4, 27.3, 684), (-52.5, 28, 684), (xi - 4, 27.3, 684), (xi, 26, 684), (xi, 26, 714)], (-52.5, 26, 704))
    for Y, rim in ((8, 686.5), (-8, 689)):   # 足首の 横・足首の 前の 横: ふちの 内がわは 2 px 内・2.5 px 下、まん中は 足首の 中
        xi, xo = SHOE_OUT[Y]
        add([(xo, Y, 714), (xo, Y, rim), (xo + 2, Y, rim + 2.5), ((xi + xo) / 2, Y, rim + 1), (xi - 2, Y, rim + 2.5), (xi, Y, rim), (xi, Y, 714)], ((xi + xo) / 2, Y, 704))
    # のど: 横は Y −17 を たてに ふち 690 から 甲の 上へ、まん中は 足首の 前の 面の すぐ 前（Y −23、y 677）。内は 正面の絵の くぼみ（X −40、y 688）
    xi, xo = SHOE_OUT[-17]
    add([(xo, -17, 714), (xo, -17, 690), (-72, -19, 681), (-58, -23, 677), (-40, -18.5, 687), (xi, -17, 684), (xi, -17, 714)], (-57, -17, 704))
    for Y, (ow, a, b, c, iw) in VAMP.items():   # 甲と つま先
        xi, xo = SHOE_OUT[Y]
        add([(xo, Y, 714), (xo, Y, ow), (a[0], Y, a[1]), (b[0], Y, b[1]), (c[0], Y, c[1]), (xi, Y, iw), (xi, Y, 714)], (b[0], Y, 706))
    f0 = len(P['f']); n = 7
    loft_c(P, rings, cens, col=True)
    #   色の 向きを そろえる 縦の 列は、はき口の 帯ごとと、甲・つま先で 分ける（おかみで 甲に 暗い 三角が 出た）
    for i in range(4):
        gs = {k: new_group() for k in range(n)}
        for k in range(n): P['grp'][f0 + i * 2 * n + 2 * k] = P['grp'][f0 + i * 2 * n + 2 * k + 1] = gs[k]
    nV = len(P['v']); P['v'][nV - 2] = (mx(-52.5), 28.5, GROUND - 699); P['v'][nV - 1] = (mx(-73), -82, GROUND - 707)   # ふたの 中心: かかとの うしろ・つま先の 前
    def sol(i, ks):
        for k in ks: P.setdefault('solid', {}).update({f0 + i * 2 * n + 2 * k: SHOE_IN, f0 + i * 2 * n + 2 * k + 1: SHOE_IN})
    sol(0, range(1, 5)); sol(1, (1, 4)); sol(2, (1, 4))
    o = P['oref']   # ふちの 内がわの 帯は 上と 足の まん中へ 向ける（輪の 断面の くぼみ）
    for i in (0, 1, 2):
        for k, kr in ((1, 1), (4, 5)):
            rim = (np.array(rings[i][kr], float) + np.array(rings[i + 1][kr], float)) / 2; cen = (np.array(cens[i], float) + np.array(cens[i + 1], float)) / 2
            ref = rim + np.array([30 * np.sign(rim[0] - cen[0]), 0, -30])
            for j in (0, 1): o[f0 + i * 2 * n + 2 * k + j] = ref
    top = [(mx(X), Y, GROUND - 711) for X, Y in SOLE_R]; bot = [(mx(X), Y, GROUND - 720) for X, Y in SOLE_R]   # 底: 平らな 板
    loft_c(P, [top, bot], [(mx(-62), -26, GROUND - 705), (mx(-62), -26, GROUND - 727)], solid={'cap': SHOE_SOLE})   # 底の かべは 3 面図の 底の 帯（上の 暗い 線と 明るい 茶）を 写す
# 半ズボン: 正面の絵（人の右）y 502 で x 192〜274（また で 2 本に 分かれる）、526 で 190〜270、556 で 184〜266、580 で 187〜264、すそ y 585。
#   横の絵（2 本 かさなる）: 484 で Y −65〜35、502 で −62〜31、526 で −59〜29、556 で −57〜30、574 で −54〜33、580 で −52〜28。
#   上は すその 中（y 446、胴の 腰の 中）から。また（y 500）より 上は 内の はしを まん中より 少し 先へ（すその 下に すきまが 見えた）
#   すその 中の 段（446・466）は 前後を 細く（ももの 前の 角が すそを つきぬけ、すその 横に 半ズボンの 茶が 出た）
SHORTS = [(446, 44, 29, -15, 31), (466, 44, 36, -15, 36), (484, 43, 43.5, -15, 50), (502, 43, 42.5, -15.5, 46.5), (526, 46, 40, -15, 44),
          (556, 51, 41, -13.5, 43.5), (574, 51, 40, -10.5, 43.5), (584, 50.5, 38.5, -12, 40.5)]   # (行, X の 中心（人の右）, 左右の 半分, Y の 中心, 前後の 半分)
ANKLE_LOW = {}   # 足首の いちばん 下の 帯の 面（色は 横の絵を 写す）
SHIN_SKIN = {}   # すねと 足首の はだの 面
def ankle_rings(sign):
    return [ring(-sign * cx, (yf + yb) / 2, GROUND - r, ro if sign < 0 else ri, ri if sign < 0 else ro, (yb - yf) / 2, (yb - yf) / 2, 8, 2.4)
            for r, cx, ro, ri, yf, yb in ANKLE]
for sign, nm in ((-1, 'R'), (1, 'L')):
    hx = sign * abs(LEG_X[0] - CXF); kx = sign * abs(LEG_X[1] - CXF)
    th = part('thigh' + nm, 'root', (hx, 0, GROUND - HIP))
    TS = [ring(sign * cx, yc, GROUND - r, hw, hw, yh, yh, 12, 2.3) for r, cx, hw, yc, yh in SHORTS]   # cx は 正の 数（人の右は sign −1 で −）
    r_, cx_, hw_, yc_, yh_ = SHORTS[-1]
    TS += [ring(sign * cx_, yc_, GROUND - (r_ + 1), hw_ - 2.5, hw_ - 2.5, yh_ - 2.5, yh_ - 2.5, 12, 2.3),
           ring(sign * cx_, yc_, GROUND - (r_ - 10), hw_ - 3.5, hw_ - 3.5, yh_ - 3.5, yh_ - 3.5, 12, 2.3)]   # すその あつみ・うら
    loft_c(th, TS, [(sign * cx, yc, GROUND - r) for r, cx, hw, yc, yh in SHORTS] + [(sign * cx_, yc_, GROUND - 560.)] * 2, cap0=True, cap1=True)
    nT = len(th['f']); HEM_IN = range(nT - 12 * 2 * 2 - 12, nT)
    inward(th, HEM_IN, lambda m, c=(sign * cx_, yc_): (c[0], c[1], m[2]))
    th.setdefault('solid', {}).update({j: SHORTS_IN for j in HEM_IN})
    th['twoside'] = list(range(4 * 24, 7 * 24)); th['twoside_solid'] = SHORTS_IN   # すその 上 3 段（526〜584）の うらも 暗い 布
    #   （ももを 上げて うしろ 下から 見ると、すその 口から 管の 中を 通して うしろの 景色が 見えた）
    sh = part('shin' + nm, 'thigh' + nm, (kx, 0, GROUND - KNEE))
    # ひざの 上は 半ズボンの 中で 丸い ドーム（行 574〜589）。ひざを 曲げると すねの 上が すその 口の 外へ 回って 出る。平たい ふたの 輪だと
    #   走って ひざを 上げた とき 管の 切り口の ように 見えた。ドームなら 回っても 丸い ひざに 見える。色は すその 下の はだの 行から（下の pre）
    RS = [ring(sign * 48.5, -3.5, GROUND - r, a, a, b, b, 8, 2.4) for r, a, b in ((574, 6, 6.5), (578, 14, 15.5), (583, 19.5, 21.5), (589, 21.5, 23.5))] \
        + leg_rings(sign, rows(KNEE, 648, 4)) + ankle_rings(sign)
    fa0 = len(sh['f']); loft_c(sh, RS, [tuple(np.mean(r, 0)) for r in RS])   # 面の 向きは 輪の 中心から 外（部品の 点の 平均は くつで 前へ ずれる）
    kk = len(RS[0]); ANKLE_LOW['shin' + nm] = set(range(fa0 + (len(RS) - 2) * 2 * kk, fa0 + (len(RS) - 1) * 2 * kk))
    SHIN_SKIN['shin' + nm] = range(fa0, len(sh['f']))
    shoe(sh, sign)
    for P in (th, sh): P['noview'] = {'left'} if sign < 0 else {'right'}   # 足の 内がわは 横の絵には ない（そこには 手前の 足が 描いてある）

# ---- うで: 半そで（口の 開いた 筒）＋ 上うで・前うで・手・親指（正面と 横の絵の 両方から 読んだ 輪。見本は おかみ okami/build.py の FORE・HAND・sleeve）----
# 正面の絵（人の右）: うでの 軸は そで口の 下から 手首まで ほぼ まっすぐ（列の まん中 148 @350 → 130 @380 → 112 @400）。
#   軸に 直角の はばの 半分は 22（350）・21（370）・19（385）・14.5（手首 407）。手首は 正面の はばが いちばん 細い 行。
#   手: 指の かたまりは x 66〜87（y 450〜470）、指先 (75,478)。親指は 体がわに はなれて x 101〜116（y 440〜455、先 y 457）。
# 横の絵（人の左。Y = x − 688）: うでは 前へ 下がる。まん中 Y 2.5（320）→ 0.5（350）→ −5（370）→ −12（390）→ −18.5（405）、前後の 半分 21〜17.5。
#   手は 前後に 長い（Y −52〜−5、450）。親指は 手の 前（Y −60〜−52、y 420〜452）。指先は うしろが 高い（470 で Y −54〜−19）。
UPPER = [   # (x, y, 左右の 半分, 前後の 半分, 前後の 中心 Y)。上は そでの 中
    (166, 318, 19, 17, 3),
    (155, 338, 22, 20.5, 1.5),
    (146, 355, 22, 21.5, 0),      # ひじ（前うでの 1 つめの 輪が 中に 入る）
]
FORE = [
    (148, 351, 21.5, 21, .5),     # ひじ（上うでの 中）
    (137, 368, 21, 21, -4),
    (125, 386, 19, 19.5, -10),
    (113, 398, 16.5, 18, -14),
    (105, 407, 14.5, 17.5, -18.5),   # 手首（手の 1 つめの 輪が 中に 入る）
]
HAND = [
    (106, 404, 13.5, 16.5, -17),  # 手首（前うでの 中）
    (97, 418, 16, 23, -26),       # 手の 甲（正面 x 79〜115、横 Y −49〜−3）
    (87, 432, 15, 25.5, -28.5),   # 指の つけ根（正面 x 71〜103、横 Y −54〜−3）
    (78, 448, 10, 23.5, -28.5),   # 指（正面 x 67〜88、横 Y −52〜−5）
    (76, 462, 9.5, 21, -31),      # （正面 x 66〜87、横 Y −53〜−10）
    (75, 472, 7.5, 16, -36),      # （正面 x 68〜87、横 Y −54〜−19）
    (75, 478, 4, 9, -34),         # 指先。とがらせず 平らに 閉じる
]
THUMB = [(110, 420, 6.5, 7, -36), (110, 434, 7, 6.5, -46), (109, 446, 6.5, 5.5, -53), (109, 455, 4.5, 4, -55)]   # 根もとは 手の 中。先は 太いまま
# 半そで: 正面の絵で そでの 外の ふちは 肩の 線の 続き（(192,250) → (144,305) の まっすぐな 線）。そで口は その 線に 直角で
#   (144,305)〜(192,346)、はば 63（半分 31.5）。内の ふちは そで口の 内の 角 (192,346) から 外の ふちと 平行に 上がり、胴に かくれる。
#   横の絵では そで口は だ円に 見え（上 y 306・前 x 659・うしろ x 722 → Y −29〜34、まん中 2.5）、うでは 前後に かたむかない。
#   そで口の 中は 暗い 青緑（横の絵 x 664・y 328）
SLV_S, SLV_C = (214., 273.), (168., 325.5)
SLV_LO, SLV_LI = ((192., 250.), (144., 305.)), ((221., 313.), (192., 346.))
SLV_T = [(0, 24), (.25, 28), (.55, 31), (.8, 31.5), (1., 31.5)]   # (肩から そで口への 割合, 前後の 半分)
SLV_YC, SLV_TILT = 2.5, 0
SLEEVE_IN = (42, 58, 60)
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
        if j >= f0 + (m - 1) * 2 * n + n: o[j] = np.array(cens[-1], float) - dd * 20   # そでの うらの おくの ふた: そで口の ほうへ 向ける
    P.setdefault('solid', {}).update({j: SLEEVE_IN for j in inner})
    return set(range(f0, len(P['f'])))
SLEEVE_F = {}
for nm, sg in (('R', -1), ('L', 1)):
    s, e, w = (S, E, W) if nm == 'R' else (mirror(S), mirror(E), mirror(W))
    YS, YE, YW, YT = ARM_Y
    ua = part('upper' + nm, 'torso', (s[0] - CXF, YS, GROUND - s[1]))
    SLEEVE_F[nm] = sleeve(ua, sg); limb_mesh(ua, sg, UPPER)
    fa = part('fore' + nm, 'upper' + nm, (e[0] - CXF, YE, GROUND - e[1]))
    limb_mesh(fa, sg, FORE)
    hd = part('hand' + nm, 'fore' + nm, (w[0] - CXF, YW, GROUND - w[1]))
    limb_mesh(hd, sg, HAND); limb_mesh(hd, sg, THUMB, n=6)
    for P in (ua, fa, hd): P['noview'] = {'left'} if sg < 0 else {'right'}   # 体の むこうの うでは 横の絵には 描いてない

# ---- 色の 決まり ----
# 正面の絵で ほおの 横（あごの 角の 外）に 描かれた 髪の 細い 房（x 221〜232・314〜326、y 184〜212）。房は 髪の 段で 形に するので、絵は まわりの はだで うめる
#   （残すと、あごの 横の 面が 房の 黒を 拾い、ほおに こげ茶の しみが 出た）。箱の 中の 白い 背景も うめる（はだと 白が まざって うすく ならない ように）
LOCK_PAINT = [(212, 180, 240, 214), (308, 180, 340, 214)]
TRIM_PAINT = [(218, 228, 336, 306), (628, 228, 722, 266), (1006, 224, 1130, 254),   # えりの 帯が 描かれた 所（正面・横・うしろ）
              (176, 228, 218, 262), (336, 228, 378, 262), (960, 228, 1006, 262), (1130, 228, 1176, 262),   # 肩の 上の 白い 背景（肩の 上の 面が 拾う）
              (612, 262, 660, 306)]   # 横の 絵で 胸の 前の ふちへ 下りる 帯（正面の 肩の 前の 面が 横の 絵を 拾い、白い 点に なった）
ARM_BLEED, ARM_SEED, ARM_BLEED_Y0 = (600, 300, 740, 486), (690, 350), 334   # 横の絵で うでが 胴の 前に ある 箱・うでの 中の 点・のばす 行の 上（そで口の 暗い ふちは 残す）
HAIR_UNDER = (52, 36, 26)   # 髪の うら（前がみの 房の すきまの 影 正面 x 252・y 112、えりあしの 毛先の 下 うしろ x 1050〜1080・y 210）
class TakeRules(Rules):
    def special(self, F, R):
        if F.nm == 'head' and F.fi in F.P.get('under', ()):   # 髪の うら: こげ茶 1 色
            F.xs = [self.under_uv[0]] * 3; F.ys = [self.under_uv[1]] * 3; return True
        return False
    def prep(self, R):
        self.under_uv = R.add_swatch(HAIR_UNDER)
        t = R.tex
        # なわの はし: 絵を 空きへ 写して なわの 形が 使い、もとの 所は すその 青緑で うめる（すその 面が なわを 拾うと、形の なわの 横に 絵の なわが ずれて 出る）
        x0, y0, x1, y1 = ROPE_PAINT; t[y0:y1, x0 + ROPE_COPY:x1 + ROPE_COPY] = t[y0:y1, x0:x1].copy()
        sub = t[y0:y1, x0:x1].astype(int); m = ((sub[..., 0] - sub[..., 2] > 25) & (sub[..., 0] > 110)) | ((sub[..., 0] > sub[..., 2] + 8) & (sub.mean(-1) < 110))
        m[:411 - y0] = False   # 結び目（y 411 より 上）は 残す（形の 結び目が 写す）
        for _ in range(2): m = m | np.roll(m, 1, 0) | np.roll(m, -1, 0) | np.roll(m, 1, 1) | np.roll(m, -1, 1)
        m[:411 - y0] = False
        mask = np.zeros(t.shape[:2], bool); mask[y0:y1, x0:x1] = m
        diffuse(t, ~mask, 120, ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, -1), (1, -1), (-1, 1)))
        L = t.mean(-1); mask = np.zeros(L.shape, bool)
        for x0, y0, x1, y1 in LOCK_PAINT:
            sub = L[y0:y1, x0:x1]; m = (sub < 150) | (sub > 225)
            for _ in range(2): m = m | np.roll(m, 1, 0) | np.roll(m, -1, 0) | np.roll(m, 1, 1) | np.roll(m, -1, 1)   # ふちの にじみも
            mask[y0:y1, x0:x1] = m
        diffuse(t, ~mask, 120, ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, -1), (1, -1), (-1, 1)))
        R.HAIRM[mask] = False
        # えりの クリームの 帯（と その ふちの こい 線）は 形で 作ったので、絵の 帯は まわりの 青緑・はだで うめる
        #   （残すと、肩の 上の 面が 帯の はしを 拾い、正面から クリームの すじに なった）
        ti = t.astype(int); rb = ti[..., 0] - ti[..., 2]
        #   帯・白い 背景・はだ（首）を 全部 うめ、青緑だけから うめる（はだを 残すと、うめた 所に 首の はだ色が 広がり、肩に はだ色の 三角が 出た）。
        #   首・えりぐりの 内・のどは 1 色なので 絵は いらない。V の 切れこみの はだだけ 残す
        cream = (rb > 10) & (ti[..., 0] > 105) & (ti[..., 1] > 90) | (ti.min(-1) > 225)
        cream[256:292, 266:287] = False
        mask = np.zeros(cream.shape, bool)
        for x0, y0, x1, y1 in TRIM_PAINT: mask[y0:y1, x0:x1] = cream[y0:y1, x0:x1]
        for _ in range(2): mask = mask | np.roll(mask, 1, 0) | np.roll(mask, -1, 0) | np.roll(mask, 1, 1) | np.roll(mask, -1, 1)
        box = np.zeros(cream.shape, bool)
        for x0, y0, x1, y1 in TRIM_PAINT: box[y0:y1, x0:x1] = True
        mask &= box
        diffuse(t, ~mask, 120, ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, -1), (1, -1), (-1, 1)))
        # 横の絵の うで（上うで・前うで・手）は 胴の 前に あり、ふちの まわりは 白い 背景で なく 胴の 青緑。うでの ふちの 面が それを 拾い、
        #   上うでと 手の 甲に 青緑の すじが 出たので、うでの はだを 行ごとに 左右へ 4 px のばす（指の あいだの 線は 残す）
        x0, y0, x1, y1 = ARM_BLEED; sub = t[y0:y1, x0:x1]; si = sub.astype(int)
        sk = (si[..., 0] > 165) & (si[..., 0] - si[..., 2] > 30) & (si[..., 1] > 115) & (si[..., 0] < 252)
        comp = np.zeros(sk.shape, bool); comp[ARM_SEED[1] - y0, ARM_SEED[0] - x0] = True
        for _ in range(400):   # 種から つながった はだ だけ（帯の なわの 明るい 所を 入れない）
            g = comp | np.roll(comp, 1, 0) | np.roll(comp, -1, 0) | np.roll(comp, 1, 1) | np.roll(comp, -1, 1); g &= sk
            if (g == comp).all(): break
            comp = g
        for yy in range(ARM_BLEED_Y0 - y0, y1 - y0):
            cs = np.nonzero(comp[yy])[0]
            if len(cs) < 4: continue
            l, r = cs.min(), cs.max()
            sub[yy, max(l - 4, 0):l + 1] = sub[yy, l + 1]; sub[yy, r:r + 5] = sub[yy, r - 1]
        for yy in range(440 - y0, y1 - y0):   # 指の あいだの すきま（うしろの 服の 青緑が 見えている）は、となりの はだを 暗くした 影の 線に する
            cs = np.nonzero(comp[yy])[0]
            if len(cs) < 4: continue
            for xx in range(cs.min() + 1, cs.max()):
                if not comp[yy, xx]:
                    a = cs[cs < xx].max(); b = cs[cs > xx].min()
                    sub[yy, xx] = (sub[yy, a].astype(float) + sub[yy, b]) / 2 * .72
        for xx in range(sub.shape[1]):   # 指先は 下へも 4 px（指先の ふたが 下の 服の 色を 拾い、横から 指先に 暗い 点が 出た）
            rs = np.nonzero(comp[:, xx])[0]
            if len(rs) and rs.max() + y0 >= 462: r = rs.max(); sub[r:r + 5, xx] = sub[r - 1, xx]
    def pre(self, F, R):
        if F.nm == 'rope':   # なわの はし: 空きへ 写した 正面の絵
            F.vn, F.xs = 'front', [CXF + v[0] + ROPE_COPY for v in F.V]; F.ys = [GROUND - v[2] for v in F.V]; F.cos = 1; return
        if F.nm == 'torso' and F.fi in KNOT_F:
            F.vn, F.xs = 'front', [CXF + v[0] for v in F.V]; F.ys = [GROUND - v[2] for v in F.V]; F.cos = 1; return
        if (F.nm == 'torso' and (F.fi in TORSO_BODY or F.fi in BELT_OUT) and F.P.get('solid', {}).get(F.fi) is None) or (F.nm == 'skirt' and F.fi < SKIRT_OUT):
            # 胴・帯・すそは、胴の まわりの 方位で 前半分は 正面の絵、うしろ半分は うしろの絵（見本の げんじい）。横の絵は うで・手が 胴の 前に
            #   あるので 使わない（胴の 横に はだの すじが 出た）。横へ 回る 所は はばを 点ごとの 方位で しぼって 写す（±50° で 1、真横で 0.8）
            b_ = 0 if F.nm == 'skirt' else b0 if F.fi in BELT_OUT else TORSO_BODY.start; q = b_ + (F.fi - b_) // 2 * 2   # 前か うしろかは 四角（2 つの 三角形）の 中心で 決める（三角形ごとだと 横で 前と うしろの 絵が 1 つおきに なり、
            #   うでの うしろの すそに 暗い のこぎりの 歯が ならんだ）
            m = np.array(F.P['v'], float)[F.P['f'][q] + F.P['f'][q + 1]].mean(0)
            kx = sheet_kx
            if m[1] < -4: F.vn, F.xs = 'front', [CXF + kx(v, False) * v[0] for v in F.V]
            else: F.vn, F.xs = 'back', [CXB - kx(v, True) * v[0] for v in F.V]
            F.ys = [GROUND - v[2] for v in F.V]; F.cos = 1; return
        if F.nm in ('thighR', 'thighL') and F.P.get('solid', {}).get(F.fi) is None:
            # 半ズボン: 足の 軸の まわりの 方位で 前 ±50°・うしろ ±50°・外の 横。内がわ（横の絵に ない）は 前・うしろの絵を 足の 中心から はば 85 % で
            sg = 1 if F.nm[-1] == 'L' else -1; m = F.V.mean(0); row = GROUND - m[2]
            cx = sg * interp([(q[0], q[1]) for q in SHORTS], row); cy = interp([(q[0], q[3]) for q in SHORTS], row)
            az = math.degrees(math.atan2((m[0] - cx) * sg, -(m[1] - cy)))
            if abs(az) <= 50: F.vn, F.xs = 'front', [CXF + v[0] for v in F.V]
            elif abs(az) >= 130: F.vn, F.xs = 'back', [CXB - v[0] for v in F.V]
            elif az > 0:   # 外の 横。横の絵で 手が かさなる 所（x 684 より 前・行 481 まで）は、手の 下の 半ズボンの 行から 取る
                #   （すその 角の 下から 見える ももの 上に、指の すじの ある はだ色が 出た）
                F.vn, F.xs = ('left' if sg > 0 else 'right'), [CXS + v[1] for v in F.V]
                F.ys = [max(GROUND - v[2], 484) if x < 686 else GROUND - v[2] for x, v in zip(F.xs, F.V)]; F.cos = 1; return
            elif m[1] < cy: F.vn, F.xs = 'front', [CXF + cx + .85 * (v[0] - cx) for v in F.V]
            else: F.vn, F.xs = 'back', [CXB - cx - .85 * (v[0] - cx) for v in F.V]
            F.ys = [GROUND - v[2] for v in F.V]; F.cos = 1; return
        if F.fi in ANKLE_LOW.get(F.nm, ()) and abs(F.n[0]) > .5: F.sol = 'side'; return   # 足首の いちばん 下の 横向きの 面（正面の絵の その 高さは くつの 革）
        if F.fi in SHIN_SKIN.get(F.nm, ()):
            # すねの はだ: 面の 向きの 方位で 絵を 分ける（点数で えらぶと、正面と 横の絵が まだらに 入り、明るい 四角が ならんだ）
            n = F.n; sg = 1 if F.nm[-1] == 'L' else -1
            if abs(n[0]) >= abs(n[1]) and n[0] * sg > 0: F.vn, F.xs = ('left' if sg > 0 else 'right'), [CXS + v[1] for v in F.V]
            elif n[1] < 0: F.vn, F.xs = 'front', [CXF + v[0] for v in F.V]
            else: F.vn, F.xs = 'back', [CXB - v[0] for v in F.V]
            F.ys = [max(GROUND - v[2], 589) for v in F.V]; F.cos = 1; return   # ひざの ドーム（すその 中）は すその 下の はだの 行から
        if F.nm in ('upperR', 'upperL') and F.fi in SLEEVE_F[F.nm[-1]] and F.fi not in F.P.get('solid', {}):
            # そでの 外: 面の 向きの 方位で 絵を 分ける（前より 横を 向く 面は 横の絵）。点数で えらぶと、肩の 上の 上・うしろを 向く 面が
            #   うしろの絵と 横の絵に 1 つおきに 分かれ、横から 明るい 縦の すじが ならんだ
            #   体を 向く 内がわの 面は 横の絵に しない（横の絵の その 所は 手前の うでの はだ。わきの 下に はだ色が 出た）
            n = F.n; sg = 1 if F.nm[-1] == 'L' else -1
            if abs(n[0]) >= abs(n[1]) and n[0] * sg > 0: F.vn, F.xs = ('left' if n[0] > 0 else 'right'), [CXS + v[1] for v in F.V]
            elif n[1] < 0: F.vn, F.xs = 'front', [CXF + v[0] for v in F.V]
            else: F.vn, F.xs = 'back', [CXB - v[0] for v in F.V]
            F.ys = [GROUND - v[2] for v in F.V]; F.cos = 1; return
        if F.nm != 'head' or F.fi not in HEAD_LOFT: return
        sol = head_solid(F.fi)
        if sol is JAW_UNDER and F.n[2] > -.45: sol = NECK_S   # あごの 線の うしろでも 横を 向く 面は 首の 横（影の 色だと 3/4 から あごに 太い 帯が 出た）
        if sol is not None: F.sol = sol; return
        # はだの 面は 頭の まわりの 方位で 絵を 分ける（前 ±50°・うしろ ±50°・横）。点数で えらぶと、ほおの 面が 1 つおきに
        #   正面の絵と 横の絵に 分かれ、明るさの ちがう 三角が まだらに ならんだ（あごの 横に こげ茶の しみの ように 見えた）
        #   口より 下（y 204 から）は 面の 向きで 分ける（前より 横を 向く 面は 横の絵）。あごの線の 下の 面を 方位で 正面の絵に すると、
        #   正面の絵の あごの りんかく（白い 背景と まじる 所）を 写し、横から あごが まだらに なった
        m = F.V.mean(0); az = math.degrees(math.atan2(m[0], -(m[1] + 4)))
        if GROUND - m[2] >= 204: az = 0 if -F.n[1] >= abs(F.n[0]) else 90 * np.sign(m[0])
        if abs(az) <= 50: F.vn, F.xs = 'front', [CXF + v[0] for v in F.V]
        elif abs(az) >= 130: F.vn, F.xs = 'back', [CXB - v[0] for v in F.V]
        else: F.vn, F.xs = ('left' if m[0] > 0 else 'right'), [CXS + v[1] for v in F.V]
        F.ys = [GROUND - v[2] for v in F.V]; F.cos = 1

finish(TakeRules())
