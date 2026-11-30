# 主人公ユウリ・2 つめの作り（「少ない面を角ばったまま組み、光と毛すじを絵に焼きこむ」）。
#   blender -b --factory-startup --python game-looks-17/blender/hero_lp.py
# 持ち主の感想「どれも髪型と輪郭がいまいち」と参考の画像（昔の家庭用 3D ゲーム機の人物）を受けて、hero.py の なめらかな作りをやめた。
#   ・頭は点を手で置いた少ない面。ほおが張り、あごへ V 字にすぼまる。顔は正面から はる絵
#   ・かみは頭にかぶせた殻の すそを ぎざぎざに切り（前がみ・横がみ・えりあし）、上に大きく平たい板の束を重ねる。毛すじは絵
#   ・体と服は 6〜10 角の筒。なめらかにする処理は かけない
#   ・素材は Blender の手続きの模様（毛すじ・布のむら）で塗り、日の光・空の光・陰（AO）といっしょに 1 枚の絵へ焼きこむ（光は絵の中にある）
# 出す物: models/hero-lp.glb（三角形 2500 ほど、512 の 1 枚）。three.js では光を当てない材質で はる
import bpy, bmesh, math, sys, os
import numpy as np
from mathutils import Vector as V
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, '..', 'models')
TEX = 512
bpy.ops.wm.read_factory_settings(use_empty=True); scene = bpy.context.scene

def raw(h): h = h.lstrip('#'); return [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)] + [1]
def lin(h): return [((v + .055) / 1.055) ** 2.4 if v > .04045 else v / 12.92 for v in raw(h)[:3]] + [1]
COL = dict(skin='#f2c8a2', hair='#7a4428', hairL='#c88a52', tunic='#b0904e', vest='#6a4632', linen='#ddd2b8', glove='#8c6444', pants='#5a6680',
           boot='#76462c', scarf='#b8382c', belt='#4a3428', brass='#d0a444', eye='#3e7a56')

# ---- 素材（手続きの模様）。どれも「色 × むら」。かみは UV の よこ（u）に そって毛すじ ----
def material(name, base, dark, kind='cloth', scale=30.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; N, L = nt.nodes, nt.links; bs = N['Principled BSDF']; bs.inputs['Roughness'].default_value = .9
    ramp = N.new('ShaderNodeValToRGB'); ramp.color_ramp.elements[0].color = lin(dark); ramp.color_ramp.elements[1].color = lin(base)
    if kind == 'hair':   # 毛すじの絵（numpy で打つ）。よこ＝束のまわり、たて＝すそ（0）→ 根もと（1）。すじは たてに走り、上のほうに光の帯
        S = 256; rng = np.random.default_rng(7); px = np.zeros((S, S, 4), np.float32); B, Dk, Lt = np.array(raw(base)), np.array(raw(dark)), np.array(raw(COL['hairL']))
        edges = np.cumsum(rng.integers(4, 11, 80)); edges = edges[edges < S]
        for x in range(S):
            k = np.searchsorted(edges, x); x0 = edges[k - 1] if k else 0; x1 = edges[k] if k < len(edges) else S; f = (x - x0) / max(1, x1 - x0); g = .78 + .22 * rng.random() if f == 0 else None
            for y in range(S):
                v = y / S; t = .55 + .45 * math.sin(f * math.pi)                           # 束のまん中が明るく、さかいが暗い
                c = Dk + (B - Dk) * t
                hb = .66 + .05 * math.sin(x * .21) + .02 * math.sin(x * .9)                  # 光の帯（ゆれる）
                if abs(v - hb) < .045 * (.45 + .55 * math.sin(f * math.pi)): c = c * .15 + Lt * .85
                c = c * (.8 + .2 * min(1, v * 3))                                          # すそは少し暗い
                px[y, x] = c
        img = bpy.data.images.new('hairtex', S, S); img.pixels = px.ravel(); img.pack()
        uv = N.new('ShaderNodeUVMap'); uv.uv_map = 'paint'; tx = N.new('ShaderNodeTexImage'); tx.image = img; tx.extension = 'REPEAT'
        L.new(uv.outputs['UV'], tx.inputs['Vector']); L.new(tx.outputs['Color'], bs.inputs['Base Color']); return m
    noise = N.new('ShaderNodeTexNoise'); noise.inputs['Scale'].default_value = scale; noise.inputs['Detail'].default_value = 4
    ramp.color_ramp.elements[0].position = .3; ramp.color_ramp.elements[1].position = .7
    L.new(noise.outputs['Fac'], ramp.inputs['Fac']); L.new(ramp.outputs['Color'], bs.inputs['Base Color']); return m
def shade(h, k): r = raw(h); return '#' + ''.join('%02x' % int(max(0, min(1, c * k)) * 255) for c in r[:3])
MAT = {k: material(k, c, shade(c, .8 if k == 'hair' else .86), 'hair' if k == 'hair' else 'cloth', 60 if k in ('skin',) else 30) for k, c in COL.items() if k not in ('hairL', 'eye')}

OBJS = []
def mesh(name, verts, faces, m, smooth=True, solid=0, uvs=None):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in verts], [], faces); me.update()
    o = bpy.data.objects.new(name, me); scene.collection.objects.link(o); o.data.materials.append(MAT[m] if isinstance(m, str) else m)
    for p in me.polygons: p.use_smooth = smooth
    if uvs is not None:
        uv = me.uv_layers.new(name='paint')
        for p in me.polygons:
            for li in p.loop_indices: uv.data[li].uv = uvs[me.loops[li].vertex_index]
    if solid: md = o.modifiers.new('s', 'SOLIDIFY'); md.thickness = solid; md.offset = -1
    OBJS.append(o); return o

def frame(d):
    d = d.normalized(); up = V((0, -1, 0)) if abs(d.z) > .7 else V((0, 0, 1)); u = (up - d * up.dot(d)).normalized(); return d.cross(u), u
def loft(name, rings, m, n=8, cap0=True, cap1=True, solid=0, rot=0):
    vs, fs = [], []
    for i, (c, rx, ry) in enumerate(rings):
        a = rings[max(0, i - 1)][0]; b = rings[min(len(rings) - 1, i + 1)][0]; d = b - a
        if abs(d.normalized().z) > .7: r, u = V((1, 0, 0)), V((0, -1, 0))
        else: r, u = frame(d)
        for k in range(n): t = 2 * math.pi * (k + rot) / n; vs.append(c + r * (math.sin(t) * rx) + u * (math.cos(t) * ry))
    for i in range(len(rings) - 1):
        for k in range(n): fs.append((i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k))
    if cap0: fs.append(tuple(reversed(range(n))))
    if cap1: fs.append(tuple((len(rings) - 1) * n + k for k in range(n)))
    o = mesh(name, vs, fs, m, solid=solid)
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free(); return o

H = 1.25; HH = H / 4.5; CHIN = H - HH; HIP = .56; SH = .86; KNEE = .3; ANK = .12

# ---- 頭：点を手で置く。行は あごの先（0）→ てっぺん（1）、列は 正面（0）から うしろ（180 度）まで 9 本（右半分。左は写す） ----
HW, HD, HT = .114, .108, .232      # 頭の半はば・半おくゆき・高さ（あご→てっぺん）
ROWS = [  # (高さ 0〜1, [列ごとの (x, y)。y は前が −]) 。ほおが張り、あごへ V 字。顔の前は平ら
    (0.00, [(0, -.6)] * 9),
    (0.07, [(0, -.66), (.14, -.64), (.26, -.52), (.36, -.3), (.4, -.05), (.36, .2), (.26, .4), (.13, .5), (0, .52)]),
    (0.16, [(0, -.74), (.24, -.72), (.44, -.6), (.58, -.34), (.62, -.04), (.56, .26), (.4, .5), (.2, .62), (0, .66)]),
    (0.26, [(0, -.82), (.3, -.78), (.58, -.62), (.74, -.35), (.78, 0), (.72, .38), (.52, .66), (.27, .8), (0, .84)]),
    (0.45, [(0, -.9), (.36, -.88), (.78, -.7), (.96, -.36), (1, 0), (.94, .44), (.7, .78), (.36, .95), (0, 1)]),
    (0.62, [(0, -.92), (.36, -.9), (.8, -.72), (.98, -.36), (1.02, .02), (.96, .46), (.72, .82), (.37, .98), (0, 1.03)]),
    (0.80, [(0, -.8), (.32, -.78), (.7, -.62), (.88, -.3), (.92, .04), (.86, .42), (.64, .74), (.33, .9), (0, .94)]),
    (0.94, [(0, -.46), (.2, -.45), (.42, -.36), (.52, -.16), (.55, .04), (.5, .26), (.38, .44), (.2, .54), (0, .56)]),
    (1.00, [(0, .02)] * 9)]
HC0 = V((0, 0, CHIN))
vs, idx = [], {}
for r, (f, cols) in enumerate(ROWS):
    for c in range(16):
        k = c if c <= 8 else 16 - c; sx = 1 if c <= 8 else -1; x, y = cols[k]
        idx[(r, c)] = len(vs); vs.append(HC0 + V((sx * x * HW, y * HD, f * HT)))
fs = []
for r in range(len(ROWS) - 1):
    for c in range(16): fs.append((idx[(r, c)], idx[(r + 1, c)], idx[(r + 1, (c + 1) % 16)], idx[(r, (c + 1) % 16)]))
head = mesh('head', vs, fs, 'skin')
bm = bmesh.new(); bm.from_mesh(head.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(head.data); bm.free()
# 顔の絵（正面から）。目は大きめ、まつげは太く、口と鼻は小さく
FS = 256; px = np.zeros((FS, FS, 4), np.float32); px[:] = raw(COL['skin'])
yy, xx = np.mgrid[0:FS, 0:FS]
def ell(cx, cy, rx, ry, col, a=1.): m = ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2 <= 1; px[m] = px[m] * (1 - a) + np.array(col) * a; return m
E, DK = raw(COL['eye']), raw('#2a1816')
for sx in (-1, 1):
    cx, cy = 128 + sx * 40, 122
    ell(cx, cy, 17, 21, [1, 1, 1, 1]); ell(cx + sx * 1, cy + 3, 12, 17, E); ell(cx + sx * 1, cy - 2, 12, 11, [c * .5 for c in E[:3]] + [1]); ell(cx + sx * 1, cy + 3, 6, 9, DK)
    ell(cx - sx * 4, cy - 5, 4, 5, [1, 1, 1, 1])
    lash = (((xx - cx) / 20) ** 2 + ((yy - cy + 2) / 23) ** 2 <= 1) & (((xx - cx) / 20) ** 2 + ((yy - cy + 2) / 23) ** 2 > .6) & (yy < cy - 6); px[lash] = DK
    px[(xx > cx - 14 + sx * 3) & (xx < cx + 16 + sx * 3) & (np.abs(yy - (cy - 34) - (xx - cx) * sx * .18) < 2.2)] = raw('#5a301e')
    ell(cx + sx * 8, cy + 30, 11, 5, raw('#f09888'), .35)
px[(np.abs(xx - 129) < 2) & (np.abs(yy - 160) < 1.5)] = raw('#d09070')
px[(np.abs(xx - 128) < 8) & (np.abs(yy - 170 + ((xx - 128) / 8) ** 2 * 2) < 1.8)] = raw('#9a4438')
for y in range(FS): px[y, :, :3] *= 1 - .18 * max(0, (y - 170) / 86)      # あごの下は少し暗く（絵の中の陰）
face = bpy.data.images.new('face', FS, FS); face.pixels = px[::-1].ravel(); face.pack()
fm = bpy.data.materials.new('face'); fm.use_nodes = True; nt = fm.node_tree; t = nt.nodes.new('ShaderNodeTexImage'); t.image = face; uvn = nt.nodes.new('ShaderNodeUVMap'); uvn.uv_map = 'paint'
nt.links.new(uvn.outputs['UV'], t.inputs['Vector']); nt.links.new(t.outputs['Color'], nt.nodes['Principled BSDF'].inputs['Base Color']); nt.nodes['Principled BSDF'].inputs['Roughness'].default_value = .9
head.data.materials.clear(); head.data.materials.append(fm); uv = head.data.uv_layers.new(name='paint')
for p in head.data.polygons:
    front = p.normal.y < -.2
    for li in p.loop_indices:
        co = head.data.vertices[head.data.loops[li].vertex_index].co
        uv.data[li].uv = ((.5 + co.x / (2 * HW) * .95, (co.z - CHIN) / HT) if front else (.02, .5))
for sx in (-1, 1): loft('ear', [(V((sx * HW * .97, .01, CHIN + .1)), .008, .016), (V((sx * HW * 1.1, .02, CHIN + .115)), .014, .028), (V((sx * HW * 1.12, .025, CHIN + .13)), .004, .01)], 'skin', n=6)

# ---- かみ ----
def hp(a, f, k=1.14):   # 頭のまわりの点（a: 0＝正面、+ が左手。f: 0 あご〜1 てっぺん）
    r = ROWS; i = 0
    while i < len(r) - 2 and r[i + 1][0] < f: i += 1
    f0, c0 = r[i]; f1, c1 = r[i + 1]; t = (f - f0) / (f1 - f0)
    col = abs(a) / math.pi * 8; j = min(7, int(col)); s = col - j
    P = lambda c: (c[j][0] * (1 - s) + c[j + 1][0] * s, c[j][1] * (1 - s) + c[j + 1][1] * s)
    (x0, y0), (x1, y1) = P(c0), P(c1); x = x0 + (x1 - x0) * t; y = y0 + (y1 - y0) * t
    return HC0 + V((math.copysign(x, a) * HW * k, y * HD * k, f * HT))
# (1) 殻：すそのふちを ぎざぎざに切る。前は おでこを おおって眉まで、横は ほお、うしろは えりあし
NC, NR = 28, 5
def rim(a):   # すその高さ（0〜1）
    d = abs(a) / math.pi
    return .72 if d < .14 else .68 - (d - .14) * .9 if d < .32 else .5 - (d - .32) * .4 if d < .62 else .38
grid, uvs = [], []
for c in range(NC + 1):
    a = -math.pi + 2 * math.pi * c / NC; tip = c % 2 == 0; f0 = rim(a) - (.07 if tip else 0) * (1.3 if abs(a) < 1.2 else 1)
    for r in range(NR + 1):
        f = f0 + (1.03 - f0) * (r / NR) ** .9; k = 1.19 + .06 * (1 - r / NR) ** 2 + (.035 if r == 0 and tip else 0) + .04 * math.sin(r / NR * math.pi)
        p = hp(a + (.12 * (1 - r / NR) ** 1.5 if abs(a) < 1.6 else 0), min(f, .995), k) + V((0, 0, HT * .08 * (r / NR) ** 2)); grid.append(p); uvs.append((c / NC * 4, r / NR))
top = HC0 + V((0, .01, HT * 1.17)); grid.append(top); uvs.append((0, 1))
fs = []
for c in range(NC):
    for r in range(NR): fs.append((c * (NR + 1) + r, (c + 1) * (NR + 1) + r, (c + 1) * (NR + 1) + r + 1, c * (NR + 1) + r + 1))
    fs.append((c * (NR + 1) + NR, (c + 1) * (NR + 1) + NR, len(grid) - 1))
shell = mesh('hair', grid, fs, 'hair', uvs=uvs, solid=.008)
# (2) 大きく平たい板の束（前がみ 4 枚、横 2 枚、うしろ 3 枚）。板は 3 列 × 4 段で、根もとから先へ少し反る
def lock(a, f, length, width, sweep, out=.02, curl=.4):
    root = hp(a, f, 1.16); n = (root - (HC0 + V((0, 0, HT * .5)))).normalized(); down = V((0, 0, -1)); side = n.cross(down).normalized()
    vs, uv = [], []
    for j in range(5):
        t = j / 4; c = root + down * length * t + side * sweep * t * t + n * (out * math.sin(t * math.pi) * curl + .004)
        w = width * (1 - t ** 1.6 * .92)
        for i in range(3): vs.append(c + side * w * (i - 1)); uv.append((i / 2 * .6 + a, 1 - t))
    fs = [(j * 3 + i, j * 3 + i + 1, (j + 1) * 3 + i + 1, (j + 1) * 3 + i) for j in range(4) for i in range(2)]
    return mesh('lock', vs, fs, 'hair', uvs=uv, solid=.007)
for a, f, L, w, sw in [(.38, .96, .13, .05, -.06), (.1, .98, .14, .055, -.07), (-.18, .97, .13, .05, -.06), (-.46, .92, .11, .045, -.04)]: lock(a, f, L, w, sw, out=.03)
for sx in (-1, 1): lock(sx * 1.2, .8, .2, .05, sx * .012, out=.02); lock(sx * 1.75, .72, .18, .05, sx * .02, out=.025)
for a in (2.5, math.pi, -2.5): lock(a, .7, .17, .055, (a - math.pi * math.copysign(1, a)) * .05 if a != math.pi else .0, out=.03)
lock(.15, 1.0, .07, .012, .02, out=.05, curl=1)   # あほ毛

# ---- 体・服（6〜10 角。なめらかにしない） ----
loft('neck', [(V((0, .01, SH + .02)), .026, .024), (V((0, .012, CHIN + .03)), .025, .023)], 'skin', n=6)
loft('tunic', [(V((0, 0, HIP - .02)), .1, .075), (V((0, 0, HIP + .17)), .095, .07), (V((0, -.005, SH - .04)), .116, .076), (V((0, 0, SH + .03)), .06, .045)], 'tunic', n=10)
loft('skirt', [(V((0, 0, HIP + .1)), .102, .078), (V((0, .005, HIP - .14)), .16, .13), (V((0, .01, HIP - .21)), .185, .155)], 'tunic', n=12, cap0=False, cap1=False, solid=.008)
loft('hem', [(V((0, .01, HIP - .2)), .186, .156), (V((0, .01, HIP - .225)), .188, .158)], 'scarf', n=12, cap0=False, cap1=False, solid=.01)
vs, fs = [], []
for z, rx, ry in [(HIP + .1, .105, .08), (SH - .04, .121, .082), (SH, .114, .077)]:
    for k in range(12): t = 2 * math.pi * k / 12; vs.append(V((math.sin(t) * rx, math.cos(t) * ry, z)))
for i in range(2):
    for k in range(12):
        if k in (5, 6): continue
        fs.append((i * 12 + k, i * 12 + (k + 1) % 12, (i + 1) * 12 + (k + 1) % 12, (i + 1) * 12 + k))
mesh('vest', vs, fs, 'vest', solid=.008)
loft('belt', [(V((0, 0, HIP + .045)), .108, .083), (V((0, 0, HIP + .078)), .106, .081)], 'belt', n=12, cap0=False, cap1=False, solid=.012)
loft('buckle', [(V((0, -.09, HIP + .045)), .022, .006), (V((0, -.09, HIP + .078)), .022, .006)], 'brass', n=4, rot=.5)
loft('scarf', [(V((0, 0, SH - .01)), .07, .06), (V((0, -.005, SH + .035)), .072, .062), (V((0, 0, SH + .07)), .05, .046)], 'scarf', n=10, cap0=False, cap1=False, solid=.012)
for sx, L in ((-1, .22), (1, .16)):
    loft('tail', [(V((sx * .03, .06, SH + .03)), .03, .008), (V((sx * .04, .1, SH - L * .5)), .028, .008), (V((sx * .05, .105, SH - L)), .018, .006)], 'scarf', n=4, rot=.5)
for sx in (-1, 1):
    s0 = V((sx * .118, 0, SH - .01)); el = V((sx * .17, .005, SH - .17)); wr = V((sx * .2, -.01, SH - .31)); hd = V((sx * .215, -.02, SH - .4))
    loft('sleeve', [(s0 + V((0, 0, .02)), .035, .035), (s0 * .6 + el * .4, .064, .064), (el, .036, .036)], 'linen', n=8)
    loft('fore', [(el, .03, .03), (wr, .032, .032)], 'linen', n=6)
    loft('cuff', [(wr + (el - wr) * .3, .034, .034), (wr, .052, .052)], 'glove', n=8, cap0=False, cap1=False, solid=.006)
    loft('hand', [(wr, .03, .028), (wr * .4 + hd * .6, .042, .03), (hd + (hd - wr) * .3, .024, .018)], 'glove', n=6)
    loft('thumb', [(wr * .3 + hd * .7 + V((0, -.028, 0)), .013, .013), (hd + V((0, -.045, .01)), .01, .01)], 'glove', n=4)
    hpp = V((sx * .055, 0, HIP)); kn = V((sx * .06, -.005, KNEE)); an = V((sx * .062, 0, ANK + .06))
    loft('leg', [(hpp + V((0, 0, .02)), .055, .055), (kn, .055, .052), (an, .045, .043)], 'pants', n=8)
    loft('boot', [(an + V((0, 0, .05)), .064, .062), (an + V((0, 0, .015)), .058, .056), (V((sx * .062, -.005, .06)), .05, .05)], 'boot', n=8, cap0=False)
    loft('foot', [(V((sx * .062, .035, .045)), .045, .045), (V((sx * .062, -.03, .045)), .052, .05), (V((sx * .064, -.13, .03)), .03, .024)], 'boot', n=8)
    loft('sole', [(V((sx * .062, .05, .01)), .048, .02), (V((sx * .064, -.135, .01)), .04, .02)], 'belt', n=6)
loft('scabbard', [(V((.15, .03, HIP + .05)), .016, .026), (V((.2, .13, HIP - .24)), .018, .03), (V((.203, .135, HIP - .26)), .008, .012)], 'belt', n=6)
loft('grip', [(V((.142, .025, HIP + .085)), .012, .012), (V((.13, .018, HIP + .17)), .012, .012)], 'vest', n=6)
loft('guard', [(V((.142, .025, HIP + .07)), .007, .042), (V((.142, .025, HIP + .086)), .007, .042)], 'brass', n=4, rot=.5)
loft('pouch', [(V((-.13, -.02, HIP + .04)), .03, .02), (V((-.135, -.025, HIP - .04)), .042, .03), (V((-.135, -.025, HIP - .07)), .028, .018)], 'vest', n=6)

# ---- まとめて 1 つにし、光といっしょに 1 枚の絵へ焼きこむ ----
for o in OBJS:
    bpy.context.view_layer.objects.active = o
    for md in list(o.modifiers): bpy.ops.object.modifier_apply(modifier=md.name)
bpy.ops.object.select_all(action='DESELECT')
for o in OBJS: o.select_set(True)
bpy.context.view_layer.objects.active = OBJS[0]; bpy.ops.object.join(); hero = bpy.context.object; hero.name = 'hero'
bake_uv = hero.data.uv_layers.new(name='bake'); hero.data.uv_layers.active = bake_uv
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=1.1, island_margin=.006); bpy.ops.object.mode_set(mode='OBJECT')
# 光：左上の前からの日の光、空の青い光、床からの はね返り
sun = bpy.data.lights.new('sun', 'SUN'); sun.energy = 2.6; sun.angle = .35; so = bpy.data.objects.new('sun', sun); scene.collection.objects.link(so); so.rotation_euler = (math.radians(50), math.radians(-25), math.radians(-30))
w = bpy.data.worlds.new('w'); scene.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs['Color'].default_value = lin('#9aa8c8'); w.node_tree.nodes['Background'].inputs['Strength'].default_value = .75
bpy.ops.mesh.primitive_plane_add(size=6, location=(0, 0, 0)); fl = bpy.context.object; fm2 = bpy.data.materials.new('floor'); fm2.use_nodes = True; fm2.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = lin('#8a7a68'); fl.data.materials.append(fm2)
scene.render.engine = 'CYCLES'; scene.cycles.device = 'CPU'; scene.cycles.samples = 64; scene.cycles.use_denoising = False
img = bpy.data.images.new('hero_lp', TEX, TEX, alpha=False)
for ms in hero.data.materials:
    n = ms.node_tree.nodes.new('ShaderNodeTexImage'); n.image = img; ms.node_tree.nodes.active = n
    uvb = ms.node_tree.nodes.new('ShaderNodeUVMap'); uvb.uv_map = 'bake'; ms.node_tree.links.new(uvb.outputs['UV'], n.inputs['Vector'])
bpy.ops.object.select_all(action='DESELECT'); hero.select_set(True); bpy.context.view_layer.objects.active = hero
scene.render.bake.use_selected_to_active = False; scene.render.bake.margin = 3
scene.render.bake.use_pass_direct = True; scene.render.bake.use_pass_indirect = True; scene.render.bake.use_pass_color = True
bpy.ops.object.bake(type='DIFFUSE'); img.pack()
bpy.data.objects.remove(fl, do_unlink=True)
# 書き出し用の材質：焼いた絵 1 枚だけ。UV は bake だけ残す
fin = bpy.data.materials.new('hero_lp'); fin.use_nodes = True; nt = fin.node_tree; t = nt.nodes.new('ShaderNodeTexImage'); t.image = img
nt.links.new(t.outputs['Color'], nt.nodes['Principled BSDF'].inputs['Base Color'])
hero.data.materials.clear(); hero.data.materials.append(fin)
for p in hero.data.polygons: p.material_index = 0
hero.data.uv_layers.remove(hero.data.uv_layers['paint'])
print('TRIS', sum(len(p.vertices) - 2 for p in hero.data.polygons))
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, 'hero-lp.glb'), export_format='GLB', export_yup=True)
img.filepath_raw = os.path.join(HERE, 'hero-lp-atlas.png'); img.file_format = 'PNG'; img.save()
print('WROTE hero-lp')
