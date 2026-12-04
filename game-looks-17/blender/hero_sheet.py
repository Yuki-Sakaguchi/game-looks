# 主人公・3 つめの作り（持ち主が描いた「ローポリの 3 面図とテクスチャシート」のとおりに作る）。
#   blender -b --factory-startup --python game-looks-17/blender/hero_sheet.py
# 図のとおりにした所: 4 頭身ほどの体つき、頭より大きく とがった板のかみ、角ばった少ない面、袖の短いシャツに丈の短いベスト（ボタン）、
#   はだかの前うで、大きなそで口と大きな手ぶくろ、ベルトと こしの剣、だぶついたズボン、折り返しの大きなブーツ、
#   ドット絵で手描きした 1 枚のテクスチャ（光と影は絵の中。three.js では光を当てずに はる）。
# 図から変えた所（既存の作品の人物と同じにならないように。持ち主が了承）: かみの色は茶、ベストは こげ茶の革、
#   首は えりかざりではなく 赤いスカーフ、肩当ては付けない、そで口は黄土色の革（第 13 集の主人公ユウリの色）。
# 出す物: models/hero-sheet.glb（三角形 2000 ほど、256×256 の絵 1 枚・にじませない）と models/hero-sheet-atlas.png（絵だけ。確かめ用）
import bpy, bmesh, math, os
import numpy as np
from mathutils import Vector as V
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, '..', 'models')
bpy.ops.wm.read_factory_settings(use_empty=True); scene = bpy.context.scene

# =============== 1. 絵（256×256 の 1 枚に、部品ごとの区画を手続きで打つ） ===============
AT = 256
A = np.zeros((AT, AT, 3), np.float32); A[:] = (.45, .45, .5)
REG = {}; cur = [0, 0, 0]
def region(name, w, h):
    if cur[0] + w > AT: cur[0] = 0; cur[1] += cur[2]; cur[2] = 0
    REG[name] = (cur[0], cur[1], w, h); cur[0] += w; cur[2] = max(cur[2], h); return REG[name]
def rgb(h): h = h.lstrip('#'); return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)], np.float32)
def tones(h):   # 0 りんかく / 1 こい影 / 2 影 / 3 地の色 / 4 光。影は青むらさき、光は黄へ
    b = rgb(h); return [b * .25 + np.array([.03, .01, .06]), b * .5 + np.array([.05, .02, .09]), b * .74 + np.array([.02, 0, .05]), b, np.minimum(1, b * 1.16 + np.array([.08, .07, .02]))]
def px(x, y, c):
    if 0 <= x < AT and 0 <= y < AT: A[int(y), int(x)] = c
def cyl(name, w, h, col, ends=(1, 1), detail=None, lit=.08):
    """筒の部品の絵。よこ＝まわり（まん中＝正面）、たて＝上→下。正面が明るく、うしろが暗い 4 段。上下のはしに りんかく"""
    x0, y0, _, _ = region(name, w, h); T = tones(col)
    for x in range(w):
        L = math.cos(2 * math.pi * ((x + .5) / w - .5 - lit)); t = 4 if L > .8 else 3 if L > .05 else 2 if L > -.6 else 1
        A[y0:y0 + h, x0 + x] = T[t]
    if ends[0]: A[y0, x0:x0 + w] = T[0]
    if ends[1]: A[y0 + h - 1, x0:x0 + w] = T[0]
    if detail: detail(x0, y0, w, h, T)
    return T
def R(reg, uu, vv):   # 区画の中の (0〜1, 0〜1) → UV（vv=0 が区画の上）。0.3 ドット内がわへ
    x, y, w, h = REG[reg]; return ((x + .3 + uu * (w - .6)) / AT, 1 - (y + .3 + vv * (h - .6)) / AT)

C = dict(skin='#f2c39c', hair='#7a4428', shirt='#e8dfc8', vest='#5e3e2c', pants='#56688a', cuff='#b0904e', glove='#7a5236', boot='#7c4c2e',
         belt='#5a3a26', steel='#b8c0cc', brass='#d4a640', scarf='#b8382c', scab='#7a2e24', eye='#3e7a56')

# --- 顔（正面から はる 48×48。目は大きく、まつげは こい線、口と鼻は数ドット） ---
fx, fy, FW, FH = region('face', 48, 48); TS = tones(C['skin'])
A[fy:fy + FH, fx:fx + FW] = TS[3]
for x in range(FW):
    d = abs(x - 23.5) / 24
    if d > .72: A[fy:fy + FH, fx + x] = TS[2]          # ほおの外がわは影
    if d > .9: A[fy:fy + FH, fx + x] = TS[1]
A[fy + FH - 3:fy + FH, fx:fx + FW] = TS[2]; A[fy + FH - 1, fx:fx + FW] = TS[1]   # あごの下
E = tones(C['eye']); K = rgb('#2a1612'); W = rgb('#fbf6ee'); BR = tones(C['hair'])
for sx in (-1, 1):
    cx = fx + 24 + sx * 9                                # 目の中心
    ex = lambda dx: cx + (dx if sx > 0 else -dx - 1)
    for dx in range(-5, 4): px(ex(dx), fy + 20, K); px(ex(dx), fy + 21, K)                  # 上まつげ（太い）
    px(ex(4), fy + 21, K); px(ex(4), fy + 22, K); px(ex(5), fy + 22, K)                       # 目じり
    for dy in range(22, 30):
        for dx in range(-4, 3): px(ex(dx), fy + dy, W if dx == -4 else E[2] if dy < 25 else E[3] if dy < 28 else E[4])
    for dy in (24, 25, 26): px(ex(-1), fy + dy, K); px(ex(0), fy + dy, K)                     # ひとみ
    px(ex(1), fy + 23, W); px(ex(1), fy + 24, W)                                              # 光
    for dx in range(-4, 3): px(ex(dx), fy + 30, TS[1])                                        # 下まぶた
    for dx in range(-4, 3): px(ex(dx), fy + 15 + (1 if dx < -2 else 0), BR[1])                # まゆ
    px(ex(1), fy + 34, rgb('#f0a090')); px(ex(2), fy + 34, rgb('#f0a090'))                     # ほお紅
px(fx + 24, fy + 33, TS[2]); px(fx + 24, fy + 34, TS[1])                                     # 鼻のかげ
for dx in range(-2, 3): px(fx + 24 + dx, fy + 39 - (1 if abs(dx) == 2 else 0), rgb('#9a4438'))   # 口（ほほえみ）

T_ = cyl('headskin', 32, 24, C['skin'], ends=(0, 1)); x_, y_, w_, h_ = REG['headskin']
for yy_ in range(y_, y_ + h_):
    for xx_ in range(x_, x_ + w_):
        if np.allclose(A[yy_, xx_], T_[4]): A[yy_, xx_] = T_[3]   # 頭の横は 光らせない（顔の絵とつながるように）
# --- かみ（毛すじ：ふぞろいな束。束のまん中が明るく、上のほうに光の帯、すそは りんかく） ---
def hair_detail(x0, y0, w, h, T):
    rng = np.random.default_rng(3); xs = [0]
    while xs[-1] < w: xs.append(xs[-1] + int(rng.integers(3, 7)))
    for i in range(len(xs) - 1):
        a, b = xs[i], min(w, xs[i + 1])
        for x in range(a, b):
            f = (x - a + .5) / (b - a); t = 3 if .25 < f < .75 else 2
            if x == a: t = 1
            for y in range(h):
                tt = t
                hb = int(h * (.28 + .06 * math.sin(i * 1.7)))
                if hb <= y <= hb + 1 and .2 < f < .8: tt = 4
                if y > h * .8 and tt > 2: tt -= 1
                A[y0 + y, x0 + x] = T[tt]
    A[y0 + h - 1, x0:x0 + w] = T[0]
cyl('hair', 64, 24, C['hair'], ends=(0, 1), detail=hair_detail)
cyl('lock', 24, 24, C['hair'], ends=(0, 1), detail=hair_detail)
# --- 服 ---
def shirt_d(x0, y0, w, h, T):
    for x in range(0, w, 5): A[y0 + 2:y0 + h - 1, x0 + x] = T[2]                              # たてのしわ
cyl('shirt', 32, 24, C['shirt'], detail=shirt_d)
def vest_d(x0, y0, w, h, T):
    c = x0 + w // 2
    A[y0:y0 + h, c] = T[0]; A[y0:y0 + h, c - 1] = T[4]                                          # 前のあわせ
    for y in (6, 11, 16): px(c + 2, y0 + y, rgb(C['brass'])); px(c + 2, y0 + y + 1, tones(C['brass'])[1])   # ボタン
    for i in range(7): px(c - i - 1, y0 + i, rgb(C['shirt'])); px(c + i, y0 + i, rgb(C['shirt'])); px(c - i - 2, y0 + i, T[0]); px(c + i + 1, y0 + i, T[0])   # えりの V（シャツが見える）
    for x in range(w): px(x0 + x, y0 + h - 2, T[4])
cyl('vest', 40, 22, C['vest'], detail=vest_d)
def pants_d(x0, y0, w, h, T):
    for x in (w // 2 - 6, w // 2 + 5, 4, w - 5): A[y0 + 3:y0 + h - 4, x0 + x] = T[2]           # たてのしわ
    for y in range(h - 9, h - 1, 3): A[y0 + y, x0:x0 + w:2] = T[2]                              # すその たるみ
cyl('pants', 32, 32, C['pants'], detail=pants_d)
cyl('arm', 16, 20, C['skin'], ends=(0, 0))
def cuff_d(x0, y0, w, h, T):
    A[y0 + 1, x0:x0 + w] = T[4]
    for x in range(2, w, 6): px(x0 + x, y0 + h // 2, rgb(C['brass']))                           # びょう
cyl('cuff', 24, 10, C['cuff'], detail=cuff_d)
def glove_d(x0, y0, w, h, T):
    for x in range(3, w, 4): A[y0 + h // 2:y0 + h - 1, x0 + x] = T[1]                           # 指の さかい
cyl('glove', 24, 14, C['glove'], detail=glove_d)
def boot_d(x0, y0, w, h, T):
    for x in range(1, w, 7): A[y0 + 2:y0 + h - 2, x0 + x] = T[2]
cyl('boot', 32, 18, C['boot'], detail=boot_d)
cyl('bootcuff', 32, 10, C['boot'], detail=lambda x0, y0, w, h, T: A.__setitem__((slice(y0 + 1, y0 + 2), slice(x0, x0 + w)), T[4]))
cyl('foot', 24, 12, C['boot'])
cyl('sole', 16, 6, C['belt'])
def belt_d(x0, y0, w, h, T):
    for x in range(3, w, 6): px(x0 + x, y0 + h // 2, T[1])
    c = x0 + w // 2; S = tones(C['steel']); A[y0:y0 + h, c - 3:c + 3] = S[3]; A[y0 + 1:y0 + h - 1, c - 2:c + 2] = T[1]; A[y0:y0 + h, c - 3] = S[4]
cyl('belt', 48, 8, C['belt'], detail=belt_d)
def scarf_d(x0, y0, w, h, T):
    for x in range(0, w, 4): A[y0 + 1:y0 + h - 1, x0 + x] = T[2]
cyl('scarf', 24, 10, C['scarf'], detail=scarf_d)
cyl('scab', 12, 32, C['scab'], detail=lambda x0, y0, w, h, T: A.__setitem__((slice(y0 + h - 5, y0 + h - 1), slice(x0, x0 + w)), tones(C['brass'])[3]))
cyl('brass', 12, 8, C['brass'])
cyl('grip', 12, 10, C['belt'], detail=lambda x0, y0, w, h, T: [A.__setitem__((y0 + y, slice(x0, x0 + w)), T[4]) for y in range(1, h, 3)])

# =============== 2. 形（6〜10 角の筒と、点を置いた頭。なめらかにしない） ===============
VS, FS, UVS = [], [], []
def add(verts, faces, uvs):
    o = len(VS); VS.extend(verts); FS.extend(tuple(i + o for i in f) for f in faces); UVS.extend(uvs)
def frame(d):
    d = d.normalized(); up = V((0, 0, 1)) if abs(d.z) < .9 else V((0, -1, 0)); u = (up - d * up.dot(d)).normalized(); return d.cross(u), u
def loft(rings, reg, n=8, cap0=True, cap1=True, rot=0.0):
    """rings: [(中心, 半径 x, 半径 y)] を上（はじめ）→下（終わり）へ。k=0 が うしろ、k=n/2 が正面（−y）"""
    vs, fs, uvs, m = [], [], [], len(rings)
    for i, (c, rx, ry) in enumerate(rings):
        a = rings[max(0, i - 1)][0]; b = rings[min(m - 1, i + 1)][0]; d = b - a
        r, u = (V((1, 0, 0)), V((0, -1, 0))) if abs(d.normalized().z) > .7 else frame(d)
        for k in range(n): t = 2 * math.pi * (k + rot) / n + math.pi; vs.append(c + r * (math.sin(t) * rx) + u * (math.cos(t) * ry))
    for i in range(m - 1):
        for k in range(n):
            fs.append((i * n + k, (i + 1) * n + k, (i + 1) * n + (k + 1) % n, i * n + (k + 1) % n))
            v0, v1, u0, u1 = i / (m - 1), (i + 1) / (m - 1), k / n, (k + 1) / n
            uvs.append([R(reg, u0, v0), R(reg, u0, v1), R(reg, u1, v1), R(reg, u1, v0)])
    if cap0: fs.append(tuple(range(n))); uvs.append([R(reg, .5, .02)] * n)
    if cap1: fs.append(tuple((m - 1) * n + k for k in reversed(range(n)))); uvs.append([R(reg, .5, .98)] * n)
    add(vs, fs, uvs)
def mirror_x(fn):
    for sx in (-1, 1): fn(sx)

H = 1.25; HW, HD, HT = .118, .112, .25; CHIN = H - .25 - .06; SH = .84; HIP = .54; KNEE = .3; ANK = .14

# --- 頭：点を手で置く（hero_lp と同じ「ほおが張り、あごが V 字」の形）。正面の面は顔の絵、ほかは肌 ---
ROWS = [(0.00, [(0, -.6)] * 9),
    (0.07, [(0, -.66), (.14, -.64), (.26, -.52), (.36, -.3), (.4, -.05), (.36, .2), (.26, .4), (.13, .5), (0, .52)]),
    (0.16, [(0, -.74), (.24, -.72), (.44, -.6), (.58, -.34), (.62, -.04), (.56, .26), (.4, .5), (.2, .62), (0, .66)]),
    (0.26, [(0, -.82), (.3, -.78), (.58, -.62), (.74, -.35), (.78, 0), (.72, .38), (.52, .66), (.27, .8), (0, .84)]),
    (0.45, [(0, -.9), (.36, -.88), (.78, -.7), (.96, -.36), (1, 0), (.94, .44), (.7, .78), (.36, .95), (0, 1)]),
    (0.62, [(0, -.92), (.36, -.9), (.8, -.72), (.98, -.36), (1.02, .02), (.96, .46), (.72, .82), (.37, .98), (0, 1.03)]),
    (0.80, [(0, -.8), (.32, -.78), (.7, -.62), (.88, -.3), (.92, .04), (.86, .42), (.64, .74), (.33, .9), (0, .94)]),
    (0.94, [(0, -.46), (.2, -.45), (.42, -.36), (.52, -.16), (.55, .04), (.5, .26), (.38, .44), (.2, .54), (0, .56)]),
    (1.00, [(0, .02)] * 9)]
HC0 = V((0, 0, CHIN)); hv, hidx = [], {}
for r, (f, cols) in enumerate(ROWS):
    for c in range(16):
        k = c if c <= 8 else 16 - c; sx = 1 if c <= 8 else -1; x, y = cols[k]; hidx[(r, c)] = len(hv); hv.append(HC0 + V((sx * x * HW, y * HD, f * HT)))
hf, huv = [], []
FX = .82 * HW
for r in range(len(ROWS) - 1):
    for c in range(16):
        q = (hidx[(r, c)], hidx[(r, (c + 1) % 16)], hidx[(r + 1, (c + 1) % 16)], hidx[(r + 1, c)]); hf.append(q)
        if c in (14, 15, 0, 1) and ROWS[r + 1][0] <= .8:
            huv.append([R('face', .5 + hv[i].x / (2 * FX), 1 - (hv[i].z - CHIN) / (.8 * HT)) for i in q])
        else:
            u0, u1 = (.5 + c / 16, .5 + (c + 1) / 16) if c < 8 else ((c - 8) / 16, (c + 1 - 8) / 16)
            v0, v1 = 1 - ROWS[r][0], 1 - ROWS[r + 1][0]
            huv.append([R('headskin', u0, v0), R('headskin', u1, v0), R('headskin', u1, v1), R('headskin', u0, v1)])
add(hv, hf, huv)
mirror_x(lambda sx: loft([(V((sx * HW * 1.0, .015, CHIN + .13)), .006, .014), (V((sx * HW * 1.12, .025, CHIN + .11)), .012, .026), (V((sx * HW * 1.1, .03, CHIN + .085)), .004, .008)], 'headskin', n=5))

# --- かみ：頭より ひと回り大きい殻の すそを ぎざぎざに切り、とがった板の束を重ねる（図の大きな とげ） ---
def hp(a, f, k=1.14):
    i = 0
    while i < len(ROWS) - 2 and ROWS[i + 1][0] < f: i += 1
    f0, c0 = ROWS[i]; f1, c1 = ROWS[i + 1]; t = (f - f0) / (f1 - f0); col = min(7.999, abs(a) / math.pi * 8); j = int(col); s = col - j
    P = lambda cc: (cc[j][0] * (1 - s) + cc[j + 1][0] * s, cc[j][1] * (1 - s) + cc[j + 1][1] * s)
    (x0, y0), (x1, y1) = P(c0), P(c1); return HC0 + V((math.copysign(x0 + (x1 - x0) * t, a) * HW * k, (y0 + (y1 - y0) * t) * HD * k, f * HT))
NC, NR = 32, 4
def rim(a):   # すその高さ。前は まゆの上、横は ほおの下、うしろは えりあし
    d = abs(a) / math.pi; return .74 if d < .13 else .7 - (d - .13) * 1.2 if d < .33 else .46 - (d - .33) * .55 if d < .65 else .28
sv, sf, suv = [], [], []
for c in range(NC + 1):
    a = -math.pi + 2 * math.pi * c / NC; tip = c % 2 == 0; f0 = rim(a) - (.13 if tip else 0) * (1.25 if abs(a) > 1.3 else .8)
    for r in range(NR + 1):
        t = r / NR; f = f0 + (1.0 - f0) * t; k = 1.24 + .1 * (1 - t) ** 2 + (.05 if r == 0 and tip else 0) + .05 * math.sin(t * math.pi)
        sv.append(hp(a + (.15 * (1 - t) ** 1.5 if abs(a) < 1.7 else 0), min(f, .995), k) + V((0, 0, HT * .14 * t * t)))
top = len(sv); sv.append(HC0 + V((0, .01, HT * 1.22)))
for c in range(NC):
    for r in range(NR):
        q = (c * (NR + 1) + r, (c + 1) * (NR + 1) + r, (c + 1) * (NR + 1) + r + 1, c * (NR + 1) + r + 1); sf.append(q)
        suv.append([R('hair', c / NC, 1 - r / NR), R('hair', (c + 1) / NC, 1 - r / NR), R('hair', (c + 1) / NC, 1 - (r + 1) / NR), R('hair', c / NC, 1 - (r + 1) / NR)])
    sf.append((c * (NR + 1) + NR, (c + 1) * (NR + 1) + NR, top)); suv.append([R('hair', c / NC, 0), R('hair', (c + 1) / NC, 0), R('hair', (c + .5) / NC, 0)])
add(sv, sf, suv)
def spike(a, f, length, width, sweep, out=.03, lift=0.0):   # 平たい板の とげ（根もと 2 点、先 1 点の 3 角を 2 段）
    root = hp(a, f, 1.27) + V((0, 0, lift)); n = (root - (HC0 + V((0, 0, HT * .55)))).normalized(); down = (V((0, 0, -1)) * .86 + n * .14).normalized(); side = n.cross(down).normalized()
    m1 = root + down * length * .5 + side * sweep * .4 + n * out; tp = root + down * length + side * sweep + n * out * .6
    vs = [root - side * width, root + side * width, m1 - side * width * .6, m1 + side * width * .6, tp]
    add(vs, [(0, 2, 3, 1), (2, 4, 3)], [[R('lock', 0, 0), R('lock', .2, .5), R('lock', .8, .5), R('lock', 1, 0)], [R('lock', .2, .5), R('lock', .5, 1), R('lock', .8, .5)]])
for a, f, L, w, sw in [(.42, .94, .15, .055, -.05), (.12, .97, .16, .06, -.07), (-.2, .96, .15, .055, -.05), (-.5, .9, .13, .05, -.02)]: spike(a, f, L, w, sw)      # 前がみ（左の分け目から右へ）
for sx in (-1, 1):
    spike(sx * 1.15, .82, .2, .06, sx * .015, .025); spike(sx * 1.6, .78, .19, .065, sx * .02, .03); spike(sx * 2.1, .74, .18, .07, sx * .03, .035)                   # 横と、うしろへ広がる とげ
    spike(sx * 2.6, .72, .19, .07, sx * .02, .035); spike(sx * .8, 1.02, .14, .07, sx * .05, .04, .01)
spike(math.pi, .72, .2, .08, 0, .035)                                                                              # えりあし、あほ毛

# --- 首とスカーフ（図の えりかざりの所。赤い布を首に巻き、前で結んで 2 本たらす） ---
loft([(V((0, .012, CHIN + .03)), .028, .026), (V((0, .01, SH + .02)), .03, .028)], 'arm', n=6, cap0=False)
loft([(V((0, 0, SH + .06)), .055, .05), (V((0, -.004, SH + .03)), .07, .062), (V((0, 0, SH - .01)), .068, .06)], 'scarf', n=10, cap0=False, cap1=False)
loft([(V((0, -.066, SH + .03)), .018, .012), (V((0, -.07, SH + .015)), .02, .013)], 'scarf', n=6)
for sx, L in ((-1, .08), (1, .06)): loft([(V((sx * .006, -.072, SH + .015)), .012, .006), (V((sx * .022, -.078, SH - L)), .016, .006)], 'scarf', n=4, rot=.5)
# --- 胴：シャツ（半そで）と、丈の短いベスト ---
loft([(V((0, 0, SH + .02)), .062, .045), (V((0, 0, SH - .02)), .112, .07), (V((0, -.004, SH - .12)), .108, .074), (V((0, 0, HIP + .06)), .092, .068), (V((0, 0, HIP - .02)), .1, .074)], 'shirt', n=10)
loft([(V((0, 0, SH)), .1, .066), (V((0, 0, SH - .03)), .118, .078), (V((0, -.005, SH - .13)), .115, .08), (V((0, 0, HIP + .1)), .1, .076)], 'vest', n=10)
loft([(V((0, 0, HIP + .045)), .108, .082), (V((0, 0, HIP + .005)), .11, .084)], 'belt', n=12, cap0=False, cap1=False)
# --- うで：半そで → はだかの うで → 大きな そで口 → 大きな手ぶくろ（図のように ひらいて少し曲げた指） ---
def arm(sx):
    s0 = V((sx * .11, 0, SH - .02)); el = V((sx * .16, .005, SH - .18)); wr = V((sx * .2, -.01, SH - .32))
    loft([(s0 + V((sx * .006, 0, .025)), .036, .036), (s0 + V((sx * .016, 0, -.02)), .05, .048), (s0 * .5 + el * .5 + V((sx * .012, 0, 0)), .04, .04)], 'shirt', n=7)
    loft([(s0 * .55 + el * .45, .033, .033), (el, .03, .03), (wr, .028, .028)], 'arm', n=7, cap0=False, cap1=False)
    loft([(el * .45 + wr * .55, .045, .045), (wr + V((0, 0, -.02)), .054, .054)], 'cuff', n=8)
    hd = wr + V((sx * .012, -.012, -.11))
    loft([(wr + V((0, 0, -.015)), .036, .028), (wr * .45 + hd * .55, .048, .032), (hd, .046, .03)], 'glove', n=6, cap0=False)
    loft([(hd, .044, .028), (hd + V((sx * .006, -.02, -.045)), .04, .024), (hd + V((sx * .006, -.05, -.06)), .034, .018)], 'glove', n=6, cap0=False)   # 指（少し曲げる）
    loft([(wr * .3 + hd * .7 + V((-sx * .03, -.02, .01)), .014, .014), (hd + V((-sx * .045, -.04, -.01)), .012, .012)], 'glove', n=5)                 # 親指
mirror_x(arm)
# --- 足：だぶついたズボン → 折り返しの大きなブーツ ---
def leg(sx):
    hp_ = V((sx * .055, 0, HIP + .02)); kn = V((sx * .064, -.005, KNEE)); an = V((sx * .068, 0, ANK + .05))
    loft([(hp_, .06, .058), (hp_ * .5 + kn * .5 + V((sx * .012, 0, 0)), .074, .07), (kn, .066, .064), (kn * .45 + an * .55 + V((sx * .008, 0, 0)), .074, .07), (an, .062, .06)], 'pants', n=8, cap0=False)
    loft([(V((sx * .068, 0, ANK + .1)), .07, .068), (V((sx * .068, 0, ANK + .045)), .072, .07)], 'bootcuff', n=8, cap0=False, cap1=False)
    loft([(V((sx * .068, 0, ANK + .07)), .056, .054), (V((sx * .068, 0, .05)), .052, .052)], 'boot', n=8, cap0=False)
    loft([(V((sx * .068, .045, .065)), .05, .045), (V((sx * .068, -.03, .06)), .056, .05), (V((sx * .07, -.11, .04)), .046, .034), (V((sx * .07, -.14, .03)), .03, .022)], 'foot', n=8)
    loft([(V((sx * .068, .055, .012)), .05, .018), (V((sx * .07, -.145, .012)), .042, .018)], 'sole', n=6)
mirror_x(leg)
# --- こしの剣（左）。さやは ななめに たらし、つかと つばは ベルトの上 ---
loft([(V((.12, -.02, HIP + .02)), .016, .022), (V((.18, .05, HIP - .3)), .018, .026), (V((.19, .06, HIP - .36)), .006, .01)], 'scab', n=6)
loft([(V((.115, -.025, HIP + .045)), .008, .05), (V((.115, -.025, HIP + .062)), .008, .05)], 'brass', n=4, rot=.5)
loft([(V((.11, -.03, HIP + .14)), .012, .012), (V((.115, -.025, HIP + .062)), .013, .013)], 'grip', n=6)
loft([(V((.108, -.031, HIP + .16)), .006, .006), (V((.11, -.03, HIP + .14)), .018, .018)], 'brass', n=6, cap1=False)
loft([(V((.06, -.07, HIP + .03)), .012, .006), (V((.12, -.03, HIP - .02)), .012, .006)], 'belt', n=4, rot=.5)   # さやを つるす ひも

# =============== 3. 1 つのメッシュにして書き出す ===============
me = bpy.data.meshes.new('hero_sheet'); me.from_pydata([tuple(v) for v in VS], [], FS); me.update()
uv = me.uv_layers.new(name='UVMap')
for p in me.polygons:
    for j, li in enumerate(p.loop_indices): uv.data[li].uv = UVS[p.index][j]
for p in me.polygons: p.use_smooth = True
o = bpy.data.objects.new('hero_sheet', me); scene.collection.objects.link(o)
bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
img = bpy.data.images.new('hero_sheet_atlas', AT, AT, alpha=False); img.pixels = np.concatenate([A[::-1], np.ones((AT, AT, 1), np.float32)], 2).ravel(); img.pack()
mt = bpy.data.materials.new('hero_sheet'); mt.use_nodes = True; nt = mt.node_tree; tx = nt.nodes.new('ShaderNodeTexImage'); tx.image = img; tx.interpolation = 'Closest'
nt.links.new(tx.outputs['Color'], nt.nodes['Principled BSDF'].inputs['Base Color']); me.materials.append(mt)
print('TRIS', sum(len(p.vertices) - 2 for p in me.polygons))
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, 'hero-sheet.glb'), export_format='GLB', export_yup=True)
img.filepath_raw = os.path.join(OUT, 'hero-sheet-atlas.png'); img.file_format = 'PNG'; img.save()
print('WROTE hero-sheet', REG and cur)
