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
#     はちまき y 96〜130（はば ±67）、まゆ y 128〜143、目 y 143〜160、鼻先 y 172〜179、口 y 192、下くちびるの 影 y 197〜202、あご先の 下 y 217。
#     顔の はば（中心から。行ごとの りんかく）: y 130〜138 で ±51（その 外は もみあげの 髪）、178 で ±50、186 で ±48、194 で ±46、198 で ±43、
#     202 で ±39、206 で ±34、210 で ±29、214 で ±21、217 で ±11（ごへいより あごが 角ばって 広い）。耳は 外の はし ±73（y 142〜174）、y 138〜184。
#     首は y 222 で ±29（その 下は えりの 中）。
#   横の絵（Y = x − 682）: おでこ −75（y 124〜132、はちまきの 下）・まゆの 骨 −77（y 136）・目の 所 −73（y 148〜152）→ 鼻先 −83（y 172）→
#     鼻の 下 −74（y 180）。上くちびる −73（y 188）・口 −71（y 192）・あご −66（y 204〜212）→ あご先の 下 y 216.5（Y −60〜−45 で ほぼ 水平）。
#     首の 前 −31（y 218〜228）、うなじ 28（y 196、髪の 下）。耳は Y −7〜15、y 138〜184。
#   あごの線（3D）は 正面の はばと 横の 影の すじ（あごの 角 Y −18・y 198 から あご先へ）を 合わせた:
#     (X 43, Y −18, y 198) → (34, −40, 206) → (28, −50, 211) → (20, −56, 215) → あご先 (11, −60, 216.5)。
#   段ごとに、あごの線の 点（198 は 6、206 は 4、211 は 4、215 は 3）より 前は 顔の 面、うしろは あごの下・首へ すぼめる（ごへいと 同じ 作り）。
head = part('head', 'torso', (0, -4, GROUND - NECK))
FACE_C = 0      # 顔の 中心の ずれ（正面の絵。鼻と 目の 中心は x 276 で 体と 同じ）
FACE_L = 1.0
def skull_row(W, F, B):   # 髪と はちまきの 下に かくれる 段
    return [(0, -F), (.28 * W, -.98 * F), (.52 * W, -.92 * F), (.72 * W, -.8 * F), (.86 * W, -.62 * F), (.95 * W, -.42 * F), (W, -.18 * F),
            (W, .05 * B), (.98 * W, .25 * B), (.9 * W, .5 * B), (.55 * W, .85 * B), (0, B)]
# 首: 正面で ±30、横で のど Y −31・うなじ 30
NECK_G = [(0, -31), (11, -30), (20, -27), (26, -21), (29.5, -13), (31, -4), (31, 6), (31, 14), (28, 21), (21, 26), (11, 29), (0, 30)]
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
    (164, [(0, -74), (16, -72.5), (31, -68), (43, -56), (49, -41), (52, -26), (53, -11), (53, -1), (51, 16), (48, 29), (32, 43), (0, 48)], 1),   # ほお骨（目の 下で 前へ 張る）
    (177, [(0, -74), (16, -72), (30, -65.5), (42, -53), (48, -39), (50.5, -25), (51, -11), (50.5, -1), (48, 13), (44, 25), (30, 38), (0, 42)], 1),   # 鼻の 下・耳たぶ
    (188, [(0, -73), (16, -70.5), (29, -64), (40, -52.5), (46, -40), (48, -27), (48, -14), (45, -3), (40, 9), (37, 19), (28, 31), (0, 37)], 1),   # 上くちびる（ほおは まだ 広い）
    (198, [(0, -69), (14, -67), (26, -61), (35, -51), (40.5, -40), (43, -28), (43, -18), (37, -7), (33, 5), (32, 17), (25, 29), (0, 33)], 1),   # 口の 下（6 が あごの 角）
    (206, [(0, -66), (12, -65), (23, -60), (30, -51), (34, -40), (33, -29), (32, -18), (32, -6), (32, 6), (32, 17), (26, 27), (0, 31)], 1),   # 4 が あごの線
    (211, [(0, -65.5), (10, -64.5), (18, -60.5), (24, -55), (28, -50), (30, -37), (31, -24), (32, -11), (32, 3), (32, 18), (27, 27), (0, 31)], 1),   # 4 が あごの線
    (215, [(0, -61), (9, -60.5), (15, -58.5), (20, -55.5), (24, -45), (27, -36), (30, -24), (32, -11), (32, 3), (32, 18), (27, 27), (0, 31)], 1),   # あご先（3 が あごの線）
    (219, [(0, -32), (10, -31.5), (18, -29), (23, -25), (27, -20), (30, -13), (32, -6), (32, 2), (32, 11), (32, 19), (27, 27), (0, 32)], 1),   # あご先の 下（横の絵で ほぼ 水平）→ のど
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
# あごの下・首の 色（3 面図で はかる）
JAW_UNDER = (128, 82, 63)    # あごの下の 影（横の絵 x 640〜650・y 213。正面の絵の あご先の 下 x 262〜290・y 219〜224 は (133, 85, 65)）
NECK_S = (194, 151, 124)     # 首の 横（横の絵 x 675〜700・y 195〜210）
NECK_F = (163, 113, 89)      # 首の 前（正面の絵 x 262〜290・y 224〜234。あごの 影の 中）
def head_solid(fi):
    """はだの頭の loft の面が、あごの下・首なら その色（段と 点の番号で 決める）"""
    j = fi - HEAD_LOFT.start; n = 22
    if j < 0 or j >= (len(SKIN_ROWS) - 1) * 2 * n: return None
    i, k = j // (2 * n), (j % (2 * n)) // 2; y0 = SKIN_ROWS[i][0]
    hk = lambda q: q if q <= 11 else 22 - q
    a, b = sorted((hk(k), hk((k + 1) % n)))
    if y0 == 215: return JAW_UNDER if b <= 7 else NECK_S   # あご先の 下（ほぼ 水平の 面）
    if y0 >= 219: return NECK_F if b <= 3 else NECK_S
    return None

# ---- 胴: 首から 腰まで。正面の はばは 肩の 外まで（うでが 体に つく 行で 広がりすぎない ように）----
torso = part('torso', 'root', (0, 0, GROUND - HIP))
SHW = CXF - S[0] + 6
tz = rows(NECK, HIP, 9)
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
class YasukeRules(Rules):
    def pre(self, F, R):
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
