# 3 面図の絵を、turn_shape.py で作った形に うつして（投影して）、テクスチャ 1 枚と 面ごとの UV を作る ─ 3 段の 2 段め
#   python3 game-looks-17/blender/turn_paint.py <3 面図の絵> [作業フォルダ] [--lod low|dense]
#   読む: 作業フォルダの masks.npz・parts{-dense}.json　書く: turn_model{-dense}.json（部品ごとの点・面・UV）・turn_atlas{-dense}.png（テクスチャ）
#         確かめ用に recolor.png（色をかえた絵）・hairmask.png（黄＝かみ、桃＝顔）・idmap.png（向きごとに 手前の部品）
# 1) 面の向きをそろえる 2) かみの殻を 顔に そわせ、「絵で かみでない所」の面を消す 3) 3 つの向きで どの部品が手前かを調べる（Z バッファ）
# 4) 見分けのつく所の色をかえる（かみ 金→茶、ベスト 紺→こげ茶、えりかざり 白→赤、肩当て 金ぞく→かわ、手首 青→黄土、目 青→緑）
# 5) 面ごとに、いちばん正面から見えて 絵で かくれていない向きを えらぶ 6) 部品×向きの絵（かくれた所は まわりの色で うめる）を 1 枚に ならべる
import numpy as np, json, os, math, sys
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import turn_shape as TB
ARGS = [a for a in sys.argv[1:] if not a.startswith('--')]
LOD = sys.argv[sys.argv.index('--lod') + 1] if '--lod' in sys.argv else 'low'
if '--lod' in sys.argv: ARGS.remove(LOD)
SFX = '' if LOD == 'low' else '-dense'
SRC = ARGS[0]; WORK = ARGS[1] if len(ARGS) > 1 else os.path.join(HERE, 'work')
D = json.load(open(os.path.join(WORK, f'parts{SFX}.json')))
TOP_STRETCH = .5 if LOD == 'dense' else 0.0   # かみの てっぺんの 絵の のばし方（下の proj）
V = np.array(D['V'], float); F = [list(f) for f in D['F']]; P = list(D['P'])
MOVE = D.get('MOVE', [])   # 書き出す 形だけ 動かす点（少ない面の 細い腕）。絵は 元の 位置（図の太さ）で うつし、書き出しで 点だけ 動かす（UV は そのまま）
IMG = np.asarray(Image.open(SRC).convert('RGB')).astype(np.float32)
H, W = IMG.shape[:2]
MK = np.load(os.path.join(WORK, 'masks.npz'))
FG = {'f': MK['front'], 's': MK['side'], 'b': MK['back']}
PARTS = list(dict.fromkeys(P))
CUT = {'sword', 'pauldron', 'cravat'}                            # 絵の りんかくで 切りぬく部品
ARMS, HANDS = {'armL', 'armR'}, {'handL', 'handR'}
OPAQUE_EDGE = ARMS | HANDS   # 切りぬかず、絵の りんかくの線（こい線）も入れない部品。面の はしまで 中の色で うめる（面の形に 絵を合わせる）
MIRROR = {'armL': 'armR', 'armR': 'armL', 'legL': 'legR', 'legR': 'legL', 'bootL': 'bootR', 'bootR': 'bootL', 'handL': 'handR', 'handR': 'handL'}
YY, XX = np.mgrid[0:H, 0:W]; ZZ = 781 - YY
VIEWX = {'f': XX - 246, 'b': 1025.5 - XX, 's': XX - 650}           # 絵の横の位置 → 体の X（正面・うしろ）か Y（横）

# ---------- 1) 面の向き（部品ごとに 体積の符号で 外向きへ）と 法線 ----------
for p in PARTS:
    idx = [i for i, q in enumerate(P) if q == p]; c = V[sorted({v for i in idx for v in F[i]})].mean(0); vol = 0.0
    for i in idx:
        f = F[i]; a = V[f[0]] - c
        for k in range(1, len(f) - 1): vol += np.dot(a, np.cross(V[f[k]] - c, V[f[k + 1]] - c))
    if vol < 0:
        for i in idx: F[i] = F[i][::-1]
def newell(f):
    n = np.zeros(3)
    for k in range(len(f)):
        a = V[f[k]]; b = V[f[(k + 1) % len(f)]]
        n += ((a[1] - b[1]) * (a[2] + b[2]), (a[2] - b[2]) * (a[0] + b[0]), (a[0] - b[0]) * (a[1] + b[1]))
    l = np.linalg.norm(n); return n / l if l > 0 else n
N = np.array([newell(f) for f in F])

# ---------- 投影と ぬりつぶし（ラスタライズ） ----------
def proj(view, pts):
    pts = np.asarray(pts, float)
    if view == 'F': return np.stack([246 + pts[:, 0], 781 - pts[:, 2] + TOP_STRETCH * (pts[:, 1] + 120)], 1), -pts[:, 1]     # かみの てっぺん（前半分）:
    if view == 'B': return np.stack([1025.5 - pts[:, 0], 781 - pts[:, 2] + TOP_STRETCH * (122 - pts[:, 1])], 1), pts[:, 1]  # おくゆきを 絵の たてに 少し 足して、上から見た かみの面に 正面・うしろの かみの絵を のばす
    #   （少ない面は 足さない：頭の上の 面が 下の面と 同じ うつし方になり、さかいに 段が出ない）
    if view == 'f': return np.stack([246 + pts[:, 0], 781 - pts[:, 2]], 1), -pts[:, 1]
    if view == 'b': return np.stack([1025.5 - pts[:, 0], 781 - pts[:, 2]], 1), pts[:, 1]
    return np.stack([650 + pts[:, 1], 781 - pts[:, 2]], 1), pts[:, 0]
def raster(view, f):
    """多角形 f が おおう画素（中心が整数の点）と、その手前さ。扇に三角形へ分ける"""
    q, d = proj(view, V[f]); xs, ys, ds = [], [], []
    for k in range(1, len(f) - 1):
        p0, p1, p2 = q[0], q[k], q[k + 1]
        x0 = max(int(math.ceil(min(p0[0], p1[0], p2[0]))), 0); x1 = min(int(math.floor(max(p0[0], p1[0], p2[0]))), W - 1)
        y0 = max(int(math.ceil(min(p0[1], p1[1], p2[1]))), 0); y1 = min(int(math.floor(max(p0[1], p1[1], p2[1]))), H - 1)
        if x1 < x0 or y1 < y0: continue
        den = (p1[1] - p2[1]) * (p0[0] - p2[0]) + (p2[0] - p1[0]) * (p0[1] - p2[1])
        if abs(den) < 1e-9: continue
        gy, gx = np.mgrid[y0:y1 + 1, x0:x1 + 1]
        a = ((p1[1] - p2[1]) * (gx - p2[0]) + (p2[0] - p1[0]) * (gy - p2[1])) / den
        b = ((p2[1] - p0[1]) * (gx - p2[0]) + (p0[0] - p2[0]) * (gy - p2[1])) / den
        c = 1 - a - b; m = (a >= -1e-6) & (b >= -1e-6) & (c >= -1e-6)
        xs.append(gx[m]); ys.append(gy[m]); ds.append(a[m] * d[0] + b[m] * d[k] + c[m] * d[k + 1])
    if not xs: return np.zeros(0, int), np.zeros(0, int), np.zeros(0)
    return np.concatenate(xs), np.concatenate(ys), np.concatenate(ds)
def align(n):
    return {'f': max(0.0, -n[1]), 'b': max(0.0, n[1]), 's': abs(n[0])}

# ---------- 色の見分け と、顔・かみ の所（turn_masks.py。turn_shape.py と 同じ物） ----------
import turn_masks as TMK
_M = TMK.make(IMG, FG)
HUE, SAT, VAL, LUM, SKIN, HAIRISH, DARK, FACE, HM = (_M[k] for k in ('HUE', 'SAT', 'VAL', 'LUM', 'SKIN', 'HAIRISH', 'DARK', 'FACE', 'HM'))
assert (_M['VIEWX']['s'] == VIEWX['s']).all()
SIDES = {'hairSideL', 'hairSideR'}   # 耳のまわりの かみ（少ない面）。横の絵だけを はり、かみの所の ほかは すき通す
if LOD == 'low':   # 少ない面: 横と うしろの絵の かみの所から はだの色の かたまり（かげの はだ・耳・あごの下・えりあしの 首）を のぞく
    #   （かみの殻で すき通り、頭の芯に はだと 耳が のる）。正面の絵は そのまま（正面の見えは 変えない）
    HM = {v: HM[v] & ~TMK.big_parts(_M['SKINLIKE'] & FG[v] & (ZZ >= 490), 40) if v in 'sb' else HM[v] for v in 'fsb'}
grow, erode, box = TMK.grow, TMK.erode, _M['box']

# ---------- かみの殻のうち、正面の絵で顔の所（とそのまわり）の点は、顔の面まで下げる（前がみが ひたいに のる。ななめから見て 段が出ない） ----------
def core_front_y(x, z):
    w = TB.interp(TB.FACE_W, z); yf = TB.interp(TB.FACE_YF, z); yb = TB.interp(TB.FACE_YB, z); cy = (yf + yb) / 2
    if abs(x) >= w: return None
    return cy - (cy - yf) * (1 - (abs(x) / w) ** 2.7) ** (1 / 2.7)
near_face = grow(FACE['f'], 5); hv = sorted({j for f, p in zip(F, P) if p == 'hair' for j in f}); moved = set()
for j in hv:
    x, y, z = V[j]; px, py = int(round(246 + x)), int(round(781 - z))
    if not (0 <= py < H and 0 <= px < W and near_face[py, px]): continue
    if LOD == 'low' and z >= TB.BANG_Z: continue   # 前がみ（少ない面）は 前に出したまま（横から見て 前に出る）
    yf = core_front_y(x, z)
    if yf is not None and y < yf - 3: V[j, 1] = yf - 3; moved.add(j)
print('顔に そわせた かみの点', len(moved))
N = np.array([newell(f) for f in F])

# ---------- 2) かみの殻：いちばん正面から見える向きで「かみ」が少ない面を消す ----------
SIDE_CUT = .3   # 横向きの成分が これ以上の かみの面は、横の絵で顔に かかるなら消す（正面の見えは 変わらない）
keep = np.ones(len(F), bool); FORCE = {}
for i, (f, p) in enumerate(zip(F, P)):
    if p != 'hair': continue
    if LOD == 'low' and N[i][2] > .7: continue   # 頭の上を向く面は 消さない（あとで 正面・うしろの絵を 切りぬかずに はる。消すと 上の角に 穴が あく）
    al = align(N[i]); v = max(al, key=al.get)
    fx, fy, _ = raster('f', f)
    if N[i][1] < -.3 and len(fx) and near_face[fy, fx].any(): v = FORCE[i] = 'f'   # 顔の まわりの 前を向く かみは 正面の絵どおりに（目に かからない）
    xs, ys, _ = raster(v, f)
    if len(xs) and HM[v][ys, xs].mean() < .1: keep[i] = False
    c = V[f].mean(0)
    if N[i][2] < -.5 and (c[2] < 530 or (LOD == 'low' and c[2] < 610 and c[1] < 15 and abs(c[0]) < 90)): keep[i] = False
    #   下を向く面（殻の すその うら）のうち、あごの高さの物と、少ない面では まゆより下の こめかみの物（顔の横に こい 1 色の板や
    #   細い黒い すじが 出る）は消す。横と うしろの ふくらみの下は のこす（消すと かみに すき間が あく）
    c = V[f].mean(0)
    if LOD == 'low' and c[2] < 605 and c[1] < TB.interp(TB.FACE_YF, c[2]) + 12: keep[i] = False
    #   少ない面: まゆより下で 顔の前の面より 前にある面（横の絵の 顔の前に たれる前がみ）は消す。大きな面なので まわりと つながらず、浮いた切れはしに見える
    front_ok = LOD == 'dense' or (N[i][1] < -.3 and c[1] < 20)   # 少ない面は 前を向いて 顔より前に ある 面だけ（うしろや 横を向く 面に 使うと、
    #   横の絵に ほぼ 真横から うつる だけで「りんかくの外」と されて 消え、うしろ頭に 穴が あいた）
    for w in ('fs' if N[i][2] < .5 and V[f].mean(0)[2] < 640 and front_ok else ''):   # 顔の高さで、正面か 横の絵で ほとんど りんかくの外に うつる面（顔の前に 出っぱった殻など）は、もう一方の絵で かみに見えても 消す
        wx, wy, _ = raster(w, f)
        if len(wx) and FG[w][wy, wx].mean() < .3: keep[i] = False
    if (abs(N[i][0]) >= SIDE_CUT or N[i][1] < -.2) and N[i][1] < 0:   # ななめ前・前を向く面で、横の絵では 顔に かかる所も 消す
        sx, sy, _ = raster('s', f)
        if len(sx) and FACE['s'][sy, sx].mean() >= (.6 if abs(N[i][0]) >= SIDE_CUT else .5): keep[i] = False
print('かみの面', sum(1 for p in P if p == 'hair'), '→ 消す', int((~keep).sum()))

# ---------- 3) Z バッファ（向きごとに、手前の面の番号） ----------
PIX = {v: [None] * len(F) for v in 'fsb'}
FI = {}
for v in 'fsb':
    zb = np.full((H, W), -1e9); fi = np.full((H, W), -1, int)
    for i, f in enumerate(F):
        if not keep[i]: continue
        xs, ys, ds = raster(v, f)
        PIX[v][i] = (xs, ys)
        if P[i] == 'hair' or P[i] in SIDES:
            m = HM[v][ys, xs]; xs, ys, ds = xs[m], ys[m], ds[m]
        up = ds > zb[ys, xs]; zb[ys[up], xs[up]] = ds[up]; fi[ys[up], xs[up]] = i
    FI[v] = fi
PNAME = np.array(PARTS + ['-'])
PI = {v: np.where(FI[v] >= 0, np.array([PARTS.index(p) for p in P] + [len(PARTS)])[FI[v]], len(PARTS)) for v in 'fsb'}
def is_part(v, names):
    return np.isin(PI[v], [PARTS.index(n) for n in names if n in PARTS])

# ---------- 4) 色をかえる（見分けのつく所） ----------
def hexrgb(h): return np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], np.float32)
def ramp(stops, t):
    ts = np.array([s for s, _ in stops]); cs = np.array([hexrgb(c) for _, c in stops])
    t = np.clip(t, 0, 1); return np.stack([np.interp(t, ts, cs[:, k]) for k in range(3)], -1)
OUT = IMG.copy()
def med3(a):   # 3×3 の中央値（ぽつんと明るい点を ならす）
    p = np.pad(a, 1, mode='edge'); return np.median(np.stack([p[dy:dy + a.shape[0], dx:dx + a.shape[1]] for dy in range(3) for dx in range(3)]), 0)
LUM_S = LUM * .45 + med3(LUM) * .55
def recolor(mask, stops, lo=2, hi=98, lum=LUM):
    if mask.sum() < 4: return
    y = lum[mask]; a, b = np.percentile(y, lo), np.percentile(y, hi); OUT[mask] = ramp(stops, (y - a) / max(1, b - a))
VIEWCOL = {'f': XX < 500, 's': (XX >= 500) & (XX < 800), 'b': XX >= 800}
HAIR_RAMP = [(0, '#120806'), (.3, '#3a1e12'), (.6, '#5a311d'), (.8, '#6e3e26'), (.93, '#83502f'), (1, '#9c6844')]
hair_px = np.zeros((H, W), bool)
for v in 'fsb': hair_px |= (HM[v] | (FACE[v] & HAIRISH)) & VIEWCOL[v]   # 顔の中の かみの色（まゆ・前がみの はし）も
recolor(hair_px, HAIR_RAMP, lum=LUM_S)
# ベスト（こい青 → こげ茶の かわ）。胴の 380 より上
navy = (HUE >= 190) & (HUE <= 260) & (SAT >= .2) & (VAL <= .62)
vest_px = np.zeros((H, W), bool)
for v in 'fsb':
    zone = (np.abs(VIEWX[v]) <= 80) if v != 's' else ~box(608, 378, 708, 456)   # 手首の かざりは のぞく
    vest_px |= navy & VIEWCOL[v] & FG[v] & (ZZ >= 378) & (ZZ <= 520) & zone
recolor(vest_px, [(0, '#0c0806'), (.35, '#2c1c12'), (.62, '#4a3222'), (.85, '#5e4130'), (1, '#7a5840')])
# えりかざり（白 → 赤い ネッカチーフ）。首の前の 明るい所
pale = (SAT <= .32) & (VAL >= .42) & ~SKIN
neck_px = np.zeros((H, W), bool)
for v, zone in (('f', (np.abs(VIEWX['f']) <= 36) & (ZZ >= 445) & (ZZ <= 517)), ('s', (VIEWX['s'] >= -66) & (VIEWX['s'] <= -10) & (ZZ >= 445) & (ZZ <= 516))):
    zone = zone & VIEWCOL[v] & FG[v] & ~FACE[v]
    neck_px |= zone & (pale | (DARK & grow(pale & zone, 2)))
recolor(neck_px, [(0, '#1a0606'), (.3, '#5a1410'), (.62, '#9a2c24'), (.82, '#b0392e'), (1, '#d8664c')])
# 肩当て（金ぞく → かわ）
gray = (SAT <= .26) & (VAL >= .12) & (VAL <= .74)
paul_px = np.zeros((H, W), bool)
for v, bx in (('f', box(288, 260, 362, 328)), ('b', box(905, 260, 992, 328)), ('s', box(622, 260, 704, 342))):
    paul_px |= bx & FG[v] & (gray | is_part(v, ['pauldron'])) & ~(pale & (VAL > .7))
recolor(paul_px, [(0, '#1e120a'), (.3, '#4a2e1c'), (.6, '#7a5236'), (.85, '#9e7250'), (1, '#c49a70')])
# 手首の かざり（青 → 黄土色）
blue = (HUE >= 180) & (HUE <= 240) & (SAT >= .18)
cuff_px = np.zeros((H, W), bool)
for v in 'fsb': cuff_px |= blue & VIEWCOL[v] & FG[v] & (ZZ >= 322) & (ZZ <= 398) & is_part(v, ['armL', 'armR'])
recolor(cuff_px, [(0, '#2a1a08'), (.35, '#6a4a18'), (.7, '#b0802c'), (1, '#e2bc6a')])
# 目（青 → 緑）
eye_px = (box(198, 184, 234, 214) | box(256, 184, 296, 214) | box(582, 180, 616, 214)) & (HUE >= 170) & (HUE <= 260) & (SAT >= .12) & (VAL < .97)
recolor(eye_px, [(0, '#08140c'), (.4, '#1e4a30'), (.75, '#4a7a5a'), (1, '#a0d0b0')])
Image.fromarray(OUT.clip(0, 255).astype(np.uint8)).save(os.path.join(WORK, f'recolor{SFX}.png'))

_neck = FG['s'] & _M['SKINLIKE'] & (ZZ >= 525) & (ZZ <= 560) & (VIEWX['s'] >= -30) & (VIEWX['s'] <= 30)   # 横の絵の 耳の下・あごの うしろの 首の はだ（かげ も ふくむ）
SKIN_SHADE = np.median(OUT[_neck], 0) if _neck.sum() >= 20 else np.median(OUT[FACE['f'] & SKIN], 0)   # かみの下に なる はだの色
_hs = OUT[HM['s'] & (ZZ >= 546) & (ZZ <= 608)]; HAIR_SHADE = _hs[np.argsort(_hs @ np.array([.299, .587, .114]))[len(_hs) // 5]]   # かみの かげの色（明るさで 2 割の所）

# ---------- 5) 面ごとの向き ----------
def kin(p, v):
    """向き v の絵で「p の色」として使ってよい部品。細かい面の 頭の芯は かみの下なので かみも。横の絵は 左右の反対の部品も"""
    return [p] + (['hair'] if p == 'head' and (LOD == 'dense' or v == 'f') else []) + ([MIRROR[p]] if v == 's' and p in MIRROR else [])
    #   （少ない面の 頭の芯は、横と うしろの絵では かみを ふくめない：芯は はだの メッシュなので 横・うしろの かみの絵を はらない。
    #     かみは かみの殻と 耳のまわりの かみの 形で 作る。正面の絵は まゆ・こめかみに かかる かみの すじが 顔の絵の 一部なので そのまま）
VIEWOF = [None] * len(F); FLAT_ONLY = set()
for i, (f, p) in enumerate(zip(F, P)):
    if not keep[i]: continue
    if i in FORCE: VIEWOF[i] = FORCE[i]; continue
    al = align(N[i]); best, bs, bok = None, -1, 0
    for v in 'fsb':
        xs, ys = PIX[v][i]
        if len(xs) == 0:
            c, _ = proj(v, V[f].mean(0)[None]); xs, ys = np.array([int(round(c[0, 0]))]), np.array([int(round(c[0, 1]))])
        ok = is_part(v, kin(p, v))[ys, xs]
        if p == 'hair': ok = ok | ~HM[v][ys, xs]
        s = al[v] * (.25 + .75 * ok.mean())
        if s > bs: best, bs, bok = v, s, ok.mean()
    VIEWOF[i] = best
    if p in HANDS and N[i][0] * (1 if p == 'handL' else -1) < -.5: FLAT_ONLY.add(i)   # 手のひら（体の方を向く面）は どの絵にも うつらないので てぶくろの 1 色
    if p == 'head' and -N[i][1] >= .4: VIEWOF[i] = 'f'   # 顔の 前を向く面（ななめ 66° まで）は 正面の絵だけ（目・はな・口は 正面の絵から。横の絵を はると 口や目が 2 つ見える）
    if p in ARMS and (bok < .6 or best == 's'): FLAT_ONLY.add(i)   # その絵では 別の部品（胴・肩当て）が見える面と、横向きの面は、絵を はらず 1 色に
    # （横の絵の うでは 形より細く、ベストの色や 線が 腕に うつる。正面・うしろの絵を 横向きの面に のばすと すじになる）
    if p in SIDES: VIEWOF[i] = 's'   # 耳のまわりの かみは 横の絵だけ
    if p == 'hair' and N[i][2] > .7:   # かみの てっぺん（上を向く面）は、前半分は正面・うしろ半分は うしろの絵を 切りぬかずに はる（すき間から 空が見えない）
        VIEWOF[i] = 'F' if V[f].mean(0)[1] < 0 else 'B'

# ---------- 5b) どの絵にも よく うつらない面（法線が 正面・うしろ・横の どれとも 63° 以上 はなれる：指先・くつの うら・肩の上 など）は、
#      絵が のびて すじになるので、その面の近く（半径 10 px）の その部品の色（明るさで 6 割の所）1 色で ぬる ----------
FLAT = {}
INNER = {v: erode(FG[v], 2) for v in 'fsb'}   # りんかくの ふち（背景の灰色と まざった画素）を のぞく
for i, (f, p) in enumerate(zip(F, P)):
    if not keep[i] or VIEWOF[i] in ('F', 'B') or p in SIDES or (max(align(N[i]).values()) >= .45 and i not in FLAT_ONLY): continue
    best = None
    for v in 'fbs':   # 面の まん中を うつした所の近く（半径 10 px）で、その部品の 暗すぎない画素が いちばん多い絵から とる。
        # 正面・うしろの絵を先に見る（横の絵は 腕の形が 絵より太く、うしろの ズボンの色まで 腕に数えてしまう）
        if v == 's' and best and best[0] >= 4: break
        zc = V[f].mean(0)[2]; fist = p in OPAQUE_EDGE and zc < 330
        c, _ = proj(v, V[f].mean(0)[None]); cx, cy = int(round(c[0, 0])), int(round(c[0, 1]))
        R = 12 if fist else 6 if p in OPAQUE_EDGE else 10   # 腕は 手首の かざり など 細い帯が あるので せまく。こぶしの先は 指の すき間の かげが 多いので ひろく
        sl = (slice(max(cy - R, 0), cy + R + 1), slice(max(cx - R, 0), cx + R + 1))
        own = (is_part(v, kin(p, v)) & INNER[v])[sl]; pick = own & ~DARK[sl]
        if pick.sum() < 4: pick = own
        if p in OPAQUE_EDGE and (pick & SKIN[sl]).sum() >= max(4, .25 * pick.sum()): pick = pick & SKIN[sl]   # 腕は はだが あれば はだの色（肩の上で ベストの色を拾わない）
        if best is None or pick.sum() > best[0]: best = (int(pick.sum()), OUT[sl][pick] if pick.any() else None)
    if best[1] is None: FLAT[i] = SKIN_SHADE if LOD == 'low' and p in ('head', 'neck') else np.array([128, 128, 128]); continue
    q_ = .75 if p in OPAQUE_EDGE and V[f].mean(0)[2] < 330 else .6
    lum = best[1] @ np.array([.299, .587, .114]); k = np.argsort(lum)[min(int(len(lum) * q_), len(lum) - 1)]   # 明るさで 6 割（こぶしの先は 7.5 割）の所の色（影の色だと 黒い かたまりに見える）
    FLAT[i] = best[1][k]
print('1 色で ぬる面', len(FLAT))

# ---------- 6) 部品×向きの絵（かくれた所は まわりの色で うめる）を ならべる ----------
def fill_nearest(rgb, known):
    rgb = rgb.copy(); known = known.copy()
    if not known.any(): rgb[:] = 128; return rgb
    while not known.all():
        acc = np.zeros_like(rgb); cnt = np.zeros(known.shape, np.float32)
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)):
            k = np.zeros_like(known); r = np.zeros_like(rgb)
            ys = slice(max(dy, 0), known.shape[0] + min(dy, 0)); yd = slice(max(-dy, 0), known.shape[0] + min(-dy, 0))
            xs = slice(max(dx, 0), known.shape[1] + min(dx, 0)); xd = slice(max(-dx, 0), known.shape[1] + min(-dx, 0))
            k[ys, xs] = known[yd, xd]; r[ys, xs] = rgb[yd, xd]
            acc += r * k[..., None]; cnt += k
        new = ~known & (cnt > 0)
        if not new.any(): break
        rgb[new] = acc[new] / cnt[new][:, None]; known |= new
    return rgb
LAYERS = {}
for p in PARTS:
    for v in 'fsb':
        ids = [i for i in range(len(F)) if keep[i] and P[i] == p and VIEWOF[i] == v]
        if not ids: continue
        q = np.concatenate([proj(v, V[F[i]])[0] for i in ids])
        x0 = max(int(math.floor(q[:, 0].min())) - 2, 0); x1 = min(int(math.ceil(q[:, 0].max())) + 3, W)
        y0 = max(int(math.floor(q[:, 1].min())) - 2, 0); y1 = min(int(math.ceil(q[:, 1].max())) + 3, H)
        sl = (slice(y0, y1), slice(x0, x1))
        mine = is_part(v, kin(p, v))
        other = ~mine & (PI[v] < len(PARTS))
        own = (mine & FG[v] & ~grow(other, 3))[sl]   # 手前の べつの部品の ふち（こい線）は 入れない
        if p in OPAQUE_EDGE: own &= erode(FG[v], 5)[sl]   # 背景との さかいの こい線（3 px と ぼかしの 1〜2 px）も 入れない
        blue = (HUE >= 175) & (HUE <= 245) & (SAT >= .1)
        if p in HANDS: own &= ~grow(blue | ((HUE >= 28) & (HUE <= 60) & (SAT >= .5)), 3)[sl]   # 手は てぶくろの色だけ（うしろの ズボンの青と、そで口の黄土色と、その さかいの線を のぞく）
        pants = (blue | (VAL < .17)) & ~grow(FG[v] & ~blue & (VAL >= .17), 3)   # 青と、ズボンの中の こい線だけ（剣の つりかわ などと その ふちを のぞく）
        if p.startswith('leg'): own &= pants[sl]
        if p == 'torso': own &= (pants | (ZZ >= 352))[sl]   # 胴の下（ベルトより下）も ズボン
        if p == 'hair' or p in SIDES: own = HM[v][sl].copy()
        skin_only = LOD == 'low' and p in ('head', 'neck') and v in 'sb'   # 少ない面の 頭の芯と 首は はだの メッシュ：横・うしろの絵の かみの所（と その ふちの線）は 使わず、まわりの はだで うめる
        if skin_only: own &= ~grow(HM[v] | (HAIRISH & ~SKIN), 2)[sl]
        if skin_only:   # はだの所は 絵のまま、のぞいた かみの所は かげの はだの色 1 色（まわりの色を のばすと すじに なる）。はだが 見えない向きは 全部 1 色
            rgb = np.broadcast_to(SKIN_SHADE, own.shape + (3,)).copy(); rgb[own] = OUT[sl][own]
            if p == 'head':   # 頭の高さ（耳のまわりの かみの 板の 下の はし Z 546 より上）で のぞいた かみの所は、かみの かげの こい色 1 色。
                #   ここは かみの殻か 耳のまわりの かみの 板に かくれる（正面から 顔の りんかくを 見ると 芯の 横の面が 細く 見えるので、
                #   はだの色だと 顔の まわりに 桃色の すじが出る）。それより下（あごの うしろ・えりあし）は 首の はだ
                under = (~own) & (ZZ >= TB.SIDE_Z[0])[sl]
                rgb[under] = HAIR_SHADE
        else:
            if own.sum() < 20: own = FG[v][sl].copy()   # その向きで まったく見えない部品は 絵を そのまま
            rgb = fill_nearest(OUT[sl], own)
        if p == 'head' and v == 's':   # 横の絵の 目と まゆは、まわりの ほおの はだの色で ぬりつぶす（目は 正面の絵から。横の絵の 目も
            #   頭の横に はると、ななめから見て 目が 2 つ ならぶ）。ほお・耳・もみあげは 横の絵のまま
            yy_, xx_ = np.mgrid[0:H, 0:W]; eb = ((xx_ - 601) / 17.0) ** 2 + ((yy_ - 191) / 23.0) ** 2 <= 1   # 目と まゆの まわりの だ円（横の絵）
            bangs = TMK.big_parts((HAIRISH | DARK) & FG['s'] & ~(eb & ~grow(~eb, 3)), 400)   # 前がみ・もみあげ（だ円の中心部で 切った 大きな かたまり）は のこす
            eye = (eb & FG['s'] & ~bangs)[sl]; cheek = (SKIN & FACE['s'] & ~eb & (VIEWX['s'] < -20))[sl] & own
            if cheek.sum() >= 10:
                cs = OUT[sl][cheek]; rgb[eye] = cs[np.argsort(cs @ np.array([.299, .587, .114]))[len(cs) // 2]]
        if p == 'hair' or p in SIDES: a = HM[v][sl]
        elif p in CUT: a = FG[v][sl]
        else: a = np.ones(own.shape, bool)
        LAYERS[(p, v)] = dict(x0=x0, y0=y0, rgba=np.dstack([rgb.clip(0, 255), a * 255.0]).astype(np.uint8))
for T, v in (('F', 'f'), ('B', 'b')):   # かみの てっぺん用: その向きの かみの絵を、まわりの色で うめて 不透明に
    ids = [i for i in range(len(F)) if keep[i] and VIEWOF[i] == T]
    if not ids: continue
    q = np.concatenate([proj(T, V[F[i]])[0] for i in ids])
    x0 = max(int(math.floor(q[:, 0].min())) - 2, 0); x1 = min(int(math.ceil(q[:, 0].max())) + 3, W)
    y0 = max(int(math.floor(q[:, 1].min())) - 2, 0); y1 = min(int(math.ceil(q[:, 1].max())) + 3, H)
    sl = (slice(y0, y1), slice(x0, x1)); own = (HM[v] & ~DARK)[sl]
    if own.sum() < 20: own = HM[v][sl]
    LAYERS[('hair', T)] = dict(x0=x0, y0=y0, rgba=np.dstack([fill_nearest(OUT[sl], own).clip(0, 255), np.full(own.shape, 255.0)]).astype(np.uint8))
if FLAT:   # 1 色の面の色見本（4×4 px の ます）
    cols = list(FLAT.values()); k = int(math.ceil(math.sqrt(len(cols)))); pal = np.zeros((k * 4, k * 4, 4), np.uint8)
    for j, (i, col) in enumerate(FLAT.items()):
        y, x = (j // k) * 4, (j % k) * 4; pal[y:y + 4, x:x + 4, :3] = col.clip(0, 255); pal[y:y + 4, x:x + 4, 3] = 255; FLAT[i] = (x + 2, y + 2)
    LAYERS[('flat', 'c')] = dict(x0=0, y0=0, rgba=pal)
# 棚づめ
AW = 1024; order = sorted(LAYERS, key=lambda k: -LAYERS[k]['rgba'].shape[0]); x = y = rowh = 0
for k in order:
    h, w = LAYERS[k]['rgba'].shape[:2]
    if x + w > AW: x = 0; y += rowh + 2; rowh = 0
    LAYERS[k]['ox'], LAYERS[k]['oy'] = x, y; x += w + 2; rowh = max(rowh, h)
AH = y + rowh; AH = int(math.ceil(AH / 8) * 8)
ATL = np.zeros((AH, AW, 4), np.uint8)
for k, L in LAYERS.items():
    h, w = L['rgba'].shape[:2]; ATL[L['oy']:L['oy'] + h, L['ox']:L['ox'] + w] = L['rgba']
Image.fromarray(ATL, 'RGBA').save(os.path.join(WORK, f'turn_atlas{SFX}.png'))
print('atlas', AW, AH, 'layers', len(LAYERS))

# ---------- 書き出し（部品ごとに 頂点を ふり直す。UV は Blender の向き：下が 0） ----------
VO = V.copy()
for j, *q in MOVE: VO[int(j)] = q   # 細い腕（絵は 図の太さの 腕から とった まま）
out = []
for p in PARTS:
    ids = [i for i in range(len(F)) if keep[i] and P[i] == p]; vmap = {}; VV, FF, UV = [], [], []
    for i in ids:
        f = F[i]; FF.append([vmap.setdefault(j, len(vmap)) for j in f])
        if i in FLAT:   # 1 色の面: 点を すべて 色見本の ますの まん中に
            L = LAYERS[('flat', 'c')]; x, y = FLAT[i]; UV.append([[(x + L['ox']) / AW, 1 - (y + L['oy']) / AH]] * len(f)); continue
        L = LAYERS[(p, VIEWOF[i])]; q, _ = proj(VIEWOF[i], V[f])
        UV.append([[(qx - L['x0'] + L['ox'] + .5) / AW, 1 - (qy - L['y0'] + L['oy'] + .5) / AH] for qx, qy in q])
    inv = sorted(vmap, key=vmap.get); VV = VO[inv].tolist()
    out.append(dict(name=p, V=VV, F=FF, UV=UV))
json.dump(dict(scale=1.25 / 726, parts=out), open(os.path.join(WORK, f'turn_model{SFX}.json'), 'w'))   # 1.25 m（かみの先まで 726 px）
from collections import Counter
print('向き', Counter(VIEWOF[i] for i in range(len(F)) if keep[i]))
# 確かめ用：顔・かみの見分け と、手前の部品の地図
vis = (IMG * .5).astype(np.uint8)
vis[HM['f'] | HM['s'] | HM['b']] = [230, 200, 60]; vis[FACE['f'] | FACE['s']] = [240, 140, 150]
Image.fromarray(vis).save(os.path.join(WORK, f'hairmask{SFX}.png'))
pal = np.array([[int(255 * ((k * 0.37) % 1)), int(255 * ((k * 0.61 + .3) % 1)), int(255 * ((k * 0.83 + .6) % 1))] for k in range(len(PARTS))] + [[40, 40, 40]], np.uint8)
idm = np.maximum(pal[PI['f']], 0); idm[:, 500:800] = pal[PI['s']][:, 500:800]; idm[:, 800:] = pal[PI['b']][:, 800:]
Image.fromarray(idm).save(os.path.join(WORK, f'idmap{SFX}.png'))
