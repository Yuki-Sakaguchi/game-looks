# turn_paint.py が作った turn_model.json（形・UV）と turn_atlas.png（テクスチャ）から、Blender で glb を書き出す ─ 3 段の 3 段め
#   blender -b --factory-startup --python game-looks-17/blender/turn_glb.py -- [作業フォルダ] <出力.glb> [--lod low|dense]
# 材質は 1 つ（絵を ドットのまま はる・アルファで切りぬく・両面）。部品ごとに べつの物体にし、骨と動き・ポーズ（turn_motion.py）を付ける。
# 形と 骨の 休みの形は 図のまま（A 字）。書き出したあと、関節の ふだんの角度を pose-T（T 字）にする（何も動かさないときは T 字に見える）。
# ポーズ: pose-T・pose-A（図のまま）・pose-stand（立ち）・pose-hips（腰に手）・pose-wave（手をふる）。
#   動き: idle（待機 12 秒）・walk（歩く 0.67 秒）・run（走る 0.47 秒）・jump（ジャンプ 0.93 秒）。歩き・走りの 地面での速さは 骨の物体の extras に入れる
#   （speeds＝平均、vel＝コマごと。30 コマ/秒）。
import bpy, json, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import turn_motion as TM
args = sys.argv[sys.argv.index('--') + 1:]; lod = 'low'
if '--lod' in args: lod = args[args.index('--lod') + 1]; args = args[:args.index('--lod')] + args[args.index('--lod') + 2:]
work = args[0] if len(args) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), 'work'); out = args[-1]; sfx = '' if lod == 'low' else '-dense'
src, atlas = os.path.join(work, f'turn_model{sfx}.json'), os.path.join(work, f'turn_atlas{sfx}.png')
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
    ob = bpy.data.objects.new(part['name'], me); bpy.context.scene.collection.objects.link(ob); part['ob'] = ob
arm = TM.build_armature(S)
for part in D['parts']: TM.skin(part['ob'], part['name'], part['V'], arm)
qT = TM.tpose_rotations(arm)   # T 字の回転（形は 変えない）
bpy.context.scene.render.fps = TM.FPS
speeds, vel = TM.bake(arm, S, qT); arm['speeds'] = speeds; arm['vel'] = vel   # vel: コマごとの速さ（ページで 足が すべらないように 進める）
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_yup=True, export_apply=False, export_animations=True,
                          export_animation_mode='NLA_TRACKS', export_force_sampling=True, export_extras=True, export_reset_pose_bones=True)
print('書き出し', out, sum(len(p['F']) for p in D['parts']), '面', '速さ', speeds)

def set_default_pose(path, clip):
    """glb の 関節の ふだんの角度（node の rotation・translation・scale）を、動き clip の 最初のコマの値にする"""
    import struct
    b = open(path, 'rb').read(); magic, ver, _ = struct.unpack('<III', b[:12])
    jl, jt = struct.unpack('<II', b[12:20]); js = json.loads(b[20:20 + jl]); rest = b[20 + jl:]
    bl, _ = struct.unpack('<II', rest[:8]); data = rest[8:8 + bl]
    anim = next(a for a in js['animations'] if a['name'] == clip); n_set = 0
    for ch in anim['channels']:
        node, path_ = ch['target'].get('node'), ch['target']['path']
        if node is None or path_ not in ('rotation', 'translation', 'scale'): continue
        acc = js['accessors'][anim['samplers'][ch['sampler']]['output']]; bv = js['bufferViews'][acc['bufferView']]
        k = {'VEC3': 3, 'VEC4': 4}[acc['type']]; assert acc['componentType'] == 5126
        js['nodes'][node][path_] = [round(x, 7) for x in struct.unpack_from('<%df' % k, data, bv.get('byteOffset', 0) + acc.get('byteOffset', 0))]; n_set += 1
    jb = json.dumps(js, separators=(',', ':')).encode(); jb += b' ' * ((4 - len(jb) % 4) % 4)
    open(path, 'wb').write(struct.pack('<III', magic, ver, 20 + len(jb) + len(rest)) + struct.pack('<II', len(jb), jt) + jb + rest)
    print('ふだんの形 →', clip, n_set, 'か所')
set_default_pose(out, 'pose-T')
