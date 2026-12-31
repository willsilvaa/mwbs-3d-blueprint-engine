# Probe4: reconstrucao procedural dos aneis da cava/manga direita.
import bpy, math, json, os, statistics
PC = '<PC_HOME>/MWBS-VIDEO-STUDIO/01_PROJETOS/TREINAMENTO_3D_RODADA_01'
exec(open(PC + '/fit_v72_common.py').read())
exec(open(PC + '/fit_v72_candidates.py').read().split("VARIANTS = [")[0].split(
    "bvhs, full_bvh = body_region_bvhs(body)")[1].join(
    ["bvhs, full_bvh = body_region_bvhs(body)\n", ""]) if False else "")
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
def set_pose(pose, loc=(0,0,0)):
    if arm.animation_data: arm.animation_data.action = None
    neutral_pose(arm)
    for name, e in pose.items():
        if name in arm.pose.bones:
            arm.pose.bones[name].rotation_euler = tuple(math.radians(v) for v in e)
    if 'pelvis' in arm.pose.bones: arm.pose.bones['pelvis'].location = loc
    bpy.context.view_layer.update()
def weights_w2(o, kind):
    # mesma receita W2 do candidates (KDTree 6, smooth 2, top6, twist)
    allowed = SWEATER_GROUPS if kind == 'sueter' else PANTS_GROUPS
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
                if name not in allowed: continue
                if v.co.x < -0.03 and name.endswith('_L'): continue
                if v.co.x > 0.03 and name.endswith('_R'): continue
                acc[name] = acc.get(name, 0.0) + w * g.weight
        if not acc: acc = {'spine02': 1.0}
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

# estrutura dos aneis das mangas (indices)
me = sweater.data
for label, start, rings, per in [('manga_R', 896, 10, 20), ('manga_L?', 648, 10, 20)]:
    for r in range(rings):
        idx = list(range(start + r*per, start + (r+1)*per))
        if idx[-1] >= len(me.vertices): break
        pts = [me.vertices[i].co for i in idx]
        c = sum(pts, Vector()) / len(pts)
        rad = [ (p-c).length for p in pts]
        print('ANEL', label, r, 'centro', tuple(round(v,3) for v in c),
              'raio_med_mm', round(statistics.median(rad)*1000,1),
              'raio_min', round(min(rad)*1000,1), 'raio_max', round(max(rad)*1000,1))
adj = adjacency(me)
torso_link = sorted({j for i in range(896, 916) for j in adj[i] if j < 648})
print('CAVA torso verts ligados ao anel0_R', torso_link)
for i in torso_link:
    print(' TORSO', i, tuple(round(v,3) for v in me.vertices[i].co))
left_link = sorted({j for i in range(648, 668) for j in adj[i] if j < 648})
print('CAVA_L torso verts', left_link)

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

def rebuild_rings(o, blend_rings=(1.0,1.0,1.0,0.8,0.5,0.25)):
    """Aneis da manga direita recolocados no eixo do braco: centro e
    raio suavizados por anel, angulo de cada vertice preservado do
    anel saudavel de referencia (anel 7)."""
    me = o.data; pos = [v.co.copy() for v in me.vertices]
    S = arm.data.bones['upperarm_R'].head_local.copy()
    E = arm.data.bones['lowerarm_R'].head_local.copy()
    A = (E - S).normalized()
    U = Vector((0,1,0)).cross(A).normalized()
    V = A.cross(U).normalized()
    rings = [list(range(896+r*20, 896+(r+1)*20)) for r in range(10)]
    centers = [sum((pos[i] for i in ring), Vector())/20 for ring in rings]
    # referencia angular: anel 7
    ref = rings[7]; rc = centers[7]
    angles = []
    for i in ref:
        d = pos[i] - rc
        angles.append(math.atan2(d.dot(V), d.dot(U)))
    # centros-alvo: projecao no eixo + deslocamento lateral suavizado
    ts = [(c-S).dot(A) for c in centers]
    lats = [c - (S + A*t) for c, t in zip(centers, ts)]
    radii = []
    for ring, c in zip(rings, centers):
        radii.append(statistics.median([(pos[i]-c).length for i in ring]))
    # suavizar t (monotono), lat, raio nos aneis 0-5 ancorando 6-9
    for _ in range(30):
        for r in range(6):
            lo = ts[r-1] if r > 0 else ts[r] - (ts[1]-ts[0])
            ts[r] = ts[r]*0.5 + (lo + ts[r+1])*0.25
            lats[r] = lats[r]*0.5 + ((lats[r-1] if r>0 else lats[r]) + lats[r+1])*0.25
            radii[r] = radii[r]*0.5 + ((radii[r-1] if r>0 else radii[r]) + radii[r+1])*0.25
    for r, blend in enumerate(blend_rings):
        c = S + A*ts[r] + lats[r]
        for k, i in enumerate(rings[r]):
            target = c + (U*math.cos(angles[k]) + V*math.sin(angles[k])) * radii[r]
            p = pos[i].lerp(target, blend)
            d, loc, nrm = signed_dist(full_bvh, p)
            if d is not None and d < 0.012:
                p = loc + nrm * 0.012
            pos[i] = p
    for v, p in zip(me.vertices, pos): v.co = p
    me.update(); recalc(o)
    return {'ts': [round(t,3) for t in ts], 'raios_mm': [round(r*1000,1) for r in radii]}

POSES = {'neutra': ({}, (0,0,0)),
         'braco_elevado_real': ({'upperarm_L':(0,0,68),'upperarm_R':(0,0,-68),
                                 'lowerarm_L':(10,0,0),'lowerarm_R':(10,0,0)}, (0,0,0)),
         'cotovelo': ({'lowerarm_L':(75,0,0),'lowerarm_R':(75,0,0)}, (0,0,0))}
for name, fn in [('taubin', lambda o: taubin_root(o)),
                 ('aneis', lambda o: print('ANEIS_INFO', rebuild_rings(o))),
                 ('aneis_taubin', lambda o: (rebuild_rings(o), taubin_root(o, 40))),
                 ('taubin_aneis', lambda o: (taubin_root(o, 60), rebuild_rings(o)))]:
    o = sweater.copy(); o.data = sweater.data.copy(); o.name = 'CAND4_' + name
    sc.collection.objects.link(o); o.hide_render = True
    fn(o); weights_w2(o, 'sueter'); set_stack(o)
    print('CAND4', name, 'opostas', opposed_count(o), flush=True)
    for label, (pose, loc) in POSES.items():
        set_pose(pose, loc)
        print('CAND4', name, label, json.dumps(measure(o)), flush=True)
    bpy.data.objects.remove(o, do_unlink=True)
print('PROBE_OK')
