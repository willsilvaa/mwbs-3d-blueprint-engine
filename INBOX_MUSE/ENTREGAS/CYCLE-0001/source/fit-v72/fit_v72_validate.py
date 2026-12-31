# Validacao v71: paineis B-L mesma geometria, testes A-H, export/leitura.
import bpy, math, json, os, statistics
PC = '<PC_HOME>/MWBS-VIDEO-STUDIO/01_PROJETOS/TREINAMENTO_3D_RODADA_01'
exec(open(PC + '/fit_v72_common.py').read())
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=PC + '/homem-human-v72-blueprint-fit.blend')
sc = bpy.context.scene
body = bpy.data.objects['m_la01']; arm = bpy.data.objects['m_la01_skeleton']
sweater = bpy.data.objects['GF_homem_roupa_sueter']
pants = bpy.data.objects['GF_homem_roupa_calca']
clothes = [(sweater, 'sueter'), (pants, 'calca')]
scalp = bpy.data.objects.get('Scalp'); hair = bpy.data.objects.get('Head_Hair')
for o in sc.objects:
    for ps in getattr(o, 'particle_systems', []):
        try: ps.use_hair_dynamics = False
        except Exception: pass
bvhs, full_bvh = body_region_bvhs(body)
rest_regions = {kind: [region_of(kind, v.co, arm.data.bones) for v in o.data.vertices]
                for o, kind in clothes}

sc.render.engine = 'CYCLES'; sc.cycles.samples = 8; sc.cycles.device = 'CPU'
sc.cycles.use_denoising = True
sc.render.resolution_x = 480; sc.render.resolution_y = 640
sc.render.resolution_percentage = 100
sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 90
sc.view_settings.view_transform = 'AgX'
w = sc.world or bpy.data.worlds.new('World'); sc.world = w; w.use_nodes = True
bg = w.node_tree.nodes.get('Background')
if bg:
    bg.inputs[0].default_value = (0.60, 0.62, 0.65, 1); bg.inputs[1].default_value = 0.5
cam_data = bpy.data.cameras.get('CamBlueprint') or bpy.data.cameras.new('CamBlueprint')
cam = bpy.data.objects.get('CamBlueprint') or bpy.data.objects.new('CamBlueprint', cam_data)
if cam.name not in sc.collection.objects:
    sc.collection.objects.link(cam)
sc.camera = cam; cam_data.type = 'ORTHO'; cam_data.ortho_scale = 2.05
CENTER = Vector((0, 0, 0.92))
VIEWS = {'frente': Vector((0, -4, 0.92)), 'lateral': Vector((4, 0, 0.92)),
         'traseira': Vector((0, 4, 0.92)), '3d': Vector((2.6, -2.6, 1.3))}
def render(name, view='frente', persp=False):
    cam_data.type = 'PERSP' if persp else 'ORTHO'
    if persp: cam_data.lens = 50
    loc = VIEWS[view]; cam.location = loc
    cam.rotation_euler = (CENTER - loc).to_track_quat('-Z', 'Y').to_euler()
    bpy.context.view_layer.update()
    sc.render.filepath = f'{OUT}/{name}.jpg'
    bpy.ops.render.render(write_still=True)
    print('PAINEL', name, view, flush=True)
def show(objs, v):
    for o in objs:
        if o: o.hide_render = not v
guides = [o for o in sc.objects if o.name.startswith(
    ('GF_homem_airframe', 'KIT_', 'ZONE_', 'BODY_WIREFRAME', 'BP_v70_',
     'FIT_diag_', 'GF_homem_roupa_sueter_v70', 'GF_homem_roupa_calca_v70',
     'GF_homem_roupa_sueter_v71', 'GF_homem_roupa_calca_v71', 'BP_v71_'))
    or o.name == 'livro_teal']
shoes = [o for o in sc.objects if o.name.startswith(('tenis_', 'sola_'))]
bp_objs = [o for o in sc.objects if o.name.startswith('BP_wire_') or o.name.startswith('BP_costura_')]
show(guides, False); show(bp_objs, False)
orig_body = [s.material for s in body.material_slots]
def set_mat(o, m):
    for s in o.material_slots: s.material = m
def restore(o, mats):
    for s, m in zip(o.material_slots, mats): s.material = m

# B rig real: todos os bones + juntas + ligacoes pai-filho
for o in list(sc.objects):
    if o.name.startswith('FIT_rig_'):
        bpy.data.objects.remove(o, do_unlink=True)
neutral_pose(arm)
rig_objs = []
rm = mat('FIT_rig_bone', (0.0, 0.35, 0.60), emit=0.35)
jm = mat('FIT_rig_joint', (0.95, 0.55, 0.05), emit=0.3)
for pb in arm.pose.bones:
    a = arm.matrix_world @ pb.head; b = arm.matrix_world @ pb.tail
    d = b - a
    if d.length >= 0.008:
        bpy.ops.mesh.primitive_cylinder_add(radius=0.011, depth=d.length, location=(a + b) / 2)
        o = bpy.context.active_object; o.name = 'FIT_rig_bone_' + pb.name
        o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = d.to_track_quat('Z', 'Y')
        o.data.materials.append(rm); rig_objs.append(o)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.016, location=a)
    o = bpy.context.active_object; o.name = 'FIT_rig_joint_' + pb.name
    o.data.materials.append(jm); rig_objs.append(o)
    if pb.parent:
        pa = arm.matrix_world @ pb.parent.tail
        d2 = a - pa
        if d2.length >= 0.008:
            bpy.ops.mesh.primitive_cylinder_add(radius=0.006, depth=d2.length, location=(a + pa) / 2)
            o = bpy.context.active_object; o.name = 'FIT_rig_link_' + pb.name
            o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = d2.to_track_quat('Z', 'Y')
            o.data.materials.append(jm); rig_objs.append(o)
set_mat(body, mat('FIT_corpo_translucido', (0.75, 0.76, 0.78), alpha=0.30))
show([sweater, pants, scalp, hair] + shoes, False); show(rig_objs, True); show([body], True)
render('painel-B-rig')
show(rig_objs, False); restore(body, orig_body)

# C animation frame 30 (marcha do kit, pose documentada)
sc.frame_set(30); bpy.context.view_layer.update()
show([body, sweater, pants, scalp, hair] + shoes, True)
render('painel-C-animation-f30')
# D/E/F wireframe neutro (action desligada p/ pose neutra real)
_saved_action = arm.animation_data.action if arm.animation_data else None
if arm.animation_data: arm.animation_data.action = None
neutral_pose(arm)
set_mat(body, mat('BP_corpo_claro', (0.66, 0.68, 0.72)))
show([sweater, pants, scalp, hair], False); show(bp_objs, True); show(shoes, True)
render('painel-D-wireframe-frontal', 'frente')
render('painel-E-wireframe-lateral', 'lateral')
render('painel-F-wireframe-traseiro', 'traseira')
show(bp_objs, False); restore(body, orig_body)
# G/H/I/J/K/L neutro mesma geometria
show([body, sweater, pants, scalp, hair] + shoes, True)
render('painel-G-3d', '3d', persp=True)
sc.view_layers[0].material_override = mat('BP_clay', (0.45, 0.45, 0.45), 0.95)
render('painel-H-clay')
nm = bpy.data.materials.get('BP_normals') or bpy.data.materials.new('BP_normals')
nm.use_nodes = True; nt = nm.node_tree; nt.nodes.clear()
out = nt.nodes.new('ShaderNodeOutputMaterial'); em = nt.nodes.new('ShaderNodeEmission')
geo = nt.nodes.new('ShaderNodeNewGeometry')
s1 = nt.nodes.new('ShaderNodeVectorMath'); s1.operation = 'SCALE'; s1.inputs['Scale'].default_value = 0.5
ad = nt.nodes.new('ShaderNodeVectorMath'); ad.operation = 'ADD'; ad.inputs[1].default_value = (0.5, 0.5, 0.5)
nt.links.new(geo.outputs['Normal'], s1.inputs[0]); nt.links.new(s1.outputs[0], ad.inputs[0])
nt.links.new(ad.outputs[0], em.inputs['Color']); nt.links.new(em.outputs[0], out.inputs[0])
sc.view_layers[0].material_override = nm; render('painel-I-normals')
dm = bpy.data.materials.get('BP_depth') or bpy.data.materials.new('BP_depth')
dm.use_nodes = True; nt = dm.node_tree; nt.nodes.clear()
out = nt.nodes.new('ShaderNodeOutputMaterial'); em = nt.nodes.new('ShaderNodeEmission')
cd = nt.nodes.new('ShaderNodeCameraData'); mr = nt.nodes.new('ShaderNodeMapRange')
mr.inputs['From Min'].default_value = 3.6; mr.inputs['From Max'].default_value = 4.5
mr.inputs['To Min'].default_value = 1.0; mr.inputs['To Max'].default_value = 0.05
nt.links.new(cd.outputs['View Distance'], mr.inputs['Value'])
nt.links.new(mr.outputs['Result'], em.inputs['Color']); nt.links.new(em.outputs[0], out.inputs[0])
sc.view_layers[0].material_override = dm; render('painel-J-depth')
sc.view_layers[0].material_override = None
saved = {}
for o, m in [(body, mat('BP_diff_pele', (0.62, 0.42, 0.30))),
             (sweater, mat('BP_diff_sueter', (0.10, 0.32, 0.22))),
             (pants, mat('BP_diff_jeans', (0.08, 0.16, 0.32)))]:
    saved[o.name] = [s.material for s in o.material_slots]; set_mat(o, m)
render('painel-K-diffuse')
for o in (body, sweater, pants):
    restore(o, saved[o.name])
render('painel-L-final')

# ---------- validacao medida ----------
def eval_mesh(o):
    dg = bpy.context.evaluated_depsgraph_get()
    eo = o.evaluated_get(dg); me = eo.to_mesh(); me.calc_loop_triangles()
    vs = [eo.matrix_world @ v.co for v in me.vertices]
    tris = [tuple(t.vertices) for t in me.loop_triangles]
    eo.to_mesh_clear(); return vs, tris

def pose_measure(label):
    bpy.context.view_layer.update()
    bvs, btris = eval_mesh(body)
    bbvh = BVHTree.FromPolygons([tuple(v) for v in bvs], btris)
    res = {}
    for o, kind in clothes:
        vs, tris = eval_mesh(o)
        ds = [signed_dist(bbvh, p)[0] for p in vs]
        gbvh = BVHTree.FromPolygons([tuple(v) for v in vs], tris)
        overlaps = gbvh.overlap(bbvh)
        res[o.name] = {'verts_avaliados': len(vs),
                       'min_mm': round(min(ds) * 1000, 2),
                       'mediana_mm': round(statistics.median(ds) * 1000, 2),
                       'verts_dentro': sum(1 for d in ds if d < 0),
                       'pares_triangulos_overlap': len(overlaps)}
    print('POSE', label, json.dumps(res), flush=True)
    return res

def set_pose(pose, loc=(0, 0, 0)):
    neutral_pose(arm)
    for name, e in pose.items():
        if name in arm.pose.bones:
            arm.pose.bones[name].rotation_euler = tuple(math.radians(v) for v in e)
    if 'pelvis' in arm.pose.bones:
        arm.pose.bones['pelvis'].location = loc
    bpy.context.view_layer.update()

validation = {'arquivo': 'homem-human-v72-blueprint-fit.blend',
              'pose_paineis': 'neutra explicita sem action (BASE bracos -22/+22, cotovelos 8) exceto C frame30 marcha; mesma geometria v71',
              'pecas': {}, 'testes': {}}
for o, kind in clothes:
    validation['pecas'][o.name] = {'topologia': topology_stats(o),
                                   'distancia_rest': region_stats(o, kind, arm, full_bvh),
                                   'grupos_pesos': sorted(vg.name for vg in o.vertex_groups),
                                   'modifiers': [{'name': m.name, 'type': m.type} for m in o.modifiers]}
validation['rig'] = {'bones': len(arm.data.bones),
                     'hierarquia': {b.name: b.parent.name if b.parent else None for b in arm.data.bones},
                     'action': arm.animation_data.action.name if arm.animation_data and arm.animation_data.action else None}
# A/B/C/D/E/F: imagens + numeros rest; G deformacao; H export/leitura
validation['testes']['A_frontal'] = 'depois-final-frente.jpg + painel-D/L'
validation['testes']['B_lateral'] = 'depois-final-lateral.jpg + painel-E'
validation['testes']['C_traseiro'] = 'depois-final-traseira.jpg + painel-F'
validation['testes']['D_diagnostico_distancia'] = 'depois-diagnostico-*.jpg (verde/amarelo/vermelho/azul)'
validation['testes']['E_ombros_mangas'] = {k: v['distancia_rest'].get('ombro') for k, v in validation['pecas'].items()}
validation['testes']['F_joelhos_cotovelos'] = {
    'sueter_cotovelo': validation['pecas'][sweater.name]['distancia_rest'].get('cotovelo'),
    'calca_joelho': validation['pecas'][pants.name]['distancia_rest'].get('joelho')}
poses = {
    'neutra': ({}, (0, 0, 0)),
    'braco_elevado': ({'upperarm_L': (0, 0, 68), 'upperarm_R': (0, 0, -68),
                       'lowerarm_L': (10, 0, 0), 'lowerarm_R': (10, 0, 0)}, (0, 0, 0)),
    'braco_abaixado_v71': ({'upperarm_L': (0, 0, -68), 'upperarm_R': (0, 0, 68),
                       'lowerarm_L': (10, 0, 0), 'lowerarm_R': (10, 0, 0)}, (0, 0, 0)),
    'cotovelo_flexionado': ({'lowerarm_L': (75, 0, 0), 'lowerarm_R': (75, 0, 0)}, (0, 0, 0)),
    'joelho_flexionado': ({'thigh_L': (40, 0, 0), 'calf_L': (-75, 0, 0),
                           'thigh_R': (15, 0, 0), 'calf_R': (-30, 0, 0)}, (0, 0, 0)),
    'agachamento': ({'thigh_L': (48, 0, 0), 'thigh_R': (48, 0, 0),
                     'calf_L': (-72, 0, 0), 'calf_R': (-72, 0, 0),
                     'spine03': (22, 0, 0), 'spine02': (12, 0, 0),
                     'upperarm_L': (-30, 0, -22), 'upperarm_R': (-30, 0, 22)}, (0, -0.23, 0)),
}
validation['testes']['G_deformacao'] = {}
for label, (pose, loc) in poses.items():
    set_pose(pose, loc)
    validation['testes']['G_deformacao'][label] = pose_measure(label)
    validation['testes']['G_deformacao'][label]['corretivos'] = {
        o.name: {kb.name: round(kb.value,3) for kb in o.data.shape_keys.key_blocks[1:]}
        for o, kind in clothes if o.data.shape_keys}
    show([body, sweater, pants, scalp, hair] + shoes, True); show(rig_objs + bp_objs, False)
    render(f'teste-G-{label}', 'lateral')
if arm.animation_data: arm.animation_data.action = _saved_action
for frame, label in ((30, 'marcha_f30'), (60, 'corrida_f60')):
    sc.frame_set(frame); bpy.context.view_layer.update()
    validation['testes']['G_deformacao'][label] = pose_measure(label)
    validation['testes']['G_deformacao'][label]['corretivos'] = {
        o.name: {kb.name: round(kb.value,3) for kb in o.data.shape_keys.key_blocks[1:]}
        for o, kind in clothes if o.data.shape_keys}
neutral_pose(arm)

# H exportacao GLB + leitura em cena vazia + reabrir v72
export_info = {}
try:
    for o in sc.objects:
        o.select_set(o.name in (body.name, arm.name, sweater.name, pants.name))
    bpy.ops.export_scene.gltf(filepath=OUT + '/personagem-fit-v72.glb',
                              export_format='GLB', use_selection=True,
                              export_apply=False, export_skins=True)
    export_info['glb_bytes'] = os.path.getsize(OUT + '/personagem-fit-v72.glb')
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=OUT + '/personagem-fit-v72.glb')
    export_info['objetos_importados'] = [o.name for o in bpy.context.scene.objects]
    export_info['meshes_importadas'] = sum(1 for o in bpy.context.scene.objects if o.type == 'MESH')
    export_info['armatures_importadas'] = sum(1 for o in bpy.context.scene.objects if o.type == 'ARMATURE')
except Exception as e:
    export_info['erro'] = str(e)
bpy.ops.wm.open_mainfile(filepath=PC + '/homem-human-v72-blueprint-fit.blend')
export_info['reabriu_v72'] = all(n in bpy.data.objects for n in
                                 ('m_la01', 'm_la01_skeleton', 'GF_homem_roupa_sueter', 'GF_homem_roupa_calca'))
export_info['texto_fit_presente'] = 'BLUEPRINT_FIT_V72_JSON' in bpy.data.texts
validation['testes']['H_exportacao_leitura_mixar'] = export_info

# estado (script nao aprova visual: teto WARNING ate vistoria abrir imagens)
holds, warnings = [], []
for name, v in validation['pecas'].items():
    t = v['topologia']
    if t['componentes'] != 1 or t['verts_desconectados'] or t['faces_degeneradas'] or t['nao_manifold']:
        holds.append(name + ': topologia')
    if t['normais_opostas_vizinhos']:
        warnings.append(name + f": {t['normais_opostas_vizinhos']} normais opostas")
    for region, s in v['distancia_rest'].items():
        if region == '_geral':
            continue
        if s['intersecoes']:
            holds.append(f"{name}/{region}: {s['intersecoes']} intersecoes rest")
        if s['pct_na_faixa'] < 70:
            warnings.append(f"{name}/{region}: {s['pct_na_faixa']}% na faixa")
for label, res in validation['testes']['G_deformacao'].items():
    for name, s in res.items():
        if name == 'corretivos':
            continue
        if s['pares_triangulos_overlap'] > 0:
            holds.append(f"pose {label}/{name}: {s['pares_triangulos_overlap']} overlaps")
validation['holds'] = holds; validation['warnings'] = warnings
validation['estado_script'] = 'HOLD' if holds else 'WARNING'
validation['estado_nota'] = ('READY somente apos vistoria visual multivista limpa '
                             '(V111/V139); script limita a WARNING.')
with open(OUT + '/validacao-fit-v72.json', 'w') as f:
    json.dump(validation, f, indent=1, ensure_ascii=False)
print('ESTADO_SCRIPT', validation['estado_script'])
print('HOLDS', json.dumps(holds))
print('WARNINGS', json.dumps(warnings))
print('EXPORT', json.dumps(export_info))
print('FIT_VALIDATE_OK')
