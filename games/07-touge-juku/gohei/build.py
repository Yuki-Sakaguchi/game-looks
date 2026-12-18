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


# ---- 頭: はだの頭（顔・あご・首）＋ 鼻・耳（髪・笠は 次の 段。見本は たけ take/build.py・げんじい genji/build.py の 頭）----
# 顔は 輪の はばからは 作らず、3 面図の 陰影の 面の切りかわりを 読んで 点を 置く（.claude/skills/lowpoly-model/reference/face-hair.md）。
#   正面の絵（顔の 中心 x 277。鼻 263〜292、目の 中心 249・304、あご先 255〜298）:
#     まゆ y 128〜140、目 y 145〜158、鼻先 y 165〜178（小鼻 ±14）、鼻の 下の 影 y 178〜182、口 y 188、下くちびる y 196〜200、あご先の 下 y 217。
#     顔の はだの はば（中心から）: y 130〜165 で ±51（その 外は もみあげの 髪 ±51〜65）、175 で ±48、185 で ±45.5、195 で ±40.5、205 で ±31、210 で ±25、214 で ±22。
#     耳は 外の はし ±74（y 150〜165）、y 140〜180。首は y 240 で ±28（えりの 合わせ目 y 250 から 下は クリームの えりの 中）。
#   横の絵（Y = x − 688）: おでこ −79（y 120〜135、笠の ふちの 下）・目の 所 −77・鼻の 根もと −78（y 148）→ 鼻先 −90（y 170〜176）→ 鼻の 下 −74（y 179）。
#     上くちびる −79（y 186）・口 −77（y 190）・あご −76（y 200）→ −74（y 210）→ あご先の 下 y 217（Y −72〜−43 で ほぼ 水平）。
#     あごの 線（ひげの 明るい 面の 下の はし・その 下の 影の すじ）: (Y −16, y 188) → (−25, 198) → (−33, 206) → (−43, 213)。
#     首の 前 −40（y 220〜232）、うなじ 30〜34（y 198〜205、髪の 下）。耳は Y −13〜11、y 140〜180（耳たぶ y 178〜181）。うしろの絵で うなじの はば ±36（y 205）。
#   あごの線（3D）は 正面の はばと 横の 線を 合わせた: (X 45, Y −16, y 188) → (40, −25, 198) → (33, −33, 206) → (26, −42, 211) → (22, −52, 214) → あご先の 角 (18, −65, 216)。
#   段ごとに、あごの線の 点（188 は 6、198・206 は 5、211 は 4、215 は 3）より 前は 顔の 面、うしろは あごの下・首へ すぼめる（たけと 同じ 作り）。
head = part('head', 'torso', (0, -4, GROUND - NECK))
FACE_C = 1      # 顔の 中心の ずれ（正面の絵。鼻と 目の 中心は x 277、体は 276）
FACE_L = 1.0
def skull_row(W, F, B):   # 笠と 髪の 下に かくれる 段
    return [(0, -F), (.28 * W, -.98 * F), (.52 * W, -.92 * F), (.72 * W, -.8 * F), (.86 * W, -.62 * F), (.95 * W, -.42 * F), (W, -.18 * F),
            (W, .05 * B), (.98 * W, .25 * B), (.9 * W, .5 * B), (.55 * W, .85 * B), (0, B)]
# 首: 正面で ±30、横で のど Y −40・うなじ 32（うしろの絵で うなじは ±36 と 広い）
NECK_G = [(0, -40), (11, -39), (20, -35), (26, -28), (30, -19), (32, -9), (32, 1), (32, 11), (32, 19), (27, 27), (14, 31), (0, 32)]
# 首の 付け根: 正面の絵で えりの 中の はだは y 245 で ±34、下着の 上の ふち（y 252）の 所で 胸の 前 Y −50 へ 前に 出る
NECK_G2 = [(0, -43), (11, -42), (20, -38), (26, -31), (30, -22), (32.5, -11), (33, 0), (33, 11), (32, 19), (27, 27), (14, 31), (0, 32)]
NECK_B = [(0, -49), (12, -48), (22, -44), (28, -37), (32, -27), (34, -14), (35, 0), (35, 12), (33, 21), (28, 29), (14, 33), (0, 34)]
# 1 段 12 点（半分）: 0 前の まん中、1〜3 顔の面、4 顔の ふち、5〜6 こめかみ・ほおの横、7〜8 耳の つけ根（前・うしろ）、9 耳の うしろ、10 うしろの横、11 うしろの まん中
SKIN_ROWS = [   # (絵の行 y, 半分の点, 顔の段か)
    (80, skull_row(24, 34, 30), 0), (90, skull_row(40, 56, 44), 0), (101, skull_row(50, 72, 50), 0),
    (112, [(0, -77), (16, -75.5), (31, -69), (42, -58), (49, -45), (53, -30), (55, -14), (55, -2), (55, 16), (53, 32), (35, 48), (0, 53)], 1),   # おでこの 上（前がみの 下）
    (122, [(0, -79), (16, -77.5), (31, -71), (42, -59), (49, -46), (53, -31), (55, -15), (55, -3), (55, 16), (53, 33), (35, 49), (0, 54)], 1),
    (132, [(0, -79.5), (16, -78.5), (31, -72), (43, -59), (50, -45), (53, -30), (54, -15), (54, -3), (54, 16), (52, 32), (34, 48), (0, 53)], 1),   # まゆの 骨
    (142, [(0, -77.5), (16, -74), (31, -69), (43, -57), (50, -43), (53, -29), (54, -14), (54, -3), (53, 16), (51, 31), (34, 47), (0, 52)], 1),   # 目の 上（まゆの 骨より 4 px 奥）
    (152, [(0, -77), (16, -73.5), (31, -68.5), (43, -56.5), (50, -42), (53, -28), (53.5, -13), (53.5, -3), (53, 15), (50, 29), (33, 45), (0, 50)], 1),   # 目
    (164, [(0, -77), (16, -75), (31, -70), (43, -58), (49, -43), (51.5, -28), (52.5, -13), (52.5, -3), (51, 14), (48, 27), (32, 42), (0, 47)], 1),   # ほお骨（目の 下で 前へ 張る）
    (177, [(0, -78), (16, -75.5), (30, -68), (41, -55), (47, -41), (49, -27), (50, -13), (50, -3), (48, 11), (44, 23), (30, 37), (0, 41)], 1),   # 鼻の 下・耳たぶ
    (188, [(0, -79), (15, -76), (28, -68), (38, -56), (43.5, -43), (45.5, -30), (45, -16), (41, -5), (38, 7), (37, 18), (28, 31), (0, 37)], 1),   # 上くちびる（6 が あごの 角）
    (198, [(0, -77), (14, -74.5), (26, -67.5), (34, -57), (38.5, -45), (40, -25), (36, -13), (33, 0), (32, 12), (32, 21), (25, 29), (0, 33)], 1),   # 口の 下（5 が あごの線）
    (206, [(0, -76), (12, -74.5), (22, -69), (29, -59), (32, -46), (33, -33), (32, -22), (32, -10), (32, 3), (32, 17), (26, 27), (0, 31)], 1),
    (211, [(0, -75), (10, -74), (19, -69.5), (24, -60), (26, -42), (29, -31), (31, -19), (32, -7), (32, 5), (32, 18), (27, 27), (0, 31)], 1),   # 4 が あごの線
    (215, [(0, -73), (9, -72), (16, -68), (21, -56), (24, -45), (27, -36), (30, -24), (32, -11), (32, 3), (32, 18), (27, 27), (0, 31)], 1),   # あご先（3 が あごの線）
    (219, [(0, -44), (10, -43), (18, -40), (23, -34), (27, -27), (30, -19), (32, -9), (32, 1), (32, 11), (32, 19), (27, 27), (0, 32)], 1),   # あご先の 下（横の絵で ほぼ 水平）→ のど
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

# 鼻: 目の あいだから 鼻先へ 三角の 出っぱり（正面の絵で はしら ±8・y 145〜160、鼻先と 小鼻 ±14・y 165〜178、鼻の 下の 影 y 178〜182。
#   横の絵で 根もと −78（y 147）→ 鼻先 −90（y 172）→ 小鼻の 下 −80（y 178）→ 鼻の 下 −74）
NZ = lambda y: GROUND - y
nose = [(FACE_C, -78.5, NZ(146)), (FACE_C - 6, -78.5, NZ(163)), (FACE_C + 6, -78.5, NZ(163)), (FACE_C, -90.5, NZ(172)),
        (FACE_C - 13, -79.5, NZ(178)), (FACE_C + 13, -79.5, NZ(178)), (FACE_C, -81, NZ(180))]
o = len(head['v']); head['v'] += nose; f0 = len(head['f'])
head['f'] += [[o + a, o + b, o + c] for a, b, c in ((0, 1, 3), (1, 4, 3), (0, 3, 2), (2, 3, 5), (3, 4, 6), (3, 6, 5))]
head.setdefault('oref', {}).update({i: np.array([FACE_C, -55, NZ(165)]) for i in range(f0, len(head['f']))}); NOSE_F = set(range(f0, len(head['f'])))
# 耳: 頭の横から 外へ 出た 板（正面の絵で 外の はし ±74・y 140〜180。横の絵で Y −13〜11、上 y 140、耳たぶ y 181。うしろの絵で ±67。
#   正面と うしろの絵で はばが ちがうので、外の はしは あいだの ±72）
for sg in (1, -1):
    ear = [(52, -10, NZ(143)), (50, -7, NZ(180)), (64, -5, NZ(139)), (72, 8, NZ(152)), (69, 8, NZ(170)), (58, -2, NZ(182)), (63, 0, NZ(160))]
    o = len(head['v']); head['v'] += [(sg * x, yy, z) for x, yy, z in ear]; f0 = len(head['f'])
    head['f'] += [[o + a, o + b, o + c] for a, b, c in ((0, 2, 1), (2, 3, 1), (3, 4, 1), (4, 5, 1), (2, 6, 3), (3, 6, 4), (4, 6, 5))]
    head.setdefault('oref', {}).update({i: np.array([0, 10, NZ(165)]) for i in range(f0, len(head['f']))})
    head.setdefault('twoside', []).extend(range(f0, len(head['f'])))

# ---- 髪の殻: はだの頭に かぶせる 別の 殻（見本は たけ take/build.py の 髪）。上は 笠の 中に かくれるので、見えるのは 笠の ふちの 下だけ ----
# 外の形（とげを のぞいた ふくらみ。前半分と うしろ半分で はばを 分ける）:
#   正面の絵の もみあげの 外 ±64（y 116〜150）→ ±62（160）。うしろの絵の 髪の はば ±55（y 150）→ ±47（170）→ ±39（182）。
#   横の絵の 前（前がみ）−80（y 115〜125）、うしろ 54（y 140〜150）→ 42（175）→ 34（190）。
HAIR_ENV = [   # (y, 前半分の はば, うしろ半分の はば, 前, うしろ)
    (88, 40, 38, 52, 40), (96, 54, 50, 72, 50), (106, 60, 54, 79, 54), (116, 63, 56, 81, 56), (130, 64, 56, 81, 55),
    (145, 64, 55, 80, 54), (160, 62, 51, 78, 51), (175, 58, 44, 74, 43), (190, 52, 38, 70, 36), (204, 46, 33, 66, 34)]
HP = 2.3
def env_dims(y): return [interp([(r[0], r[i]) for r in HAIR_ENV], y) for i in (1, 2, 3, 4)]
def env_pt(phi, y):
    WF, WB, F, B = env_dims(y); s, c = math.sin(phi), math.cos(phi)
    return np.array([(WF if c >= 0 else WB) * sup(s, HP), -(F if c >= 0 else B) * sup(c, HP)])
def env_phi(X, Y, y):
    WF, WB, F, B = env_dims(y)
    a = math.copysign(abs(X / (WF if Y <= 0 else WB)) ** (HP / 2), X); b = math.copysign(abs(Y / (F if Y <= 0 else B)) ** (HP / 2), -Y)
    return math.atan2(a, b)
# 下ふち: 前の まん中から 人の左 → うしろ → 人の右 → 前 へ ひと回り。(X, Y, 絵の行 y)。Y が ('f', d) なら 顔の 面の d px 前。X は 体の 中心 x 276 から。
#   前がみ（正面の絵。笠の ふちの 下 y 109 から 見える 短い 房）: 毛先 (x 233, y 123)・(258, 121)・(276, 121)・(318, 126)、
#     すきまの おでこ (248, 112)・(266, 113)・(285〜305, 113)。横の絵で 前がみの 前は Y −80（y 115〜125）。
#   もみあげ（正面の絵で 顔の ふち ±50 から 外、横の絵で 前の ふち Y −38（y 125）→ −33（150）→ 毛先 (−23, y 170)、うしろの ふちは 耳の 前 Y −13）
#   → 耳の 上（y 134〜138）→ 耳の うしろ（横の絵で 髪の 前の ふち Y 9 を y 180 まで、下の ふちは (Y 17, y 186) → (30, 198)）
#   → えりあし（うしろの絵の 毛先 x 1040・1057・1068・1088・1103 の y 198・199・203・200・193、すきま x 1047・1062・1078・1095 の y 190・195・193・192。
#     X = 1067 − x）。Y は はだの うしろの 面の 3〜4 px 外。
F_ = lambda d: ('f', d)
HAIR_EDGE_L = [(0, F_(4.5), 121), (9, F_(1.5), 113), (29, F_(1.5), 112), (42, F_(4), 126), (47, F_(1.5), 121),   # 前がみ（人の左）
               (51, -36, 140), (53, -32, 158), (57, -24, 171), (59, -16, 152), (61, -13, 140),                      # もみあげ: 前の ふち → 毛先 → 耳の 前を 上へ
               (64, -6, 135), (65, 3, 133), (62, 10, 138), (57, 12, 155), (53, 14, 178),                             # 耳の 上 → 耳の うしろ
               (46, 18, 187), (37, 25, 192), (27, 32, 198), (20, 34, 190), (10, 36, 199), (5, 36, 195)]             # 耳の うしろの 下 → えりあし
HAIR_EDGE_C = [(-1, 37, 203)]
HAIR_EDGE_R = [(-11, 36, 193), (-21, 34, 200), (-28, 32, 192), (-36, 27, 194), (-46, 18, 187), (-53, 14, 178),
               (-57, 12, 155), (-62, 10, 138), (-65, 3, 133), (-64, -6, 135),
               (-61, -13, 140), (-59, -16, 152), (-57, -24, 171), (-53, -32, 158), (-51, -36, 140),                  # 耳の 前 → もみあげの 毛先 → 前の ふち
               (-48, F_(1.5), 122), (-43, F_(4), 124), (-28, F_(1.5), 112), (-18, F_(4.5), 121), (-10, F_(1.5), 113)]   # 前がみ（人の右）
def edge_pt(X, Y, y):
    if isinstance(Y, tuple): return (X, on_face(X, y, Y[1]), y)
    return (X, Y, y)
HAIR_EDGE = [edge_pt(*e) for e in HAIR_EDGE_L + HAIR_EDGE_C + HAIR_EDGE_R]
HAIR_RINGS = [(88, 6, 0), (96, 10, .5), (104, 16, 0)]   # (絵の行 y, 点の数, ずらし)。笠の 中に かくれるので 点は 少ない。てっぺんの点は y 82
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
top = len(head['v']); head['v'].append((0, -8, GROUND - 82))   # てっぺん（笠の 中）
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
head['under'] = set(range(f0 + (nb - 1) * 2 * nc, f0 + nb * 2 * nc))   # 髪の うら: 影の こげ茶

# ---- 笠: うしろへ かたむいた 16 角の 円すい（外の 面・ふちの 厚み・うらの 面）。頭の 子の 部品 ----
#   横の絵: てっぺん (Y 2, y 43)、つばの 前の はし (Y −147, y 107)、うしろの はし (Y 119, y 155)。正面の絵では 前の はしが y 109、
#     うしろの絵では うしろの はしが y 146 なので、つばの 面は 前が 上がる 7.5° の かたむき（前 y 111・うしろ 146）、中心 (Y −14, y 128.5)、
#     半径 136（正面の絵で つばの はし x 137〜413、y 125〜133）。9.2°（横の絵の まま）では、正面から 顔の 横に つばの うらが 大きく 見えすぎた。
#   つばの ふちは 厚い（正面の絵で 横の はしが y 125〜133）。正面の絵で 顔の 横の 暗い 帯（y 118〜145）は、頭の うしろの つばの うら。
hat = part('hat', 'head', (0, -4, GROUND - NECK))
HT = math.radians(7.5); HAT_C = np.array([0, -14, GROUND - 128.5]); HAT_R = 136; HAT_NS = 16
HAT_U, HAT_V, HAT_N = np.array([1., 0, 0]), np.array([0, math.cos(HT), -math.sin(HT)]), np.array([0, math.sin(HT), math.cos(HT)])
HAT_H = (GROUND - 43 - HAT_C[2]) / math.cos(HT)   # 軸に そった 高さ（てっぺんが y 43）
def hat_pt(phi, r, h):   # 方位 phi（0 が 前、人の 左が +）・軸から r・つばの 面から 軸に そって h
    return tuple(HAT_C + r * (math.sin(phi) * HAT_U - math.cos(phi) * HAT_V) + h * HAT_N)
HAT_PH = [2 * math.pi * (k + .5) / HAT_NS for k in range(HAT_NS)]
o = len(hat['v']); hat['v'].append(tuple(HAT_C + HAT_H * HAT_N))   # てっぺん
hat['v'] += [hat_pt(p, HAT_R, 0) for p in HAT_PH] + [hat_pt(p, HAT_R - 3, -6) for p in HAT_PH]   # つばの ふち（上）・ふちの 下
ia = len(hat['v']); hat['v'].append(tuple(HAT_C + (HAT_H - 5) * HAT_N))   # うらの てっぺん（外より 5 px 下）
R0 = [o + 1 + k for k in range(HAT_NS)]; R1 = [o + 1 + HAT_NS + k for k in range(HAT_NS)]
f0 = len(hat['f'])
for k in range(HAT_NS):
    a, b = k, (k + 1) % HAT_NS
    hat['f'].append([o, R0[a], R0[b]])                                    # 外の 面
HAT_OUT = range(f0, len(hat['f']))
for k in range(HAT_NS):
    a, b = k, (k + 1) % HAT_NS
    hat['f'] += [[R0[a], R1[a], R1[b]], [R0[a], R1[b], R0[b]]]           # ふちの 厚み
HAT_RIM = range(HAT_OUT.stop, len(hat['f']))
for k in range(HAT_NS):
    a, b = k, (k + 1) % HAT_NS
    hat['f'].append([ia, R1[a], R1[b]])                                   # うら
HAT_IN = range(HAT_RIM.stop, len(hat['f']))
hat['oref'] = {i: HAT_C for i in list(HAT_OUT) + list(HAT_RIM)}           # 外と ふちは つばの 中心から 外へ
hat['oref'].update({i: HAT_C + (HAT_H + 60) * HAT_N for i in HAT_IN})    # うらは 下・内へ 向く（笠の 上の 点から 外へ）
HAT_UNDER = (111, 84, 54)   # つばの うら（正面の絵 x 180〜205・y 134〜142）
HAT_RIM_C = (145, 113, 74)   # つばの ふちの 厚み（うしろの絵 x 1180・y 136〜141 と x 1060・y 145〜148 の あいだ）
hat['solid'] = {i: HAT_UNDER for i in HAT_IN}; hat['solid'].update({i: HAT_RIM_C for i in HAT_RIM})
HAT_TIP = np.array(hat['v'][o], float)

# あごひも: 笠の うらの 横から もみあげの 上・あごの 線に そって あごの 下で 結ぶ ひも（4 角の 細い 筒）と、結び目から たれる 2 本の はし。
#   正面の絵: (x 222, y 118) → (227, 165) → (240, 200) → (262, 218) → 結び目 (277, 222)。はしは x 262〜272・282〜292 を y 245 まで。
#   横の絵: (x 675, y 118〜150) → (673, 165) → (669, 185) → (665, 200) → (658, 210) → (651, 217) → 結び目 Y −48・y 221。はしは のどの 前（Y −56〜−43、y 243 まで）に たれる。
#   上は 耳の すぐ 前（Y −13）で もみあげの うしろの ふちに のり、その下は はだの 2.5〜3 px 外を あごの 線へ 下りる（正面の絵の X と 横の絵の Y の 両方に 合う）。
def tube(P, path, r=1.8, cap=True):
    """path に そった 4 角の 筒（はしは ふた）"""
    path = [np.array(q, float) for q in path]; rings_t = []; cens = []
    for i, q in enumerate(path):
        t = path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]; t /= np.linalg.norm(t)
        a = np.cross(t, [0, -1., 0]) if abs(t[1]) < .9 else np.cross(t, [1., 0, 0]); a /= np.linalg.norm(a); b = np.cross(t, a)
        rings_t.append([tuple(q + r * (math.cos(th) * a + math.sin(th) * b)) for th in (0, math.pi / 2, math.pi, 3 * math.pi / 2)]); cens.append(q)
    f0 = len(P['f']); loft_c(P, rings_t, cens, cap0=cap, cap1=cap); return range(f0, len(P['f']))
CORD_F = []
for sg in (1, -1):
    path = [(sg * x, yy, GROUND - y) for x, yy, y in ((58, -14, 112), (63, -14, 130), (62, -15, 145), (57, -17, 160), (53, -19, 172), (48, -22, 185),
                                                     (42.5, -27, 198), (35, -38, 208), (25.5, -47, 214), (13, -50, 220), (4, -50, 222))]
    CORD_F.append(tube(hat, path))
    path = [(sg * x, yy, GROUND - y) for x, yy, y in ((3, -51, 224), (5, -52, 234), (8, -50, 245))]
    CORD_F.append(tube(hat, path))
KNOT = [(0, -50, 222, 5, 4)]   # 結び目（小さな 玉。正面の絵 x 271〜285・y 219〜228、横の絵 x 636〜645・y 218〜224）
for X, Y, y, w, h in KNOT:
    rings_k = [ring(X, Y, GROUND - yy, w * s_, w * s_, h * s_, h * s_, 6, 2) for yy, s_ in ((y - 3.5, .5), (y - 1.5, 1), (y + 1.5, 1), (y + 3.5, .5))]
    f0 = len(hat['f']); loft(hat, rings_k, cap0=True, cap1=True); orient_vote(hat, f0, np.array([X, Y, GROUND - y])); CORD_F.append(range(f0, len(hat['f'])))
CORD = (150, 124, 90)        # ひもの 明るい 所（正面の絵 x 222〜226・y 160〜195）
CORD_D = (104, 80, 54)       # ひもの ふちの 暗い 線（正面の絵 x 220・y 160）
for rg in CORD_F[:4]:   # 筒の 面は 4 つの 側を 1 つ おきに 明るい・暗い（どの 向きから 見ても 明るい 所と 暗い ふちが ならび、絵の ひもに なる）
    for i in rg: hat['solid'][i] = CORD if ((i - rg.start) // 2) % 2 == 0 else CORD_D
for i in CORD_F[4]: hat['solid'][i] = CORD

# あごの下・首の 色（3 面図で はかる）
JAW_UNDER = (98, 76, 55)     # あごの下の 影（横の絵 x 628〜648・y 214〜218。正面の絵の あご先の 下 x 262〜272・y 218〜226 は (101, 74, 53)）
NECK_S = (193, 149, 121)     # 首の 横（横の絵 x 672〜690・y 202〜212）
NECK_F = (142, 105, 78)      # 首の 前（正面の絵 x 262〜290・y 226〜240。あごの 影の 中）
def head_solid(fi):
    """はだの頭の loft の面が、あごの下・首なら その色（段と 点の番号で 決める）"""
    j = fi - HEAD_LOFT.start; n = 22
    if j < 0 or j >= (len(SKIN_ROWS) - 1) * 2 * n: return None
    i, k = j // (2 * n), (j % (2 * n)) // 2; y0 = SKIN_ROWS[i][0]
    hk = lambda q: q if q <= 11 else 22 - q
    a, b = sorted((hk(k), hk((k + 1) % n)))
    if y0 == 215: return JAW_UNDER if b <= 7 else NECK_S   # あご先の 下（ほぼ 水平の 面）
    if y0 == 219: return NECK_F if b <= 3 else NECK_S   # あごの 下の 影の 中（y 219〜228）
    # その 下の 首の 前は 絵を 写す（正面の絵で えりの 中の 首は 明るい はだ (226, 182, 151)。絵の あごひもの はしは うめてある）。
    #   首の 横は 1 色（横の絵では 首の 横に えりが 描いてあり、写すと 正面から えりの 中の 首の 横が 青く 見えた）
    return None if b <= 3 else NECK_S

# ---- 胴: 首から 腰まで（見本は たけ take/build.py・おかみ okami/build.py の 胴の 上と えり）----
#   ごへいの 上着は 打ち合わせの えり（人の左の 身ごろが 上）。えりの 帯は 上着と 同じ 青で、両の ふちが こい 線。えりの 中に 首の はだと クリームの 下着が 見える。
torso = part('torso', 'root', (0, 0, GROUND - HIP))
def half_ring(pts, n=14):
    """前の まん中から 人の左を 通って うしろの まん中への 線 (X, Y, 行) を、ring() と 同じ 方位（前から 人の左へ）で n 点の 輪に する（左右 対称）"""
    P = np.array(pts, float); az = np.arctan2(P[:, 0], -P[:, 1]); out = []
    for k in range(n):
        t = 2 * math.pi * (k + .5) / n; tt = t if t <= math.pi else 2 * math.pi - t; sg = 1 if t <= math.pi else -1
        i = min(max(np.searchsorted(az, tt) - 1, 0), len(P) - 2); u = (tt - az[i]) / (az[i + 1] - az[i]); q = P[i] + (P[i + 1] - P[i]) * u
        out.append((sg * q[0], q[1], GROUND - q[2]))
    return out
# T0: えりの 内の ふち（はだと 上着の さかい）。前は 下着の 上の ふち（正面の絵 y 252、x 246〜306）を 横切る。
#   正面の絵: えりの 内の ふちは y 215 で ±38.5、245 で ±34、250 で ±31。
#   横の絵: (Y 36, y 204) → (12, 208) → (−2, 217) → (−16, 225) → (−28, 232) → (−38, 238) → (−48, 248)。
#   うしろの絵: えりの 上は y 210（±40）。うしろの 高さは 横と うしろの絵で 6 px ちがうので あいだの y 207
T0_PTS = [(0, -50, 252), (14, -50, 252), (28, -49, 252), (32, -46, 248), (34.5, -40, 242), (36.5, -30, 234), (38.5, -17, 225), (39, -3, 217),
          (37, 12, 209), (30, 26, 207), (18, 33, 207), (0, 36, 207)]
T0 = half_ring(T0_PTS)
# 肩: 正面の絵の 外の はば y 218 で ±50.5、224 で ±61、230 で ±76.5、236 で ±91.5、242 で ±103.5（そでの 肩まで）。うしろの絵も ほぼ 同じ（222 で ±56.5、234 で ±86.5）。
#   横の絵の うしろ: y 206 で 36、218 で 40、230 で 45、242 で 51、254 で 56、266 で 58、278 で 60。前（胸）: 254 で −55、266 で −61、278 で −67、290 で −74。
T1 = half_ring([(0, -60, 264), (20, -59, 263), (36, -55, 259), (48, -48, 252), (55, -38, 244), (58, -26, 236), (59, -12, 229), (59, 2, 224),
                (57, 16, 221), (50, 28, 221), (34, 37, 221), (0, 40, 221)])
T2 = half_ring([(0, -70, 282), (30, -68, 280), (55, -60, 272), (72, -48, 262), (84, -34, 252), (92, -18, 245), (95, 0, 242), (94, 16, 242),
                (88, 32, 243), (66, 45, 245), (36, 50, 246), (0, 51, 246)])
# 胸から 腰: (行, 左右の 半分, 前, うしろ)。正面の絵の 胴は y 338 から そでと はなれる（±84）。帯（y 380〜405）は ±83、その 下は 上着の すそへ 広がる（420 で ±88.5、444 で ±94、460 で ±97.5）。
#   横の絵: 前 −78（302）・−84（326）・−89（350）・−92（374）・−93（404）、うしろ 61（302）・58（326）・55（350〜374）・48（帯）・53（420）・61（452）。
#   帯（y 386〜406）: 正面・うしろの絵で ±82、横の絵で 前 −86・うしろ 48。帯の 上で 上着が ふくらむ（376 で ±87.5、横の うしろ 55）。
#   胴は 帯の 下で 細く なって すそ（別の 部品）の 中で 閉じる（帯は 胴の 2.5 px 外に のせる）
TORSO_TAB = [(300, 90, 77, 60), (320, 87, 83, 60), (340, 85, 86, 57), (360, 85, 89, 55), (378, 85, 91, 52), (386, 81, 87, 47), (396, 79.5, 85, 46),
             (405, 79.5, 85, 46), (414, 78, 83, 45), (426, 72, 76, 40)]
TR = [T0, T1, T2] + [ring(0, 0, GROUND - r, hw, hw, f_, b_, 14, 2.2) for r, hw, f_, b_ in TORSO_TAB]
f0 = len(torso['f']); loft_c(torso, TR, [(0, -8, float(np.mean(np.array(r)[:, 2]))) for r in TR], cap0=False, cap1=True); TORSO_BODY = range(f0, len(torso['f']))
# えりの 内がわ: T0 から 首の 面へ 6 行 下りる（えりが 首から 少し はなれて 立つ すきま）
def neck_pt(X, Y, z, m=1.0):
    r = np.array([X, Y], float); r /= np.linalg.norm(r); y = GROUND - z; rs = skin_r(min(max(y, SKIN_YS[0]), SKIN_YS[-1]), r)
    return r * (rs - m)
f1 = len(torso['f']); loft(torso, [T0, [(*neck_pt(X, Y, z - 6), z - 6) for X, Y, z in T0]], cap0=False, cap1=False)
torso.setdefault('oref', {}).update({i: np.array([0, 0, GROUND - 420.]) for i in range(f1, len(torso['f']))})
TORSO_LIP = set(range(f1, len(torso['f'])))
LIP_F, LIP_S = (214, 168, 138), (176, 134, 108)   # えりの 中の はだ（正面の絵 x 276・y 245 の 明るい はだ、うしろの絵 x 1067・y 205 の 首の うしろ より 少し 暗く）
_V = np.array(torso['v'], float)
for j in TORSO_LIP:
    m = _V[torso['f'][j]].mean(0); torso.setdefault('solid', {})[j] = LIP_F if abs(math.degrees(math.atan2(m[0], -m[1]))) < 45 else LIP_S

# ---- えりの 帯: 人の右の 身ごろの はし（人の左の 帯の 下に もぐる）→ 首の うしろ → 人の左の 身ごろの はし（V の 底を こえて 人の右の 腰の 帯まで）----
#   内の ふち・外の ふちの 組を 胴の 面に のせ、2 px 浮かせた 帯（上の 面・内と 外の かべ）に する。人の左の 帯は 上に 重なるので さらに 1 px 浮かせる。
#   首の まわり（3D の 組。横の絵と うしろの絵から）: うしろの まん中は 内 y 207・外 y 225（うしろの絵の こい 線 y 224〜226、±60 まで 横に のびる）。
#     肩の 上で 外の ふちは X ±56〜58 を、うしろ (Y 26, y 221) から 前 (Y −28, y 238) へ 越える（横の絵の こい 線: (26, 220) → (−10, 230) → (−28, 237) → (−38, 245) → (−48, 256)）。
NECK_SEC = [((0, 36, 207), (0, 41, 225)), ((18, 33, 207), (28, 40, 224)), ((30, 26, 207), (46, 35, 223)), ((37, 12, 209), (57, 19, 222)),
            ((39, -3, 217), (58, 0, 226)), ((38.5, -17, 225), (57.5, -14, 232)), ((36.5, -30, 234), (56, -28, 238)), ((34.5, -40, 242), (55, -38, 245))]
#   胸（正面の絵の 線 (x, y)。左右の 身ごろで 形が ちがうので それぞれ 読んだ。7 倍に のばした 絵で こい 線の まん中）:
EDGE_IN_R = [(241, 245), (244, 252), (250, 271), (260, 291), (271, 309), (277, 316)]                       # 人の右: 内の ふち（はだ・下着との さかい）
EDGE_OUT_R = [(220, 245), (222, 261), (232, 285), (246, 307), (253, 323), (264, 335)]                      #         外の ふち
EDGE_IN_L = [(309, 245), (304, 255), (294, 275), (284, 295), (277, 311), (267, 327), (261, 337), (255, 349), (250, 361), (245, 371), (241, 379), (240, 394)]
EDGE_OUT_L = [(329, 245), (322, 275), (312, 299), (300, 315), (289, 333), (279, 347), (271, 359), (264, 373), (261, 381), (260, 394)]   # V の 底を こえて 人の右の 腰の 帯の 中へ
def edge_x(L, y):
    return float(np.interp(y, [q[1] for q in L], [q[0] for q in L])) - CXF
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
            o = np.array([0, -4., GROUND - row]); d = np.array([X, Y + 4, 0.]); d /= np.linalg.norm(d); t, ix = _tri_hits(TV, TF, o, d); k = np.argmax(t)
    hit = o + d * t[k]; n = _out_n(ix[k], hit); return hit + n * lift, hit - n * 1.5
def band_secs(sg):
    """帯の 切り口の 列（うしろの まん中 → 前の はし）。(内, 外, 帯の 向き 'n'/'f')"""
    out = [((sg * a[0], a[1], a[2]), (sg * b[0], b[1], b[2]), 'n') for a, b in NECK_SEC]
    EI, EO = (EDGE_IN_L, EDGE_OUT_L) if sg > 0 else (EDGE_IN_R, EDGE_OUT_R)
    ys = [250, 258, 266, 274, 282, 290, 298, 306, 313] if sg < 0 else [250, 258, 266, 274, 282, 290, 298, 306, 314, 322, 330, 340, 350, 360, 370, 380, 392]
    for y in ys: out.append(((edge_x(EI, y), 0, y), (edge_x(EO, y), 0, y), 'f'))
    if sg < 0: out.append(((edge_x(EI, 316), 0, 316), (edge_x(EO, 334), 0, 334), 'f'))   # 人の右の はしは 人の左の 帯の 下で 終わる
    return out
CL = []; BAND_MID = []   # 帯の 線: 人の右の はし → うしろ → 人の左の はし。点ごとに (内, まん中, 外, 内の 下, 外の 下)
for sg in (-1, 1):
    secs = band_secs(sg); secs = secs[::-1] if sg < 0 else secs[1:]
    for (pi, po, md) in secs:
        lift = 2.0 + (1.0 * min(1, max(0, (pi[2] - 262) / 20)) if sg > 0 else 0)   # 人の左の 帯は 胸で 上に 重なる
        a = on_body(*pi, lift, md); c = on_body(*po, lift, md)
        b = on_body((pi[0] + po[0]) / 2, (pi[1] + po[1]) / 2, (pi[2] + po[2]) / 2, lift + .5, md)
        CL.append([a[0], b[0], c[0], a[1], c[1]])
f2 = len(torso['f']); o = len(torso['v'])
for c in CL: torso['v'] += [tuple(q) for q in c]
nC = len(CL); BAND_TOP, BAND_IN, BAND_OUT = set(), set(), set(); BAND_PULL = {}
for i in range(nC):   # 色を 写すとき 帯の まん中の 線へ 寄せる（絵の ふちの こい 線と 下着・はだを 拾わない）
    for k in (0, 2): BAND_PULL[o + 5 * i + k] = CL[i][k] + (CL[i][1] - CL[i][k]) * .6
    BAND_PULL[o + 5 * i + 1] = CL[i][1]
CL_F = []   # 切り口が 胸（正面から のせた）か
for sg in (-1, 1):
    secs = band_secs(sg); secs = secs[::-1] if sg < 0 else secs[1:]; CL_F += [md == 'f' for _, _, md in secs]
BAND_FRONT = set()   # 胸の 帯の 上の 面（正面の絵だけ 写す。横を 向く 面が 横の絵の 胸の 前の 下着の クリームを 拾い、横から 帯の ふちが 白い 線に 見えた）
for i in range(nC - 1):
    a, b = o + 5 * i, o + 5 * (i + 1)
    for (p_, q_), S_ in (((0, 1), BAND_TOP), ((1, 2), BAND_TOP), ((3, 0), BAND_IN), ((2, 4), BAND_OUT)):
        for f in ([a + p_, a + q_, b + q_], [a + p_, b + q_, b + p_]):
            torso['f'].append(f); S_.add(len(torso['f']) - 1)
            if S_ is BAND_TOP and CL_F[i] and CL_F[i + 1]: BAND_FRONT.add(len(torso['f']) - 1)
for e in (0, nC - 1):   # はしの 切り口
    a = o + 5 * e
    for f in ([a + 3, a + 0, a + 1], [a + 3, a + 1, a + 2], [a + 3, a + 2, a + 4]): torso['f'].append(f); BAND_OUT.add(len(torso['f']) - 1)
# 向き: 上の 面は 浮かせた 向き、内の かべは 外の ふちから 内の ふちへ、外の かべは その 逆（首の 軸から では、胸の V で 内の かべが うらがえる）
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
BAND_D = (62, 75, 86)   # 帯の かべ（正面の絵の えりの こい 線 x 220・y 240 は (74, 90, 101)、人の左は もっと 暗い）
torso.setdefault('solid', {}).update({j: BAND_D for j in BAND_IN | BAND_OUT})

def inward(P, fs, axis_pt):
    """布の うら（口の ふち・中）の 面を、軸から 外の 点を もとに して 軸の ほうへ 向ける（axis_pt(m) は 面の 中点 m に いちばん 近い 軸の 点）"""
    o = P.setdefault('oref', {}); V = np.array(P['v'], float)
    for j in fs:
        m = V[P['f'][j]].mean(0); a = np.array(axis_pt(m), float); o[j] = m + (m - a)

# ---- すそ・帯・結び目・たれた 帯の はし（見本は たけ take/build.py の すそ・なわの 帯・結び目・なわの はし）----
#   すそ: 帯の 中（y 396）から 下へ 広がる 上着の 布（足とは 別の 部品 skirt。rig.js が 足に おされた 所だけ 外へ 出す）。
#   正面の絵の はば（半分）: 412 で 84.5、424 で 89、436 で 92、448 で 95、460 で 97.5、472 で 100.5（うしろの絵も 同じ）。
#   横の絵: うしろは 412 で Y 49、430 で 57、442 で 59、454 で 61、466 で 62、478 で 64。前は −88〜−90（手が かさなるが、手の 前の ふちで 読む）。
#   すそは 前で 下がる（正面の絵で わき y 476、前の まん中 y 489。人の左が 上に 重なる 打ち合わせ）、うしろの まん中 y 483
SKIRT_IN, SKIRT_LIP = (44, 54, 62), (70, 86, 98)   # すその うら・ふち（正面の絵の すその 影 x 200・y 474 より 暗く）
SHORTS_IN = (40, 31, 22)   # 半ズボンの 中・すその 中の 胴（正面の絵の すそ x 220・y 592）
SASH_D = (70, 55, 42)      # 帯の かべ（正面の絵の 帯の 上の ふち x 215・y 390 より 暗く）
SKIRT_TAB = [(396, 80, 85, 46), (408, 82.5, 87, 47.5), (418, 87, 88, 51), (430, 90.5, 88.5, 56), (442, 93.5, 89, 59), (454, 96, 89.5, 61),
             (466, 99, 90, 62.5), (476, 101, 90, 64)]   # (行, 左右の 半分, 前, うしろ)。さいごは すその 輪（方位で 行を 下げる）
HEM_ROW = [(0, 489), (30, 484), (60, 478), (90, 476), (135, 478), (180, 483)]   # (前からの 方位, すその 行)
def hem_ring(R, dz=0.):
    out = []
    for q in R:
        a = abs(math.degrees(math.atan2(q[0], -q[1]))); out.append((q[0], q[1], GROUND - interp(HEM_ROW, a) - dz))
    return out
_V = np.array(torso['v'], float)
TORSO_LOW = {j for j in TORSO_BODY if _V[torso['f'][j]].mean(0)[2] < GROUND - 407}   # すその 中（帯より 下）
torso['solid'].update({j: SHORTS_IN for j in TORSO_LOW})
SK = [ring(0, 0, GROUND - r, hw, hw, f_, b_, 16, 2.2) for r, hw, f_, b_ in SKIRT_TAB]; SK[-1] = hem_ring(SK[-1])
_sk = {'v': [], 'f': []}; loft(_sk, SK, closed=True, cap0=False, cap1=False)
SKV, SKF = np.array(_sk['v'], float), np.array(_sk['f'])
def on_waist(X, Y, row, lift):   # (X, Y) の 方位で、体の 軸から 横に 進んで 胴か すその 外がわ（遠い 方）に 当たった 所の lift px 外
    o = np.array([0, 0, GROUND - row], float); d = np.array([X, Y, 0], float); d /= np.linalg.norm(d)
    h = np.concatenate([_tri_hits(TV, TF, o, d)[0], _tri_hits(SKV, SKF, o, d)[0]]); return o + d * ((h.max() if len(h) else np.hypot(X, Y)) + lift)
def sheet_kx(v, back):   # 胴の まわりの 方位で 絵の はばを しぼる（±50° で 1、真横で 0.8）
    a = abs(math.degrees(math.atan2(v[0], -v[1]))); a = 180 - a if back else a
    return 1 if a <= 50 else max(.8, 1 - .2 * (a - 50) / 40)
# 帯: 24 方位、上 y 386.5・下 405.5 の まっすぐな 帯（正面・うしろの絵で 同じ 行）。外の 面と 上・下の かべ
TV_ = np.array(torso['v'], float); TF_ = np.array([torso['f'][i] for i in TORSO_BODY])
nB = 24; bo = len(torso['v']); SASH_OUT, SASH_WT, SASH_WB = set(), set(), set()
for k in range(nB):
    t = 2 * math.pi * (k + .5) / nB; X, Y = math.sin(t) * 50, -math.cos(t) * 50
    for row, lift in ((386.5, -2), (386.5, 2.5), (405.5, 2.5), (405.5, -2)):
        torso['v'].append(tuple(on_waist(X, Y, row, lift)))
for k in range(nB):
    a_, b_ = bo + 4 * k, bo + 4 * ((k + 1) % nB)
    for (p_, q_), S_ in (((0, 1), SASH_WT), ((1, 2), SASH_OUT), ((2, 3), SASH_WB)):
        for f in ([a_ + p_, a_ + q_, b_ + q_], [a_ + p_, b_ + q_, b_ + p_]): torso['f'].append(f); S_.add(len(torso['f']) - 1)
SASH_WALL = SASH_WT | SASH_WB
TVn = np.array(torso['v'], float); sb0 = min(SASH_OUT | SASH_WALL)
for fi in range(sb0, len(torso['f'])):
    f = torso['f'][fi]; A, B, C = TVn[f]; n = np.cross(B - A, C - A); m = (A + B + C) / 3; out = m - np.array([0, 0, m[2]])
    want = out if fi in SASH_OUT else np.array([0, 0, 1.]) if fi in SASH_WT else np.array([0, 0, -1.])
    if np.dot(n, want) < 0: f[1], f[2] = f[2], f[1]
torso.setdefault('fixed', set()).update(range(sb0, len(torso['f'])))
torso['solid'].update({j: SASH_D for j in SASH_WALL})
# 結び目: 正面の絵で まん中 x 262〜290（X −14〜14）、y 391〜417 の かたまり。横の絵で 帯より 3〜5 px 前へ 出る
def front_y(X, row, V, F):   # 正面から まっすぐ うしろへ 進む 光線が 面に 当たる Y
    h = _tri_hits(V, F, np.array([X, -300., GROUND - row]), np.array([0, 1., 0]))[0]; return -300 + h.min() if len(h) else None
_KY = min(front_y(0, 400, TV_, TF_), front_y(0, 400, SKV, SKF)) - 2.5   # 帯の 前の 面
KNOT = [(390, 8, 3), (395, 13, 6), (403, 14, 7.5), (411, 12, 6.5), (418, 6, 3)]   # (行, 左右の 半分, 帯から 前へ 出る 量)
kr = [ring(0, _KY - d / 2 + 1, GROUND - r, hw, hw, d / 2 + 2, d / 2 + 2, 8, 2.2) for r, hw, d in KNOT]
f3 = len(torso['f']); loft_c(torso, kr, [(0, _KY + 1, GROUND - r) for r, _, _ in KNOT]); KNOT_F = set(range(f3, len(torso['f'])))
# すその 部品
skirt = part('skirt', 'torso', (0, 0, GROUND - 396))
loft_c(skirt, SK, [(0, 0, GROUND - r) for r, *_ in SKIRT_TAB], cap0=False, cap1=False, col=True)
SKIRT_OUT = len(skirt['f'])
r_, hw_, f_, b_ = SKIRT_TAB[-1]
loft_c(skirt, [SK[-1], hem_ring(ring(0, 0, 0, hw_ - 2.5, hw_ - 2.5, f_ - 2.5, b_ - 2.5, 16, 2.2), -1.5)], [(0, 0, GROUND - 440.)] * 2,
       cap0=False, cap1=False, solid={0: SKIRT_LIP})   # すその あつみ（内へ 折る）
inward(skirt, range(SKIRT_OUT, len(skirt['f'])), lambda m: (0, 0, m[2] - 40))   # ふちは 下・内を 向く
skirt['twoside'] = list(range(SKIRT_OUT)); skirt['twoside_solid'] = SKIRT_IN
# たれた 帯の はし 2 本: 結び目の 下から すその 前に そって たれる（すその 子。足に おされても 布の 前に のった まま）。
#   正面の絵: 人の右の はしは (X −15, y 405) → (−29, 461)、人の左は (19, 405) → (30, 461)。はばは 上で 10、下で 20。横の絵で すその 3 px 前
SV = np.array(skirt['v'], float); SF = np.array(skirt['f'][:SKIRT_OUT])
SASH_ENDS = [[(-15, 410, 5), (-22, 436, 8), (-29.5, 462, 10.5)], [(19, 410, 5), (24.5, 436, 8), (30.5, 462, 10.5)]]
rope = part('rope', 'skirt', (0, _KY, GROUND - 410))
for path in SASH_ENDS:
    spec = []
    for X, r, hw in path:
        Ys = front_y(X, r, SV, SF); spec.append((CXF - X, r, hw, 1.6, Ys - 2.6))
    limb_mesh(rope, 1, spec, n=6)
ENDS_BOX = (226, 408, 332, 472)   # たれた 帯の はしが 描かれた 所（正面の絵）。この 絵を テクスチャの 下へ 写して 使い、もとの 所は すその 青で うめる

# ---- 足: ももは ひざの 下の すその 上（y 594）まで（半ズボンは 服の 段で 作り直す）。すねは 巻き布（脚絆）と、はだしの 足・わらじ ----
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
#   3 面図（人の右足。X は 人の左が +、Y は うしろが +。正面 X = x − 276、横 Y = x − 688、うしろ X = 1067 − x）:
#   ・巻き布（クリーム）: 半ズボンの すその 下 y 597 から 足首 y 670。正面の絵の はば（半分）は 30（596〜608）→ 26.5（632）→ 22.5（656〜668）、
#     まん中 X −53〜−55。横の絵の 前後（半分）は 34（596）→ 29.5（632）→ 26.5（656〜668）、まん中 Y −4〜0（ふくらはぎで 前後に 深い）。
#     うしろの絵も 同じ はば。ななめの こい ひもは 絵で のる。
#   ・足首（はだ）: 巻き布の 下 y 670〜。正面 X −76〜−35、横 Y −26〜26、うしろ X −76〜−36。
#   ・足: 正面の絵で 外へ ふくらむ（y 692 で X −94〜−31、698〜710 で −96〜−31）。横の絵の 甲の 線は (Y −33, y 676) → (−43, 682) →
#     (−58, 690) → (−73, 697)、つま先 Y −83（y 701〜707）。かかとの うしろ Y 30（y 680〜708）。
#   ・わらじの 底: y 708〜719 の 平らな 板。正面の絵で X −100〜−29、うしろの絵で −104〜−29、横の絵で Y −85〜32。
#   ・ひも 3 本（3 面図の 線から。わらの 色）:
#     指の 上の ひも … 親指と 人さし指の あいだ (X −72, y 703) から 外 (−80, 689)・内 (−56, 690) へ 山を 2 つ 作り、
#       横の絵で 足の 横を (Y −50, y 690) → (−20, 702) と 下がって Y −5 で 底へ。
#     甲の ひも … 正面の絵で 甲を こえる 山（てっぺん X −66, y 673、外 (−86, 684)・内 (−44, 690)）。横の絵で 足首の 前 (Y −31, y 672) から
#       底の 横 (Y −3, y 708) への ななめの 帯。
#     かかとの ひも … 横の絵で 底の 横 (Y 2, y 708) から かかとの うしろ上 (Y 27, y 678) への ななめの 帯。
WRAP = [   # (行, X 中心, 外の 半分, 内の 半分, Y 中心, 前後の 半分)
    (584, -53, 27, 27, -3, 30),        # 半ズボンの すその 中
    (596, -53, 30, 30, -4, 34),
    (608, -52.5, 30.5, 30.5, -1.5, 33.5),
    (620, -53, 29, 29, 0, 32),
    (632, -53.5, 26.5, 26.5, -.5, 29.5),
    (644, -54, 24, 24, -.5, 27.5),
    (656, -54.5, 22.5, 22.5, -.5, 26.5),
    (669, -55, 22.5, 22.5, -.5, 26.5),  # 下の ふち
    (671, -55, 19.5, 19.5, 0, 23.5),    # 下の ふちから 内へ（うら）
]
WRAP_U, WRAP_IN = (150, 136, 112), (70, 62, 50)   # 巻き布の 下の うら（正面の絵 x 220・y 668 の 影の クリームより 暗く）・奥の ふた
SOLE_TOP, SOLE_BOT = 708, 719
STRAW_TOP, STRAW_BOT = (176, 146, 100), (100, 78, 50)   # わらじの 上の ふち・うら（横の絵の 底の 上 x 650・y 709、下 y 718）
ANKLE_G = [(664, -55, 19.5, 19.5, 0, 24), (680, -55, 20, 20.5, 0, 26), (700, -56, 21, 22, 1, 27)]
FOOT_G = [   # (Y, 内の X, 外の X, 上の 行)。かかと → つま先。上の 行は 横の絵の 甲の 線（足首の 中では かくれる）
    (31, -40, -70, 686), (18, -33, -78, 678), (0, -30, -84, 674), (-20, -29, -88, 673), (-35, -29, -91, 677),
    (-48, -29, -94, 684), (-62, -30, -98, 692), (-75, -33, -100, 698), (-83, -42, -96, 702)]
SOLE_G = [(-52, 34), (-36, 29), (-28, 10), (-28, -30), (-30, -62), (-42, -84), (-70, -87), (-96, -76), (-102, -45), (-100, -10), (-92, 18), (-72, 32)]
STRAPS = [   # ひもの 線（X, Y, 行）。足の 面に 光線で のせる
    [(-72, -74, 703), (-80, -64, 691), (-90, -52, 690), (-97, -36, 696), (-99, -20, 703), (-99, -8, 709)],   # 指の 上の ひも（外）
    [(-72, -74, 703), (-58, -64, 692), (-48, -52, 692), (-37, -36, 697), (-32, -20, 703), (-31, -8, 709)],   # 指の 上の ひも（内）
    [(-99, -2, 709), (-97, -10, 700), (-90, -20, 688), (-78, -30, 678), (-66, -34, 674), (-52, -30, 678), (-40, -20, 688), (-33, -10, 700), (-31, -2, 709)],   # 甲の ひも
    [(-99, 2, 709), (-95, 12, 697), (-86, 24, 684), (-70, 31, 680), (-54, 31, 680), (-40, 24, 684), (-33, 12, 697), (-31, 2, 709)],   # かかとの ひも
]
STRAP_C, STRAP_D = (170, 142, 98), (128, 98, 60)   # ひもの 上・横（横の絵の 甲の ひも x 678・y 690 の まん中、ふち x 675）
FOOT_TOP, FOOT_SIDE = (230, 195, 165), (210, 165, 133)   # 足の はだ（正面の絵の 甲 x 205・y 684、横の絵の 足の 横 x 667・y 690）
FOOT_SKIN, STRAP_F, WRAP_F, WRAP0, DOME_F = {}, {}, {}, {}, {}
WRAP_DOME = [(566, -53, 27, 27, -3, 30), (574, -53, 27, 27, -3, 30)]   # 巻き布の 上の ドーム（ひざの 中。1 つめは 0.55 倍、2 つめは 0.85 倍）
FOOT_PAINT = [(168, 670, 252, 708), (300, 670, 385, 708), (598, 670, 726, 708), (950, 670, 1040, 708), (1092, 670, 1180, 708)]   # 足の 絵の 箱（正面の 右・左、横、うしろの 左・右）
def foot(P, sign, nm):
    """巻き布・はだしの 足・わらじ。足首と 足は はだの 絵、底と ひもは 1 色（ひもの 形は 3 面図の 線から。絵の ひもは 足の 面に 写さない）"""
    mx = lambda X: -sign * X
    rg = lambda r, cx, ro, ri, yc, hf: ring(mx(cx), yc, GROUND - r, (ro if sign < 0 else ri), (ri if sign < 0 else ro), hf, hf, 8, 2.4)
    # 巻き布: 下の ふちから 内へ 折り返して、奥に ふた（下を 向く。足首が 中を 通る）
    #   上は 半ズボンの すその 中で 丸い ドーム（ひざを 曲げると すねの 上は すその 外へ 回って 出る。口を 開けて おくと 中が 暗く 見えた。見本は たけの ひざ）
    d0 = len(P['f']); RD = [rg(r, cx, ro * k, ri * k, yc, hf * k) for (r, cx, ro, ri, yc, hf), k in ((WRAP_DOME[0], .55), (WRAP_DOME[1], .85))] + [rg(*WRAP[0])]
    loft_c(P, RD, [tuple(np.mean(r, 0)) for r in RD], cap0=True, cap1=False)
    DOME_F[nm] = set(range(d0, len(P['f'])))
    w0 = len(P['f']); RS = [rg(*w) for w in WRAP]
    loft_c(P, RS, [tuple(np.mean(r, 0)) for r in RS], cap0=False, cap1=True)
    nb = 2 * 8; u0 = w0 + (len(WRAP) - 2) * nb
    WRAP_F[nm] = set(range(w0, u0)); WRAP0[nm] = w0
    P.setdefault('solid', {}).update({j: WRAP_U for j in range(u0, u0 + nb)}); P['solid'].update({j: WRAP_IN for j in range(u0 + nb, len(P['f']))})
    o = P.setdefault('oref', {}); V_ = np.array(P['v'], float)
    for j in range(u0, len(P['f'])): o[j] = V_[P['f'][j]].mean(0) + np.array([0, 0, 30.])   # うらと ふたは 下を 向く（向きの もとを 面の 上に）
    f0 = len(P['f'])
    # 足首（巻き布の 中から 足の 中へ）
    RS = [rg(*a) for a in ANKLE_G]
    loft_c(P, RS, [tuple(np.mean(r, 0)) for r in RS], cap0=False, cap1=False)
    # 足: Y を 一定に した 7 点の 輪（底の 中・外の かべ・上の 3 点・内の かべ・底の 中）を かかとから つま先へ（見本は げんじいの 足）
    rings, cens = [], []; g0 = len(P['f'])
    for Y, xi, xo, top in FOOT_G:
        w = xi - xo; so = top + .55 * (SOLE_TOP - top); si = top + .35 * (SOLE_TOP - top)
        pts = [(xo, SOLE_TOP + 1), (xo, so), (xo + .25 * w, top + 2.5), (xo + .55 * w, top), (xo + .85 * w, top + 1.5), (xi, si), (xi, SOLE_TOP + 1)]
        rings.append([(mx(X), Y, GROUND - r) for X, r in pts]); cens.append((mx(xo + .5 * w), Y, GROUND - (top + SOLE_TOP) / 2))
    loft_c(P, rings, cens, col=True)
    nV = len(P['v']); P['v'][nV - 2] = (mx(-55), 36.5, GROUND - 698); P['v'][nV - 1] = (mx(-70), -88, GROUND - 705)   # かかとの うしろ・つま先の 前の ふたを 外へ 出す（丸く）
    FOOT_SKIN[nm] = set(range(f0, len(P['f'])))
    FV = np.array(P['v'], float); FF = np.array(P['f'][g0:], int)
    # わらじの 底
    top_ = [(mx(X), Y, GROUND - SOLE_TOP) for X, Y in SOLE_G]; bot_ = [(mx(X), Y, GROUND - SOLE_BOT) for X, Y in SOLE_G]
    loft_c(P, [top_, bot_], [(mx(-64), -26, GROUND - 700), (mx(-64), -26, GROUND - 727)], col=True)
    k0 = len(P['f']) - 2 * len(SOLE_G)   # ふた（上・下）
    P['solid'].update({j: STRAW_TOP for j in range(k0, k0 + len(SOLE_G))}); P['solid'].update({j: STRAW_BOT for j in range(k0 + len(SOLE_G), len(P['f']))})
    # ひも: 足の 面に のせた 厚み 2.5・はば 5.6 の 帯。底の 面（足に うまる）は 作らない 開いた 輪（上と 両横の 3 面）
    s0 = len(P['f'])
    for path in STRAPS:
        pts, nrms = [], []
        for X, Y, r in path:
            c = np.array([mx(-64), Y, GROUND - 698.]); q0 = np.array([mx(X), Y, GROUND - r], float); d = q0 - c; d /= np.linalg.norm(d)
            h = _tri_hits(FV, FF, c, d)[0]; t = h.max() if len(h) else np.linalg.norm(q0 - c); pts.append(c + d * (t + .3)); nrms.append(d)
        rs, cs = [], []
        for i, q in enumerate(pts):
            tg = pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]; tg /= np.linalg.norm(tg); n3 = nrms[i] - tg * np.dot(nrms[i], tg); n3 /= np.linalg.norm(n3)
            sd = np.cross(n3, tg); sd /= np.linalg.norm(sd)
            rs.append([tuple(q + sd * 2.8 - n3 * .8), tuple(q + sd * 2.8 + n3 * 2.5), tuple(q - sd * 2.8 + n3 * 2.5), tuple(q - sd * 2.8 - n3 * .8)]); cs.append(tuple(q - n3 * 10))   # はば 5.6（3 面図の ひもは 5〜6 px）
        a0 = len(P['f']); loft_c(P, rs, cs, cap0=False, cap1=False, closed=False)
        for j in range(a0, len(P['f'])): P['solid'][j] = STRAP_C if (j - a0) % 6 in (2, 3) else STRAP_D   # 1 段 3 つの 四角: 横・上・横
    STRAP_F[nm] = set(range(s0, len(P['f'])))
# 半ズボン: 正面・うしろの絵（人の右）で y 500 は X −89〜−3、524 で −91〜−7、548 で −89〜−12、560 で −91〜−15、572 で −94〜−13（ひざの 上で
#   ふくらむ）、584 で −89〜−14、すそ 591 で −85〜−19。横の絵（2 本 かさなる）: 500 で Y −63〜35、524 で −59〜32、548 で −55〜30、
#   572 で −52〜35（ひざの うしろ）、590 で −46〜29。上は すその 中（y 440）から。すその 中の 段は 前後を 細く（すそを つきぬけない）
SHORTS = [(440, 44, 36, -12, 36), (462, 45, 40, -13, 44), (482, 45.5, 43, -14, 49), (500, 46, 43, -14, 49), (512, 47.5, 42.5, -15, 47),
          (524, 49, 42, -14.5, 45.5), (536, 50, 40, -13.5, 43.5), (548, 50.5, 38.5, -12.5, 42.5), (560, 53, 38, -13, 42),
          (572, 53.5, 40.5, -8.5, 43.5), (584, 51.5, 37.5, -7, 39), (591, 52, 33, -8, 37)]   # (行, X の 中心（人の右）, 左右の 半分, Y の 中心, 前後の 半分)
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
    nS = len(SHORTS); th['twoside'] = list(range((nS - 4) * 24, (nS - 1) * 24)); th['twoside_solid'] = SHORTS_IN   # すその 上 3 段の うらも 暗い 布
    #   （ももを 上げて うしろ 下から 見ると、すその 口から 管の 中を 通して うしろの 景色が 見えた。たけ）
    sh = part('shin' + nm, 'thigh' + nm, (kx, 0, GROUND - KNEE)); foot(sh, sign, 'shin' + nm)
    for P in (th, sh): P['noview'] = {'left'} if sign < 0 else {'right'}   # 足の 内がわは 横の絵には ない（そこには 手前の 足が 描いてある）

# ---- うで: 半そで（口の 開いた 筒）＋ 巻いた そで口 ＋ 上うで・前うで・手・親指（見本は たけ take/build.py の うで）----
# 正面の絵（人の右）: 前うでの 軸は ひじ (142, 355) から 手首 (100, 408) へ（38° かたむく）。はだの はば（横）は y 380 で 50、392 で 42、404 で 33。
#   軸に 直角の はばの 半分は 19.5（380）・16.5（392）・13（手首 404）。手: 甲は x 75〜117（y 416、親指の 根もとを ふくむ）、
#   指の かたまりは x 64〜84（y 434〜464）、指先 y 476。親指は 体がわに はなれて x 101〜115（y 428〜446、先 y 450）。
# 横の絵（人の左。Y = x − 688）: 前うでは Y −32〜16（380）・−35〜11（392）・−37〜7（398）。手は 前後に 広い（Y −59〜−1、434）、
#   指は −62〜−4（446）・−55〜−18（464）、指先 y 476。親指は 手の 前（Y −61〜−42、y 440）。
UPPER = [   # (x, y, 左右の 半分, 前後の 半分, 前後の 中心 Y)。そでの 中
    (158, 318, 20, 22, 2),
    (149, 338, 21, 23, 0),
    (142, 355, 21, 23, -2),       # ひじ（前うでの 1 つめの 輪が 中に 入る）
]
FORE = [
    (140.5, 357, 20.5, 23, -3),   # ひじ（そで口の 中）
    (131.5, 368, 20.5, 25, -3),
    (122, 380, 19.5, 24, -8),
    (112.5, 392, 16.5, 23, -12),
    (105, 403, 13, 20.5, -16.5),  # 手首（手の 1 つめの 輪の 中。はみ出すと 平らな ふたが 手首の 明るい すじに なる）
]
HAND = [
    (104, 400, 14, 21.5, -17),    # 手首（前うでの 終わりを つつむ）
    (96, 414, 17, 26.5, -25),     # 手の 甲（正面 x 75〜117、横 Y −52〜1）
    (85, 429, 16, 29, -28),       # 指の つけ根（正面 x 68〜100、横 Y −57〜1）
    (75, 445, 10, 29, -33),       # 指（正面 x 64〜84、横 Y −62〜−4）
    (73.5, 458, 9.5, 25, -30),
    (73, 468, 8.5, 19, -36),      # （横 Y −55〜−19）
    (72, 476, 5, 11, -33),        # 指先。とがらせず 平らに 閉じる
]
THUMB = [(106, 417, 7, 7.5, -36), (108, 432, 7, 7, -47), (107.5, 443, 6, 6, -52), (107.5, 450, 4.5, 4.5, -53)]   # 根もとは 手の 中。先は 太いまま
# 半そで: 正面の絵で そでの 外の ふちは 肩から まっすぐ (172, 242) → (126, 314)（32.6° かたむく）。そで口は その 線に 直角で、
#   そでの 外の はし (122.3, 320) から 内の はし (173.5, 354.6)（はば 62）。内の ふちは 外と 平行に 上がり、胴に かくれる。
#   巻いた そで口（クリーム）は そで口から 軸に そって 27 px、はばは そでより 4 px 外（正面の絵 (118, 317)〜(177, 357)、下の ふち (106, 341)〜(164, 380)）。
#   横の絵: そで口の 帯は Y −34〜43（まん中 4.5）、上 y 319〜333、下は 前 y 350・うしろ 375（うしろが 下がる）
SLV_C = (147.9, 337.3); _sd = np.array([-46., 72.]) / math.hypot(46, 72); SLV_S = tuple(np.array(SLV_C) - _sd * 85)
SLV_LO, SLV_LI = ((172., 242.), (122.3, 320.)), ((242.5, 246.6), (173.5, 354.6))
SLV_T = [(0, 30), (.3, 33), (.6, 34.5), (1., 34.5)]   # (肩から そで口への 割合, 前後の 半分)
SLV_YC, SLV_TILT = 4., 6.
CUFF = [(-1.5, 0, 0), (1, 4.5, 4), (13, 5.5, 5), (26, 4, 3.5), (27.5, -11, -11.5, -2.5, -3.5), (25, -12.5, -13.5, -5, -7)]
#   (そで口から 軸に そって, 左右の 足し, 前後の 足し[, 外への ずらし, 前後の ずらし])。上の ふち・ふくらみ・下の ふち・うら。
#   前うでの 軸は そで口の 中心より 体がわへ 5・前へ 7 ずれている（正面 x 139 と 134、横 Y −3 と 4）。下の ふちと うらの 輪を
#   前うでの 軸に 寄せ、前うでより 2 ほど 内に する（寄せないと 外と うしろに すきまが あき、横から そでの 中が 抜けて 見えた）
CUFF_UNDER = (150, 136, 112)   # そで口の うら（正面の絵 x 120〜150・y 345〜352 の 影の クリーム）
CUFF_LEDGE = (196, 186, 164)   # そでと そで口の 段（上を 向く。正面の絵 x 125・y 322 と 横の絵 x 690・y 322 の あいだ）
SLEEVE_IN = (40, 50, 60)
def _cross(P, u, L):   # P + t·u と 線 L の 交わりの t
    (a, b) = np.array(L[0]), np.array(L[1]); v = b - a; M = np.array([[u[0], -v[0]], [u[1], -v[1]]]); return np.linalg.solve(M, a - P)[0]
def sleeve(P, sg, n=10, p=2.2):
    """半そでと 巻いた そで口。もどり値は (そでの 面, そで口の 面, そで口の うらの 面)"""
    S_, C_ = np.array(SLV_S), np.array(SLV_C); d = (C_ - S_) / np.linalg.norm(C_ - S_); no = np.array([-d[1], d[0]])
    if no[0] > 0: no = -no                                   # 外（人の右の そでは 絵の 左上）へ
    to3 = lambda q, Y: (-sg * (q[0] - CXF), Y, GROUND - q[1])
    def ring_t(t, hy, dx=0., dy=0., along=0., tilt=0., ox=0., oy=0.):
        c = S_ + (C_ - S_) * t; uo, ui = _cross(c, no, SLV_LO), _cross(c, no, SLV_LI); cc = c + no * ((uo + ui) / 2 + ox); hx = (uo - ui) / 2 + dx; hy = hy + dy
        pts = []
        for k in range(n):
            th = 2 * math.pi * (k + .5) / n; a_, b_ = sup(math.cos(th), p), sup(math.sin(th), p)
            q = cc + no * hx * a_ + d * (tilt * b_ + along); pts.append(to3(q, SLV_YC + oy + hy * b_))
        return pts, to3(cc + d * along, SLV_YC + oy)
    rings, cens = [], []
    for t, hy in SLV_T:
        r_, c_ = ring_t(t, hy, tilt=SLV_TILT * t); rings.append(r_); cens.append(c_)
    hy = SLV_T[-1][1]
    f0 = len(P['f']); loft_c(P, rings, cens, cap0=True, cap1=False); fs = set(range(f0, len(P['f'])))
    rings, cens = [], []
    for along, dx, dy, *o in CUFF:
        r_, c_ = ring_t(1., hy, dx, dy, along, SLV_TILT, *o); rings.append(r_); cens.append(c_)
    f1 = len(P['f']); loft_c(P, rings, cens, cap0=False, cap1=True)
    under = set(range(f1 + 3 * 2 * n, len(P['f'])))          # 下の ふちから 内へ・おくの ふた
    ledge = set(range(f1, f1 + 2 * n))                       # そでの はしから そで口の 上の ふちへの 段
    A0, A1 = np.array(to3(S_, SLV_YC), float), np.array(to3(C_, SLV_YC), float); dd = (A1 - A0) / np.linalg.norm(A1 - A0)
    inward(P, sorted(under), lambda q: A0 + dd * (np.dot(q - A0, dd) + 40))   # うらと おくの ふた: 下を 向く（ふたが 上を 向くと、
    #   うらと 前うでの すきまから そでの 中が 抜けて 背景が 見えた）
    CUFF_AX[sg] = (np.array(to3(C_, SLV_YC), float), dd)
    cap = {j for j in under if j >= f1 + 5 * 2 * n}
    P.setdefault('solid', {}).update({j: (SLEEVE_IN if j in cap else CUFF_UNDER) for j in under}); P['solid'].update({j: CUFF_LEDGE for j in ledge})   # 段を 絵から 写すと、そでの こい 青を 拾って そで口の 上に 暗い 欠けが 出た
    return fs, set(range(f1, len(P['f']))) - under - ledge, under
SLEEVE_F, CUFF_F, CUFF_U, CUFF_AX = {}, {}, {}, {}
for nm, sg in (('R', -1), ('L', 1)):
    s, e, w = (S, E, W) if nm == 'R' else (mirror(S), mirror(E), mirror(W))
    YS, YE, YW, YT = ARM_Y
    ua = part('upper' + nm, 'torso', (s[0] - CXF, YS, GROUND - s[1]))
    SLEEVE_F[nm], CUFF_F[nm], CUFF_U[nm] = sleeve(ua, sg); limb_mesh(ua, sg, UPPER)
    fa = part('fore' + nm, 'upper' + nm, (e[0] - CXF, YE, GROUND - e[1]))
    limb_mesh(fa, sg, FORE)
    hd = part('hand' + nm, 'fore' + nm, (w[0] - CXF, YW, GROUND - w[1]))
    limb_mesh(hd, sg, HAND); limb_mesh(hd, sg, THUMB, n=6)
    for P in (ua, fa, hd): P['noview'] = {'left'} if sg < 0 else {'right'}   # 体の むこうの うでは 横の絵には 描いてない


# ---- 色の 決まり ----
# 絵に 描かれた あごひも（正面・横・うしろ）の まん中の 線と はば（半分）。7 倍に のばした 絵で 2 本の すじの まん中を 読んだ
CORD_PAINT = [([(217, 112), (218, 130), (220, 150), (223, 165), (227, 180), (230, 190), (235, 200), (243, 210), (252, 218), (264, 222), (277, 224)], 4),   # 正面の 人の 右
              ([(335, 112), (334, 130), (333, 150), (330, 165), (326, 180), (321, 190), (315, 200), (308, 207), (301, 212), (290, 218), (277, 223)], 4),   # 正面の 人の 左
              ([(272, 222), (270, 226), (267, 235), (264.5, 243.5)], 5), ([(280, 222), (281, 226), (283.5, 235), (286, 244)], 5),        # 正面の たれた はし（12 倍で 読み直した。
              ([(276.5, 225.5), (276.5, 225.5)], 7),                                                                                      #   はじめの 見当は 3 px ずれて 首に 茶の かけらが 残った）と 結び目
              ([(675, 116), (675, 140), (674, 150), (673, 165), (669, 185), (665, 200), (658, 210), (651, 217), (641, 221)], 4),                      # 横
              ([(637, 220), (634, 232), (632, 244)], 4), ([(640, 220), (642, 232), (643, 244)], 4), ([(640, 221), (640, 221)], 6),
              ([(1012, 150), (1013, 170), (1018, 188), (1026, 202)], 2.5), ([(1121, 150), (1120, 170), (1115, 188), (1107, 202)], 2.5)]   # うしろ
ARM_BLEED, ARM_SEED, ARM_BLEED_Y = (600, 345, 745, 484), (680, 385), (352, 376)   # 横の絵で うでが 胴の 前に ある 箱・うでの 中の 点・のばす 行の 上（前・うしろの ふち）
HAIR_UNDER = (40, 30, 24)   # 髪の うら（うしろの絵の えりあしの 毛先の 下 x 1050〜1080・y 196〜202 の いちばん 暗い 所）
class GoheiRules(Rules):
    def special(self, F, R):
        if F.nm == 'head' and F.fi in F.P.get('under', ()):   # 髪の うら: こげ茶 1 色
            F.xs = [self.under_uv[0]] * 3; F.ys = [self.under_uv[1]] * 3; return True
        return False
    def prep(self, R):
        self.under_uv = R.add_swatch(HAIR_UNDER)
        # 絵に 描かれた あごひもは 形で 作ったので、まわりの 色で うめる（残すと、形の ひもの 横に 絵の ひもが ずれて 2 本に 見える）
        #   たてに 近い 所は 左右から、横に 近い 所は 上下から うめる（まわり 全部から うめると、もみあげの 髪と ほおの はだが まざって 明るい 帯に なり、
        #   横から 耳の 前が うす茶に 見えた）。ひもの まん中で 髪と はだが 分かれる
        t = R.tex; H_, W_ = t.shape[:2]; yy, xx = np.mgrid[0:H_, 0:W_]; mh = np.zeros((H_, W_), bool); mv = np.zeros((H_, W_), bool)
        for path, rr in CORD_PAINT:
            for (x0, y0), (x1, y1) in zip(path, path[1:]):
                bx0, bx1, by0, by1 = int(min(x0, x1) - rr - 1), int(max(x0, x1) + rr + 2), int(min(y0, y1) - rr - 1), int(max(y0, y1) + rr + 2)
                X_, Y_ = xx[by0:by1, bx0:bx1], yy[by0:by1, bx0:bx1]; d = np.array([x1 - x0, y1 - y0], float); L2 = max(d @ d, 1e-9)
                u = np.clip(((X_ - x0) * d[0] + (Y_ - y0) * d[1]) / L2, 0, 1); dist = np.hypot(X_ - x0 - u * d[0], Y_ - y0 - u * d[1])
                (mh if abs(y1 - y0) >= abs(x1 - x0) else mv)[by0:by1, bx0:bx1] |= dist <= rr
        mv &= ~mh; mask = mh | mv
        diffuse(t, ~mh, 20, ((0, 1), (0, -1)))   # diffuse の 向きは (行, 列)
        diffuse(t, ~mv, 20, ((1, 0), (-1, 0)))
        R.HAIRM[mask] = False
        # 横の絵の 前うで・手は 胴の 前に あり、ふちの まわりは 白い 背景で なく 上着の 青。うでの ふちの 面が それを 拾い、前うでの 外に
        #   こい すじが 出たので、はだを 行ごとに 左右へ 4 px のばす（見本の たけ。前の ふちは そで口の 下 y 352 から、うしろの ふちは そで口の
        #   うしろの 下はし y 376 から）。指の あいだの すきまは となりの はだを 暗くした 影の 線に、指先は 下へ 4 px
        x0, y0, x1, y1 = ARM_BLEED; sub = t[y0:y1, x0:x1]; si = sub.astype(int)
        sk = (si[..., 0] > 165) & (si[..., 0] - si[..., 2] > 30) & (si[..., 1] > 110) & (si[..., 0] < 252)
        comp = np.zeros(sk.shape, bool); comp[ARM_SEED[1] - y0, ARM_SEED[0] - x0] = True
        for _ in range(400):   # 種から つながった はだ だけ
            g = comp | np.roll(comp, 1, 0) | np.roll(comp, -1, 0) | np.roll(comp, 1, 1) | np.roll(comp, -1, 1); g &= sk
            if (g == comp).all(): break
            comp = g
        #   のばす 色は ふちの 1 ドットでなく 内がわ 2〜5 ドットの 平均を 上下 7 行で ならした 物、のばす はしは 上下 3 行の いちばん 外
        #   （ふちの 1 ドットを 行ごとに 写すと、ふちの にじみの 色が 行ごとに ちがって、前うでの 下に 階段の すじが 出た）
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
        # 足の 絵に 描かれた わらじの ひもを、まわりの はだで うめる（ひもは 形で 作った。絵の ひもが 形の ひもと 少し ずれて 二重に 見えた）。
        #   ひもの 色は 茶（青が 112 より 小さく、赤が 190 より 小さい）、はだは 赤が 190 より 大きいか 青が 112 より 大きい
        #   うめるのは 3 面図の 人の かたちの 中だけ（背景を のばした 所まで まぜると、足の ふちに 暗い 色が 入る）
        # たれた 帯の はし: 絵を テクスチャの 下へ 写して 形の はしが 使い、もとの 所は すその 青で うめる（すその 面が はしを 拾うと、
        #   形の はしの 横に 絵の はしが ずれて 出る。見本の たけの なわの はし）。結び目（X −15〜15・y 418 より 上）は 残す（形の 結び目が 写す）
        x0, y0, x1, y1 = ENDS_BOX; self.ends = Patch(t[y0:y1, x0:x1].copy(), x0, y0); R.patches.append(self.ends)
        si = sheetlib.IMG[y0:y1, x0:x1].astype(int); inside = si.sum(2) < 700
        m = ((si[..., 0] - si[..., 2] > 0) | (si.sum(2) < 180)) & inside
        m[:406 - y0] = False; m[:418 - y0, CXF - 15 - x0:CXF + 16 - x0] = False
        for _ in range(2): m = (m | np.roll(m, 1, 0) | np.roll(m, -1, 0) | np.roll(m, 1, 1) | np.roll(m, -1, 1)) & inside
        m[:406 - y0] = False; m[:418 - y0, CXF - 15 - x0:CXF + 16 - x0] = False
        sub = t[y0:y1, x0:x1]; cp = sub.copy(); diffuse(cp, inside & ~m, 120, ((0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (-1, -1), (1, -1), (-1, 1))); sub[m] = cp[m]
        for x0, y0, x1, y1 in FOOT_PAINT:
            sub = t[y0:y1, x0:x1]; si = sheetlib.IMG[y0:y1, x0:x1].astype(int)
            inside = si.sum(2) < 700
            m = (si[..., 2] < 112) & (si[..., 0] < 190)   # ひもの りんかくの こい 茶（赤 90 より 下）も ひも（のこすと うめる もとに なって 指に 暗い しみ）
            m = (m | np.roll(m, 1, 0) | np.roll(m, -1, 0) | np.roll(m, 1, 1) | np.roll(m, -1, 1)) & inside
            cp = sub.copy(); diffuse(cp, inside & ~m, 40, ((0, 1), (0, -1), (1, 0), (-1, 0))); sub[m] = cp[m]
    def pre(self, F, R):
        if F.nm == 'rope':   # たれた 帯の はし: テクスチャの 下へ 写した 正面の絵
            F.vn, F.xs = 'front', [CXF + v[0] for v in F.V]; F.ys = [GROUND - v[2] for v in F.V]; F.cos = 1; self.ends.faces.add((F.nm, F.fi)); return
        if F.nm == 'torso' and F.fi in KNOT_F:
            F.vn, F.xs = 'front', [CXF + v[0] for v in F.V]; F.ys = [GROUND - v[2] for v in F.V]; F.cos = 1; return
        if (F.nm == 'torso' and (F.fi in TORSO_BODY or F.fi in SASH_OUT) and F.P.get('solid', {}).get(F.fi) is None) or (F.nm == 'skirt' and F.fi < SKIRT_OUT):
            # 胴・帯・すそは、胴の まわりの 方位で 前半分は 正面の絵、うしろ半分は うしろの絵（見本の たけ・げんじい）。横の絵は うで・手が 胴の
            #   前に あるので 使わない（胴の 横に 階段の ある はだ色の 手の かげが 出た）。横へ 回る 所は はばを 点ごとの 方位で しぼる（±50° で 1、真横で 0.8）。
            #   前か うしろかは 四角（2 つの 三角形）の 中心で 決める（三角形ごとだと 横で 前と うしろの 絵が 1 つおきに なる）
            b_ = 0 if F.nm == 'skirt' else sb0 if F.fi in SASH_OUT else TORSO_BODY.start; q = b_ + (F.fi - b_) // 2 * 2
            m = np.array(F.P['v'], float)[F.P['f'][q] + F.P['f'][q + 1]].mean(0)
            if m[1] < -4: F.vn, F.xs = 'front', [CXF + sheet_kx(v, False) * v[0] for v in F.V]
            else: F.vn, F.xs = 'back', [CXB - sheet_kx(v, True) * v[0] for v in F.V]
            F.ys = [GROUND - v[2] for v in F.V]; F.cos = 1; return
        if F.nm in ('thighR', 'thighL') and F.P.get('solid', {}).get(F.fi) is None:
            # 半ズボン: 足の 軸の まわりの 方位で 前 ±50°・うしろ ±50°・外の 横。内がわ（横の絵に ない）は 前・うしろの絵を 足の 中心から はば 85 % で
            sg = 1 if F.nm[-1] == 'L' else -1; m = F.V.mean(0); row = GROUND - m[2]
            cx = sg * interp([(q[0], q[1]) for q in SHORTS], row); cy = interp([(q[0], q[3]) for q in SHORTS], row)
            az = math.degrees(math.atan2((m[0] - cx) * sg, -(m[1] - cy)))
            if abs(az) <= 50: F.vn, F.xs = 'front', [CXF + v[0] for v in F.V]
            elif abs(az) >= 130: F.vn, F.xs = 'back', [CXB - v[0] for v in F.V]
            elif az > 0:   # 外の 横。横の絵で 手が かさなる 所（x 690 より 前・指先 y 488 まで）は、手の 下の 半ズボンの 行から 取る
                F.vn, F.xs = ('left' if sg > 0 else 'right'), [CXS + v[1] for v in F.V]
                F.ys = [max(GROUND - v[2], 492) if x < 690 else GROUND - v[2] for x, v in zip(F.xs, F.V)]; F.cos = 1; return
            elif m[1] < cy: F.vn, F.xs = 'front', [CXF + cx + .85 * (v[0] - cx) for v in F.V]
            else: F.vn, F.xs = 'back', [CXB - cx - .85 * (v[0] - cx) for v in F.V]
            F.ys = [GROUND - v[2] for v in F.V]; F.cos = 1; return
        if F.nm in FOOT_SKIN and F.fi in FOOT_SKIN[F.nm] and F.cos < .3 and F.sol is None:
            # 足の 甲・足首の 内がわ（どの 絵にも ほぼ 横向きの 面）は、1 色に すると 絵の ひもを まぜて 茶色の まだらに なる（げんじい）。はだの 1 色
            F.sol = FOOT_TOP if F.n[2] > .5 else FOOT_SIDE; return
        if F.nm[:-1] == 'shin' and F.fi in DOME_F[F.nm] and F.sol is None:
            # ひざの ドーム: ひざを 曲げて すその 外に 出たとき、半ズボンの 布が ひざを おおって 見える よう、半ズボンの 影の 茶の 1 色
            #   （正面の絵 x 230・y 584）。巻き布の 上の 行（y 602）を 写すと 走りで ひざが 灰色、巻き布の クリームに すると すその 暗い うらと
            #   あわせて ひざ当てに 見えた
            F.sol = (74, 58, 45); return
        if F.nm[:-1] == 'shin' and F.fi in WRAP_F[F.nm] and F.sol is None:
            # 巻き布: 足の 軸の まわりの 方位で 絵を 分ける（前 ±50°・うしろ ±50°・横）。点数で えらぶと、ななめから 横の絵と 前の絵の
            #   四角が まだらに 入った（見本は げんじいの ズボン）。前と うしろの絵は ±50° の 外で はばを 85 % まで しぼる
            sg = 1 if F.nm[-1] == 'L' else -1; cx = sg * 54.; j0 = WRAP0[F.nm] + (F.fi - WRAP0[F.nm]) // 2 * 2
            m = np.array(F.P['v'], float)[F.P['f'][j0] + F.P['f'][j0 + 1]].mean(0)   # 四角（2 つの 三角形）の 中心で 決める（三角形ごとだと 横で のこぎりの 歯）
            def ka(v, back):
                a = abs(math.degrees(math.atan2(v[0] - cx, -(v[1] + 1)))); a = 180 - a if back else a
                return 1 if a <= 50 else max(.85, 1 - .15 * (a - 50) / 40)
            az = abs(math.degrees(math.atan2(m[0] - cx, -(m[1] + 1)))); side = 'left' if m[0] - cx > 0 else 'right'
            if az <= 50 or (az < 130 and side in F.P.get('noview', ()) and m[1] < -1): F.vn, F.xs = 'front', [CXF + cx + ka(v, False) * (v[0] - cx) for v in F.V]
            elif az >= 130 or side in F.P.get('noview', ()): F.vn, F.xs = 'back', [CXB - cx - ka(v, True) * (v[0] - cx) for v in F.V]
            else: F.vn, F.xs = side, [CXS + v[1] for v in F.V]
            F.ys = [GROUND - v[2] for v in F.V]; F.cos = 1; return
        if F.nm[:-1] == 'upper' and (F.fi in SLEEVE_F[F.nm[-1]] or F.fi in CUFF_F[F.nm[-1]]) and F.fi not in F.P.get('solid', {}):
            # そでと そで口の 外: 面の 向きで 絵を 分ける（外を 向く 面は 横の絵、前は 正面、うしろは うしろの絵。見本の たけ）。
            #   体を 向く 内がわの 面は 横の絵に しない（横の絵の その 所は 手前の うで）
            n = F.n; sg = 1 if F.nm[-1] == 'L' else -1
            V = F.V
            if F.fi in CUFF_F[F.nm[-1]]:   # そで口: 点を 軸に そって そで口の まん中（はしから 13 px）へ 4 割 寄せて 写す（3 面図の 向きごとに
                #   そで口の 上の ふちが 2〜3 px ちがい、上の ふちの 面が 横の絵の そでの 影を 拾って 暗い 欠けに なった）
                c0, dd = CUFF_AX[sg]; V = np.array([v + dd * (13 - np.dot(v - c0, dd)) * .4 for v in V])
            if abs(n[0]) >= abs(n[1]) and n[0] * sg > 0: F.vn, F.xs = ('left' if n[0] > 0 else 'right'), [CXS + v[1] for v in V]
            elif n[1] < 0: F.vn, F.xs = 'front', [CXF + v[0] for v in V]
            else: F.vn, F.xs = 'back', [CXB - v[0] for v in V]
            F.ys = [GROUND - v[2] for v in V]; F.cos = 1; return
        if F.nm[:-1] in ('fore', 'hand') and F.vn in ('left', 'right') and F.sol is None and F.fi in F.P.get('oref', {}):
            # 前うで・手の 横の絵の 面: 前後を 向く 面ほど、写す 点を うでの 軸へ 寄せる（横の絵の うでの ふちには 絵の こい りんかくが あり、
            #   前うでの 下を 向く 面が それを 拾って、下から 見ると 階段の すじに 見えた）
            c = CXS + F.P['oref'][F.fi][1]; k = .35 * abs(F.n[1])
            F.xs = [x + (c - x) * k for x in F.xs]
        if F.nm == 'torso' and F.fi in BAND_TOP:
            # えりの 帯の 上の 面: 帯の まん中の 線へ 寄せた 点で 写す（絵の ふちの こい 線・下着・はだを 拾わない）。面の 向きの 方位で 絵を 分ける
            V = np.array([BAND_PULL[i] for i in F.P['f'][F.fi]]); n = F.n; az = math.degrees(math.atan2(n[0], -n[1]))
            if abs(az) <= 50 or F.fi in BAND_FRONT: F.vn, F.xs = 'front', [CXF + v[0] for v in V]
            elif abs(az) >= 130: F.vn, F.xs = 'back', [CXB - v[0] for v in V]
            else: F.vn, F.xs = ('left' if az > 0 else 'right'), [CXS + v[1] for v in V]
            F.ys = [GROUND - v[2] for v in V]; F.cos = 1; return
        if F.nm == 'hat' and F.fi in HAT_OUT:
            # 笠の 外の 面: 面の 向きの 方位で 絵を 分ける（前 ±45°・うしろ ±45°・横）。つばの はしの 点は てっぺんへ 5 px 寄せて 写す
            #   （絵の つばの ふちの 線と 背景の 白を 拾わない）
            n = F.n; az = math.degrees(math.atan2(n[0], -n[1]))
            V = [v + (HAT_TIP - v) * min(1, 5 / max(np.linalg.norm(HAT_TIP - v), 1e-6)) for v in F.V]
            if abs(az) <= 45: F.vn, F.xs = 'front', [CXF + v[0] for v in V]
            elif abs(az) >= 135: F.vn, F.xs = 'back', [CXB - v[0] for v in V]
            else: F.vn, F.xs = ('left' if az > 0 else 'right'), [CXS + v[1] for v in V]
            F.ys = [GROUND - v[2] for v in V]; F.cos = 1; return
        if F.nm == 'head' and F.fi in F.P['hair']:
            # 髪: 面の 向きの 方位で 絵を 分ける（前 ±45°・うしろ ±45°・横）。点数で えらぶと、もみあげの 面が 正面の絵の ほおの ふちを 写し、
            #   横から 耳の 前に 明るい 帯が 出た
            n = F.n; az = math.degrees(math.atan2(n[0], -n[1])); mX = abs(F.V[:, 0].mean())
            if abs(az) <= (45 if mX < 42 else 20): F.vn, F.xs = 'front', [CXF + v[0] for v in F.V]; lo = lambda x: 110 if abs(x - CXF) < 45 else 120
            #   もみあげ（顔の ふちより 外）は 前を 向く 面も 横の絵（正面の絵の もみあげは ひもと 重なり、うめた 所が 髪と はだの まざった 色）
            elif abs(az) >= 135: F.vn, F.xs = 'back', [CXB - v[0] for v in F.V]; lo = lambda x: 152
            else: F.vn, F.xs = ('left' if az > 0 else 'right'), [CXS + v[1] for v in F.V]; lo = lambda x: 121 + (x - 600) * 30 / 145
            # 笠の 下ふち（絵の 行）より 上は 笠が 描いてあるので、その 行まで 下げて 写す（横から 笠の うしろの 下に 笠の 色の かけらが 出た）
            F.ys = [max(GROUND - v[2], lo(x)) for x, v in zip(F.xs, F.V)]; F.cos = 1; return
        if F.nm != 'head' or F.fi not in HEAD_LOFT: return
        sol = head_solid(F.fi)
        if sol is JAW_UNDER and F.n[2] > -.45: sol = NECK_S   # あごの 線の うしろでも 横を 向く 面は 首の 横
        if sol is not None: F.sol = sol; return
        # はだの 面は 頭の まわりの 方位で 絵を 分ける（前 ±50°・うしろ ±50°・横。見本の たけ・げんじい）。
        #   口より 下（y 198 から）は 面の 向きで 分ける（前より 横を 向く 面は 横の絵）
        m = F.V.mean(0); az = math.degrees(math.atan2(m[0] - FACE_C, -(m[1] + 4)))
        if GROUND - m[2] >= 198: az = 0 if -F.n[1] >= abs(F.n[0]) else 90 * np.sign(m[0])
        if GROUND - m[2] >= 228: az = 0   # えりの 中の 首の 前は 正面の絵（head_solid が 横を 1 色に する）
        if abs(az) <= 50: F.vn, F.xs = 'front', [CXF + v[0] for v in F.V]
        elif abs(az) >= 130: F.vn, F.xs = 'back', [CXB - v[0] for v in F.V]
        else: F.vn, F.xs = ('left' if m[0] > 0 else 'right'), [CXS + v[1] for v in F.V]
        F.ys = [GROUND - v[2] for v in F.V]; F.cos = 1
        if GROUND - m[2] >= 228: F.ys = [max(y, 237) for y in F.ys]   # えりの 中の 首: あごの 影（絵の y 237 まで）の 下の 明るい はだを 写す（影の ふちが ななめから 段々の 茶の かたまりに 見えた。影は y 219〜228 の 1 色）

finish(GoheiRules())
