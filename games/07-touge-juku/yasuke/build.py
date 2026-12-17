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


# ---- 頭: はだの頭（顔・あご・首）＋ 鼻・耳（髪・はちまき・まげは 次の 段。見本は ごへい gohei/build.py・たけ take/build.py の 頭）----
# 顔は 輪の はばからは 作らず、3 面図の 陰影の 面の切りかわりを 読んで 点を 置く（.claude/skills/lowpoly-model/reference/face-hair.md）。
#   正面の絵（顔の 中心 x 276。目の 中心 249・302、鼻 268〜284、小鼻 ±12）:
#     はちまき y 90〜117（はば ±67）、まゆ y 130〜137、目 y 144〜153、鼻先 y 172〜179、口 y 192、あご先の 下 y 217。
#     顔の はば（中心から。行ごとの りんかく）: y 130〜138 で ±51（その 外は もみあげの 髪）、178 で ±50、186 で ±48、194 で ±46、198 で ±43、
#     202 で ±39、206 で ±34、210 で ±29、214 で ±21、217 で ±11（ごへいより あごが 角ばって 広い）。耳は 外の はし ±73（y 142〜174）、y 138〜184。
#     首は y 222 で ±29（その 下は えりの 中）。
#   横の絵（Y = x − 682）: おでこ −75（y 124〜132、はちまきの 下）・まゆの 骨 −77（y 136）・目の 所 −73（y 148〜152）→ 鼻先 −83（y 172）→
#     鼻の 下 −74（y 180）。上くちびる −73（y 188）・口 −71（y 192）・あご −66（y 204〜212）→ あご先の 下 y 216.5（Y −60〜−45 で ほぼ 水平）。
#     首の 前 −31（y 218〜228）、うなじ 27（髪の 下。えりあしの 毛先が Y 28・y 196 なので、はだの うしろは 177 で 38、188 で 31 に しぼる）。耳は Y −7〜15、y 138〜184。
#   あごの線（3D）は 正面の はばと 横の 影の すじ（あごの 角 Y −18・y 198 から あご先へ）を 合わせた:
#     (X 43, Y −18, y 198) → (34, −40, 206) → (28, −50, 211) → (20, −56, 215) → あご先 (11, −60, 216.5)。
#   段ごとに、あごの線の 点（198 は 6、206 は 4、211 は 4、215 は 3）より 前は 顔の 面、うしろは あごの下・首へ すぼめる（ごへいと 同じ 作り）。
head = part('head', 'torso', (0, -4, GROUND - NECK))
FACE_C = 0      # 顔の 中心の ずれ（正面の絵。鼻と 目の 中心は x 276 で 体と 同じ）
FACE_L = 1.0
def skull_row(W, F, B):   # 髪と はちまきの 下に かくれる 段
    return [(0, -F), (.28 * W, -.98 * F), (.52 * W, -.92 * F), (.72 * W, -.8 * F), (.86 * W, -.62 * F), (.95 * W, -.42 * F), (W, -.18 * F),
            (W, .05 * B), (.98 * W, .25 * B), (.9 * W, .5 * B), (.55 * W, .85 * B), (0, B)]
# 首: 正面で ±30、横で のど Y −31・うなじ 27（横の絵で えりあしの 毛先 Y 28・y 196 の 内）
NECK_G = [(0, -31), (11, -30), (20, -27), (26, -21), (29.5, -13), (31, -4), (31, 6), (30, 13), (27, 19), (20, 24), (10, 26.5), (0, 27)]
NECK_G2 = [(0, -36), (11, -35), (20, -31.5), (26, -25), (30, -16), (32, -6), (32.5, 5), (32, 14), (29, 21), (22, 27), (11, 30), (0, 31)]
NECK_B = [(0, -45), (12, -44), (22, -40), (28, -33), (32, -24), (34, -12), (35, 0), (35, 12), (33, 21), (28, 29), (14, 33), (0, 34)]   # 胸へ ひろがる 付け根（えりの 段で 直す）
# 1 段 12 点（半分）: 0 前の まん中、1〜3 顔の面、4 顔の ふち、5〜6 こめかみ・ほおの横、7〜8 耳の つけ根（前・うしろ）、9 耳の うしろ、10 うしろの横、11 うしろの まん中
SKIN_ROWS = [   # (絵の行 y, 半分の点, 顔の段か)
    (68, skull_row(22, 30, 26), 0), (78, skull_row(40, 54, 42), 0), (90, skull_row(50, 68, 50), 0), (101, skull_row(53, 72, 53), 0),
    (112, [(0, -73), (16, -71.5), (31, -65.5), (42, -55), (49, -42), (53, -28), (54, -12), (54, 0), (54, 17), (52, 33), (35, 48), (0, 53)], 1),   # おでこの 上（はちまきの 下）
    (122, [(0, -75), (16, -73.5), (31, -67.5), (42, -56), (49, -43), (53, -29), (54, -13), (54, -1), (54, 17), (52, 34), (35, 49), (0, 54)], 1),
    (132, [(0, -76.5), (16, -75.5), (31, -69.5), (43, -57), (50, -43), (53, -28), (54, -13), (54, -1), (54, 17), (52, 33), (34, 48), (0, 53)], 1),   # まゆの 骨
    (142, [(0, -75), (16, -71.5), (31, -67), (43, -55), (50, -41), (53, -27), (54, -12), (54, -1), (53, 17), (51, 32), (34, 47), (0, 52)], 1),   # 目の 上（まゆの 骨より 3.5 px 奥）
    (152, [(0, -73.5), (16, -70.5), (31, -66), (43, -54.5), (50, -40), (53, -26), (53.5, -11), (53.5, -1), (53, 17), (50, 31), (33, 46), (0, 51)], 1),   # 目
    (164, [(0, -74), (16, -72.5), (31, -68), (43, -56), (49, -41), (52, -26), (53, -11), (53, -1), (51, 15), (47, 28), (31, 41), (0, 45)], 1),   # ほお骨（目の 下で 前へ 張る）
    (177, [(0, -74), (16, -72), (30, -65.5), (42, -53), (48, -39), (50.5, -25), (51, -11), (50.5, -1), (47, 12), (42, 23), (28, 34), (0, 38)], 1),   # 鼻の 下・耳たぶ
    (188, [(0, -73), (16, -70.5), (29, -64), (40, -52.5), (46, -40), (48, -27), (48, -14), (45, -3), (39, 8), (35, 17), (25, 27), (0, 31)], 1),   # 上くちびる（ほおは まだ 広い）
    (198, [(0, -69), (14, -67), (26, -61), (35, -51), (40.5, -40), (43, -28), (43, -18), (37, -7), (33, 5), (31, 15), (24, 23), (0, 27)], 1),   # 口の 下（6 が あごの 角）
    (206, [(0, -66), (12, -65), (23, -60), (30, -51), (34, -40), (33, -29), (32, -18), (32, -6), (32, 6), (31, 15), (24, 22), (0, 26)], 1),   # 4 が あごの線
    (211, [(0, -65.5), (10, -64.5), (18, -60.5), (24, -55), (28, -50), (30, -37), (31, -24), (32, -11), (32, 3), (31, 15), (24, 22), (0, 26)], 1),   # 4 が あごの線
    (215, [(0, -61), (9, -60.5), (15, -58.5), (20, -55.5), (24, -45), (27, -36), (30, -24), (32, -11), (32, 3), (31, 15), (24, 22), (0, 26)], 1),   # あご先（3 が あごの線）
    (219, [(0, -32), (10, -31.5), (18, -29), (23, -25), (27, -20), (30, -13), (32, -6), (32, 2), (32, 11), (31, 17), (25, 23), (0, 27)], 1),   # あご先の 下（横の絵で ほぼ 水平）→ のど
    (228, NECK_G, 0), (244, NECK_G2, 0), (258, NECK_B, 0), (268, NECK_B, 0),   # 首 → 胸へ ひろがる 付け根（下は 胴の えりの 中に 入る）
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
f0 = len(head['f']); loft(head, rings); orient_vote(head, f0, np.array([0, 0, GROUND - 160.])); HEAD_LOFT = range(f0, len(head['f']))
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
    """顔の 前の 面の 上の 点の Y（off だけ 前）"""
    return surf_y(ring_at(SKIN_RS, SKIN_YS, y), X, True) - off

# 鼻: 目の あいだから 鼻先へ 三角の 出っぱり（正面の絵で はしら ±8・y 150〜168、鼻先と 小鼻 ±12・y 172〜179。
#   横の絵で 根もと −73（y 150）→ −77（y 160）→ 鼻先 −83（y 172）→ 小鼻の 下 −80（y 176）→ 鼻の 下 −74（y 180））
NZ = lambda y: GROUND - y
nose = [(FACE_C, -73.8, NZ(150)), (FACE_C - 6, -76, NZ(163)), (FACE_C + 6, -76, NZ(163)), (FACE_C, -83, NZ(172)),
        (FACE_C - 12, -75.5, NZ(178)), (FACE_C + 12, -75.5, NZ(178)), (FACE_C, -78.5, NZ(179))]
o = len(head['v']); head['v'] += nose; f0 = len(head['f'])
head['f'] += [[o + a, o + b, o + c] for a, b, c in ((0, 1, 3), (1, 4, 3), (0, 3, 2), (2, 3, 5), (3, 4, 6), (3, 6, 5))]
head.setdefault('oref', {}).update({i: np.array([FACE_C, -55, NZ(165)]) for i in range(f0, len(head['f']))}); NOSE_F = set(range(f0, len(head['f'])))
# 耳: 頭の横から 外へ 出た 板（正面の絵で 外の はし ±73・y 142〜174。横の絵で Y −7〜15、上 y 138、耳たぶ y 184）
for sg in (1, -1):
    ear = [(52, -7, NZ(142)), (50, -5, NZ(182)), (64, -3, NZ(138)), (72, 12, NZ(151)), (69, 12, NZ(171)), (58, 1, NZ(184)), (63, 3, NZ(160))]
    o = len(head['v']); head['v'] += [(sg * x, yy, z) for x, yy, z in ear]; f0 = len(head['f'])
    head['f'] += [[o + a, o + b, o + c] for a, b, c in ((0, 2, 1), (2, 3, 1), (3, 4, 1), (4, 5, 1), (2, 6, 3), (3, 6, 4), (4, 6, 5))]
    head.setdefault('oref', {}).update({i: np.array([0, 10, NZ(165)]) for i in range(f0, len(head['f']))})
    head.setdefault('twoside', []).extend(range(f0, len(head['f'])))
# ---- 髪の殻: はだの頭に かぶせる 別の 殻（見本は ごへい・たけの 髪）。はちまき（別の 部品）が 前で おでこ、横と うしろで 髪に のる ----
# 外の形（行ごとの りんかくで 読んだ。前半分と うしろ半分で はばを 分ける）:
#   正面の絵の 頭の 上 ±30（y 62）→ ±46（72）→ ±54（78）→ ±62（93）→ はちまきの 所 ±66。はちまきの 下は もみあげ ±65（130）→ ±60（145）→ ±56（160、毛先）。
#   うしろの絵の はば ±31（63）→ ±47（73）→ ±55（80）→ ±63（100〜139）→ ±56（157）→ ±50（172）→ ±40（184）→ ±35（190）。
#   横の絵の 前 −27（y 60）→ −51（68）→ −65（76）→ −69（88）→ はちまき。うしろ 14（60）→ 27（64）→ 53（92）→ 60（112）→ 57（148）→ 52（164）→ 46（172）→ 40（180）→ 33（188）→ 28（195）。
HAIR_ENV = [   # (y, 前半分の はば, うしろ半分の はば, 前, うしろ)
    (60, 26, 26, 27, 14), (64, 34, 33, 44, 27), (70, 43, 43, 55, 38), (78, 53, 54, 64, 46), (88, 60, 59, 69, 52), (98, 64, 62, 73, 56),
    (110, 65, 63, 75, 59), (122, 65, 63, 75, 60), (136, 64, 63, 73, 58), (150, 59, 59, 70, 56), (164, 55, 54, 64, 52), (176, 50, 47, 58, 44),
    (188, 44, 37, 52, 33), (198, 40, 32, 48, 28)]
HP = 2.3
def env_dims(y): return [interp([(r[0], r[i]) for r in HAIR_ENV], y) for i in (1, 2, 3, 4)]
def env_pt(phi, y):
    WF, WB, F, B = env_dims(y); s, c = math.sin(phi), math.cos(phi)
    return np.array([(WF if c >= 0 else WB) * sup(s, HP), -(F if c >= 0 else B) * sup(c, HP)])
def env_phi(X, Y, y):
    WF, WB, F, B = env_dims(y)
    a = math.copysign(abs(X / (WF if Y <= 0 else WB)) ** (HP / 2), X); b = math.copysign(abs(Y / (F if Y <= 0 else B)) ** (HP / 2), -Y)
    return math.atan2(a, b)
# 下ふち: 前の まん中から 人の左 → うしろ → 人の右 → 前 へ ひと回り。(X, Y, 絵の行 y)。Y が ('f', d) なら 顔の 面の d px 前。
#   おでこの 生えぎわは はちまきの 下（y 113〜118）に かくす。
#   もみあげ（正面の絵で 顔の ふち ±53 から 外、毛先 (±55, y 160)。横の絵で 前の ふち Y −28（y 128）→ −18（144〜152）、うしろの ふち −1（128）→ −10（156））
#   → 耳の 上（y 130〜136）→ 耳の うしろ（横の絵の 下の ふち (Y 14, y 164) → (10, 172) → (13, 180) → (21, 188) → (26, 192)。
#     方位が ひと回りで ならぶ よう、Y は 15 → 28 へ 少し ずつ うしろへ 置く）
#   → えりあし（うしろの絵の 列ごとに はかった 毛先 (±33, y 194)・(±20, y 199)・(0, y 201)、すきま (±38, y 188)・(±28, y 190)・(±12, y 192)）。
F_ = lambda d: ('f', d)
HAIR_EDGE_L = [(0, F_(1.5), 113), (14, F_(1.5), 113), (30, F_(1.5), 115), (44, F_(1.5), 118),                                  # 生えぎわ（はちまきの 下）
               (51, -30, 126), (53, -24, 138), (54, -19, 150), (55, -14, 160), (56, -10, 152), (57, -6, 142), (58, -3, 134),   # もみあげ: 前の ふち → 毛先 → 耳の 前を 上へ
               (61, 3, 130), (60, 11, 131), (57, 15, 140), (55, 16, 152), (52, 17, 161), (48, 19, 169), (44, 21, 177),       # 耳の 上 → 耳の うしろ
               (38, 23.5, 187), (33, 25.5, 194), (28, 28, 190), (20, 30, 199), (12, 32, 192), (5, 33, 197)]                    # 耳の うしろの 下 → えりあし
HAIR_EDGE_C = [(0, 33, 201)]
HAIR_EDGE_R = [(-x, y_, r) for x, y_, r in reversed(HAIR_EDGE_L[1:])]
def edge_pt(X, Y, y):
    if isinstance(Y, tuple): return (X, on_face(X, y, Y[1]), y)
    return (X, Y, y)
HAIR_EDGE = [edge_pt(*e) for e in HAIR_EDGE_L + HAIR_EDGE_C + HAIR_EDGE_R]
HAIR_RINGS = [(62, 8, 0), (70, 12, .5), (80, 16, 0), (92, 20, .5), (104, 24, 0)]   # (絵の行 y, 点の数, ずらし)。てっぺんの点は y 58
HAIR_T = [(.5, 0), (.85, .5)]   # 104 から 毛先までの 段（割合, 毛先の 出入りに 寄せる 割合）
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
uw = np.unwrap(phis); assert np.all(np.diff(uw) > 0), ('髪の 下ふちの 方位が ひと回りで 単調に ならんでいない', [i for i, d in enumerate(np.diff(uw)) if d <= 0])
f_hair = len(head['f'])
top = len(head['v']); head['v'].append((0, -6, GROUND - 58))   # てっぺん
prev = None
for y, n, off in HAIR_RINGS:
    R = []; fr = len(head['f'])
    for k in range(n):
        phi = -math.pi + 2 * math.pi * (k + off) / n; R.append((len(head['v']), phi)); head['v'].append((*env_pt(phi, y), GROUND - y))
    if prev is None:
        for k in range(n): head['f'].append([top, R[k][0], R[(k + 1) % n][0]])
    else: zip_band(head, prev, R)
    orient_vote(head, fr, np.array([0, 0, GROUND - 150.]))
    prev = R
cols = []
for (X, Y, y), phi in zip(HAIR_EDGE, phis):
    P = np.array([X, Y], float); col = []
    for t_, s_ in HAIR_T:
        yy = HAIR_RINGS[-1][0] + (y - HAIR_RINGS[-1][0]) * t_; e = env_pt(phi, yy); q = e * (1 - s_) + P * s_
        r = np.linalg.norm(q); rs = skin_r(min(max(yy, SKIN_YS[0]), SKIN_YS[-1]), q / r) + 3
        if r < rs: q = q * rs / r
        col.append((*q, GROUND - yy))
    col.append((X, Y, GROUND - y))
    col.append((*under_pt(phi, P, y), GROUND - y + 5))
    cols.append(col)
o = len(head['v']); f0 = len(head['f']); loft(head, [list(r) for r in zip(*cols)], cap0=False, cap1=False)
nb = len(cols[0]) - 1; nc = len(cols)
zip_band(head, prev, [(o + k, ph) for k, ph in enumerate(phis)])
orient_vote(head, f0, np.array([0, 0, GROUND - 150.]))
head['hair'] = set(range(f_hair, len(head['f'])))
head['under'] = set(range(f0 + (nb - 1) * 2 * nc, f0 + nb * 2 * nc))   # 髪の うら: 影の 黒
HAIR_UNDER = (30, 28, 28)   # 髪の うら（うしろの絵の えりあしの すきま x 1080・y 192 の 影）

# まげ: 頭の 上の うしろで 髪を 白い ひもで しばり、先を とがった かたまりに した もの（頭の 部品）。
#   横の絵（行ごとに はかった）: かたまり Y 38〜85・y 43〜89。上の とがりは (Y 51, y 44)、上の ふちは y 46〜48（Y 56〜71）、
#     うしろの はしは (Y 84, y 62〜66)、下の ふちは (Y 67, y 88)。左下の ふちは 頭の うしろの 面と ならぶ ななめ (41, 66) → (57, 88)。
#   ひも: かたまりと 頭の あいだの 白い 帯 (Y 32〜40, y 66) → (38〜45, 72) → (44〜48, 78)。頭の 面に ねた 輪（軸は 頭の 面の 法線、うしろ 上へ 40°）。
#   うしろ・正面の絵: かたまりの とがり y 40（X 0）、±11（y 44）、±18（y 48）、±20〜22（y 52〜60）。
BUN_C = 66   # かたまりの 輪の まん中の 行
BUN = [(38.5, 61, 66, 6), (41, 55, 68, 12), (44, 50, 71, 16), (48, 46, 75, 19.5), (51, 43, 79, 21), (56, 46.5, 85, 22), (62, 46.5, 88, 22),
       (68, 47.5, 88.5, 21.5), (73, 49.5, 86.5, 20), (77, 53, 85.5, 17.5), (80.5, 57.5, 84, 14), (83.5, 61.5, 76, 9), (85.5, 64, 68, 4)]   # (Y, 上の 行, 下の 行, 左右の 半分)
def yring(cy, cz, rx, rzt, rzb, n=10, p=2.6):   # Y の 向きの 軸に 直角な 輪（上と 下の 半径を 分ける。上の まん中に 点が 1 つ 来る）
    return [(rx * sup(math.cos(t), p), cy, cz + (rzt if math.sin(t) > 0 else rzb) * sup(math.sin(t), p)) for t in (2 * math.pi * (k + .5) / n for k in range(n))]
f0 = len(head['f']); loft_c(head, [yring(Y, GROUND - BUN_C, rx, BUN_C - t_, b_ - BUN_C) for Y, t_, b_, rx in BUN], [(0, Y, GROUND - BUN_C) for Y, *_ in BUN], cap0=True, cap1=True, col=True)
MAGE_F = set(range(f0, len(head['f'])))
CORD_W = (214, 210, 198)   # まげの ひも（横の絵 x 715〜725・y 66〜72）
_CA = np.array([0, .768, .640]); _CU = np.array([0, .640, -.768]); _CC = np.array([0, 41.5, GROUND - 72.])   # ひもの 輪の 軸・輪の 面の ななめ・まん中
def cring(c, rx=12, rv=10, n=10, p=2.2):
    return [tuple(c + np.array([rx * sup(math.cos(t), p), 0, 0]) + _CU * rv * sup(math.sin(t), p)) for t in (2 * math.pi * (k + .5) / n for k in range(n))]
f0 = len(head['f']); loft_c(head, [cring(_CC - 5 * _CA), cring(_CC + 3.2 * _CA)], [tuple(_CC - 5 * _CA), tuple(_CC + 3.2 * _CA)])
head.setdefault('solid', {}).update({j: CORD_W for j in range(f0, len(head['f']))})
MAGE_F |= set(range(f0, len(head['f'])))   # はちまきを のせる 面から はずす

# ---- はちまき: 頭に 巻いた 白い 布（頭の 子の 部品 hachi）。かたむいた 帯・うしろの 結び目・たれ 2 本 ----
#   帯: 正面の絵で y 90〜117（まん中）、横の絵で 前 92〜119 → (Y 34) で 108〜129、うしろの絵で 105〜135。
#   うしろへ 下がる 7° の 帯（上の ふち 90.5 + 0.124 × (Y + 75)、はば 27.5）。おでこ・髪の 3.5 px 外に のせる（横の絵の 前 −78）。
#   結び目: うしろの絵で X ±18・y 112〜142、横の絵で うしろへ Y 70〜75 まで 出る。
#   たれ: うしろの絵で (±14, y 140) → (±22, 160) → 先 (±20, 180)、はば 17 → 22 → 12。横の絵で Y 59〜84。
def _tri_hits(V, F, o, d):
    """o から d へ の 光線が 面に 当たる 距離と 面の 番号"""
    A, B, C = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]; e1, e2 = B - A, C - A; pv = np.cross(d, e2); det = (e1 * pv).sum(1)
    ok = np.abs(det) > 1e-9; inv = np.where(ok, 1 / np.where(ok, det, 1), 0); tv = o - A; u = (tv * pv).sum(1) * inv
    qv = np.cross(tv, e1); v = (d * qv).sum(1) * inv; t = (e2 * qv).sum(1) * inv
    m = ok & (u >= -1e-6) & (v >= -1e-6) & (u + v <= 1 + 1e-6) & (t > 0); return t[m], np.where(m)[0]
hachi = part('hachi', 'head', (0, -4, GROUND - NECK))
HV = np.array(head['v'], float); HF = np.array([f for j, f in enumerate(head['f']) if j not in MAGE_F])
def head_out(phi, row, lift, span=0):   # 方位 phi（0 が 前、人の 左が +）・行 row で、頭（はだ・髪）の いちばん 外の 面の lift px 外。
    #   span: row ± span の 行の うち いちばん 外に 合わせる（帯の 上・下の ふちの あいだで 髪の 殻が ふくらみ、帯を つきぬけて 茶の しみに なった）
    d = np.array([math.sin(phi), -math.cos(phi), 0]); best = 0
    for r_ in np.linspace(row - span, row + span, 5) if span else [row]:
        t = _tri_hits(HV, HF, np.array([0, -4, GROUND - r_], float), d)[0]; best = max(best, t.max() if len(t) else 60)
    return np.array([0, -4, GROUND - row], float) + d * (best + lift)
def band_top(Y): return 90.5 + .124 * (Y + 75)
nH = 20; bo = len(hachi['v'])
for k in range(nH):
    phi = 2 * math.pi * (k + .5) / nH; Y0 = head_out(phi, 105, 0)[1]; t0 = band_top(Y0)
    for row, lift, sp in ((t0, -1, 0), (t0, 3.5, 7), (t0 + 13.75, 3.5, 7), (t0 + 27.5, 3.5, 7), (t0 + 27.5, -1, 0)): hachi['v'].append(tuple(head_out(phi, row, lift, sp)))
HB_OUT, HB_WT, HB_WB = set(), set(), set()
for k in range(nH):
    a_, b_ = bo + 5 * k, bo + 5 * ((k + 1) % nH)
    for (p_, q_), S_ in (((0, 1), HB_WT), ((1, 2), HB_OUT), ((2, 3), HB_OUT), ((3, 4), HB_WB)):
        for f in ([a_ + p_, a_ + q_, b_ + q_], [a_ + p_, b_ + q_, b_ + p_]): hachi['f'].append(f); S_.add(len(hachi['f']) - 1)
HVn = np.array(hachi['v'], float)
for fi in range(len(hachi['f'])):
    f = hachi['f'][fi]; A, B, C = HVn[f]; n = np.cross(B - A, C - A); m = (A + B + C) / 3
    want = (m - np.array([0, -4, m[2]])) if fi in HB_OUT else np.array([0, 0, 1.]) if fi in HB_WT else np.array([0, 0, -1.])
    if np.dot(n, want) < 0: f[1], f[2] = f[2], f[1]
hachi['fixed'] = set(range(len(hachi['f'])))
HACHI_W = (196, 192, 180)   # 帯の 上・下の かべ（正面の絵の 帯の 下の ふちの 影 x 240・y 117）
hachi['solid'] = {j: HACHI_W for j in HB_WT | HB_WB}
_KB = head_out(math.pi, 127, 3.5)[1]   # 帯の うしろの 面
HKNOT = [(113, 7, 3), (119, 15, 7), (127, 18, 9), (135, 14, 7), (142, 7, 3)]   # (行, 左右の 半分, 帯から うしろへ 出る 量)
kr = [ring(0, _KB + d / 2 - 1, GROUND - r, hw, hw, d / 2 + 2, d / 2 + 2, 8, 2.2) for r, hw, d in HKNOT]
f0 = len(hachi['f']); loft_c(hachi, kr, [(0, _KB - 1, GROUND - r) for r, _, _ in HKNOT]); HKNOT_F = set(range(f0, len(hachi['f'])))
# たれ: 結び目の 下から 外・うしろへ ひらく 平たい 帯（先は ななめに 切れる）。段ごとに (内の ふち (X, Y, 行), 外の ふち (X, Y, 行))。
#   うしろの絵で 内 X 10 → 17、外 23 → 38（y 139 → 166）、先 (18〜20, y 178)。横の絵で 内 Y 64 → 68、外 68 → 84（y 172）。
#   うしろから はば 22、横から 奥行き 16 に 見える ので、帯の 面は 外の はしほど うしろへ ねじれる。
TAIL = [((9, 65.5, 137), (20, 68.5, 137)), ((11, 66, 151), (29, 74, 151)), ((14.5, 67, 163), (36, 80, 163)),
        ((17, 68, 175), (31, 84, 171)), ((18, 71.5, 179.5), (20, 75, 179.5))]
f0 = len(hachi['f'])
for sg in (1, -1):
    st = [(np.array([sg * a[0], a[1], GROUND - a[2]], float), np.array([sg * b[0], b[1], GROUND - b[2]], float)) for a, b in TAIL]
    mids = [(a + b) / 2 for a, b in st]; rings_ = []
    for i, (a, b) in enumerate(st):
        dn = mids[min(i + 1, len(st) - 1)] - mids[max(i - 1, 0)]; nv = np.cross(b - a, dn); nv /= np.linalg.norm(nv)
        rings_.append([tuple(a - nv * .9), tuple(b - nv * .9), tuple(b + nv * .9), tuple(a + nv * .9)])
    loft_c(hachi, rings_, [tuple(m) for m in mids])
HTAIL_F = set(range(f0, len(hachi['f'])))
HACHI_BOX = {'front': (198, 82, 354, 128), 'side': (594, 84, 792, 190), 'back': (988, 96, 1148, 192)}   # はちまきが 描かれた 所（この 絵を テクスチャの 下へ 写して 使い、もとの 所は 髪・はだで うめる）

# あごの下・首の 色（3 面図で はかる）
JAW_UNDER = (128, 82, 63)    # あごの下の 影（横の絵 x 640〜650・y 213。正面の絵の あご先の 下 x 262〜290・y 219〜224 は (133, 85, 65)）
NECK_S = (194, 151, 124)     # 首の 横（横の絵 x 675〜700・y 195〜210）
def head_solid(fi):
    """はだの頭の loft の面が、あごの下・首なら その色（段と 点の番号で 決める）"""
    j = fi - HEAD_LOFT.start; n = 22
    if j < 0 or j >= (len(SKIN_ROWS) - 1) * 2 * n: return None
    i, k = j // (2 * n), (j % (2 * n)) // 2; y0 = SKIN_ROWS[i][0]
    hk = lambda q: q if q <= 11 else 22 - q
    a, b = sorted((hk(k), hk((k + 1) % n)))
    if y0 == 215: return JAW_UNDER if b <= 7 else NECK_S   # あご先の 下（ほぼ 水平の 面）
    if y0 >= 219: return None if b <= 3 else NECK_S   # 首の 前は 正面の絵を 写す（あごの 影 y 219〜235 と、えりの 中の 明るい はだ）。えりが できるまでは 1 色に していた
    return None

# ---- 胴: 首から 腰まで（見本は ごへい gohei/build.py の 胴の 上と えり）----
#   やすけの 上着は 打ち合わせの えり（人の左の 身ごろが 上）。えりの 帯は クリームの 太い 帯（はば 20〜27）で、首の うしろで 立ち、
#   前は 人の左の 帯が V の 底（y 306）を こえて 人の右の 腰の 帯（y 386）まで 下りる。えりの 中に 白い 下着の えりと 首の はだの V が 見える。
torso = part('torso', 'root', (0, 0, GROUND - HIP))
def half_ring(pts, n=14):
    """前の まん中から 人の左を 通って うしろの まん中への 線 (X, Y, 行) を、ring() と 同じ 方位（前から 人の左へ）で n 点の 輪に する（左右 対称）"""
    P = np.array(pts, float); az = np.arctan2(P[:, 0], -P[:, 1]); out = []
    for k in range(n):
        t = 2 * math.pi * (k + .5) / n; tt = t if t <= math.pi else 2 * math.pi - t; sg = 1 if t <= math.pi else -1
        i = min(max(np.searchsorted(az, tt) - 1, 0), len(P) - 2); u = (tt - az[i]) / (az[i + 1] - az[i]); q = P[i] + (P[i + 1] - P[i]) * u
        out.append((sg * q[0], q[1], GROUND - q[2]))
    return out
# T0: えりの 内の ふち（首の はだと 服の さかい）。前は 首の はだの V（下着の えりの 内の ふち）を 下りて V の 底 y 258 へ。
#   正面の絵（行ごとの はだの はし）: y 216 で ±30、220 で ±28、228 で ±23.5、236 で ±19、244 で ±12、252 で ±6、V の 底 258。
#   横の絵（はだと クリームの さかい）: (Y 29, y 201) → (10, 206) → (0, 211) → (−7, 216) → (−15, 221) → (−24, 226)。
#   うしろの絵: えりの 上の ふちは y 205（±35）。横の絵とは 4 px ちがうので あいだの y 203。首から 4〜10 px はなれて 立つ。
T0_PTS = [(0, -47, 258), (6, -44, 252), (12, -39, 244), (19, -33, 236), (24, -26, 228), (28, -16, 221), (30.5, -7, 216), (33.5, 1, 211),
          (35.5, 11, 206), (34, 24, 203), (26, 32, 203), (14, 35.5, 203), (0, 37, 203)]
T0 = half_ring(T0_PTS)
# 肩: 正面の絵の 外の はば y 218 で ±48、224 で ±58、230 で ±73、236 で ±87、242 で ±99、248 で ±103.5（そでの 肩まで）。うしろの絵も 同じ。
#   横の絵の うしろ: y 218 で 43、224 で 46、236 で 52、248 で 57、260 で 60。前（胸の えり）: 256 で −49、266 で −57、282 で −65。
#   胸は 丸く、前の まん中より 横が 早く うしろへ 下がる（横の絵で えりの 帯が はば 10〜17 px 見える）。帯の 外の ふちを
#   正面の絵の x と 横の絵の 帯の うしろの はし Y で 3D に すると: (52, −9, y 232) → (46, −30, 248) → (43, −36, 256) → (40, −43, 264) →
#   (35, −49, 272) → (31, −53, 280) → (21, −63, 296) → (11, −69, 312)。胴の 面は その 3 px 内。
T1 = half_ring([(0, -56, 266), (16, -54, 265), (30, -47, 262), (40, -39, 258), (46, -30, 252), (52, -21, 245), (56, -11, 237), (58, 0, 230),
                (58, 10, 225), (55, 21, 222), (48, 31, 221), (33, 40, 220), (0, 44, 220)])
T2 = half_ring([(0, -64, 282), (16, -61, 281), (30, -51, 279), (45, -42, 274), (60, -34, 268), (74, -25, 260), (85, -15, 251), (93, -6, 245),
                (96, 4, 243), (94, 18, 243), (87, 33, 244), (66, 47, 246), (36, 54, 247), (0, 56, 247)])
# 胸から 腰: (行, 左右の 半分, 前, うしろ)。正面の絵の 胴は y 338 から そでと はなれる（±82）。帯（y 380〜405）は ±79、その 下は 上着の すそへ 広がる
#   （416 で ±85、432 で ±89.5、448 で ±92.5、464 で ±96.5、480 で ±100）。横の絵: 前 −72（302）・−77（320）・−81（338）・−84（356）・−86（368）、
#   うしろ 60（302〜338）・62（356）・63（368）・帯 55・すそ 58（416）・64（432）・66（448）・69（480）。すそは 服の 段で 別の 部品に する。
#   前の 半分の 丸さ pf（2 で だ円、小さいほど 前の まん中が とがる）: 胸 1.5（帯の 外の ふち (21, −63, 296)・(11, −69, 312) に 合う）→ 帯の 下 2.2。
TORSO_TAB = [(300, 86, 72, 60, 1.5), (320, 85, 77, 60, 1.6), (340, 83, 81, 60, 1.8), (356, 84.5, 84, 62, 2), (368, 86.5, 86, 63, 2.2), (378, 82, 82, 57, 2.2),
             (390, 79, 82, 55, 2.2), (402, 79.5, 84, 55, 2.2), (416, 85, 85, 58, 2.2), (432, 89.5, 86, 64, 2.2), (448, 92.5, 87, 66, 2.2), (464, 96.5, 87, 67, 2.2),
             (480, 100, 87, 69, 2.2)]
def ring2(z, hw, f_, b_, pf, n=14, pb=2.2):   # ring() と 同じ 方位で、前の 半分と うしろの 半分の 丸さを 分けた 輪
    out = []
    for k in range(n):
        t = 2 * math.pi * (k + .5) / n; sn, c = math.sin(t), math.cos(t); p_ = pf if c >= 0 else pb
        out.append((hw * sup(sn, p_), -(f_ if c >= 0 else b_) * sup(c, p_), z))
    return out
TR = [T0, T1, T2] + [ring2(GROUND - r, hw, f_, b_, pf) for r, hw, f_, b_, pf in TORSO_TAB]
f0 = len(torso['f']); loft_c(torso, TR, [(0, -8, float(np.mean(np.array(r)[:, 2]))) for r in TR], cap0=False, cap1=True); TORSO_BODY = range(f0, len(torso['f']))
# えりの 内がわ: T0 から 首の 面へ 6 行 下りる（えりが 首から はなれて 立つ すきま。うしろは 10 px）
def neck_pt(X, Y, z, m=1.0):
    r = np.array([X, Y], float); r /= np.linalg.norm(r); y = GROUND - z; rs = skin_r(min(max(y, SKIN_YS[0]), SKIN_YS[-1]), r)
    return r * (rs - m)
f1 = len(torso['f']); loft(torso, [T0, [(*neck_pt(X, Y, z - 6), z - 6) for X, Y, z in T0]], cap0=False, cap1=False)
torso.setdefault('oref', {}).update({i: np.array([0, 0, GROUND - 420.]) for i in range(f1, len(torso['f']))})
TORSO_LIP = set(range(f1, len(torso['f'])))
LIP_F = (196, 146, 116)   # えりの 中の 首の 前（正面の絵 x 276・y 240 の はだ (210, 157, 126) より 少し 暗く）
LIP_C = (168, 158, 140)   # えりの 内がわ（クリームの 帯の うら。うしろの絵の えりの 上の ふち y 205 の 影）
_V = np.array(torso['v'], float)
for j in TORSO_LIP:
    m = _V[torso['f'][j]].mean(0); torso.setdefault('solid', {})[j] = LIP_F if abs(math.degrees(math.atan2(m[0], -m[1]))) < 40 else LIP_C

# ---- えりの 帯: 人の右の 身ごろの はし（人の左の 帯の 下に もぐる）→ 首の うしろ → 人の左の 身ごろの はし（V の 底を こえて 人の右の 腰の 帯まで）----
#   内の ふち・外の ふちの 組を 胴の 面に のせ、浮かせた 帯（上の 面・内と 外の かべ）に する。人の左の 帯は 上に 重なるので さらに 浮かせる。
#   首の まわり（3D の 組。横の絵と うしろの絵から）: うしろの まん中は 内 y 203・外 y 224（うしろの絵の クリームの 下の はし y 223、±55 まで 横に のびる）。
#     横の絵で 帯の うしろの 下の ふちは (Y 43, y 219) → (19, 221)、前へ (2, 226) → (−7, 231) → (−17, 236)。
NECK_SEC = [((0, 37, 203), (0, 46, 224)), ((14, 35.5, 203), (28, 45.5, 224)), ((26, 32, 203), (46, 41, 223)), ((34, 24, 203), (54, 30, 222)),
            ((35.5, 11, 206), (55.5, 17, 222)), ((34.5, 1, 211), (55, 3, 226)), ((34, -8, 217), (53.5, -7, 231)), ((33, -17, 224), (52, -17, 236))]
#   胸（正面の絵の 行ごとの クリームの はし。人の左の 帯は 上に 重なり、人の右の 帯は y 304 から 人の左の 帯の 下に かくれる）:
BAND_L = [(232, 31, 52), (240, 27.5, 49.5), (248, 23, 46), (256, 19, 43), (264, 14, 40), (272, 9, 35), (280, 4, 31), (288, -1, 26), (296, -7, 21),
          (304, -12, 16), (312, -16, 11), (320, -21, 5), (328, -26, 0), (340, -34, -7), (352, -41, -15), (364, -48, -22), (376, -51, -27), (388, -50, -30)]   # (行, 内, 外)
BAND_R = [(232, -31, -53), (240, -28.5, -51), (248, -26, -48), (256, -22, -46), (264, -17, -42), (272, -12, -38), (280, -7, -33), (288, -2, -28),
          (296, 2, -23)]
def _tri_hits(V, F, o, d):
    """o から d へ の 光線が 面に 当たる 距離と 面の 番号"""
    A, B, C = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]; e1, e2 = B - A, C - A; pv = np.cross(d, e2); det = (e1 * pv).sum(1)
    ok = np.abs(det) > 1e-9; inv = np.where(ok, 1 / np.where(ok, det, 1), 0); tv = o - A; u = (tv * pv).sum(1) * inv
    qv = np.cross(tv, e1); v = (d * qv).sum(1) * inv; t = (e2 * qv).sum(1) * inv
    m = ok & (u >= -1e-6) & (v >= -1e-6) & (u + v <= 1 + 1e-6) & (t > 0); return t[m], np.where(m)[0]
TV = np.array(torso['v'], float); TF = np.array([torso['f'][i] for i in TORSO_BODY])
TN = np.cross(TV[TF[:, 1]] - TV[TF[:, 0]], TV[TF[:, 2]] - TV[TF[:, 0]]); TN /= np.linalg.norm(TN, axis=1)[:, None]
def _out_n(i, p):   # 面 i の 外向きの 法線（胴の 軸から 外へ）
    n = TN[i]; return n if np.dot(n, p - np.array([0, -8, p[2]])) > 0 else -n
def on_body(X, Y, row, lift, mode):
    """胴の 面の 上の 点の lift px 外（と 1.5 px 内）。mode 'f' は 正面から まっすぐ（正面の絵の x と 行が そのまま 合う）、
    'n' は 首の まわり: 肩の 上（上を 向く 面）は 真上から、立った 面は 首の 軸から 横へ 進む 光線"""
    if mode == 'f':
        o = np.array([X, -300., GROUND - row]); d = np.array([0, 1., 0]); t, ix = _tri_hits(TV, TF, o, d); k = np.argmin(t)
    else:
        o = np.array([X, Y, GROUND - row + 30.]); d = np.array([0, 0, -1.]); t, ix = _tri_hits(TV, TF, o, d); k = None
        if len(t):
            k = np.argmin(t); hit = o + d * t[k]
            if _out_n(ix[k], hit)[2] < .5 or abs((GROUND - hit[2]) - row) > 10: k = None
        if k is None:
            o2 = np.array([0, -4., GROUND - row]); d2 = np.array([X, Y + 4, 0.]); d2 /= np.linalg.norm(d2); t2, ix2 = _tri_hits(TV, TF, o2, d2)
            if len(t2): o, d, t, ix, k = o2, d2, t2, ix2, np.argmax(t2)
            else: k = np.argmin(t)   # 胴の 上の ふち（T0）の 行ちょうどの 点は 横の 光線が 当たらない。真上からの 当たりを 使う
    hit = o + d * t[k]; n = _out_n(ix[k], hit); return hit + n * lift, hit - n * 1.5
def band_secs(sg):
    """帯の 切り口の 列（うしろの まん中 → 前の はし）。(内, 外, 帯の 向き 'n'/'f')"""
    out = [((sg * a[0], a[1], a[2]), (sg * b[0], b[1], b[2]), 'n') for a, b in NECK_SEC]
    for r, xi, xo in (BAND_L if sg > 0 else BAND_R): out.append(((xi, 0, r), (xo, 0, r), 'f'))
    if sg < 0: out.append(((4, 0, 300), (-12, 0, 310), 'f'))   # 人の右の はしは 人の左の 帯の 下で 終わる
    return out
CL = []; CL_F = []   # 帯の 線: 人の右の はし → うしろ → 人の左の はし。点ごとに (内, まん中, 外, 内の 下, 外の 下)
for sg in (-1, 1):
    secs = band_secs(sg); secs = secs[::-1] if sg < 0 else secs[1:]
    for (pi, po, md) in secs:
        lift = 2.5 + (1.5 * min(1, max(0, (pi[2] - 250) / 20)) if sg > 0 else 0)   # 人の左の 帯は 胸で 上に 重なる
        a = on_body(*pi, lift, md); c = on_body(*po, lift, md)
        b = on_body((pi[0] + po[0]) / 2, (pi[1] + po[1]) / 2, (pi[2] + po[2]) / 2, lift + .6, md)
        CL.append([a[0], b[0], c[0], a[1], c[1]]); CL_F.append(md == 'f')
f2 = len(torso['f']); o = len(torso['v'])
for c in CL: torso['v'] += [tuple(q) for q in c]
nC = len(CL); BAND_TOP, BAND_IN, BAND_OUT = set(), set(), set(); BAND_PULL = {}
for i in range(nC):   # 色を 写すとき 帯の まん中の 線へ 寄せる（絵の ふちの こい 線と 下着・はだ・上着を 拾わない）
    for k in (0, 2): BAND_PULL[o + 5 * i + k] = CL[i][k] + (CL[i][1] - CL[i][k]) * .55
    BAND_PULL[o + 5 * i + 1] = CL[i][1]
BAND_FRONT = set()   # 胸の 帯の 上の 面（正面の絵だけ 写す）
for i in range(nC - 1):
    a, b = o + 5 * i, o + 5 * (i + 1)
    for (p_, q_), S_ in (((0, 1), BAND_TOP), ((1, 2), BAND_TOP), ((3, 0), BAND_IN), ((2, 4), BAND_OUT)):
        for f in ([a + p_, a + q_, b + q_], [a + p_, b + q_, b + p_]):
            torso['f'].append(f); S_.add(len(torso['f']) - 1)
            if S_ is BAND_TOP and CL_F[i] and CL_F[i + 1]: BAND_FRONT.add(len(torso['f']) - 1)
for e in (0, nC - 1):   # はしの 切り口
    a = o + 5 * e
    for f in ([a + 3, a + 0, a + 1], [a + 3, a + 1, a + 2], [a + 3, a + 2, a + 4]): torso['f'].append(f); BAND_OUT.add(len(torso['f']) - 1)
# 向き: 上の 面は 浮かせた 向き、内の かべは 外の ふちから 内の ふちへ、外の かべは その 逆
TVn = np.array(torso['v'], float); _sec = lambda vi: (vi - o) // 5
for fi in range(f2, len(torso['f'])):
    f = torso['f'][fi]; A, B, C = TVn[f]; n = np.cross(B - A, C - A); secs_ = {_sec(v) for v in f}; s_ = CL[min(secs_)]
    if len(secs_) == 1:   # はしの 切り口: 帯の 長さの 向き（となりの 切り口から はなれる 向き）
        e = _sec(f[0]); nb = CL[e + 1] if e == 0 else CL[e - 1]; want = s_[1] - nb[1]
    elif fi in BAND_IN: want = s_[0] - s_[2]
    elif fi in BAND_OUT: want = s_[2] - s_[0]
    else: want = s_[0] - s_[3]
    if np.dot(n, want) < 0: f[1], f[2] = f[2], f[1]
torso.setdefault('fixed', set()).update(range(f2, len(torso['f'])))
BAND_F = set(range(f2, len(torso['f'])))
BAND_D = (150, 143, 130)   # 帯の かべ（正面の絵の 人の左の 帯の 外の ふち x 317・y 262 の 影 (152, 149, 140)）
torso.setdefault('solid', {}).update({j: BAND_D for j in BAND_IN | BAND_OUT})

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

# ---- うで: 広い 七分そで（口の 開いた 筒）＋ 前うで・手・親指（見本は おかみ okami/build.py の sleeve・FORE・HAND・THUMB）----
# 3 面図を 行ごとに 色で 読んだ（紺の 布・はだ r − b ≥ 45・背景）。
# 正面の絵（人の右）: そでの 外の ふちは 肩の 線の 続きで まっすぐ (175,245) → (85,366)（y 260 で 165、300 で 136、340 で 104）。
#   内の ふちは わきの 下 (194,333) から そで口の 内の 角 (152,412)（胴との あいだに 白い すきま）。そで口は 軸に ほぼ 直角で
#   (85,366)〜(152,412)、はば 81（半分 40）。うしろの絵も 左右を うつして 同じ（外の 角 x 1257・y 365、内の 角 x 1192・y 412）。
# 横の絵（人の左。Y = x − 682）: そでの 前の ふちは 肩の ぬい目 (657,245) から (641,374)（Y −25 → −41）、そで口の 下は y 375〜380 で
#   ほぼ 水平、その うしろには 帯が 見える（x 705 から）ので そでの うしろの 下は Y 23 あたり。中は 暗い（x 660〜679・y 375 の (28,24,25)）。
# 手: 正面の絵で 手首は そで口の 外の 下の 角から 出る（y 380 で x 98〜112、390 で 92〜125）。甲は x 76〜118（y 415、親指の 根もとを
#   ふくむ）、指の かたまりは x 63〜93（y 435〜478）、親指は 体がわに はなれて x 101〜115（先 y 452）。
#   横の絵: 手首 Y −22〜3（y 380）、甲 −46〜6（416）、指の つけ根 −52〜4（432）、指 −56〜2（448）・−50〜−1（464）、指先 −36〜−14（476）。
#   指は 4 本に 分かれて 見える（y 444 から）。親指は 手の 前（Y −45 あたり）
FORE = [   # (x, y, 左右の 半分, 前後の 半分, 前後の 中心 Y)。そでの 中
    (152, 338, 15, 16, -3),    # ひじ（そでの 中）
    (138, 357, 15, 16, -5),
    (123, 377, 14, 15, -8),    # そで口の 中
    (109, 395, 13, 14, -10),   # 手首（手の 1 つめの 輪が 中に 入る）
]
HAND = [
    (110, 393, 13, 15, -10),   # 手首（前うでの 中）
    (96, 414, 15, 25, -19),    # 手の 甲（正面 x 76〜118、横 Y −46〜6）
    (84, 430, 13, 28, -24),    # 指の つけ根（正面 x 67〜93、横 Y −52〜4）
    (75, 446, 10, 28, -27),    # 指（正面 x 64〜85、横 Y −56〜2）
    (74, 461, 9.5, 24, -26),   # （正面 x 64〜84、横 Y −50〜−1）
    (72, 476, 5, 11, -25),     # 指先（正面 x 68〜77、横 Y −36〜−14）。とがらせず 平らに 閉じる
]
THUMB = [(100, 418, 7, 7, -33), (106, 434, 7, 7, -42), (108, 444, 6, 6, -45), (109, 451, 4, 4, -46)]   # 根もとは 手の 中。先は 太いまま
SLV_S, SLV_C = (197., 262.), (118.5, 389.)
SLV_LO, SLV_LI = ((175., 245.), (85., 366.)), ((194., 333.), (152., 412.))
SLV_T = [(-.12, 29, 6), (.2, 31, 3), (.5, 32, -1), (.8, 32, -5), (1., 32, -9)]   # (肩から そで口への 割合, 前後の 半分, 前後の 中心 Y)
SLV_TILT = 3
SLEEVE_IN = (30, 28, 34)
def _cross(P, u, L):   # P + t·u と 線 L の 交わりの t
    (a, b) = np.array(L[0]), np.array(L[1]); v = b - a; M = np.array([[u[0], -v[0]], [u[1], -v[1]]]); return np.linalg.solve(M, a - P)[0]
def inward(P, fs, axis_pt):
    """布の うら（口の ふち・中）の 面を、軸から 外の 点を もとに して 軸の ほうへ 向ける（axis_pt(m) は 面の 中点 m に いちばん 近い 軸の 点）"""
    o = P.setdefault('oref', {}); V = np.array(P['v'], float)
    for j in fs:
        m = V[P['f'][j]].mean(0); a = np.array(axis_pt(m), float); o[j] = m + (m - a)
def sleeve(P, sg, n=10, p=2.2):
    """広い そで。もどり値は (そでの 外の 面, 口の ふち・中の 面)"""
    S_, C_ = np.array(SLV_S), np.array(SLV_C); d = (C_ - S_) / np.linalg.norm(C_ - S_); no = np.array([-d[1], d[0]])
    if no[0] > 0: no = -no                                   # 外（人の右の そでは 絵の 左上）へ
    to3 = lambda q, Y: (-sg * (q[0] - CXF), Y, GROUND - q[1])
    def ring_t(t, hy, yc, inset=0., back=0., tilt=0.):
        c = S_ + (C_ - S_) * t; uo, ui = _cross(c, no, SLV_LO), _cross(c, no, SLV_LI); cc = c + no * (uo + ui) / 2; hx = (uo - ui) / 2 - inset; hy = hy - inset
        pts = []
        for k in range(n):
            th = 2 * math.pi * (k + .5) / n; a_, b_ = sup(math.cos(th), p), sup(math.sin(th), p)
            q = cc + no * hx * a_ + d * (tilt * b_ - back); pts.append(to3(q, yc + hy * b_))
        return pts, to3(cc - d * back, yc)
    rings, cens = [], []
    for t, hy, yc in SLV_T:
        r_, c_ = ring_t(t, hy, yc, tilt=SLV_TILT * max(t, 0)); rings.append(r_); cens.append(c_)
    _, hy, yc = SLV_T[-1]
    for inset, back in ((2.5, 1.), (3.5, 16.)):             # そで口の あつみ・そでの 中の おく
        r_, c_ = ring_t(1., hy, yc, inset, back, SLV_TILT); rings.append(r_); cens.append(c_)
    f0 = len(P['f']); loft_c(P, rings, cens, cap0=True, cap1=True)
    m = len(rings); inner = range(f0 + (m - 3) * 2 * n, len(P['f']))
    A0, A1 = np.array(to3(S_, SLV_T[0][2]), float), np.array(to3(C_, yc), float); dd = (A1 - A0) / np.linalg.norm(A1 - A0)
    inward(P, [j for j in inner if j < f0 + (m - 1) * 2 * n], lambda q: A0 + dd * np.dot(q - A0, dd))
    o = P['oref']
    for j in range(f0 + (m - 1) * 2 * n + n, len(P['f'])): o[j] = np.array(cens[-1], float) - dd * 20   # おくの ふた: そで口の ほうへ 向ける
    P.setdefault('solid', {}).update({j: SLEEVE_IN for j in inner})
    return set(range(f0, f0 + (m - 3) * 2 * n)), set(inner)
ARM_BLEED, ARM_SEED, ARM_BLEED_Y = (600, 372, 730, 486), (670, 420), (382, 384)   # 横の絵で 手が 胴の 前に ある 箱・手の 中の 点・のばす 行の 上（前・うしろの ふち）
SLEEVE_F = {}
for nm, sg in (('R', -1), ('L', 1)):
    s, e, w = (S, E, W) if nm == 'R' else (mirror(S), mirror(E), mirror(W))
    YS, YE, YW, YT = ARM_Y
    ua = part('upper' + nm, 'torso', (s[0] - CXF, YS, GROUND - s[1]))
    SLEEVE_F[nm], _ = sleeve(ua, sg)
    fa = part('fore' + nm, 'upper' + nm, (e[0] - CXF, YE, GROUND - e[1]))
    limb_mesh(fa, sg, FORE)
    hd = part('hand' + nm, 'fore' + nm, (w[0] - CXF, YW, GROUND - w[1]))
    limb_mesh(hd, sg, HAND); limb_mesh(hd, sg, THUMB, n=6)
    for P in (ua, fa, hd): P['noview'] = {'left'} if sg < 0 else {'right'}   # 体の むこうの うでは 横の絵には 描いてない


# ---- 色の 決まり: はじめは 共通の 決まりだけ。直す所が 出たら Rules を 受けついで prep・pre・special などを 書く（見本の HeroRules）----
class YasukeRules(Rules):
    def special(self, F, R):
        if F.nm == 'head' and F.fi in F.P.get('under', ()):   # 髪の うら: 黒 1 色
            F.xs = [self.under_uv[0]] * 3; F.ys = [self.under_uv[1]] * 3; return True
        return False
    def prep(self, R):
        self.under_uv = R.add_swatch(HAIR_UNDER)
        t = R.tex; self.hp = {}
        # はちまき: 絵を テクスチャの 下へ 写して 形の はちまきが 使い、もとの 所は まわりの 髪・はだで うめる
        #   （残すと、髪と おでこの 面が 帯の 白を 拾い、形の 帯の 上・下に 白い すじが 出る。見本は ごへいの たれた 帯の はし）
        for vn, (x0, y0, x1, y1) in HACHI_BOX.items():
            self.hp[vn] = Patch(t[y0:y1, x0:x1].copy(), x0, y0); R.patches.append(self.hp[vn])
        for vn, (x0, y0, x1, y1) in HACHI_BOX.items():
            sub = t[y0:y1, x0:x1]; si = sheetlib.IMG[y0:y1, x0:x1].astype(int); inside = si.sum(2) < 720
            mn, mx = si.min(2), si.max(2); m = (mn > 110) & (mx - mn < 45) & inside   # 帯の 影の 面（min 110〜140）も 入れる（髪は max 20〜70、はだは 赤みで はずれる）
            if vn == 'side':   # 横の絵: 頭の うしろの 外（結び目・たれは 背景の 上）と、目の 白（y 140 から）は うめない
                m[:, CXS + 58 - x0:] = False; m[140 - y0:] = False
            for _ in range(2): m = (m | np.roll(m, 1, 0) | np.roll(m, -1, 0) | np.roll(m, 1, 1) | np.roll(m, -1, 1)) & inside
            if vn == 'side': m[:, CXS + 58 - x0:] = False; m[140 - y0:] = False
            cp = sub.copy(); diffuse(cp, inside & ~m, 80, ((1, 0), (-1, 0), (0, 1), (0, -1))); sub[m] = cp[m]
        # 2 回め: うめた あとに 残った 明るい 点（帯・たれの ふちの にじみ。点線に 残り、髪の 面に 白い はん点が 出た）を もう一度 うめる
        for vn, (x0, y0, x1, y1) in HACHI_BOX.items():
            #   （点の 多くは 3 面図で 真っ白（和 720 より 上）の 細い 光で、はじめの「前景の 中」の しるしから もれていた。ここでは 箱 全部を 見る）
            sub = t[y0:y1, x0:x1]; inside = np.ones(sub.shape[:2], bool)
            mn, rg = sub.min(2), sub.max(2) - sub.min(2); m = (mn > 95) & (rg < 60)
            if vn == 'side': m[138 - y0:, :CXS - 40 - x0] = False; m[:, :CXS - 70 - x0] = False   # 目の 白と、おでこより 前（背景）
            m = (m | np.roll(m, 1, 0) | np.roll(m, -1, 0) | np.roll(m, 1, 1) | np.roll(m, -1, 1)) & inside
            if vn == 'side': m[138 - y0:, :CXS - 40 - x0] = False; m[:, :CXS - 70 - x0] = False
            cp = sub.copy(); diffuse(cp, inside & ~m, 40, ((1, 0), (-1, 0), (0, 1), (0, -1))); sub[m] = cp[m]
        # 横の絵の 頭の うしろ（Y 52 から、y 100〜195）: 結び目・たれと、背景に にじんだ その 白を 髪の 色で うめる
        #   （残すと、髪の うしろの ふちの 面が たれの 白を 拾い、耳の うしろの 髪に 白い はん点が 出た）
        x0, y0, x1, y1 = CXS + 52, 100, CXS + 100, 196; sub = t[y0:y1, x0:x1]; si = sheetlib.IMG[y0:y1, x0:x1].astype(int)
        hair = (si.max(2) < 85) & (si.sum(2) < 720); m = ~hair   # 髪は max 20〜70。たれの 影の 面（max 98〜120）を 髪に 数えると、たれの 灰色が ひろがった
        cp = sub.copy(); known = hair.copy()
        diffuse(cp, known, 120, ((1, 0), (-1, 0), (0, 1), (0, -1))); sub[m] = cp[m]
        # 正面・うしろの絵の 手首の 体がわ: そでの 中の 暗い 色（正面 x 113〜128・y 380〜405）を、となりの はだで うめる
        #   （手首の 面が それを 拾い、手首に 暗い 切れこみが 出た）。そで口の 線（(85,366)→(152,412)）より 2 px 下だけ
        for back in (False, True):
            for y in range(372, 414):
                xs = range(80, 170) if not back else range(CXB + CXF - 80, CXB + CXF - 170, -1)   # うしろの絵は 左右を うつして 読む
                row = [(x, t[y, x].astype(int)) for x in xs]
                sk = [i for i, (x, c) in enumerate(row) if c[0] - c[2] >= 45 and c[0] > 120]
                if len(sk) < 4: continue
                i1 = sk[-1]; col = np.mean([row[i][1] for i in sk[-5:-1]], 0)
                for i in range(i1 + 1, min(i1 + 14, len(row))):
                    x, c = row[i]; xf = x if not back else CXF + CXB - x   # 正面の絵の 列に なおして そで口の 線と くらべる
                    if c.sum() > 330 or y < 366 + (xf - 85) * 46 / 67 + 2: break
                    t[y, x] = col
        # 横の絵の 手は 胴の 前に あり、ふちの まわりは 白い 背景で なく 上着の 紺。手の ふちの 面が それを 拾い、指の うしろに こい すじが
        #   出たので、はだを 行ごとに 前と うしろへ 4 px のばす（見本の ごへい）。指の あいだの すきまは となりの はだを 暗くした 影の 線に、
        #   指先は 下へ 4 px
        x0, y0, x1, y1 = ARM_BLEED; sub = t[y0:y1, x0:x1]; si = sub.astype(int)
        sk = (si[..., 0] > 165) & (si[..., 0] - si[..., 2] > 30) & (si[..., 1] > 110) & (si[..., 0] < 252)
        comp = np.zeros(sk.shape, bool); comp[ARM_SEED[1] - y0, ARM_SEED[0] - x0] = True
        for _ in range(400):   # 種から つながった はだ だけ
            g = comp | np.roll(comp, 1, 0) | np.roll(comp, -1, 0) | np.roll(comp, 1, 1) | np.roll(comp, -1, 1); g &= sk
            if (g == comp).all(): break
            comp = g
        LR = {}
        for yy in range(y1 - y0):
            cs = np.nonzero(comp[yy])[0]
            if len(cs) >= 4: LR[yy] = (cs.min(), cs.max(), si[yy, cs.min() + 2:cs.min() + 6].mean(0), si[yy, cs.max() - 5:cs.max() - 1].mean(0))
        for yy, (l, r, cl, cr) in LR.items():
            nl = [LR[k] for k in range(yy - 3, yy + 4) if k in LR and k + y0 >= ARM_BLEED_Y[0]] or [LR[yy]]
            nr = [LR[k] for k in range(yy - 3, yy + 4) if k in LR and k + y0 >= ARM_BLEED_Y[1]] or [LR[yy]]
            fl = np.mean([v[2] for v in nl], 0); fr = np.mean([v[3] for v in nr], 0)
            lo = min(v[0] for v in nl) - 4; hi = max(v[1] for v in nr) + 4
            if yy + y0 >= ARM_BLEED_Y[0]: sub[yy, max(lo, 0):l + 2] = fl
            if yy + y0 >= ARM_BLEED_Y[1]: sub[yy, r - 1:hi + 1] = fr
        for yy in range(440 - y0, y1 - y0):
            cs = np.nonzero(comp[yy])[0]
            if len(cs) < 4: continue
            for xx in range(cs.min() + 1, cs.max()):
                if not comp[yy, xx]:
                    a = cs[cs < xx].max(); b = cs[cs > xx].min(); sub[yy, xx] = (sub[yy, a].astype(float) + sub[yy, b]) / 2 * .72
        for xx in range(sub.shape[1]):
            rs = np.nonzero(comp[:, xx])[0]
            if len(rs) and rs.max() + y0 >= 462: r = rs.max(); sub[r:r + 5, xx] = sub[r - 1, xx]
        # 黒い 髪も 髪の 色の 所に 入れる（共通の しるしは 茶の 髪 r − b > 15 で、黒い 髪の 面が 毛先の 見本色＝はだの 影の 茶に なった）
        ti = t.astype(int); R.HAIRM |= (ti.max(-1) < 150) & (np.abs(ti[..., 0] - ti[..., 2]) < 25)
    def pre(self, F, R):
        if F.nm == 'hachi':
            if F.sol is not None: return   # 帯の 上・下の かべ（1 色。写した 絵に 入れると UV が 絵の 外へ ずれて 黒い すじに なった）
            # はちまき: 帯は 四角の 中心の 方位、結び目・たれは 面の 向きで 絵を 分け、写した 絵（テクスチャの 下）を 使う
            n = F.n
            if F.fi in HB_OUT:
                m = F.V.mean(0); az = math.degrees(math.atan2(m[0], -(m[1] + 4)))
                # 帯の 上・下の ふちの 点は 帯の まん中へ 2 割 寄せて 写す（絵の 帯の ふちの こい 線・髪を 拾わない）
                rows_ = [GROUND - v[2] for v in F.V]; mid = band_top(m[1]) + 13.75; rows_ = [r + (mid - r) * .2 for r in rows_]
                if abs(az) <= 50: vn, xs = 'front', [CXF + v[0] for v in F.V]
                elif abs(az) >= 130: vn, xs = 'back', [CXB - v[0] for v in F.V]
                else: vn, xs = ('left' if az > 0 else 'right'), [CXS + v[1] for v in F.V]
            else:
                rows_ = [GROUND - v[2] for v in F.V]
                if abs(n[0]) > abs(n[1]) * 1.2: vn, xs = ('left' if n[0] > 0 else 'right'), [CXS + v[1] for v in F.V]
                else: vn, xs = 'back', [CXB - v[0] for v in F.V]
            F.vn, F.xs, F.ys, F.cos = vn, xs, rows_, 1
            self.hp['side' if vn in ('left', 'right') else vn].faces.add((F.nm, F.fi)); return
        if F.nm == 'torso' and F.fi in TORSO_BODY and F.sol is None:
            # 胴は、胴の まわりの 方位で 前半分は 正面の絵、うしろ半分は うしろの絵（見本の ごへい）。横の絵は そで・手が 胴の 前に あるので
            #   使わない（胴の 横に はだ色の 手の かげが 出た）。横へ 回る 所は はばを 点ごとの 方位で しぼる（±50° で 1、真横で 0.8）。
            #   前か うしろかは 四角（2 つの 三角形）の 中心で 決める
            q = TORSO_BODY.start + (F.fi - TORSO_BODY.start) // 2 * 2
            m = np.array(F.P['v'], float)[F.P['f'][q] + F.P['f'][q + 1]].mean(0)
            def kx(v, back):
                a = abs(math.degrees(math.atan2(v[0], -(v[1] + 8)))); a = 180 - a if back else a
                return 1 if a <= 50 else max(.8, 1 - .2 * (a - 50) / 40)
            if m[1] < -8: F.vn, F.xs = 'front', [CXF + kx(v, False) * v[0] for v in F.V]
            else: F.vn, F.xs = 'back', [CXB - kx(v, True) * v[0] for v in F.V]
            F.ys = [GROUND - v[2] for v in F.V]; F.cos = 1; return
        if F.nm[:-1] == 'upper' and F.fi in SLEEVE_F[F.nm[-1]] and F.sol is None:
            # そでの 外: 面の 向きで 絵を 分ける（外を 向く 面は 横の絵、前は 正面、うしろは うしろの絵。見本の ごへい）。
            #   体を 向く 内がわの 面は 横の絵に しない（横の絵の その 所は 手前の うで）
            n = F.n; sg = 1 if F.nm[-1] == 'L' else -1
            if abs(n[0]) >= abs(n[1]) and n[0] * sg > 0: F.vn, F.xs = ('left' if n[0] > 0 else 'right'), [CXS + v[1] for v in F.V]
            elif n[1] < 0: F.vn, F.xs = 'front', [CXF + v[0] for v in F.V]
            else: F.vn, F.xs = 'back', [CXB - v[0] for v in F.V]
            F.ys = [GROUND - v[2] for v in F.V]; F.cos = 1; return
        if F.nm == 'torso' and F.fi in BAND_TOP:
            # えりの 帯の 上の 面: 帯の まん中の 線へ 寄せた 点で 写す（絵の ふちの こい 線・下着・はだ・上着を 拾わない）。面の 向きの 方位で 絵を 分ける
            V = np.array([BAND_PULL[i] for i in F.P['f'][F.fi]]); n = F.n; az = math.degrees(math.atan2(n[0], -n[1]))
            if abs(az) <= 50 or F.fi in BAND_FRONT: F.vn, F.xs = 'front', [CXF + v[0] for v in V]
            elif abs(az) >= 130: F.vn, F.xs = 'back', [CXB - v[0] for v in V]
            else: F.vn, F.xs = ('left' if az > 0 else 'right'), [CXS + v[1] for v in V]
            F.ys = [GROUND - v[2] for v in V]; F.cos = 1; return
        if F.nm == 'head' and F.fi in MAGE_F:
            # まげ: 面の 向きで 横・うしろ・正面の 絵（横の絵に かたまりの 形が いちばん よく 描いてある）
            n = F.n
            if abs(n[0]) >= abs(n[1]) or n[2] > .75: F.vn, F.xs = ('left' if n[0] >= 0 else 'right'), [CXS + v[1] for v in F.V]
            elif n[1] > 0: F.vn, F.xs = 'back', [CXB - v[0] for v in F.V]
            else: F.vn, F.xs = 'front', [CXF + v[0] for v in F.V]
            F.ys = [GROUND - v[2] for v in F.V]; F.cos = 1; return
        if F.nm == 'head' and F.fi in F.P['hair']:
            # 髪: 面の 向きの 方位で 絵を 分ける（前 ±45°・うしろ ±45°・横。見本の ごへい）
            n = F.n; az = math.degrees(math.atan2(n[0], -n[1]))
            if abs(az) <= 45: F.vn, F.xs = 'front', [CXF + v[0] for v in F.V]
            elif abs(az) >= 135: F.vn, F.xs = 'back', [CXB - v[0] for v in F.V]
            else: F.vn, F.xs = ('left' if az > 0 else 'right'), [CXS + v[1] for v in F.V]
            F.ys = [GROUND - v[2] for v in F.V]; F.cos = 1; return
        if F.nm != 'head' or F.fi not in HEAD_LOFT: return
        sol = head_solid(F.fi)
        if sol is JAW_UNDER and F.n[2] > -.45: sol = NECK_S   # あごの 線の うしろでも 横を 向く 面は 首の 横
        if sol is not None: F.sol = sol; return
        # はだの 面は 頭の まわりの 方位で 絵を 分ける（前 ±50°・うしろ ±50°・横。見本の ごへい・たけ）。
        #   口より 下（y 198 から）は 面の 向きで 分ける（前より 横を 向く 面は 横の絵）
        m = F.V.mean(0); az = math.degrees(math.atan2(m[0] - FACE_C, -(m[1] + 4)))
        if GROUND - m[2] >= 198: az = 0 if -F.n[1] >= abs(F.n[0]) else 90 * np.sign(m[0])
        if abs(az) <= 50: F.vn, F.xs = 'front', [CXF + v[0] for v in F.V]
        elif abs(az) >= 130: F.vn, F.xs = 'back', [CXB - v[0] for v in F.V]
        else: F.vn, F.xs = ('left' if m[0] > 0 else 'right'), [CXS + v[1] for v in F.V]
        F.ys = [GROUND - v[2] for v in F.V]; F.cos = 1

finish(YasukeRules())
