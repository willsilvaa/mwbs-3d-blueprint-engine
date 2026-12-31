# Fit v72: cava reconstruida + colisao em pose (antes/depois)
import bpy, math, json, os, sys
PC = '<PC_HOME>/MWBS-VIDEO-STUDIO/01_PROJETOS/TREINAMENTO_3D_RODADA_01'
exec(open(PC + '/fit_v72_common.py').read())
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=PC + '/homem-human-v71-blueprint-fit.blend')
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
    ('GF_homem_airframe', 'KIT_', 'ZONE_', 'BODY_WIREFRAME', 'BP_', 'FIT_diag_', 'FIT72_', 'CLOTH_', 'CAND')) or o.name == 'livro_teal']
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


_saved_action = arm.animation_data.action if arm.animation_data else None
if arm.animation_data: arm.animation_data.action = None
# BVH pele avaliada em repouso (subsurf+displace) p/ projecao da cava
for pb in arm.pose.bones:
    pb.rotation_mode = 'XYZ'; pb.rotation_euler = (0,0,0); pb.location = (0,0,0)
bpy.context.view_layer.update()
def _eval_mesh_tmp(o):
    dg = bpy.context.evaluated_depsgraph_get()
    eo = o.evaluated_get(dg); me = eo.to_mesh(); me.calc_loop_triangles()
    vs = [eo.matrix_world @ v.co for v in me.vertices]
    tris = [tuple(t.vertices) for t in me.loop_triangles]
    eo.to_mesh_clear(); return vs, tris
_bvs, _btris = _eval_mesh_tmp(body)
EVAL_BVH = BVHTree.FromPolygons([tuple(v) for v in _bvs], _btris)
print('EVAL_BVH verts', len(_bvs), flush=True)
def render_close_ombros(name):
    neutral_pose(arm)
    show([body, sweater, pants, scalp, hair] + shoes, True)
    old_scale = cam_data.ortho_scale
    cam_data.type = 'ORTHO'; cam_data.ortho_scale = 0.72
    CENTER_C = Vector((0, 0, 1.40)); loc = Vector((0, -3, 1.40))
    cam.location = loc
    cam.rotation_euler = (CENTER_C - loc).to_track_quat('-Z', 'Y').to_euler()
    bpy.context.view_layer.update()
    sc.render.filepath = f'{OUT}/{name}.jpg'
    bpy.ops.render.render(write_still=True)
    cam_data.ortho_scale = old_scale
    print('RENDER', name, flush=True)

def opposed_count(o):
    me = o.data; ef = {}
    for poly in me.polygons:
        vs = list(poly.vertices)
        for a, b in zip(vs, vs[1:] + vs[:1]):
            ef.setdefault(tuple(sorted((a,b))), []).append(poly.index)
    return sum(1 for fs in ef.values() if len(fs) == 2 and
               me.polygons[fs[0]].normal.dot(me.polygons[fs[1]].normal) < -0.5)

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
    return {'min_mm': round(min(ds)*1000,2),
            'mediana_mm': round(statistics.median(ds)*1000,2),
            'dentro': sum(1 for d in ds if d < 0),
            'overlaps': len(gbvh.overlap(bbvh))}

def set_stack(o):
    while o.modifiers: o.modifiers.remove(o.modifiers[0])
    am = o.modifiers.new('armature_roupa', 'ARMATURE'); am.object = arm
    so = o.modifiers.new('espessura_tecido', 'SOLIDIFY')
    so.thickness = THICKNESS; so.offset = 0.0
    so.use_even_offset = True; so.use_quality_normals = True
    o.modifiers.new('normais_ponderadas', 'WEIGHTED_NORMAL')

def recalc(o):
    import bmesh
    bm = bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(o.data); bm.free(); o.data.update()


def taubin_root(o, iters=120):
    me = o.data; adj = adjacency(me)
    pos = [v.co.copy() for v in me.vertices]
    zone = list(range(896, 896+20*6))  # aneis 0-5 manga direita
    for it in range(iters):
        for lam in (0.5, -0.53):
            new = list(pos)
            for i in zone:
                avg = sum((pos[j] for j in adj[i]), Vector()) / len(adj[i])
                new[i] = pos[i] + (avg - pos[i]) * lam
            pos = new
        if it % 10 == 9:
            for i in zone:
                d, loc, nrm = signed_dist(full_bvh, pos[i])
                if d is not None and d < 0.012:
                    pos[i] = loc + nrm * 0.012
    for v, p in zip(me.vertices, pos): v.co = p
    me.update(); recalc(o)


def weights_w2(o, kind, map_twist=False):
    allowed = SWEATER_GROUPS if kind == 'sueter' else PANTS_GROUPS
    if not map_twist:
        allowed = allowed | {g.replace('_L','_twist_L').replace('_R','_twist_R')
                             for g in list(allowed) if g.endswith(('_L','_R'))}
    from mathutils import kdtree as _kd
    kd = _kd.KDTree(len(body.data.vertices))
    for i, v in enumerate(body.data.vertices): kd.insert(v.co, i)
    kd.balance(); raw = []
    for v in o.data.vertices:
        acc = {}
        for co, idx, dist in kd.find_n(v.co, 6):
            w = 1.0 / max(dist, 0.004) ** 2
            for g in body.data.vertices[idx].groups:
                name = body.vertex_groups[g.group].name
                if name == 'head': name = 'neck'
                if map_twist:
                    name = name.replace('upperarm_twist_','upperarm_').replace(
                        'lowerarm_twist_','lowerarm_').replace(
                        'thigh_twist_','thigh_').replace('calf_twist_','calf_')
                if name not in allowed: continue
                if v.co.x < -0.03 and name.endswith('_L'): continue
                if v.co.x > 0.03 and name.endswith('_R'): continue
                acc[name] = acc.get(name, 0.0) + w * g.weight
        if not acc: acc = {'spine02' if kind=='sueter' else 'pelvis': 1.0}
        total = sum(acc.values()); raw.append({k: w/total for k, w in acc.items()})
    adj = adjacency(o.data)
    for _ in range(2):
        smoothed = []
        for i, acc in enumerate(raw):
            out = dict(acc)
            if adj[i]:
                for name in set().union(*[raw[j] for j in adj[i]]):
                    avg = sum(raw[j].get(name, 0.0) for j in adj[i]) / len(adj[i])
                    out[name] = out.get(name, 0.0)*0.6 + avg*0.4
            total = sum(out.values())
            smoothed.append({k: w/total for k, w in out.items() if w/total > 0.003})
        raw = smoothed
    while o.vertex_groups: o.vertex_groups.remove(o.vertex_groups[0])
    created = {}
    for v, acc in zip(o.data.vertices, raw):
        top = sorted(acc.items(), key=lambda x: -x[1])[:6]
        total = sum(w for _, w in top)
        for name, w in top:
            if name not in created: created[name] = o.vertex_groups.new(name=name)
            created[name].add([v.index], w/total, 'REPLACE')


def subdivide_transition(o, cuts=1):
    import bmesh
    bm = bmesh.new(); bm.from_mesh(o.data)
    bm.edges.ensure_lookup_table(); bm.faces.ensure_lookup_table()
    sel = []
    for e in bm.edges:
        a, b = e.verts[0].co, e.verts[1].co
        c = (a + b) / 2
        if 0.15 < abs(c.x) < 0.37 and 1.28 < c.z < 1.60 and (a-b).length > 0.032:
            sel.append(e)
    print('SUBDIV arestas transicao', len(sel), 'cuts', cuts)
    bmesh.ops.subdivide_edges(bm, edges=sel, cuts=cuts, use_grid_fill=True)
    bm.to_mesh(o.data); bm.free(); o.data.update()
    return len(sel)


def fair_project_cava(o, iters=60, clearance=0.013):
    me = o.data; adj = adjacency(me)
    pos = [v.co.copy() for v in me.vertices]
    zone = [i for i, p in enumerate(pos)
            if 0.14 < abs(p.x) < 0.38 and 1.26 < p.z < 1.62]
    for it in range(iters):
        new = list(pos)
        for i in zone:
            avg = sum((pos[j] for j in adj[i]), Vector()) / len(adj[i])
            p = pos[i].lerp(avg, 0.30)
            d, loc, nrm = signed_dist(full_bvh, p)
            if d is not None and d < clearance:
                p = loc + nrm * clearance
            new[i] = p
        pos = new
    for v, p in zip(me.vertices, pos): v.co = p
    me.update(); recalc(o)
    return len(zone)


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
    for i, d in enumerate(disp):
        if d.length > 0.028:
            disp[i] = d.normalized() * 0.028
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
# anti-espinho na cava (vertice longe da media dos vizinhos)
_me = sweater.data; _adj = adjacency(_me); _pos = [v.co.copy() for v in _me.vertices]
for _ in range(8):
    _new = list(_pos)
    for i, p in enumerate(_pos):
        if 0.12 < abs(p.x) < 0.44 and 1.22 < p.z < 1.66 and _adj[i]:
            avg = sum((_pos[j] for j in _adj[i]), Vector()) / len(_adj[i])
            if (p - avg).length > 0.018:
                q = p.lerp(avg, 0.72)
                d, loc, nrm = signed_dist(EVAL_BVH, q)
                if d is not None and d < 0.012:
                    q = loc + nrm * 0.012
                _new[i] = q
    _pos = _new
for v, p in zip(_me.vertices, _pos): v.co = p
_me.update(); recalc(sweater)
print('ANTI_SPIKE_CAVA ok', flush=True)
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
if arm.animation_data: arm.animation_data.action = None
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
if arm.animation_data: arm.animation_data.action = _saved_action

txt = bpy.data.texts.get('BLUEPRINT_FIT_V72_JSON') or bpy.data.texts.new('BLUEPRINT_FIT_V72_JSON')
txt.clear(); txt.write(json.dumps(report, indent=1, ensure_ascii=False))
with open(OUT + '/fit-v72-build.json', 'w') as f:
    json.dump(report, f, indent=1, ensure_ascii=False)
bpy.ops.wm.save_as_mainfile(filepath=PC + '/homem-human-v72-blueprint-fit.blend')
print('SALVO v72 blueprint-fit (v71 intacta)')
print('FIT_BUILD_OK')
