# Probe6: a regua (corpo avaliado c/ subsurf+displace) vs malha base.
import bpy, math, json, os, statistics
from collections import Counter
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
if arm.animation_data: arm.animation_data.action = None
import re as _re
for _m in _re.finditer(r"\ndef (opposed_count|eval_mesh|measure|weights_w2|set_stack|recalc|taubin_root)\b.*?(?=\ndef |\n# estrutura|\nPOSES =)", src4, _re.S):
    exec(_m.group(0))
for m in body.modifiers:
    info = {'name': m.name, 'type': m.type}
    for attr in ('levels','render_levels','subdivision_type','strength','midlevel',
                 'factor','iterations','bind_method','direction','texture_coords'):
        if hasattr(m, attr): info[attr] = getattr(m, attr)
    if getattr(m, 'texture', None): info['texture'] = m.texture.name
    print('BODY_MOD', json.dumps(info, default=str))
neutral_pose(arm)
# variantes do corpo: desligar modificadores progressivamente
def measure_vs(o, body_obj):
    bvs, btris = eval_mesh(body_obj)
    bbvh = BVHTree.FromPolygons([tuple(v) for v in bvs], btris)
    vs, tris = eval_mesh(o)
    ds = [signed_dist(bbvh, p)[0] for p in vs]
    gbvh = BVHTree.FromPolygons([tuple(v) for v in vs], tris)
    pairs = gbvh.overlap(bbvh)
    cents = [sum((vs[i] for i in tris[gi]), Vector())/3 for gi, bi in pairs]
    buckets = Counter((round(c.x/0.1), round(c.y/0.1), round(c.z/0.1)) for c in cents)
    return {'body_verts': len(bvs), 'min_mm': round(min(ds)*1000,2),
            'mediana_mm': round(statistics.median(ds)*1000,2),
            'dentro': sum(1 for d in ds if d < 0), 'overlaps': len(pairs),
            'clusters': buckets.most_common(6)}
sw = sweater.copy(); sw.data = sweater.data.copy(); sw.name = 'CAND6_sueter'
sc.collection.objects.link(sw); sw.hide_render = True
taubin_root(sw); weights_w2(sw, 'sueter'); set_stack(sw)
pa = pants.copy(); pa.data = pants.data.copy(); pa.name = 'CAND6_calca'
sc.collection.objects.link(pa); pa.hide_render = True
weights_w2(pa, 'calca'); set_stack(pa)
mods = list(body.modifiers)
print('NEUTRA corpo completo sueter', json.dumps(measure_vs(sw, body), default=str))
print('NEUTRA corpo completo calca', json.dumps(measure_vs(pa, body), default=str))
for m in mods:
    if m.type in ('SUBSURF','DISPLACE','CORRECTIVE_SMOOTH'):
        m.show_viewport = False; m.show_render = False
        bpy.context.view_layer.update()
        print('NEUTRA sem', m.name, 'sueter', json.dumps(measure_vs(sw, body), default=str), flush=True)
        print('NEUTRA sem', m.name, 'calca', json.dumps(measure_vs(pa, body), default=str), flush=True)
for m in mods:
    m.show_viewport = True; m.show_render = True
bpy.context.view_layer.update()
# vertices profundos do sueter W2 neutra: quem sao
bvs, btris = eval_mesh(body)
bbvh = BVHTree.FromPolygons([tuple(v) for v in bvs], btris)
vs, tris = eval_mesh(sw)
ds = sorted(((signed_dist(bbvh, p)[0], i, p) for i, p in enumerate(vs)), key=lambda t: t[0])
for d, i, p in ds[:10]:
    base_i = i % len(sw.data.vertices)
    v = sw.data.vertices[base_i]
    print('PROFUNDO', round(d*1000,1), 'eval_idx', i, 'base_idx', base_i,
          'pos', tuple(round(c,3) for c in p), 'rest', tuple(round(c,3) for c in v.co),
          'grupos', [(sw.vertex_groups[g.group].name, round(g.weight,2)) for g in v.groups])
# repouso sem pose (armature neutro absoluto)
for pb in arm.pose.bones:
    pb.rotation_mode = 'XYZ'; pb.rotation_euler = (0,0,0); pb.location = (0,0,0)
bpy.context.view_layer.update()
print('REPOUSO sueter v71-original', json.dumps(measure_vs(sweater, body), default=str))
print('REPOUSO sueter CAND6', json.dumps(measure_vs(sw, body), default=str))
print('REPOUSO calca CAND6', json.dumps(measure_vs(pa, body), default=str))
print('PROBE_OK')
