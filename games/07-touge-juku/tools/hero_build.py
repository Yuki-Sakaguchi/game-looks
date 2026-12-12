# 峠の宿場町の主人公を、3 面図（ref/hero-sheet.png。画像生成 AI で作った 正面・横・うしろ）から作る。
#   python3 games/07-touge-juku/tools/hero_build.py            → hero.json（部品ごとの 点・UV・面・関節）と hero.png（テクスチャ）
#   python3 games/07-touge-juku/tools/hero_build.py --check    → さらに tools/out/hero-check.png（形を 3 面図に重ねた絵）
#
# 形の作り方（第 17 集の turn_shape.py と同じ考え）:
#   頭・胴・足は、高さごとに「正面の絵の はば」と「横の絵の おくゆき」で 少ない角の輪（超だ円）を置き、上下に つなぐ。
#   腕は 肩・ひじ・手首・指先を むすぶ筒。マントは 背中がわ半分の膜。かばんは 角を落とした箱。
#   部品は 関節で 回せるよう べつべつに出す（昔の 3D ゲーム機の人と同じ「部品を つないだ人」。骨と 重みは 使わない）。
# 色: 面ごとに、正面・左横・右横（横の絵を うらがえして使う）・うしろ のうち、いちばん正面から見えて ほかの部品に かくれていない向きを選び、
#   その絵の 位置を そのまま UV にする（テクスチャは 3 面図の絵そのもの。背景の白は まわりの色で うめる）。
# 単位は 絵の画素（px）。X＝人の左手がわ（正面の絵の右）、Y＝うしろ（前は −）、Z＝上。地面 Z=0。書き出すときに m にする。
import numpy as np, json, math, sys, os
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..')
SRC = os.path.join(ROOT, 'ref', 'hero-sheet.png')
IMG = np.array(Image.open(SRC).convert('RGB')); IH, IW = IMG.shape[:2]
GROUND = 720; CXF, CXB, CXS = 275, 1068, 672      # 地面の行、正面・うしろの 中心の列、横の 体の軸の列
HEIGHT_M = 1.5 / (GROUND - 40)                    # 1 px → m（頭のてっぺんまで 1.5 m）
FG = (255 - IMG.astype(int)).max(-1) > 22          # 背景（白）でない所
VIEWX = {'front': (40, 520), 'side': (560, 820), 'back': (830, 1300)}

def rows_run(view, y, lo, hi):
    """view の絵の y 行で、列 lo〜hi の 前景の かたまり（はじめ, おわり）の一覧"""
    x0, x1 = VIEWX[view]; lo, hi = max(lo, x0), min(hi, x1); row = FG[int(y), lo:hi]; out = []; x = 0
    while x < len(row):
        if row[x]:
            s = x
            while x < len(row) and row[x]: x += 1
            out.append((lo + s, lo + x - 1))
        else: x += 1
    return out
def run_at(view, y, x, lo, hi):
    """x を ふくむ（なければ いちばん近い）かたまり"""
    rs = rows_run(view, y, lo, hi)
    if not rs: return None
    return min(rs, key=lambda r: 0 if r[0] <= x <= r[1] else min(abs(x - r[0]), abs(x - r[1])))
def interp(tab, z):
    tab = sorted(tab)
    if z <= tab[0][0]: return tab[0][1]
    for (z0, v0), (z1, v1) in zip(tab, tab[1:]):
        if z <= z1: return v0 + (v1 - v0) * (z - z0) / (z1 - z0)
    return tab[-1][1]

PARTS = {}   # 名前 → {'v': [...], 'f': [...], 'parent', 'pivot', 'tex': 'project' か 写す箱}
def part(name, parent, pivot, tex='project'):
    PARTS[name] = dict(v=[], f=[], parent=parent, pivot=pivot, tex=tex); return PARTS[name]
def sup(c, p): return math.copysign(abs(c) ** (2 / p), c)
def ring(cx, cy, z, rxl, rxr, ryf, ryb, n, p=2.3, rot=.5):
    pts = []
    for k in range(n):
        t = 2 * math.pi * (k + rot) / n; s, c = math.sin(t), math.cos(t)
        pts.append((cx + (rxr if s >= 0 else rxl) * sup(s, p), cy - (ryf if c >= 0 else ryb) * sup(c, p), z))
    return pts
def loft(P, rings, closed=True, cap0=True, cap1=True):
    o = len(P['v']); n = len(rings[0])
    for r in rings: P['v'].extend(r)
    m = len(rings); kk = n if closed else n - 1
    for i in range(m - 1):
        for k in range(kk):
            a, b = o + i * n + k, o + i * n + (k + 1) % n; c, d = o + (i + 1) * n + (k + 1) % n, o + (i + 1) * n + k
            P['f'] += [[a, b, c], [a, c, d]]
    def cap(base):
        cx = np.mean([P['v'][base + k] for k in range(n)], 0); ci = len(P['v']); P['v'].append(tuple(cx))
        for k in range(n): P['f'].append([base + k, base + (k + 1) % n, ci])
    if closed and cap0: cap(o)
    if closed and cap1: cap(o + (m - 1) * n)

# ---- 頭（かみごと）: 正面・横の かたまりで 輪。顔は 前へ、かみは うしろへ ふくらむ ----
def body_rings(zs, fspec, sspec, n, p=2.3):
    """fspec(y) → (左はし, 右はし)（正面の絵の列）、sspec(y) → (前はし, うしろはし)（横の絵の列）。人の左右で 対称にする"""
    rings = []
    for y in zs:
        a, b = fspec(y); f, bk = sspec(y); hw = max(CXF - a, b - CXF)
        rings.append(ring(0, 0, GROUND - y, hw, hw, CXS - f, bk - CXS, n, p))
    return rings
def front_span(y, lo, hi):
    r = run_at('front', y, CXF, lo, hi); return r if r else (CXF - 4, CXF + 4)
def side_span(y, lo, hi, x=CXS):
    r = run_at('side', y, x, lo, hi); return r if r else (CXS - 4, CXS + 4)
def half_left(y, lo):   # 正面の絵の 左半分（人の右がわ）だけで はばを はかる（左は かばんが かさなるので）
    r = run_at('front', y, CXF, lo, CXF + 1); return (r[0], 2 * CXF - r[0]) if r else (CXF - 4, CXF + 4)

head = part('head', 'torso', (0, 8, GROUND - 210))
zs = [44, 52, 62, 76, 92, 110, 130, 150, 170, 186, 196, 204]   # 204 は あご（その下は えりの はばを 拾うので 使わない）
loft(head, body_rings(zs, lambda y: front_span(y, 170, 380), lambda y: side_span(y, 590, 770, 680), 10, 2.4))
loft(head, [ring(0, 14, GROUND - y, 21, 21, 20, 20, 8) for y in (192, 214, 232)])   # 首（はだの色。えりに うまる）

# ---- 胴: 肩かけ（ずきん つき）から チュニックの すそまで。肩かけより下は はばを チュニックに 限る ----
torso = part('torso', 'root', (0, 0, GROUND - 497))
TUNIC_LO = lambda y: 140 if y < 288 else 196
zs = [216, 222, 230, 242, 260, 276, 288, 294, 310, 340, 380, 410, 440, 470, 497]   # 上は えり（216 より上は あごの下の はだを 拾う）
def torso_side(y):
    f, b = side_span(y, 595, 800, 640)
    if y > 292: b = min(b, 722)        # 肩かけより下の うしろは 体（マントは べつの膜）
    return f, b
loft(torso, body_rings(zs, lambda y: half_left(y, TUNIC_LO(y)), torso_side, 10, 2.2))

# ---- マント: 背中がわ 半分の膜（両面）。はばは うしろの絵、うしろへの ふくらみは 横の絵 ----
cape = part('cape', 'torso', (0, 0, GROUND - 290))
zs = [290, 320, 360, 400, 440, 480, 520, 553]
def cape_hw(y):
    r = run_at('back', y, CXB, 900, 1240)
    a = r[0] if r else CXB - 90
    # 腕が かさなる行は 表で決める
    return min(CXB - a, interp([(290, 100), (330, 104), (400, 112), (480, 122), (553, 128)], y))
def cape_back(y):
    rs = [r for r in rows_run('side', y, 700, 810) if r[1] > 722]
    return (max(r[1] for r in rs) if rs else 760) - CXS
rings = []
for y in zs:
    hw = cape_hw(y); bk = cape_back(y); m = 9; pts = []
    for k in range(m):
        t = math.radians(-102 + 204 * k / (m - 1)); s, c = math.sin(t), math.cos(t)
        pts.append((hw * sup(s, 2.2), (bk if c >= 0 else 18) * sup(c, 2.2) + 4, GROUND - y))
    rings.append(pts)
loft(cape, rings, closed=False)

# ---- 足: もも〜ひざ と すね〜ブーツ。正面は それぞれの かたまり、横は 両足が かさなった かたまり ----
def leg_rings(sign, zs, n=8):
    rings = []
    for y in zs:
        yy = max(y, 560)                                   # マントの すそより上は マントと くっつくので 560 の はばを使う
        lo, hi = (150, CXF - 1) if sign < 0 else (CXF + 1, 400)
        r = run_at('front', yy, CXF + sign * 50, lo, hi) or (CXF - 75, CXF - 25)
        cxl = (r[0] + r[1]) / 2 - CXF if sign < 0 else (r[0] + r[1]) / 2 - CXF; hw = (r[1] - r[0]) / 2
        f, b = side_span(y, 595, 735, 675)
        rings.append(ring(cxl, 0, GROUND - y, hw, hw, CXS - f, b - CXS, n, 2.4))
    return rings
for sign, nm in ((-1, 'R'), (1, 'L')):
    th = part('thigh' + nm, 'root', (sign * 48, 4, GROUND - 497))
    loft(th, leg_rings(sign, [492, 520, 560, 598]))
    sh = part('shin' + nm, 'thigh' + nm, (sign * 52, 4, GROUND - 598))
    loft(sh, leg_rings(sign, [592, 612, 628, 650, 676, 694, 708, 719]))

# ---- 腕: 肩・ひじ・手首・指先を むすぶ筒。太さは 正面の絵を 軸に直角に はかる ----
ARM = {'R': [(188, 288), (150, 345), (120, 405), (92, 470)]}
ARM['L'] = [(2 * CXF - x, y) for x, y in ARM['R']]
ARM_DEPTH_Y = 8
ARM_Y = [22, 14, 0, -12]   # 肩・ひじ・手首・指先の 前後（横の絵で はかった。下へ行くほど 前）
def width_perp(p, d, lim):
    """正面の絵で 点 p から 軸 d に直角に 前景が つづく はば（左右の 合計の半分）"""
    nx, ny = -d[1], d[0]; tot = 0
    for sgn in (1, -1):
        k = 0
        while k < lim and 0 <= int(p[1] + sgn * ny * k) < IH and FG[int(p[1] + sgn * ny * k), int(p[0] + sgn * nx * k)]: k += 1
        tot += k
    return tot / 2
def arm_tube(P, pts, rclamp, n=8, yoffs=None, flat=1.0):
    A = [np.array(q, float) for q in pts]; rings = []; yoffs = yoffs or [ARM_DEPTH_Y] * len(pts)
    for i, c in enumerate(A):
        d = A[min(i + 1, len(A) - 1)] - A[max(i - 1, 0)]; d /= np.linalg.norm(d)
        r = min(width_perp(c, d, 60), rclamp[i]); X = c[0] - CXF; Z = GROUND - c[1]
        dx, dz = d[0], -d[1]; sx, sz = dz, -dx                   # 軸に直角（X Z 面の中）
        rings.append([(X + sx * r * math.cos(t), yoffs[i] + r * flat * math.sin(t), Z + sz * r * math.cos(t))
                      for t in (2 * math.pi * (k + .5) / n for k in range(n))])
    loft(P, rings)
def seg(a, b, ts): return [(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t) for t in ts]
def segy(a, b, ts): return [a + (b - a) * t for t in ts]
for nm in ('R', 'L'):
    S, E, W, H = ARM[nm]; sg = -1 if nm == 'R' else 1
    YS, YE, YW, YH = ARM_Y
    ua = part('upper' + nm, 'torso', (S[0] - CXF, YS, GROUND - S[1]))
    t = [0, .35, .7, 1.05]; arm_tube(ua, seg(S, E, t), [26, 26, 24, 22], yoffs=segy(YS, YE, t))
    fa = part('fore' + nm, 'upper' + nm, (E[0] - CXF, YE, GROUND - E[1]))
    t = [-.05, .12, .3, .55, .85, 1.0]; arm_tube(fa, seg(E, W, t), [20, 20, 34, 36, 34, 30], yoffs=segy(YE, YW, t))
    hd = part('hand' + nm, 'fore' + nm, (W[0] - CXF, YW, GROUND - W[1]))
    t = [0, .3, .65, 1.0]; arm_tube(hd, seg(W, H, t), [28, 30, 26, 16], n=6, flat=.6, yoffs=segy(YW, YH, t))

# ---- かばん: 角を落とした箱。前・横・うしろの面は 絵の かばんの箱を そのまま写す ----
bag = part('bag', 'torso', (0, 0, GROUND - 400), tex={'front': (330, 375, 405, 476), 'side': (690, 375, 776, 470), 'back': (935, 366, 1040, 476)})
bx0, bx1, by0, by1, bz0, bz1, bv = 62, 136, -14, 100, GROUND - 476, GROUND - 372, 7
rings = []
for z, sh in ((bz0, bv), (bz0 + bv, 0), (bz1 - bv, 0), (bz1, bv)):
    rings.append([(bx0 + sh, by0, z), (bx1 - sh, by0, z), (bx1, by0 + sh, z), (bx1, by1 - sh, z), (bx1 - sh, by1, z), (bx0 + sh, by1, z), (bx0, by1 - sh, z), (bx0, by0 + sh, z)])
loft(bag, rings)
bag['center'] = ((bx0 + bx1) / 2, (by0 + by1) / 2, (bz0 + bz1) / 2)

# ---- 面の向きを外にそろえる（部品の中心から 外へ）----
for P in PARTS.values():
    V = np.array(P['v'], float); c = V.mean(0); cl = P is cape
    for f in P['f']:
        a, b, cc = V[f]; n = np.cross(b - a, cc - a); m = (a + b + cc) / 3
        ref = (m - np.array([0, -60, m[2]])) if cl else (m - c)
        if np.dot(n, ref) < 0: f[1], f[2] = f[2], f[1]

# マントの裏: 表の面を 裏返して 足す（裏は 正面の絵の 暗い所から 色を取る。両面の材質は 使わない）
cape['f'] += [[f[0], f[2], f[1]] for f in list(cape['f'])]

# ---- 見える向きを調べる（向きごとの Z バッファ）----
VIEWS = {   # 名前: (絵, 絵の上の x を 求める式, 人から カメラへの向き（面の法線と くらべる）, 奥行き（大きいほど手前）)
    'front': ('front', lambda X, Y: CXF + X, np.array([0, -1, 0]), lambda X, Y: -Y),
    'back': ('back', lambda X, Y: CXB - X, np.array([0, 1, 0]), lambda X, Y: Y),
    'left': ('side', lambda X, Y: CXS + Y, np.array([1, 0, 0]), lambda X, Y: X),
    'right': ('side', lambda X, Y: CXS + Y, np.array([-1, 0, 0]), lambda X, Y: -X),
}
ALL = [(nm, i) for nm, P in PARTS.items() for i in range(len(P['f']))]
def world(P):   # 部品の点（ここでは まだ 動かしていないので そのまま）
    return np.array(P['v'], float)
ZB, ZD = {}, {}
for vn, (_, fx, _, dep) in VIEWS.items():
    zb = np.full((IH, IW), -1e9); owner = np.full((IH, IW), -1, np.int64)
    for gi, (nm, fi) in enumerate(ALL):
        P = PARTS[nm]; V = world(P)[P['f'][fi]]
        xs = np.array([fx(v[0], v[1]) for v in V]); ys = GROUND - V[:, 2]; ds = np.array([dep(v[0], v[1]) for v in V])
        x0, x1 = int(max(0, xs.min())), int(min(IW - 1, xs.max()) + 1); y0, y1 = int(max(0, ys.min())), int(min(IH - 1, ys.max()) + 1)
        if x1 <= x0 or y1 <= y0: continue
        gx, gy = np.meshgrid(np.arange(x0, x1) + .5, np.arange(y0, y1) + .5)
        (ax, ay), (bx_, by_), (cx_, cy_) = zip(xs, ys)
        den = (by_ - cy_) * (ax - cx_) + (cx_ - bx_) * (ay - cy_)
        if abs(den) < 1e-9: continue
        w0 = ((by_ - cy_) * (gx - cx_) + (cx_ - bx_) * (gy - cy_)) / den; w1 = ((cy_ - ay) * (gx - cx_) + (ax - cx_) * (gy - cy_)) / den; w2 = 1 - w0 - w1
        inside = (w0 >= -.01) & (w1 >= -.01) & (w2 >= -.01); d = w0 * ds[0] + w1 * ds[1] + w2 * ds[2]
        sub = zb[y0:y1, x0:x1]; so = owner[y0:y1, x0:x1]; upd = inside & (d > sub); sub[upd] = d[upd]; so[upd] = gi
    ZB[vn] = owner; ZD[vn] = zb
BAG_RECT = {'front': (328, 372, 408, 478), 'left': (688, 372, 778, 472), 'right': (688, 372, 778, 472), 'back': (932, 362, 1042, 478)}   # かばん以外の部品は、この所の絵を 使わない

# ---- テクスチャ: 3 面図の絵。背景の白は まわりの前景の色で うめる（ふちに 白が にじまないように）----
tex = IMG.astype(np.float32).copy()
pale = Image.fromarray(((255 - IMG.astype(int)).max(-1) <= 40).astype(np.uint8) * 255).copy()   # 白っぽい所（copy しないと 塗りつぶしが 効かない）
ImageDraw.floodfill(pale, (0, 0), 128); bgm = np.array(pale) == 128                        # そのうち 外の白と つながった所だけが 背景（白目は 残る）
for _ in range(2): bgm = bgm | np.roll(bgm, 1, 0) | np.roll(bgm, -1, 0) | np.roll(bgm, 1, 1) | np.roll(bgm, -1, 1)   # ふちの にじみも 背景に
known = ~bgm
for _ in range(400):
    if known.all(): break
    acc = np.zeros_like(tex); cnt = np.zeros(known.shape, np.float32)
    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, -1), (1, -1), (-1, 1)):
        sk = np.roll(np.roll(known, dy, 0), dx, 1); st = np.roll(np.roll(tex, dy, 0), dx, 1)
        acc += st * sk[..., None]; cnt += sk
    grow = (~known) & (cnt > 0); tex[grow] = acc[grow] / cnt[grow][:, None]; known |= grow
SWATCH = []   # ほぼ横向きの面の 1 色（テクスチャの下に 8×8 の色見本として足す）
def swatch(view_fx_pts):
    """絵の上の 三角形（xs, ys）の中の いくつかの点の 平均の色を 色見本にして、その まん中の位置を返す"""
    xs, ys = view_fx_pts; cols = []
    for w0, w1 in ((1/3, 1/3), (.6, .2), (.2, .6), (.2, .2), (.45, .45), (.1, .45), (.45, .1)):
        x = xs[0] * w0 + xs[1] * w1 + xs[2] * (1 - w0 - w1); y = ys[0] * w0 + ys[1] * w1 + ys[2] * (1 - w0 - w1)
        cols.append(tex[min(IH - 1, max(0, int(y))), min(IW - 1, max(0, int(x)))])
    SWATCH.append(np.mean(cols, 0)); i = len(SWATCH) - 1; per = IW // 8
    return 4 + 8 * (i % per), IH + 4 + 8 * (i // per)
uv_out = {}; dbg = {}
VIEW_W = {'front': 1.35, 'back': 1.1, 'left': 1.0, 'right': .7}   # 正面の絵を いちばん 信じる
for gi, (nm, fi) in enumerate(ALL):
    P = PARTS[nm]; V = world(P)[P['f'][fi]]; n = np.cross(V[1] - V[0], V[2] - V[0]); n /= (np.linalg.norm(n) + 1e-9)
    best = None
    for vn, (_, fx, vd, _) in VIEWS.items():
        cos = float(np.dot(n, vd))       # 面が その向きの カメラを向く度合い（vd は 人から カメラへの向き）
        if cos <= .02: continue
        xs = [fx(v[0], v[1]) for v in V]; ys = [GROUND - v[2] for v in V]; pts = list(zip(xs, ys)) + [(np.mean(xs), np.mean(ys))]
        if vn == 'right':   # 右横は 横の絵を うらがえして使う。左右を入れかえた面が 左横の絵で 見えているか（奥行きで くらべる）
            vis = sum(1 for (x, y), v in zip(pts, list(V) + [V.mean(0)]) if 0 <= int(y) < IH and 0 <= int(x) < IW and -v[0] >= ZD['left'][int(y), int(x)] - 3) / len(pts)
        else:
            vis = sum(1 for x, y in pts if 0 <= int(y) < IH and 0 <= int(x) < IW and ZB[vn][int(y), int(x)] == gi) / len(pts)
        br = BAG_RECT[vn]; inbag = sum(1 for x, y in pts if br[0] <= x <= br[2] and br[1] <= y <= br[3]) / len(pts)
        if nm != 'bag' and (vn == 'right' or vis < .5): vis = vis * (1 - inbag)
        k_bag = .25 if nm != 'bag' and inbag > .3 else 1
        if nm == 'bag': vis = 1.0
        sc = max(cos * k_bag, 0) ** 1.5 * (.1 + vis) * VIEW_W[vn]
        if best is None or sc > best[0]: best = (sc, vn, xs, ys, cos, inbag)
    if best is None:   # どの向きからも 裏（ほぼ ない）
        vn = 'front'; xs = [CXF + v[0] for v in V]; ys = [GROUND - v[2] for v in V]; best = (0, vn, xs, ys, 0, 0)
    _, vn, xs, ys, cos, inbag = best
    if nm != 'bag' and inbag > .3:   # 絵では かばんが 前にある所: かばんの すぐ外（前は 左、横と うしろは 右）の色 1 色にする
        br = BAG_RECT[vn]; my = min(max(float(np.mean(ys)), br[1] + 4), br[3] - 4); mx = br[0] - 6 if vn == 'front' else br[2] + 8; xs = [mx] * 3; ys = [my] * 3
    elif cos < .3 and not isinstance(P['tex'], dict):   # ほぼ横向きの面は、絵を 引きのばさず 1 色にする
        mx, my = swatch((xs, ys)); xs = [mx] * 3; ys = [my] * 3   # 絵の上の 細い三角形の中の 平均の色
    dbg[(nm, fi)] = ['front', 'back', 'left', 'right'].index(vn) + (4 if cos < .3 else 0)
    if isinstance(P['tex'], dict):   # かばん: 面の向きで 前・横・うしろ を決め、絵の かばんの箱へ 写す（上と下の面は 前の絵の 上のはし／下のはし）
        ax = int(np.argmax(np.abs(n))); view = 'side' if ax == 0 else ('front' if n[1] < 0 else 'back') if ax == 1 else 'front'
        dbg[(nm, fi)] = {'side': 2, 'front': 0, 'back': 1}[view]; bx = P['tex'][view]; c = P['center']; lo = np.array(P['v']).min(0); hi = np.array(P['v']).max(0)
        if view == 'side': u = [(v[1] - lo[1]) / (hi[1] - lo[1]) for v in V]
        elif view == 'front': u = [(v[0] - lo[0]) / (hi[0] - lo[0]) for v in V]
        else: u = [1 - (v[0] - lo[0]) / (hi[0] - lo[0]) for v in V]
        w = [(hi[2] - v[2]) / (hi[2] - lo[2]) for v in V]
        if ax == 2: w = [.04 if n[2] > 0 else .96] * 3
        xs = [bx[0] + (bx[2] - bx[0]) * a for a in u]; ys = [bx[1] + (bx[3] - bx[1]) * b for b in w]
    uv_out[(nm, fi)] = list(zip(xs, ys))

# 色見本を テクスチャの下に足して 書き出す。UV は 0〜1 に
per = IW // 8; TH = IH + 8 * ((len(SWATCH) + per - 1) // per)
full = np.zeros((TH, IW, 3), np.float32); full[:IH] = tex
for i, c in enumerate(SWATCH): full[IH + 8 * (i // per): IH + 8 * (i // per) + 8, 8 * (i % per): 8 * (i % per) + 8] = c
Image.fromarray(full.clip(0, 255).astype(np.uint8)).save(os.path.join(ROOT, 'hero.png'))
for k_, v_ in uv_out.items(): uv_out[k_] = [(x / IW, 1 - y / TH) for x, y in v_]


# ---- 書き出し: 部品ごとに 関節（pivot）からの 位置。three.js の向き（x＝人の左、y＝上、z＝前）・m ----
def to3(p): return [round(p[0] * HEIGHT_M, 4), round(p[2] * HEIGHT_M, 4), round(-p[1] * HEIGHT_M, 4)]
ROOT_PIVOT = (0, 0, GROUND - 497)   # 腰
out = {'texture': 'hero.png', 'parts': []}; tris = 0
for nm, P in PARTS.items():
    piv = np.array(P['pivot'], float); pos, uv = [], []
    for fi, f in enumerate(P['f']):
        for k, vi in enumerate(f):
            pos += to3(np.array(P['v'][vi]) - piv); uv += [round(c, 5) for c in uv_out[(nm, fi)][k]]
    pp = PARTS[P['parent']]['pivot'] if P['parent'] in PARTS else ROOT_PIVOT
    out['parts'].append({'name': nm, 'parent': P['parent'], 'at': to3(np.array(P['pivot'], float) - np.array(pp, float)), 'pos': pos, 'uv': uv, 'view': [dbg[(nm, fi)] for fi in range(len(P['f']))]})
    tris += len(P['f'])
out['root'] = to3(ROOT_PIVOT); out['tris'] = tris
out['sheet'] = dict(src='ref/hero-sheet.png', W=IW, H=IH, CXF=CXF, CXS=CXS, CXB=CXB, GROUND=GROUND, s=HEIGHT_M)
json.dump(out, open(os.path.join(ROOT, 'hero.json'), 'w'), separators=(',', ':'))
print('三角形', tris, '部品', len(PARTS))

if '--check' in sys.argv:   # 形を 3 面図に重ねた絵（正面・横・うしろ の 面の線）
    im = Image.fromarray(IMG).convert('RGB'); d = ImageDraw.Draw(im)
    for nm, P in PARTS.items():
        V = np.array(P['v'])
        for f in P['f']:
            for vn, col in (('front', (255, 0, 0)), ('left', (0, 0, 255)), ('back', (0, 160, 0))):
                fx = VIEWS[vn][1]; pts = [(fx(V[i][0], V[i][1]), GROUND - V[i][2]) for i in f]; d.polygon(pts, outline=col)
    os.makedirs(os.path.join(ROOT, '..', '..', 'tools', 'out'), exist_ok=True)
    im.save(os.path.join(ROOT, '..', '..', 'tools', 'out', 'hero-check.png'))
