# Probe5: shape keys corretivos por pose (correcao em pose -> inversa LBS).
import bpy, math, json, os, statistics
PC = '<PC_HOME>/MWBS-VIDEO-STUDIO/01_PROJETOS/TREINAMENTO_3D_RODADA_01'
exec(open(PC + '/fit_v72_common.py').read())
src4 = open(PC + '/fit_v72_probe4.py').read()
bpy.ops.wm.open_mainfile(filepath=PC + '/homem-human-v71-blueprint-fit.blend')
sc = bpy.context.scene
body = bpy.data.objects['m_la01']; arm = bpy.data.objects['m_la01_skeleton']
sweater = bpy.data.objects['GF_homem_roupa_sueter']
pants = bpy.data.objects['GF_homem_roupa_calca']
for o in sc.objects:
    for ps in getattr(o, 'particle_systems', []):
        try: ps.use_hair_dynamics = False
        except Exception: pass
bvhs, full_bvh = body_region_bvhs(body)
_saved_action = arm.animation_data.action if arm.animation_data else None
if arm.animation_data: arm.animation_data.action = None
import re as _re
for _m in _re.finditer(r"\ndef (opposed_count|eval_mesh|measure|weights_w2|set_stack|recalc|taubin_root)\b.*?(?=\ndef |\n# estrutura|\nPOSES =)", src4, _re.S):
    exec(_m.group(0))

def set_pose(pose, loc=(0,0,0)):
    if arm.animation_data: arm.animation_data.action = None
    neutral_pose(arm)
    for name, e in pose.items():
        if name in arm.pose.bones:
            arm.pose.bones[name].rotation_euler = tuple(math.radians(v) for v in e)
    if 'pelvis' in arm.pose.bones: arm.pose.bones['pelvis'].location = loc
    bpy.context.view_layer.update()

def posed_base_verts(o):
    """Vertices da malha base deformados so pelo armature (sem solidify)."""
    tmp = o.copy(); tmp.data = o.data.copy(); tmp.name = 'TMP_posed'
    sc.collection.objects.link(tmp)
    while tmp.modifiers: tmp.modifiers.remove(tmp.modifiers[0])
    am = tmp.modifiers.new('arm', 'ARMATURE'); am.object = arm
    if tmp.data.shape_keys:
        for kb in tmp.data.shape_keys.key_blocks[1:]:
            kb.value = 0.0
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    eo = tmp.evaluated_get(dg); me = eo.to_mesh()
    vs = [eo.matrix_world @ v.co for v in me.vertices]
    eo.to_mesh_clear()
    bpy.data.objects.remove(tmp, do_unlink=True)
    return vs

def bone_matrices():
    bpy.context.view_layer.update()
    mats = {}
    for pb in arm.pose.bones:
        mats[pb.name] = (arm.matrix_world @ pb.matrix @
                         pb.bone.matrix_local.inverted() @
                         arm.matrix_world.inverted())
    return mats

def corrective_key(o, name, clearance=0.008, iters=40):
    """Na pose atual: empurra superficie base p/ fora da pele (verts +
    centroides de face), suaviza campo, converte p/ repouso via inversa LBS."""
    base = posed_base_verts(o)
    bvs, btris = eval_mesh(body)
    bbvh = BVHTree.FromPolygons([tuple(v) for v in bvs], btris)
    adj = adjacency(o.data)
    faces = [list(p.vertices) for p in o.data.polygons]
    disp = [Vector() for _ in base]
    for it in range(iters):
        moved = 0
        for i, p0 in enumerate(base):
            p = p0 + disp[i]
            d, loc, nrm = signed_dist(bbvh, p)
            if d is not None and d < clearance:
                disp[i] += (loc + nrm * clearance) - p
                moved += 1
        # centroides de face dentro: distribui aos vertices da face
        for f in faces:
            c = sum((base[i] + disp[i] for i in f), Vector()) / len(f)
            d, loc, nrm = signed_dist(bbvh, c)
            if d is not None and d < clearance * 0.75:
                push = ((loc + nrm * clearance * 0.75) - c) / len(f)
                for i in f: disp[i] += push
                moved += 1
        # suavizacao do campo (mantem magnitude onde empurrado)
        smooth = []
        for i in range(len(base)):
            if adj[i]:
                avg = sum((disp[j] for j in adj[i]), Vector()) / len(adj[i])
                smooth.append(disp[i].lerp(avg, 0.35))
            else:
                smooth.append(disp[i])
        disp = smooth
        if not moved:
            break
    maxd = max(d.length for d in disp)
    n_moved = sum(1 for d in disp if d.length > 0.001)
    # inversa LBS: A x + t = base + disp, A = soma w_i M_i
    mats = bone_matrices()
    if not o.data.shape_keys:
        o.shape_key_add(name='Basis')
    kb = o.shape_key_add(name=name)
    rest = [v.co.copy() for v in o.data.vertices]
    for i, v in enumerate(o.data.vertices):
        A = Matrix.Identity(4)
        acc = None
        for g in v.groups:
            gname = o.vertex_groups[g.group].name
            if gname in mats:
                m = mats[gname] * g.weight
                acc = m if acc is None else acc + m
        target = base[i] + disp[i]
        if acc is None:
            kb.data[i].co = rest[i]; continue
        try:
            kb.data[i].co = acc.inverted() @ target
        except Exception:
            kb.data[i].co = rest[i]
    kb.value = 0.0
    return {'verts_movidos': n_moved, 'disp_max_mm': round(maxd*1000,1),
            'iteracoes': it+1}

# base v72 candidata: taubin cava + pesos W2 + stack reordenado
def make_base(src, kind):
    o = src.copy(); o.data = src.data.copy(); o.name = 'CAND5_' + src.name
    sc.collection.objects.link(o); o.hide_render = True
    if kind == 'sueter':
        taubin_root(o)
    weights_w2(o, kind); set_stack(o)
    return o
sw = make_base(sweater, 'sueter'); pa = make_base(pants, 'calca')
POSES = {
 'neutra': ({}, (0,0,0)),
 'braco_elevado_real': ({'upperarm_L':(0,0,68),'upperarm_R':(0,0,-68),
                         'lowerarm_L':(10,0,0),'lowerarm_R':(10,0,0)}, (0,0,0)),
 'braco_abaixado_v71': ({'upperarm_L':(0,0,-68),'upperarm_R':(0,0,68),
                         'lowerarm_L':(10,0,0),'lowerarm_R':(10,0,0)}, (0,0,0)),
 'cotovelo': ({'lowerarm_L':(75,0,0),'lowerarm_R':(75,0,0)}, (0,0,0)),
 'joelho': ({'thigh_L':(40,0,0),'calf_L':(-75,0,0),'thigh_R':(15,0,0),
             'calf_R':(-30,0,0)}, (0,0,0)),
 'agachamento': ({'thigh_L':(48,0,0),'thigh_R':(48,0,0),'calf_L':(-72,0,0),
                  'calf_R':(-72,0,0),'spine03':(22,0,0),'spine02':(12,0,0),
                  'upperarm_L':(-30,0,-22),'upperarm_R':(-30,0,22)}, (0,-0.23,0)),
}
# sem corretivos (antes, mesma base)
for label, (pose, loc) in POSES.items():
    set_pose(pose, loc)
    print('CAND5_SEM', label, 'sueter', json.dumps(measure(sw)),
          'calca', json.dumps(measure(pa)), flush=True)
# gera corretivo por pose e mede com valor 1 na propria pose
for label, (pose, loc) in POSES.items():
    set_pose(pose, loc)
    for o, kind in ((sw,'sueter'), (pa,'calca')):
        info = corrective_key(o, 'corr_' + label)
        kb = o.data.shape_keys.key_blocks['corr_' + label]
        kb.value = 1.0
        bpy.context.view_layer.update()
        print('CAND5_CORR', label, kind, info, json.dumps(measure(o)), flush=True)
        kb.value = 0.0
# todos corretivos ligados (simula drivers somando) em cada pose
for label, (pose, loc) in POSES.items():
    set_pose(pose, loc)
    for o in (sw, pa):
        for kb in o.data.shape_keys.key_blocks[1:]:
            kb.value = 1.0
    bpy.context.view_layer.update()
    print('CAND5_TODOS1', label, 'sueter', json.dumps(measure(sw)),
          'calca', json.dumps(measure(pa)), flush=True)
    for o in (sw, pa):
        for kb in o.data.shape_keys.key_blocks[1:]:
            kb.value = 0.0
if arm.animation_data: arm.animation_data.action = _saved_action
for frame, label in ((30,'marcha_f30'), (60,'corrida_f60')):
    sc.frame_set(frame); bpy.context.view_layer.update()
    print('CAND5_SEM', label, 'sueter', json.dumps(measure(sw)),
          'calca', json.dumps(measure(pa)), flush=True)
    for o in (sw, pa):
        for kb in o.data.shape_keys.key_blocks[1:]:
            kb.value = 1.0
    bpy.context.view_layer.update()
    print('CAND5_TODOS1', label, 'sueter', json.dumps(measure(sw)),
          'calca', json.dumps(measure(pa)), flush=True)
    for o in (sw, pa):
        for kb in o.data.shape_keys.key_blocks[1:]:
            kb.value = 0.0
print('PROBE_OK')
