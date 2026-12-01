# 3 面図（正面・横・うしろ を 1 枚に ならべた絵）から、人の形（部品ごとの少ない面）を作る ─ 3 段の 1 段め
#
#   python3 game-looks-17/blender/turn_shape.py <3 面図の絵> [作業フォルダ]
#   python3 game-looks-17/blender/turn_paint.py <3 面図の絵> [作業フォルダ]
#   blender -b --factory-startup --python game-looks-17/blender/turn_glb.py -- [作業フォルダ] game-looks-17/models/hero-turn.glb
#
#   作業フォルダの既定は game-looks-17/blender/work/（.gitignore 済み。3 面図の絵も ここに置き、リポジトリには入れない）。
#   この段の出力: masks.npz（3 つの絵の りんかく）・parts.json（部品の形）・check.png（形を絵に重ねた物。赤＝はみ出し、青＝たりない）
#
# 形の作り方: 部品（頭・かみ・胴・腕・足・ブーツ・剣…）ごとに、高さ Z ごとの 輪（超だ円）を、
#   正面の絵の はば と 横の絵の おくゆき に合わせて置き、上下に つなぐ。色は 2 段め（turn_paint.py）で 絵を うつす。
# 単位は 絵の画素（px）。X＝正面の絵の右＝人の左手がわ、Y＝うしろ（前は −）、Z＝上。地面 Z=0。
# 絵の中の位置（正面の中心 x=246、うしろ 1025.5、横 650、地面 y=781）や 部品の表は、持ち主の 3 面図（主人公）に合わせて はかった物。
import numpy as np, json, math, sys, os
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
GROUND = 781; CXF, CXB, CXS = 246, 1025.5, 650
BG = 146                                                   # 絵の 背景の灰色
VIEWS = (('front', (0, 500)), ('side', (500, 800)), ('back', (800, 1264)))
MF = MS = MB = None

def biggest(mask):
    """つながった かたまり（上下左右）のうち いちばん大きい物"""
    lab = np.zeros(mask.shape, np.int32); best = None; cur = 0; h, w = mask.shape
    for y0, x0 in zip(*np.nonzero(mask)):
        if lab[y0, x0]: continue
        cur += 1; lab[y0, x0] = cur; st = [(y0, x0)]; n = 0
        while st:
            y, x = st.pop(); n += 1
            for yy, xx in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
                if 0 <= yy < h and 0 <= xx < w and mask[yy, xx] and not lab[yy, xx]: lab[yy, xx] = cur; st.append((yy, xx))
        if best is None or n > best[1]: best = (cur, n)
    return lab == best[0]
def fill_holes(m):
    im = Image.fromarray((m * 255).astype(np.uint8)).copy(); ImageDraw.floodfill(im, (0, 0), 128); return np.array(im) != 128
def make_masks(img):
    """背景の灰色と ちがう所 → 3 つの絵ごとに いちばん大きい かたまり → 穴をうめる。地面の線（y≥781）は 入れない"""
    fg = np.abs(img.astype(np.int16) - BG).max(-1) > 14; fg[GROUND:] = False; out = {}
    for name, (x0, x1) in VIEWS:
        m = np.zeros_like(fg); m[:, x0:x1] = fill_holes(np.pad(biggest(fg[:, x0:x1]), 1))[1:-1, 1:-1]; out[name] = m
    return out

def runs(row, lo, hi, off):
    out = []; x = lo
    while x < hi:
        if row[x]:
            s = x
            while x < hi and row[x]: x += 1
            out.append((s - off, x - 1 - off))
        else: x += 1
    return out
def frun(Z, lo=-300, hi=300):
    y = int(round(GROUND - Z)); return runs(MF[y], int(CXF + lo), int(CXF + hi), CXF) if 0 <= y < MF.shape[0] else []
def srun(Z, lo=-140, hi=140):
    y = int(round(GROUND - Z)); return runs(MS[y], int(CXS + lo), int(CXS + hi), CXS) if 0 <= y < MS.shape[0] else []
def pick(rs, g):   # g に いちばん近い（ふくむ）run
    if not rs: return None
    return min(rs, key=lambda r: 0 if r[0] <= g <= r[1] else min(abs(g - r[0]), abs(g - r[1])))
def ext(rs):
    return (min(r[0] for r in rs), max(r[1] for r in rs)) if rs else None
def interp(tab, z):   # tab: [(z, v), ...] を z で直線補間
    tab = sorted(tab)
    if z <= tab[0][0]: return tab[0][1]
    for (z0, v0), (z1, v1) in zip(tab, tab[1:]):
        if z <= z1: return v0 + (v1 - v0) * (z - z0) / (z1 - z0)
    return tab[-1][1]

V, F, P = [], [], []   # 頂点、面（頂点番号の組）、面の部品名
def add_part(name, verts, faces):
    o = len(V); V.extend([list(map(float, v)) for v in verts]); F.extend([[i + o for i in f] for f in faces]); P.extend([name] * len(faces))

def sup(c, p):   # 超だ円の 1 成分
    return math.copysign(abs(c) ** (2 / p), c)
def ring_pts(cx, cy, z, rxl, rxr, ryf, ryb, n, pf=2.0, pb=2.0, rot=0.0):
    pts = []
    for k in range(n):
        t = 2 * math.pi * (k + rot) / n; s, c = math.sin(t), math.cos(t); p = pf if c >= 0 else pb
        pts.append((cx + (rxr if s >= 0 else rxl) * sup(s, p), cy - (ryf if c >= 0 else ryb) * sup(c, p), z))
    return pts
def loft(rings, n, cap0=True, cap1=True):
    """rings: ring_pts のリスト（上から下でも下から上でもよい）。面は外向きに なるよう あとで そろえる"""
    vs, fs = [], []
    for r in rings: vs.extend(r)
    m = len(rings)
    for i in range(m - 1):
        for k in range(n): fs.append([i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k])
    if cap0: fs.append(list(reversed(range(n))))
    if cap1: fs.append([(m - 1) * n + k for k in range(n)])
    return vs, fs
def tube(axis_pts, radii, n, cap0=True, cap1=True, up=(0, 0, 1), side=(1, 0, 0)):
    """軸の点列にそった筒。radii: [(rx, ry)]（rx は side の向き、ry は それと直角）"""
    A = [np.array(p, float) for p in axis_pts]; rings = []
    for i, c in enumerate(A):
        d = A[min(i + 1, len(A) - 1)] - A[max(i - 1, 0)]; d /= np.linalg.norm(d)
        s = np.array(side, float); s = s - d * s.dot(d)
        if np.linalg.norm(s) < 1e-3: s = np.array(up, float) - d * np.dot(up, d)
        s /= np.linalg.norm(s); u = np.cross(d, s); rx, ry = radii[i]
        rings.append([tuple(c + s * rx * math.sin(2 * math.pi * k / n) - u * ry * math.cos(2 * math.pi * k / n)) for k in range(n)])
    return loft(rings, n, cap0, cap1)

# =============== 頭（顔の芯） ===============
FACE_W = [(519, 2), (522, 8), (524, 14), (528, 21), (532, 27), (536, 32), (540, 37), (544, 43), (552, 47), (560, 50), (572, 52), (590, 55), (610, 56), (630, 56), (655, 52), (675, 45), (692, 32), (704, 12)]
FACE_YF = [(519, -32), (522, -44), (528, -54), (536, -59), (540, -62), (548, -66), (556, -68), (564, -73), (570, -70), (584, -65), (600, -70), (612, -71), (630, -69), (650, -63), (672, -52), (690, -36), (704, -14)]
FACE_YB = [(519, 0), (528, 18), (545, 38), (560, 52), (590, 60), (640, 62), (668, 54), (688, 38), (704, 12)]
def head():
    zs = list(range(519, 706, 6)) + [705]; rings = []
    for z in zs:
        w = interp(FACE_W, z); yf = interp(FACE_YF, z); yb = interp(FACE_YB, z); cy = (yf + yb) / 2
        rings.append(ring_pts(0, cy, z, w, w, cy - yf, yb - cy, 16, pf=2.7, pb=2.1))
    add_part('head', *loft(rings, 16))
# =============== かみ（頭より大きい殻。あとで「かみの色でない面」を消す） ===============
def hair():
    rings = []; zs = list(range(503, 726, 7))
    for z in zs:
        fx = ext([r for r in frun(z, -150, 150)]); sy = ext([r for r in srun(z, -130, 135)])
        # 上下 3 px の中で いちばん外がわ（とげの先を ふくむ）
        for dz in (-3, 3):
            a = ext(frun(z + dz, -150, 150)); b = ext(srun(z + dz, -130, 135))
            if a and fx: fx = (min(fx[0], a[0]), max(fx[1], a[1]))
            if b and sy: sy = (min(sy[0], b[0]), max(sy[1], b[1]))
        if not fx or not sy: continue
        cx = (fx[0] + fx[1]) / 2; cy = (sy[0] + sy[1]) / 2; rx = (fx[1] - fx[0]) / 2 + 2; ry = (sy[1] - sy[0]) / 2 + 2
        rings.append(ring_pts(cx, cy, z, rx, rx, ry, ry, 28, pf=2.4, pb=2.4))
    add_part('hair', *loft(rings, 28, cap0=False, cap1=True))
# =============== 首 ===============
def neck():
    rings = [ring_pts(0, 12, z, 27, 27, 25, 25, 10) for z in (470, 500, 530)]
    add_part('neck', *loft(rings, 10))

# =============== 胴（シャツとベスト。はばは 右手がわ（腕の無い がわ）の りんかくから） ===============
TORSO_W = [(268, 77), (281, 74), (293, 73), (305, 70), (317, 68), (329, 65), (341, 59), (353, 57), (365, 55), (377, 52), (389, 50), (401, 52), (413, 51), (425, 57), (440, 60), (455, 62), (470, 63), (485, 62), (497, 58), (503, 46), (507, 30)]
TORSO_YF = [(268, -52), (285, -54), (300, -56), (320, -56), (335, -55), (350, -54), (370, -52), (400, -52), (415, -52), (430, -55), (445, -54), (460, -50), (475, -48), (485, -42), (491, -36), (497, -30), (503, -27), (507, -20)]
TORSO_YB = [(268, 60), (285, 52), (300, 50), (320, 48), (335, 44), (350, 39), (365, 34), (380, 31), (395, 33), (410, 35), (425, 38), (440, 44), (455, 47), (470, 48), (485, 47), (497, 44), (503, 40), (507, 30)]
def torso():
    zs = list(range(268, 500, 9)) + [503, 507]; rings = []
    for z in zs:
        w = interp(TORSO_W, z); yf = interp(TORSO_YF, z); yb = interp(TORSO_YB, z); cy = (yf + yb) / 2
        rings.append(ring_pts(0, cy, z, w, w, cy - yf, yb - cy, 16, pf=2.4, pb=2.4))
    add_part('torso', *loft(rings, 16))
# =============== 腕（水平の輪を Z ごとに。はばは 正面の絵の うでの run、おくゆきは 横の絵から） ===============
ARM_YC = [(266, -12), (290, -12), (320, -8), (345, 0), (365, 5), (386, 8), (400, 12), (440, 14), (470, 13), (500, 12)]
ARM_YH = [(266, 26), (280, 30), (300, 32), (340, 32), (345, 32), (380, 31), (387, 20), (400, 21), (440, 23), (470, 25), (490, 24), (500, 18)]
def arm(sx, name):
    rings = []; zs = list(range(268, 500, 6)) + [500]
    last = None
    for z in zs:
        rs = frun(z)
        # うでの run: 胴より外（sx 側）で いちばん胴に近い（てぶくろの指は外の run もまとめる）
        cand = [r for r in rs if (r[0] < -58 if sx < 0 else r[1] > 58)]
        if z >= 437 or not cand:
            # 胴とつながる高さ：外のへりから 一定の はばで
            if sx < 0: outer = min(r[0] for r in rs)
            else: outer = max(r[1] for r in rs)
            if sx > 0 and z > 452: outer = min(outer, 92 + (z - 452) * -.6)   # 肩当ては べつの部品
            wdt = interp([(437, 48), (470, 46), (500, 34)], z)
            xl, xr = (outer, outer + wdt) if sx < 0 else (outer - wdt, outer)
        else:
            cs = [r for r in cand if (r[1] < -58 if sx < 0 else r[0] > 58)]
            if z < 345:   # てぶくろ：指が べつの run に分かれても まとめる（剣の さやは のぞく）
                cs = [r for r in cs if (r[1] < -118 if sx < 0 else r[0] > 118)] or cs
                xl, xr = min(r[0] for r in cs), max(r[1] for r in cs)
            else:
                r = max(cs, key=lambda q: q[1] - q[0]); xl, xr = r
        cx = (xl + xr) / 2; rx = (xr - xl) / 2 + 1.5; cy = interp(ARM_YC, z); ry = interp(ARM_YH, z)
        rings.append(ring_pts(cx, cy, z, rx, rx, ry, ry, 10, pf=2.2, pb=2.2))
    add_part(name, *loft(rings, 10))
# =============== 足（ズボン）とブーツ ===============
def leg(sx, name):
    rings = []
    for z in list(range(136, 291, 7)):
        rs = [r for r in frun(z, -140, 140) if (r[1] < 10 if sx < 0 else r[0] > -10)]
        rs = [r for r in rs if abs((r[0] + r[1]) / 2) < 120 and r[1] - r[0] > 30]
        if z > 268 or not rs:
            xl, xr = (-74, -4) if sx < 0 else (4, 74)
        else:
            r = max(rs, key=lambda q: q[1] - q[0]); xl, xr = r
            if sx > 0 and xr > 105: xr = 102
        yf = interp([(136, -42), (150, -43), (170, -48), (185, -54), (270, -53), (290, -53)], z)
        yb = interp([(136, 52), (150, 50), (165, 53), (180, 45), (240, 44), (260, 50), (290, 52)], z)
        cx = (xl + xr) / 2; rx = (xr - xl) / 2 + 1.5; cy = (yf + yb) / 2; ry = (yb - yf) / 2 + 1.5
        if z > 268:   # 胴の中に入る所は 細くして、胴から はみ出さない
            k = interp([(268, 1), (290, .72)], z); rx *= k; ry *= k; cx = cx * k + (40 if sx > 0 else -40) * (1 - k)
        rings.append(ring_pts(cx, cy, z, rx, rx, ry, ry, 14, pf=2.3, pb=2.3))
    add_part(name, *loft(rings, 14))
def boot(sx, name):
    rings = []
    for z in [1, 4, 10, 18, 26, 33, 40, 48, 58, 70, 82, 92, 98, 110, 124, 140]:
        rs = [r for r in frun(z, -140, 140) if (r[1] < 0 if sx < 0 else r[0] > 0)]
        r = max(rs, key=lambda q: q[1] - q[0]); xl, xr = r
        ss = srun(z, -140, 140); s = max(ss, key=lambda q: q[1] - q[0]); yf, yb = s
        if z >= 92: yf, yb = min(yf, -36), max(yb, 50)
        cx = (xl + xr) / 2; rx = (xr - xl) / 2 + 1.5; cy = (yf + yb) / 2; ry = (yb - yf) / 2 + 1.5
        p = 2.6 if z < 40 else 2.2
        rings.append(ring_pts(cx, cy, 0 if z == 1 else z, rx, rx, ry, ry, 14, pf=p, pb=p))
    add_part(name, *loft(rings, 14))
# =============== 剣（つかから さやの先へ。ななめうしろへ下がる） ===============
def sword():
    # 軸は 正面と横の絵の さやの まん中の線を はかった物。rx は正面で見える はば、ry は横で見える はば
    pts = [(38, -62, 414), (46, -53, 398), (52, -38, 372), (56, -33, 360), (62, -28, 350), (78, 2, 322), (86, 32, 293), (97, 49, 263), (108, 64, 239), (117, 77, 217), (123, 86, 205), (127, 93, 197)]
    rad = [(5, 5), (7, 7), (6, 6), (14, 6), (9, 7), (6.5, 10), (6.5, 10.5), (6.5, 10.5), (6.5, 10), (6, 9), (5, 6), (1, 1)]
    add_part('sword', *tube(pts, rad, 8))
# =============== 肩当て（左の肩。外へ ふくらむ おわんの形） ===============
def pauldron():
    rings = []
    for z in [452, 458, 466, 474, 482, 490, 498, 504, 508]:
        rs = frun(z); outer = max(r[1] for r in rs) + 2 if z > 455 else 102
        inner = interp([(452, 66), (480, 60), (508, 72)], z)
        cx = (inner + outer) / 2; rx = (outer - inner) / 2
        cy = 11; ry = interp([(452, 31), (470, 33), (490, 31), (504, 22), (508, 10)], z)
        rx = rx * interp([(452, 1), (500, 1), (508, .55)], z)
        rings.append(ring_pts(cx, cy, z, rx, rx, ry, ry, 12, pf=2.2, pb=2.2))
    add_part('pauldron', *loft(rings, 12))
# =============== えりかざり（首の前に たれる布） ===============
def cravat():
    rings = []
    for z, w in [(454, 4), (458, 8), (464, 20), (470, 28), (476, 28), (482, 25), (488, 25), (494, 24), (500, 15), (506, 10)]:
        rings.append(ring_pts(0, -44 + (z - 454) * .25, z, w, w, 9, 6, 10, pf=2.2, pb=2.2))
    add_part('cravat', *loft(rings, 10))

def check(work, img):
    """parts.json の形を 3 つの向きに うつして、絵の りんかくと くらべる"""
    Vn = np.array(V); out = Image.new('L', (img.shape[1], img.shape[0]), 0); d = ImageDraw.Draw(out)
    proj = {'front': lambda v: (CXF + v[0], GROUND - v[2]), 'back': lambda v: (CXB - v[0], GROUND - v[2]), 'side': lambda v: (CXS + v[1], GROUND - v[2])}
    for f in F:
        for view in proj: d.polygon([proj[view](Vn[i]) for i in f], fill=255)
    mm = np.asarray(out) > 0; ref = MF | MS | MB; vis = img.astype(float) * .55
    vis[mm & ~ref] = vis[mm & ~ref] * .4 + np.array([255, 60, 60]) * .6
    vis[ref & ~mm] = vis[ref & ~mm] * .4 + np.array([60, 160, 255]) * .6
    Image.fromarray(vis.clip(0, 255).astype(np.uint8)).save(os.path.join(work, 'check.png'))
    for view, (x0, x1) in VIEWS:
        a = mm[:, x0:x1]; b = ref[:, x0:x1]
        print(view, '重なり %.3f' % ((a & b).sum() / max(1, (a | b).sum())), 'はみ出し', int((a & ~b).sum()), 'たりない', int((b & ~a).sum()))

if __name__ == '__main__':
    src_img = sys.argv[1]; work = sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, 'work'); os.makedirs(work, exist_ok=True)
    img = np.asarray(Image.open(src_img).convert('RGB'))
    M = make_masks(img); MF, MS, MB = M['front'], M['side'], M['back']; np.savez_compressed(os.path.join(work, 'masks.npz'), **M)
    head(); hair(); neck(); torso(); arm(-1, 'armR'); arm(1, 'armL'); leg(-1, 'legR'); leg(1, 'legL'); boot(-1, 'bootR'); boot(1, 'bootL'); sword(); pauldron(); cravat()
    json.dump(dict(V=V, F=F, P=P), open(os.path.join(work, 'parts.json'), 'w'))
    print('点', len(V), '面', len(F)); check(work, img)
