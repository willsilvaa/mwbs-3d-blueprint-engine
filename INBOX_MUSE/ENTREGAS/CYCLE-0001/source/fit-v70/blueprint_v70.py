# MWBS Blueprint Engine — correcao do wireframe (v70 a partir da v69, nada apagado)
# Causa corrigida: passes v67/v68 renderizavam os aneis-guia do airframe
# (curvas em rest/T-pose, sem modificador armature, so loops horizontais)
# como se fossem o wireframe. Agora: wireframe = arestas REAIS da malha da
# roupa (garment_forge, peca unica), densificada por subdivisao simples
# (quad flow preservado, superficie intacta), deformando com o rig.
# Airframe preservado na cena como guia, fora do render.
import bpy, math, json, sys
from mathutils import Vector
from mathutils.bvhtree import BVHTree

PC = '<PC_HOME>/MWBS-VIDEO-STUDIO/01_PROJETOS/TREINAMENTO_3D_RODADA_01'
OUT = PC + '/blueprint-v70'
import os
os.makedirs(OUT, exist_ok=True)
phase = sys.argv[sys.argv.index('--')+1] if '--' in sys.argv else 'all'

if phase in ('all', 'build'):
    bpy.ops.wm.open_mainfile(filepath=PC + '/homem-human-v69-kit-movimento.blend')
else:
    bpy.ops.wm.open_mainfile(filepath=PC + '/homem-human-v70-blueprint.blend')
sc = bpy.context.scene
body = bpy.data.objects['m_la01']; arm = bpy.data.objects['m_la01_skeleton']
sweater = bpy.data.objects['GF_homem_roupa_sueter']; pants = bpy.data.objects['GF_homem_roupa_calca']
scalp = bpy.data.objects['Scalp']; hair = bpy.data.objects['Head_Hair']
clothes = [sweater, pants]
for ps in hair.particle_systems:
    try: ps.use_hair_dynamics = False
    except Exception: pass
# preservar e tirar do render: guias/props (nada apagado)
for o in sc.objects:
    if o.name.startswith(('GF_homem_airframe', 'KIT_', 'ZONE_', 'BODY_WIREFRAME')) or o.name == 'livro_teal':
        o.hide_render = True
        o['blueprint_engine'] = 'GUIA_PRESERVADO_FORA_DO_RENDER'
sc.frame_set(156)  # neutro do kit de movimento

def mat(name, color, rough=0.9, emit=0.0, alpha=1.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); bs = nt.nodes.new('ShaderNodeBsdfPrincipled')
    bs.inputs['Base Color'].default_value = (*color, 1); bs.inputs['Roughness'].default_value = rough
    bs.inputs['Alpha'].default_value = alpha
    if emit > 0:
        bs.inputs['Emission Color'].default_value = (*color, 1); bs.inputs['Emission Strength'].default_value = emit
    nt.links.new(bs.outputs[0], out.inputs[0]); return m

M_SURF = mat('BP_superficie_clara', (0.72, 0.73, 0.75), 0.95)
M_EDGE = mat('BP_aresta_topologica', (0.02, 0.03, 0.10), 0.6)
M_SEAM = mat('BP_costura', (0.65, 0.05, 0.03), 0.6, emit=0.15)

# ---- objetos blueprint derivados da malha real da roupa ----
bp_objs = []
if phase in ('all', 'build'):
    for o in list(sc.objects):
        if o.name.startswith('BP_'):
            bpy.data.objects.remove(o, do_unlink=True)
    for src in clothes:
        o = src.copy(); o.data = src.data.copy()
        o.name = 'BP_wire_' + src.name
        sc.collection.objects.link(o)
        for m in list(o.modifiers):
            if m.type in ('SOLIDIFY', 'WEIGHTED_NORMAL'):
                o.modifiers.remove(m)
        sub = o.modifiers.new('BP_densidade_quad', 'SUBSURF')
        sub.subdivision_type = 'SIMPLE'; sub.levels = 2; sub.render_levels = 2
        wf = o.modifiers.new('BP_arestas_reais', 'WIREFRAME')
        wf.thickness = 0.00065; wf.use_replace = False; wf.material_offset = 1
        o.data.materials.clear(); o.data.materials.append(M_SURF); o.data.materials.append(M_EDGE)
        o['blueprint_engine'] = 'arestas reais da malha garment_forge; subdivisao simples x2 (quad flow)'
        o.hide_render = True
        bp_objs.append(o)
        # costuras: arestas reais de borda (gola/punhos/barras/cos) + fronteira de material
        me = src.data
        edge_faces = {}
        for p in me.polygons:
            vs = list(p.vertices)
            for a, b in zip(vs, vs[1:] + vs[:1]):
                edge_faces.setdefault(tuple(sorted((a, b))), []).append(p)
        seam_edges = [e for e, fs in edge_faces.items()
                      if len(fs) == 1 or len({f.material_index for f in fs}) > 1]
        used = sorted({v for e in seam_edges for v in e})
        remap = {v: i for i, v in enumerate(used)}
        sme = bpy.data.meshes.new('BP_costura_' + src.name)
        sme.from_pydata([tuple(me.vertices[v].co) for v in used],
                        [(remap[a], remap[b]) for a, b in seam_edges], [])
        sme.update(); sme.materials.append(M_SEAM)
        so = bpy.data.objects.new('BP_costura_' + src.name, sme)
        sc.collection.objects.link(so)
        for vg in src.vertex_groups:
            so.vertex_groups.new(name=vg.name)
        for v in used:
            for g in me.vertices[v].groups:
                so.vertex_groups[g.group].add([remap[v]], g.weight, 'REPLACE')
        am = so.modifiers.new('armature_costura', 'ARMATURE'); am.object = arm
        sw = so.modifiers.new('BP_costura_fio', 'WIREFRAME'); sw.thickness = 0.0016
        so.parent = arm; so.matrix_parent_inverse.identity()
        so['blueprint_engine'] = f'costuras reais: {len(seam_edges)} arestas borda/material'
        so.hide_render = True
        bp_objs.append(so)
        print('BP', o.name, 'costura_arestas', len(seam_edges))
else:
    bp_objs = [o for o in sc.objects if o.name.startswith('BP_')]

# ---- validacao estrutural ----
def validate(o):
    me = o.data
    parent = list(range(len(me.vertices)))
    def find(x):
        while parent[x] != x: parent[x] = parent[parent[x]]; x = parent[x]
        return x
    deg = {}
    for e in me.edges:
        a, b = find(e.vertices[0]), find(e.vertices[1])
        if a != b: parent[a] = b
        for v in e.vertices: deg[v] = deg.get(v, 0) + 1
    edge_faces = {}
    for p in me.polygons:
        vs = list(p.vertices)
        for a, b in zip(vs, vs[1:] + vs[:1]):
            edge_faces.setdefault(tuple(sorted((a, b))), []).append(p.index)
    # normais opostas entre vizinhos (face invertida)
    me.calc_loop_triangles()
    opposed = 0
    for e, fs in edge_faces.items():
        if len(fs) == 2 and me.polygons[fs[0]].normal.dot(me.polygons[fs[1]].normal) < -0.5:
            opposed += 1
    return {
        'verts': len(me.vertices), 'faces': len(me.polygons), 'arestas': len(me.edges),
        'componentes': len({find(i) for i in range(len(me.vertices)) if deg.get(i)}),
        'verts_desconectados': sum(1 for i in range(len(me.vertices)) if not deg.get(i)),
        'faces_degeneradas': sum(1 for p in me.polygons if p.area < 1e-9),
        'quads': sum(1 for p in me.polygons if len(p.vertices) == 4),
        'tris': sum(1 for p in me.polygons if len(p.vertices) == 3),
        'ngons': sum(1 for p in me.polygons if len(p.vertices) > 4),
        'arestas_borda_aberta': sum(1 for f in edge_faces.values() if len(f) == 1),
        'nao_manifold': sum(1 for f in edge_faces.values() if len(f) > 2),
        'normais_opostas_vizinhos': opposed,
        'espessura_solidify_m': next((m.thickness for m in o.modifiers if m.type == 'SOLIDIFY'), None),
    }

dg = bpy.context.evaluated_depsgraph_get()
def eval_verts(o):
    eo = o.evaluated_get(dg); me = eo.to_mesh()
    vs = [eo.matrix_world @ v.co for v in me.vertices]
    eo.to_mesh_clear(); return vs

body_vs = eval_verts(body)
# BVH do corpo avaliado (triangulos aproximados por faces)
eo = body.evaluated_get(dg); bme = eo.to_mesh(); bme.calc_loop_triangles()
bvh = BVHTree.FromPolygons([tuple(eo.matrix_world @ v.co) for v in bme.vertices],
                           [tuple(t.vertices) for t in bme.loop_triangles])
report = {'base': 'homem-human-v69-kit-movimento.blend (MBLab human_male m_la01)',
          'garment_forge_ops': [x for x in dir(bpy.ops.garment_forge)] if hasattr(bpy.ops, 'garment_forge') else [],
          'pecas': {}}
for o in clothes:
    v = validate(o)
    vs = eval_verts(o)
    dists = []; inside = 0
    for p in vs[::3]:
        loc, nrm, idx, d = bvh.find_nearest(p)
        if loc is None: continue
        dists.append(d)
        if (p - loc).dot(nrm) < -0.001: inside += 1
    xs = [p.x for p in vs]; ys = [p.y for p in vs]; zs = [p.z for p in vs]
    v.update({'bbox_m': [round(max(xs)-min(xs), 4), round(max(ys)-min(ys), 4), round(max(zs)-min(zs), 4)],
              'z_min_max': [round(min(zs), 3), round(max(zs), 3)],
              'folga_corpo_mm': {'min': round(min(dists)*1000, 1),
                                 'media': round(sum(dists)/len(dists)*1000, 1),
                                 'max': round(max(dists)*1000, 1)},
              'verts_dentro_corpo_amostra': inside, 'amostra': len(vs[::3])})
    report['pecas'][o.name] = v
    print('VALIDA', o.name, json.dumps(v))
bxs = [p.x for p in body_vs]; bzs = [p.z for p in body_vs]
report['corpo'] = {'altura_m': round(max(bzs)-min(bzs), 3), 'largura_m': round(max(bxs)-min(bxs), 3)}
# estado
holds = []
for name, v in report['pecas'].items():
    if v['componentes'] != 1: holds.append(name + ': componentes!=1')
    if v['verts_desconectados']: holds.append(name + ': verts desconectados')
    if v['faces_degeneradas']: holds.append(name + ': degeneradas')
    if v['nao_manifold']: holds.append(name + ': nao-manifold')
    if v['normais_opostas_vizinhos']: holds.append(name + ': normais opostas')
    if v['verts_dentro_corpo_amostra'] > 0: holds.append(name + f": {v['verts_dentro_corpo_amostra']} verts dentro do corpo (amostra)")
report['holds'] = holds
report['estado'] = 'HOLD' if holds else 'WARNING'
report['estado_nota'] = ('READY exige vistoria visual multivista aprovada (V111/V139) alem dos numeros; '
                         'personagem segue HOLD de qualidade (53/100 v66) — blueprint nao promove o personagem.')
print('ESTADO', report['estado'], holds)
if phase in ('all', 'build'):
    txt = bpy.data.texts.get('BLUEPRINT_ENGINE_JSON') or bpy.data.texts.new('BLUEPRINT_ENGINE_JSON')
    txt.clear(); txt.write(json.dumps(report, indent=1, ensure_ascii=False))
    with open(OUT + '/validacao.json', 'w') as f: json.dump(report, f, indent=1, ensure_ascii=False)
    bpy.ops.wm.save_as_mainfile(filepath=PC + '/homem-human-v70-blueprint.blend')
    print('SALVO v70 blueprint (v69 intacta)')

# ---- render paineis ortograficos ----
sc.render.engine = 'CYCLES'; sc.cycles.samples = 12; sc.cycles.device = 'CPU'
sc.cycles.use_denoising = True
sc.render.resolution_x = 520; sc.render.resolution_y = 680; sc.render.resolution_percentage = 100
sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 90
sc.view_settings.view_transform = 'AgX'
w = sc.world or bpy.data.worlds.new('World'); sc.world = w; w.use_nodes = True
bg = w.node_tree.nodes.get('Background')
if bg: bg.inputs[0].default_value = (0.62, 0.64, 0.67, 1); bg.inputs[1].default_value = 0.45
if 'BP_sun' not in bpy.data.objects:
    sd = bpy.data.lights.new('BP_sun', 'SUN'); sd.energy = 1.4
    so = bpy.data.objects.new('BP_sun', sd); sc.collection.objects.link(so)
    so.rotation_euler = (math.radians(50), 0, math.radians(-30))
cam_data = bpy.data.cameras.get('CamBlueprint') or bpy.data.cameras.new('CamBlueprint')
cam = bpy.data.objects.get('CamBlueprint') or bpy.data.objects.new('CamBlueprint', cam_data)
if cam.name not in sc.collection.objects: sc.collection.objects.link(cam)
sc.camera = cam; cam_data.type = 'ORTHO'; cam_data.ortho_scale = 2.02
CENTER = Vector((0, 0, 0.92))
VIEWS = {'frente': Vector((0, -4, 0.92)), 'lateral': Vector((4, 0, 0.92)),
         'traseira': Vector((0, 4, 0.92)), 'tresquartos': Vector((2.6, -2.6, 1.25))}
def render(name, view='frente', persp=False):
    cam_data.type = 'PERSP' if persp else 'ORTHO'
    if persp: cam_data.lens = 50
    loc = VIEWS[view]; cam.location = loc
    cam.rotation_euler = (CENTER - loc).to_track_quat('-Z', 'Y').to_euler()
    bpy.context.view_layer.update()
    sc.render.filepath = f'{OUT}/{name}.jpg'
    bpy.ops.render.render(write_still=True); print('PAINEL', name, view, flush=True)

shoes = [bpy.data.objects[n] for n in ('tenis_L', 'tenis_R', 'sola_L', 'sola_R') if n in bpy.data.objects]
def show(objs, v):
    for o in objs: o.hide_render = not v
orig = {}
def swap(objs, material):
    for o in objs:
        if o.name not in orig: orig[o.name] = [s.material for s in o.material_slots]
        for s in o.material_slots: s.material = material
def restore(objs):
    for o in objs:
        if o.name in orig:
            for s, m in zip(o.material_slots, orig[o.name]): s.material = m

if phase in ('all', 'build'):
    # B rig: sticks sobre corpo claro, roupa oculta
    rig = []
    bpy.context.view_layer.update()
    rm = mat('BP_rig', (0.0, 0.35, 0.55), emit=0.3)
    for pb in arm.pose.bones:
        a = arm.matrix_world @ pb.head; b = arm.matrix_world @ pb.tail
        d = b - a
        if d.length < 0.01: continue
        bpy.ops.mesh.primitive_cylinder_add(radius=0.014, depth=d.length, location=(a + b) / 2)
        o = bpy.context.active_object; o.name = 'BP_bone_' + pb.name
        o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = d.to_track_quat('Z', 'Y')
        o.data.materials.append(rm); rig.append(o)
    swap([body], mat('BP_corpo_claro', (0.66, 0.68, 0.72)))
    show(clothes + [scalp, hair] + bp_objs + shoes, False); show(rig, True)
    render('B-rig')
    # D/E/F wireframe topologico (roupa blueprint + corpo claro, sem cabelo)
    show(rig, False); show(bp_objs, True); show(shoes, True)
    render('D-wireframe-frontal', 'frente')
    render('E-wireframe-lateral', 'lateral')
    render('F-wireframe-traseiro', 'traseira')
    restore([body]); show(clothes + [scalp, hair], True); show(bp_objs, False)
    # C animation: frame de marcha do kit, materiais finais
    sc.frame_set(30); render('C-animation')
    sc.frame_set(156)
    bpy.ops.wm.save_as_mainfile(filepath=PC + '/homem-human-v70-blueprint.blend')
    print('FASE_BUILD_OK')
else:
    sc.frame_set(156)
    show(clothes + [scalp, hair, body] + shoes, True); show(bp_objs, False)
    render('G-3d', 'tresquartos', persp=True)
    sc.view_layers[0].material_override = mat('BP_clay', (0.45, 0.45, 0.45), 0.95)
    render('H-clay')
    nm = bpy.data.materials.get('BP_normals') or bpy.data.materials.new('BP_normals')
    nm.use_nodes = True; nt = nm.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); em = nt.nodes.new('ShaderNodeEmission')
    geo = nt.nodes.new('ShaderNodeNewGeometry')
    s1 = nt.nodes.new('ShaderNodeVectorMath'); s1.operation = 'SCALE'; s1.inputs['Scale'].default_value = 0.5
    ad = nt.nodes.new('ShaderNodeVectorMath'); ad.operation = 'ADD'; ad.inputs[1].default_value = (0.5, 0.5, 0.5)
    nt.links.new(geo.outputs['Normal'], s1.inputs[0]); nt.links.new(s1.outputs[0], ad.inputs[0])
    nt.links.new(ad.outputs[0], em.inputs['Color']); nt.links.new(em.outputs[0], out.inputs[0])
    sc.view_layers[0].material_override = nm; render('I-normals')
    dm = bpy.data.materials.get('BP_depth') or bpy.data.materials.new('BP_depth')
    dm.use_nodes = True; nt = dm.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); em = nt.nodes.new('ShaderNodeEmission')
    cd = nt.nodes.new('ShaderNodeCameraData'); mr = nt.nodes.new('ShaderNodeMapRange')
    mr.inputs['From Min'].default_value = 3.6; mr.inputs['From Max'].default_value = 4.5
    mr.inputs['To Min'].default_value = 1.0; mr.inputs['To Max'].default_value = 0.05
    nt.links.new(cd.outputs['View Distance'], mr.inputs['Value'])
    nt.links.new(mr.outputs['Result'], em.inputs['Color']); nt.links.new(em.outputs[0], out.inputs[0])
    sc.view_layers[0].material_override = dm; render('J-depth')
    sc.view_layers[0].material_override = None
    swap([body], mat('BP_diff_pele', (0.62, 0.42, 0.30)))
    swap([sweater], mat('BP_diff_sueter', (0.10, 0.32, 0.22)))
    swap([pants], mat('BP_diff_jeans', (0.08, 0.16, 0.32)))
    swap([scalp], mat('BP_diff_cabelo', (0.16, 0.09, 0.05)))
    render('K-diffuse'); restore([body, sweater, pants, scalp])
    render('L-final')
    print('FASE_RENDER_OK')
print('BLUEPRINT_OK', phase)
