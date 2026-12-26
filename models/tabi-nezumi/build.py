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


# ---- 頭: ねずみの 頭は 鼻先が 前へ 長く のびるので、高さごとの 輪では なく、前後（Y）に 切った 輪を 鼻先 → 頭の うしろへ つなぐ ----
#   3 面図を 行ごと・列ごとに 読んだ 数（正面の絵の 顔の 中心 x 304、横の絵 Y = x − 670、行は 絵の y）:
#   横の絵の 上の りんかく: 鼻の 上 (Y −92, 204) → −80: 197 → −70: 192 → −60: 181 → −55: 171 → −50: 166 → −40: 160 → −30: 155 → −20: 151 → −10〜+20: 150（耳に かくれる）。
#     下の りんかく: 鼻の 下 (−95, 227) → −80: 235 → −70: 240 → −55〜−30: 242〜245（あごの 下。その下は 巻き布）。うしろの はし Y +43（y 196〜212）。
#   正面の絵の 顔の はば（中心から）: y 156 で ±25、170 ±41、180 ±46、192 ±49.5、204 ±52、212 ±53、224 ±48.5、232 ±41.5、236 ±34、240 ±25、あご先 245。
#   うしろの絵の はば: y 184 ±51、200 ±50.5、208 ±53.5、224 ±48、232 ±42（その下は 巻き布）。
#   目は 正面の絵で X ±27（中心 x 276・330、y 190）、横の絵で Y −33（x 629〜645、y 177〜205）。どちらの 絵でも ほぼ まるく 見えるので、
#     目の のる 面は 前と 横の あいだ（45°）を 向く。頭の 輪は 目の 所（Y −33）で はば ±31 まで 細く、そこから うしろで ±53 へ 広がる。
#   鼻は こげ茶の 玉（正面 x 295〜313・y 205〜222、横 Y −106〜−92）。ひげの 根もとは 正面で X ±19〜20（y 215〜225）。
head = part('head', 'torso', (0, 10, GROUND - NECK))
NZ = lambda y: GROUND - y
# 輪の 半分の 9 点（上の まん中 → 人の 左 → 下の まん中）。点の 意味は どの 段も 同じ:
#   0 上の まん中（鼻すじ・頭の 上）、1 鼻すじの 横、2 まゆ（目の 上 y 175 前後）、3 目の 線（y 190）、4 目の 下（y 205）、5 ほお（いちばん 広い）、6 あご、7 あごの 下、8 下の まん中
#   目の 面: 正面の絵で 目は 横に 24・たて 28、横の絵で 横に 18・たて 28。目の のる 面は 前から 外へ 35° 回って いて、
#     y 190 で (X 15.5, Y −41) → (27, −33) → (38.5, −25) を 通る。−42・−33・−24 の 段の 3 番の 点を この 線に 置く。
#   鼻すじは 上の 2 点で とがった 尾根（正面の絵で 鼻から おでこへ たての 線、目の 内の すみへ ななめの 線）。
HEAD_SL = [   # (Y, [(X, 行) × 9])
    (-95, [(0, 205), (4, 205.7), (7.5, 207.5), (10, 210.5), (11.5, 215), (11.5, 219), (10, 223), (6, 226), (0, 227.5)]),
    (-82, [(0, 198), (5, 198.8), (9.5, 201.5), (13.5, 206), (16, 212), (17, 219), (15.5, 226), (10, 231.5), (0, 234)]),
    (-68, [(0, 190.5), (5.5, 191.3), (10.5, 194), (14.5, 198.5), (18.5, 206), (21, 216), (20, 228), (13, 236.5), (0, 240)]),
    (-55, [(0, 171.5), (4.5, 172.5), (7, 178), (9, 190), (15, 203), (21.5, 214), (23, 227), (15.5, 237.5), (0, 242)]),
    (-42, [(0, 162), (6, 163.5), (11, 176), (14.5, 190), (20, 205), (27, 216), (28, 229), (18.5, 240), (0, 244.5)]),
    (-33, [(0, 158), (8, 159.5), (22, 175), (27, 190), (31.5, 205), (36, 216), (35, 230), (22, 241.5), (0, 245)]),    # 目の まん中
    (-24, [(0, 154.5), (10, 156), (31, 172), (38, 190), (41.5, 205), (44, 216), (42, 230), (28, 242), (0, 246)]),
    (-12, [(0, 151), (14, 152.5), (38, 166), (46.5, 186), (50.5, 202), (52.5, 213), (47.5, 229), (32, 242.5), (0, 246)]),
    (4, [(0, 150), (16, 151.5), (39.5, 164), (48.5, 183), (52.5, 200), (53.5, 212), (48, 227), (32, 240), (0, 244)]),
    (20, [(0, 152.5), (16, 154), (39, 165), (49, 182), (51.5, 198), (52, 210), (47.5, 225), (32, 235), (0, 238)]),
    (32, [(0, 160.5), (14, 162), (33, 171), (42, 185), (45, 199), (45, 210), (41, 221), (28, 229), (0, 231)]),
    (40, [(0, 174), (10, 175), (23, 181), (29, 191), (31, 200), (31, 208), (28, 215), (18, 220), (0, 222)]),
]
HEAD_BACK = (0, 44.5, 199)   # 頭の うしろの まん中（横の絵の うしろの はし x 713〜715）
def head_ring(Y, half):
    return [(x, Y, NZ(row)) for x, row in half] + [(-x, Y, NZ(row)) for x, row in half[-2:0:-1]]
HR = [head_ring(*sl) for sl in HEAD_SL]
HC = [(0, sl[0], NZ((sl[1][0][1] + sl[1][-1][1]) / 2)) for sl in HEAD_SL]
f0 = len(head['f']); loft_c(head, HR, HC, cap0=True, cap1=False)
# うしろの ふた: 最後の 輪から うしろの まん中の 1 点へ
o = len(head['v']); head['v'].append((HEAD_BACK[0], HEAD_BACK[1], NZ(HEAD_BACK[2]))); n_ = len(HR[0]); last0 = (len(HR) - 1) * n_   # 頭の 輪は 部品の 点の 0 番から
for k in range(n_): head['f'].append([last0 + k, last0 + (k + 1) % n_, o]); head['oref'][len(head['f']) - 1] = np.array([0, 30, NZ(200)])
HEAD_SKIN = set(range(f0, len(head['f'])))

# 鼻: こげ茶の 玉（鼻先の ふたの 前に 出る）。正面 中心 (x 304, y 213.5)・はば ±9.5・高さ ±8.5、横で Y −106〜−92
f1 = len(head['f'])
NOSE_R = [(-92, 9.0, 8.0), (-97, 9.8, 8.8), (-102, 8.0, 7.2), (-105.5, 4.0, 4.0)]   # (Y, 左右の 半分, 上下の 半分)
NR = [ring(1, Y, NZ(213.5), hx, hx, hz, hz, 8, 2.2) for Y, hx, hz in NOSE_R]
NR = [[(x, y, z) for x, y, z in r] for r in NR]
# ring は XY の 輪なので、XZ の 輪に 置きなおす（Y を 一定に）
def xz_ring(cx, Y, zc, hx, hz, n, p=2.2, rot=.5):
    return [(cx + hx * sup(math.sin(2 * math.pi * (k + rot) / n), p), Y, zc + hz * sup(math.cos(2 * math.pi * (k + rot) / n), p)) for k in range(n)]
NR = [xz_ring(1, Y, NZ(213.5), hx, hz, 8) for Y, hx, hz in NOSE_R]
loft_c(head, NR, [(1, Y, NZ(213.5)) for Y, _, _ in NOSE_R], cap0=True, cap1=True)
NOSE_F = set(range(f1, len(head['f'])))

# 首: 頭の 下から 巻き布の 中へ（巻き布に かくれる。頭が 回っても すきまが 出ない ように）
f2 = len(head['f'])
NK = [xz_ring(0, 0, 0, 1, 1, 1)]  # ダミー（下で 置きかえ）
NK = [ring(0, 8, NZ(y), r, r, rf, rb, 10, 2.2) for y, r, rf, rb in ((236, 30, 30, 28), (262, 30, 28, 26), (285, 28, 26, 24))]
loft_c(head, NK, [(0, 8, NZ(y)) for y in (236, 262, 285)], cap0=False, cap1=True)
NECK_F = set(range(f2, len(head['f'])))

# 耳: 頭の 上の 横から 出る 大きな 丸い 板（うすい おわん）。正面の絵で 外の はし ±78・中心 X ±53・y 123〜182、横の絵で Y 0〜47（中心 23.5）。
#   正面で はば 51、横で 47 に 見え、どちらの 絵でも 内がわ（桃色）が 見えるので、板は 正面から 外へ 42° 回って いる（板の はば 64、高さ 58）。
#   内がわは くぼみ（ふちの 輪 → 桃色の さかいの 輪を 3.5 px 奥へ → まん中 5 px 奥）、うらは ふくらむ（うしろの絵で 白い うらが 多面の 玉に 見える）。
#   内の 下の すみは 頭の 中に うまる。
EAR_TH = math.radians(42); EAR_C = (53, 23.5, 152.5); EAR_RU, EAR_RV = 31.5, 29.5
# 内の 桃色の さかい: 耳の 中心から ふちの 点 k への 道の どこまで 桃色か（正面の絵を 1 画素ずつ 読んだ。k 0 が 外、2 が 上、
#   4〜5 が 頭の がわ、7 が 下）。頭の がわは ふちの クリーム色が 広く（.42〜.59）、外と 下は 桃色が ふちまで くる。
#   k 6 は 正面の絵で 頭に かくれるので .80。はじめは どこも .66 に して いて、横から 見ると 耳の 前の 上に クリーム色が 大きく 出た
EAR_IN = {1: [.94, .89, .70, .54, .42, .46, .80, .93, .95, .96], -1: [.92, .88, .70, .59, .46, .50, .80, .95, .89, .92]}
EAR_FOLD = 7
EAR_F = {}; EAR_CEN = {}; EAR_INW = {}   # EAR_INW: 内の 点の 番号 → 頭の がわの 重み w
def ear(sg):
    u = np.array([sg * math.cos(EAR_TH), math.sin(EAR_TH), 0.]); n = np.array([sg * math.sin(EAR_TH), -math.cos(EAR_TH), 0.]); up = np.array([0, 0, 1.])
    C = np.array([sg * EAR_C[0], EAR_C[1], NZ(EAR_C[2])])
    K = 10; rim, inn, bk = [], [], []
    for k in range(K):
        a = 2 * math.pi * (k + .5) / K; cu, sv = math.cos(a), math.sin(a)
        rv = EAR_RV * (1.04 if sv > 0 else .96)   # 上が 少し 大きい
        p = C + u * EAR_RU * cu + up * rv * sv
        q = C + (p - C) * EAR_IN[sg][k] - n * 3.5
        # 頭の がわは 前へ 折れる: 正面の絵では ふちの クリーム色が 広く、横の絵では 耳の 前の はしの クリーム色が 細く、
        #   桃色が 前の はしまで くる（横の絵の 耳の 前の はし x 665 は、平らな 板の 前の はし 673 より 前）。
        #   正面の絵での 位置（X と 高さ）は かえず、前後（Y）だけ 動かす: ふちを 前へ EAR_FOLD、内の 点を ふちと 同じ 前後へ 寄せる
        w = max(0., -cu)
        p = p + np.array([0, -EAR_FOLD * w, 0]); q[1] += (p[1] - q[1]) * .8 * w
        rim.append(p); inn.append(q); bk.append(p - n * 5.5)
    o = len(head['v']); head['v'] += [tuple(q) for q in rim + inn + bk] + [tuple(C - n * 5), tuple(C - n * 12)]
    ci, cb = o + 3 * K, o + 3 * K + 1; f0 = len(head['f']); fr, fb, fs = [], [], []
    for k in range(K):
        k1 = (k + 1) % K
        fr += [[o + k, o + k1, o + K + k1], [o + k, o + K + k1, o + K + k]]                   # ふち（内がわ）
        fr += [[o + K + k, o + K + k1, ci]]                                                   # くぼみ
        fs += [[o + k, o + k1, o + 2 * K + k1], [o + k, o + 2 * K + k1, o + 2 * K + k]]       # あつみ
        fb += [[o + 2 * K + k, o + 2 * K + k1, cb]]                                           # うら
    # 内がわの 面は n の 向きへ（基準の 点を 40 px 奥に 置くと、外の ふちの うすい かべが 外向きに 裏返り、正面から
    #   消えて 細い 三角だけ 残った）
    for fl, ref in ((fr, C - n * 1000), (fb, C + n * 40), (fs, None)):
        for f in fl:
            head['f'].append(f); fi = len(head['f']) - 1
            head['oref'][fi] = ref if ref is not None else C - n * 2.7
    EAR_CEN[sg] = C; EAR_INW.update({o + K + k: max(0., -math.cos(2 * math.pi * (k + .5) / K)) for k in range(K)})
    EAR_F[sg] = (set(range(f0, f0 + len(fr))), set(range(f0 + len(fr), f0 + len(fr) + len(fb))), set(range(f0 + len(fr) + len(fb), len(head['f']))))
    return set(range(f0, len(head['f'])))
EARS = ear(1) | ear(-1)

# 頭の 毛（てっぺんの 白い とげ 3 本）。正面の絵: まん中 (x 300, y 131)、人の 右 (288, 140)、人の 左 (318, 144)。
#   横の絵: とげは Y −30〜−10（x 640〜660）、先は Y −24（y 133）。うしろの絵: (1010, 128)・(997, 140)・(1030, 143)。
TUFTS = [((0, -16, 154), (-2, -24, 131), 5.5), ((-6, -14, 154), (-16, -19, 139), 4.5), ((6, -14, 154), (15, -11, 143), 4.5)]
f3 = len(head['f'])
for b, t, r in TUFTS:
    B = np.array([b[0], b[1], NZ(b[2])]); T = np.array([t[0], t[1], NZ(t[2])]); d = (T - B) / np.linalg.norm(T - B)
    a1 = np.cross(d, [0, 1, 0]); a1 /= np.linalg.norm(a1); a2 = np.cross(d, a1)
    o = len(head['v']); head['v'] += [tuple(B + r * (a1 * math.cos(q) + a2 * math.sin(q))) for q in (0, 2.1, 4.2)] + [tuple(T)]
    for k in range(3):
        head['f'].append([o + k, o + (k + 1) % 3, o + 3]); head['oref'][len(head['f']) - 1] = B
TUFT_F = set(range(f3, len(head['f'])))

# ひげ: 鼻先の 横から 外へ うしろへ のびる 細い とがった 3 角の 筒（左右 3 本ずつ）。
#   正面の絵: 根もと X ±19〜20（y 214・219・224）→ 先 X ±77（y 209・226・244）。うしろの絵: 先 X ±52〜78（y 211〜243）。横の絵: 根もと Y −72、先 Y −35。
WHISK = part('whiskers', 'head', head['pivot'])
WHISK_C = (68, 58, 52)   # ひげの 色（正面の絵の ひげの こい 画素の 平均に 近い）
for sg in (-1, 1):
    for (ry, ty) in ((214, 207), (219, 226), (224, 244)):
        R0 = np.array([sg * 19.5, -72, NZ(ry)]); T = np.array([sg * 78, -36, NZ(ty)]); d = (T - R0) / np.linalg.norm(T - R0)
        a1 = np.cross(d, [0, 0, 1]); a1 /= np.linalg.norm(a1); a2 = np.cross(d, a1)
        o = len(WHISK['v']); WHISK['v'] += [tuple(R0 + 1.1 * (a1 * math.cos(q) + a2 * math.sin(q))) for q in (0, 2.1, 4.2)] + [tuple(T)]
        for k in range(3):
            WHISK['f'].append([o + k, o + (k + 1) % 3, o + 3]); WHISK.setdefault('oref', {})[len(WHISK['f']) - 1] = R0
WHISK['solid'] = {i: WHISK_C for i in range(len(WHISK['f']))}; WHISK['double'] = True

# 片めがね: 人の 右目の 前の 金の 輪（正面の絵で 中心 (x 276, y 192)・外の 半径 15.5・内 11.5）。
#   目の のる 面は 前から 外へ 回って いるので、輪も 面に そって 外へ 30° 回し、面の 2 px 前に 浮かせる（置き場所は 下で 頭の 面から 決める）。
MONO = part('monocle', 'head', head['pivot'])
def ray_hit(P, faces, o, d):
    """点 o から 向き d へ 進む 光線が 部品 P の 面（faces）に 当たる いちばん 近い 所（t, 面の 番号）"""
    V = np.array(P['v'], float); best = (None, None)
    for fi in faces:
        a, b, c = V[P['f'][fi]]; e1, e2 = b - a, c - a; h = np.cross(d, e2); det = np.dot(e1, h)
        if abs(det) < 1e-9: continue
        sv = o - a; u = np.dot(sv, h) / det
        if u < 0 or u > 1: continue
        q = np.cross(sv, e1); v = np.dot(d, q) / det
        if v < 0 or u + v > 1: continue
        t = np.dot(e2, q) / det
        if t > 0 and (best[0] is None or t < best[0]): best = (t, fi)
    return best
# 輪の 絵（行 192 と 列 276 で 色を 読んだ）: 外の りんかく x 257・292、y 173・208 → 中心 (275, 190.5)、外の 半径 17.5。
#   金の 帯は 半径 14〜16.5、その 内の 細い 線（13）から 内が レンズ（白に 十字）
MONO_PX, MONO_PY = 275, 190.5
MONO_X, MONO_ROW, MONO_RO, MONO_RI = MONO_PX - CXF, MONO_PY, 17.2, 12.6
_t, _fi = ray_hit(head, HEAD_SKIN, np.array([MONO_X, -200., NZ(MONO_ROW)]), np.array([0, 1., 0]))
MONO_C = np.array([MONO_X, -200 + _t, NZ(MONO_ROW)])
_az = math.radians(-35)   # 輪の 向き: 前から 人の 右へ 35°（目の のる 面と 同じ）
MONO_N = np.array([math.sin(_az), -math.cos(_az), 0.]); MONO_C = MONO_C + MONO_N * 3.5
_a1 = np.array([math.cos(_az), math.sin(_az), 0.]); _a2 = np.array([0, 0, 1.])
K = 12; o = len(MONO['v'])
for k in range(K):
    q = 2 * math.pi * k / K; dv = _a1 * math.cos(q) + _a2 * math.sin(q)
    MONO['v'] += [tuple(MONO_C + dv * MONO_RO), tuple(MONO_C + dv * MONO_RI), tuple(MONO_C + dv * MONO_RO - MONO_N * 3), tuple(MONO_C + dv * MONO_RI - MONO_N * 3)]
MONO_FRONT, MONO_BAND = set(), set()
for k in range(K):
    a, b = o + 4 * k, o + 4 * ((k + 1) % K)
    for f, kind in (([a, b, b + 1], 'f'), ([a, b + 1, a + 1], 'f'), ([a, b, b + 2], 'o'), ([a, b + 2, a + 2], 'o'), ([a + 1, b + 1, b + 3], 'i'), ([a + 1, b + 3, a + 3], 'i')):
        MONO['f'].append(f); fi = len(MONO['f']) - 1
        if kind == 'f': MONO.setdefault('oref', {})[fi] = MONO_C - MONO_N * 30; MONO_FRONT.add(fi)
        elif kind == 'o': MONO['oref'][fi] = MONO_C - MONO_N * 1.5; MONO_BAND.add(fi)
        else:
            v = np.array(MONO['v'][a + 1]); MONO['oref'][fi] = MONO_C + (v - MONO_C) * 3 - MONO_N * 1.5; MONO_BAND.add(fi)
MONO_C3 = (168, 128, 62)   # 片めがねの 金（正面の絵の 輪の 明るい 所 x 266・y 182 あたり）
MONO['solid'] = {fi: MONO_C3 for fi in MONO_BAND}

# 片めがねの つる と 鼻あて: 正面の絵では 輪の 左右に 細い 金の 線（つる x 248〜259・y 190、鼻あては x 291 から 鼻すじを
#   こえて x 313・y 191 へ 弓なりに）。絵の まま だと ななめから 引きのばされた よごれに 見えたので、頭の 面に そう 細い 針金に する
HV = np.array(head['v'], float)
def surf(o, d):
    """光線が 頭の はだに 当たる 点と、その 面の 外向きの 法線"""
    t, fi = ray_hit(head, HEAD_SKIN, np.array(o, float), np.array(d, float)); a, b, c = HV[head['f'][fi]]
    nn = np.cross(b - a, c - a); nn /= np.linalg.norm(nn); p = np.array(o, float) + t * np.array(d, float)
    return p, (nn if np.dot(nn, d) < 0 else -nn)
def wire(pts, nrms, r=1.25, lift=1.6):
    """点の 列に そう 4 角の 細い 針金（面から lift だけ うかせる）。面は MONO に 金の 1 色で 足す"""
    o = len(MONO['v']); C = [p + n * lift for p, n in zip(pts, nrms)]
    for i, (c, n) in enumerate(zip(C, nrms)):
        t = C[min(i + 1, len(C) - 1)] - C[max(i - 1, 0)]; t /= np.linalg.norm(t); b = np.cross(t, n); b /= np.linalg.norm(b); n2 = np.cross(b, t)
        MONO['v'] += [tuple(c + n2 * r), tuple(c + b * r), tuple(c - n2 * r), tuple(c - b * r)]
    for i in range(len(C) - 1):
        for k in range(4):
            a0, a1, b0, b1 = o + 4 * i + k, o + 4 * i + (k + 1) % 4, o + 4 * (i + 1) + k, o + 4 * (i + 1) + (k + 1) % 4
            for f in ([a0, a1, b1], [a0, b1, b0]):
                MONO['f'].append(f); fi = len(MONO['f']) - 1; MONO['oref'][fi] = (C[i] + C[i + 1]) / 2; MONO['solid'][fi] = MONO_C3
# 鼻あて: 輪の 右の ふち（輪の 中心から _a1 へ）→ 鼻すじ → 左の 目がしら（正面の絵 x, 行）
BR = [(291, 190), (295, 186.5), (299, 185), (303, 184.5), (307, 185), (311, 187.5), (314, 191)]
_br = [surf((x - CXF, -200, NZ(y)), (0, 1, 0)) for x, y in BR]
_e = MONO_C + _a1 * (MONO_RO - .5) - MONO_N * 1.5   # 輪の ふちの 中
wire([_e] + [p for p, _ in _br[1:]], [MONO_N] + [n for _, n in _br[1:]])
# つる: 輪の 左の ふち → 頭の 横を うしろへ、耳の 根もとの 前（Y 6・行 185）まで。横は 人の 右から 光線を 当てる
TM = [(-14, 189.5), (-8, 188.5), (-2, 187.5), (4, 186)]
_tm = [surf((-200, Y, NZ(y)), (1, 0, 0)) for Y, y in TM]
_e2 = MONO_C - _a1 * (MONO_RO - .5) - MONO_N * 1.5
wire([_e2] + [p for p, _ in _tm], [-_a1] + [n for _, n in _tm])

# ---- 胴（ベストと シャツ）: 首の 付け根から ベストの すそまで ----
#   正面の絵: ベストの 横の ふちは 行 380 で x 222・383（うしろの マントの こげ茶との さかい）、440 で 218・388。すそ 行 455〜470。
#   横の絵: ベストの 前は x 605〜612（Y −65〜−58。行 330〜460）、うしろは マントに かくれる（Y +50 と した）。
TORSO = [(244, 30, 28, 30), (258, 48, 40, 38), (280, 66, 50, 46), (305, 74, 56, 50), (335, 78, 58, 50), (370, 80, 60, 50),
         (405, 82, 61, 50), (440, 84, 62, 50), (462, 85, 62, 50), (471, 82, 58, 47)]   # (行, 左右の 半分, 前の 半分, うしろの 半分)
torso = part('torso', 'root', (0, 0, GROUND - HIP))
TR = [ring(0, 0, GROUND - r, hx, hx, yf, yb, 12, 2.2) for r, hx, yf, yb in TORSO]
loft_c(torso, TR, [(0, 0, GROUND - r) for r, *_ in TORSO], col=True)
def torso_at(row, k=0.):
    """行 row の 胴の 輪の 寸法（左右の 半分, 前, うしろ）。k だけ 外へ"""
    t = interp([(r, hx) for r, hx, _, _ in TORSO], row), interp([(r, yf) for r, _, yf, _ in TORSO], row), interp([(r, yb) for r, _, _, yb in TORSO], row)
    return t[0] + k, t[1] + k, t[2] + k
def az_pt(az, hx, yf, yb, p=2.2):
    """方位 az（0 が 前、90° が 人の 左）の 超だ円の 点（X, Y）"""
    s_, c_ = math.sin(az), math.cos(az)
    return hx * sup(s_, p), -(yf if c_ >= 0 else yb) * sup(c_, p)

# ベルト: 胴の 輪の 2.5 px 外の 帯（行 400〜424）。前の 面は 正面の絵（ベルトと バックルが 描いてある）、ほかは 1 色
BELT_C = (122, 84, 52)
belt = part('belt', 'torso', (0, 0, GROUND - HIP))
BR_ = [ring(0, 0, GROUND - r, *(lambda d: (d[0], d[0], d[1], d[2]))(torso_at(r, 2.5)), 16, 2.2) for r in (400, 412, 424)]
f0 = len(belt['f']); loft_c(belt, BR_, [(0, 0, GROUND - r) for r in (400, 412, 424)], cap0=False, cap1=False)
BELT_F = set(range(f0, len(belt['f'])))
# バックル: 正面の絵の x 284〜321・行 400〜427 の 板（ベルトの 1.5 px 外、厚み 2.5）
def plate(P, x0, x1, r0, r1, base, th, n_=None):
    """正面の絵の 四角（x0〜x1, 行 r0〜r1）を、胴の 前の 面から base 外に 厚み th で 置いた 板。角を 少し 落とす"""
    pts = []
    for x, r in ((x0 + 2, r0), (x1 - 2, r0), (x1, r0 + 2), (x1, r1 - 2), (x1 - 2, r1), (x0 + 2, r1), (x0, r1 - 2), (x0, r0 + 2)):
        X = x - CXF; hx, yf, yb = torso_at(r, base); Y = -yf * (max(0., 1 - abs(X / hx) ** 2.2)) ** (1 / 2.2)
        pts.append((X, Y, GROUND - r))
    c = np.mean(pts, 0); o = len(P['v']); P['v'] += [tuple(q) for q in pts] + [(q[0], q[1] - th, q[2]) for q in pts]
    n = len(pts); f0 = len(P['f'])
    for k in range(n):
        k1 = (k + 1) % n; P['f'] += [[o + k, o + k1, o + n + k1], [o + k, o + n + k1, o + n + k]]
    for k in range(1, n - 1): P['f'] += [[o + n, o + n + k, o + n + k + 1]]
    for j in range(f0, len(P['f'])): P.setdefault('oref', {})[j] = c + np.array([0, 6, 0])
    return set(range(f0, len(P['f'])))
BUCKLE_F = plate(belt, 284, 321, 400, 427, 3.5, 2.5)
# ポーチ: 正面の絵の 人の 右 x 215〜255・行 397〜448、左 x 357〜398・行 403〜450。胴の 面に 背を つけた 角の まるい 箱（厚み 13）
POUCH = [(-1, 215, 255, 397, 448), (1, 357, 398, 403, 450)]
pouch = part('pouches', 'torso', (0, 0, GROUND - HIP))
for sg, x0, x1, r0, r1 in POUCH:
    Xc = (x0 + x1) / 2 - CXF; rm = (r0 + r1) / 2; hx, yf, yb = torso_at(rm, 1)
    az = math.asin(max(-1, min(1, (abs(Xc) / hx) ** (2.2 / 2)))) * sg   # 背が つく 胴の 方位（だいたい）
    P0 = np.array([*az_pt(az, hx, yf, yb), 0.]); nrm = np.array([math.sin(az), -math.cos(az), 0.]); u = np.array([math.cos(az), math.sin(az), 0.])
    hw = (x1 - x0) / 2 / max(.5, abs(math.cos(az)) ** .5); D = 13
    rings_ = []
    for r in (r0, r0 + 3, r1 - 3, r1):
        ins = 2.5 if r in (r0, r1) else 0
        q = []
        for a_, b_ in ((-1, 0), (-1, 1), (-.75, 1.08), (.75, 1.08), (1, 1), (1, 0)):
            q.append(tuple(P0 + u * a_ * (hw - ins) + nrm * (b_ * (D - ins) - 3) + np.array([0, 0, GROUND - r])))
        rings_.append(q)
    loft_c(pouch, rings_, [tuple(P0 + nrm * 2 + np.array([0, 0, GROUND - r])) for r in (r0, r0 + 3, r1 - 3, r1)], col=True)

# ---- スカーフ: 首に 巻いた 厚い 布。前は V に たれて 行 300、うしろも V で 行 290 ----
#   正面の絵で 行 262 の はば x 230〜375（±73）、横の絵で 前 x 612（Y −58、行 280）・うしろ x 720（Y 50、行 265）
scarf = part('scarf', 'torso', (0, 0, GROUND - NECK))
SCARF = [(236, 31, 30, 31, 0, 0), (250, 58, 50, 46, 0, 0), (266, 72, 58, 52, 0, 0), (279, 68, 56, 50, 18, 9), (284, 40, 40, 36, 20, 10)]
#   (行, 左右の 半分, 前, うしろ, 前の まん中で 下がる 行, うしろの まん中で 下がる 行)
NS = 16; SR = []; SC = []
for r, hx, yf, yb, df, db in SCARF:
    q = []
    for k in range(NS):
        az = 2 * math.pi * (k + .5) / NS; X, Y = az_pt(az, hx, yf, yb, 2.0); c_ = math.cos(az)
        q.append((X, Y, GROUND - (r + df * max(0, c_) ** 3 + db * max(0, -c_) ** 3)))
    SR.append(q); SC.append((0, 0, GROUND - r))
loft_c(scarf, SR, SC, cap0=False, cap1=False)

# ---- 肩かけ（上の 段）: 首から 肩の 先へ 広がる 布。すその 行は 方位ごと（うしろは 銃を 背負う 右の 肩で 上がる ななめ）----
#   正面の絵: すそ（模様の 帯の 下）は 行 316〜320、はば x 205〜400（±97）。横の絵: すその 前 Y −56（x 614）、うしろ Y +72。
#   うしろの絵（X = 1012 − x）: すそは x 900（X +112）で 行 325 → x 950（X +62）で 358（いちばん 下）→ まん中 342 → x 1050（X −38）で 310 → x 1090（X −78）で 270。
CAPE_HEM = [(0, 317), (45, 319), (90, 322), (115, 330), (138, 357), (160, 350), (180, 342), (208, 310), (230, 280), (250, 290), (270, 308), (300, 318), (330, 318), (360, 317)]
capelet = part('capelet', 'torso', (0, 0, GROUND - NECK))
NC = 24
def chem(az): return interp(CAPE_HEM, math.degrees(az) % 360)
CL = [(None, 246, 37, 32, 34), (.33, 0, 70, 48, 54), (.66, 0, 88, 54, 64), (1, 0, 99, 57, 72)]   # (すそへの 割合, 行, 左右, 前, うしろ)
CR = []
for t, r, hx, yf, yb in CL:
    q = []
    for k in range(NC):
        az = 2 * math.pi * (k + .5) / NC; X, Y = az_pt(az, hx, yf, yb, 2.1)
        row = r if t is None else 246 + (chem(az) - 246) * t
        q.append((X, Y, GROUND - row))
    CR.append(q)
LIP_C = (112, 62, 40)   # 肩かけの うら（正面の絵の すその 下の 影 x 240・行 322 あたり）
inner = [[(x * .95, y * .95 - (1.5 if y < 0 else -1.5) * 0, z + 5) for x, y, z in CR[-1]]]
f0 = len(capelet['f']); loft_c(capelet, CR + inner, [(0, 0, GROUND - 246), (0, 0, GROUND - 280), (0, 0, GROUND - 300), (0, 0, GROUND - 330), (0, 0, GROUND - 300)], cap0=False, cap1=False, col=True)
capelet.setdefault('solid', {}).update({j: LIP_C for j in range(f0 + 3 * 2 * NC, len(capelet['f']))})

# ---- ポンチョ（下の 段。rig の cape で ゆれる）: 背中と 両横を おおう 開いた 布。前の はしは 腕の うしろ（方位 ±125°）----
#   うしろの絵: はば 行 440 で x 900〜1125（±113）、すそは まん中 行 486、はし 行 455。正面の絵では 腕と 胴の あいだに うら（こげ茶）が 見える
#   （x 180〜222、行 380〜470）。横の絵では 腕の うしろ Y 30〜120。
cape = part('cape', 'torso', (0, 30, GROUND - 300))
PON = [(300, 82, 56), (340, 97, 70), (390, 107, 80), (430, 113, 87), (None, 116, 92)]   # (行, 左右, うしろ)
def phem(az): return interp([(125, 455), (150, 468), (180, 486), (210, 468), (235, 455)], math.degrees(az))
NP_ = 13; PR = []
for r, hx, yb in PON:
    q = []
    for k in range(NP_):
        az = math.radians(125 + 110 * k / (NP_ - 1)); X, Y = az_pt(az, hx, 0, yb, 2.2)
        q.append((X, Y, GROUND - (phem(az) if r is None else r)))
    PR.append(q)
f0 = len(cape['f']); loft_c(cape, PR, [(0, 0, GROUND - (r or 470)) for r, *_ in PON], cap0=False, cap1=False, col=True, closed=False)
PON_IN = (78, 44, 30)   # うら（正面の絵の 腕と 胴の あいだ x 195・行 430 の こげ茶）
cape['twoside'] = list(range(f0, len(cape['f']))); cape['twoside_solid'] = PON_IN

# ---- 房: 肩かけの すそと ポンチョの すそに たれる 小さな 房（4 角の つぶと 広がる ふさ。色は 1 色）----
TAS_C, TAS_K = (204, 164, 112), (170, 128, 82)   # ふさ（正面の絵の 房の 明るい 所）、つぶ（影）
tas = part('tassels', 'capelet', (0, 0, GROUND - NECK)); tasc = part('tasselsCape', 'cape', cape['pivot'])
def tassel(P, X, Y, row, L=30, R=5.5):
    o = len(P['v']); z0 = GROUND - row; f0 = len(P['f']); q = []
    for dz, r in ((-2, 3.2), (-6, 3.6), (-9, 2.2), (-L, R)):
        q += [(X + r * math.cos(a), Y + r * math.sin(a), z0 + dz) for a in (math.pi / 4 + k * math.pi / 2 for k in range(4))]
    P['v'] += q + [(X, Y, z0 + 1), (X, Y, z0 - L)]
    top, bot = o + 16, o + 17
    for k in range(4):
        k1 = (k + 1) % 4; P['f'].append([top, o + k1, o + k])
        for i in range(3): P['f'] += [[o + 4 * i + k, o + 4 * i + k1, o + 4 * (i + 1) + k1], [o + 4 * i + k, o + 4 * (i + 1) + k1, o + 4 * (i + 1) + k]]
        P['f'].append([o + 12 + k, o + 12 + k1, bot])
    for j in range(f0, len(P['f'])): P.setdefault('oref', {})[j] = np.array([X, Y, z0 - L / 2]); P.setdefault('solid', {})[j] = TAS_C if j - f0 >= 12 and (j - f0) % 8 not in (0, 1, 2) else TAS_K
for k in range(17):
    az = math.radians(-160 + 320 * k / 16) % (2 * math.pi)
    if abs(math.degrees(az) - 360 * (math.degrees(az) > 180)) < 22: continue   # 前の まん中は スカーフと 帯の 下
    X, Y = az_pt(az, 98, 56, 71, 2.1); tassel(tas, X, Y, chem(az) - 1, 28, 5)
for k in range(9):
    az = math.radians(132 + 96 * k / 8); X, Y = az_pt(az, 115, 0, 91, 2.2); tassel(tasc, X, Y, phem(az) - 1, 28, 5.5)

# ---- 弾帯と 肩ひも: 正面の絵の 線に そって、いちばん 手前の 面（スカーフ・肩かけ・胴・ベルト）に 寝かせた 帯 ----
#   弾帯（弾の 輪つき、はば 21）: 右の 肩の 上 (240, 266) → 肩かけの 上 (255, 290) → (262, 300) → 胸 (290, 327) → (320, 354) →
#     (350, 375) → 左の 腰 (378, 390)。肩ひも（はば 10）: 肩かけの 下 (334, 305) → (300, 345) → (270, 375) → 右の 腰 (252, 395)。
#     肩ひもは 弾帯の 下を とおる。色は 正面の絵を そのまま 写す（帯の 絵の 上に のる）
def front_hit(x, row, parts_):
    best = None
    for P in parts_:
        t, fi = ray_hit(P, range(len(P['f'])), np.array([x - CXF, -300., GROUND - row]), np.array([0, 1., 0]))
        if t is not None and (best is None or t < best[0]):
            V = np.array(P['v'], float); a_, b_, c_ = V[P['f'][fi]]; nn = np.cross(b_ - a_, c_ - a_); nn /= np.linalg.norm(nn)
            if nn[1] > 0: nn = -nn
            best = (t, nn)
    return np.array([x - CXF, -300 + best[0], GROUND - row]), best[1]
straps = part('straps', 'torso', (0, 0, GROUND - HIP))
SURF = [torso, capelet, scarf, belt]
for path, w, lift in (([(240, 266), (255, 290), (262, 300), (276, 314), (290, 327), (305, 341), (320, 354), (335, 365), (350, 375), (365, 384), (378, 390)], 21, 3.5),
                      ([(334, 305), (318, 324), (300, 345), (285, 360), (270, 375), (252, 395)], 10, 1.8)):
    hits = [front_hit(x, r, SURF) for x, r in path]
    pts = [p_ + n_ * lift for p_, n_ in hits]
    strap_band(straps, pts, [n_[:2] / (np.linalg.norm(n_[:2]) + 1e-9) for _, n_ in hits], w, 3)

# ---- 銃（ラッパの 口の 銃）: 台じりを 右の 肩の 上へ 出して、背中に ななめに 背負う。銃は 背中の 面（Y 78）の 中で 45° ----
#   正面の絵: 台じりの はしは (157, 212)〜(197, 192)、台じりは (235, 262) で 肩に かくれる（軸の 向き (0.70, 0.71)）。
#   横の絵: 台じりは x 752〜775（Y 82〜105）、行 187〜310。うしろの絵には 描いてない（正面・横に 合わせて 背中に 置く）。
#   形は 3 面図の 右の 武器の 絵から: 赤茶の 木の 台じり（穴あき）・手もと・前の 台、真ちゅうの 筒と ラッパの 口、真ちゅうの 帯。
GUN_WOOD, GUN_DARK, GUN_BRASS = (150, 78, 46), (104, 52, 32), (200, 160, 88)
gun = part('gun', 'torso', (0, 0, GROUND - HIP))
GB = np.array([177 - CXF, 76., GROUND - 203.]); GD = np.array([.70, 0, -.71]); GD /= np.linalg.norm(GD); GE = np.cross(GD, [0, 1., 0]); GE /= np.linalg.norm(GE)
if GE[2] < 0: GE = -GE   # GE: 軸に 直角で 上の がわ（筒が のる がわ）
GY = np.array([0, 1., 0])
def gun_ring(s_, lo, hi, th):
    """台の 断面（軸の s の 所、GE の 向きに lo〜hi、前後 ±th の 6 角形）"""
    c = GB + GD * s_; m = (lo + hi) / 2
    return [tuple(c + GE * e + GY * y) for e, y in ((hi, -th * .6), (m, -th), (lo, -th * .6), (lo, th * .6), (m, th), (hi, th * .6))]
STOCK = [(0, -17, 16, 4), (6, -17, 16, 4.2), (34, -14, 12, 4.2), (56, -8, 6, 3.6), (66, -6, 6, 3.4), (150, -5, 4, 3.2), (158, -4, 3, 3)]
f0 = len(gun['f']); loft_c(gun, [gun_ring(*q) for q in STOCK], [tuple(GB + GD * q[0]) for q in STOCK], col=True)
GUN_STOCK = set(range(f0, len(gun['f'])))
def gun_tube(P, segs, n=8):
    rs, cs = [], []
    for s_, r in segs:
        c = GB + GD * s_ + GE * 8.5; rs.append([tuple(c + (GE * math.cos(a) + GY * math.sin(a)) * r) for a in (2 * math.pi * (k + .5) / n for k in range(n))]); cs.append(tuple(c))
    f0 = len(P['f']); loft_c(P, rs, cs, cap1=False); return f0
GUN_BAR = gun_tube(gun, [(58, 3.6), (100, 3.6), (150, 3.8), (168, 4), (180, 6), (188, 9.5)])
gun['solid'] = {j: GUN_BRASS for j in range(GUN_BAR, len(gun['f']))}
gun['twoside'] = list(range(len(gun['f']) - 8 * 2, len(gun['f']))); gun['twoside_solid'] = GUN_DARK   # ラッパの 口の 中
for s_ in (96, 132):   # 前の 台を しめる 真ちゅうの 帯
    f1 = len(gun['f']); loft_c(gun, [gun_ring(s_, -6.2, 5.2, 4.2), gun_ring(s_ + 5, -6.2, 5.2, 4.2)], [tuple(GB + GD * s_), tuple(GB + GD * (s_ + 5))], cap0=False, cap1=False)
    gun['solid'].update({j: GUN_BRASS for j in range(f1, len(gun['f']))})

# ---- 足: ふくらんだ ズボン（もも）・ズボンの すそ口と 巻き布の すねと ブーツ（すね）----
#   正面の絵（人の 右、X = x − 303）: ズボンは 行 492 で x 223〜303、516 で 217〜299、540 で 210〜295（いちばん 広い）、556 で 215〜295、
#     572 で 220〜291、580 で 229〜283（ふくらみの 下）。すそ口の 帯 行 580〜596・x 233〜274、巻き布 596〜622・x 238〜268、
#     ブーツの 筒 行 621〜650・x 232〜270、足は 行 668〜676 で x 212〜268（つま先は 外へ 開く）、底 676〜688。
#   横の絵（Y = x − 670）: ズボンは 行 492 で x 622〜709、540 で 625〜713、556 で 626〜719、572 で 638〜712、580 で 644〜704。
#     すそ口 657〜700、巻き布 665〜697、筒 657〜701。足の 上の 線（ひも）は 行 652 で x 645、660 で 620、668 で 614、
#     つま先 x 612（行 670〜680）、かかと x 703（行 620〜688 で ほぼ たて）。
PANTS = [   # (行, 正面の 中心 X, 左右の 半分, 横の 中心 Y, 前後の 半分)
    (462, -37, 36, -4, 42), (478, -39, 39, -4.5, 43.5), (496, -42, 40.5, -3.5, 43.5), (516, -45, 41.5, -1.5, 43.5),
    (540, -50.5, 42.5, -1, 44), (556, -48, 40, 2.5, 46.5), (570, -48.5, 36, 5, 41)]
PANTS_LO = [(556, -48, 40, 2.5, 46.5), (568, -48.5, 37.5, 5.5, 41), (578, -47.5, 29, 4.5, 32.5), (583, -49, 20, 8.5, 21)]
CUFF = [(580, -49.5, 21.5, 8.5, 22.5), (588, -49.5, 21.8, 8.5, 22.8), (596, -49.5, 21, 8.5, 22)]
WRAP = [(594, -50, 15.5, 11, 16.5), (609, -50, 15.2, 11, 16.2), (624, -50.5, 15, 10.5, 16)]
SHAFT = [(620, -52, 19.5, 9, 22.5), (623, -52, 19.8, 9, 22.8), (626, -52, 18.6, 9, 21.6), (650, -53, 17, 8.5, 21.5), (662, -53, 18, 8, 23)]
BOOT_AX = math.radians(13.5)   # つま先が 外へ 開く 角
FOOT = [   # かかとから つま先へ（軸の 上の Y、上の 行、左右の 半分）。下は 底の 上（行 679）
    (31, 652, 15), (24, 646, 19), (8, 646, 20.5), (-10, 648, 20.5), (-25, 653, 20.5), (-38, 658, 20), (-49, 664, 18.5), (-56, 670, 14.5), (-59, 674, 9)]
SOLE_ROW = (679, 688)
SOLE_C = (88, 62, 44)   # 底の こげ茶（横の絵の 底 x 630〜690・行 682〜686 あたり）
LEG_P = {}
PANTS_C = (224, 168, 146)   # ももの 上の ふたの 色（走って 足を うしろへ ふると 見える。正面の絵の ズボンの 影の 色）
def pring(row, cx, hx, cy, hy, n=10, p=2.3): return ring(cx, cy, GROUND - row, hx, hx, hy, hy, n, p)
def foot_ring(sg, Y, top, hw, hx0):
    """足の 軸に 直角な 6 角形（下は 平ら、上の 角を 落とす）。軸は かかと (hx0, 0) から 外へ BOOT_AX 回る"""
    c = np.array([hx0 + sg * math.sin(BOOT_AX) * -Y, Y * math.cos(BOOT_AX)]); s_ = np.array([math.cos(BOOT_AX), sg * math.sin(BOOT_AX)])
    zb, zt = GROUND - SOLE_ROW[0] + .5, GROUND - top; zm = zb + (zt - zb) * .62
    out = []
    for u, z in ((-1, zb), (-1, zm), (-.62, zt), (.62, zt), (1, zm), (1, zb)):
        q = c + s_ * u * hw; out.append((q[0], q[1], z))
    return out
for sg, nm in ((-1, 'R'), (1, 'L')):
    th = part('thigh' + nm, 'root', (sg * 41, 0, GROUND - HIP))
    R_ = [pring(r, sg * -cx, hx, cy, hy) for r, cx, hx, cy, hy in PANTS]; loft_c(th, R_, [(sg * -cx, cy, GROUND - r) for r, cx, _, cy, _ in PANTS], col=True, solid={'cap': PANTS_C})
    sh = part('shin' + nm, 'thigh' + nm, (sg * 48, 3, GROUND - KNEE))
    for T in (PANTS_LO, CUFF, WRAP, SHAFT):
        R_ = [pring(r, sg * -cx, hx, cy, hy) for r, cx, hx, cy, hy in T]; loft_c(sh, R_, [(sg * -cx, cy, GROUND - r) for r, cx, _, cy, _ in T], col=True)
    # 足: かかとから つま先への 軸に 直角な 輪（甲が 板に ならない ように）
    hx0 = sg * 52; FR_ = [foot_ring(sg, Y, top, hw, hx0) for Y, top, hw in FOOT]
    fc = [tuple(np.mean(r, 0)) for r in FR_]; f0 = len(sh['f']); loft_c(sh, FR_, fc, col=True)
    # 底: 足の りんかくより 1.5 px 大きい 板（1 色。12% 広げたら 正面から 足より 広い 板に 見えた）
    so = [[(q[0], q[1], GROUND - SOLE_ROW[0] + .5) for q in (r[0], r[5])] for r in FR_]
    top_ = [p_[0] for p_ in so] + [p_[1] for p_ in so][::-1]
    ext = []
    for i, (x, y, z) in enumerate(top_):
        c = np.mean(np.array(top_)[:, :2], 0); d = np.array([x, y]) - c; d /= np.linalg.norm(d) + 1e-9; ext.append((x + d[0] * 1.5, y + d[1] * 1.5))
    o = len(sh['v']); K = len(ext)
    sh['v'] += [(x, y, GROUND - SOLE_ROW[0] + 1) for x, y in ext] + [(x, y, GROUND - SOLE_ROW[1]) for x, y in ext]
    cs = tuple(np.mean(ext, 0)) + (GROUND - (SOLE_ROW[0] + SOLE_ROW[1]) / 2,)
    s0 = len(sh['f'])
    for k in range(K):
        k1 = (k + 1) % K; sh['f'] += [[o + k, o + k1, o + K + k1], [o + k, o + K + k1, o + K + k]]
    for k in range(1, K - 1): sh['f'] += [[o, o + k, o + k + 1], [o + K, o + K + k + 1, o + K + k]]
    for j in range(s0, len(sh['f'])): sh['oref'][j] = np.array(cs); sh.setdefault('solid', {})[j] = SOLE_C
    for P in (th, sh): P['noview'] = {'left'} if sg < 0 else {'right'}   # 足の 内がわは 横の絵には ない（そこには 手前の 足が 描いてある）
    LEG_P[nm] = (th, sh)

# ---- うで: ふくらんだ 袖（上うで）・巻き布と 手袋の 折り返し（前うで）・手袋の 手と 親指 ----
#   正面の絵（人の 右）: 袖は 中心 x 185・行 370、はば ±30（行 345〜397、上は 肩かけの 房に かくれる）。袖の 下の 左から 巻き布
#     （x 150〜190・行 378〜398）が 出て、折り返し（行 388〜412、x 133〜170 → 126〜170。ほぼ たて）と 手首の 帯
#     （行 410〜428）。手は 行 424〜480（行 436 で x 112〜149、指は 行 448 で 108〜130、460 で 105〜123）。
#     親指は 体がわに たれる（x 135〜146・行 440〜462）。
#   横の絵: 袖は x 657〜718（Y −13〜48、行 365）、巻き布 x 668〜700、折り返し x 657〜700（行 400〜415）、帯 x 655〜690、
#     手は 指の 付け根で x 640〜690（Y −30〜20）、指先 x 655〜688。手の ひらは 体の ななめ前を 向く。
ARM = dict(zip('SEWT', ((*q, y) for q, y in zip((S, E, W, T), ARM_Y))))   # 肩・ひじ・手首・指先（正面の x, 行, 横の Y。sheetmodel.json の joints）
UPPER = [(236, 314, 15, 15, 16), (222, 326, 17, 18, 16),                          # 上うで（肩かけの 下）
         (210, 338, 22, 23, 16.5), (199, 348, 28, 28, 17), (188, 362, 31, 31, 18), (181, 377, 29, 30, 18), (177, 390, 21, 23, 17), (175, 397, 11, 13, 16)]   # ふくらんだ 袖
FORE = [(161, 381, 11, 12, 14), (156, 388, 13, 14, 12),                           # 巻き布（袖から 出る）
        (153, 391, 14, 15, 11), (152, 392, 19, 20, 10), (149, 403, 19.5, 21, 8.5),   # 折り返しの 口（段）・折り返し
        (147, 411, 20, 19, 6), (146, 419, 18.5, 18, 3.5), (145, 425, 14, 14, 3)]     # 手首の 帯
# 手: 手袋の 甲（指の つけ根まで）・指 4 本・親指。3 面図の 横の絵の 手は x 636〜687（Y −34〜17）で、親指と 人さし指が 甲より 前へ 出て、
#   指先の 行は 1 本ずつ ちがう（人さし指 481、中指 487、薬指 485、小指 479）。はじめは 指まで 1 つの 塊に して、前の はしが 9 px 足りず
#   行 475 で 平らに 切れて いた（足りない 指は、胴と ズボンに 写った 絵が おぎなって 見えて いた）。
#   正面の絵: 甲の 外の 線は (128, 420) → (118, 430) → (111, 438) → (106, 456)、内の 線（親指の また）は (133, 445) → (127, 450) → (122, 456)。
#     指は x 105〜120（小指の がわは 内へ 125 まで）、指先の 行は 481。横の絵の 中指とは 6 px ちがうので、長さは あいだを とる（FTIP）。
HAND = [(145, 422, 13, 15.5, 2.5), (133.5, 433, 16.5, 21.5, -2), (122, 444, 12.2, 22.5, -4), (116, 453, 9.6, 22, -5), (114, 460, 8.4, 21, -5.5)]
THUMB = [(143, 429, 6, 6, -12), (142, 443, 7.6, 5, -25), (141, 454, 6.8, 4.8, -28.5), (140.5, 462, 4.6, 3.8, -30.5)]   # 横の絵の 親指は x 636〜647・行 437〜460、正面の絵は x 134〜150・行 463 まで
FINGER = [   # (つけ根の 正面 x, 横 x) → (先の 正面 x, 横 x)、前後の 半分、先の 行（横の絵の まま）
    ((114.5, 650), (113.5, 646.8), 5.9, 481), ((111.5, 660.3), (110.5, 657), 5.3, 487), ((112.5, 669.8), (111.5, 667), 5.0, 485), ((116, 679.3), (118, 677), 4.8, 479.5)]
FING0, FTIP = 458, lambda r: r - 2.5   # 指の 色が 始まる 行（手袋の はし）、形の 指先の 行
def finger(P, sg, base, tip, hy, row):
    """指 1 本: 四角い 筒（つけ根は 甲の 中に かくれるので ふたを しない。先は 少し すぼめて 平らに 閉じる）"""
    r1 = FTIP(row); q = []
    for r, k in ((FING0 - 5, .94), (r1 - 6, .96), (r1, .62)):
        t = (r - FING0) / (r1 - FING0); x = base[0] + (tip[0] - base[0]) * t; y = base[1] + (tip[1] - base[1]) * t - CXS
        q.append([(-sg * (x - CXF) + a * 4.9 * k, y + b * hy * k, GROUND - r) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    f0 = len(P['f']); loft_c(P, q, [tuple(np.mean(r_, 0)) for r_ in q], cap0=False); P.setdefault('fing', {}).update({j: (row, r1) for j in range(f0, len(P['f']))})
ARM_P = {}
for nm, sg in (('R', -1), ('L', 1)):
    X = lambda x: -sg * (x - CXF)
    ua = part('upper' + nm, 'torso', (X(ARM['S'][0]), ARM['S'][2], GROUND - ARM['S'][1])); limb_mesh(ua, sg, UPPER, 8, 2.2)
    fa = part('fore' + nm, 'upper' + nm, (X(ARM['E'][0]), ARM['E'][2], GROUND - ARM['E'][1])); limb_mesh(fa, sg, FORE, 8, 2.2)
    hd = part('hand' + nm, 'fore' + nm, (X(ARM['W'][0]), ARM['W'][2], GROUND - ARM['W'][1])); limb_mesh(hd, sg, HAND, 8, 2.6)
    for q in FINGER: finger(hd, sg, *q)
    t0 = len(hd['f']); limb_mesh(hd, sg, THUMB, 6, 2.2); hd['thumb'] = set(range(t0, len(hd['f'])))
    for P in (ua, fa, hd): P['noview'] = {'left'} if sg < 0 else {'right'}   # 体の むこうの うでは 横の絵には 描いてない
    ARM_P[nm] = (ua, fa, hd)


# ---- 色の 決まり ----
VD = {'front': (0, -1, 0), 'back': (0, 1, 0), 'left': (1, 0, 0), 'right': (-1, 0, 0)}
def use_view(F, vn, kx=1.0, cx=0.0):
    """面 F に 向き vn の 絵を そのまま 写す（kx: 横へ 回る 面で 絵の はばを しぼる 倍率、cx: しぼる 中心の X）"""
    F.vn = vn; F.ys = [GROUND - v[2] for v in F.V]
    F.xs = [CXF + cx + kx * (v[0] - cx) for v in F.V] if vn == 'front' else [CXB - cx - kx * (v[0] - cx) for v in F.V] if vn == 'back' else [CXS + v[1] for v in F.V]
    F.cos = max(.3, float(np.dot(F.n, VD[vn])))
GI = {}
def seen(F, R, vn):
    """面 F が 向き vn の 絵で 手前に 写って いる 割合（向きごとの Z バッファ）"""
    if not GI: GI.update({k: i for i, k in enumerate(R.ALL)})
    gi = GI[(F.nm, F.fi)]; fx = R.VIEWS[vn][1]
    c = F.V.mean(0); P3 = [c + (v - c) * .5 for v in F.V] + [c]   # 面の 内がわの 点（頂点の 画素は となりの 面の 物に なりやすい）
    if vn == 'right':   # 右横は 横の絵を うらがえして 使う: 左右を 入れかえた 面が 左横の Z で 手前か
        pts = P3
        return sum(1 for v in pts if 0 <= int(GROUND - v[2]) < IH and -v[0] >= R.ZD['left'][int(GROUND - v[2]), int(CXS + v[1])] - 3) / len(pts)
    pts = [(fx(v[0], v[1]), GROUND - v[2]) for v in P3]
    return sum(1 for x, y in pts if 0 <= int(y) < IH and 0 <= int(x) < IW and R.ZB[vn][int(y), int(x)] == gi) / len(pts)
def quad_n(F):
    """四角（loft の 2 つの 三角形）の 法線と 中心。四角の 中で 絵の 向きを そろえる"""
    P = F.P; g = P.get('grp', {}).get(F.fi); fs = [F.fi]
    if g is not None:
        for j in (F.fi - 1, F.fi + 1):
            if P['grp'].get(j) == g: fs.append(j)
    V = np.array(P['v'], float); n = np.zeros(3); m = np.zeros(3)
    for j in fs:
        a, b, c = V[P['f'][j]]; nn = np.cross(b - a, c - a); n += nn; m += (a + b + c) / 3
    n /= np.linalg.norm(n) + 1e-9
    if np.dot(n, F.n) < 0: n = -n
    return n, m / len(fs)


# ---- 胴の 横 専用の 絵: 横の絵から うでを 消して、かくれて いた 服の つづきを 描いた 物 ----
#   3 面図の 横の絵では、胴の 横の まん中を うで（袖・巻き布・手袋）と 指が かくして いる。胴・ベルト・ポーチ・ももの 横の 面が
#   それを そのまま 写し、走って うでを 前後へ ふると、腰の 横に 手が もう 1 本 ぶら下がって 見えた（右は 横の絵の うらがえしなので 左右とも）。
#   右の 前がわ・うしろがわに 見えて いる 服の 線（ベルト 行 403〜413、すその ふち、ズボンの 影）を つなぎ、色も 両がわから 読んで、
#   絵と 同じ 平らな 面で 描く（まわりの 色を にじませる だけ だと 服の 線が つながらない ので、描いた）。うでの 外の 画素は もとの 絵の まま。
BODY_X0, BODY_Y0, BODY_X1, BODY_Y1 = 604, 286, 744, 520
ARM_ON_BODY = [(659, 322.8), (668, 321), (676, 320.3), (684, 319.3), (692, 319.6), (700, 321), (706, 323), (712, 326.5), (720, 331),   # 上は 肩かけの すその こげ茶の 線の すぐ下
               (720, 385), (715, 390), (706, 395), (702, 398), (702, 412), (696, 421), (692, 428), (691, 434),   # 袖の うしろ・折り返し・手袋の うしろ
               (690, 446), (687, 462), (686, 474), (681, 482), (674, 483), (671, 493), (655, 493), (651, 485), (641, 485), (638, 478), (639, 464), (634, 462), (633, 456),    # 小指 → 人さし指（下は 指の 影まで）・親指
               (637, 444), (640, 434), (647, 426), (651, 419), (654, 411), (655, 396), (662, 393), (656, 380), (654, 372), (657, 360), (659, 351)]                         # 手袋の 前・折り返し・袖の 前（弾の となり）
def body_side(tex):
    from PIL import Image as _Im, ImageDraw as _Dr
    K = 4; w, h = BODY_X1 - BODY_X0, BODY_Y1 - BODY_Y0; base = tex[BODY_Y0:BODY_Y1, BODY_X0:BODY_X1].copy()
    im = _Im.new('RGB', (w * K, h * K)); d = _Dr.Draw(im); at = lambda p: ((p[0] - BODY_X0) * K, (p[1] - BODY_Y0) * K)
    mix = lambda a, b, t: tuple(a[i] + (b[i] - a[i]) * min(1., max(0., t)) for i in range(3)); rgb = lambda c, k=1.: tuple(int(min(255, v * k)) for v in c)
    def poly(pts, c): d.polygon([at(p) for p in pts], fill=rgb(c))
    def line(pts, c, wd): d.line([at(p) for p in pts], fill=rgb(c), width=max(1, round(wd * K)), joint='curve')
    def facets(rows_, ca, cb, xa, xb, shade):
        """点の 行 rows_（どの 行も 同じ 数）を 三角の 平らな 面で うめる。色は 前（xa）の ca から うしろ（xb）の cb へ、面ごとに shade 倍"""
        i = 0; edges = []
        for r0, r1 in zip(rows_, rows_[1:]):
            for k in range(len(r0) - 1):
                for t in ([r0[k], r0[k + 1], r1[k + 1]], [r0[k], r1[k + 1], r1[k]]) if (k + len(edges)) % 2 else ([r0[k], r0[k + 1], r1[k]], [r0[k + 1], r1[k + 1], r1[k]]):
                    c = mix(ca, cb, (sum(q[0] for q in t) / 3 - xa) / (xb - xa)); c = rgb(c, shade[i % len(shade)]); i += 1
                    poly(t, c); edges.append((t, c))
        for t, c in edges: line(t + t[:1], rgb(c, .9), .5)   # 面の さかいの うすい 線
    INK = (52, 32, 24)
    # ベスト（行 316〜弾帯の 上）: 前の 色は (640〜652, 356〜370)、うしろは すその うしろと 同じ 暗さ
    facets([[(650, 312), (674, 312), (697, 312), (724, 312)], [(650, 338), (669, 343), (694, 336), (724, 342)], [(650, 362), (676, 367), (700, 361), (724, 366)], [(650, 392), (672, 392), (694, 392), (724, 392)]],
           (143, 117, 102), (88, 73, 69), 655, 706, (1.04, .97, 1.0, .93, 1.05, .98, .95, 1.03))
    # 弾帯の 革: 弾の おわり（x 655・行 376〜405）から 腰の うしろ（x 702 から 見える こげ茶・行 385〜403）へ
    top, bot = [(648, 374), (656, 376.5), (672, 381), (690, 384), (724, 386)], [(648, 403), (656, 405), (680, 404.5), (702, 402.5), (724, 401)]
    LE = ((122, 85, 65), (90, 56, 46)); xs = [648, 664, 682, 700, 724]
    for a, b, k in zip(xs, xs[1:], (1., .94, 1.03, .98)):
        yt = lambda x: interp([(q[0], q[1]) for q in top], x); yb = lambda x: interp([(q[0], q[1]) for q in bot], x)
        poly([(a, yt(a)), (b, yt(b)), (b, yb(b)), (a, yb(a))], rgb(mix(*LE, ((a + b) / 2 - 655) / 47), k))
    # ベルト（行 404〜413）
    xs = [648, 668, 686, 702]
    for a, b, k in zip(xs, xs[1:], (.98, 1.04, 1.)):
        poly([(a, interp(bot, a)), (b, interp(bot, b)), (b, 414), (a, 414)], rgb(mix((132, 92, 70), (96, 64, 51), ((a + b) / 2 - 652) / 48), k))
    # 上着の すそ（ベルトの 下〜ふちの 布）。ベルトの すぐ下は 影
    hem = lambda x: 460. + (x - 640) * (452 - 460) / 50; low = lambda x: 467. + (x - 640) * (461.3 - 467) / 50   # ふちの 布の 上と 下の 線
    facets([[(x, 413) for x in (630, 652, 673, 704)], [(630, 437), (656, 433), (678, 439), (704, 434)], [(x, hem(x) + 1) for x in (630, 649, 672, 704)]],
           (158, 132, 115), (100, 84, 78), 640, 696, (1.03, .97, 1.0, .94, 1.04, .98))
    for a, b in zip((630, 652, 673), (652, 673, 704)):
        poly([(a, 413), (b, 413), (b, 418), (a, 418)], mix((112, 90, 79), (81, 67, 63), ((a + b) / 2 - 645) / 55))
    # ズボン: ふちの 下の 影 → 明るい 前の 面 と、x 674 の 折れ目から うしろの 面
    poly([(630, 460), (674, 460), (674, 500), (630, 500)], (245, 214, 184)); poly([(674, 455), (704, 455), (704, 500), (674, 500)], (220, 172, 140)); line([(674, 466), (674, 500)], (196, 150, 122), 1)
    for a, b in ((630, 652), (652, 674), (674, 704)): poly([(a, low(a)), (b, low(b)), (b, 475.5 - (b - 640) * .1), (a, 475.5 - (a - 640) * .1)], mix((198, 142, 121), (186, 129, 108), ((a + b) / 2 - 636) / 56))
    # ふちの 布と、絵と 同じ こげ茶の 線
    for a, b in ((630, 648), (648, 668), (668, 704)): poly([(a, hem(a)), (b, hem(b)), (b, low(b)), (a, low(a))], mix((236, 204, 167), (198, 168, 134), ((a + b) / 2 - 636) / 58))
    for pts in (top, bot, [(648, 413.5), (704, 413.5)], [(630, hem(630)), (704, hem(704))], [(630, low(630)), (704, low(704))]): line(pts, INK, 1.5)
    m = _Im.new('L', im.size, 0); _Dr.Draw(m).polygon([at(p) for p in ARM_ON_BODY], fill=255)
    a_ = np.asarray(m.resize((w, h), _Im.BOX), np.float32)[..., None] / 255; new = np.asarray(im.resize((w, h), _Im.BOX), np.float32)
    return Patch(base * (1 - a_) + new * a_, BODY_X0, BODY_Y0)
BODY_SIDE = {'torso', 'belt', 'pouches', 'thighR', 'thighL', 'capelet'}   # 横の絵の うでの 所を 写す 部品（肩かけは 左の すそが 絵の すそより 少し 下まで あり、袖と 房の 頭が 写って いた）


EYE_BOXES = [(261, 176, 290, 205), (315, 175, 346, 209)]   # 正面の絵の 目: 片めがねの レンズ（半径 13）と 左の 目（りんかく x 320〜343・y 176〜205 の まわり）
SKIN = None
EYE_AT = lambda x, y: any(a <= x <= c and b <= y <= d for a, b, c, d in EYE_BOXES)
MONO_PAINT = (255, 170, 296, 211)   # 正面の絵の 片めがねの 輪の 所（中心 (275, 190.5)、外の 半径 17.5）
PALM_FRONT = [(415, 659.5), (420, 658.5), (425, 655.5), (430, 652), (437, 646.5), (443, 645.5), (457, 645.5)]   # 横の絵の 手の 甲の 前の りんかくの すぐ内（行, x）。行 443 から 下は 親指の うしろ
PALM_C, PALM_SKIN = (112, 77, 55), (207, 146, 120)   # 手袋の 茶（横の絵の 甲 (142, 102, 76) と、正面の絵の 手のひらの 影 (98, 65, 51) の あいだ）、指の 影の はだ（うしろの絵の 指 x 1200・行 462〜470）
def palm_n(P, fi):
    """手袋の 甲（手の 部品の はじめの 輪の 筒）の、面 fi が いる 縦の 列の 向き"""
    m = 2 * 8; V = np.array(P['v'], float); n = np.zeros(3); fs = range(fi % m // 2 * 2, m * (len(HAND) - 1), m) if fi < m * (len(HAND) - 1) else [fi]
    for f in fs:
        for j in ((f, f + 1) if len(fs) > 1 else (f,)): a, b, c = V[P['f'][j]]; n += np.cross(b - a, c - a)
    return n / (np.linalg.norm(n) + 1e-9)
class NezumiRules(Rules):
    def prep(self, R):
        # 片めがねの 輪の 絵を 専用の 絵に 写して 形の 輪に 貼り、顔の 絵からは 輪を 消す（輪の 内の 目と レンズの 十字は 残す）。
        #   形の 輪は 目の 面に そって 35° 回って いるので、顔に 輪の 絵を 残すと 正面から 輪が 二重に 見えた
        x0, y0, x1, y1 = MONO_PAINT; t = R.tex
        global SKIN; SKIN = tuple(float(c) for c in np.median(t[183:200, 650:664, :3].reshape(-1, 3), 0))   # 横の絵の 目の うしろの ほお
        self.mono = Patch(t[y0:y1, x0:x1].copy(), x0, y0); R.patches.append(self.mono)
        yy, xx = np.mgrid[0:IH, 0:IW]; rr = np.hypot(xx - MONO_PX, yy - MONO_PY)
        ring_m = (rr > 12.2) & (rr < 19.5)
        diffuse(t, ~ring_m, 12)
        # ほおに 描かれた ひげの 線も 消す（形の ひげと 二重に なった）。口・鼻・顔の りんかくに かからない 箱の 中の 暗い 線だけ
        lum = t[..., :3].astype(float) @ [.3, .59, .11]; wm = np.zeros((IH, IW), bool)
        for x0, y0, x1, y1 in [(256, 205, 281, 236), (328, 205, 351, 236), (583, 217, 631, 236)]:
            wm[y0:y1, x0:x1] = lum[y0:y1, x0:x1] < 165
        wm[1:] |= wm[:-1]; wm[:-1] |= wm[1:]   # 線の ふちの 中間色も
        diffuse(t, ~wm, 10)
        # 片めがねの つる と 鼻あての 絵も 消す（形の 針金に した）。金・茶の 所だけ（はだの クリーム色は r−b が 25 ほど）
        bm = np.zeros((IH, IW), bool); rb = t[..., 0].astype(float) - t[..., 2]
        for x0, y0, x1, y1 in [(244, 184, 259, 197), (289, 180, 317, 196)]:
            bm[y0:y1, x0:x1] = (rb[y0:y1, x0:x1] > 38) | (lum[y0:y1, x0:x1] < 170)
        bm[1:] |= bm[:-1]; bm[:-1] |= bm[1:]; bm[:, 1:] |= bm[:, :-1]
        diffuse(t, ~bm, 12)
        # 耳の 内がわ（ふちの 帯・くぼみ）は、正面の絵の 耳 1 枚から 写す。面ごとに 正面と 横の絵を えらぶと、2 つの 絵で 耳の
        #   ゆがみ方が ちがう ので つぎはぎに なり、横の絵の 耳の ふちや 正面の絵の 頭（耳の 根もと）が 白い すじで 入った。
        #   正面の絵で 頭に かくれる 根もと（頭の 面を 正面へ うつした 形を 3 px 太らせた 所）は、まわりの 耳の 色で うめる
        from PIL import Image as _Im, ImageDraw as _Dr
        H = PARTS['head']; V = np.array(H['v'], float)
        hm = _Im.new('L', (IW, IH), 0); dr = _Dr.Draw(hm)
        for fi in HEAD_SKIN:
            dr.polygon([(CXF + V[i][0], GROUND - V[i][2]) for i in H['f'][fi]], fill=255)
        hm = np.array(hm) > 0
        for _ in range(3): hm[1:] |= hm[:-1]; hm[:-1] |= hm[1:]; hm[:, 1:] |= hm[:, :-1]; hm[:, :-1] |= hm[:, 1:]
        self.ears = {}; D8 = ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1))
        for sg in (1, -1):
            vi = sorted({i for fi in EAR_F[sg][0] for i in H['f'][fi]}); xs = CXF + V[vi, 0]; ys = GROUND - V[vi, 2]
            x0, y0, x1, y1 = int(xs.min()) - 3, int(ys.min()) - 3, int(xs.max()) + 4, int(ys.max()) + 4
            em = _Im.new('L', (IW, IH), 0); dr = _Dr.Draw(em)   # この 耳の 内がわを 正面へ うつした 形（外の 白い 背景から うめない）
            for fi in EAR_F[sg][0]:
                dr.polygon([(CXF + V[i][0], GROUND - V[i][2]) for i in H['f'][fi]], fill=255)
            em = np.array(em) > 0
            img = t[y0:y1, x0:x1].copy(); diffuse(img, em[y0:y1, x0:x1] & ~hm[y0:y1, x0:x1], 60, D8)
            self.ears[sg] = Patch(img, x0, y0); R.patches.append(self.ears[sg])
        self.side = body_side(R.tex); R.patches.append(self.side)   # 胴の 横 専用の 絵（うでを 服で うめた）
    def special(self, F, R):
        if F.nm in BODY_SIDE and F.vn in ('left', 'right') and F.cos >= .3 and all(BODY_X0 < x < BODY_X1 - 1 and BODY_Y0 < y < BODY_Y1 - 1 for x, y in zip(F.xs, F.ys)):
            self.side.faces.add((F.nm, F.fi)); return True
        if F.nm == 'head':
            for sg in (1, -1):
                if F.fi in EAR_F[sg][0]:
                    use_view(F, 'front'); F.cos = 1; self.ears[sg].faces.add((F.nm, F.fi))
                    # 頭の がわの 内の 点は、絵の 上で 耳の 中心へ 2 px 寄せる。折れた 内の かべ（横から 広く 見える）が、正面の絵の
                    #   クリーム色と 桃色の さかいの 暗い 線を 写して、横から 茶色の すじに なった
                    cx, cy = CXF + EAR_CEN[sg][0], GROUND - EAR_CEN[sg][2]
                    for j, vi in enumerate(PARTS['head']['f'][F.fi]):
                        w = EAR_INW.get(vi, 0.)
                        if w > 0:
                            dx, dy = cx - F.xs[j], cy - F.ys[j]; d = math.hypot(dx, dy) + 1e-9
                            F.xs[j] += dx / d * 2.2 * w; F.ys[j] += dy / d * 2.2 * w
                    return True
        if F.nm == 'monocle' and F.fi in MONO_FRONT:
            xs, ys = [], []
            for v in F.V:
                dv = v - MONO_C; xs.append(MONO_PX + float(np.dot(dv, _a1))); ys.append(MONO_PY - float(np.dot(dv, _a2)))
            F.xs, F.ys, F.vn = xs, ys, 'front'; self.mono.faces.add((F.nm, F.fi)); return True
        return False
    def pre(self, F, R):
        if F.nm in ('handR', 'handL'):
            # 手: 外（甲）を 向く 面は 横の絵、前後を 向く 面は 正面・うしろの絵、内の 面は 1 色。点数で えらぶと、甲の ななめの 面が
            #   正面の絵の 細い 甲あてを 写し、横から 甲あてが 2 まいに 見えた。甲は 縦の 列ごとに そろえる（段で 分けると 手首に 甲あての 切れはしが 出た）
            P, sg = F.P, -1 if F.nm == 'handR' else 1; fing, thumb = P['fing'].get(F.fi), F.fi in P['thumb']
            n = quad_n(F)[0] if fing or thumb else palm_n(P, F.fi)
            if sg * n[0] > .4:
                use_view(F, 'left' if sg > 0 else 'right')
                if fing: F.ys = [y if y < FING0 else FING0 + (y - FING0) * (fing[0] - FING0) / (fing[1] - FING0) for y in F.ys]   # 先が 形の 先に そろう ように 行を のばす
                elif thumb:   # 横の絵の 親指の まん中の 線（行 443 で x 644、459 で 639.5）へ 0.7 に しぼる（はしの 面が となりの すその 布の 色を 写した）
                    F.ys = [min(y, 443 + (y - 443) * .8) for y in F.ys]
                    F.xs = [644 - (y - 443) * .28 + (v[1] - interp([(q[1], q[4]) for q in THUMB], GROUND - v[2])) * .7 for y, v in zip(F.ys, F.V)]
                else: F.xs = [min(max(x, interp(PALM_FRONT, y)), 684.5) for x, y in zip(F.xs, F.ys)]   # 絵の 手の りんかくの 内へ（手首の 前で うしろの 上着の 灰色を 写した）
            elif abs(n[1]) > .5:
                use_view(F, 'front' if n[1] < 0 else 'back')
                if fing: F.ys = [min(y, 474) for y in F.ys]   # 正面・うしろの絵の 指先は 行 477〜481（形より 短い）
                elif thumb: c = CXF + sg * (CXF - 141) if n[1] < 0 else CXB - sg * (CXF - 141); F.ys = [min(y, 459) for y in F.ys]; F.xs = [c + (x - c) * .75 for x in F.xs]
            else: F.sol = PALM_SKIN if (fing or thumb) and GROUND - F.V[:, 2].mean() > 447 else PALM_C   # 手のひらと 指の 内がわ（絵に ない 向き。面ごとに ちがう 色を 拾って まだらだった）
            return
        if F.nm in ('torso', 'pouches') and F.sol is None and F.vn == 'front' and abs(F.n[0]) > abs(F.n[1]):
            # 胴と ポーチの 横を 向く 面は、いつも 横の絵（点数は うでに かくれる 割合で 変わり、手の 形を 直したら 正面の絵へ 入れかわった）
            use_view(F, 'left' if F.n[0] > 0 else 'right'); return
        if F.nm == 'cape' and F.sol is None and F.vn in ('left', 'right'):
            # ポンチョの 前の はし: 右がわだけ 横の絵を えらび、袖の 白い 帯が 写って いた。左と 同じ うしろの絵（ふちの もよう）に する
            use_view(F, 'back'); return
        if F.nm == 'pouches' and F.vn == 'back':
            # 左の ポーチの うしろの 面: 横の絵では うでに かくれるので うしろの絵を えらび、ポンチョの もようの 橙の 帯に なって いた。右と 同じ 横の絵に する
            use_view(F, 'left' if F.n[0] > 0 else 'right'); return
        if F.nm.startswith('thigh') and F.n[1] > .2 and min(GROUND - v[2] for v in F.V) < 512:
            # ももの 上の うしろ向きの 面: うしろの絵では そこが ポンチョと 房に かくれて いる（走ると 白い 三角が 出た）。
            #   房の 下に 見える ズボン（行 512 から）へ 行を おしさげて 写す
            use_view(F, 'back'); F.ys = [max(y, 512 + (y - 462) * .35) for y in F.ys]; return
        if F.nm == 'gun' and F.fi in GUN_STOCK:
            # 台じりは 正面の絵で 肩の 上に 見える 所（軸の 70 まで、前を 向く 面）だけ 絵を 写す。肩より 下は 正面の絵では
            #   肩かけに かくれ、うしろの絵には 銃が ないので、木の 1 色（下がわは 影の 色）
            sc = float(np.dot(F.V.mean(0) - GB, GD))
            if sc < 70 and F.n[1] < -.3: use_view(F, 'front'); return
            F.sol = GUN_DARK if float(np.dot(F.n, GE)) < -.4 else GUN_WOOD; return
        if F.nm == 'head':
            for sg in (1, -1):
                if F.fi in EAR_F[sg][1] or F.fi in EAR_F[sg][2]:
                    # 耳の うらと あつみは、うしろの絵の 耳を 中心へ 0.84 に しぼって 写す（そのままだと ふちの 面が 絵の
                    #   りんかくの 線に のり、うしろから 耳の 上に 暗い すじが 出た）
                    C = EAR_CEN[sg]; P = [C + (v - C) * .84 for v in F.V]
                    F.vn = 'back'; F.xs = [CXB - q[0] for q in P]; F.ys = [GROUND - q[2] for q in P]
                    F.cos = max(.3, float(np.dot(F.n, VD['back']))); return
        if F.nm == 'head' and (F.fi in HEAD_SKIN or F.fi in NOSE_F or F.fi in TUFT_F):
            # 頭の 毛皮・鼻・頭の 毛は、面の 向きの 方位で 絵を 分ける（前 ±55°・うしろ ±50°・横）。点数で えらぶと、目の まわりの
            #   ななめの 面が 横の絵の 目を 写し、正面から 両目とも 横の絵の 目に なって、片めがねの 目が 消えた
            n, m = quad_n(F); az = math.degrees(math.atan2(n[0], -n[1]))
            if F.fi in HEAD_SKIN and n[1] < .1 and any(EYE_AT(CXF + v[0], GROUND - v[2]) for v in list(F.V) + [F.V.mean(0)]):
                # 目に かかる 面は 正面の絵（横の絵の 目と 半分ずつ ならび、横から 目が 2 つ に 見えた。表情も 正面の絵の 目を 動かす）。
                #   横へ 60° より 回る 面を 横の絵に すると 目が 二重に、はだの 1 色に すると 真横から 目が 欠けた
                use_view(F, 'front'); return
            if abs(n[2]) > .8: az = math.degrees(math.atan2(m[0], -(m[1] - 10)))   # 上・下を 向く 面は 頭の 中心からの 方位
            vn = 'front' if abs(az) <= 55 else 'back' if abs(az) >= 130 else 'left' if az > 0 else 'right'
            if seen(F, R, vn) < .5:
                # その 向きでは 手前の 物（耳）に かくれる: 向きの 近い 順に、かくれない 絵を さがす（ふつうの 選び方では
                #   耳の 根もとの 頭の 面が 横の絵の 耳の 桃色を 写した）
                alt = [v for v in sorted(VD, key=lambda v: -float(np.dot(n, VD[v]))) if v != vn and float(np.dot(n, VD[v])) > -.2 and seen(F, R, v) >= .5]
                if alt: vn = alt[0]
            use_view(F, vn); return


finish(NezumiRules())
