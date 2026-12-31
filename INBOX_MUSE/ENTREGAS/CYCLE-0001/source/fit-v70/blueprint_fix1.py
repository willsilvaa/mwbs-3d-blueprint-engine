import bpy, math
from mathutils import Vector
PC='<PC_HOME>/MWBS-VIDEO-STUDIO/01_PROJETOS/TREINAMENTO_3D_RODADA_01'
OUT=PC+'/blueprint-v70'
bpy.ops.wm.open_mainfile(filepath=PC+'/homem-human-v70-blueprint.blend')
sc=bpy.context.scene; sc.frame_set(156)
body=bpy.data.objects['m_la01']; arm=bpy.data.objects['m_la01_skeleton']
clothes=[bpy.data.objects['GF_homem_roupa_sueter'],bpy.data.objects['GF_homem_roupa_calca']]
bp=[o for o in sc.objects if o.name.startswith('BP_wire_') or o.name.startswith('BP_costura_')]
rig=[o for o in sc.objects if o.name.startswith('BP_bone_')]
# arestas mais legiveis (ainda arestas reais) + superficie media + luz de tras
for o in bp:
    for m in o.modifiers:
        if m.type=='WIREFRAME': m.thickness=0.0015 if 'wire' in o.name else 0.0022
for name,color in [('BP_superficie_clara',(0.58,0.60,0.63)),('BP_aresta_topologica',(0.01,0.02,0.07))]:
    m=bpy.data.materials[name]; bs=[n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED'][0]
    bs.inputs['Base Color'].default_value=(*color,1)
if 'BP_sun_back' not in bpy.data.objects:
    sd=bpy.data.lights.new('BP_sun_back','SUN'); sd.energy=1.2
    so=bpy.data.objects.new('BP_sun_back',sd); sc.collection.objects.link(so)
    so.rotation_euler=(math.radians(50),0,math.radians(150))
sc.render.engine='CYCLES'; sc.cycles.samples=12; sc.cycles.device='CPU'; sc.cycles.use_denoising=True
sc.render.resolution_x=520; sc.render.resolution_y=680; sc.render.resolution_percentage=100
sc.render.image_settings.file_format='JPEG'; sc.render.image_settings.quality=90
sc.view_settings.view_transform='AgX'
cam=bpy.data.objects['CamBlueprint']; sc.camera=cam; cam.data.type='ORTHO'; cam.data.ortho_scale=2.02
CENTER=Vector((0,0,0.92))
VIEWS={'frente':Vector((0,-4,0.92)),'lateral':Vector((4,0,0.92)),'traseira':Vector((0,4,0.92))}
def render(name,view):
    loc=VIEWS[view]; cam.location=loc
    cam.rotation_euler=(CENTER-loc).to_track_quat('-Z','Y').to_euler()
    bpy.context.view_layer.update(); sc.render.filepath=f'{OUT}/{name}.jpg'
    bpy.ops.render.render(write_still=True); print('PAINEL',name,flush=True)
shoes=[bpy.data.objects[n] for n in ('tenis_L','tenis_R','sola_L','sola_R') if n in bpy.data.objects]
# B: rig visivel sem corpo opaco por cima
for o in clothes+bp+shoes+[bpy.data.objects['Scalp'],bpy.data.objects['Head_Hair'],body]: o.hide_render=True
for o in rig:
    o.hide_render=False; o.scale=(1.6,1.6,1.0)
render('B-rig','frente')
for o in rig: o.hide_render=True
body.hide_render=False
for o in bp+shoes: o.hide_render=False
render('D-wireframe-frontal','frente'); render('E-wireframe-lateral','lateral'); render('F-wireframe-traseiro','traseira')
for o in bp: o.hide_render=True
for o in clothes+[bpy.data.objects['Scalp'],bpy.data.objects['Head_Hair']]: o.hide_render=False
bpy.ops.wm.save_as_mainfile(filepath=PC+'/homem-human-v70-blueprint.blend')
print('FIX1_OK')
