
# ---------- reparo local calca (gancho/panturrilha) ----------
def repair_local(o, zones):
    me = o.data; adj = adjacency(me)
    pos = [v.co.copy() for v in me.vertices]
    zone = [i for i, p in enumerate(pos)
            if any(x0 < p.x < x1 and y0 < p.y < y1 and z0 < p.z < z1
                   for x0, x1, y0, y1, z0, z1 in zones)]
    for _ in range(14):
        new = list(pos)
        for i in zone:
            if adj[i]:
                avg = sum((pos[j] for j in adj[i]), Vector()) / len(adj[i])
                p = pos[i].lerp(avg, 0.35)
                d, loc, nrm = signed_dist(full_bvh, p)
                if d is not None and d < 0.011:
                    p = loc + nrm * 0.011
                new[i] = p
        pos = new
    for v, p in zip(me.vertices, pos): v.co = p
    me.update(); recalc(o)
    return {'zona_verts': len(zone)}

def set_pose(pose, loc=(0,0,0)):
    if arm.animation_data: arm.animation_data.action = None
    neutral_pose(arm)
    for name, e in pose.items():
        if name in arm.pose.bones:
            arm.pose.bones[name].rotation_euler = tuple(math.radians(v) for v in e)
    if 'pelvis' in arm.pose.bones: arm.pose.bones['pelvis'].location = loc
    bpy.context.view_layer.update()

# ---------- renders antes (v71, mesma camera/pose neutra) ----------
neutral_pose(arm)
show([body, sweater, pants, scalp, hair] + shoes, True)
for view in ('frente', 'lateral', 'traseira'):
    render(f'antes-final-{view}', view)
diag_before = diagnostic_objs('antes')
set_body_mat(mat('FIT_corpo_translucido', (0.75, 0.76, 0.78), alpha=0.35))
show([sweater, pants, scalp, hair] + shoes, False); show(diag_before, True); show([body], True)
for view in ('frente', 'lateral', 'traseira', '3d'):
    render(f'antes-diagnostico-{view}', view, persp=(view == '3d'))
show(diag_before, False); restore_body()
render_close_ombros('close-ombros-antes')
antes = {kind: region_stats(o, kind, arm, full_bvh) for o, kind in clothes}
antes_topo = {o.name: topology_stats(o) for o, kind in clothes}
print('ANTES', json.dumps({k: v['_geral'] for k, v in antes.items()}), flush=True)

# preservar v71 oculto (nada apagado)
for src, kind in clothes:
    keep = src.copy(); keep.data = src.data.copy()
    keep.name = src.name + '_v71_preservado'
    sc.collection.objects.link(keep)
    keep.hide_render = True
    keep['blueprint_fit'] = 'original v71 preservado antes do fit v72'

# ---------- correcao v72 ----------
report = {'base': 'homem-human-v71-blueprint-fit.blend',
          'metodo': 'cava/manga direita reconstruida (aneis 0-4 no eixo do '
                    'braco, raio 84mm->anel5, projecao folga 14mm pele '
                    'avaliada) + subdivisao transicao + fairing/folga; '
                    'pesos casados com a pele (KDTree6, suavizacao 2, top6; '
                    'sueter twist mapeado, calca twist mantido); stack '
                    'Armature->Solidify->WeightedNormal; shape keys '
                    'corretivos por pose dirigidos por angulo articular '
                    '(colisao em pose); cloth e shrinkwrap testados e '
                    'rejeitados por medicao (ver relatorio)',
          'espessura_m': THICKNESS, 'antes': antes, 'pecas': {}}
# sueter: cap + subdiv + fair
print('CAP', rebuild_shoulder_cap(sweater, 0.084, 0.01), flush=True)
print('SUBDIV', subdivide_transition(sweater, 1), flush=True)
print('FAIR', fair_project_cava(sweater), flush=True)
weights_w2(sweater, 'sueter', map_twist=True)
set_stack(sweater)
# calca: reparo local + pesos
print('REPARO_CALCA', repair_local(pants, [(-0.06,0.06,-0.12,0.08,0.78,0.94),
                                           (-0.20,-0.08,-0.08,0.06,0.14,0.30)]), flush=True)
weights_w2(pants, 'calca', map_twist=False)
set_stack(pants)

# ---------- colisao em pose: corretivos dirigidos ----------
POSES_CORR = {
 'braco_elevado': ({'upperarm_L':(0,0,68),'upperarm_R':(0,0,-68),
                    'lowerarm_L':(10,0,0),'lowerarm_R':(10,0,0)}, (0,0,0)),
 'cotovelo': ({'lowerarm_L':(75,0,0),'lowerarm_R':(75,0,0)}, (0,0,0)),
 'joelho': ({'thigh_L':(40,0,0),'calf_L':(-75,0,0),'thigh_R':(15,0,0),
             'calf_R':(-30,0,0)}, (0,0,0)),
 'agachamento': ({'thigh_L':(48,0,0),'thigh_R':(48,0,0),'calf_L':(-72,0,0),
                  'calf_R':(-72,0,0),'spine03':(22,0,0),'spine02':(12,0,0),
                  'upperarm_L':(-30,0,-22),'upperarm_R':(-30,0,22)}, (0,-0.23,0)),
}
corr_info = {}
for label, (pose, loc) in POSES_CORR.items():
    set_pose(pose, loc)
    for o, kind in clothes:
        info = corrective_key(o, 'corr_' + label)
        corr_info[f'{kind}/{label}'] = info
        print('CORR', label, kind, info, flush=True)
report['corretivos'] = corr_info

def add_driver(o, key_name, expression, variables):
    kb = o.data.shape_keys.key_blocks[key_name]
    kb.driver_remove('value')
    fc = kb.driver_add('value')
    drv = fc.driver; drv.type = 'SCRIPTED'; drv.expression = expression
    for var_name, bone, channel in variables:
        var = drv.variables.new(); var.name = var_name; var.type = 'SINGLE_PROP'
        var.targets[0].id = arm
        var.targets[0].data_path = f'pose.bones["{bone}"].rotation_euler[{channel}]'
    return expression
# drivers: valor 0 na pose neutra, 1 na pose-alvo do corretivo
drivers = {}
for o, kind in clothes:
    drivers[kind] = {}
    drivers[kind]['corr_braco_elevado'] = add_driver(
        o, 'corr_braco_elevado',
        'max(0.0,min(1.0,((a+0.384)+(0.384-b))/2/1.571))',
        [('a','upperarm_L',2), ('b','upperarm_R',2)])
    drivers[kind]['corr_cotovelo'] = add_driver(
        o, 'corr_cotovelo',
        'max(0.0,min(1.0,((a+b)/2-0.140)/1.169))',
        [('a','lowerarm_L',0), ('b','lowerarm_R',0)])
    drivers[kind]['corr_joelho'] = add_driver(
        o, 'corr_joelho',
        'max(0.0,min(1.0,(-(a+b)/2)/0.916))',
        [('a','calf_L',0), ('b','calf_R',0)])
    drivers[kind]['corr_agachamento'] = add_driver(
        o, 'corr_agachamento',
        'max(0.0,min(1.0,((a+b)/2)/0.838))',
        [('a','thigh_L',0), ('b','thigh_R',0)])
report['drivers'] = drivers
if arm.animation_data: arm.animation_data.action = _saved_action
neutral_pose(arm)
for o, kind in clothes:
    o['blueprint_fit'] = 'fit v72 cava reconstruida + colisao em pose; ver BLUEPRINT_FIT_V72_JSON'
    report['pecas'][o.name] = {
        'topologia': topology_stats(o),
        'distancia_depois_rest': region_stats(o, kind, arm, full_bvh),
        'grupos_pesos': sorted(vg.name for vg in o.vertex_groups),
        'modifiers': [{'name': m.name, 'type': m.type} for m in o.modifiers],
        'shape_keys': [kb.name for kb in o.data.shape_keys.key_blocks] if o.data.shape_keys else [],
    }
    print('FIT72', o.name, json.dumps(report['pecas'][o.name]['distancia_depois_rest']['_geral']),
          json.dumps(report['pecas'][o.name]['topologia']), flush=True)

# BP wireframe/costuras regenerados (antigos preservados como BP_v71_)
for o in list(sc.objects):
    if o.name.startswith('BP_wire_') or o.name.startswith('BP_costura_'):
        o.name = 'BP_v71_' + o.name[3:]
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
    if o.data.shape_keys:
        for kb in o.data.shape_keys.key_blocks[1:]:
            kb.value = 0.0
    sub = o.modifiers.new('BP_densidade_quad', 'SUBSURF')
    sub.subdivision_type = 'SIMPLE'; sub.levels = 2; sub.render_levels = 2
    wf = o.modifiers.new('BP_arestas_reais', 'WIREFRAME')
    wf.thickness = 0.0015; wf.use_replace = False; wf.material_offset = 1
    o.data.materials.clear(); o.data.materials.append(M_SURF); o.data.materials.append(M_EDGE)
    o['blueprint_engine'] = 'arestas reais da malha corrigida v72'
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
    swm = so.modifiers.new('BP_costura_fio', 'WIREFRAME'); swm.thickness = 0.0016
    so.parent = arm; so.matrix_parent_inverse = Matrix.Identity(4)
    so.hide_render = True; bp_objs.append(so)

# ---------- renders depois ----------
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
render_close_ombros('close-ombros-depois')
neutral_pose(arm)

txt = bpy.data.texts.get('BLUEPRINT_FIT_V72_JSON') or bpy.data.texts.new('BLUEPRINT_FIT_V72_JSON')
txt.clear(); txt.write(json.dumps(report, indent=1, ensure_ascii=False))
with open(OUT + '/fit-v72-build.json', 'w') as f:
    json.dump(report, f, indent=1, ensure_ascii=False)
bpy.ops.wm.save_as_mainfile(filepath=PC + '/homem-human-v72-blueprint-fit.blend')
print('SALVO v72 blueprint-fit (v71 intacta)')
print('FIT_BUILD_OK')
