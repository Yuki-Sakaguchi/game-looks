# hero.py で作った なめらかな主人公（blender/hero-smooth.blend）から、面を減らした仕上げを作る。
#   blender -b --factory-startup --python game-looks-17/blender/finish.py -- baked   … 約 6000 三角形。色と陰（AO）を 1024 の 1 枚に焼きこむ（PS2 くらいの見た目）
#   blender -b --factory-startup --python game-looks-17/blender/finish.py -- pixel   … 約 1800 三角形。128 の 1 枚に焼き、色を 24 段に丸めて ドット絵のテクスチャに（テイスト B に近い見た目）
# 焼きこみは Cycles（CPU）の「選んだ物からアクティブへ」。細かい形の色と陰を、少ない面の形の 1 枚の絵に写す。
import bpy, bmesh, sys, os, numpy as np
ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
KIND = ARGS[0] if ARGS else 'baked'
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, '..', 'models')
CFG = {'baked': dict(ratio=.085, size=1024, levels=0), 'pixel': dict(ratio=.026, size=128, levels=24)}[KIND]
bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, 'hero-smooth.blend'))
sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 16; sc.cycles.use_denoising = False
hi = [o for o in sc.objects if o.type == 'MESH']
# 少ない面の写し：全部を 1 つにまとめ、間引く
bpy.ops.object.select_all(action='DESELECT')
for o in hi: o.select_set(True)
bpy.context.view_layer.objects.active = hi[0]; bpy.ops.object.duplicate(); bpy.ops.object.join(); low = bpy.context.object; low.name = 'hero_low'
m = low.modifiers.new('dec', 'DECIMATE'); m.ratio = CFG['ratio']; bpy.ops.object.modifier_apply(modifier='dec')
bm = bmesh.new(); bm.from_mesh(low.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=.0005); bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=.0002); bmesh.ops.triangulate(bm, faces=bm.faces); bm.to_mesh(low.data); bm.free(); low.data.update()   # 間引いたあとの くずれた面を片づける
while low.data.color_attributes: low.data.color_attributes.remove(low.data.color_attributes[0])
for p in low.data.polygons: p.use_smooth = True
while low.data.uv_layers: low.data.uv_layers.remove(low.data.uv_layers[0])
low.data.uv_layers.new(name='UVMap')
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=.004 if KIND == 'baked' else .02); bpy.ops.object.mode_set(mode='OBJECT')
S = CFG['size']
def bake(kind):
    img = bpy.data.images.new('bake_' + kind, S, S, alpha=False); img.colorspace_settings.name = 'sRGB' if kind == 'DIFFUSE' else 'Non-Color'
    mt = bpy.data.materials.new('bake'); mt.use_nodes = True; n = mt.node_tree.nodes.new('ShaderNodeTexImage'); n.image = img; mt.node_tree.nodes.active = n
    low.data.materials.clear(); low.data.materials.append(mt)
    bpy.ops.object.select_all(action='DESELECT')
    for o in hi: o.select_set(True)
    low.select_set(True); bpy.context.view_layer.objects.active = low
    sc.render.bake.use_selected_to_active = True; sc.render.bake.cage_extrusion = .02; sc.render.bake.margin = 4 if KIND == 'baked' else 2
    if kind == 'DIFFUSE': sc.render.bake.use_pass_direct = False; sc.render.bake.use_pass_indirect = False; sc.render.bake.use_pass_color = True
    bpy.ops.object.bake(type=kind); return np.array(img.pixels[:]).reshape(S, S, 4)
col = bake('DIFFUSE'); ao = bake('AO')
# 色 × やわらかくした陰。sRGB のまま かけ算する
a = .55 + .45 * ao[..., :1]; out = col.copy(); out[..., :3] = np.clip(col[..., :3] * a, 0, 1)
if CFG['levels']: out[..., :3] = np.round(out[..., :3] * (CFG['levels'] - 1)) / (CFG['levels'] - 1)   # ドット絵：色の段を丸める
fin = bpy.data.images.new('hero_' + KIND, S, S, alpha=False); fin.pixels = out.ravel(); fin.pack()
mt = bpy.data.materials.new('hero_' + KIND); mt.use_nodes = True; nt = mt.node_tree; tx = nt.nodes.new('ShaderNodeTexImage'); tx.image = fin; tx.interpolation = 'Closest' if KIND == 'pixel' else 'Linear'
bs = nt.nodes['Principled BSDF']; nt.links.new(tx.outputs['Color'], bs.inputs['Base Color']); bs.inputs['Roughness'].default_value = .75
low.data.materials.clear(); low.data.materials.append(mt)
for o in hi: bpy.data.objects.remove(o, do_unlink=True)
bm = bmesh.new(); bm.from_mesh(low.data); bmesh.ops.triangulate(bm, faces=bm.faces); me2 = bpy.data.meshes.new('hero_' + KIND); bm.to_mesh(me2); bm.free()   # 書き出す前に、新しいメッシュに写しなおす（間引いたメッシュのまま書き出すと こわれることがあった）
me2.materials.append(mt); old = low.data; low.data = me2; bpy.data.meshes.remove(old); low.data.validate(clean_customdata=True)
print('FACES', len(low.data.polygons))
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, 'hero-' + KIND + '.glb'), export_format='GLB', export_yup=True)
print('WROTE', KIND)
