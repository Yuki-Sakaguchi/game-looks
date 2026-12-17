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
    (228, NECK_G, 0), (244, NECK_G, 0), (262, NECK_G, 0),   # 首（下は 胴の えりの 中に 入る）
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


# ---- 色の 決まり ----
class GoheiRules(Rules):
    def pre(self, F, R):
        if F.nm != 'head' or F.fi not in HEAD_LOFT: return
        sol = head_solid(F.fi)
        if sol is JAW_UNDER and F.n[2] > -.45: sol = NECK_S   # あごの 線の うしろでも 横を 向く 面は 首の 横
        if sol is not None: F.sol = sol; return
        # はだの 面は 頭の まわりの 方位で 絵を 分ける（前 ±50°・うしろ ±50°・横。見本の たけ・げんじい）。
        #   口より 下（y 198 から）は 面の 向きで 分ける（前より 横を 向く 面は 横の絵）
        m = F.V.mean(0); az = math.degrees(math.atan2(m[0] - FACE_C, -(m[1] + 4)))
        if GROUND - m[2] >= 198: az = 0 if -F.n[1] >= abs(F.n[0]) else 90 * np.sign(m[0])
        if abs(az) <= 50: F.vn, F.xs = 'front', [CXF + v[0] for v in F.V]
        elif abs(az) >= 130: F.vn, F.xs = 'back', [CXB - v[0] for v in F.V]
        else: F.vn, F.xs = ('left' if m[0] > 0 else 'right'), [CXS + v[1] for v in F.V]
        F.ys = [GROUND - v[2] for v in F.V]; F.cos = 1

finish(GoheiRules())
