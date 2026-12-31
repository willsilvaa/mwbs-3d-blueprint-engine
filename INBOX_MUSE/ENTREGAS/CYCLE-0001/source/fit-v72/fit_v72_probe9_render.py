# Probe9: render close cava + detalhe dos tris em overlap (neutra).
import bpy, math, json, os, statistics
from collections import Counter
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
if arm.animation_data: arm.animation_data.action = None
import re as _re
for _m in _re.finditer(r"\ndef (opposed_count|eval_mesh|measure|set_stack|recalc|taubin_root|weights_w2|subdivide_transition|fair_project_cava)\b.*?(?=\ndef |\n# estrutura|\nPOSES =|\nVARIANTS)", src7, _re.S):
    exec(_m.group(0))
neutral_pose(arm)
bvs, btris = eval_mesh(body)
bbvh = BVHTree.FromPolygons([tuple(v) for v in bvs], btris)
vs, tris = eval_mesh(sweater)
gbvh = BVHTree.FromPolygons([tuple(v) for v in vs], tris)
pairs = gbvh.overlap(bbvh)
print('OVERLAP neutra v71 pares', len(pairs))
gcount = Counter(gi for gi, bi in pairs)
for gi, n in gcount.most_common(15):
    tri = tris[gi]
    c = sum((vs[i] for i in tri), Vector())/3
    ds = [signed_dist(bbvh, vs[i])[0]*1000 for i in tri]
    print('TRI_OVERLAP', gi, 'pares', n, 'centro', tuple(round(v,3) for v in c),
          'dist_verts_mm', [round(d,1) for d in ds],
          'verts_pos', [tuple(round(v,3) for v in vs[i]) for i in tri])
# render close ombro direito (x negativo) frente e cima
sc.render.engine = 'CYCLES'; sc.cycles.samples = 16; sc.cycles.device = 'CPU'
sc.render.resolution_x = 640; sc.render.resolution_y = 640
sc.render.resolution_percentage = 100
sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 90
cam_data = bpy.data.cameras.get('CamBlueprint'); cam = bpy.data.objects.get('CamBlueprint')
sc.camera = cam; cam_data.type = 'ORTHO'; cam_data.ortho_scale = 0.55
CENTER = Vector((-0.20, 0, 1.42))
for name, loc in [('probe9-cava-frente', Vector((-0.20,-3,1.42))),
                  ('probe9-cava-cima', Vector((-0.20,-0.6,4.2))),
                  ('probe9-cava-lado', Vector((-3.2,0,1.42))),
                  ('probe9-cava-3d', Vector((-1.6,-1.6,2.2)))]:
    for o in sc.objects:
        o.hide_render = o.name not in ('m_la01','GF_homem_roupa_sueter','FIT_sun')
    cam.location = loc
    cam.rotation_euler = (CENTER-loc).to_track_quat('-Z','Y').to_euler()
    bpy.context.view_layer.update()
    sc.render.filepath = f'{OUT}/{name}.jpg'
    bpy.ops.render.render(write_still=True)
    print('RENDER', name)
# corpo translucido + sueter solido
orig = [s.material for s in body.material_slots]
for s in body.material_slots:
    s.material = mat('FIT_corpo_translucido', (0.85,0.3,0.2), alpha=0.35)
for name, loc in [('probe9-cava-translucido-frente', Vector((-0.20,-3,1.42))),
                  ('probe9-cava-translucido-cima', Vector((-0.20,-0.6,4.2)))]:
    cam.location = loc
    cam.rotation_euler = (CENTER-loc).to_track_quat('-Z','Y').to_euler()
    bpy.context.view_layer.update()
    sc.render.filepath = f'{OUT}/{name}.jpg'
    bpy.ops.render.render(write_still=True)
    print('RENDER', name)
print('PROBE_OK')
