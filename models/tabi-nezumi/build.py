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
#   内がわは くぼみ（ふちの 輪 → 7 割の 輪を 3.5 px 奥へ → まん中 5 px 奥）、うらは ふくらむ（うしろの絵で 白い うらが 多面の 玉に 見える）。
#   内の 下の すみは 頭の 中に うまる。
EAR_TH = math.radians(42); EAR_C = (53, 23.5, 152.5); EAR_RU, EAR_RV = 31.5, 29.5
EAR_F = {}; EAR_CEN = {}
def ear(sg):
    u = np.array([sg * math.cos(EAR_TH), math.sin(EAR_TH), 0.]); n = np.array([sg * math.sin(EAR_TH), -math.cos(EAR_TH), 0.]); up = np.array([0, 0, 1.])
    C = np.array([sg * EAR_C[0], EAR_C[1], NZ(EAR_C[2])])
    K = 10; rim, inn, bk = [], [], []
    for k in range(K):
        a = 2 * math.pi * (k + .5) / K; cu, sv = math.cos(a), math.sin(a)
        rv = EAR_RV * (1.04 if sv > 0 else .96)   # 上が 少し 大きい
        p = C + u * EAR_RU * cu + up * rv * sv
        rim.append(p); inn.append(C + (p - C) * .66 - n * 3.5); bk.append(p - n * 5.5)
    o = len(head['v']); head['v'] += [tuple(q) for q in rim + inn + bk] + [tuple(C - n * 5), tuple(C - n * 12)]
    ci, cb = o + 3 * K, o + 3 * K + 1; f0 = len(head['f']); fr, fb, fs = [], [], []
    for k in range(K):
        k1 = (k + 1) % K
        fr += [[o + k, o + k1, o + K + k1], [o + k, o + K + k1, o + K + k]]                   # ふち（内がわ）
        fr += [[o + K + k, o + K + k1, ci]]                                                   # くぼみ
        fs += [[o + k, o + k1, o + 2 * K + k1], [o + k, o + 2 * K + k1, o + 2 * K + k]]       # あつみ
        fb += [[o + 2 * K + k, o + 2 * K + k1, cb]]                                           # うら
    for fl, ref in ((fr, C - n * 40), (fb, C + n * 40), (fs, None)):
        for f in fl:
            head['f'].append(f); fi = len(head['f']) - 1
            head['oref'][fi] = ref if ref is not None else C - n * 2.7
    EAR_CEN[sg] = C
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

# ---- 胴: 首から 腰まで。正面の はばは 肩の 外まで（うでが 体に つく 行で 広がりすぎない ように）----
torso = part('torso', 'root', (0, 0, GROUND - HIP))
SHW = CXF - S[0] + 6
tz = rows(NECK, HIP, 9)
loft(torso, body_rings(tz, lambda y: front_span(y, int(CXF - SHW), int(CXF + SHW)), lambda y: side_span(y, SL, SR), 10, 2.2))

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
    R_ = [pring(r, sg * -cx, hx, cy, hy) for r, cx, hx, cy, hy in PANTS]; loft_c(th, R_, [(sg * -cx, cy, GROUND - r) for r, cx, _, cy, _ in PANTS], col=True)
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
ARM = dict(S=(236, 314, 16), E=(160, 384, 14), W=(145, 421, 4), T=(113, 478, -3))   # 肩・ひじ・手首・指先（正面の x, 行, 横の Y）
UPPER = [(236, 314, 15, 15, 16), (222, 326, 17, 18, 16),                          # 上うで（肩かけの 下）
         (210, 338, 22, 23, 16.5), (199, 348, 28, 28, 17), (188, 362, 31, 31, 18), (181, 377, 29, 30, 18), (177, 390, 21, 23, 17), (175, 397, 11, 13, 16)]   # ふくらんだ 袖
FORE = [(161, 381, 11, 12, 14), (156, 388, 13, 14, 12),                           # 巻き布（袖から 出る）
        (153, 391, 14, 15, 11), (152, 392, 19, 20, 10), (149, 403, 19.5, 21, 8.5),   # 折り返しの 口（段）・折り返し
        (147, 411, 20, 19, 6), (146, 419, 18.5, 18, 3.5), (145, 425, 14, 14, 3)]     # 手首の 帯
HAND = [(145, 422, 13, 14, 4), (135, 434, 17.5, 21, -1), (124, 447, 13.5, 23, -3), (116, 461, 10.5, 21, -3), (111, 475, 7.5, 16, -1)]
THUMB = [(137, 435, 5, 5.5, -9), (140, 448, 5, 5, -15), (140, 461, 3.8, 4, -20)]
ARM_P = {}
for nm, sg in (('R', -1), ('L', 1)):
    X = lambda x: -sg * (x - CXF)
    ua = part('upper' + nm, 'torso', (X(ARM['S'][0]), ARM['S'][2], GROUND - ARM['S'][1])); limb_mesh(ua, sg, UPPER, 8, 2.2)
    fa = part('fore' + nm, 'upper' + nm, (X(ARM['E'][0]), ARM['E'][2], GROUND - ARM['E'][1])); limb_mesh(fa, sg, FORE, 8, 2.2)
    hd = part('hand' + nm, 'fore' + nm, (X(ARM['W'][0]), ARM['W'][2], GROUND - ARM['W'][1])); limb_mesh(hd, sg, HAND, 8, 2.6)
    t0 = len(hd['f']); limb_mesh(hd, sg, THUMB, 6, 2.2)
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


EYE_BOXES = [(261, 176, 290, 205), (315, 175, 346, 209)]   # 正面の絵の 目: 片めがねの レンズ（半径 13）と 左の 目（りんかく x 320〜343・y 176〜205 の まわり）
SKIN = None
EYE_AT = lambda x, y: any(a <= x <= c and b <= y <= d for a, b, c, d in EYE_BOXES)
MONO_PAINT = (255, 170, 296, 211)   # 正面の絵の 片めがねの 輪の 所（中心 (275, 190.5)、外の 半径 17.5）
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
    def special(self, F, R):
        if F.nm == 'monocle' and F.fi in MONO_FRONT:
            xs, ys = [], []
            for v in F.V:
                dv = v - MONO_C; xs.append(MONO_PX + float(np.dot(dv, _a1))); ys.append(MONO_PY - float(np.dot(dv, _a2)))
            F.xs, F.ys, F.vn = xs, ys, 'front'; self.mono.faces.add((F.nm, F.fi)); return True
        return False
    def pre(self, F, R):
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
