# 3 面図（正面・横・うしろ を 1 枚に ならべた絵）から、人の形（部品ごとの少ない面）を作る ─ 3 段の 1 段め
#
#   python3 game-looks-17/blender/turn_shape.py <3 面図の絵> [作業フォルダ] [--lod low|dense]
#   python3 game-looks-17/blender/turn_paint.py <3 面図の絵> [作業フォルダ] [--lod low|dense]
#   blender -b --factory-startup --python game-looks-17/blender/turn_glb.py -- [作業フォルダ] game-looks-17/models/hero-turn.glb [--lod low|dense]
#   確かめ: python3 game-looks-17/blender/turn_compare.py <3 面図の絵> … できたモデルの 3 面図を 撮って、ベースの絵と くらべる絵を 作業フォルダに出す
#
#   --lod low（既定）は 少ない面（約 1,400 三角形）、dense は 細かい面（約 7,500 三角形。前の版。models/hero-turn-dense.glb）。
#   作業フォルダの既定は game-looks-17/blender/work/（.gitignore 済み。3 面図の絵も ここに置き、リポジトリには入れない）。
#   この段の出力: masks.npz（3 つの絵の りんかく）・parts{-dense}.json（部品の形）・check{-dense}.png（形を絵に重ねた物。赤＝はみ出し、青＝たりない）
#
# 形の作り方: 部品（頭・かみ・胴・腕・足・ブーツ・剣…）ごとに、高さ Z ごとの 輪（超だ円）を、
#   正面の絵の はば と 横の絵の おくゆき に合わせて置き、上下に つなぐ。色は 2 段め（turn_paint.py）で 絵を うつす。
#   少ない面では、細かく はかった輪から「はば・おくゆき が 直線で つないでも 3 px 以上 ずれない」ように 輪を間引き（関節の高さは 残す）、
#   1 つの輪の点も 6〜12 に へらす（正面の はば・横の おくゆき の いちばん外は 点か 辺に のせる）。腕は 腕の向きに 直角な輪の筒にする。
#   上うで・ひじ・前うでは 図より 少し 細くする（ARM_THIN。肩の ふくらみと 手首の そで口・手は 図のまま。絵は 図の太さで うつし、形だけ 細く）。
#   手は べつの部品（hand_low）で、手のひらと 指を 1 つの かたまり、親指を べつの 小さな筒にする（てぶくろの ミトン。指 1 本ずつは 作らない）。
# 単位は 絵の画素（px）。X＝正面の絵の右＝人の左手がわ、Y＝うしろ（前は −）、Z＝上。地面 Z=0。
# 絵の中の位置（正面の中心 x=246、うしろ 1025.5、横 650、地面 y=781）や 部品の表は、持ち主の 3 面図（主人公）に合わせて はかった物。
import numpy as np, json, math, sys, os
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
GROUND = 781; CXF, CXB, CXS = 246, 1025.5, 650
BG = 146                                                   # 絵の 背景の灰色
VIEWS = (('front', (0, 500)), ('side', (500, 800)), ('back', (800, 1264)))
MF = MS = MB = None
LOD = 'low'   # 'low'（少ない面）か 'dense'（細かい面）
def sfx(): return '' if LOD == 'low' else '-dense'   # 作業ファイルの名前の しっぽ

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
def ring_low(cx, cy, z, rxl, rxr, ryf, ryb, n, pf=2.0, pb=2.0):
    """少ない面の輪。左右の いちばん外（正面の絵の はば）には 必ず点を置く。n が 4 の倍数なら 前後の いちばん外にも点。
    6 角のときは 前後が 辺になるので、おくゆきを 1/cos30° 倍して 辺を 横の絵の おくゆきに合わせる"""
    rot = 0.0 if n % 4 == 0 else 0.5; ky = 1.0 if n % 4 == 0 else 1 / math.cos(math.pi / n); pts = []
    for k in range(n):
        t = 2 * math.pi * (k + rot) / n; s, c = math.sin(t), math.cos(t); p = pf if c >= 0 else pb
        pts.append((cx + (rxr if s >= 0 else rxl) * sup(s, p), cy - (ryf if c >= 0 else ryb) * sup(c, p) * ky, z))
    return pts
def pick_rings(zs, vecs, tol, keep_z=()):
    """細かい輪の並び（zs と 形の数 vecs）から、間を直線で つないでも どの数も tol px 以上 ずれない ように 輪を残す
    （両はしと、keep_z に いちばん近い輪は 必ず残す）。残す輪の番号を返す"""
    zs = np.asarray(zs, float); vs = np.asarray(vecs, float); keep = {0, len(zs) - 1}
    for kz in keep_z: keep.add(int(np.argmin(np.abs(zs - kz))))
    def dp(i, j):
        if j <= i + 1: return
        t = (zs[i + 1:j] - zs[i]) / (zs[j] - zs[i]); err = np.abs(vs[i + 1:j] - (vs[i] + (vs[j] - vs[i]) * t[:, None])).max(1); k = int(np.argmax(err))
        if err[k] > tol: keep.add(i + 1 + k); dp(i, i + 1 + k); dp(i + 1 + k, j)
    ks = sorted(keep)
    for a, b in zip(ks, ks[1:]): dp(a, b)
    return sorted(keep)
RINGS = {}
MOVE = {}   # 書き出す 形だけ 動かす点（点の番号 → 位置。少ない面の 細い腕）。絵を うつすのは 元の 位置（V）
def emit(name, specs, n_dense, n_low, tol=3, keep_z=(), cap0=True, cap1=True):
    """specs: [(z, (cx, cy, rxl, rxr, ryf, ryb), pf, pb)]（z の順）。細かい面は そのまま、少ない面は 輪を間引いて 点もへらす"""
    if LOD == 'dense':
        rings = [ring_pts(c[0], c[1], z, c[2], c[3], c[4], c[5], n_dense, pf=pf, pb=pb) for z, c, pf, pb in specs]; n = n_dense
    else:
        idx = pick_rings([sp[0] for sp in specs], [sp[1] for sp in specs], tol, keep_z)
        rings = [ring_low(c[0], c[1], z, c[2], c[3], c[4], c[5], n_low, pf, pb) for z, c, pf, pb in (specs[i] for i in idx)]; n = n_low
        RINGS[name] = [round(specs[i][0]) for i in idx]
    add_part(name, *loft(rings, n, cap0, cap1))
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
FACE_YF_BASE = [(z, y) for z, y in FACE_YF if not 552 <= z <= 576]   # はなを のぞいた 顔の前の面（目の高さが少し くぼみ、まゆが出る）
HEAD_COLS = [0, .22, .55, .85, 1.0]   # 少ない面の頭の 顔の前の 列（はば に対する 割合）: まん中（はなの すじ）・はなの横・目・目の外・横
HEAD_Z = [519, 532, 548, 564, 578, 592, 608, 630, 665]   # 輪の高さ: あご先・あご・口・はなの先・目の下・目の上・まゆ・ひたい・頭の上
HEAD_FEAT = {   # 顔の 凹凸。(輪の高さ, 列の番号 1〜3) → うしろへ ずらす px（−は 前へ）。横の絵の 横顔の線（まん中の列）は 変えない
    (578, 1): 2.0, (578, 2): 2.5, (592, 1): 2.0, (592, 2): 2.5,   # 目の くぼみ（はなの横と 目の まん中）。まん中の列との差で はなすじが 目の間に通る
    (564, 3): -1.5, (578, 3): -1.5,                                # ほお骨（目の外の下を 少し前へ）
}
def head_low():
    """少ない面の頭: 顔の前に 列を あつめ、うしろは 1 点（かみの下）。まん中の すじだけ 横の絵の 横顔の線（はな・あご）を通し、
    ほかの列は はなを のぞいた 面に置き（はなが 前に出て、目の高さが 少し くぼみ、まゆが出る）、目の くぼみと ほお骨を 足す（HEAD_FEAT）。
    頭の上は かみの下なので とがりの 1 点で とじる"""
    rings = []
    for z in HEAD_Z:
        w = interp(FACE_W, z); yc = interp(FACE_YF, z); yf = interp(FACE_YF_BASE, z); yb = interp(FACE_YB, z); cy = (yf + yb) / 2; pw = 2.7
        front = [(f * w, yc if f == 0 else cy - (cy - yf) * (1 - f ** pw) ** (1 / pw) + HEAD_FEAT.get((z, i), 0)) for i, f in enumerate(HEAD_COLS)]
        ring = front + [(0, yb)] + [(-x, y) for x, y in reversed(front[1:])]
        rings.append([(x, y, z) for x, y in ring])
    n = len(rings[0]); vs, fs = loft(rings, n, cap0=True, cap1=False); m = len(rings) - 1
    top = len(vs); vs.append((0, (interp(FACE_YF, 705) + interp(FACE_YB, 705)) / 2, 692))   # とがりは かみの下（705 だと 頭の上の へこみから 出る）
    for k in range(n): fs.append([m * n + k, m * n + (k + 1) % n, top])
    RINGS['head'] = HEAD_Z + [705]; add_part('head', vs, fs)
def head():
    if LOD == 'low': return head_low()
    zs = list(range(519, 706, 6)) + [705]; specs = []
    for z in zs:
        w = interp(FACE_W, z); yf = interp(FACE_YF, z); yb = interp(FACE_YB, z); cy = (yf + yb) / 2
        specs.append((z, (0, cy, w, w, cy - yf, yb - cy), 2.7, 2.1))
    emit('head', specs, 16, 8, tol=8)
# =============== かみ（頭より大きい殻。あとで「かみの色でない面」を消す） ===============
HAIRF = HAIRS = None   # 少ない面のときの かみの所（正面・横。turn_masks.py の HMC）
def top_edge(mask, col):   # 絵の りんかくの いちばん上（地面からの px）。となり ±2 列の 中央値
    zs = []
    for c in range(int(round(col)) - 2, int(round(col)) + 3):
        if 0 <= c < mask.shape[1]:
            ys = np.nonzero(mask[:GROUND, c])[0]
            if len(ys): zs.append(GROUND - ys.min())
    return float(np.median(zs)) if zs else 0.0
def hull_top(x, y):   # 頭の上の 高さ: 正面の絵の 上の はし（x の列）と 横の絵の 上の はし（y の列）の 低い方
    return min(top_edge(MF, CXF + x), top_edge(MS, CXS + y))
BANG_Z, BANG_FULL = 600, 640   # 少ない面の 前がみ: BANG_FULL より上の かみの輪は 前を 横の絵の 前がみの いちばん前まで 出し、BANG_Z まで だんだん ひたいへ もどす
                               # （まっすぐ 下まで 出すと、ななめから見て 帽子の つば のように見える。turn_paint.py は BANG_Z より上で 顔に そわせるのを やめる）
def hair():
    """細かい面は 絵の りんかく全体の はば・おくゆきで。少ない面は かみの所だけで はかる
    （首・肩・顔の りんかくの線まで ふくめると、あごの横や 顔の前に 殻が はみ出して、かみの切れはしが残る）"""
    def fr(z):
        if LOD == 'dense': return frun(z, -150, 150)
        y = int(round(GROUND - z)); return runs(HAIRF[y], int(CXF - 150), int(CXF + 150), CXF) if 0 <= y < HAIRF.shape[0] else []
    def sr(z):
        if LOD == 'dense': return srun(z, -130, 135)
        y = int(round(GROUND - z)); rs = runs(HAIRS[y], int(CXS - 130), int(CXS + 135), CXS) if 0 <= y < HAIRS.shape[0] else []
        if z >= 605 or not rs: return rs
        # まゆより下: 横の絵で 頭のうしろに つながる かたまりだけ（顔の前に たれる前がみは 正面の絵では 目の横の かみ。
        #   1 つの輪で 両方を 満たすと、顔の前に かみの板が 浮く）
        main = max(rs, key=lambda r: r[1]); out = [main]
        for r in sorted(rs, key=lambda r: -r[1]):
            if r is not main and r[1] >= out[-1][0] - 6: out.append(r)   # 6 px より せまい すき間は つながりとみなす
        return out
    specs = []; zs = list(range(503, 726, 7))
    for z in zs:
        fx = ext(fr(z)); sy = ext(sr(z))
        # 上下 3 px の中で いちばん外がわ（とげの先を ふくむ）
        for dz in (-3, 3):
            a = ext(fr(z + dz)); b = ext(sr(z + dz))
            if a and fx: fx = (min(fx[0], a[0]), max(fx[1], a[1]))
            if b and sy: sy = (min(sy[0], b[0]), max(sy[1], b[1]))
        if not fx or not sy: continue
        if LOD == 'low':   # 少ない面: 前がみは ひたいに そわせ（顔の前の面から 6 px）、頭の上の方だけ 少し前に ふくらむ（30 px まで）
            sy = (max(sy[0], interp(FACE_YF, z) - (6 if z < 660 else 30)), sy[1])   # （大きな面で ひさしの ように 出ると、横から見て 板に見える）
        cx = (fx[0] + fx[1]) / 2; cy = (sy[0] + sy[1]) / 2; rx = (fx[1] - fx[0]) / 2 + 2; ry = (sy[1] - sy[0]) / 2 + 2
        specs.append((z, (cx, cy, rx, rx, ry, ry), 2.4, 2.4))
    if LOD == 'low':
        # 少ない面: 輪は 決めた高さに 置く（形が急に変わる所で 輪が 混みあうと、細い帯が 横の すじに見える）。
        # はばは 上下 ±16 px の いちばん外（とげの先まで。とげは 絵の すき通しで切りぬく）、前と うしろは 上下 ±12 px の 平均（段を なだらかに）。
        # 前がみの高さ（BANG_Z より上）だけは、前を 横の絵の かみの いちばん前（顔より 40 px ほど前）まで 出す：横から見て 前がみが 前に出る。
        #   正面の絵は 同じ (x, z) を うつすので、正面からの 見えは 変わらない（前がみの とげの あいだは すき通って ひたいが見える）
        def bang_front(z):   # 横の絵の かみ（全部の かたまり）の いちばん前（上下 ±6 px）
            ys = [y for y in range(int(round(GROUND - z)) - 6, int(round(GROUND - z)) + 7) if 0 <= y < HAIRS.shape[0]]
            xs = [np.nonzero(HAIRS[y, CXS - 130:CXS])[0] for y in ys]; xs = [x.min() for x in xs if len(x)]
            return min(xs) - 130 if xs else None
        def ring_at(z):
            # はばを 上下 何 px の いちばん外に するか。えりあしと 耳のうしろ（560 より下）は その高さ ±6（上の 横へ はねた かみの はばを
            #   ひろわない。ひろうと 絵より ふくらんで、はみ出した 面が 消えて 穴が あいた）。頭の上の方（652 より上）は ±4
            w = 6 if z < 560 else 16 if z < 652 else 4
            nb = [sp for sp in specs if abs(sp[0] - z) <= w] or [min(specs, key=lambda sp: abs(sp[0] - z))]
            l = min(c[0] - c[2] for _, c, _, _ in nb); r = max(c[0] + c[3] for _, c, _, _ in nb)
            nf = [sp for sp in nb if abs(sp[0] - z) <= min(w, 12)] or nb
            f = sum(c[1] - c[4] for _, c, _, _ in nf) / len(nf); b = max(c[1] + c[5] for _, c, _, _ in nf)
            if z >= BANG_Z and bang_front(z) is not None:   # 前がみ: BANG_FULL より上は 横の絵の いちばん前まで、その下は ひたいへ もどる（毛先は まゆの上で ひたいに 近づく）
                full = bang_front(z) - 2; t = min(1.0, (z - BANG_Z) / (BANG_FULL - BANG_Z)); f = f + (min(full, f) - f) * t
            return (z, ((l + r) / 2, (f + b) / 2, (r - l) / 2, (r - l) / 2, (b - f) / 2, (b - f) / 2), 2.2, 2.4)
        zs_low = [specs[0][0], 540, 556, 574, 600, 626, 652, 670, 686]; NH = 12   # 12 点（前と うしろの まん中にも 点。頭の上の 分け目を 通す）
        # えりあし（524〜556）は 絵の はばが 下へ 急に せまくなるので 輪を 3 つ（524・540・556）。556 と 574 の あいだが 横へ はねた かみの 下の面
        rings = [ring_low(c[0], c[1], z, c[2], c[3], c[4], c[5], NH, pf, pb) for z, c, pf, pb in map(ring_at, zs_low)]
        # 頭の上: いちばん上の輪から 内へ 2 つの輪と まん中の 1 点。高さは 正面の絵の 上の はし ftop(x) と 横の絵の 上の はし stop(y) の
        #   低い方（2 つの絵の りんかくを 両方 みたす いちばん高い 面）。正面の絵の 上の はしは まん中が へこむ（M の形）ので、
        #   頭の上に 前から うしろへ 分け目の みぞが 通り、正面と うしろから 見て まん中が へこむ。横から見た 上の はしも 絵どおり
        base = rings[-1]; zb = base[0][2]; cxb = sum(q[0] for q in base) / NH; cyb = sum(q[1] for q in base) / NH
        for t in (.66, .33):
            rings.append([(cxb + (x - cxb) * t, cyb + (y - cyb) * t, max(zb + 2, hull_top(cxb + (x - cxb) * t, cyb + (y - cyb) * t))) for x, y, _ in base])
        vs, fs = loft(rings, NH, cap0=False, cap1=False); m = len(rings) - 1; top = len(vs)
        vs.append((cxb, cyb, max(zb + 2, hull_top(cxb, cyb))))
        fs += [[m * NH + k, m * NH + (k + 1) % NH, top] for k in range(NH)]
        RINGS['hair'] = zs_low + ['上']; add_part('hair', vs, fs); return
    emit('hair', specs, 28, 10, tol=11, cap0=False, cap1=True)
# =============== 耳のまわりの かみ（少ない面。耳の前の もみあげと 耳のうしろの かみ。頭の横に そった 板） ===============
# 横の絵では、耳の前（もみあげ）と うしろに かみが 頭に そって たれる。大きな かみの殻は この高さでは いちばん外が 横の 遠くに あり、
#   頭の横には とどかないので、頭の芯の 横の面から 6 px 外に、Y −38〜30・Z 546〜608 の 板を 置く。絵は 横の絵の かみだけ（耳と はだは すき通す）
SIDE_Y, SIDE_Z, SIDE_OFF = [-38, -21, -4, 13, 30], [546, 562, 578, 594, 608], 6
def core_x(Y, z):   # 頭の芯（なめらかな 超だ円。はなの ふくらみは のぞく）の 外がわの x。芯の 前後の はんいの外は 0
    w = interp(FACE_W, z); yf = interp(FACE_YF_BASE, z); yb = interp(FACE_YB, z); cy = (yf + yb) / 2
    t, p = ((cy - Y) / (cy - yf), 2.7) if Y < cy else ((Y - cy) / (yb - cy), 2.1)
    return w * (1 - min(t, 1.0) ** p) ** (1 / p)
def hair_side(sx, name):
    vs = [(sx * (core_x(Y, z) + SIDE_OFF), Y, z) for z in SIDE_Z for Y in SIDE_Y]; n = len(SIDE_Y)
    fs = [[j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i] for j in range(len(SIDE_Z) - 1) for i in range(n - 1)]
    RINGS[name] = SIDE_Z; add_part(name, vs, fs)
# =============== 首 ===============
def neck():
    emit('neck', [(z, (0, 12, 27, 27, 25, 25), 2.0, 2.0) for z in (470, 500, 530)], 10, 6, tol=99)

# =============== 胴（シャツとベスト。はばは 右手がわ（腕の無い がわ）の りんかくから） ===============
TORSO_W = [(268, 77), (281, 74), (293, 73), (305, 70), (317, 68), (329, 65), (341, 59), (353, 57), (365, 55), (377, 52), (389, 50), (401, 52), (413, 51), (425, 57), (440, 60), (455, 62), (470, 63), (485, 62), (497, 58), (503, 46), (507, 30)]
TORSO_YF = [(268, -52), (285, -54), (300, -56), (320, -56), (335, -55), (350, -54), (370, -52), (400, -52), (415, -52), (430, -55), (445, -54), (460, -50), (475, -48), (485, -42), (491, -36), (497, -30), (503, -27), (507, -20)]
TORSO_YB = [(268, 60), (285, 52), (300, 50), (320, 48), (335, 44), (350, 39), (365, 34), (380, 31), (395, 33), (410, 35), (425, 38), (440, 44), (455, 47), (470, 48), (485, 47), (497, 44), (503, 40), (507, 30)]
def torso():
    zs = list(range(268, 500, 9)) + [503, 507]; specs = []
    for z in zs:
        w = interp(TORSO_W, z); yf = interp(TORSO_YF, z); yb = interp(TORSO_YB, z); cy = (yf + yb) / 2
        specs.append((z, (0, cy, w, w, cy - yf, yb - cy), 2.4, 2.4))
    emit('torso', specs, 16, 8, tol=8, keep_z=(286, 340, 410, 468))   # 関節の高さ（足の付け根・こし・むね・肩）は 残す
# =============== 腕（水平の輪を Z ごとに。はばは 正面の絵の うでの run、おくゆきは 横の絵から） ===============
ARM_YC = [(266, -12), (290, -12), (320, -8), (345, 0), (365, 5), (386, 8), (400, 12), (440, 14), (470, 13), (500, 12)]
ARM_YH = [(266, 26), (280, 30), (300, 32), (340, 32), (345, 32), (380, 31), (387, 20), (400, 21), (440, 23), (470, 25), (490, 24), (500, 18)]
# 少ない面の腕の 太さの 倍率（はば・おくゆき とも）。肩の ふくらみ（Z 468 より上）と 手首の そで口（368 より下）・手は 図のまま 1、
#   そのあいだ（上うで・ひじ・前うで、そで口の 上の はし 380 まで）は ARM_THIN。持ち主の頼み「肩と手は いまのまま、腕を 少し 細く」。
#   絵は 図の太さの 形に うつし（turn_paint.py）、書き出す 形だけ 細くする（MOVE。絵の 腕を まるごと 細い腕に のせる）
ARM_THIN = .80
def arm_k(z): return interp([(368, 1.0), (380, ARM_THIN), (452, ARM_THIN), (468, 1.0)], z)
def arm(sx, name):
    specs = []; zs = list(range(268, 500, 6)) + [500]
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
        specs.append((z, (cx, cy, rx, rx, ry, ry), 2.2, 2.2))
    if LOD == 'dense': emit(name, specs, 10, 10)
    else: arm_low(sx, name, specs)
def arm_low(sx, name, specs, n=6):
    """少ない面の腕: 腕の まん中の線に そった筒。輪は 腕の向きに 直角（水平ではない）で、6 角（前と うしろに点。正面・うしろから見える面は
    正面・うしろの絵を はれるよう、横の面は 腕の はばの いちばん外に 辺が来るように 広げる）。
    はば: 正面の絵で、細かい版の はば（胴・剣・肩当てを のぞいた所）の画素を 輪の面ぞいに はかる。おくゆき: 横の絵から はかった表（ARM_YH）"""
    am = np.zeros_like(MF)
    for z, c, pf, pb in specs:
        y = int(round(GROUND - z)); x0 = int(math.floor(CXF + c[0] - c[2])); x1 = int(math.ceil(CXF + c[0] + c[3]))
        am[max(y - 3, 0):y + 4, x0:x1 + 1] = True
    am &= MF; ys, xs = np.nonzero(am); PX = np.stack([xs - CXF, GROUND - ys], 1).astype(float)   # 正面の絵の (X, Z)
    cl = sorted((z, c[0], c[1]) for z, c, pf, pb in specs)
    def center(z): return np.array([interp([(a, b) for a, b, _ in cl], z), interp([(a, c_) for a, _, c_ in cl], z), z])
    rows = []
    for z in range(500, 333, -4):   # 手首（そで口の下 z 336）まで。手は べつの部品（hand_low）
        c = center(z); t = center(max(z - 6, 268)) - center(min(z + 6, 500)); t /= np.linalg.norm(t)   # 腕の向き（指先の方へ）
        t2 = np.array([t[0], t[2]]); t2 /= np.linalg.norm(t2); n2 = np.array([t2[1], -t2[0]])
        if n2[0] * sx < 0: n2 = -n2                                                              # n2: 正面の絵で 腕に直角、外がわへ
        d = PX - np.array([c[0], c[2]]); m = np.abs(d @ t2) < 3
        if m.sum() < 3: continue
        acr = d[m] @ n2; rows.append([z, c, t, n2, acr.max() + .5, -acr.min() + .5, interp(ARM_YH, z) + 1.5])
    for i in range(len(rows)):   # てぶくろは、はばを 前後 1 つの いちばん外に（指の すき間で 細く はかった所に 引っぱられない）。ほかは 絵の りんかくに ぴったり
        if rows[i][0] < 345:
            nb = rows[max(i - 1, 0):i + 2]; rows[i][4] = max(r[4] for r in nb); rows[i][5] = max(r[5] for r in nb)
    # 残す輪: 肩の ふくらみの下（452）と そで口の 上の はし（380）も 左右 同じ 高さに 置く（細くする はんいの さかい）
    idx = pick_rings([r[0] for r in rows], [(r[1][0], r[1][1], r[4], r[5], r[6]) for r in rows], 10, keep_z=(468, 452, 405, 380, 345))
    rings = []; thin = []; RINGS[name] = [rows[i][0] for i in idx]
    sel = [list(rows[i]) for i in idx]   # 手首の はしは 平らな ふたで とじる（手の上の はしは この中に入る）
    for z, c, t, n2, wo, wi, h in sel:
        n3 = np.array([n2[0], 0, n2[1]]); d3 = np.cross(t, n3); d3 /= np.linalg.norm(d3)
        if d3[1] > 0: d3 = -d3                                                                   # d3: 前（−Y）へ
        pts = []
        for j in range(n):
            th = 2 * math.pi * j / n; s_, c_ = math.sin(th), math.cos(th)
            pts.append(c + n3 * (wo if s_ >= 0 else wi) * s_ / math.cos(math.pi / n) + d3 * h * c_)
        rings.append([tuple(p) for p in pts]); k = arm_k(z); thin.append([[float(u) for u in c + (p - c) * k] for p in pts])   # 細い腕: 輪の まん中（腕の 軸）へ 寄せる
    o = len(V); add_part(name, *loft(rings, n))
    for i, r in enumerate(thin):
        for j, q in enumerate(r): MOVE[o + i * n + j] = q
# =============== 手（少ない面。てぶくろの ミトン：手のひらと 指を 1 つの かたまりに、親指は べつ） ===============
# 正面の絵: 手のひらは X 148〜210（高さ 308〜320）、その下で 外がわの 指（177〜210）と 内がわの 親指（152〜171）に分かれ、
#   あいだに すき間。指先は 下で 内へ まがる（266 で 182〜193）。横の絵: 手の甲は Y −45〜+21、指先へ 前に よって 細くなる。
# 断面は 角を けずった 長方形（手の甲と 手のひらが 平ら）。左手の 値（右手は X を 反転）。(高さ, 内がわ X, 外がわ X, 前 Y, うしろ Y)
HAND_MAIN = [(338, 142, 192, -40, 20), (320, 148, 209, -42, 23), (302, 176, 210, -45, 21), (284, 175, 206, -38, 15), (268, 180, 197, -31, 0)]
HAND_THUMB = [(320, 152, 172, -38, -12), (302, 151, 172, -40, -14), (290, 155, 170, -34, -18)]
def hand_low(sx, name):
    def rect(z, xl, xr, yf, yb, c=.28):   # 角を けずった 長方形（8 点。上から見て 左まわり）
        w, h = xr - xl, yb - yf
        return [(xr, yf + c * h, z), (xr, yb - c * h, z), (xr - c * w, yb, z), (xl + c * w, yb, z), (xl, yb - c * h, z), (xl, yf + c * h, z), (xl + c * w, yf, z), (xr - c * w, yf, z)]
    def hexa(z, xl, xr, yf, yb, c=.3):   # 6 角（親指）
        w, ym = xr - xl, (yf + yb) / 2
        return [(xr, ym, z), (xr - c * w, yb, z), (xl + c * w, yb, z), (xl, ym, z), (xl + c * w, yf, z), (xr - c * w, yf, z)]
    flip = lambda ring: [(x * sx, y, z) for x, y, z in ring]
    vs, fs = loft([flip(rect(*r)) for r in HAND_MAIN], 8, cap0=False, cap1=True)   # 上の はしは 腕の ふたの中
    tv, tf = loft([flip(hexa(*r)) for r in HAND_THUMB], 6, cap0=False, cap1=True)  # 親指の 根もとは 手のひらの中
    o = len(vs); vs = vs + tv; fs = fs + [[i + o for i in f] for f in tf]
    RINGS[name] = [r[0] for r in HAND_MAIN]; add_part(name, vs, fs)
# =============== 足（ズボン）とブーツ ===============
def leg(sx, name):
    specs = []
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
        specs.append((z, (cx, cy, rx, rx, ry, ry), 2.3, 2.3))
    emit(name, specs, 14, 8, tol=6, keep_z=(200,))   # ひざの高さは 残す
def boot(sx, name):
    specs = []
    for z in [1, 4, 10, 18, 26, 33, 40, 48, 58, 70, 82, 92, 98, 110, 124, 140]:
        rs = [r for r in frun(z, -140, 140) if (r[1] < 0 if sx < 0 else r[0] > 0)]
        r = max(rs, key=lambda q: q[1] - q[0]); xl, xr = r
        ss = srun(z, -140, 140); s = max(ss, key=lambda q: q[1] - q[0]); yf, yb = s
        if z >= 92: yf, yb = min(yf, -36), max(yb, 50)
        cx = (xl + xr) / 2; rx = (xr - xl) / 2 + 1.5; cy = (yf + yb) / 2; ry = (yb - yf) / 2 + 1.5
        p = 2.6 if z < 40 else 2.2
        specs.append((0 if z == 1 else z, (cx, cy, rx, rx, ry, ry), p, p))
    emit(name, specs, 14, 8, tol=9, keep_z=(55,))   # 足首の高さは 残す
# =============== 剣（つかから さやの先へ。ななめうしろへ下がる） ===============
def sword():
    # 軸は 正面と横の絵の さやの まん中の線を はかった物。rx は正面で見える はば、ry は横で見える はば
    pts = [(38, -62, 414), (46, -53, 398), (52, -38, 372), (56, -33, 360), (62, -28, 350), (78, 2, 322), (86, 32, 293), (97, 49, 263), (108, 64, 239), (117, 77, 217), (123, 86, 205), (127, 93, 197)]
    rad = [(5, 5), (7, 7), (6, 6), (14, 6), (9, 7), (6.5, 10), (6.5, 10.5), (6.5, 10.5), (6.5, 10), (6, 9), (5, 6), (1, 1)]
    if LOD == 'low':   # つかと つばの 4 点、さやの 曲がりと 先
        keep = [0, 1, 3, 4, 7, 11]; pts = [pts[i] for i in keep]; rad = [rad[i] for i in keep]
    add_part('sword', *tube(pts, rad, 8 if LOD == 'dense' else 4))
# =============== 肩当て（左の肩。外へ ふくらむ おわんの形） ===============
def pauldron():
    specs = []
    for z in [452, 458, 466, 474, 482, 490, 498, 504, 508]:
        rs = frun(z); outer = max(r[1] for r in rs) + 2 if z > 455 else 102
        inner = interp([(452, 66), (480, 60), (508, 72)], z)
        cx = (inner + outer) / 2; rx = (outer - inner) / 2
        cy = 11; ry = interp([(452, 31), (470, 33), (490, 31), (504, 22), (508, 10)], z)
        rx = rx * interp([(452, 1), (500, 1), (508, .55)], z)
        specs.append((z, (cx, cy, rx, rx, ry, ry), 2.2, 2.2))
    emit('pauldron', specs, 12, 6, tol=8)
# =============== えりかざり（首の前に たれる布） ===============
def cravat():
    specs = [(z, (0, -44 + (z - 454) * .25, w, w, 9, 6), 2.2, 2.2) for z, w in [(454, 4), (458, 8), (464, 20), (470, 28), (476, 28), (482, 25), (488, 25), (494, 24), (500, 15), (506, 10)]]
    emit('cravat', specs, 10, 6, tol=8)

def check(work, img):
    """parts.json の形（書き出す 形。細い腕も）を 3 つの向きに うつして、絵の りんかくと くらべる"""
    Vn = np.array(V)
    for j, q in MOVE.items(): Vn[j] = q
    out = Image.new('L', (img.shape[1], img.shape[0]), 0); d = ImageDraw.Draw(out)
    proj = {'front': lambda v: (CXF + v[0], GROUND - v[2]), 'back': lambda v: (CXB - v[0], GROUND - v[2]), 'side': lambda v: (CXS + v[1], GROUND - v[2])}
    for f in F:
        for view in proj: d.polygon([proj[view](Vn[i]) for i in f], fill=255)
    mm = np.asarray(out) > 0; ref = MF | MS | MB; vis = img.astype(float) * .55
    vis[mm & ~ref] = vis[mm & ~ref] * .4 + np.array([255, 60, 60]) * .6
    vis[ref & ~mm] = vis[ref & ~mm] * .4 + np.array([60, 160, 255]) * .6
    Image.fromarray(vis.clip(0, 255).astype(np.uint8)).save(os.path.join(work, f'check{sfx()}.png'))
    for view, (x0, x1) in VIEWS:
        a = mm[:, x0:x1]; b = ref[:, x0:x1]
        print(view, '重なり %.3f' % ((a & b).sum() / max(1, (a | b).sum())), 'はみ出し', int((a & ~b).sum()), 'たりない', int((b & ~a).sum()))

if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    if '--lod' in sys.argv: LOD = sys.argv[sys.argv.index('--lod') + 1]; args.remove(LOD)
    src_img = args[0]; work = args[1] if len(args) > 1 else os.path.join(HERE, 'work'); os.makedirs(work, exist_ok=True)
    img = np.asarray(Image.open(src_img).convert('RGB'))
    M = make_masks(img); MF, MS, MB = M['front'], M['side'], M['back']; np.savez_compressed(os.path.join(work, 'masks.npz'), **M)
    if LOD == 'low':
        import turn_masks as TMK
        HC = TMK.make(img.astype(np.float32), {'f': MF, 's': MS, 'b': MB})['HMC']; HAIRF, HAIRS = HC['f'], HC['s']
    head(); hair(); neck(); torso(); arm(-1, 'armR'); arm(1, 'armL'); leg(-1, 'legR'); leg(1, 'legL'); boot(-1, 'bootR'); boot(1, 'bootL'); sword(); pauldron(); cravat()
    if LOD == 'low': hand_low(-1, 'handR'); hand_low(1, 'handL')   # 細かい面は 腕の筒の まま（前の版）
    if LOD == 'low': hair_side(-1, 'hairSideR'); hair_side(1, 'hairSideL')   # 耳のまわりの かみ
    extra = {'MOVE': [[j] + q for j, q in sorted(MOVE.items())]} if MOVE else {}   # 細かい面には ない（前の版と 同じ ファイル）
    json.dump(dict(V=V, F=F, P=P, **extra), open(os.path.join(work, f'parts{sfx()}.json'), 'w'))
    tris = sum(len(f) - 2 for f in F)
    print(LOD, '点', len(V), '面', len(F), '三角形', tris); check(work, img)
    for k, v in RINGS.items(): print('  ', k, '輪', len(v), v)
