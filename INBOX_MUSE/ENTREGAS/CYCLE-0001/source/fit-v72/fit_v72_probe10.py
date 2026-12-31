# Probe10: reconstruir ponte cava (apagar faces dobradas, re-bridge
# com aneis intermediarios projetados na folga).
import bpy, math, json, os, statistics
PC = '<PC_HOME>/MWBS-VIDEO-STUDIO/01_PROJETOS/TREINAMENTO_3D_RODADA_01'
exec(open(PC + '/fit_v72_common.py').read())
src7 = open(PC + '/fit_v72_probe4.py').read() + open(PC + '/fit_v72_probe7.py').read()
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
for _m in _re.finditer(r"\ndef (opposed_count|eval_mesh|measure|set_stack|recalc|taubin_root|weights_w2|subdivide_transition|fair_project_cava)\b.*?(?=\ndef |\n# estrutura|\nPOSES =|\nVARIANTS)", src7, _re.S):
    exec(_m.group(0))

# BVH do corpo avaliado em repouso (pele real com subsurf+displace)
for pb in arm.pose.bones:
    pb.rotation_mode = 'XYZ'; pb.rotation_euler = (0,0,0); pb.location = (0,0,0)
bpy.context.view_layer.update()
_bvs, _btris = eval_mesh(body)
EVAL_BVH = BVHTree.FromPolygons([tuple(v) for v in _bvs], _btris)
print('EVAL_BVH verts', len(_bvs))

def rebuild_cava(o, ring_start, ring_n=20, mid_rings=2, clearance=0.014):
    import bmesh
    me = o.data
    ring = list(range(ring_start, ring_start + ring_n))
    ring_set = set(ring)
    adj = adjacency(me)
    # correspondencia anel -> vertice do torso (vizinho fora da manga)
    torso_of = {}
    for i in ring:
        cands = [j for j in adj[i] if j not in ring_set and j < ring_start - 100]
        if cands:
            torso_of[i] = min(cands, key=lambda j: (me.vertices[j].co - me.vertices[i].co).length)
    print('CAVA correspondencias', len(torso_of), 'de', ring_n,
          'torso', [torso_of.get(i) for i in ring])
    bm = bmesh.new(); bm.from_mesh(me)
    bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table()
    uv_layer = bm.loops.layers.uv.active
    def vert_uv(bv):
        for loop in bv.link_loops:
            return loop[uv_layer].uv.copy()
        return None
    bridge_faces = [f for f in bm.faces
                    if any(v.index in ring_set for v in f.verts)
                    and any(v.index in set(torso_of.values()) for v in f.verts)]
    mat_idx = bridge_faces[0].material_index if bridge_faces else 0
    print('CAVA faces ponte apagadas', len(bridge_faces), 'mat', mat_idx)
    # guardar posicoes/uv antes de apagar
    ring_pos = {i: bm.verts[i].co.copy() for i in ring}
    torso_pos = {i: bm.verts[torso_of[i]].co.copy() for i in ring if i in torso_of}
    ring_uv = {i: vert_uv(bm.verts[i]) for i in ring}
    torso_uv = {i: vert_uv(bm.verts[torso_of[i]]) for i in ring if i in torso_of}
    ring_bv = {i: bm.verts[i] for i in ring}
    torso_bv = {i: bm.verts[torso_of[i]] for i in ring}
    bmesh.ops.delete(bm, geom=bridge_faces, context='FACES_ONLY')
    bm.verts.ensure_lookup_table()
    # aneis intermediarios
    layers = []  # lista de listas de BMVert por camada (torso, mids..., anel)
    layers.append([torso_bv[i] for i in ring])
    for m in range(1, mid_rings + 1):
        t = m / (mid_rings + 1)
        layer = []
        for i in ring:
            p = torso_pos[i].lerp(ring_pos[i], t)
            d, loc, nrm = signed_dist(EVAL_BVH, p)
            if d is not None and d < clearance:
                p = loc + nrm * clearance
            bv = bm.verts.new(p)
            layer.append(bv)
        layers.append(layer)
    layers.append([ring_bv[i] for i in ring])
    # faces quad entre camadas, winding pela normal radial
    axis_c = sum(ring_pos.values(), Vector()) / len(ring_pos)
    new_faces = []
    for li in range(len(layers) - 1):
        A, B = layers[li], layers[li + 1]
        for k in range(ring_n):
            k2 = (k + 1) % ring_n
            quad = [A[k], A[k2], B[k2], B[k]]
            try:
                f = bm.faces.new(quad)
            except ValueError:
                f = bm.faces.new(list(reversed(quad)))
            # orientar p/ fora (normal afastando do centro do anel)
            radial = f.calc_center_median() - axis_c
            if f.normal.dot(radial) < 0:
                f.normal_flip()
            f.material_index = mat_idx
            new_faces.append(f)
    # UVs dos novos vertices por interpolacao
    if uv_layer:
        for li in range(1, len(layers) - 1):
            t = li / (len(layers) - 1)
            for k, i in enumerate(ring):
                if ring_uv.get(i) is not None and torso_uv.get(i) is not None:
                    uv = torso_uv[i].lerp(ring_uv[i], t)
                    for loop in layers[li][k].link_loops:
                        loop[uv_layer].uv = uv
    bm.to_mesh(me); bm.free(); me.update()
    recalc(o)
    return {'ponte_apagadas': len(bridge_faces), 'faces_novas': len(new_faces)}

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
for name, mid, clr in [('ponte2', 2, 0.014), ('ponte3', 3, 0.016), ('ponte2_clr20', 2, 0.020)]:
    o = sweater.copy(); o.data = sweater.data.copy(); o.name = 'CAND10_' + name
    sc.collection.objects.link(o); o.hide_render = True
    print('CAND10', name, rebuild_cava(o, 896, 20, mid, clr))
    weights_w2(o, 'sueter', map_twist=True); set_stack(o)
    print('CAND10', name, 'verts', len(o.data.vertices), 'faces', len(o.data.polygons),
          'opostas', opposed_count(o), 'topo', topology_stats(o), flush=True)
    for label, (pose, loc) in POSES.items():
        set_pose(pose, loc)
        print('CAND10', name, label, json.dumps(measure(o)), flush=True)
    if arm.animation_data: arm.animation_data.action = _saved_action
    for frame, label in ((30,'marcha_f30'), (60,'corrida_f60')):
        sc.frame_set(frame); bpy.context.view_layer.update()
        print('CAND10', name, label, json.dumps(measure(o)), flush=True)
    bpy.data.objects.remove(o, do_unlink=True)
print('PROBE_OK')
