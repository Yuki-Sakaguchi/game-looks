# 仮面の旅人（さびた 仮面・ターバン・青緑の 布・大きな 荷物・ランプ）の 作りスクリプト。昔の 3D ゲーム機ふうに 少ない 面で 組む。
#   python3 models/kamen-tabibito/build.py [--check]   → tabibito.json と tabibito.png（three.js で 読む 形と テクスチャ）
# 3 面図（ref/tabibito-sheet.png）は 面の 切りかわりが はっきり 描いて あるので、点は その 切りかわりの 角に 置く。
# 数は すべて 3 面図の 画素（zoom で ます目を 引いて 読んだ）。X = 正面の x − 290 ＝ 1053 − うしろの x、Y = 横の x − 674、行 = 絵の y。
# 向き: X は 人の 左が +、Y は うしろが +、Z は 上。
# 3 面図の 横の絵は 人の 右横を うらがえした 物（tools/clean_sheet.py）。左腰の ランプ・右腰の かばんなど、左右で ちがう 物は 部品ごとに 絵を きめる。
import os, sys, math
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
def _lib(d):
    while d != os.path.dirname(d):
        p = os.path.join(d, 'tools', 'sheetmodel')
        if os.path.exists(os.path.join(p, 'sheetlib.py')): return p
        d = os.path.dirname(d)
    raise SystemExit('tools/sheetmodel/sheetlib.py が 見つからない')
sys.path.insert(0, _lib(HERE))
import sheetlib; sheetlib.load(HERE)
from sheetlib import *

J = CFG['joints']; NECK, HIP, KNEE = J['neck'], CFG['root_y'], J['knee']
S, E, W, T = (tuple(J[k]) for k in ('shoulder', 'elbow', 'wrist', 'finger')); ARM_Y = J['arm_y']
NZ = lambda row: GROUND - row
DEG = math.radians

# ---- 面ごとの 色の 決め方: 組むときに 札（MAP）を つけ、KamenRules が そのとおりに 絵を 写す ----
MAP = {}   # (部品, 面) → 決め方
NAME = {}
def P_(name, parent, piv): p = part(name, parent, piv); NAME[id(p)] = name; return p
def tag(P, f0, **k):
    for i in range(f0, len(P['f'])): MAP[(NAME[id(P)], i)] = k
def az_pt(az, hx, yf, yb, p=2.3):
    """方位 az（度。0 が 前、90 が 人の 左）の 超だ円の 点。yf・yb は 前と うしろの はしの Y"""
    s, c = math.sin(DEG(az)), math.cos(DEG(az)); return hx * sup(s, p), (yf if c >= 0 else yb) * abs(sup(c, p))
def by_az(tab, az):
    """|方位| で 引く 表（左右 同じ）"""
    a = abs((az + 180) % 360 - 180); return interp(tab, a)
def az_ring(azs, row, hx, yf, yb, p=2.3):
    """row は 数か、|方位| で 引く 表"""
    out = []
    for a in azs:
        X, Y = az_pt(a, hx, yf, yb, p); out.append((X, Y, NZ(row if isinstance(row, (int, float)) else by_az(row, a))))
    return out
def cens(rings): return [tuple(np.mean(r, 0)) for r in rings]
def skin(P, rings, cap0=False, cap1=False, closed=True, inward=False, cen=None, **k):
    """輪を つないで 札を つける。inward なら 面を 内へ 向ける（布の うら）"""
    f0 = len(P['f']); c = cen or cens(rings); loft_c(P, rings, c, cap0=cap0, cap1=cap1, closed=closed)
    if inward:
        for i in range(f0, len(P['f'])):
            m = np.mean([P['v'][j] for j in P['f'][i]], 0); P['oref'][i] = 2 * m - P['oref'][i]
    tag(P, f0, **k); return f0
def poly(P, pts, faces, ref, **k):
    """点と 面を じかに 足す。面は ref から 外へ 向く"""
    o = len(P['v']); f0 = len(P['f']); P['v'] += [tuple(map(float, q)) for q in pts]
    for f in faces: P['f'].append([o + i for i in f]); P.setdefault('oref', {})[len(P['f']) - 1] = np.array(ref, float)
    tag(P, f0, **k); return f0
def quads(m, n, closed=False):
    """m 段 × n 点の 格子の 三角形"""
    out = []
    for i in range(m - 1):
        for j in range(n if closed else n - 1):
            a, b = i * n + j, i * n + (j + 1) % n; out += [[a, b, b + n], [a, b + n, a + n]]
    return out

# 1 色の 面の 色（かっこは 3 面図で 読んだ 所）
CLOTH_IN = (74, 58, 44)      # 布の うら（正面の すその 切れこみの 影 x 285・行 440 と 上着の こげ茶の あいだ）
HOOD_IN = (104, 88, 68)      # ずきんの ふちの 内（正面 x 256・行 180 の 影）
MASK_DARK = (52, 30, 24)     # 仮面の 目の みぞの 影（正面 x 284・行 146）
TEAL_D = (44, 92, 94)        # 青緑の 布の 影（横の絵 x 700・行 190）
VEST_D = (92, 66, 48)        # 上着の うしろ・わきの 影（うしろの絵 x 990・行 260）
STRAP_D = (92, 56, 42)       # 革ひもの 影（うしろの絵 x 980・行 325）
PANT_D = (58, 45, 38)        # ズボンの 影（正面 x 290・行 440）
CUFF_IN = (66, 42, 34)       # すその 革の うら（正面 x 224・行 612）
KNOT_D = (128, 112, 88)      # 結び目の 布の あつみ
IRON = (72, 68, 64)          # ランプの 鉄
SOLE = (62, 48, 40)          # くつの 底
PACK_D = (66, 42, 34)        # 荷物の 底（横の絵 x 745・行 335）

# ================= 頭 =================
head = P_('head', 'torso', (0, -4, NZ(NECK)))
# ---- ターバン: 下の ふちは 前の まん中で 行 120、横で 148、うしろで 159（正面では 逆 V、横の絵では うしろへ 下がる 線）----
A12 = [30 * k for k in range(12)]
RIM = [(0, 121), (30, 129), (60, 139), (90, 148), (135, 155), (180, 159)]
TUR = [
    az_ring(A12, [(0, 124), (30, 131), (60, 141), (90, 147), (135, 152), (180, 155)], 41, -64, 26),   # 中へ 折りこむ（下から 見える ふち）
    az_ring(A12, RIM, 49, -73, 33),
    az_ring(A12, [(0, 111), (45, 118), (90, 127), (135, 132), (180, 136)], 57.5, -75, 46),            # いちばん 太い 所
    az_ring(A12, [(0, 97), (90, 101), (180, 113)], 52, -68, 43),
    az_ring(A12, [(0, 87), (90, 88), (180, 93)], 42, -58, 33),
    az_ring(A12, [(0, 77), (90, 79), (180, 81)], 26, -43, 12)]
skin(head, [az_ring(A12, [(0, 118), (45, 126), (90, 138), (180, 145)], 29, -52, 18), TUR[0]], mode='sol', col=MASK_DARK)   # 折りこみの おく（仮面との すきまを ふさぐ）
skin(head, TUR[:2], mode='sol', col=HOOD_IN)
for i in range(len(head['f'])): head['oref'][i] = np.array([0, -20, NZ(-400)])   # ここまでの 2 段は ふちの うら: 下へ 向ける
f0 = skin(head, TUR[1:], mode='az', a1=48, a2=132, inset=(0, -14, .05), left_fb=True)
o = len(head['v']); head['v'].append((0, -20, NZ(72.5))); last = o - 12; f0 = len(head['f'])
for k in range(12): head['f'].append([last + k, last + (k + 1) % 12, o]); head['oref'][len(head['f']) - 1] = np.array([0, -20, NZ(120)])
tag(head, f0, mode='az', a1=60, a2=120, inset=(0, -14, .05), left_fb=True)
# ---- 結び目と 2 枚の 布の はし（人の 左の うしろ。正面 (337,95)、うしろ (1011,97)）----
def leaf(axis, r, thick, fv, bv):
    """軸（点の 列）に そう ひし形の 断面の 布の はし。r は 正面から 見た 半分の はば、thick は 前後の 半分"""
    rs = []
    for i, q in enumerate(axis):
        q = np.array(q, float); d = np.array(axis[min(i + 1, len(axis) - 1)], float) - np.array(axis[max(i - 1, 0)], float); d /= np.linalg.norm(d)
        s = np.cross(d, [0, 1., 0]); s /= np.linalg.norm(s); t = np.cross(s, d)
        rs.append([tuple(q + s * r[i]), tuple(q + t * thick[i]), tuple(q - s * r[i]), tuple(q - t * thick[i])])
    f0 = len(head['f']); loft_c(head, rs, cens(rs), cap0=False, cap1=True); tag(head, f0, mode='fb', inset=None)
KNOT0 = len(head['f'])
leaf([(45, 24, NZ(94)), (56, 30, NZ(80)), (64, 34, NZ(71))], [5, 13, 9], [5, 9, 5], 0, 0)
leaf([(48, 27, NZ(98)), (64, 30, NZ(100)), (73, 31, NZ(101))], [4, 8.5, 5], [4, 6, 3], 0, 0)
skin(head, [[(43 + a * r, 24 + b * r, NZ(y)) for a, b in ((-1, -.6), (1, -.9), (1, .9), (-1, .9))] for y, r in ((106, 4), (99, 8), (90, 5))], cap0=True, cap1=True, mode='fb', inset=None)
for i in range(KNOT0, len(head['f'])): MAP[('head', i)]['patch'] = 'knot'

# ---- 仮面: まん中が 前に とがる 山。横の絵で まん中の 前は Y −70、目の 外の はしは (X 29, Y −49)、横の はしは (38, −38) ----
#   目の みぞは 3 px 奥。ほおの 下（行 160〜167）で 横の 板が 終わり、あごの 板（X ±20 → ±14）だけが 下へ のびて、先は 行 194。
MX = (0, 11, 29, 38)
MROW = [   # 段ごとに 4 列（X, 行, Y）
    [(0, 114, -65), (11, 116, -61), (29, 121, -46), (36, 128, -34)],
    [(0, 142.5, -70.5), (11, 141, -67), (29.5, 137.5, -49.5), (38, 137, -37)],      # まゆの 線（みぞの 上）
    [(0, 143.5, -66), (11, 142.5, -63), (28.5, 139, -46.5), (38, 140, -37)],        # みぞの 奥（上）
    [(0, 152.5, -66.5), (11, 152, -63.5), (28.5, 148.5, -46.5), (38, 149, -37)],    # みぞの 奥（下）
    [(0, 154, -72), (11, 153.5, -68), (29.5, 150, -50), (38, 151, -37.5)],          # みぞの 下の ふち
    [(0, 167, -70.5), (11, 166.5, -66), (21, 167, -56.5), (38, 160, -38)],          # ほおの 板の 下の はし
]
MREF = (0, 5, NZ(150))
def mirror_strip(rows, ref, **k):
    full = [[(-x, y, NZ(r)) for x, r, y in q[:0:-1]] + [(x, y, NZ(r)) for x, r, y in q] for q in rows]
    n = len(full[0]); poly(head, [p for q in full for p in q], quads(len(full), n), ref, **k)
mirror_strip(MROW[:2], MREF, mode='front')
mirror_strip(MROW[1:3], (0, -50, NZ(100)), mode='sol', col=MASK_DARK)
mirror_strip(MROW[2:4], MREF, mode='front')
mirror_strip(MROW[3:5], (0, -50, NZ(200)), mode='sol', col=(150, 84, 58))
mirror_strip(MROW[4:], MREF, mode='front')
JAW = [[(0, 167, -70.5), (11, 166.5, -66), (21, 167, -56.5)], [(0, 181, -68), (11, 181, -63), (19, 180, -55)], [(0, 194, -63), (8.5, 191, -59), (14.5, 187, -54)]]
mirror_strip(JAW, (0, 5, NZ(165)), mode='front')
JB = [(-21, -56.5, NZ(167)), (-19, -55, NZ(180)), (-14.5, -54, NZ(187)), (-8.5, -59, NZ(191)), (0, -63, NZ(194)), (8.5, -59, NZ(191)), (14.5, -54, NZ(187)), (19, -55, NZ(180)), (21, -56.5, NZ(167))]
poly(head, JB + [(x * .8, y + 14, z + 3) for x, y, z in JB], quads(2, 9), (0, -56, NZ(172)), mode='sol', col=MASK_DARK)   # あごの 板の あつみ
CK = [(21, 167, -56.5), (38, 160, -38), (38, 137, -37)]
for sg in (-1, 1):   # ほおの 板の 下の あつみ
    a = [(sg * x, y, NZ(r)) for x, r, y in CK]; b = [(x * .92, y + 8, z + 2) for x, y, z in a]
    poly(head, a + b, quads(2, 3), (0, -40, NZ(140)), mode='sol', col=MASK_DARK)

# ---- ずきんの 中の 影（仮面と 布の あいだに 見える 暗い 所）と 首 ----
skin(head, [az_ring([45 * k for k in range(8)], y, h, f, b) for y, h, f, b in ((120, 38, -34, 20), (158, 40, -37, 20), (184, 33, -46, 18), (214, 27, -52, 18))], mode='az', a1=70, a2=71, inset=None, far=MASK_DARK)

# ---- 顔の まわりの 布（ずきん）: 前の あいた 膜。前の ふちは 正面で x 253 → 256 → 265 → 280、横の絵で x 637 → 633 → 628 → 622 ----
HOOD = [   # (行, 前の ふち (X, Y), ふちの すぐ うしろ, 横の いちばん 外, 斜めうしろ, うしろの Y)
    (127, (39, -36), (45, -24), (47, 0), (34, 24), 30),
    (166, (36, -42), (45, -26), (48.5, -2), (35, 24), 30),
    (181, (28, -46), (39, -31), (43, -3), (31, 21), 26),
    (208, (12, -52), (33, -40), (42, -4), (31, 22), 28)]
def hood_row(r, *q):
    *pts, yb = q; return [(-x, y, NZ(r)) for x, y in pts] + [(0, yb, NZ(r))] + [(x, y, NZ(r)) for x, y in pts[::-1]]
HR = [hood_row(*h) for h in HOOD]; HC = [(0, -5, NZ(h[0])) for h in HOOD]
skin(head, HR, closed=False, cen=HC, mode='az', a1=66, a2=138, inset=None, side_min=NZ)
for sg in (-1, 1):   # ふちの あつみ
    a = [(sg * h[1][0], h[1][1], NZ(h[0])) for h in HOOD]; b = [(x - sg * 5, y + 7, z) for x, y, z in a]
    pts = [p for ab in zip(a, b) for p in ab]; poly(head, pts, quads(4, 2), (sg * 60, 0, NZ(170)), mode='sol', col=HOOD_IN)

# ================= 胴 =================
torso = P_('torso', 'root', (0, 0, NZ(HIP)))
A12b = [15 + 30 * k for k in range(12)]
TAB = [(200, 44, -44, 30), (214, 70, -50, 38), (236, 76, -61, 43), (268, 74, -67, 44), (300, 71, -69, 43), (328, 71, -70, 41), (347, 66, -66, 40), (368, 66, -67, 40)]   # 行, 左右の 半分, 前 Y, うしろ Y
TR = [az_ring(A12b, r, h, f, b, 2.5) for r, h, f, b in TAB]
skin(torso, TR, mode='az', a1=112, a2=113, squeeze=.84, inset=None, far=VEST_D)
def body(az, row, k=0.):
    """胴の 面の 点と 外向き（方位・行）"""
    h, f, b = (interp([(t[0], t[i]) for t in TAB], row) for i in (1, 2, 3)); X, Y = az_pt(az, h, f, b, 2.5)
    x1, y1 = az_pt(az + 2, h, f, b, 2.5); x0, y0 = az_pt(az - 2, h, f, b, 2.5); n = np.array([(y1 - y0), -(x1 - x0), 0.]); n /= np.linalg.norm(n)
    if n[0] * X + n[1] * Y < 0: n = -n
    return np.array([X, Y, NZ(row)]) + n * k, n
def az_at(X, row):
    """正面の絵で 中心から X に 見える 胴の 前の 面の 方位"""
    lo, hi = -90., 90.
    for _ in range(40):
        m = (lo + hi) / 2
        if body(m, row)[0][0] < X: lo = m
        else: hi = m
    return (lo + hi) / 2

# ---- 肩の 張り出し（上着の そでぐり）: 横の絵の 外の ふち (633,257)(650,224)(677,208)(705,214)(718,235)(716,285)、正面で 行 217 が X ±100 → 290 が ±73 ----
FLX = [(206, 101), (217, 100), (232, 94), (250, 85), (290, 74), (310, 73)]
FO = [(-30, 292), (-41, 257), (-24, 225), (3, 209), (31, 215), (43, 236), (40, 290)]        # 外の ふち（Y, 行）
FI = [(-36, 300), (-48, 262), (-31, 222), (2, 203), (32, 208), (44, 232), (42, 296)]        # 胴に つく ふち
for sg in (-1, 1):
    out = [(sg * interp(FLX, r), y, NZ(r)) for y, r in FO]; inn = [(sg * (64 if r < 240 else 70), y, NZ(r)) for y, r in FI]
    lip = [(sg * (abs(x) - 5), 3 + (y - 3) * .84, NZ(250) + (z - NZ(250)) * .86) for x, y, z in out]
    c = (sg * 75, 3, NZ(256))
    poly(torso, inn + out, quads(2, 7), c, mode='az', a1=58, a2=122, inset=None)
    poly(torso, out + lip, quads(2, 7), (sg * 40, 3, NZ(256)), mode='sol', col=(150, 122, 88))          # ふちの 明るい あつみ
    poly(torso, lip + [(sg * 66, y, z) for x, y, z in lip], quads(2, 7), (0, 0, 0), mode='sol', col=CLOTH_IN)
    for i in range(len(torso['f']) - 12, len(torso['f'])):   # 内がわは 腕の 軸へ 向ける
        m = np.mean([torso['v'][j] for j in torso['f'][i]], 0); torso['oref'][i] = 2 * m - np.array([m[0], 3, NZ(256)])

# ---- 肩から かかる 2 本の ひもと 金の 留め具 ----
def strap(path, w, th, **k):
    """(方位, 行) の 点に そう 帯。胴の 面から th だけ 高い 4 角の 断面（うらは 作らない）"""
    C = [body(a, r) for a, r in path]; pts = []
    for i, (p, n) in enumerate(C):
        t = C[min(i + 1, len(C) - 1)][0] - C[max(i - 1, 0)][0]; t /= np.linalg.norm(t); s = np.cross(n, t); s /= np.linalg.norm(s)
        for u, h in ((-1, -2), (-1, th), (1, th), (1, -2)): pts.append(p + s * u * w / 2 + n * h)
    poly(torso, pts, quads(len(C), 4), (0, -8, NZ(290)), v0=len(torso['v']), **k)
    m = np.mean(pts, 0)
    for i in range(len(torso['f']) - (len(C) - 1) * 6, len(torso['f'])):
        q = (i - (len(torso['f']) - (len(C) - 1) * 6)) // 6; torso['oref'][i] = C[q][0] * .5 + C[q + 1][0] * .5 - C[q][1] * 6
front_pt = lambda x, r: (az_at(x - 290, r), r)
STR_A = [front_pt(228, 226), front_pt(256, 254), front_pt(286, 283), front_pt(318, 306), front_pt(345, 319), (82, 328), (118, 329), (150, 322)]   # 革: 人の 右の 肩 → 左の わき
STR_B = [front_pt(336, 236), front_pt(312, 258), front_pt(286, 283)]                                                                              # 革: 人の 左の 肩 → 留め具
STR_C = [front_pt(286, 283), front_pt(262, 300), front_pt(236, 316), (-82, 326), (-118, 328), (-150, 322)]                                        # 青緑の 布: 留め具 → 右の わき
strap(STR_B, 21, 2, mode='strap', rep=((318, 306), (345, 319), -1))
strap(STR_A, 21, 3, mode='strap', rep=((318, 306), (345, 319), -1))   # rep: 横と うしろで くり返して 写す、正面の絵の ひもの 所
strap(STR_C, 23, 4, mode='strap', rep=((262, 300), (236, 316), 1))
c0, n0 = body(front_pt(285.5, 281)[0], 281); f = lambda x, r, h: (x - 290, c0[1] - h, NZ(r))
DIA = [(286, 265), (301, 279), (281, 298), (269, 282)]; DII = [(285.5, 273), (293, 280), (283, 289), (276, 282)]
poly(torso, [f(x, r, 0) for x, r in DIA] + [f(x, r, 6) for x, r in DIA] + [f(x, r, 9) for x, r in DII], quads(3, 4, True) + [[8, 9, 10], [8, 10, 11]], (c0[0], c0[1] + 30, c0[2]), mode='front')

# ---- ベルト・バックル（正面 x 271〜308・行 346〜376、横の絵で Y −74）----
BT = [az_ring(A12b, r, h, f_, b, 2.5) for r, h, f_, b in ((346.5, 65, -65, 39), (347, 69, -69.5, 43), (368, 69, -70, 43), (368.5, 65, -65, 39))]
skin(torso, BT, mode='az', a1=112, a2=113, squeeze=.8, inset=None, back=True, rows=(349, 366))
BK = [(272, 347), (307, 347), (307, 375), (272, 375)]
poly(torso, [(x - 290, -66, NZ(r)) for x, r in BK] + [(x - 290, -75, NZ(r)) for x, r in BK], quads(2, 4, True) + [[4, 5, 6], [4, 6, 7]], (0, -60, NZ(361)), mode='front', edge=(112, 104, 90))

# ---- こしの 中（すその 切れこみから 見える ズボン）----
skin(torso, [az_ring([45 * k + 22.5 for k in range(8)], r, h, f_, b) for r, h, f_, b in ((360, 58, -58, 34), (420, 62, -52, 34), (452, 58, -42, 30), (466, 30, -24, 18))], cap1=True, mode='sol', col=PANT_D)

# ================= 青緑の 首まき: 2 段の 太い 巻き。前は V に たれて 行 257 =================
scarf = P_('scarf', 'torso', (0, 0, NZ(NECK)))
SC = [az_ring(A12, r, h, f_, b, 2.1) for r, h, f_, b in (
    ([(0, 209), (30, 201), (60, 190), (90, 185), (135, 180), (180, 174)], 42, -52, 27),
    ([(0, 211), (30, 203), (60, 191), (90, 185), (135, 179), (180, 172)], 55, -65, 35),
    ([(0, 226), (30, 217), (60, 203), (90, 196), (135, 191), (180, 188)], 58, -64, 39),
    ([(0, 243), (30, 234), (60, 216), (90, 205), (135, 203), (180, 203)], 73, -71, 40),
    ([(0, 258), (30, 246), (60, 226), (90, 213), (135, 216), (180, 222)], 66, -65, 39),
    ([(0, 250), (30, 238), (60, 218), (90, 207), (135, 210), (180, 214)], 52, -52, 34))]
skin(scarf, SC, cen=[(0, 0, NZ(r)) for r in (200, 200, 212, 214, 214, 200)], mode='az', a1=52, a2=170, inset=(0, -8, .04), far=TEAL_D)
for i in range(24): scarf['oref'][i] = np.array([0, 0, NZ(420)])   # いちばん 上の 段は 上を 向ける（前は V に 下がり、輪の 中心より 低いので 裏返って すけた）
TL = [(317, 234), (347, 226), (348, 290), (338, 296), (320, 297)]   # たれた はし（正面 x 317〜349・行 226〜297）
yt = lambda x, r: body(az_at(x - 290, max(r, 240)), max(r, 240))[0][1]
poly(scarf, [(x - 290, yt(x, r) - (6 if r > 240 else 10), NZ(r)) for x, r in TL] + [(x - 290, yt(x, r) + 1, NZ(r)) for x, r in TL],
     [[0, 1, 2], [0, 2, 3], [0, 3, 4]] + quads(2, 5, True), (334 - 290, -40, NZ(262)), mode='front', edge=TEAL_D, patch='tail')

# ================= 上着の すそ: 前が 逆 V に あいた 布（正面の 切れこみ x 281 → 260、すそ 行 472、横 457、うしろ 464）=================
skirt = P_('skirt', 'torso', (0, 0, NZ(366)))
SKA = [38, 65, 90, 115, 145, 180]
SK = [(366, 7, 67, -68.5, 41), (400, 14, 77, -72, 46), (436, 23, 87, -75, 53), (None, 30, 93.5, -78, 58)]   # 行, 前の ふちの X, 左右, 前, うしろ
HEM = [(0, 472), (38, 468), (65, 460), (90, 456.5), (145, 459), (180, 464)]
SKR = []
for r, xe, h, f_, b in SK:
    row = (lambda a: by_az(HEM, a)) if r is None else (lambda a, r=r: r)
    L = [(xe, f_ - .5, NZ(row(0)))] + [(*az_pt(a, h, f_, b, 2.5), NZ(row(a))) for a in SKA]
    SKR.append(L + [(-x, y, z) for x, y, z in L[-2::-1]])
SKC = [(0, 0, NZ(r or 460)) for r, *_ in SK]
skin(skirt, SKR, closed=False, cen=SKC, mode='skirt')
SKI = [[(x * .965, y * .965, z) for x, y, z in r] for r in SKR]
skin(skirt, SKI, closed=False, cen=SKC, inward=True, mode='sol', col=CLOTH_IN)
n_ = len(SKR[0]); poly(skirt, SKR[-1] + SKI[-1], quads(2, n_), (0, 0, NZ(300)), mode='sol', col=(124, 100, 72))   # すその あつみ
for j in (0, n_ - 1): poly(skirt, [q for r, i in zip(SKR, SKI) for q in (r[j], i[j])], quads(4, 2), (60 if j == 0 else -60, -70, NZ(420)), mode='sol', col=(150, 124, 92))

# ================= 荷物: 丸めた 敷き物・かばん・横の 小物入れ・ふた・宝石・ひも =================
bag = P_('bag', 'torso', (0, 44, NZ(215)))
RC = (70, 208.5)   # 敷き物の 中心（横の絵 x 744・行 208.5。半径 28）
rl = [[(X, RC[0] + r * math.sin(DEG(45 * k)), NZ(RC[1]) + r * math.cos(DEG(45 * k))) for k in range(8)] for X, r in ((-83, 25.5), (-77, 28), (0, 26.5), (77, 28), (83, 25.5))]
skin(bag, rl, cen=[(x, RC[0], NZ(RC[1])) for x in (-83, -77, 0, 77, 83)], mode='roll')
for sg in (-1, 1): poly(bag, rl[0 if sg < 0 else -1] + [(sg * 83, RC[0], NZ(RC[1]))], [[k, (k + 1) % 8, 8] for k in range(8)], (0, RC[0], NZ(RC[1])), mode='side')
def slab(xs, tab):
    """(行, X 半分, 前 Y, うしろ Y, 角の 落とし) の 段の 8 角の 箱"""
    return [[(sx * (h - (c if i else 0)), y, NZ(r)) for sx, y, i in ((-1, yf, 0), (1, yf, 0), (1, yb - c, 0), (1, yb, 1), (-1, yb, 1), (-1, yb - c, 0))] for r, h, yf, yb, c in tab]
BX = slab(0, [(232, 52, 42, 88, 5), (238, 55, 42, 92, 6), (318, 59, 42, 99, 7), (331, 57, 42, 92, 7), (341, 44, 45, 78, 6)])
skin(bag, BX, cap0=True, cap1=True, mode='pack')
for sg in (-1, 1):   # 横の 小物入れ（横の絵 x 728〜759・行 270〜317、うしろの絵 x 983〜997）
    a = [(sg * 56, y, NZ(r)) for y, r in ((54, 271), (85, 271), (86, 317), (54, 317))]; b = [(sg * 70, y, NZ(r)) for y, r in ((56, 274), (83, 274), (84, 314), (56, 314))]
    poly(bag, a + b, quads(2, 4, True) + [[4, 5, 6], [4, 6, 7]], (sg * 50, 70, NZ(294)), mode='az', a1=60, a2=128, inset=None)
def yb_at(r): return interp([(232, 88), (238, 92), (318, 99), (331, 92)], r)
def back_plate(pts, th, ref, inner=None, **k):
    """うしろの絵の 点（x, 行）を かばんの うしろの 面に のせた 板"""
    a = [(CXB - x, yb_at(r) - .5, NZ(r)) for x, r in pts]; b = [(x, y + th, z) for x, y, z in a]; n = len(a)
    if inner is None: fs = quads(2, n, True) + [[n, n + i, n + i + 1] for i in range(1, n - 1)]; vs = a + b
    else: vs = a + b + [(CXB - inner[0], yb_at(inner[1]) + inner[2], NZ(inner[1]))]; fs = quads(2, n, True) + [[n + i, n + (i + 1) % n, 2 * n] for i in range(n)]
    m = np.mean(a, 0); poly(bag, vs, fs, m - np.array([0, ref, 0]), mode='back', **k)
back_plate([(1053, 236), (1106, 236), (1098, 263), (1080, 269), (1066, 272), (1053, 291), (1040, 272), (1027, 269), (1008, 263), (1000, 236)], 3.5, 6, edge=(120, 84, 54))
for x0, x1 in ((1015, 1027), (1080, 1092)):   # たての 革ひもと 金具
    back_plate([(x0, 238), (x1, 238), (x1, 312), ((x0 + x1) / 2, 319), (x0, 312)], 5, 6, edge=STRAP_D)
    back_plate([(x0 - 3, 283), (x1 + 3, 283), (x1 + 3, 301), (x0 - 3, 301)], 7.5, 6, edge=(110, 104, 94))
back_plate([(1053, 258), (1064, 267), (1064, 279), (1053, 287), (1042, 279), (1042, 267)], 6, 6, inner=(1053, 272, 11))

# ================= 腰の かばん 2 つ（人の 右）と ランプ（人の 左）=================
hipR = P_('pouches', 'torso', (0, 0, NZ(358)))
# かばん 1: 角（C）が 外へ 出る 5 角の 箱。正面の絵では ふたの 前半分 x 184〜215 と 前の 面 215〜236、うしろの絵では ふたの うしろ半分 x 1127〜1160 と 1113〜1127
P1 = lambda s, dx, dy: [(x * s + dx, y * s + dy) for x, y in ((22, -13), (4, -18), (-14, 0), (4, 18), (22, 14))]
def pouch(P, rowsec, cen, uv):
    rs = [[(x, y, NZ(r)) for x, y in sec] for r, sec in rowsec]
    f0 = len(P['f']); loft_c(P, rs, [(np.mean([q[0] for q in r]), np.mean([q[1] for q in r]), r[0][2]) for r in rs]); tag(P, f0, **uv)
pouch(hipR, [(358.5, P1(.9, -76, -40)), (364, P1(1.02, -78, -40)), (386, P1(1.12, -83, -40)), (389, P1(1.02, -84, -40)), (418, P1(1.1, -90, -41)), (425, P1(.95, -88, -41))], None, dict(mode='pouch1'))
# かばん 2: 右うしろ（うしろの絵 x 1072〜1117・行 357〜408、横の絵 Y 28〜69）
P2 = lambda s, dx, dy: [(x * s + dx, y * s + dy) for x, y in ((18, -14), (18, 14), (-17, -10), (-15, -26))]
pouch(hipR, [(357.5, P2(.92, -41, 52)), (362, P2(1, -42, 53)), (381, P2(1.1, -43, 56)), (384, P2(1.0, -43, 56)), (401, P2(1.08, -44, 59)), (408, P2(.95, -43, 57))], None, dict(mode='pouch2'))

lamp = P_('lamp', 'torso', (0, 0, NZ(352)))
# ランプ: 6 角の 筒。軸は 正面の絵で (375, 362) → (393, 428) と 外へ かたむく。前後は 腰の まん中より 少し 前（Y −8。横の絵には ない）
LA = np.array([375 - 290, -8., NZ(362)]); LB = np.array([393 - 290 , -8., NZ(428)]); LD = (LB - LA) / np.linalg.norm(LB - LA); LL = np.linalg.norm(LB - LA)
LS = np.array([-LD[2], 0, LD[0]]); LY = np.array([0, 1., 0])
def lring(t, r, n=6): return [tuple(LA + LD * t + (LS * math.sin(DEG(60 * k + 30)) + LY * math.cos(DEG(60 * k + 30))) * r) for k in range(n)]
LT = [(-1, 11), (3, 12.5), (4, 19), (13, 19.5), (14, 16.5), (52, 18), (53, 21), (60, 20.5), (61, 16.5), (68, 15.5)]
skin(lamp, [lring(t, r) for t, r in LT], cap0=True, cap1=True, mode='lamp')
hb = [LA + LD * -1 + LS * s for s in (-7, 7)]; ht = [LA + LD * -12 + LS * s for s in (-5, 5)]   # 取っ手
for a, b in ((hb[0], ht[0]), (ht[0], ht[1]), (ht[1], hb[1])):
    d = (b - a) / np.linalg.norm(b - a); s = np.cross(d, LY)
    q = [p + s * u * 1.8 + LY * v * 1.8 for p in (a - d * 1, b + d * 1) for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    poly(lamp, q, quads(2, 4, True), (a + b) / 2, mode='sol', col=IRON)
q0 = np.array([64., -10, NZ(355)]); q1 = LA + LD * -11   # ベルトから 取っ手へ かかる 革
poly(lamp, [p + np.array([0, v * 4, u * 3.]) for p in (q0, q1) for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))], quads(2, 4, True), (q0 + q1) / 2, mode='sol', col=STRAP_D)

# ================= 足 =================
A8 = [0, 45, 90, 135, 180, 225, 270, 315]
PANT = [(425, 247, 33, -12, 38), (466, 246.5, 37.5, -13.5, 43), (500, 240, 39, -12.5, 41.5), (517, 237, 38.5, -13.5, 41), (538, 237, 34, -15, 38.5)]   # 行, 正面の 中心 x, 左右の 半分, 中心 Y, 前後の 半分
PANT_LO = [(526, 238, 31, -14, 35), (540, 237, 34.5, -15.5, 39), (567, 234, 40, -2.5, 41.5), (577, 235, 38, -3, 39.5), (589, 232, 29, -3, 32)]
SHAFT = [(596, 232, 25.5, 1, 27), (640, 228.5, 22.8, 2.5, 25.5), (663, 226, 23.5, 2, 26.5)]
def lring8(sg, r, xc, h, yc, d, azs=A8, p=2.5): return [(sg * (290 - xc) + h * sup(math.sin(DEG(a)), p), yc - d * sup(math.cos(DEG(a)), p), NZ(r)) for a in azs]
TOE = 12   # つま先が 外へ 開く 角（かかと X ±62 → つま先 ±82）
FOOT = [(31, 668, 19), (26, 658, 21), (-20, 656, 24), (-37, 671, 25.5), (-64, 680, 24.5), (-71, 689, 23)]   # (軸の 上の Y, 上の 行, 左右の 半分)
for sg, nm in ((-1, 'R'), (1, 'L')):
    th = P_('thigh' + nm, 'root', (sg * 43, -8, NZ(HIP))); sh = P_('shin' + nm, 'thigh' + nm, (sg * 54, -8, NZ(KNEE)))
    lg = dict(mode='leg', sg=sg)
    skin(th, [lring8(sg, *t) for t in PANT], cap0=True, cap1=True, **lg)
    skin(sh, [lring8(sg, *t) for t in PANT_LO], cap0=True, **lg)
    # ひざ下の 革の すそ: 前に V の 切れこみ（正面 x 224・行 595 → すそ 行 618 で 左右 9 px）
    CA = [0, 14, 50, 90, 135, 180, 225, 270, 310, 346]
    top = lring8(sg, 587, 231.5, 31, -2.5, 34.5, CA); bot = lring8(sg, 618, 230, 36.5, .5, 38.5, CA)
    bot = [(x, y, NZ(597) if a == 0 else NZ(619 if a in (14, 346) else 621 if (math.sin(DEG(a)) * sg < -.1 and a not in (180,)) else 614)) for (x, y, z), a in zip(bot, CA)]
    bot[0] = (top[0][0], (top[0][1] * .7 + bot[1][1] * .3), NZ(597))
    skin(sh, [top, bot], **lg); inn = [(x * .94 + sg * (290 - 230) * .06, y * .94, z) for x, y, z in bot]
    skin(sh, [[(x * .94 + sg * 60 * .06, y * .94, z) for x, y, z in top], inn], inward=True, mode='sol', col=CUFF_IN)
    lid = [(x * .9 + sg * 60 * .1, y * .9, NZ(597)) for x, y, z in top]   # すその 中の おく（下から 見ても 向こうが 抜けない）
    c = np.mean(lid, 0); poly(sh, lid + [tuple(c)], [[j, (j + 1) % 10, 10] for j in range(10)], (c[0], c[1], NZ(560)), mode='sol', col=CUFF_IN)
    poly(sh, bot + inn, quads(2, 10, True), (sg * 60, 0, NZ(560)), mode='sol', col=(148, 104, 76))
    skin(sh, [lring8(sg, *t) for t in SHAFT], **lg)
    # くつ: かかとから つま先への 軸に 直角な 6 角形
    ca, sa = math.cos(DEG(TOE)), math.sin(DEG(TOE)); rs = []
    for Y, tp, hw in FOOT:
        c = np.array([sg * (63 - sa * (Y - 28)), Y * ca + 28 * (1 - ca)]); s = np.array([ca, sg * sa]); zb, zt = NZ(698), NZ(tp); zm = zb + (zt - zb) * .5
        rs.append([(*(c + s * u * hw), z) for u, z in ((-1, zb), (-1, zm), (-.55, zt), (.55, zt), (1, zm), (1, zb))])
    skin(sh, rs, cap0=True, cap1=True, **lg)
    rim = [r[0][:2] for r in rs] + [r[5][:2] for r in rs][::-1]; c = np.mean(rim, 0)
    rim = [rim[i] for i in (0, 2, 3, 4, 5, 6, 7, 8, 9, 11)]; ext = [tuple(np.array(q) + (np.array(q) - c) / np.linalg.norm(np.array(q) - c) * 2) for q in rim]
    n = len(ext); poly(sh, [(*q, NZ(696.5)) for q in ext] + [(*q, 0.) for q in ext], quads(2, n, True) + [[0, i, i + 1] for i in range(1, n - 1)] + [[n, n + i, n + i + 1] for i in range(1, n - 1)], (*c, NZ(701.5)), mode='sol', col=SOLE)

# ================= うで =================
UP = [(220, 236, 20, 22, 5), (206, 250, 26, 29, 5), (189, 277, 28, 30.5, 7), (173, 303, 28.6, 31, 9)]      # そで（正面の x, 行, 左右の 半分, 前後の 半分, 中心 Y）
UP_IN = [(173, 303, 28.6, 31, 9), (174, 302, 25, 27, 9), (184, 286, 22, 24, 8)]                               # そで口の 折り返し
FL_ = [(180, 292, 19, 19, 9), (161, 320, 19.5, 20.5, 10), (152, 334, 17, 18, 9)]                                # はだの うで
GA = [(152, 329, 25.5, 24, 10), (132, 358, 22, 22, 1), (112.5, 386.5, 18.3, 19.5, -7.5)]   # 革の こて
GL = [(116, 381, 14, 16, -8), (103, 397, 15.5, 18.5, -13), (87.5, 415.5, 13.3, 20, -17.5)]                       # 手袋
FG_ = [(88.5, 412, 10, 17, -18), (83.5, 431, 10.3, 18.5, -21), (86, 450, 8, 16.5, -22)]                          # 指の かたまり
TH_ = [(113, 389, 6, 6.5, -24), (115, 409, 7.5, 7, -37), (113, 429, 5.5, 5.5, -45)]                               # 親指
def tube(P, sg, spec, n, cap0, cap1, **k):
    pts = [np.array([-sg * (x - 290), NZ(y)]) for x, y, *_ in spec]; rs = []
    ax = pts[-1] - pts[0]
    for i, (x, y, hx, hy, yc) in enumerate(spec):
        d = pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]
        if len(spec) > 3 and np.linalg.norm(pts[min(i + 1, len(pts) - 1)] - pts[i]) < 4 or np.linalg.norm(pts[i] - pts[max(i - 1, 0)]) < 4: d = ax   # 段（折り返し）の 輪は 全体の 軸に 直角
        d = d / np.linalg.norm(d); s = np.array([-d[1], d[0]]) * sg
        rs.append([(pts[i][0] + s[0] * hx * sup(math.sin(DEG(a)), 2.7), yc - hy * sup(math.cos(DEG(a)), 2.7), pts[i][1] + s[1] * hx * sup(math.sin(DEG(a)), 2.7)) for a in (360 * (j + .5 * (n != 6)) / n for j in range(n))])
    skin(P, rs, cap0=cap0, cap1=cap1, mode='arm', sg=sg, axis=(spec[0], spec[-1]), **k)
for nm, sg in (('R', -1), ('L', 1)):
    X = lambda x: -sg * (x - 290)
    ua = P_('upper' + nm, 'torso', (X(S[0]), ARM_Y[0], NZ(S[1]))); fa = P_('fore' + nm, 'upper' + nm, (X(E[0]), ARM_Y[1], NZ(E[1]))); hd = P_('hand' + nm, 'fore' + nm, (X(W[0]), ARM_Y[2], NZ(W[1])))
    tube(ua, sg, UP, 8, True, False)
    rs = []; f0 = len(ua['f']); tube(ua, sg, UP_IN, 8, False, True)
    for i in range(f0, len(ua['f'])):
        MAP[('upper' + nm, i)] = dict(mode='sol', col=CLOTH_IN if i >= f0 + 16 else (128, 104, 76)); m = np.mean([ua['v'][j] for j in ua['f'][i]], 0); a0, a1 = UP_IN[0], UP_IN[2]
        ax = np.array([X(a1[0]), a1[4], NZ(a1[1])]); ay = np.array([X(a0[0]), a0[4], NZ(a0[1])])
        ua['oref'][i] = np.array([X(196), 9, NZ(266)]) if i < f0 + 16 else (2 * m - (ax + ay) / 2 if i < f0 + 32 else ax + (ax - ay))
    tube(fa, sg, FL_, 6, True, False); tube(fa, sg, GA, 8, True, True)
    tube(hd, sg, GL, 6, True, True); tube(hd, sg, FG_, 6, False, True); tube(hd, sg, TH_, 4, False, True)


# ================= 色の 決まり =================
VD = {'front': np.array([0, -1., 0]), 'back': np.array([0, 1., 0]), 'left': np.array([1., 0, 0]), 'right': np.array([-1., 0, 0])}
def quad(F):
    """四角（2 つの 三角形）の 法線と 中心。四角の 中で 絵の 向きを そろえる"""
    P = F.P; g = P.get('grp', {}).get(F.fi); fs = [F.fi] + [j for j in (F.fi - 1, F.fi + 1) if g is not None and P['grp'].get(j) == g]
    V = np.array(P['v'], float); n = np.zeros(3); m = []
    for j in fs: a, b, c = V[P['f'][j]]; n += np.cross(b - a, c - a); m.append((a + b + c) / 3)
    return n / (np.linalg.norm(n) + 1e-9), np.mean(m, 0)
def px(vn, V): return [CXF + v[0] for v in V] if vn == 'front' else [CXB - v[0] for v in V] if vn == 'back' else [CXS + v[1] for v in V]


class KamenRules(Rules):
    def prep(self, R):
        t = R.tex; self.orig = t.copy()
        # 外の りんかくの 黒い 線は 内がわの 色で うめる（面の はしが どれも 黒く ふちどられて、ななめから 二重の 線に 見えるのを ふせぐ）。中の 線は 残す
        out = ~FG; near = out.copy()
        for _ in range(4): near = near | np.roll(near, 1, 0) | np.roll(near, -1, 0) | np.roll(near, 1, 1) | np.roll(near, -1, 1)
        rim = near & ((IMG.astype(int).max(-1) < 78) | out)
        self.lamp = Patch(self.orig[340:436, 350:420].copy(), 350, 340)
        diffuse(t, ~rim, 60, ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, -1), (1, -1), (-1, 1)))
        self.pf = Patch(t[352:432, 180:240].copy(), 180, 352); self.pb = Patch(t[352:432, 1068:1164].copy(), 1068, 352); self.ps = Patch(t[352:412, 696:746].copy(), 696, 352)
        self.knot = Patch(t[60:115, 970:1025].copy(), 970, 60); self.tail = Patch(t[222:302, 312:354].copy(), 312, 222); R.patches += [self.lamp, self.pf, self.pb, self.ps, self.tail, self.knot]
        # うしろの絵の ターバンの 結び目を 消す（形の 結び目が ある。となりの 布を 横に のばす）
        k = np.ones((IH, IW), bool); k[78:109, 990:1021] = False; diffuse(t, k, 40, ((0, 1), (0, -1)))
        # 上着の すその 絵から、手前の かばん・ランプと その 光を 消す（横へ となりの 布を のばす）
        k = np.ones((IH, IW), bool); k[369:431, 178:240] = False; k[369:436, 350:420] = False
        k[226:300, 314:353] = False   # 首まきの たれた はし（胴の 面が 青緑を 拾わない ように）
        diffuse(t, k, 90, ((0, 1), (0, -1)))
        # ターバンの 人の 左がわ: 正面の絵と うしろの絵を、方位 38〜88° で 少しずつ まぜた 展開図（横 = 方位、縦 = 行）。1 本の 線で 切りかえると、柄の つぎめが 縦に 見えた
        im = np.zeros((96, 185, 3)); rg = []
        for q in TUR[1:]:
            q = sorted((self.az_of(v), v[0], GROUND - (v[2])) for v in q if v[0] > -1e-6); rg.append(q)
        yy = np.arange(72, 168)
        for i in range(185):
            z = min(i, 180); X = [interp([(c[0], c[1]) for c in q], z) for q in rg]; Y = [interp([(c[0], c[2]) for c in q], z) for q in rg]
            o = np.argsort(Y); fx = CXF + np.interp(yy, np.array(Y)[o], np.array(X)[o]) * .94; bx = np.full(96, CXB - 45 * min(1., (180 - z) / 120))
            w = min(1., max(0., (z - 38) / 50)); w = w * w * (3 - 2 * w)
            def at(x): j = np.floor(x).astype(int); f = (x - j)[:, None]; return t[yy, j, :3] * (1 - f) + t[yy, j + 1, :3] * f
            im[:, i] = at(fx) * (1 - w) + at(bx) * w
        self.wrap = Patch(im.round().astype(t.dtype), 0, 72); R.patches.append(self.wrap)
    def az_of(self, v): return abs(math.degrees(math.atan2(v[0], -(v[1] + 14))))
    def put(self, F, xs, ys, vn='front', patch=None):
        F.xs, F.ys, F.vn, F.cos = [float(x) for x in xs], [float(y) for y in ys], vn, 1.
        if patch is not None: patch.faces.add((F.nm, F.fi))
    def pre(self, F, R):
        k = MAP[(F.nm, F.fi)]; mode = k['mode']; V = F.V; ys = [GROUND - v[2] for v in V]
        if mode == 'sol': F.sol = k['col']; return
        n, m = quad(F); az = abs(math.degrees(math.atan2(n[0], -n[1])))
        if mode in ('front', 'back', 'side'):
            if 'edge' in k and abs(F.n[1]) < .5: F.sol = k['edge']; return
            self.put(F, px(mode if mode != 'side' else 'left', V), ys, mode if mode != 'side' else 'left', getattr(self, k['patch']) if 'patch' in k else None); return
        if mode == 'fb': vn = 'front' if n[1] < 0 else 'back'; c = np.mean(F.P['v'], 0); self.put(F, px(vn, V), ys, vn, self.knot if vn == 'back' else None); return
        if mode == 'az':
            if abs(n[2]) > .92: az = abs(math.degrees(math.atan2(m[0], -(m[1] + 14))))
            if k.get('left_fb') and n[2] > .74:   # ターバンの てっぺん: どの 絵にも 横向きなので、うしろの絵の てっぺんの 布（行 77〜100）を 上から 写す
                self.put(F, [CXB - v[0] * .7 for v in V], [96 - (v[1] + 60) / 100 * 17 for v in V], 'back'); return
            vn = 'front' if az <= k['a1'] else 'back' if az >= k['a2'] else 'left'
            row = float(np.mean(ys))
            if k.get('left_fb') and m[0] > 0:   # ターバンの 人の 左: 横の絵は 右横の 物で 巻きの 向きが 逆に なる。正面と うしろの絵を まぜた 展開図を 写す
                self.put(F, [self.az_of(v) + .5 for v in V], ys, 'front', self.wrap); return
            if F.nm == 'scarf' and (vn == 'back' or m[1] > 30) and row > 186: F.sol = TEAL_D; return   # 首まきの うしろの 下は 敷き物に かくれて 絵が ない
            if vn == 'back' and 'far' in k and F.nm != 'scarf' or (vn == 'left' and k['a2'] - k['a1'] <= 1): F.sol = k.get('far', STRAP_D) if not k.get('back') else None
            if F.sol is not None: return
            V2 = V.copy()
            if k.get('inset'): cx, cy, q = k['inset']; V2[:, 0] = cx + (V2[:, 0] - cx) * (1 - q); V2[:, 1] = cy + (V2[:, 1] - cy) * (1 - q)
            if k.get('squeeze') and vn == 'front':   # 横へ 回る 所ほど 絵の はばを しぼる（正面の絵の はしには うで・かばんが かかる）
                for v in V2: v[0] *= 1 + (k['squeeze'] - 1) * min(1, abs(v[0]) / 70) ** 2
            if k.get('rows'): ys = [min(k['rows'][1], max(k['rows'][0], y)) for y in ys]
            if F.nm == 'head' and vn == 'back': ys = [min(y, 174) for y in ys]     # 首まきの かかる 行は 写さない
            self.put(F, px(vn, V2), ys, vn); return
        if mode == 'strap':
            if m[1] > -30:
                a, b, up = k['rep']; a, b = np.array(a, float), np.array(b, float); d = (b - a) / np.linalg.norm(b - a); w = np.array([-d[1], d[0]]) * (1 if up > 0 else -1)
                if w[1] * up < 0: w = -w
                q = []
                for i in F.P['f'][F.fi]:
                    i -= k['v0']; c = a if (i // 4) % 2 == 0 else b; q.append(c + w * (-8 if i % 4 < 2 else 8))
                self.put(F, [p[0] for p in q], [p[1] for p in q]); return
            q = [CXF + v[0] * (.93 if abs(v[0]) > 50 else 1) for v in V]; self.put(F, q, ys); return
        if mode == 'skirt':
            if az <= 52: self.put(F, px('front', V), [max(371, y) for y in ys]); return
            # 横と うしろ: うしろの絵の きれいな 左半分（x 986〜1053）を 左右とも 使う（右半分は かばん、はしは ランプの 光）
            self.put(F, [CXB - 67 * min(1., abs(math.degrees(math.atan2(v[0], v[1]))) / 118) for v in V], [max(371, y) for y in ys], 'back'); return
        if mode == 'leg':
            ax = np.mean(F.P['v'], 0)[0]; ys = [y if y > 477 else 477 + (477 - y) * .25 for y in ys]   # すそに かくれた 行は、すその すぐ 下を 折り返して 写す
            outer = n[0] * k['sg'] > 0
            vn = 'front' if az <= 50 else 'back' if az >= 130 else 'left' if outer else ('front' if az < 90 else 'back')
            c = m[0] if vn != 'left' else 0
            xs = px(vn, V)
            if vn in ('front', 'back') and not outer:   # 内がわ: はしの 黒い 線へ かからない ように 足の まん中へ 寄せる
                mid = px(vn, [np.array([k['sg'] * 54, 0, 0])])[0]; xs = [mid + (x - mid) * .86 for x in xs]
            self.put(F, xs, ys, vn); return
        if mode == 'arm':
            sg = k['sg']; ny = n[1]
            (x0, y0, *_, c0), (x1, y1, *_, c1) = k['axis']; ax = np.array([-sg * (x1 - x0), c1 - c0, y0 - y1], float); ax /= np.linalg.norm(ax)
            if abs(np.dot(F.n, ax)) > .85 and F.nm[:4] != 'uppe' and y1 < 420: F.sol = (74, 48, 38); return   # こて・手袋の 口（ふた）は 革の 影
            vn = 'front' if ny < -.62 else 'back' if ny > .62 else 'left' if n[0] * sg > 0 else ('front' if ny <= 0 else 'back')
            # 写す 点を うでの 軸へ 少し 寄せる（横の絵では うでの まわりが 胴なので、ふちの 線と 胴の 色を 拾わない）
            xs = []; yy = []
            for v, y in zip(V, ys):
                t = (y - y0) / (y1 - y0); q = .1 if vn == 'left' else .07 if n[0] * sg > 0 else .22
                if vn == 'left': c = CXS + c0 + (c1 - c0) * t; x = CXS + v[1]
                else: c = px(vn, [np.array([-sg * (x0 + (x1 - x0) * t - 290), 0, 0])])[0]; x = px(vn, [v])[0]
                xs.append(c + (x - c) * (1 - q)); yy.append(y)
            self.put(F, xs, yy, vn); return
        if mode == 'roll':
            a = math.degrees(math.atan2(m[2] - NZ(RC[1]), m[1] - RC[0]))   # 0 が うしろ、90 が 上
            if -70 < a < 70: self.put(F, px('back', V), [min(233, max(188, y)) for y in ys], 'back')
            else:   # 上と 前と 下: うしろの絵の 明るい 帯（行 188〜212）を まわして 写す
                self.put(F, px('back', V), [190 + 20 * (v[1] - (RC[0] - 28)) / 56 for v in V] if a > 0 else [214 + 14 * (v[1] - (RC[0] - 28)) / 56 for v in V], 'back')
            return
        if mode == 'pack':
            if n[1] > .5: self.put(F, px('back', V), ys, 'back'); return
            if abs(n[0]) > .5: self.put(F, [min(770, max(724, CXS + v[1])) for v in V], [max(241, y) for y in ys], 'left'); return
            F.sol = PACK_D; return
        if mode == 'lamp':
            f = np.array([F.V @ LD]).reshape(-1) - LA @ LD
            if abs(np.dot(F.n, LD)) > .9: F.sol = IRON if np.dot(F.n, LD) < 0 else (52, 48, 46); return
            nn = n - LD * np.dot(n, LD); nn /= np.linalg.norm(nn); u = np.cross(LD, nn)   # 面の 上の 横の 向き
            flip = -1 if u[0] < 0 else 1
            xs, yy = [], []
            for v, t in zip(V, f):   # どの 面も 正面の絵の ランプを そのまま 写す（まん中の 広い ガラスが 面の まん中に くる）
                w = float(np.dot(v - LA - LD * t, u)); c = np.array([375., 362.]) + np.array([.263, .965]) * t; q = c + np.array([.965, -.263]) * (w * 1.05 - 3)
                xs.append(q[0]); yy.append(q[1])
            self.put(F, xs, yy, 'front', self.lamp); return
        if mode in ('pouch1', 'pouch2'):
            if abs(F.n[2]) > .8: F.sol = (122, 82, 58) if F.n[2] > 0 else (62, 36, 30); return
            P = F.P; rows = 6; idx = P['f'][F.fi]
            if mode == 'pouch1':   # 輪の 点 0〜4 ごとに、段の 上から 下へ 絵の どの 線を 通るか（正面・うしろの絵の かどの 線）
                RW = [360, 365, 387, 390, 418, 424]
                L = lambda a, b: [a + (b - a) * (r - 360) / 64 for r in RW]
                FR = {0: L(233, 220), 1: L(216, 203), 2: L(201, 186)}; BK_ = {2: L(1145, 1158), 3: L(1128, 1141), 4: L(1117, 1123)}
                base = 0; js = [(i - base) % 5 for i in idx]; st = [(i - base) // 5 for i in idx]
                s = set(js)
                if s <= {0, 1, 2}: self.put(F, [FR[j][q] for j, q in zip(js, st)], [RW[q] for q in st], 'front', self.pf)
                elif s <= {2, 3, 4}: self.put(F, [BK_[j][q] for j, q in zip(js, st)], [RW[q] for q in st], 'back', self.pb)
                else: F.sol = PACK_D
            else:
                RW = [360, 363, 380, 383, 399, 406]; base = 6 * 5 + 2; js = [(i - base) % 4 for i in idx]; st = [(i - base) // 4 for i in idx]; s = set(js)
                L = lambda a, b: [a + (b - a) * (r - 360) / 46 for r in RW]
                if s <= {1, 2}: C = {1: L(1080, 1084), 2: L(1111, 1116)}; self.put(F, [C[j][q] for j, q in zip(js, st)], [RW[q] for q in st], 'back', self.pb)
                elif s <= {2, 3}: C = {2: L(713, 725), 3: L(704, 711)}; self.put(F, [C[j][q] for j, q in zip(js, st)], [RW[q] + 2 for q in st], 'left', self.ps)
                else: C = {0: L(711, 718), 1: L(704, 711), 3: L(711, 718)}; self.put(F, [C[j][q] for j, q in zip(js, st)], [RW[q] + 2 for q in st], 'left', self.ps)
            return


finish(KamenRules())
