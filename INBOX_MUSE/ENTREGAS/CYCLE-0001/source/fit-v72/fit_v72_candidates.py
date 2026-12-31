# Candidatos v72 rodada 2: reparo cava (espelho+fairing), pesos casados
# com a pele, shrinkwrap ABOVE_SURFACE. Mede poses G + marcha/corrida.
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
bvhs, full_bvh = body_region_bvhs(body)
_saved_action = arm.animation_data.action if arm.animation_data else None
if arm.animation_data: arm.animation_data.action = None

def opposed_count(o):
    me = o.data; ef = {}
    for poly in me.polygons:
        vs = list(poly.vertices)
        for a, b in zip(vs, vs[1:] + vs[:1]):
            ef.setdefault(tuple(sorted((a,b))), []).append(poly.index)
    return sum(1 for fs in ef.values() if len(fs) == 2 and
               me.polygons[fs[0]].normal.dot(me.polygons[fs[1]].normal) < -0.5)
def asym_root(o):
    from mathutils import kdtree as _kd
    left = [v for v in o.data.vertices if v.co.x > 0.02]
    kd = _kd.KDTree(len(left))
    for i, v in enumerate(left): kd.insert(v.co, i)
    kd.balance(); ds = []
    for v in o.data.vertices:
        if -0.42 < v.co.x < -0.14 and 1.28 < v.co.z < 1.62:
            ds.append(kd.find(Vector((-v.co.x, v.co.y, v.co.z)))[2])
    return {'n': len(ds), 'mediana_mm': round(statistics.median(ds)*1000,2),
            'max_mm': round(max(ds)*1000,1)}

def repair_cava(o):
    """Transicao cava/manga direita: espelho da esquerda + fairing +
    projecao de folga minima. Mesma malha, 1 componente."""
    from mathutils import kdtree as _kd
    me = o.data; adj = adjacency(me)
    pos = [v.co.copy() for v in me.vertices]
    left = [i for i, p in enumerate(pos) if p.x > 0.02]
    kd = _kd.KDTree(len(left))
    for i in left: kd.insert(pos[i], i)
    kd.balance()
    zone = [i for i, p in enumerate(pos)
            if -0.44 < p.x < -0.13 and 1.26 < p.z < 1.64]
    moved = 0
    for i in zone:
        p = pos[i]
        co, idx, d = kd.find(Vector((-p.x, p.y, p.z)))
        mirror = Vector((-co.x, co.y, co.z))
        # forca maior onde assimetria maior; borda da zona suave
        edge = min(1.0, (abs(p.x)-0.13)/0.06, (0.44-abs(p.x))/0.06,
                   (p.z-1.26)/0.06, (1.64-p.z)/0.06)
        edge = max(0.0, edge)
        f = edge * min(0.85, max(0.0, (d-0.004)/0.018))
        if f > 0.01:
            pos[i] = p.lerp(mirror, f); moved += 1
    # fairing laplaciano na zona + folga minima anatomica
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
    me.update()
    import bmesh
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(me); bm.free(); me.update()
    return {'zona_verts': len(zone), 'movidos_espelho': moved}

def repair_local(o, zones):
    """Fairing + folga minima em zonas (calca: gancho/panturrilha dir)."""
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
    me.update()
    import bmesh
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(me); bm.free(); me.update()
    return {'zona_verts': len(zone)}

def weights_matched(o, kind, n_neighbors, smooth_iters, topk, keep_twist=True):
    allowed = SWEATER_GROUPS if kind == 'sueter' else PANTS_GROUPS
    if keep_twist:
        allowed = allowed | {g.replace('_L', '_twist_L').replace('_R', '_twist_R')
                             for g in list(allowed) if g.endswith(('_L', '_R'))}
        allowed |= {'head'} if kind == 'sueter' else set()
    from mathutils import kdtree as _kd
    kd = _kd.KDTree(len(body.data.vertices))
    for i, v in enumerate(body.data.vertices): kd.insert(v.co, i)
    kd.balance(); raw = []
    for v in o.data.vertices:
        acc = {}
        for co, idx, dist in kd.find_n(v.co, n_neighbors):
            w = 1.0 / max(dist, 0.004) ** 2
            for g in body.data.vertices[idx].groups:
                name = body.vertex_groups[g.group].name
                if name == 'head': name = 'neck'
                if not keep_twist:
                    name = name.replace('upperarm_twist_', 'upperarm_').replace(
                        'lowerarm_twist_', 'lowerarm_').replace(
                        'thigh_twist_', 'thigh_').replace('calf_twist_', 'calf_')
                if name not in allowed: continue
                if v.co.x < -0.03 and name.endswith('_L'): continue
                if v.co.x > 0.03 and name.endswith('_R'): continue
                acc[name] = acc.get(name, 0.0) + w * g.weight
        if not acc: acc = {'spine02' if kind == 'sueter' else 'pelvis': 1.0}
        total = sum(acc.values())
        raw.append({k: w/total for k, w in acc.items()})
    adj = adjacency(o.data)
    for _ in range(smooth_iters):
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
        top = sorted(acc.items(), key=lambda x: -x[1])[:topk]
        total = sum(w for _, w in top)
        for name, w in top:
            if name not in created: created[name] = o.vertex_groups.new(name=name)
            created[name].add([v.index], w/total, 'REPLACE')
    return sorted(created)

def clearance_bump(o, kind):
    """Folga minima maior nas zonas de flexao (repouso)."""
    me = o.data; pos = [v.co.copy() for v in me.vertices]; moved = 0
    for i, p in enumerate(pos):
        region = region_of(kind, p, arm.data.bones)
        want = None
        if kind == 'sueter':
            if region in ('braco_superior', 'ombro') and p.z < 1.42 and abs(p.x) > 0.14:
                want = 0.020  # axila/raiz manga
            elif region == 'cotovelo':
                want = 0.019
            elif region == 'ombro':
                want = 0.020
        else:
            if region in ('gancho', 'quadril'):
                want = 0.022
            elif region == 'joelho':
                want = 0.021
            elif region == 'coxa' and p.z > 0.80:
                want = 0.022
        if want:
            d, loc, nrm = signed_dist(full_bvh, p)
            if d is not None and d < want:
                pos[i] = loc + nrm * want; moved += 1
    adj = adjacency(me)
    for _ in range(4):
        new = list(pos)
        for i, p in enumerate(pos):
            if adj[i]:
                avg = sum((pos[j] for j in adj[i]), Vector()) / len(adj[i])
                q = p.lerp(avg, 0.12)
                d, loc, nrm = signed_dist(full_bvh, q)
                if d is not None and d < 0.010:
                    q = loc + nrm * 0.010
                new[i] = q
        pos = new
    for v, p in zip(me.vertices, pos): v.co = p
    me.update()
    return moved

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
 'braco_abaixado_v71': ({'upperarm_L':(0,0,-68),'upperarm_R':(0,0,68),
                         'lowerarm_L':(10,0,0),'lowerarm_R':(10,0,0)}, (0,0,0)),
 'cotovelo': ({'lowerarm_L':(75,0,0),'lowerarm_R':(75,0,0)}, (0,0,0)),
 'joelho': ({'thigh_L':(40,0,0),'calf_L':(-75,0,0),'thigh_R':(15,0,0),
             'calf_R':(-30,0,0)}, (0,0,0)),
 'agachamento': ({'thigh_L':(48,0,0),'thigh_R':(48,0,0),'calf_L':(-72,0,0),
                  'calf_R':(-72,0,0),'spine03':(22,0,0),'spine02':(12,0,0),
                  'upperarm_L':(-30,0,-22),'upperarm_R':(-30,0,22)}, (0,-0.23,0)),
}
def make(src, variant):
    o = src.copy(); o.data = src.data.copy()
    o.name = 'CAND2_' + variant + '_' + src.name
    sc.collection.objects.link(o); o.hide_render = True
    return o
def set_stack(o, shrink_mode=None, subdiv=False):
    while o.modifiers: o.modifiers.remove(o.modifiers[0])
    am = o.modifiers.new('armature_roupa', 'ARMATURE'); am.object = arm
    if subdiv:
        ss = o.modifiers.new('densidade_simples', 'SUBSURF')
        ss.subdivision_type = 'SIMPLE'; ss.levels = 1; ss.render_levels = 1
    if shrink_mode:
        m = o.modifiers.new('colisao_pose_shrinkwrap', 'SHRINKWRAP')
        m.target = body; m.wrap_method = 'NEAREST_SURFACEPOINT'
        m.wrap_mode = shrink_mode; m.offset = 0.004
    so = o.modifiers.new('espessura_tecido', 'SOLIDIFY')
    so.thickness = THICKNESS; so.offset = 0.0
    so.use_even_offset = True; so.use_quality_normals = True
    o.modifiers.new('normais_ponderadas', 'WEIGHTED_NORMAL')

VARIANTS = [
    # nome, reparo, pesos(n,smooth,topk) ou None, bump, shrink, subdiv
    ('cava_so', True, None, False, None, False),
    ('cava_pesosW1', True, (1, 0, 6), False, None, False),
    ('cava_pesosW2', True, (6, 2, 6), False, None, False),
    ('cava_W2_bump', True, (6, 2, 6), True, None, False),
    ('cava_W2_bump_subdiv', True, (6, 2, 6), True, None, True),
    ('cava_W2_shrinkAbove', True, (6, 2, 6), False, 'ABOVE_SURFACE', False),
]
for name, reparo, pesos, bump, shrink, subdiv in VARIANTS:
    cands = []
    for src, kind in clothes:
        o = make(src, name)
        if reparo:
            if kind == 'sueter':
                info = repair_cava(o)
                print('REPARO', name, kind, info, 'opostas', opposed_count(o),
                      'asym', asym_root(o), flush=True)
            else:
                info = repair_local(o, [(-0.06,0.06,-0.12,0.08,0.78,0.94),
                                        (-0.20,-0.08,-0.08,0.06,0.14,0.30)])
                print('REPARO', name, kind, info, 'opostas', opposed_count(o), flush=True)
        if bump:
            print('BUMP', name, kind, clearance_bump(o, kind), flush=True)
        if pesos:
            weights_matched(o, kind, *pesos)
        set_stack(o, shrink, subdiv)
        cands.append((o, kind))
    for label, (pose, loc) in POSES.items():
        set_pose(pose, loc)
        for o, kind in cands:
            print('CAND2', name, label, kind, json.dumps(measure(o)), flush=True)
    if arm.animation_data: arm.animation_data.action = _saved_action
    for frame, label in ((30,'marcha_f30'), (60,'corrida_f60')):
        sc.frame_set(frame); bpy.context.view_layer.update()
        for o, kind in cands:
            print('CAND2', name, label, kind, json.dumps(measure(o)), flush=True)
    for o, kind in cands: bpy.data.objects.remove(o, do_unlink=True)
print('CANDIDATE_OK')
