# Probe11: render comparativo das variantes de cava (neutra, close).
import bpy, math, json, os, statistics
PC = '<PC_HOME>/MWBS-VIDEO-STUDIO/01_PROJETOS/TREINAMENTO_3D_RODADA_01'
exec(open(PC + '/fit_v72_common.py').read())
src_all = (open(PC + '/fit_v72_probe4.py').read() +
           open(PC + '/fit_v72_probe7.py').read() +
           open(PC + '/fit_v72_probe10.py').read())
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
for _m in _re.finditer(r"\ndef (opposed_count|eval_mesh|measure|set_stack|recalc|taubin_root|weights_w2|subdivide_transition|fair_project_cava|rebuild_cava)\b.*?(?=\ndef |\n# estrutura|\nPOSES =|\nVARIANTS|\nfor name, mid)", src_all, _re.S):
    exec(_m.group(0))
for pb in arm.pose.bones:
    pb.rotation_mode = 'XYZ'; pb.rotation_euler = (0,0,0); pb.location = (0,0,0)
bpy.context.view_layer.update()
_bvs, _btris = eval_mesh(body)
EVAL_BVH = BVHTree.FromPolygons([tuple(v) for v in _bvs], _btris)
neutral_pose(arm)
sc.render.engine = 'CYCLES'; sc.cycles.samples = 12; sc.cycles.device = 'CPU'
sc.render.resolution_x = 560; sc.render.resolution_y = 560
sc.render.resolution_percentage = 100
sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 88
cam_data = bpy.data.cameras.get('CamBlueprint'); cam = bpy.data.objects.get('CamBlueprint')
sc.camera = cam; cam_data.type = 'ORTHO'; cam_data.ortho_scale = 0.62
def render_close(name, obj, center_x):
    for o in sc.objects:
        o.hide_render = o.name not in ('m_la01', obj.name, 'FIT_sun')
    CENTER = Vector((center_x, 0, 1.40))
    for view, loc in [('frente', Vector((center_x,-3,1.40))),
                      ('3d', Vector((center_x*2.2,-1.7,2.1)))]:
        cam.location = loc
        cam.rotation_euler = (CENTER-loc).to_track_quat('-Z','Y').to_euler()
        bpy.context.view_layer.update()
        sc.render.filepath = f'{OUT}/{name}-{view}.jpg'
        bpy.ops.render.render(write_still=True)
        print('RENDER', name, view, flush=True)
VARIANTS = [
    ('v71orig', lambda o: None),
    ('taubin', lambda o: taubin_root(o)),
    ('sub1fair', lambda o: (subdivide_transition(o,1), fair_project_cava(o))),
    ('ponte2', lambda o: rebuild_cava(o, 896, 20, 2, 0.014)),
]
for name, fn in VARIANTS:
    o = sweater.copy(); o.data = sweater.data.copy(); o.name = 'CAND11_' + name
    sc.collection.objects.link(o)
    fn(o)
    if name != 'v71orig':
        weights_w2(o, 'sueter', map_twist=True); set_stack(o)
    render_close('probe11-' + name + '-dir', o, -0.20)
    if name == 'v71orig':
        render_close('probe11-' + name + '-esq', o, 0.20)
    bpy.data.objects.remove(o, do_unlink=True)
print('PROBE_OK')
