# Probe8: cloth V298 (Armature->Cloth->Solidify, colisor corpo, pin
# suporte) bake de sequencia de poses G, medido nos frames de hold.
import bpy, math, json, os, statistics
PC = '<PC_HOME>/MWBS-VIDEO-STUDIO/01_PROJETOS/TREINAMENTO_3D_RODADA_01'
exec(open(PC + '/fit_v72_common.py').read())
src7 = open(PC + '/fit_v72_probe4.py').read() + open(PC + '/fit_v72_probe7.py').read()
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
import re as _re
for _m in _re.finditer(r"\ndef (opposed_count|eval_mesh|measure|set_stack|recalc|taubin_root|weights_w2|subdivide_transition|fair_project_cava)\b.*?(?=\ndef |\n# estrutura|\nPOSES =|\nVARIANTS)", src7, _re.S):
    exec(_m.group(0))

def pin_group(o, kind, base_weight):
    vg = o.vertex_groups.new(name='cloth_pin')
    for v in o.data.vertices:
        p = v.co; w = base_weight
        if kind == 'sueter':
            if p.z > 1.50 or p.z < 1.03 or abs(p.x) > 0.58:
                w = 1.0
        else:
            if p.z > 0.97 or p.z < 0.16:
                w = 1.0
        vg.add([v.index], w, 'REPLACE')
    return vg

def make_cloth(src, kind, base_weight):
    o = src.copy(); o.data = src.data.copy(); o.name = 'CLOTH_' + src.name
    sc.collection.objects.link(o); o.hide_render = True
    if kind == 'sueter':
        subdivide_transition(o, 1); fair_project_cava(o)
    weights_w2(o, kind, map_twist=(kind == 'sueter'))
    pin_group(o, kind, base_weight)
    while o.modifiers: o.modifiers.remove(o.modifiers[0])
    am = o.modifiers.new('armature_roupa', 'ARMATURE'); am.object = arm
    cl = o.modifiers.new('colisao_pose_cloth', 'CLOTH')
    st = cl.settings
    print('CLOTH pin prop', st.bl_rna.properties['vertex_group_mass'].description)
    st.quality = 7; st.mass = 0.18
    st.tension_stiffness = 12; st.compression_stiffness = 12
    st.shear_stiffness = 5; st.bending_stiffness = 0.45
    st.air_damping = 1.2; st.vertex_group_mass = 'cloth_pin'
    st.pin_stiffness = 1.0
    cs = cl.collision_settings
    cs.use_collision = True; cs.distance_min = 0.004
    cs.collision_quality = 5; cs.use_self_collision = False
    cs.collection = coll_coll
    cl.point_cache.frame_start = 1; cl.point_cache.frame_end = 157
    so = o.modifiers.new('espessura_tecido', 'SOLIDIFY')
    so.thickness = THICKNESS; so.offset = 0.0
    so.use_even_offset = True; so.use_quality_normals = True
    o.modifiers.new('normais_ponderadas', 'WEIGHTED_NORMAL')
    return o, cl

# colisor: copia do corpo so armature + collision (V298)
coll_coll = bpy.data.collections.new('FIT72_COLLISION')
sc.collection.children.link(coll_coll)
collider = body.copy(); collider.data = body.data.copy()
collider.name = 'FIT72_body_collider'
coll_coll.objects.link(collider); collider.hide_render = True
while collider.modifiers: collider.modifiers.remove(collider.modifiers[0])
am = collider.modifiers.new('armature_colisor', 'ARMATURE'); am.object = arm
col = collider.modifiers.new('collision', 'COLLISION')
col.settings.thickness_outer = 0.003; col.settings.thickness_inner = 0.001
col.settings.cloth_friction = 5; col.settings.damping = 0.3

POSES = {
 'neutra': ({}, (0,0,0)),
 'braco_elevado_real': ({'upperarm_L':(0,0,68),'upperarm_R':(0,0,-68),
                         'lowerarm_L':(10,0,0),'lowerarm_R':(10,0,0)}, (0,0,0)),
 'cotovelo': ({'lowerarm_L':(75,0,0),'lowerarm_R':(75,0,0)}, (0,0,0)),
 'joelho': ({'thigh_L':(40,0,0),'calf_L':(-75,0,0),'thigh_R':(15,0,0),
             'calf_R':(-30,0,0)}, (0,0,0)),
 'agachamento': ({'thigh_L':(48,0,0),'thigh_R':(48,0,0),'calf_L':(-72,0,0),
                  'calf_R':(-72,0,0),'spine03':(22,0,0),'spine02':(12,0,0),
                  'upperarm_L':(-30,0,-22),'upperarm_R':(-30,0,22)}, (0,-0.23,0)),
}
SEQ = [(1,'neutra'),(12,'neutra'),(27,'braco_elevado_real'),(37,'braco_elevado_real'),
       (52,'neutra'),(67,'cotovelo'),(77,'cotovelo'),(92,'neutra'),
       (107,'joelho'),(117,'joelho'),(132,'agachamento'),(142,'agachamento'),
       (157,'neutra')]
def set_pose(pose, loc=(0,0,0)):
    neutral_pose(arm)
    for name, e in pose.items():
        if name in arm.pose.bones:
            arm.pose.bones[name].rotation_euler = tuple(math.radians(v) for v in e)
    if 'pelvis' in arm.pose.bones: arm.pose.bones['pelvis'].location = loc
    bpy.context.view_layer.update()

for base_w in (0.25, 0.85):
    sw, cl_sw = make_cloth(sweater, 'sueter', base_w)
    pa, cl_pa = make_cloth(pants, 'calca', base_w)
    act = bpy.data.actions.new('FIT72_G_SEQ_' + str(base_w))
    if not arm.animation_data: arm.animation_data_create()
    arm.animation_data.action = act
    for frame, label in SEQ:
        pose, loc = POSES[label]
        set_pose(pose, loc)
        for pb in arm.pose.bones:
            pb.keyframe_insert('rotation_euler', frame=frame)
            pb.keyframe_insert('location', frame=frame)
    sc.frame_start = 1; sc.frame_end = 157
    print('CLOTH bake start pin_base', base_w, flush=True)
    try:
        with bpy.context.temp_override(scene=sc):
            bpy.ops.ptcache.bake_all(bake=True)
        print('CLOTH bake done', cl_sw.point_cache.is_baked, cl_pa.point_cache.is_baked)
    except Exception as e:
        print('CLOTH bake ERRO', repr(e))
    for frame, label in ((12,'neutra'),(37,'braco_elevado_real'),(77,'cotovelo'),
                         (117,'joelho'),(142,'agachamento'),(157,'neutra_final')):
        sc.frame_set(frame); bpy.context.view_layer.update()
        print('CLOTH', base_w, label, 'f'+str(frame), 'sueter', json.dumps(measure(sw)),
              'calca', json.dumps(measure(pa)), flush=True)
    for o in (sw, pa): bpy.data.objects.remove(o, do_unlink=True)
    bpy.data.actions.remove(act)
if arm.animation_data: arm.animation_data.action = _saved_action
print('PROBE_OK')
