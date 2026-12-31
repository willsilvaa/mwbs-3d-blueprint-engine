# Probe v72 (descartavel, nao salva): aba, sinal pose, zonas penetracao,
# ferramentas reais (shrinkwrap/cloth) e candidatos de colisao medidos.
import bpy, math, json, os, statistics
PC = '<PC_HOME>/MWBS-VIDEO-STUDIO/01_PROJETOS/TREINAMENTO_3D_RODADA_01'
exec(open(PC + '/fit_v72_common.py').read())
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=PC + '/homem-human-v71-blueprint-fit.blend')
sc = bpy.context.scene
body = bpy.data.objects['m_la01']; arm = bpy.data.objects['m_la01_skeleton']
sweater = bpy.data.objects['GF_homem_roupa_sueter']
pants = bpy.data.objects['GF_homem_roupa_calca']
clothes = [(sweater, 'sueter'), (pants, 'calca')]
for o in sc.objects:
    for ps in getattr(o, 'particle_systems', []):
        try: ps.use_hair_dynamics = False
        except Exception: pass
print('OBJETOS', [(o.name, o.type, o.hide_render) for o in sc.objects])
for o in [body, sweater, pants]:
    print('MODS', o.name, 'verts', len(o.data.vertices), 'faces', len(o.data.polygons),
          [(m.name, m.type) for m in o.modifiers])
    for m in o.modifiers:
        if m.type == 'SOLIDIFY':
            print(' SOLIDIFY', m.thickness, m.offset, m.use_even_offset)
        if m.type == 'ARMATURE':
            print(' ARMATURE obj', m.object.name if m.object else None)
print('ACTION', arm.animation_data.action.name if arm.animation_data and arm.animation_data.action else None,
      'frame', sc.frame_current, 'range', sc.frame_start, sc.frame_end)
for bn in ('pelvis','spine03','clavicle_L','clavicle_R','upperarm_L','upperarm_R',
           'lowerarm_L','lowerarm_R','hand_L','hand_R','thigh_L','calf_L'):
    b = arm.data.bones.get(bn)
    if b:
        print('BONE_REST', bn, tuple(round(v,3) for v in b.head_local),
              tuple(round(v,3) for v in b.tail_local), 'parent', b.parent.name if b.parent else None)

# sinal real de elevacao: posicao do punho por rotacao Z do upperarm
_saved = arm.animation_data.action if arm.animation_data else None
if arm.animation_data: arm.animation_data.action = None
for label, eL, eR in [('repouso_sem_pose', None, None), ('neutra_v71', -22, 22),
                      ('v71_braco_elevado', -68, 68), ('inverso_68', 68, -68),
                      ('inverso_110', 110, -110)]:
    for pb in arm.pose.bones:
        pb.rotation_mode = 'XYZ'; pb.rotation_euler = (0,0,0); pb.location = (0,0,0)
    if eL is not None:
        arm.pose.bones['upperarm_L'].rotation_euler = (0,0,math.radians(eL))
        arm.pose.bones['upperarm_R'].rotation_euler = (0,0,math.radians(eR))
    bpy.context.view_layer.update()
    wl = arm.matrix_world @ arm.pose.bones['hand_L'].head
    wr = arm.matrix_world @ arm.pose.bones['hand_R'].head
    el = arm.matrix_world @ arm.pose.bones['lowerarm_L'].head
    print('PUNHO', label, 'L', tuple(round(v,3) for v in wl),
          'R', tuple(round(v,3) for v in wr), 'cotoveloL', tuple(round(v,3) for v in el))

# ---- aba: normais opostas, assimetria espelho, spikes na raiz das mangas
def opposed_faces(o):
    me = o.data; ef = {}
    for poly in me.polygons:
        vs = list(poly.vertices)
        for a, b in zip(vs, vs[1:] + vs[:1]):
            ef.setdefault(tuple(sorted((a,b))), []).append(poly.index)
    out = []
    for e, fs in ef.items():
        if len(fs) == 2 and me.polygons[fs[0]].normal.dot(me.polygons[fs[1]].normal) < -0.5:
            c = (me.polygons[fs[0]].center + me.polygons[fs[1]].center) / 2
            out.append({'aresta': e, 'faces': fs,
                        'centro': [round(v,3) for v in c],
                        'dot': round(me.polygons[fs[0]].normal.dot(me.polygons[fs[1]].normal),3)})
    return out
for o, kind in clothes:
    print('NORMAIS_OPOSTAS', o.name, json.dumps(opposed_faces(o)))
# assimetria: vertice direito (x<0) vs vertice esquerdo espelhado mais proximo
from mathutils import kdtree as _kd
left = [v for v in sweater.data.vertices if v.co.x > 0.02]
kd = _kd.KDTree(len(left))
for i, v in enumerate(left): kd.insert(v.co, i)
kd.balance()
asym = []
for v in sweater.data.vertices:
    if v.co.x < -0.02:
        co, idx, d = kd.find(Vector((-v.co.x, v.co.y, v.co.z)))
        asym.append((d, v.index, tuple(round(c,3) for c in v.co),
                     tuple(round(c,3) for c in left[idx].co)))
asym.sort(reverse=True)
print('ASSIMETRIA_SUETER top20 (dist_m, vert, co, espelho_esq)')
for a in asym[:20]: print(' ASYM', round(a[0]*1000,1), 'mm', a[1], a[2], a[3])
root_asym = [a for a in asym if 0.14 < abs(a[2][0]) < 0.42 and 1.28 < a[2][2] < 1.62]
print('ASSIMETRIA_RAIZ_MANGA_DIREITA n', len(root_asym),
      'mediana_mm', round(statistics.median([a[0] for a in root_asym])*1000,2) if root_asym else None,
      'max_mm', round(root_asym[0][0]*1000,1) if root_asym else None)
adj = adjacency(sweater.data)
spikes = []
for i, v in enumerate(sweater.data.vertices):
    if adj[i]:
        avg = sum((sweater.data.vertices[j].co for j in adj[i]), Vector()) / len(adj[i])
        spikes.append(((v.co-avg).length, i, tuple(round(c,3) for c in v.co)))
spikes.sort(reverse=True)
print('SPIKES_SUETER top15')
for s in spikes[:15]: print(' SPIKE', round(s[0]*1000,1), 'mm vert', s[1], s[2])

# ---- ferramentas reais do Mixar headless
tmp = sweater.copy(); tmp.data = sweater.data.copy(); tmp.name = 'PROBE_tmp'
sc.collection.objects.link(tmp)
sw = tmp.modifiers.new('probe_shrink', 'SHRINKWRAP')
print('SHRINKWRAP wrap_method', [i.identifier for i in sw.bl_rna.properties['wrap_method'].enum_items])
try:
    print('SHRINKWRAP wrap_mode', [i.identifier for i in sw.bl_rna.properties['wrap_mode'].enum_items])
except Exception as e: print('SHRINKWRAP sem wrap_mode', e)
print('SHRINKWRAP props', [p.identifier for p in sw.bl_rna.properties if not p.is_readonly])
cl = tmp.modifiers.new('probe_cloth', 'CLOTH')
print('CLOTH settings props', [p.identifier for p in cl.settings.bl_rna.properties if not p.is_readonly][:60])
print('CLOTH collision props', [p.identifier for p in cl.collision_settings.bl_rna.properties if not p.is_readonly])
col = tmp.modifiers.new('probe_collision', 'COLLISION')
print('COLLISION props', [p.identifier for p in col.settings.bl_rna.properties if not p.is_readonly])
bpy.data.objects.remove(tmp, do_unlink=True)

# ---- candidatos de colisao medidos em copias (poses criticas)
def eval_mesh(o):
    dg = bpy.context.evaluated_depsgraph_get()
    eo = o.evaluated_get(dg); me = eo.to_mesh(); me.calc_loop_triangles()
    vs = [eo.matrix_world @ v.co for v in me.vertices]
    tris = [tuple(t.vertices) for t in me.loop_triangles]
    eo.to_mesh_clear(); return vs, tris
def measure(o):
    bvs, btris = eval_mesh(body)
    bbvh = BVHTree.FromPolygons([tuple(v) for v in bvs], btris)
    vs, tris = eval_mesh(o)
    ds = [signed_dist(bbvh, p)[0] for p in vs]
    gbvh = BVHTree.FromPolygons([tuple(v) for v in vs], tris)
    return {'verts': len(vs), 'min_mm': round(min(ds)*1000,2),
            'mediana_mm': round(statistics.median(ds)*1000,2),
            'dentro': sum(1 for d in ds if d < 0),
            'overlaps': len(gbvh.overlap(bbvh))}
def set_pose(pose, loc=(0,0,0)):
    neutral_pose(arm)
    for name, e in pose.items():
        if name in arm.pose.bones:
            arm.pose.bones[name].rotation_euler = tuple(math.radians(v) for v in e)
    if 'pelvis' in arm.pose.bones: arm.pose.bones['pelvis'].location = loc
    bpy.context.view_layer.update()
POSES = {
 'neutra': ({}, (0,0,0)),
 'braco_elevado_v71': ({'upperarm_L':(0,0,-68),'upperarm_R':(0,0,68),
                        'lowerarm_L':(10,0,0),'lowerarm_R':(10,0,0)}, (0,0,0)),
 'braco_elevado_real': ({'upperarm_L':(0,0,68),'upperarm_R':(0,0,-68),
                         'lowerarm_L':(10,0,0),'lowerarm_R':(10,0,0)}, (0,0,0)),
 'cotovelo': ({'lowerarm_L':(75,0,0),'lowerarm_R':(75,0,0)}, (0,0,0)),
 'agachamento': ({'thigh_L':(48,0,0),'thigh_R':(48,0,0),'calf_L':(-72,0,0),
                  'calf_R':(-72,0,0),'spine03':(22,0,0),'spine02':(12,0,0),
                  'upperarm_L':(-30,0,-22),'upperarm_R':(-30,0,22)}, (0,-0.23,0)),
}
def make_candidate(src, variant):
    o = src.copy(); o.data = src.data.copy(); o.name = 'CAND_' + variant + '_' + src.name
    sc.collection.objects.link(o)
    while o.modifiers: o.modifiers.remove(o.modifiers[0])
    am = o.modifiers.new('armature_roupa', 'ARMATURE'); am.object = arm
    if 'subdiv' in variant:
        ss = o.modifiers.new('densidade_simples', 'SUBSURF')
        ss.subdivision_type = 'SIMPLE'; ss.levels = 1; ss.render_levels = 1
    if 'shrink' in variant:
        off = 0.006 if 'shrink6' in variant else 0.004
        m = o.modifiers.new('colisao_pose_shrinkwrap', 'SHRINKWRAP')
        m.target = body; m.wrap_method = 'NEAREST_SURFACEPOINT'
        try: m.wrap_mode = 'OUTSIDE_SURFACE'
        except Exception as e: print('wrap_mode falhou', e)
        m.offset = off
    so = o.modifiers.new('espessura_tecido', 'SOLIDIFY')
    so.thickness = THICKNESS; so.offset = 0.0
    so.use_even_offset = True; so.use_quality_normals = True
    wn = o.modifiers.new('normais_ponderadas', 'WEIGHTED_NORMAL')
    o.hide_render = True
    return o
for variant in ('base_reordenado', 'shrink4', 'subdiv_shrink4', 'subdiv_shrink6'):
    cands = [(make_candidate(o, variant), kind) for o, kind in clothes]
    for label, (pose, loc) in POSES.items():
        set_pose(pose, loc)
        for o, kind in cands:
            print('CANDIDATO', variant, label, kind, json.dumps(measure(o)), flush=True)
    for o, kind in cands: bpy.data.objects.remove(o, do_unlink=True)
# baseline stack original v71 nas mesmas poses (antes)
for label, (pose, loc) in POSES.items():
    set_pose(pose, loc)
    for o, kind in clothes:
        print('BASELINE_V71', label, kind, json.dumps(measure(o)), flush=True)
# zonas anatomicas dos vertices dentro (baseline, repouso->regiao)
bvhs, full_bvh = body_region_bvhs(body)
for label, (pose, loc) in POSES.items():
    set_pose(pose, loc)
    bvs, btris = eval_mesh(body)
    bbvh = BVHTree.FromPolygons([tuple(v) for v in bvs], btris)
    for o, kind in clothes:
        # posicao avaliada sem solidify: usa copia so armature p/ mapear indice->regiao rest
        vs, tris = eval_mesh(o)
        inside = [p for p in vs if signed_dist(bbvh, p)[0] < 0]
        if inside:
            c = sum(inside, Vector()) / len(inside)
            print('ZONA_DENTRO', label, kind, 'n', len(inside),
                  'centroide', tuple(round(v,3) for v in c),
                  'bbox_x', round(min(p.x for p in inside),3), round(max(p.x for p in inside),3),
                  'bbox_z', round(min(p.z for p in inside),3), round(max(p.z for p in inside),3))
if arm.animation_data: arm.animation_data.action = _saved
print('PROBE_OK')
