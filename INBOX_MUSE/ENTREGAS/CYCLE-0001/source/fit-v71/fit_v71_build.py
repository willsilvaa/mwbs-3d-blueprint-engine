# Fit v71: antes -> correcao geometrica -> depois (diagnostico+final+wire)
import bpy, math, json, os, sys
PC = '<PC_HOME>/MWBS-VIDEO-STUDIO/01_PROJETOS/TREINAMENTO_3D_RODADA_01'
exec(open(PC + '/fit_v71_common.py').read())
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=PC + '/homem-human-v70-blueprint.blend')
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
print('OBJETOS', [o.name for o in sc.objects])
bvhs, full_bvh = body_region_bvhs(body)

# ---------- render setup ----------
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
if 'FIT_sun' not in bpy.data.objects:
    sd = bpy.data.lights.new('FIT_sun', 'SUN'); sd.energy = 1.5
    so = bpy.data.objects.new('FIT_sun', sd); sc.collection.objects.link(so)
    so.rotation_euler = (math.radians(50), 0, math.radians(-30))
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
    print('RENDER', name, view, flush=True)

def show(objs, v):
    for o in objs:
        if o: o.hide_render = not v

guides = [o for o in sc.objects if o.name.startswith(
    ('GF_homem_airframe', 'KIT_', 'ZONE_', 'BODY_WIREFRAME', 'BP_')) or o.name == 'livro_teal']
shoes = [o for o in sc.objects if o.name.startswith(('tenis_', 'sola_'))]
show(guides, False)

# ---------- diagnostico de distancia (copias coloridas por vertice) ----------
def diagnostic_objs(tag):
    objs = []
    for src, kind in clothes:
        o = src.copy(); o.data = src.data.copy()
        o.name = f'FIT_diag_{tag}_{kind}'
        sc.collection.objects.link(o)
        for m in list(o.modifiers):
            if m.type in ('SOLIDIFY', 'WEIGHTED_NORMAL'):
                o.modifiers.remove(m)
        attr = o.data.color_attributes.new(name='fit_dist', type='FLOAT_COLOR', domain='POINT')
        for i, v in enumerate(o.data.vertices):
            region = region_of(kind, v.co, arm.data.bones)
            lo, alvo, hi = REGIONS[region]
            d, loc, nrm = signed_dist(bvhs[region], v.co)
            inner = (d - THICKNESS / 2) * 1000 if d is not None else -999
            if d is None or d > 0.12:
                col = (0.05, 0.25, 0.95, 1)      # azul: sem correspondencia
            elif inner < 0:
                col = (0.90, 0.05, 0.03, 1)      # vermelho: intersecao
            elif lo <= inner <= hi:
                col = (0.05, 0.75, 0.20, 1)      # verde: na faixa
            else:
                col = (0.95, 0.80, 0.05, 1)      # amarelo: fora da faixa
            attr.data[i].color = col
        m = bpy.data.materials.new(f'FIT_diag_mat_{tag}_{kind}')
        m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
        out = nt.nodes.new('ShaderNodeOutputMaterial')
        em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Strength'].default_value = 0.85
        vc = nt.nodes.new('ShaderNodeVertexColor'); vc.layer_name = 'fit_dist'
        nt.links.new(vc.outputs['Color'], em.inputs['Color'])
        nt.links.new(em.outputs[0], out.inputs[0])
        o.data.materials.clear(); o.data.materials.append(m)
        objs.append(o)
    return objs

orig_body_mats = [s.material for s in body.material_slots]
def set_body_mat(m):
    for s in body.material_slots: s.material = m
def restore_body():
    for s, m in zip(body.material_slots, orig_body_mats): s.material = m

neutral_pose(arm)
# ANTES: final + diagnostico (mesma pose neutra documentada)
show([body, sweater, pants, scalp, hair] + shoes, True)
for view in ('frente', 'lateral', 'traseira'):
    render(f'antes-final-{view}', view)
diag_before = diagnostic_objs('antes')
set_body_mat(mat('FIT_corpo_translucido', (0.75, 0.76, 0.78), alpha=0.35))
show([sweater, pants, scalp, hair] + shoes, False); show(diag_before, True); show([body], True)
for view in ('frente', 'lateral', 'traseira', '3d'):
    render(f'antes-diagnostico-{view}', view, persp=(view == '3d'))
show(diag_before, False); restore_body()
antes = {kind: region_stats(o, kind, arm, full_bvh) for o, kind in clothes}
print('ANTES', json.dumps({k: v['_geral'] for k, v in antes.items()}))

# preservar originais v70 ocultos (nada apagado)
for src, kind in clothes:
    keep = src.copy(); keep.data = src.data.copy()
    keep.name = src.name + '_v70_preservado'
    sc.collection.objects.link(keep)
    keep.hide_render = True
    keep['blueprint_fit'] = 'original v70 preservado antes do fit v71'

# ---------- correcao geometrica real ----------
report = {'base': 'homem-human-v70-blueprint.blend',
          'causa': 'roupa gerada sobre corpo anime m_an02 (perfis elipticos '
                   'escalados) reutilizada no corpo humano m_la01 sem '
                   'reconstrucao; pesos tambem do corpo anime',
          'metodo': 'projecao por regiao p/ superficie anatomica real '
                    '(BVH closest point, candidatos por regiao), folga '
                    'configuravel por regiao, suavizacao topologica, '
                    'resolucao de colisao, pesos retransferidos do corpo humano',
          'espessura_m': THICKNESS, 'regioes_faixas_mm': REGIONS,
          'antes': antes, 'pecas': {}}
for o, kind in clothes:
    regions, history = fit_garment(o, kind, body, arm, bvhs, full_bvh)
    groups = retransfer_weights(o, kind, body)
    for m in o.modifiers:
        if m.type == 'SOLIDIFY':
            m.thickness = THICKNESS; m.offset = 0.0
            m.use_even_offset = True; m.use_quality_normals = True
    o['blueprint_fit'] = 'fit v71 por regiao sobre m_la01; ver BLUEPRINT_FIT_V71_JSON'
    report['pecas'][o.name] = {'historico': history, 'grupos_pesos': groups,
                               'topologia': topology_stats(o),
                               'distancia_depois': region_stats(o, kind, arm, full_bvh)}
    print('FIT', o.name, json.dumps(report['pecas'][o.name]['distancia_depois']['_geral']),
          json.dumps(report['pecas'][o.name]['topologia']))

# BP wireframe/costuras regenerados da malha corrigida (antigos preservados)
for o in list(sc.objects):
    if o.name.startswith('BP_'):
        o.name = 'BP_v70_' + o.name[3:]
        o.hide_render = True
M_SURF = mat('BP_superficie_clara', (0.72, 0.73, 0.75), 0.95)
M_EDGE = mat('BP_aresta_topologica', (0.02, 0.03, 0.10), 0.6)
M_SEAM = mat('BP_costura', (0.65, 0.05, 0.03), 0.6, emit=0.15)
bp_objs = []
for src, kind in clothes:
    o = src.copy(); o.data = src.data.copy()
    o.name = 'BP_wire_' + src.name
    sc.collection.objects.link(o)
    for m in list(o.modifiers):
        if m.type in ('SOLIDIFY', 'WEIGHTED_NORMAL'):
            o.modifiers.remove(m)
    sub = o.modifiers.new('BP_densidade_quad', 'SUBSURF')
    sub.subdivision_type = 'SIMPLE'; sub.levels = 2; sub.render_levels = 2
    wf = o.modifiers.new('BP_arestas_reais', 'WIREFRAME')
    wf.thickness = 0.0015; wf.use_replace = False; wf.material_offset = 1
    o.data.materials.clear(); o.data.materials.append(M_SURF); o.data.materials.append(M_EDGE)
    o['blueprint_engine'] = 'arestas reais da malha corrigida v71'
    o.hide_render = True; bp_objs.append(o)
    me = src.data; edge_faces = {}
    for poly in me.polygons:
        vs = list(poly.vertices)
        for a, b in zip(vs, vs[1:] + vs[:1]):
            edge_faces.setdefault(tuple(sorted((a, b))), []).append(poly)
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
    so.parent = arm; so.matrix_parent_inverse = Matrix.Identity(4)
    so.hide_render = True; bp_objs.append(so)

# DEPOIS: final + wireframe + diagnostico, mesma pose/camera
neutral_pose(arm)
show([body, sweater, pants, scalp, hair] + shoes, True); show(bp_objs, False)
for view in ('frente', 'lateral', 'traseira'):
    render(f'depois-final-{view}', view)
set_body_mat(mat('BP_corpo_claro', (0.66, 0.68, 0.72)))
show([sweater, pants, scalp, hair], False); show(bp_objs, True); show(shoes, True)
for view in ('frente', 'lateral', 'traseira'):
    render(f'depois-wireframe-{view}', view)
show(bp_objs, False); restore_body()
diag_after = diagnostic_objs('depois')
set_body_mat(mat('FIT_corpo_translucido', (0.75, 0.76, 0.78), alpha=0.35))
show([sweater, pants, scalp, hair] + shoes, False); show(diag_after, True); show([body], True)
for view in ('frente', 'lateral', 'traseira', '3d'):
    render(f'depois-diagnostico-{view}', view, persp=(view == '3d'))
show(diag_after, False); restore_body()
show([body, sweater, pants, scalp, hair] + shoes, True)

txt = bpy.data.texts.get('BLUEPRINT_FIT_V71_JSON') or bpy.data.texts.new('BLUEPRINT_FIT_V71_JSON')
txt.clear(); txt.write(json.dumps(report, indent=1, ensure_ascii=False))
with open(OUT + '/fit-v71-build.json', 'w') as f:
    json.dump(report, f, indent=1, ensure_ascii=False)
bpy.ops.wm.save_as_mainfile(filepath=PC + '/homem-human-v71-blueprint-fit.blend')
print('SALVO v71 blueprint-fit (v70 intacta)')
print('FIT_BUILD_OK')
