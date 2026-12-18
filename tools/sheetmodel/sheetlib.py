# 3 面図（正面・左横・うしろ）から ローポリの人を 組む 共通の 部品集。
#   人ごとの 作りスクリプト（見本: games/07-touge-juku/tools/hero_build.py、ひな形: tools/sheetmodel/template/build.py）が
#   はじめに load() で 設定（モデルの フォルダの sheetmodel.json）を 読み、from sheetlib import * で 下の 名前を 使う。
#
#   測る:   rows_run・run_at（絵の 行の 前景の かたまり）、front_span・side_span、interp（表の 線形補間）、width_perp（軸に 直角な はば）
#   形:     part（部品）、ring（超だ円の 輪）、loft・loft_c（輪を つなぐ）、zip_band（点の 数が ちがう 輪を つなぐ）、orient_vote、
#           body_rings（正面の はば × 横の おくゆき）、arm_tube・limb_mesh（腕・手の 筒）、strap_band（面に そう 帯）、
#           surf_y・ring_at（輪の 上の 点と 向き）、inside_ring・clearance（部品が ほかの 部品に うまっていないか）
#   色と 書き出し: finish(rules) … 面の 向きを そろえ、向きごとの Z バッファで 見える 絵を 選び、3 面図の 絵を そのまま UV にして、
#           色見本・専用の 絵（Patch）を テクスチャの 下に 足し、<out>.json と <out>.png を 書く。
#           人ごとの 決まり（1 色に する 所、絵に 手前の 物が かさなる 所 など）は rules の 関数で 足す（Rules を 見る）。
#
# 単位は 絵の 画素（px）。X＝人の 左手がわ（正面の絵の 右）、Y＝うしろ（前は −）、Z＝上。地面 Z=0。書き出すときに m にする。
import numpy as np, json, math, sys, os
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.abspath(os.path.join(HERE, '..', '..'))
CFG = {}; ROOT = None
IMG = None; IH = IW = 0; GROUND = CXF = CXB = CXS = 0; HEIGHT_M = 0.; FG = None; VIEWX = {}


def load(model_dir):
    """モデルの フォルダ（sheetmodel.json の ある所）を 読み、3 面図と 寸法を この モジュールの 名前に 入れる"""
    global CFG, ROOT, IMG, IH, IW, GROUND, CXF, CXB, CXS, HEIGHT_M, FG, VIEWX
    ROOT = os.path.abspath(model_dir); CFG = json.load(open(os.path.join(ROOT, 'sheetmodel.json')))
    IMG = np.array(Image.open(os.path.join(ROOT, CFG['sheet'])).convert('RGB')); IH, IW = IMG.shape[:2]
    GROUND = CFG['ground']; CXF, CXS, CXB = CFG['cx']['front'], CFG['cx']['side'], CFG['cx']['back']   # 地面の行、正面・横・うしろの 中心の列
    HEIGHT_M = CFG.get('height_m', 1.5) / (GROUND - CFG['top'])                                         # 1 px → m（頭の てっぺんまで height_m）
    FG = (255 - IMG.astype(int)).max(-1) > CFG.get('fg', 22)                                            # 背景（白）で ない所
    VIEWX = {k: tuple(v) for k, v in CFG['viewx'].items()}
    return CFG


# ---- 測る ----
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
def front_span(y, lo, hi):
    r = run_at('front', y, CXF, lo, hi); return r if r else (CXF - 4, CXF + 4)
def side_span(y, lo, hi, x=None):
    x = CXS if x is None else x
    r = run_at('side', y, x, lo, hi); return r if r else (CXS - 4, CXS + 4)
def width_perp(p, d, lim):
    """正面の絵で 点 p から 軸 d に直角に 前景が つづく はば（左右の 合計の半分）"""
    nx, ny = -d[1], d[0]; tot = 0
    for sgn in (1, -1):
        k = 0
        while k < lim and 0 <= int(p[1] + sgn * ny * k) < IH and FG[int(p[1] + sgn * ny * k), int(p[0] + sgn * nx * k)]: k += 1
        tot += k
    return tot / 2


# ---- 形 ----
PARTS = {}   # 名前 → {'v': [...], 'f': [...], 'parent', 'pivot', 'tex'} と 下の 決まりの 札
#   部品の 札（作りスクリプトが 足す）:
#     'noview': {'right'} など … その 向きの 絵は 使わない        'skip_view': f(vn, xs, ys) → True なら その 向きは 使わない
#     'solid': {面: 色 か 'side'} … 1 色（'side' は 横の絵を そのまま）   'hair': 髪の 面（髪の色の 所からだけ 取る）
#     'twoside': [面] … 裏返した 面を 足す（'twoside_solid': 色 なら 裏は その 1 色）   'double': True … 全部の 面の 裏を 足す（膜）
#     'oref': {面: 点} … 面の 向きの もと（その 点から 外へ）      'orient_axis': (X, Y) … その 縦の 線から 外へ（膜）
#     'grp': {面: 番号} … 同じ 番号の 面は 使う 絵の 向きを 1 つに そろえる（loft が 四角形ごとに 入れる）
#     'occluder': True … 3 面図で 手前に ある 物（かばん など）。見えるかの 点数を 下げない      'no_swatch': True … 横向きでも 1 色に しない
def part(name, parent, pivot, tex='project'):
    PARTS[name] = dict(v=[], f=[], parent=parent, pivot=pivot, tex=tex); return PARTS[name]
def sup(c, p): return math.copysign(abs(c) ** (2 / p), c)
def ring(cx, cy, z, rxl, rxr, ryf, ryb, n, p=2.3, rot=.5):
    """超だ円の 輪（n 点）。rxl/rxr は 人の 右/左 への はば、ryf/ryb は 前/うしろ への はば。p が 大きいほど 角ばる"""
    pts = []
    for k in range(n):
        t = 2 * math.pi * (k + rot) / n; s, c = math.sin(t), math.cos(t)
        pts.append((cx + (rxr if s >= 0 else rxl) * sup(s, p), cy - (ryf if c >= 0 else ryb) * sup(c, p), z))
    return pts
GROUP_N = [0]
def new_group(): GROUP_N[0] += 1; return GROUP_N[0]
def loft(P, rings, closed=True, cap0=True, cap1=True):
    o = len(P['v']); n = len(rings[0])
    for r in rings: P['v'].extend(r)
    m = len(rings); kk = n if closed else n - 1
    for i in range(m - 1):
        for k in range(kk):
            a, b = o + i * n + k, o + i * n + (k + 1) % n; c, d = o + (i + 1) * n + (k + 1) % n, o + (i + 1) * n + k
            P['f'] += [[a, b, c], [a, c, d]]; g = new_group(); P.setdefault('grp', {}).update({len(P['f']) - 2: g, len(P['f']) - 1: g})
    def cap(base):
        cx = np.mean([P['v'][base + k] for k in range(n)], 0); ci = len(P['v']); P['v'].append(tuple(cx))
        for k in range(n): P['f'].append([base + k, base + (k + 1) % n, ci])
    if closed and cap0: cap(o)
    if closed and cap1: cap(o + (m - 1) * n)
def loft_c(P, rings, cens, cap0=True, cap1=True, col=False, solid=None, closed=True):
    """輪を つなぎ、面の 向きの もとを 輪の 中心に する（ふたは 隣の 輪の 中心から 外へ）。
    col: 縦の 列（同じ 方位の 四角形）ごとに 使う絵の向きを 1 つに そろえる（段ごとに 決めると、ななめの面で 横と うしろの絵が まだらに 入った）。
    solid: {段の番号 または 'cap': 色}。その段の面を 1 色にする。closed=False なら 開いた 輪（すそ・膜）"""
    f0 = len(P['f']); n = len(rings[0]); m = len(rings); kk = n if closed else n - 1   # kk: 1 段の 四角形の 数
    loft(P, rings, closed=closed, cap0=cap0, cap1=cap1); o = P.setdefault('oref', {})
    if col:
        gs = [new_group() for _ in range(kk)]
        for i in range(m - 1):
            for k in range(kk): P['grp'][f0 + i * 2 * kk + 2 * k] = P['grp'][f0 + i * 2 * kk + 2 * k + 1] = gs[k]
    for key, colr in (solid or {}).items():
        fs = range(f0 + (m - 1) * 2 * kk, len(P['f'])) if key == 'cap' else range(f0 + key * 2 * kk, f0 + (key + 1) * 2 * kk)
        P.setdefault('solid', {}).update({j: colr for j in fs})
    for j in range(f0, len(P['f'])):
        q = j - f0; i = q // (2 * kk)
        if i < m - 1: o[j] = (np.array(cens[i], float) + np.array(cens[i + 1], float)) / 2
        else: o[j] = np.array(cens[1] if (cap0 and q - (m - 1) * 2 * kk < n) else cens[-2], float)
def orient_vote(P, i0, ref):
    """i0 から あとの面（1 つの loft で 巻きが そろっている）を、ref から 外向きが 多い向きに そろえて 決める"""
    V = np.array(P['v'], float); s = 0
    for i in range(i0, len(P['f'])):
        a, b, c = V[P['f'][i]]; m = (a + b + c) / 3; s += np.dot(np.cross(b - a, c - a), m - ref)
    if s < 0:
        for i in range(i0, len(P['f'])): f = P['f'][i]; f[1], f[2] = f[2], f[1]
    P.setdefault('fixed', set()).update(range(i0, len(P['f'])))
def zip_band(P, A, B):
    """輪 A と 輪 B（どちらも (点の番号, 方位) の一覧で 方位の順）を 三角形で つなぐ。点の数が ちがってよい"""
    a0 = min(range(len(A)), key=lambda i: A[i][1]); b0 = min(range(len(B)), key=lambda i: B[i][1])
    A = A[a0:] + A[:a0]; B = B[b0:] + B[:b0]
    ang = lambda L, i: L[i % len(L)][1] + 2 * math.pi * (i // len(L))
    i = j = 0
    while i < len(A) or j < len(B):
        if j >= len(B) or (i < len(A) and ang(A, i + 1) <= ang(B, j + 1)):
            P['f'].append([A[i % len(A)][0], A[(i + 1) % len(A)][0], B[j % len(B)][0]]); i += 1
        else:
            P['f'].append([A[i % len(A)][0], B[(j + 1) % len(B)][0], B[j % len(B)][0]]); j += 1
def body_rings(zs, fspec, sspec, n, p=2.3):
    """fspec(y) → (左はし, 右はし)（正面の絵の列）、sspec(y) → (前はし, うしろはし)（横の絵の列）。人の左右で 対称にする"""
    rings = []
    for y in zs:
        a, b = fspec(y); f, bk = sspec(y); hw = max(CXF - a, b - CXF)
        rings.append(ring(0, 0, GROUND - y, hw, hw, CXS - f, bk - CXS, n, p))
    return rings
def arm_tube(P, pts, rclamp, n=8, yoffs=None, flat=1.0, depth_y=8):
    """正面の絵の 点（x, y）を むすぶ 筒。太さは 正面の絵を 軸に 直角に はかり、rclamp で おさえる。yoffs は 点ごとの 前後（Y）"""
    A = [np.array(q, float) for q in pts]; rings = []; yoffs = yoffs or [depth_y] * len(pts)
    for i, c in enumerate(A):
        d = A[min(i + 1, len(A) - 1)] - A[max(i - 1, 0)]; d /= np.linalg.norm(d)
        r = min(width_perp(c, d, 60), rclamp[i]); X = c[0] - CXF; Z = GROUND - c[1]
        dx, dz = d[0], -d[1]; sx, sz = dz, -dx                   # 軸に直角（X Z 面の中）
        rings.append([(X + sx * r * math.cos(t), yoffs[i] + r * flat * math.sin(t), Z + sz * r * math.cos(t))
                      for t in (2 * math.pi * (k + .5) / n for k in range(n))])
    loft(P, rings)
def limb_mesh(P, sg, spec, n=8, p=2.4):
    """spec（(x, y, 左右の 半分, 前後の 半分, 前後の 中心 Y)。人の 右がわの 正面の絵の 列・行）の 輪を つないだ 筒（両はしは 平らに 閉じる）。
    sg は −1 で 人の右、1 で 左（左右を うつす）。面の 向きは 筒の 軸から 外へ"""
    pts = [(-sg * (x - CXF), GROUND - y) for x, y, *_ in spec]; rings, cen = [], []
    for i, (x, y, hx, hy, yc) in enumerate(spec):
        a, b = np.array(pts[max(i - 1, 0)]), np.array(pts[min(i + 1, len(pts) - 1)]); d = (b - a) / np.linalg.norm(b - a)
        sx, sz = d[1], -d[0]; X, Z = pts[i]
        rings.append([(X + sx * hx * sup(math.cos(t), p), yc + hy * sup(math.sin(t), p), Z + sz * hx * sup(math.cos(t), p))
                      for t in (2 * math.pi * (k + .5) / n for k in range(n))]); cen.append(np.array([X, yc, Z]))
    f0 = len(P['f']); loft(P, rings); m = len(rings)
    for j in range(f0, len(P['f'])):
        q = j - f0; i = q // (2 * n)
        P.setdefault('oref', {})[j] = (cen[i] + cen[i + 1]) / 2 if i < m - 1 else (cen[1] if j < len(P['f']) - n else cen[-2])
def seg(a, b, ts): return [(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t) for t in ts]
def segy(a, b, ts): return [a + (b - a) * t for t in ts]
def surf_y(R, X, front, normal=False):
    """輪（点の 並び）の 辺と、X の 縦線の 交わりの Y（front なら いちばん 前、でなければ いちばん うしろ）。normal なら その 辺の 外向きの 向きも"""
    hit = []
    for a, b in zip(R, np.roll(R, -1, 0)):
        if (a[0] - X) * (b[0] - X) <= 0 and a[0] != b[0]:
            t = b - a; nv = np.array([t[1], -t[0]]); nv /= np.linalg.norm(nv)
            hit.append((a[1] + (b[1] - a[1]) * (X - a[0]) / (b[0] - a[0]), nv))
    if not hit: return None
    Y, nv = (min if front else max)(hit, key=lambda h: h[0])
    if nv[1] * (-1 if front else 1) < 0: nv = -nv
    return (Y, nv) if normal else Y
def ring_at(RS, YS, y):
    """高さ y で、上下の 輪を 点ごとに まぜた 輪（RS は XY の 点の 配列の 一覧、YS は その 絵の 行）"""
    for (y0, A), (y1, B) in zip(zip(YS, RS), zip(YS[1:], RS[1:])):
        if y0 <= y <= y1: t = (y - y0) / (y1 - y0); return A * (1 - t) + B * t
    return RS[0] if y < YS[0] else RS[-1]
def strap_band(P, path, nrm, w, th=3.):
    """path（点の 一覧）に そった はば w・厚み th の 帯。nrm は 点ごとの のる 面の 外向き（XY）。帯は 面に 寝かせる"""
    path = np.array(path, float); rings, cens = [], []
    for i, q in enumerate(path):
        t = path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]; t /= np.linalg.norm(t)
        n3 = np.array([*nrm[i], 0.]); sd = np.cross(n3, t); sd /= np.linalg.norm(sd); n3 = np.cross(t, sd); n3 /= np.linalg.norm(n3)
        if np.dot(n3[:2], nrm[i]) < 0: n3 = -n3
        rings.append([tuple(q + sd * w / 2 + n3 * th / 2), tuple(q - sd * w / 2 + n3 * th / 2), tuple(q - sd * w / 2 - n3 * th / 2), tuple(q + sd * w / 2 - n3 * th / 2)]); cens.append(tuple(q - n3 * 20))
    loft_c(P, rings, cens)
def inside_ring(P, R):
    """XY の 点 P が 輪 R（XY の 点の 並び。開いた 輪は はしと はしを むすんで 閉じる）の 中か（偶奇）"""
    x, y = P; c = False
    for a, b in zip(R, np.roll(R, -1, 0)):
        if (a[1] > y) != (b[1] > y) and x < a[0] + (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1]): c = not c
    return c
def clearance(pts, R, d, step=.5, lim=200):
    """点（XY）の どれもが 輪 R の 外に 出るまで、向き d（XY）へ どれだけ 動かせば よいか。重なる 部品（マントの 上の かばん など）の 置き場所を 数で 決める"""
    d = np.array(d, float); need = 0.
    for p in pts:
        s = 0.
        while s < lim and inside_ring(np.array(p, float) + d * s, R): s += step
        need = max(need, s)
    return need


# ---- 色と 書き出し ----
VIEW_W = {'front': 1.35, 'back': 1.1, 'left': 1.0, 'right': .7}   # 正面の絵を いちばん 信じる
HAIR_W = {'front': 1.0, 'back': 1.0, 'left': 1.0, 'right': .85}   # 髪は いちばん 向いている絵を使う
BW = ((1/3, 1/3), (.6, .2), (.2, .6), (.2, .2), (.45, .45), (.1, .45), (.45, .1))   # 三角形の 中の 色を 取る 点（重心座標）


class Rules:
    """人ごとの 色の 決まり。作りスクリプトで 受けついで、いる 関数だけ 書く（R は finish の 中の ようす、F は 1 つの 面）。
    prep(R):            テクスチャ R.tex を 直す（描いてある 物を 消す・専用の 絵 Patch を 作る）。色見本は R.add_swatch(色) で 足せる
    occlusion(nm, P, vn, pts) → (手前の 物に かさなる 割合, そのうち 横で 手が 前の 割合)。かさなる 所は 点数を 下げる
    pre(F, R):          面を 決める 前に F.sol（1 色・'side'）や F.vn・F.xs・F.ys・F.cos を 変える
    special(F, R) → True なら この 面は 決めた（1 色・専用の 絵 など）。ふつうの 1 色の 決まりより 先
    post(F, R):         さいごに F.xs・F.ys・R.dbg を 変える（箱の 面ごとに 絵を 写す かばん など）"""
    def prep(self, R): pass
    def occlusion(self, nm, P, vn, pts): return 0., 0.
    def pre(self, F, R): pass
    def special(self, F, R): return False
    def post(self, F, R): pass


class Patch:
    """テクスチャの 下に 足す 専用の 絵（3 面図の x0〜x1・y0〜y1 を 写して 直した 物）。faces の 面は、絵の 座標の まま UV を 書けば ここを 指す"""
    def __init__(self, img, x0, y0):
        self.img, self.x0, self.y0 = img, x0, y0; self.h, self.w = img.shape[:2]; self.faces = set(); self.at = 0


class State:
    pass


def world(P):   # 部品の点（ここでは まだ 動かしていないので そのまま）
    return np.array(P['v'], float)


def diffuse(img, known, steps, dirs=((1, 0), (-1, 0), (0, 1), (0, -1))):
    """known で ない 画素を、まわりの known の 平均で 外から 内へ うめる（img を その場で 書きかえる）"""
    for _ in range(steps):
        if known.all(): break
        acc = np.zeros_like(img); cnt = np.zeros(known.shape, np.float32)
        for dy, dx in dirs:
            sk = np.roll(np.roll(known, dy, 0), dx, 1); st = np.roll(np.roll(img, dy, 0), dx, 1); acc += st * sk[..., None]; cnt += sk
        grow = (~known) & (cnt > 0); img[grow] = acc[grow] / cnt[grow][:, None]; known |= grow
    return img


def finish(rules=None, view_w=None, hair_w=None):
    """部品を 仕上げて <out>.png と <out>.json を 書く。もどり値 R は 確かめの 道具（probe.py）が 使う"""
    rules = rules or Rules(); view_w = view_w or VIEW_W; hair_w = hair_w or HAIR_W
    R = State(); R.patches = []; LAST[0] = R
    # ---- 面の向きを外にそろえる（部品の中心から 外へ）----
    for P in PARTS.values():
        V = np.array(P['v'], float); c = V.mean(0); ax = P.get('orient_axis'); fixed = P.get('fixed', set()); oref = P.get('oref', {})
        for fi, f in enumerate(P['f']):
            if fi in fixed: continue   # 1 つの loft ごとに もう そろえた面
            a, b, cc = V[f]; n = np.cross(b - a, cc - a); m = (a + b + cc) / 3
            ref = (m - np.array([ax[0], ax[1], m[2]])) if ax is not None else (m - oref[fi]) if fi in oref else (m - c)
            if np.dot(n, ref) < 0: f[1], f[2] = f[2], f[1]
    for P in PARTS.values():
        P['f'] += [[P['f'][i][0], P['f'][i][2], P['f'][i][1]] for i in P.get('twoside', [])]
    for P in PARTS.values():
        if 'twoside_solid' in P:
            n_ = len(P['f']) - len(P['twoside']); P.setdefault('solid', {}).update({n_ + k: P['twoside_solid'] for k in range(len(P['twoside']))})
    for P in PARTS.values():   # 膜の 裏: 表の 面を 裏返して 足す（両面の 材質は 使わない）
        if P.get('double'): P['f'] += [[f[0], f[2], f[1]] for f in list(P['f'])]

    # ---- 見える向きを調べる（向きごとの Z バッファ）----
    VIEWS = {   # 名前: (絵, 絵の上の x を 求める式, 人から カメラへの向き（面の法線と くらべる）, 奥行き（大きいほど手前）)
        'front': ('front', lambda X, Y: CXF + X, np.array([0, -1, 0]), lambda X, Y: -Y),
        'back': ('back', lambda X, Y: CXB - X, np.array([0, 1, 0]), lambda X, Y: Y),
        'left': ('side', lambda X, Y: CXS + Y, np.array([1, 0, 0]), lambda X, Y: X),
        'right': ('side', lambda X, Y: CXS + Y, np.array([-1, 0, 0]), lambda X, Y: -X),
    }
    ALL = [(nm, i) for nm, P in PARTS.items() for i in range(len(P['f']))]
    ZB, ZD = {}, {}
    for vn, (_, fx, _, dep) in VIEWS.items():
        zb = np.full((IH, IW), -1e9); owner = np.full((IH, IW), -1, np.int64)
        for gi, (nm, fi) in enumerate(ALL):
            P = PARTS[nm]; V = world(P)[P['f'][fi]]
            xs = np.array([fx(v[0], v[1]) for v in V]); ys = GROUND - V[:, 2]; ds = np.array([dep(v[0], v[1]) for v in V])
            x0, x1 = int(max(0, xs.min())), int(min(IW - 1, xs.max()) + 1); y0, y1 = int(max(0, ys.min())), int(min(IH - 1, ys.max()) + 1)
            if x1 <= x0 or y1 <= y0: continue
            gx, gy = np.meshgrid(np.arange(x0, x1) + .5, np.arange(y0, y1) + .5)
            (ax_, ay), (bx_, by_), (cx_, cy_) = zip(xs, ys)
            den = (by_ - cy_) * (ax_ - cx_) + (cx_ - bx_) * (ay - cy_)
            if abs(den) < 1e-9: continue
            w0 = ((by_ - cy_) * (gx - cx_) + (cx_ - bx_) * (gy - cy_)) / den; w1 = ((cy_ - ay) * (gx - cx_) + (ax_ - cx_) * (gy - cy_)) / den; w2 = 1 - w0 - w1
            inside = (w0 >= -.01) & (w1 >= -.01) & (w2 >= -.01); d = w0 * ds[0] + w1 * ds[1] + w2 * ds[2]
            sub = zb[y0:y1, x0:x1]; so = owner[y0:y1, x0:x1]; upd = inside & (d > sub); sub[upd] = d[upd]; so[upd] = gi
        ZB[vn] = owner; ZD[vn] = zb
    R.VIEWS, R.ALL, R.ZB, R.ZD = VIEWS, ALL, ZB, ZD

    # ---- テクスチャ: 3 面図の絵。背景の白は まわりの前景の色で うめる（ふちに 白が にじまないように）----
    tex = IMG.astype(np.float32).copy()
    pale = Image.fromarray(((255 - IMG.astype(int)).max(-1) <= 40).astype(np.uint8) * 255).copy()   # 白っぽい所（copy しないと 塗りつぶしが 効かない）
    ImageDraw.floodfill(pale, (0, 0), 128); bgm = np.array(pale) == 128                        # そのうち 外の白と つながった所だけが 背景（白目は 残る）
    for _ in range(2): bgm = bgm | np.roll(bgm, 1, 0) | np.roll(bgm, -1, 0) | np.roll(bgm, 1, 1) | np.roll(bgm, -1, 1)   # ふちの にじみも 背景に
    diffuse(tex, ~bgm, 400, ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, -1), (1, -1), (-1, 1)))
    SWATCH = []   # 1 色の 面の 色（テクスチャの下に 8×8 の色見本として足す）
    TL = tex.mean(-1)
    HAIRM = (TL < 128) & (tex[..., 0] - tex[..., 2] > 15)   # 髪の色の所（見本の 3 面図で 髪は 明るい面でも L 125 まで。はだは 影でも 135 より上）
    def hair_frac(xs, ys):
        return np.mean([HAIRM[min(IH - 1, max(0, int(ys[0] * a + ys[1] * b + ys[2] * (1 - a - b)))), min(IW - 1, max(0, int(xs[0] * a + xs[1] * b + xs[2] * (1 - a - b))))] for a, b in BW])
    def add_swatch(col):
        SWATCH.append(np.array(col, float)); i = len(SWATCH) - 1; per = IW // 8
        return 4 + 8 * (i % per), IH + 4 + 8 * (i // per)
    def swatch(view_fx_pts, hair=False):
        """絵の上の 三角形（xs, ys）の中の いくつかの点の 平均の色を 色見本にして、その まん中の位置を返す。hair なら 髪の色の点だけ"""
        xs, ys = view_fx_pts[:2]; nz = view_fx_pts[2] if len(view_fx_pts) > 2 else 0; cols = []
        if abs(nz) > .3:   # 下向きの面（前がみの うら など）は 上の ふちの 物の色、上向きの面（肩の上 など）は 下の ふちの 物の色
            k = int(np.argmin(ys)) if nz < 0 else int(np.argmax(ys)); xs = [xs[i] * .25 + xs[k] * .75 for i in range(3)]; ys = [ys[i] * .25 + ys[k] * .75 for i in range(3)]
        for w0, w1 in BW:
            x = xs[0] * w0 + xs[1] * w1 + xs[2] * (1 - w0 - w1); y = ys[0] * w0 + ys[1] * w1 + ys[2] * (1 - w0 - w1)
            yi, xi = min(IH - 1, max(0, int(y))), min(IW - 1, max(0, int(x)))
            if not hair or HAIRM[yi, xi]: cols.append(tex[yi, xi])
        return add_swatch(np.mean(cols, 0) if cols else np.array(CFG.get('swatch_default', [105., 71, 49]), float))
    SOLID_UV = {}
    def solid_uv(col):
        if col not in SOLID_UV: SOLID_UV[col] = add_swatch(col)
        return SOLID_UV[col]
    uv_out = {}; dbg = {}
    FC = CFG.get('face'); FACE_AT = None   # 顔の 目・まゆ・口の 範囲（少し 広げる）
    if FC:
        boxes = [(e['x0'] - 3, e['y0'] - 4, e['x1'] + 3, e['y1'] + 3) for e in FC['eyes']] + [(b['x0'] - 2, b['yb'] - b.get('th', 9) - 9, b['x1'] + 2, b['yb'] + 2) for b in FC['brows']]
        boxes += [(m['x0'] - 4, m['y0'] - 4, m['x1'] + 4, m['y1'] + 6) for m in (FC['mouth'], FC['lip'])]
        FACE_AT = lambda x, y: any(a <= x <= c and b <= y <= d for a, b, c, d in boxes)
    R.tex, R.SWATCH, R.HAIRM, R.hair_frac, R.add_swatch, R.swatch, R.solid_uv, R.uv, R.dbg = tex, SWATCH, HAIRM, hair_frac, add_swatch, swatch, solid_uv, uv_out, dbg
    rules.prep(R)

    # 1 回め: 面ごと・向きごとの 点数。2 回め: 四角形（2 つの三角形）ごとに 点数を足して 向きを 1 つに決める（三角形ごとに 決めると はしご状の すじになる）
    CAND = {}; R.CAND = CAND
    for gi, (nm, fi) in enumerate(ALL):
        P = PARTS[nm]; V = world(P)[P['f'][fi]]; n = np.cross(V[1] - V[0], V[2] - V[0]); n /= (np.linalg.norm(n) + 1e-9)
        CAND[(nm, fi)] = {}; occ = P.get('occluder'); skip = P.get('skip_view')
        for vn, (_, fx, vd, _) in VIEWS.items():
            if vn in P.get('noview', ()): continue
            cos = float(np.dot(n, vd))       # 面が その向きの カメラを向く度合い（vd は 人から カメラへの向き）
            if cos <= .02: continue
            xs = [fx(v[0], v[1]) for v in V]; ys = [GROUND - v[2] for v in V]; pts = list(zip(xs, ys)) + [(np.mean(xs), np.mean(ys))]
            if skip and skip(vn, xs, ys): continue
            if vn == 'right':   # 右横は 横の絵を うらがえして使う。左右を入れかえた面が 左横の絵で 見えているか（奥行きで くらべる）
                hairf = fi in P.get('hair', ())   # 髪は 左右で 形が ちがう: 左横の絵で 見えている面と 同じ深さ（±6 px）の所だけ 使う
                vis = sum(1 for (x, y), v in zip(pts, list(V) + [V.mean(0)]) if 0 <= int(y) < IH and 0 <= int(x) < IW and -v[0] >= ZD['left'][int(y), int(x)] - 3
                          and (not hairf or -v[0] <= ZD['left'][int(y), int(x)] + 6)) / len(pts)
            else:
                vis = sum(1 for x, y in pts if 0 <= int(y) < IH and 0 <= int(x) < IW and ZB[vn][int(y), int(x)] == gi) / len(pts)
            inocc, inhand = rules.occlusion(nm, P, vn, pts)   # 絵で 手前の 物（かばん・手）に かさなる 割合
            if not occ and (vn == 'right' or vis < .5): vis = vis * (1 - inocc)
            k_occ = .25 if not occ and inocc > .3 else 1
            if occ: vis = 1.0
            sc = max(cos * k_occ, 0) ** 1.5 * (.1 + vis) * (hair_w if fi in P.get('hair', ()) else view_w)[vn]
            if fi in P.get('hair', ()): sc *= (.05 + .95 * hair_frac(xs, ys)) ** 2   # 髪の面は 絵の 髪の色の所から取る
            CAND[(nm, fi)][vn] = (sc, vn, xs, ys, cos, inocc, inhand)
    GSUM = {}
    for (nm, fi), c in CAND.items():
        g = (nm, PARTS[nm].get('grp', {}).get(fi, -1 - fi))
        for vn, t in c.items(): GSUM.setdefault(g, {}).setdefault(vn, 0); GSUM[g][vn] += t[0]
    for gi, (nm, fi) in enumerate(ALL):
        P = PARTS[nm]; V = world(P)[P['f'][fi]]; n = np.cross(V[1] - V[0], V[2] - V[0]); n /= (np.linalg.norm(n) + 1e-9)
        g = (nm, P.get('grp', {}).get(fi, -1 - fi)); c = CAND[(nm, fi)]; best = None
        if c:
            vn = max((v for v in GSUM[g] if v in c), key=lambda v: GSUM[g][v], default=None) or max(c, key=lambda v: c[v][0]); best = c[vn]
        if best is None:   # どの向きからも 裏（ほぼ ない）
            vn = 'front'; xs = [CXF + v[0] for v in V]; ys = [GROUND - v[2] for v in V]; best = (0, vn, xs, ys, 0, 0, 0)
        F = State(); F.nm, F.fi, F.P, F.V, F.n = nm, fi, P, V, n
        _, F.vn, F.xs, F.ys, F.cos, F.inocc, F.inhand = best
        F.sol = P.get('solid', {}).get(fi)
        if FACE_AT and nm == 'head' and F.vn != 'front' and fi not in P.get('hair', ()) and -n[1] > .1:
            # 表情を 動かす 人（sheetmodel.json に face）: 目・まゆ・口に かかる 頭の 面は、正面の絵を 写す（face.js は 正面の絵の 顔だけを 描き直す。
            #   3 面図の 顔が 少し 横を 向いて いると、目じりの 面が 横の絵を 選び、その 目だけ 表情が 変わらず、目の 中に つぎめが 出た）
            fx = [CXF + v[0] for v in V]; fy = [GROUND - v[2] for v in V]
            if any(FACE_AT(x, y) for x, y in list(zip(fx, fy)) + [(np.mean(fx), np.mean(fy))]):
                F.vn = 'front'; F.xs, F.ys = fx, fy; F.cos = max(float(-n[1]), .31)
        rules.pre(F, R)
        if F.sol == 'side':   # 横の絵を そのまま 写す（右がわは うらがえし）
            F.vn = 'left' if np.mean(V[:, 0]) >= 0 else 'right'; F.xs = [CXS + v[1] for v in V]; F.ys = [GROUND - v[2] for v in V]; F.cos = 1
        elif F.sol is not None:
            mx, my = solid_uv(F.sol); F.xs = [mx] * 3; F.ys = [my] * 3; F.cos = 0
        elif rules.special(F, R): pass
        elif fi in P.get('hair', ()) and hair_frac(F.xs, F.ys) < .75:   # 髪の面なのに 絵では はだ（毛先の ふちの 細い三角形など）: 髪の色の点だけの 1 色
            mx, my = swatch((F.xs, F.ys, n[2]), True); F.xs = [mx] * 3; F.ys = [my] * 3
        elif F.cos < .3 and not P.get('no_swatch'):   # ほぼ横向きの面は、絵を 引きのばさず 1 色にする
            mx, my = swatch((F.xs, F.ys, n[2]), fi in P.get('hair', ())); F.xs = [mx] * 3; F.ys = [my] * 3   # 絵の上の 細い三角形の中の 平均の色
        dbg[(nm, fi)] = ['front', 'back', 'left', 'right'].index(F.vn) + (4 if F.cos < .3 else 0)
        rules.post(F, R)
        uv_out[(nm, fi)] = list(zip(F.xs, F.ys))

    # 色見本と 専用の 絵を テクスチャの下に足して 書き出す。UV は 0〜1 に
    name = CFG.get('out', 'model'); per = IW // 8; TS = IH + 8 * ((len(SWATCH) + per - 1) // per); TH = TS + max([p.h for p in R.patches] or [0])
    full = np.zeros((TH, IW, 3), np.float32); full[:IH] = tex; at = 0
    for p in R.patches:
        full[TS:TS + p.h, at:at + p.w] = p.img; p.at = at; at += p.w + 4
    for p in R.patches:
        for k_ in p.faces: uv_out[k_] = [(x - p.x0 + p.at, y - p.y0 + TS) for x, y in uv_out[k_]]
    for i, c in enumerate(SWATCH): full[IH + 8 * (i // per): IH + 8 * (i // per) + 8, 8 * (i % per): 8 * (i % per) + 8] = c
    Image.fromarray(full.clip(0, 255).astype(np.uint8)).save(os.path.join(ROOT, name + '.png'))
    for k_, v_ in uv_out.items(): uv_out[k_] = [(x / IW, 1 - y / TH) for x, y in v_]

    # ---- 書き出し: 部品ごとに 関節（pivot）からの 位置。three.js の向き（x＝人の左、y＝上、z＝前）・m ----
    def to3(p): return [round(p[0] * HEIGHT_M, 4), round(p[2] * HEIGHT_M, 4), round(-p[1] * HEIGHT_M, 4)]
    ROOT_PIVOT = (0, 0, GROUND - CFG['root_y'])   # 腰
    out = {'texture': name + '.png', 'parts': []}; tris = 0
    for nm, P in PARTS.items():
        piv = np.array(P['pivot'], float); pos, uv = [], []
        for fi, f in enumerate(P['f']):
            for k, vi in enumerate(f):
                pos += to3(np.array(P['v'][vi]) - piv); uv += [round(c, 5) for c in uv_out[(nm, fi)][k]]
        pp = PARTS[P['parent']]['pivot'] if P['parent'] in PARTS else ROOT_PIVOT
        out['parts'].append({'name': nm, 'parent': P['parent'], 'at': to3(np.array(P['pivot'], float) - np.array(pp, float)), 'pos': pos, 'uv': uv, 'view': [dbg[(nm, fi)] for fi in range(len(P['f']))]})
        tris += len(P['f'])
    out['root'] = to3(ROOT_PIVOT); out['tris'] = tris
    out['sheet'] = dict(src=CFG['sheet'], W=IW, H=IH, CXF=CXF, CXS=CXS, CXB=CXB, GROUND=GROUND, s=HEIGHT_M, top=CFG['top'],
                        cols=[list(VIEWX[k]) for k in ('front', 'side', 'back')])   # cols: 調整室の ?v=sheet で 正面・横・うしろを 切る 列
    if CFG.get('face'): out['face'] = CFG['face']   # 顔（表情を 動かす 目・まゆ・口の 場所。face.js の 書き方）。rig.js が 読む
    json.dump(out, open(os.path.join(ROOT, name + '.json'), 'w'), separators=(',', ':'))
    print('三角形', tris, '部品', len(PARTS))

    if '--check' in sys.argv:   # 形を 3 面図に重ねた絵（正面・横・うしろ の 面の線）
        im = Image.fromarray(IMG).convert('RGB'); d = ImageDraw.Draw(im)
        for nm, P in PARTS.items():
            V = np.array(P['v'])
            for f in P['f']:
                for vn, col in (('front', (255, 0, 0)), ('left', (0, 0, 255)), ('back', (0, 160, 0))):
                    fx = VIEWS[vn][1]; pts = [(fx(V[i][0], V[i][1]), GROUND - V[i][2]) for i in f]; d.polygon(pts, outline=col)
        os.makedirs(os.path.join(REPO, 'tools', 'out'), exist_ok=True)
        im.save(os.path.join(REPO, 'tools', 'out', name + '-check.png'))
    return R


LAST = [None]   # さいごの finish の ようす（probe.py が 読む）
