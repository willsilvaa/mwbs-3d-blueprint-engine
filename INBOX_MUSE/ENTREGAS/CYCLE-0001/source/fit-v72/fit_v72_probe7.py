# Probe7: subdividir faces da transicao cava + projetar folga; pesos
# W2 com twist mapeado p/ osso principal (sueter).
import bpy, math, json, os, statistics
PC = '<PC_HOME>/MWBS-VIDEO-STUDIO/01_PROJETOS/TREINAMENTO_3D_RODADA_01'
exec(open(PC + '/fit_v72_common.py').read())
src4 = open(PC + '/fit_v72_probe4.py').read()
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
for _m in _re.finditer(r"\ndef (opposed_count|eval_mesh|measure|set_stack|recalc|taubin_root)\b.*?(?=\ndef |\n# estrutura|\nPOSES =)", src4, _re.S):
    exec(_m.group(0))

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
 'agachamento': ({'thigh_L':(48,0,0),'thigh_R':(48,0,0),'calf_L':(-72,0,0),
                  'calf_R':(-72,0,0),'spine03':(22,0,0),'spine02':(12,0,0),
                  'upperarm_L':(-30,0,-22),'upperarm_R':(-30,0,22)}, (0,-0.23,0)),
}
VARIANTS = [
    ('W2twist', lambda o: None),
    ('sub1_fair', lambda o: (subdivide_transition(o,1), fair_project_cava(o))),
    ('sub2_fair', lambda o: (subdivide_transition(o,2), fair_project_cava(o))),
    ('sub1_fair_taubin', lambda o: (subdivide_transition(o,1), fair_project_cava(o), taubin_root(o,40))),
]
for name, fn in VARIANTS:
    o = sweater.copy(); o.data = sweater.data.copy(); o.name = 'CAND7_' + name
    sc.collection.objects.link(o); o.hide_render = True
    fn(o); weights_w2(o, 'sueter', map_twist=True); set_stack(o)
    print('CAND7', name, 'verts', len(o.data.vertices), 'faces', len(o.data.polygons),
          'opostas', opposed_count(o), flush=True)
    for label, (pose, loc) in POSES.items():
        set_pose(pose, loc)
        print('CAND7', name, label, json.dumps(measure(o)), flush=True)
    if arm.animation_data: arm.animation_data.action = _saved_action
    for frame, label in ((30,'marcha_f30'), (60,'corrida_f60')):
        sc.frame_set(frame); bpy.context.view_layer.update()
        print('CAND7', name, label, json.dumps(measure(o)), flush=True)
    bpy.data.objects.remove(o, do_unlink=True)
print('PROBE_OK')
