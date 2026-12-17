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
    (140, [(0, -71), (16, -67), (32, -61.5), (44, -51), (50, -38), (53.5, -24), (54.5, -12), (55, -6), (55, 20), (56, 36), (38, 56), (0, 62)], 1),   # 目の 上・鼻の 根もと（目の 所は まゆの 骨より 7〜8 px 奥）
    (151, [(0, -71), (16, -67.5), (32, -63), (44, -51.5), (50, -37), (53, -23), (54, -12), (54, -6), (54, 20), (56, 34), (38, 54), (0, 60)], 1),       # 目の 下
    (163, [(0, -72), (16, -69.5), (32, -65), (43, -54), (49, -37), (51.5, -23), (52, -11), (52, -6), (52, 20), (54, 32), (37, 52), (0, 58)], 1),    # ほお骨（目の 下で 前へ 張る）
    (175, [(0, -73), (16, -70), (30, -63), (40, -51), (46, -37), (48, -23), (49, -11), (49, -5), (49, 18), (50, 28), (34, 46), (0, 52)], 1),      # 小鼻・耳の 下
    (186, [(0, -73), (15, -70), (28, -63), (37, -51), (41, -38), (43, -24), (44, -12), (44, -4), (43, 14), (42, 26), (30, 40), (0, 46)], 1),      # 上くちびる・ほおの 下
    (197, [(0, -71), (14, -68), (26, -61), (34, -50), (37, -38), (38, -25), (38, -12), (37, -2), (36, 12), (35, 24), (26, 33), (0, 36)], 1),      # 口
    (205, [(0, -65), (12, -63), (22, -57), (29, -47), (32, -36), (32, -24), (32, -12), (32, -2), (32, 10), (32, 22), (24, 31), (0, 34)], 1),      # 下くちびるの 下
    (214, [(0, -59), (9, -57), (17, -52), (22, -44), (25, -34), (27, -23), (29, -12), (30, -2), (30, 10), (30, 20), (22, 30), (0, 33)], 1),       # あご
    (222, [(0, -47), (8, -46), (15, -42), (20, -36), (24, -29), (27, -20), (29, -11), (30, -2), (30, 9), (29, 20), (21, 29), (0, 33)], 0),        # あごの 下
    (232, NECK_RING, 0), (246, NECK_RING, 0),   # 首（頭と つながった 1 つの面。下は 胴の えりの 中に 入る）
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
for k in range(n0): head['f'].append([top, o + k, o + (k + 1) % n0])
orient_vote(head, f0, np.array([0, 0, GROUND - 150.])); HEAD_LOFT = range(f0, len(head['f']))
SKIN_RS = [r for _, r in SKIN]; SKIN_YS = [y for y, _ in SKIN]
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
TOP_TAB = [(212, 34, 24, 46), (228, 62, 34, 56), (248, 80, 40, 62)]   # 首の まわりから 肩へ (行, 半分の はば, 前, うしろ)。ひげの はばを 拾わない（あらい 形。服の 段で 作り直す）
tz = rows(266, HIP, 7)
loft(torso, [ring(0, 0, GROUND - r, hw, hw, f, b, 10, 2.2) for r, hw, f, b in TOP_TAB] +
     body_rings(tz, lambda y: front_span(y, int(CXF - SHW), int(CXF + SHW)), lambda y: side_span(y, SL, SR), 10, 2.2))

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
class GenjiRules(Rules):
    def pre(self, F, R):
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
