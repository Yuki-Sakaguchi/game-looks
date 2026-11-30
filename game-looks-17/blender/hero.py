# 第 17 集「Blender で作る 3D オブジェクト」の主人公ユウリ（第 13 集の 4.5 頭身の旅の剣士を、面の細かいモデルにした物）。
# Blender を画面なしで動かして作る:  blender -b --factory-startup --python game-looks-17/blender/hero.py -- <出力の名前>
# 形はすべて この Python で作る（手で動かした所はない）。だから いつでも同じ物を作りなおせる。
#   体と服は「輪をつないだ筒（loft）」で作り、なめらかにする処理（サブディビジョン）と面取り（ベベル）をかける。
#   かみは流し前がみ。頭にかぶせた殻と、先のとがった束（曲がった筒）。顔は Python で打った絵を、正面から頭にはる。
# 出す物（game-looks-17/models/）:
#   hero-smooth.glb  … なめらかな形のまま（色は素材ごとの 1 色）
#   ほかの仕上げ（面を減らして焼きこむ、ドット絵のテクスチャ）は finish.py で、この形から作る
import bpy, bmesh, math, sys, os
from mathutils import Vector, Matrix

ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'models'))
os.makedirs(OUT, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

# ---- 色（第 13 集の主人公と同じ） ----
COL = dict(skin='#f0c49c', hair='#6e3e26', tunic='#a8894e', vest='#6c4a34', linen='#d6cbb0', glove='#8a6646', pants='#56637a',
           boot='#74482e', scarf='#b0392e', belt='#4a3428', brass='#c8a040', trim='#e6dcc0', steel='#b8c0cc', eye='#4a7a5a')
def srgb(h):
    h = h.lstrip('#'); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return [((v + .055) / 1.055) ** 2.4 if v > .04045 else v / 12.92 for v in c] + [1]
MATS = {}
def mat(name, rough=.8, metal=0):
    if name in MATS: return MATS[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = srgb(COL[name]); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    MATS[name] = m; return m

# ---- 形を作る道具 ----
def obj_from_bm(name, bm, material, smooth=True, subdiv=0, bevel=0, solid=0):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); scene.collection.objects.link(o)
    o.data.materials.append(material)
    for p in me.polygons: p.use_smooth = smooth
    if solid: m = o.modifiers.new('solid', 'SOLIDIFY'); m.thickness = solid; m.offset = 1
    if bevel: m = o.modifiers.new('bevel', 'BEVEL'); m.width = bevel; m.segments = 2; m.limit_method = 'ANGLE'
    if subdiv: m = o.modifiers.new('sub', 'SUBSURF'); m.levels = subdiv; m.render_levels = subdiv
    return o

def frame(d, up=Vector((0, 0, 1))):
    d = d.normalized(); u = up - d * up.dot(d)
    if u.length < 1e-4: u = Vector((0, 1, 0)) - d * d.y
    u.normalize(); r = d.cross(u); return r, u

def loft(name, rings, material, n=12, cap0=True, cap1=True, subdiv=2, smooth=True, solid=0, open_front=0, twist=0):
    """rings: [(中心 Vector, 半径 x, 半径 y, 向き Vector か None)]。筒の向きは となりの輪から決める。半径 y は「前うしろ」"""
    bm = bmesh.new(); vs = []
    for i, (c, rx, ry, *rest) in enumerate(rings):
        a = rings[max(0, i - 1)][0]; b = rings[min(len(rings) - 1, i + 1)][0]; d = (b - a) if (b - a).length > 1e-6 else Vector((0, 0, 1))
        r, u = frame(d, Vector((0, -1, 0)) if abs(d.normalized().z) > .7 else Vector((0, 0, 1)))
        if abs(d.normalized().z) > .7: r, u = Vector((1, 0, 0)), Vector((0, -1, 0))   # たての筒は、x＝右、u＝前（−y）
        ring = []
        for k in range(n):
            t = 2 * math.pi * k / n + twist
            if open_front and abs(math.sin(t)) < .2 and math.cos(t) < 0: pass
            ring.append(bm.verts.new(c + r * (math.sin(t) * rx) + u * (-math.cos(t) * ry if abs(d.normalized().z) > .7 else math.cos(t) * ry)))
        vs.append(ring)
    for i in range(len(vs) - 1):
        for k in range(n):
            if open_front and k == 0: continue
            bm.faces.new((vs[i][k], vs[i][(k + 1) % n], vs[i + 1][(k + 1) % n], vs[i + 1][k]))
    if cap0 and not open_front: bm.faces.new(list(reversed(vs[0])))
    if cap1 and not open_front: bm.faces.new(vs[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return obj_from_bm(name, bm, material, smooth, subdiv, solid=solid)

V = Vector
# ---- 寸法（m）。身長 1.25 m、4.5 頭身（あごから かみのかたまりの上まで 0.278） ----
H = 1.25; HH = H / 4.5; CHIN = H - HH; HIP = .56; SH = .86; KNEE = .30; ANK = .12

# ---- 頭：UV 球を、ほおが広く あごが小さく丸い 形にする ----
bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=18, radius=1)
HW, HD, HHt = .118, .112, .125   # 頭の半はば・半おくゆき・半高さ（かみなし）
HC = V((0, 0, CHIN + HHt * 1.02))
for v in bm.verts:
    x, y, z = v.co
    k = 1.0
    if z < 0: k = 1 - .38 * (-z) ** 1.6                   # 下ほど細く（あご）
    yy = y * (1.0 if y > 0 else .92)                       # うしろ頭は丸く大きく、顔の面は少し平ら
    if y < -.3 and z < .3: yy = y * (.86 + .1 * max(0, z))  # 顔の前を平らに
    v.co = HC + V((x * HW * k, yy * HD * (1 + .06 * max(0, -z)), z * HHt * (1 if z > 0 else 1.05)))
head = obj_from_bm('head', bm, mat('skin', .6), subdiv=1)
# 顔の絵：正面から投影。うしろ向きの面は、肌の色だけの所へ
import numpy as np
FS = 512; img = bpy.data.images.new('face', FS, FS); px = np.zeros((FS, FS, 4), np.float32)
def raw(h): h = h.lstrip('#'); return [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)] + [1]   # 絵は sRGB のまま打つ
sk = np.array(raw(COL['skin'])); px[:] = sk
def ell(cx, cy, rx, ry, col, a=1.0):
    yy, xx = np.mgrid[0:FS, 0:FS]; m = ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2 <= 1; px[m] = px[m] * (1 - a) + np.array(col) * a
E = raw(COL['eye']); DK = raw('#2a1a1e'); WH = [1, 1, 1, 1]; BR = raw('#5a2e1e'); MO = raw('#a04a40'); PK = raw('#f09a90')
for sx in (-1, 1):   # 目（大きく低め）：白目・ひとみ（上がこい）・光・上まつげ
    cx, cy = 256 + sx * 86, 230
    ell(cx, cy, 40, 50, WH); ell(cx, cy + 6, 30, 42, E); ell(cx, cy - 10, 30, 30, [e * .55 for e in E[:3]] + [1]); ell(cx, cy + 6, 14, 20, DK)
    ell(cx - sx * 10, cy - 14, 9, 11, WH); ell(cx + sx * 9, cy + 22, 5, 5, WH, .8)
    yy, xx = np.mgrid[0:FS, 0:FS]; lash = (((xx - cx) / 46) ** 2 + ((yy - cy + 6) / 54) ** 2 <= 1) & (((xx - cx) / 46) ** 2 + ((yy - cy + 6) / 54) ** 2 > .72) & (yy < cy - 14)
    px[lash] = DK
    bw = (np.abs(xx - cx - sx * 4) < 34) & (np.abs(yy - (cy - 88) - (xx - cx) * sx * .12) < 5); px[bw] = BR   # まゆ
    ell(cx + sx * 22, cy + 66, 26, 12, PK, .35)                                                                 # ほお紅
yy, xx = np.mgrid[0:FS, 0:FS]
px[(np.abs(xx - 256) < 16) & (np.abs(yy - 372 - ((xx - 256) / 16) ** 2 * -4) < 3)] = MO                    # 口（ほほえみ）
px[(np.abs(xx - 258) < 3) & (np.abs(yy - 318) < 2)] = raw('#d89a7a')                                        # 鼻は点 1 つ
img.pixels = px[::-1].ravel(); img.pack()
fm = bpy.data.materials.new('face'); fm.use_nodes = True; nt = fm.node_tree; tx = nt.nodes.new('ShaderNodeTexImage'); tx.image = img; tx.interpolation = 'Linear'
nt.links.new(tx.outputs['Color'], nt.nodes['Principled BSDF'].inputs['Base Color']); nt.nodes['Principled BSDF'].inputs['Roughness'].default_value = .6
head.data.materials.clear(); head.data.materials.append(fm)
uv = head.data.uv_layers.new(name='UVMap')
for poly in head.data.polygons:
    front = poly.normal.y < -.15
    for li in poly.loop_indices:
        co = head.data.vertices[head.data.loops[li].vertex_index].co
        uv.data[li].uv = ((.5 + co.x / (2 * HW) * .92, (co.z - (HC.z - HHt)) / (2 * HHt) * .95 + .02) if front else (.03, .97))
# 耳
for sx in (-1, 1): loft('ear', [(V((sx * HW * .98, .0, HC.z - .01)), .012, .02), (V((sx * HW * 1.1, .006, HC.z - .005)), .02, .03), (V((sx * HW * 1.14, .01, HC.z)), .006, .012)], mat('skin', .6), n=8)

# ---- かみ（流し前がみ）：頭よりひと回り大きい殻 ＋ とがった束 ----
bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=16, radius=1)
cut = []
for v in bm.verts:
    x, y, z = v.co
    s = 1.09 + .05 * max(0, z)
    v.co = HC + V((x * HW * s, y * HD * s * (1.02 if y > 0 else 1), z * HHt * 1.1 + .012))
    if (y < -.45 and z < .55 and abs(x) < .78) or z < -.55 or (z < .05 and y < .2): cut.append(v)   # 顔とあごの下はあける
bmesh.ops.delete(bm, geom=cut, context='VERTS')
hairshell = obj_from_bm('hair', bm, mat('hair', .55), subdiv=2, solid=.01)
def strand(p0, p1, p2, w, th=.018, name='lock'):
    pts = []
    for i in range(7):
        t = i / 6; p = p0 * (1 - t) ** 2 + p1 * 2 * t * (1 - t) + p2 * t * t; pts.append((p, max(.002, w * (1 - t ** 1.3)), max(.002, th * (1 - t * .8))))
    return loft(name, pts, mat('hair', .55), n=6, subdiv=1)
F = HC.z
# 前がみ：左の分け目から右へ流れる 4 束、右にほおへ下りる束
for x0, z0, dx, dz, w in [(.03, F + .11, -.09, -.13, .05), (-.02, F + .11, -.1, -.12, .045), (.07, F + .1, -.02, -.13, .042), (-.06, F + .1, -.08, -.1, .04), (.1, F + .07, .02, -.12, .035)]:
    strand(V((x0, -HD * .98, z0)), V((x0 + dx * .4, -HD * 1.12, z0 + dz * .45)), V((x0 + dx * .85, -HD * 1.06, z0 + dz)), w, .016)
for sx in (-1, 1):   # 横がみ（ほおを囲む）とえりあし
    strand(V((sx * HW * .95, -HD * .45, F + .04)), V((sx * HW * 1.1, -HD * .55, F - .05)), V((sx * HW * 1.0, -HD * .45, F - .12)), .04, .014)
    strand(V((sx * HW * .7, HD * .9, F - .02)), V((sx * HW * .95, HD * 1.15, F - .09)), V((sx * HW * 1.1, HD * 1.05, F - .15)), .05)
strand(V((0, HD * .9, F)), V((0, HD * 1.2, F - .08)), V((.02, HD * 1.08, F - .16)), .06)
strand(V((.02, -HD * .2, F + HHt * 1.1)), V((.05, -HD * .2, F + HHt * 1.4)), V((.0, HD * .3, F + HHt * 1.45)), .012, .01)   # あほ毛

# ---- 体：首・胴（小さい）・上着のすそ・ベスト・ベルト ----
skin, tun, vest, lin = mat('skin', .6), mat('tunic'), mat('vest', .7), mat('linen')
loft('neck', [(V((0, .0, SH + .02)), .028, .026), (V((0, .0, CHIN + .02)), .026, .024)], skin, n=10)
torso = [(V((0, 0, HIP - .02)), .1, .075), (V((0, 0, HIP + .08)), .1, .072), (V((0, 0, HIP + .17)), .095, .07), (V((0, -.005, SH - .04)), .115, .075), (V((0, 0, SH + .01)), .11, .07), (V((0, 0, SH + .04)), .05, .04)]
loft('tunic', torso, tun, n=16)
loft('tunic_skirt', [(V((0, 0, HIP + .1)), .102, .078), (V((0, 0, HIP - .02)), .12, .095), (V((0, .005, HIP - .14)), .16, .13), (V((0, .01, HIP - .2)), .18, .15)], tun, n=20, cap0=False, cap1=False, solid=.008)
loft('trim', [(V((0, .01, HIP - .2)), .181, .151), (V((0, .01, HIP - .225)), .183, .153)], mat('scarf', .8), n=20, cap0=False, cap1=False, solid=.01)
# ベスト：胴より少し外。前は あいている（前の 2 列を消す）
bm = bmesh.new()
rings = [(HIP + .1, .104, .079), (HIP + .2, .1, .076), (SH - .04, .12, .081), (SH, .114, .076)]
vs = []
for z, rx, ry in rings:
    ring = []
    for k in range(18):
        t = 2 * math.pi * k / 18; ring.append(bm.verts.new(V((math.sin(t) * rx, math.cos(t) * ry, z))))
    vs.append(ring)
for i in range(len(vs) - 1):
    for k in range(18):
        if k in (8, 9): continue   # 前（−y）は あける
        bm.faces.new((vs[i][k], vs[i][(k + 1) % 18], vs[i + 1][(k + 1) % 18], vs[i + 1][k]))
bmesh.ops.recalc_face_normals(bm, faces=bm.faces); obj_from_bm('vest', bm, vest, subdiv=2, solid=.008)
loft('belt', [(V((0, 0, HIP + .045)), .108, .083), (V((0, 0, HIP + .075)), .106, .081)], mat('belt', .6), n=20, cap0=False, cap1=False, solid=.012)
b = bpy.ops.mesh.primitive_cube_add(size=1, location=(0, -.088, HIP + .06)); bk = bpy.context.object; bk.scale = (.045, .012, .036); bk.data.materials.append(mat('brass', .35, .9))
m = bk.modifiers.new('bv', 'BEVEL'); m.width = .004; m.segments = 2
# スカーフ：首の厚い輪と、背中へ流れる 2 本のはし
loft('scarf', [(V((0, .0, SH - .01)), .07, .06), (V((0, -.005, SH + .03)), .072, .062), (V((0, 0, SH + .07)), .052, .05)], mat('scarf'), n=16, cap0=False, cap1=False, solid=.012)
for sx, L in ((-1, .24), (1, .17)):
    strand(V((sx * .025, .06, SH + .03)), V((sx * .04, .1, SH - L * .4)), V((sx * .05, .105, SH - L)), .05, .01, 'scarf_tail').data.materials[0] = mat('scarf')

# ---- うで：ふくらんだそで → 下に着たそで → 手ぶくろの広い口 → 大きな手（ミトンに近い） ----
for sx in (-1, 1):
    s0 = V((sx * .118, 0, SH - .01)); el = V((sx * .17, .005, SH - .17)); wr = V((sx * .2, -.01, SH - .31)); hd = V((sx * .215, -.02, SH - .4))
    loft('sleeve', [(s0 + V((0, 0, .02)), .035, .035), (s0 * .6 + el * .4, .062, .062), (s0 * .2 + el * .8, .055, .055), (el, .035, .035)], lin, n=12)
    loft('forearm', [(el, .03, .03), (el * .5 + wr * .5, .03, .03), (wr, .032, .032)], lin, n=10)
    loft('cuff', [(wr + (el - wr) * .3, .034, .034), (wr, .05, .05), (wr + (wr - el) * .12, .052, .052)], mat('glove', .7), n=12, cap0=False, cap1=False, solid=.006)
    loft('hand', [(wr + (wr - el) * .05, .03, .028), (wr * .4 + hd * .6, .04, .03), (hd, .036, .026), (hd + (hd - wr) * .35, .02, .016)], mat('glove', .7), n=10)
    loft('thumb', [(wr * .3 + hd * .7 + V((0, -.03, 0)), .013, .013), (hd + V((sx * -.005, -.045, .01)), .011, .011)], mat('glove', .7), n=8)

# ---- 足：だぶついたズボン → 折り返しの大きなブーツ ----
for sx in (-1, 1):
    hp = V((sx * .055, 0, HIP)); kn = V((sx * .06, -.005, KNEE)); an = V((sx * .062, 0, ANK + .06))
    loft('leg', [(hp + V((0, 0, .02)), .055, .055), (hp * .5 + kn * .5, .06, .058), (kn, .052, .05), (kn * .5 + an * .5, .056, .052), (an, .045, .043)], mat('pants'), n=12)
    loft('boot', [(an + V((0, 0, .04)), .052, .05), (an + V((0, 0, .015)), .058, .056), (an - V((0, 0, .03)), .046, .046), (V((sx * .062, -.005, .06)), .05, .05)], mat('boot', .6), n=14, cap0=False)
    loft('boot_cuff', [(an + V((0, 0, .055)), .066, .064), (an + V((0, 0, .02)), .062, .06)], mat('boot', .6), n=14, cap0=False, cap1=False, solid=.012)
    loft('foot', [(V((sx * .062, .035, .045)), .045, .045), (V((sx * .062, -.03, .045)), .052, .05), (V((sx * .064, -.1, .035)), .046, .036), (V((sx * .064, -.13, .03)), .026, .022)], mat('boot', .6), n=12)
    loft('sole', [(V((sx * .062, .05, .008)), .048, .02), (V((sx * .064, -.135, .008)), .04, .02)], mat('belt', .7), n=10)

# ---- 剣（こしの左）とふくろ（右） ----
sw = loft('scabbard', [(V((.15, .03, HIP + .05)), .016, .026), (V((.2, .13, HIP - .24)), .018, .03), (V((.203, .135, HIP - .26)), .008, .012)], mat('belt', .6), n=8, subdiv=1)
loft('guard', [(V((.142, .025, HIP + .07)), .006, .04), (V((.142, .025, HIP + .085)), .006, .04)], mat('brass', .35, .9), n=8, subdiv=1)
loft('grip', [(V((.142, .025, HIP + .085)), .011, .011), (V((.13, .018, HIP + .17)), .011, .011)], mat('vest', .7), n=8)
loft('pommel', [(V((.13, .018, HIP + .17)), .016, .016), (V((.128, .017, HIP + .19)), .004, .004)], mat('brass', .35, .9), n=8)
loft('pouch', [(V((-.13, -.02, HIP + .04)), .03, .02), (V((-.135, -.025, HIP - .03)), .042, .03), (V((-.135, -.025, HIP - .07)), .03, .02)], mat('vest', .7), n=10)

# ---- まとめて、modifier を形にし、1 つのシーンとして書き出す ----
bpy.ops.object.select_all(action='SELECT')
for o in bpy.context.selected_objects:
    bpy.context.view_layer.objects.active = o
    for m in list(o.modifiers): bpy.ops.object.modifier_apply(modifier=m.name)
tris = sum(len(o.data.polygons) for o in bpy.data.objects if o.type == 'MESH')
print('HERO faces', tris)
name = ARGS[0] if ARGS else 'hero-smooth'
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, '..', 'blender', name + '.blend'))
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, name + '.glb'), export_format='GLB', export_apply=True, export_yup=True)
print('WROTE', name)
