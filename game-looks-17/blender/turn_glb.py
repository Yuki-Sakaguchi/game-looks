# turn_paint.py が作った turn_model.json（形・UV）と turn_atlas.png（テクスチャ）から、Blender で glb を書き出す ─ 3 段の 3 段め
#   blender -b --factory-startup --python game-looks-17/blender/turn_glb.py -- [作業フォルダ] <出力.glb>
# 材質は 1 つ（絵を ドットのまま はる・アルファで切りぬく・両面）。部品ごとに べつの物体にする（あとで 動かせるように）。
import bpy, json, sys, os
args = sys.argv[sys.argv.index('--') + 1:]
work = args[0] if len(args) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), 'work'); out = args[-1]
src, atlas = os.path.join(work, 'turn_model.json'), os.path.join(work, 'turn_atlas.png')
D = json.load(open(src)); S = D['scale']
bpy.ops.wm.read_factory_settings(use_empty=True)
img = bpy.data.images.load(atlas); img.pack()
mat = bpy.data.materials.new('hero-turn'); mat.use_nodes = True; nt = mat.node_tree; bsdf = nt.nodes['Principled BSDF']
tex = nt.nodes.new('ShaderNodeTexImage'); tex.image = img; tex.interpolation = 'Closest'
nt.links.new(tex.outputs['Color'], bsdf.inputs['Base Color']); nt.links.new(tex.outputs['Alpha'], bsdf.inputs['Alpha'])
bsdf.inputs['Roughness'].default_value = 1.0
mat.blend_method = 'CLIP'; mat.alpha_threshold = 0.5; mat.use_backface_culling = False
for part in D['parts']:
    me = bpy.data.meshes.new(part['name'])
    me.from_pydata([(x * S, y * S, z * S) for x, y, z in part['V']], [], part['F']); me.update()
    uv = me.uv_layers.new(name='UVMap')
    for poly in me.polygons:
        for k, li in enumerate(poly.loop_indices): uv.data[li].uv = part['UV'][poly.index][k]
    me.materials.append(mat)
    ob = bpy.data.objects.new(part['name'], me); bpy.context.scene.collection.objects.link(ob)
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_yup=True, export_apply=False)
print('書き出し', out, sum(len(p['F']) for p in D['parts']), '面')
