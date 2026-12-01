# 3 面図から作った主人公に、骨（アーマチュア）と 動き（待機・歩く・走る・ジャンプ）・ポーズを付ける。turn_glb.py から使う（Blender の中で動く）
#
# 休みの形（ポーズを付けないときの形）は T 字: 図の A 字の うでを 水平まで上げた形を メッシュに焼き、それを骨の 休みの形にする（to_tpose）。
# ポーズ: A 字（図のまま）・立ち・腰に手・手をふる。動きと同じく 骨ごとの回転で作り、1 コマの動きとして 同じ glb に入れる（pose-*）。
# 骨: 腰 → 背中 → むね → 首 → 頭、むね → 上うで → 前うで → 手（左右）、腰 → もも → すね → 足（左右）。関節の位置は 3 面図の形から はかった物（px）。
# 重み: 部品ごとに 骨の線にそって決める（関節の前後は なめらかに まぜる）。かみ・頭は頭、剣は腰、肩当ては 上うでと むね に半分ずつ。
# 動き: 毎コマ、骨ごとに「休みの形の向きで何度まわすか」を計算して キーを打つ。腰の高さは、いちばん低い足のうらが 地面に つくように合わせる
#   （足がうかない・しずまない）。走るときは 足を開いた所で 3 cm はずむ。歩き・走りの角度は、ゲーム 06 で持ち主と合わせた R.walk・TL.dash と同じ。
import bpy, math
from mathutils import Vector, Quaternion

FPS = 30
J = {   # 関節（px。左がわ＝+X。右は X を反転）
    'hips': (0, 0, 300), 'spine': (0, 0, 345), 'chest': (0, 4, 410), 'neck': (0, 12, 486), 'head': (0, 10, 526), 'headTop': (0, 5, 700),
    'shoulder': (58, 12, 468), 'elbow': (118, 12, 405), 'wrist': (158, 0, 345), 'tip': (186, -12, 272),
    'hip': (40, -2, 286), 'knee': (51, -4, 200), 'ankle': (58, 6, 55), 'toe': (74, -85, 12)}
SOLE = [(58, 30, 0), (68, -30, 0), (76, -92, 2)]   # 足のうらの 3 点（かかと・まん中・つま先）
FWD, UP, XA = Vector((0, -1, 0)), Vector((0, 0, 1)), Vector((1, 0, 0))

def jp(n, s=1):
    x, y, z = J[n]; return Vector((x * s, y, z))
def bones():
    out = [('hips', None, 'hips', 'spine', 1), ('spine', 'hips', 'spine', 'chest', 1), ('chest', 'spine', 'chest', 'neck', 1),
           ('neck', 'chest', 'neck', 'head', 1), ('head', 'neck', 'head', 'headTop', 1)]
    for S, s in (('L', 1), ('R', -1)):
        out += [('upperArm' + S, 'chest', 'shoulder', 'elbow', s), ('forearm' + S, 'upperArm' + S, 'elbow', 'wrist', s), ('hand' + S, 'forearm' + S, 'wrist', 'tip', s),
                ('thigh' + S, 'hips', 'hip', 'knee', s), ('shin' + S, 'thigh' + S, 'knee', 'ankle', s), ('foot' + S, 'shin' + S, 'ankle', 'toe', s)]
    return out
DIR = {n: (jp(t, s) - jp(h, s)).normalized() for n, p, h, t, s in bones()}   # 骨の向き（休みの形）。T 字にしたあとは 読みなおす

def build_armature(S):
    data = bpy.data.armatures.new('hero-rig'); arm = bpy.data.objects.new('hero-rig', data)
    bpy.context.scene.collection.objects.link(arm); bpy.context.view_layer.objects.active = arm; arm.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    for n, p, h, t, s in bones():
        b = data.edit_bones.new(n); b.head = jp(h, s) * S; b.tail = jp(t, s) * S; b.roll = 0
        if p: b.parent = data.edit_bones[p]
    bpy.ops.object.mode_set(mode='OBJECT')
    return arm

# ---------- 重み ----------
def sm(a, b, x):   # a→b で 0→1 になる なめらかな段（a > b でもよい）
    t = min(1.0, max(0.0, (x - a) / (b - a))); return t * t * (3 - 2 * t)
def weights(part, v):
    x, y, z = v; S = 'L' if x >= 0 else 'R'; s = 1 if x >= 0 else -1; V = Vector(v)
    if part in ('head', 'hair'): return {'head': 1}
    if part == 'sword': return {'hips': 1}
    if part == 'cravat': return {'chest': .7, 'neck': .3}
    if part == 'pauldron': return {'upperArmL': .55, 'chest': .45}
    if part == 'neck':
        a, h = sm(474, 494, z), sm(512, 528, z); return {'chest': 1 - a, 'neck': a * (1 - h), 'head': a * h}
    if part == 'torso':
        a, b = sm(318, 352, z), sm(392, 428, z); w = {'hips': 1 - a, 'spine': a * (1 - b), 'chest': a * b}
        f = .65 * sm(320, 272, z) * sm(4, 28, abs(x))   # こしの下は もも にも少し（足をふっても ズボンが さけない）
        w = {k: q * (1 - f) for k, q in w.items()}; w['thigh' + S] = f; return w
    if part.startswith('arm'):
        sh, el, wr, tp = jp('shoulder', s), jp('elbow', s), jp('wrist', s), jp('tip', s)
        ua, fa, hd = (el - sh).normalized(), (wr - el).normalized(), (tp - wr).normalized()
        a = sm(-16, 8, (V - sh).dot(ua)); e = sm(-14, 14, (V - el).dot((ua + fa).normalized())); w_ = sm(-6, 8, (V - wr).dot((fa + hd).normalized()))
        return {'chest': 1 - a, 'upperArm' + S: a * (1 - e), 'forearm' + S: a * e * (1 - w_), 'hand' + S: a * e * w_}
    if part.startswith('leg'):
        hp, kn, an = jp('hip', s), jp('knee', s), jp('ankle', s); th, sh_ = (kn - hp).normalized(), (an - kn).normalized()
        a = sm(-22, 4, (V - hp).dot(th)); k = sm(-18, 18, (V - kn).dot((th + sh_).normalized()))
        return {'hips': 1 - a, 'thigh' + S: a * (1 - k), 'shin' + S: a * k}
    if part.startswith('boot'):
        an, to = jp('ankle', s), jp('toe', s); f = sm(0, 22, (V - an).dot((to - an).normalized())) * sm(60, 30, z)
        return {'shin' + S: 1 - f, 'foot' + S: f}
    return {'hips': 1}
def to_tpose(arm, meshes):
    """図の A 字の うで（上うで・前うで・手）を 水平まで上げ、その形を メッシュに焼いて、骨の 休みの形にする（T 字）。
    A 字に もどすための回転（骨ごとの ローカルの回転）を返す"""
    pbs = arm.pose.bones; qT = {}
    for pb in pbs: pb.rotation_mode = 'QUATERNION'; pb.rotation_quaternion = Quaternion(); pb.location = (0, 0, 0)
    for S, s in (('L', 1), ('R', -1)):
        for n in ('upperArm', 'forearm', 'hand'):
            pb = pbs[n + S]; bpy.context.view_layer.update()
            q = pb.matrix.to_quaternion(); d = (q @ Vector((0, 1, 0))).normalized()   # いまの骨の向き（親の回転を ふくむ）
            ql = q.inverted() @ d.rotation_difference(Vector((s, 0, 0))) @ q; pb.rotation_quaternion = ql; qT[n + S] = ql.copy()
    bpy.context.view_layer.update()
    for ob in meshes:
        with bpy.context.temp_override(object=ob, active_object=ob, selected_objects=[ob], selected_editable_objects=[ob]):
            bpy.ops.object.modifier_apply(modifier='rig')
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode='POSE'); bpy.ops.pose.armature_apply(selected=False); bpy.ops.object.mode_set(mode='OBJECT')
    for ob in meshes:
        m = ob.modifiers.new('rig', 'ARMATURE'); m.object = arm
    for b in arm.data.bones: DIR[b.name] = (b.tail_local - b.head_local).normalized()
    return {k: q.inverted() for k, q in qT.items()}
def skin(ob, part, verts_px, arm):
    groups = {}
    for i, v in enumerate(verts_px):
        w = {k: q for k, q in weights(part, v).items() if q > 1e-4}; tot = sum(w.values())
        for k, q in w.items():
            g = groups.get(k) or ob.vertex_groups.new(name=k); groups[k] = g; g.add([i], q / tot, 'REPLACE')
    m = ob.modifiers.new('rig', 'ARMATURE'); m.object = arm; ob.parent = arm

# ---------- 形（骨ごとの「休みの形の向き」での回転） ----------
def rot(axis, a):
    return Quaternion(axis.normalized(), a)
def toward(d, target, a):   # 向き d を target の方へ a だけ まわす
    ax = d.cross(target); return Quaternion(ax.normalized(), a) if ax.length > 1e-6 else Quaternion()
def relax(S, out_deg):   # 休みの形の うで（T 字）を、体の横へ おろす（下から 外へ out_deg 度。90 で 水平）
    s = 1 if S == 'L' else -1; d = DIR['upperArm' + S]
    return d.rotation_difference(Vector((s * math.sin(math.radians(out_deg)), 0, -math.cos(math.radians(out_deg)))))
def body(P):
    """P: 角度の辞書 → 骨ごとの回転（休みの形の向き）。足・うでは 前へ＋、ひざ・ひじは 曲げ＋。
    左右べつに したいときは 名前に L・R を付ける（armOutL・legOutR・wristL など）。
    elbowRoll（度）: ひじを曲げる向き。0 は前、90 は 体の内がわ（腰に手）、−90 は 上（手をふる）。twist: 前うでの ねじり"""
    q = {}
    q['hips'] = rot(UP, P.get('hipYaw', 0)) @ toward(UP, FWD, P.get('hipLean', 0))
    q['spine'] = rot(UP, P.get('spineYaw', 0)) @ toward(UP, FWD, P.get('lean', 0) * .55)
    q['chest'] = rot(UP, P.get('chestYaw', 0)) @ toward(UP, FWD, P.get('lean', 0) * .45 + P.get('breath', 0))
    q['neck'] = toward(DIR['neck'], FWD, P.get('nod', 0) * .4)
    q['head'] = rot(UP, P.get('look', 0)) @ toward(DIR['head'], FWD, P.get('nod', 0) * .6)
    for S in 'LR':
        s = 1 if S == 'L' else -1
        q['upperArm' + S] = rot(XA, -P['arm' + S]) @ relax(S, P.get('armOut' + S, P.get('armOut', 9)))
        roll = math.radians(P.get('elbowRoll' + S, 0)); bend = FWD * math.cos(roll) - UP * math.sin(roll)
        q['forearm' + S] = toward(DIR['forearm' + S], bend, P['elbow' + S]) @ rot(DIR['forearm' + S], s * P.get('twist' + S, 0))
        q['hand' + S] = toward(DIR['hand' + S], FWD, P.get('wrist' + S, P.get('wristFlex', .1)))
        q['thigh' + S] = rot(UP, 0) @ toward(DIR['thigh' + S], FWD, P['leg' + S]) @ toward(DIR['thigh' + S], XA * s, P.get('legOut' + S, P.get('legOut', 0)))
        q['shin' + S] = toward(DIR['shin' + S], -FWD, P['knee' + S])
        q['foot' + S] = toward(DIR['foot' + S], UP, P['foot' + S])
    return q

# ---------- 動き（t は 秒。歩き・走りは くりかえし） ----------
def pose_idle(t):
    w = 2 * math.pi / 12; br = math.sin(4 * w * t)
    return dict(armL=br * .03, armR=br * .03, elbowL=.14, elbowR=.14, legL=0, legR=0, kneeL=.03, kneeR=.03, footL=0, footR=0,
                armOut=10, breath=br * .015, nod=math.sin(w * t) * .04, look=math.sin(w * t) * .3, lean=0), 0.0   # うでは 外へ 10°（ふくらんだ ズボンに 手が めりこまない）
def pose_walk(t, T):
    th = 2 * math.pi * t / T; a, b = math.sin(th), math.cos(th)
    P = dict(legL=.62 * a, legR=-.62 * a, kneeL=.95 * max(0, b) + .08, kneeR=.95 * max(0, -b) + .08,
             armL=-.55 * a, armR=.55 * a, elbowL=.28 + .5 * max(0, -a), elbowR=.28 + .5 * max(0, a),
             lean=.07, hipYaw=-.06 * a, chestYaw=.16 * a, look=-.08 * a, nod=-.03, armOut=8)
    for S, ph in (('L', th), ('R', th + math.pi)):   # 足首: ふり出しで つま先を上げ、けり出しで のばす
        P['foot' + S] = .22 * max(0, math.sin(ph + .5)) ** 2 - .35 * max(0, -math.sin(ph - .35)) ** 3
    return P, 0.0
def pose_run(t, T, k=1.0):
    th = 2 * math.pi * t / T; a = math.sin(th); sw = .55 + .55 * k
    P = dict(legL=a * sw + .15 * k, legR=-a * sw + .15 * k,
             kneeL=.25 + (.6 + .9 * k) * max(0, math.sin(th + 1.1)), kneeR=.25 + (.6 + .9 * k) * max(0, math.sin(th + 1.1 + math.pi)),
             armL=-a * (.6 + .5 * k), armR=a * (.6 + .5 * k), elbowL=1.2 + .25 * max(0, -a), elbowR=1.2 + .25 * max(0, a),
             lean=.18 + .2 * k, chestYaw=.1 * a, hipYaw=-.05 * a, look=-.06 * a, nod=-(.12 + .12 * k) * 1.6, armOut=12)
    for S, ph in (('L', th), ('R', th + math.pi)):
        P['foot' + S] = .25 * max(0, math.sin(ph + .4)) ** 2 - .55 * max(0, -math.sin(ph - .2)) ** 2
    return P, .03 * k * abs(a)   # 足を開いた所で 3 cm はずむ（空中）
JUMP_KEYS = [   # (秒, 形)。腰の高さは 足が地面に つく高さ（空中は べつに足す）
    (0.00, dict(legL=0, legR=0, kneeL=.03, kneeR=.03, armL=0, armR=0, elbowL=.14, elbowR=.14, footL=0, footR=0, lean=0, armOut=6, nod=0)),
    (0.13, dict(legL=.55, legR=.55, kneeL=1.05, kneeR=1.05, armL=-.75, armR=-.75, elbowL=.3, elbowR=.3, footL=.25, footR=.25, lean=.32, armOut=10, nod=.1)),
    (0.25, dict(legL=.05, legR=-.05, kneeL=.05, kneeR=.08, armL=2.2, armR=1.9, elbowL=.5, elbowR=.5, footL=-.45, footR=-.45, lean=-.04, armOut=16, nod=-.12)),   # ふみきり: うでを 前上へ ふり上げる
    (0.45, dict(legL=.75, legR=.35, kneeL=1.3, kneeR=1.0, armL=.45, armR=.3, elbowL=.55, elbowR=.55, footL=-.2, footR=-.15, lean=.08, armOut=58, nod=-.05)),   # 空中: うでを 横へ ひらいて 体を ささえる
    (0.66, dict(legL=.3, legR=.15, kneeL=.35, kneeR=.3, armL=.3, armR=.25, elbowL=.45, elbowR=.45, footL=.15, footR=.15, lean=.05, armOut=38, nod=0)),
    (0.76, dict(legL=.6, legR=.6, kneeL=1.1, kneeR=1.1, armL=-.1, armR=-.1, elbowL=.35, elbowR=.35, footL=.3, footR=.3, lean=.3, armOut=18, nod=.12)),
    (0.93, dict(legL=0, legR=0, kneeL=.03, kneeR=.03, armL=0, armR=0, elbowL=.14, elbowR=.14, footL=0, footR=0, lean=0, armOut=6, nod=0))]
JUMP_AIR = (0.25, 0.66, .42)   # 地面を はなれる・つく 秒と、いちばん高い所（m）
def pose_jump(t):
    for (t0, A), (t1, B) in zip(JUMP_KEYS, JUMP_KEYS[1:]):
        if t <= t1:
            u = sm(0, 1, (t - t0) / (t1 - t0)); break
    else: (t0, A), (t1, B), u = JUMP_KEYS[-2], JUMP_KEYS[-1], 1
    P = {k: A[k] + (B[k] - A[k]) * u for k in A}
    a, b, h = JUMP_AIR; air = 4 * h * (t - a) * (b - t) / (b - a) ** 2 if a < t < b else 0.0
    return P, air
CLIPS = [('idle', 360, True), ('walk', 20, True), ('run', 14, True), ('jump', 28, False)]   # 名前・コマ数（30 コマ/秒）・くりかえすか
STILL = dict(legL=0, legR=0, kneeL=.03, kneeR=.03, footL=0, footR=0, armL=0, armR=0, elbowL=.2, elbowR=.2)
POSES = {   # ポーズ（1 コマ）。A は 図の A 字（休みの形を作るときの回転の 逆）
    'stand': dict(STILL, armOut=13, wristFlex=.12, legOut=.03),                                                        # 立ち
    'hips': dict(STILL, armL=-.3, armR=-.3, armOut=50, elbowL=1.75, elbowR=1.75, elbowRollL=90, elbowRollR=90,          # 腰に手
                 wristFlex=-.2, legOut=.1, lean=-.06, nod=-.05),
    'wave': dict(STILL, armOutL=13, armOutR=96, elbowR=1.35, elbowRollR=-90, twistR=1.3, wristR=0, legOut=.04,         # 手をふる（右手。上うでは ほぼ水平、前うでは 少し外へ ひらいて上。手が かみに かからない）
                 look=-.12, nod=-.04),
}

def bake(arm, S, qA=None):
    """動きを アクションにして、書き出し用に NLA の帯に のせる。歩き・走りの 地面での速さ（平均と コマごと、m/秒）を返す。
    1 回め: アクションを付けずに 形を作り、足のうらの高さから 腰の高さを決める（付けたままだと 評価で形が上書きされる）。2 回め: キーを打つ"""
    pbs = arm.pose.bones; rest = {pb.name: pb.bone.matrix_local.to_quaternion() for pb in pbs}
    hips_rest = pbs['hips'].bone.matrix_local.to_3x3()
    soles = {f: [Vector((x * s, y, z)) * S for x, y, z in SOLE] for f, s in (('footL', 1), ('footR', -1))}
    speeds = {}; vel = {}; baked = []
    for pb in pbs: pb.rotation_mode = 'QUATERNION'
    def lowest():
        bpy.context.view_layer.update(); pts = {}
        for ft, ps in soles.items():
            M = pbs[ft].matrix @ pbs[ft].bone.matrix_local.inverted(); pts[ft] = [M @ p for p in ps]
        low = {ft: min(p.z for p in q) for ft, q in pts.items()}; return low, pts
    for name, P in list(POSES.items()) + ([('A', None)] if qA else []):   # ポーズ（1 コマを 2 回 打つ）
        B = body(P) if P else {}; Q = {}
        for n in rest: Q[n] = qA.get(n, Quaternion()) if P is None else rest[n].inverted() @ B.get(n, Quaternion()) @ rest[n]
        for n, ql in Q.items(): pbs[n].rotation_quaternion = ql
        pbs['hips'].location = (0, 0, 0); low, _ = lowest()
        loc = hips_rest.inverted() @ Vector((0, 0, -min(low.values())))
        baked.append(('pose-' + name, 1, False, [(Q, loc), (Q, loc)]))
    for name, N, loop in CLIPS:   # 1 回め（アニメーションの データが まだ無いうちに、全部の動きを計算する）
        frames = []; prev = {}; jump_base = None; contact = []
        for f in range(N + 1):
            t = f / FPS
            if name == 'idle': P, lift = pose_idle(t)
            elif name == 'walk': P, lift = pose_walk(t, N / FPS)
            elif name == 'run': P, lift = pose_run(t, N / FPS)
            else: P, lift = pose_jump(t)
            Q = {}
            for n, qd in body(P).items():
                ql = rest[n].inverted() @ qd @ rest[n]
                if n in prev and ql.dot(prev[n]) < 0: ql.negate()
                prev[n] = Q[n] = ql; pbs[n].rotation_quaternion = ql
            pbs['hips'].location = (0, 0, 0); bpy.context.view_layer.update()
            pts = {}
            for ft, ps in soles.items():
                M = pbs[ft].matrix @ pbs[ft].bone.matrix_local.inverted(); pts[ft] = [M @ p for p in ps]
            low = {ft: min(p.z for p in q) for ft, q in pts.items()}; lo = min(low.values())
            if name == 'jump':   # 空中は 地面を はなれた時の高さを たもつ
                a, b, h = JUMP_AIR
                if t <= a or jump_base is None: jump_base = -lo
                drop = jump_base if a < t < b else -lo
            else: drop = -lo
            frames.append((Q, hips_rest.inverted() @ Vector((0, 0, drop + lift))))
            ft = min(low, key=low.get); contact.append((ft, sum(p.y for p in pts[ft]) / 3, lift < .015))   # いちばん低い足と その前後の位置（走りで 空中の時は ついていない）
        baked.append((name, N, loop, frames))
        if name in ('walk', 'run'):   # コマごとの 地面での速さ＝ついている足が うしろへ動く速さ。足が はなれている（走りの空中）コマは 前後から うめる
            v = [None] * N
            for i in range(N):
                a, b = contact[i], contact[i + 1]
                if a[0] == b[0] and a[2] and b[2] and (b[1] - a[1]) > 0: v[i] = (b[1] - a[1]) * FPS
            known = [i for i in range(N) if v[i] is not None]
            for i in range(N):
                if v[i] is None:
                    p_ = max([k for k in known if k < i], default=known[-1] - N); n_ = min([k for k in known if k > i], default=known[0] + N)
                    vp, vn = v[p_ % N], v[n_ % N]; v[i] = vp + (vn - vp) * (i - p_) / (n_ - p_)
            speeds[name] = round(sum(v) / N, 3); vel[name] = [round(x, 3) for x in v]
    ad = arm.animation_data_create()
    for name, N, loop, frames in baked:   # 2 回め: キーを打ち、書き出し用に NLA の帯に のせる
        act = bpy.data.actions.new(name); act.use_fake_user = True; ad.action = act
        for f, (Q, loc) in enumerate(frames):
            for n, ql in Q.items(): pbs[n].rotation_quaternion = ql; pbs[n].keyframe_insert('rotation_quaternion', frame=f, group=n)
            pbs['hips'].location = loc; pbs['hips'].keyframe_insert('location', frame=f, group='hips')
        for fc in act.fcurves:
            for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'
        act.use_frame_range = True; act.frame_start, act.frame_end = 0, N; act.use_cyclic = loop
        tr = ad.nla_tracks.new(); tr.name = name; tr.strips.new(name, 0, act); ad.action = None
    for pb in pbs: pb.rotation_quaternion = Quaternion(); pb.location = (0, 0, 0)
    return speeds, vel
