# Probe12: cava = anel manga longe do furo + pesos upperarm na raiz.
import bpy, math, json, os, statistics
PC = '<PC_HOME>/MWBS-VIDEO-STUDIO/01_PROJETOS/TREINAMENTO_3D_RODADA_01'
exec(open(PC + '/fit_v72_common.py').read())
src_all = (open(PC + '/fit_v72_probe4.py').read() +
           open(PC + '/fit_v72_probe7.py').read())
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
for _m in _re.finditer(r"\ndef (opposed_count|eval_mesh|measure|set_stack|recalc|taubin_root|weights_w2|subdivide_transition|fair_project_cava)\b.*?(?=\ndef |\n# estrutura|\nPOSES =|\nVARIANTS)", src_all, _re.S):
    exec(_m.group(0))
for pb in arm.pose.bones:
    pb.rotation_mode = 'XYZ'; pb.rotation_euler = (0,0,0); pb.location = (0,0,0)
bpy.context.view_layer.update()
_bvs, _btris = eval_mesh(body)
EVAL_BVH = BVHTree.FromPolygons([tuple(v) for v in _bvs], _btris)

TORSO_LOOP = [369,370,371,372,373,374,375,376,412,448,496,495,494,493,492,491,490,489,447,411]
me = sweater.data
for label, idxs in [('furo_torso_R', TORSO_LOOP)] + \
        [(f'anel{r}_R', list(range(896+r*20, 896+(r+1)*20))) for r in range(6)]:
    pts = [me.vertices[i].co for i in idxs]
    c = sum(pts, Vector())/len(pts)
    print('LOOP', label, 'centro', tuple(round(v,3) for v in c),
          'raio_med_mm', round(statistics.median([(p-c).length for p in pts])*1000,1))
# pesos medios por anel (v71)
for r in range(6):
    acc = {}
    for i in range(896+r*20, 896+(r+1)*20):
        for g in me.vertices[i].groups:
            n = sweater.vertex_groups[g.group].name
            acc[n] = acc.get(n, 0) + g.weight/20
    print('PESOS_ANEL', r, {k: round(v,2) for k, v in sorted(acc.items(), key=lambda x:-x[1])[:4]})

def rebuild_rings_to_hole(o):
    """Aneis 0-3 da manga direita: centro/raio interpolados do furo do
    torso ao anel 4, angulos do anel 4, projecao folga 14mm."""
    me = o.data; pos = [v.co.copy() for v in me.vertices]
    hole = [pos[i] for i in TORSO_LOOP]
    hole_c = sum(hole, Vector())/len(hole)
    hole_r = statistics.median([(p-hole_c).length for p in hole])
    S = arm.data.bones['upperarm_R'].head_local.copy()
    E = arm.data.bones['lowerarm_R'].head_local.copy()
    A = (E-S).normalized()
    U = Vector((0,1,0)).cross(A).normalized(); V = A.cross(U).normalized()
    ring4 = list(range(896+4*20, 896+5*20))
    c4 = sum((pos[i] for i in ring4), Vector())/20
    r4 = statistics.median([(pos[i]-c4).length for i in ring4])
    angles = []
    for i in ring4:
        d = pos[i]-c4
        angles.append(math.atan2(d.dot(V), d.dot(U)))
    # ordem angular do furo deve casar com anel: reordenar correspondencia
    # pelo angulo mais proximo (anel k -> ponto do furo de angulo similar)
    hole_angles = []
    for p in hole:
        d = p-hole_c
        hole_angles.append(math.atan2(d.dot(V), d.dot(U)))
    for r in range(4):
        t = (r+1)/5.0
        c = hole_c.lerp(c4, t)
        rad = hole_r*(1-t) + r4*t
        for k in range(20):
            i = 896 + r*20 + k
            target = c + (U*math.cos(angles[k]) + V*math.sin(angles[k]))*rad
            p = target
            d, loc, nrm = signed_dist(EVAL_BVH, p)
            if d is not None and d < 0.014:
                p = loc + nrm*0.014
            pos[i] = p
    for v, p in zip(me.vertices, pos): v.co = p
    me.update(); recalc(o)
    return {'furo_centro': [round(v,3) for v in hole_c], 'furo_raio_mm': round(hole_r*1000,1),
            'anel4_centro': [round(v,3) for v in c4], 'anel4_raio_mm': round(r4*1000,1)}


def rebuild_shoulder_cap(o, radius0=0.088, t0=0.01):
    me = o.data; pos = [v.co.copy() for v in me.vertices]
    S = arm.data.bones['upperarm_R'].head_local.copy()
    E = arm.data.bones['lowerarm_R'].head_local.copy()
    A = (E-S).normalized()
    U = Vector((0,1,0)).cross(A).normalized(); V = A.cross(U).normalized()
    ring5 = list(range(896+5*20, 896+6*20))
    c5 = sum((pos[i] for i in ring5), Vector())/20
    r5 = statistics.median([(pos[i]-c5).length for i in ring5])
    angles = []
    for i in ring5:
        d = pos[i]-c5
        angles.append(math.atan2(d.dot(V), d.dot(U)))
    t5 = (c5-S).dot(A)
    for r in range(5):
        t = t0 + (t5-t0)*(r/5.0)
        # centro: eixo do braco, com leve queda lateral do anel5
        lat5 = c5 - (S + A*t5)
        c = S + A*t + lat5*(r/5.0)
        rad = radius0*(1-r/5.0) + r5*(r/5.0)
        for k in range(20):
            i = 896 + r*20 + k
            p = c + (U*math.cos(angles[k]) + V*math.sin(angles[k]))*rad
            d, loc, nrm = signed_dist(EVAL_BVH, p)
            if d is not None and d < 0.014:
                p = loc + nrm*0.014
            pos[i] = p
    for v, p in zip(me.vertices, pos): v.co = p
    me.update(); recalc(o)
    return {'t5': round(t5,3), 'r5_mm': round(r5*1000,1)}

def cava_weights_torso(o):
    """Raiz da manga direita segue clavicula/spine (como o furo), com
    transicao p/ upperarm nos aneis 2-5. Apos weights_w2."""
    blends = {0:0.85, 1:0.75, 2:0.55, 3:0.35, 4:0.18, 5:0.08}
    def vg(name):
        return o.vertex_groups.get(name) or o.vertex_groups.new(name=name)
    for r, f in blends.items():
        for i in range(896+r*20, 896+(r+1)*20):
            v = o.data.vertices[i]
            cur = {o.vertex_groups[g.group].name: g.weight for g in v.groups}
            new = {k: w*(1-f) for k, w in cur.items()}
            new['clavicle_R'] = new.get('clavicle_R',0) + f*0.65
            new['spine03'] = new.get('spine03',0) + f*0.35
            for name in list(cur) + ['clavicle_R','spine03']:
                vg(name).add([i], new.get(name,0.0), 'REPLACE')
    # furo do torso ganha um pouco de upperarm p/ acompanhar
    for i in TORSO_LOOP:
        v = o.data.vertices[i]
        cur = {o.vertex_groups[g.group].name: g.weight for g in v.groups}
        new = {k: w*0.8 for k, w in cur.items()}
        new['upperarm_R'] = new.get('upperarm_R',0) + 0.2
        for name in list(cur) + ['upperarm_R']:
            vg(name).add([i], new.get(name,0.0), 'REPLACE')

def set_pose(pose, loc=(0,0,0)):
    if arm.animation_data: arm.animation_data.action = None
    neutral_pose(arm)
    for name, e in pose.items():
        if name in arm.pose.bones:
            arm.pose.bones[name].rotation_euler = tuple(math.radians(v) for v in e)
    if 'pelvis' in arm.pose.bones: arm.pose.bones['pelvis'].location = loc
    bpy.context.view_layer.update()
POSES = {
 'neutra': ({}, (0,0,0)),
 'braco_elevado_real': ({'upperarm_L':(0,0,68),'upperarm_R':(0,0,-68),
                         'lowerarm_L':(10,0,0),'lowerarm_R':(10,0,0)}, (0,0,0)),
 'cotovelo': ({'lowerarm_L':(75,0,0),'lowerarm_R':(75,0,0)}, (0,0,0)),
}
sc.render.engine = 'CYCLES'; sc.cycles.samples = 12; sc.cycles.device = 'CPU'
sc.render.resolution_x = 560; sc.render.resolution_y = 560
sc.render.resolution_percentage = 100
sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 88
cam_data = bpy.data.cameras.get('CamBlueprint'); cam = bpy.data.objects.get('CamBlueprint')
sc.camera = cam; cam_data.type = 'ORTHO'; cam_data.ortho_scale = 0.62
def render_close(name, obj):
    for o in sc.objects:
        o.hide_render = o.name not in ('m_la01', obj.name, 'FIT_sun')
    CENTER = Vector((-0.20, 0, 1.40))
    for view, loc in [('frente', Vector((-0.20,-3,1.40))),
                      ('3d', Vector((-0.44,-1.7,2.1)))]:
        cam.location = loc
        cam.rotation_euler = (CENTER-loc).to_track_quat('-Z','Y').to_euler()
        bpy.context.view_layer.update()
        sc.render.filepath = f'{OUT}/{name}-{view}.jpg'
        bpy.ops.render.render(write_still=True)
        print('RENDER', name, view, flush=True)
# repouso v71
for pb in arm.pose.bones:
    pb.rotation_euler = (0,0,0); pb.location = (0,0,0)
bpy.context.view_layer.update()
render_close('probe13-v71-repouso', sweater)
VARIANTS = [
    ('cap84', lambda o: print('CAP', rebuild_shoulder_cap(o,0.084,0.01)), False),
    ('cap92', lambda o: print('CAP', rebuild_shoulder_cap(o,0.092,0.01)), False),
    ('cap92t03', lambda o: print('CAP', rebuild_shoulder_cap(o,0.092,0.03)), False),
]
for name, fn, cw in VARIANTS:
    o = sweater.copy(); o.data = sweater.data.copy(); o.name = 'CAND12_' + name
    sc.collection.objects.link(o)
    fn(o); weights_w2(o, 'sueter', map_twist=True)
    if cw: cava_weights_torso(o)
    set_stack(o)
    print('CAND12', name, 'opostas', opposed_count(o), flush=True)
    set_pose(*POSES['neutra']); render_close('probe13-' + name, o)
    for label, (pose, loc) in POSES.items():
        set_pose(pose, loc)
        print('CAND12', name, label, json.dumps(measure(o)), flush=True)
    bpy.data.objects.remove(o, do_unlink=True)
print('PROBE_OK')
