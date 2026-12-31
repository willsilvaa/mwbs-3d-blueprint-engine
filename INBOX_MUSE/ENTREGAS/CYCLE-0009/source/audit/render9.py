"""CYCLE-0009 evidence renders, separate fresh Mixar headless process. No save."""
import base64,hashlib,math,sys
from pathlib import Path
import bpy
from mathutils import Vector
MODE=sys.argv[sys.argv.index('--')+1]
PROJ=Path.home()/'MWBS-VIDEO-STUDIO'/'01_PROJETOS'/'TREINAMENTO_3D_RODADA_01'
SRC=PROJ/('homem-human-v72-blueprint-fit_CYCLE0008_TESTCOPY.blend' if MODE=='antes' else 'homem-human-v72-blueprint-fit_CYCLE0009_TESTCOPY.blend')
OUT=PROJ/'cycle0009_out'; OUT.mkdir(exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(SRC))
sc=bpy.context.scene; arm=bpy.data.objects['m_la01_skeleton']
body=bpy.data.objects['m_la01']; sueter=bpy.data.objects['GF_homem_roupa_sueter']; calca=bpy.data.objects['GF_homem_roupa_calca']
guide=bpy.data.objects.get('BODY_WIREFRAME_GUIDE')
if arm.animation_data: arm.animation_data.action=None
POSES={'repouso':{'upperarm_L':(0,0,-22),'upperarm_R':(0,0,22),'lowerarm_L':(8,0,0),'lowerarm_R':(8,0,0)},
'braco_elevado':{'upperarm_L':(0,0,80),'upperarm_R':(0,0,-80),'lowerarm_L':(8,0,0),'lowerarm_R':(8,0,0)},
'cotovelo_flexionado':{'upperarm_L':(0,0,-22),'upperarm_R':(0,0,22),'lowerarm_L':(105,0,0),'lowerarm_R':(105,0,0)},
'braco_abaixado':{'upperarm_L':(0,0,-58),'upperarm_R':(0,0,58),'lowerarm_L':(8,0,0),'lowerarm_R':(8,0,0)},
'joelho_flexionado':{'upperarm_L':(0,0,-22),'upperarm_R':(0,0,22),'lowerarm_L':(8,0,0),'lowerarm_R':(8,0,0),'thigh_L':(45,0,0),'calf_L':(-90,0,0)},
'agachamento':{'upperarm_L':(0,0,-22),'upperarm_R':(0,0,22),'lowerarm_L':(8,0,0),'lowerarm_R':(8,0,0),'thigh_L':(55,0,0),'thigh_R':(55,0,0),'calf_L':(-75,0,0),'calf_R':(-75,0,0),'spine03':(18,0,0)},
'neutro_T':{}}
def set_pose(name):
    for pb in arm.pose.bones:
        pb.rotation_mode='XYZ'; pb.rotation_euler=(0,0,0); pb.location=(0,0,0); pb.scale=(1,1,1)
    for bone,deg in POSES[name].items(): arm.pose.bones[bone].rotation_euler=tuple(math.radians(d) for d in deg)
    bpy.context.view_layer.update()
sc.render.engine='CYCLES'; sc.cycles.samples=8; sc.cycles.device='CPU'; sc.cycles.use_denoising=True
sc.render.image_settings.file_format='JPEG'; sc.render.image_settings.quality=90
world=sc.world or bpy.data.worlds.new('World'); sc.world=world; world.use_nodes=True
bg=world.node_tree.nodes.get('Background')
if bg: bg.inputs[0].default_value=(0.62,0.64,0.67,1); bg.inputs[1].default_value=0.6
sd=bpy.data.lights.new('R9_sun','SUN'); sd.energy=3.0
sun=bpy.data.objects.new('R9_sun',sd); sc.collection.objects.link(sun); sun.rotation_euler=(math.radians(50),0,math.radians(-30))
cd=bpy.data.cameras.new('R9_cam'); cam=bpy.data.objects.new('R9_cam',cd); sc.collection.objects.link(cam); sc.camera=cam; cd.type='ORTHO'
def render(name,pose,center,direction,ortho,res):
    set_pose(pose); loc=Vector(center)+Vector(direction)*4.0; cam.location=loc
    cam.rotation_euler=(Vector(center)-loc).to_track_quat('-Z','Y').to_euler()
    cam.data.ortho_scale=ortho; sc.render.resolution_x,sc.render.resolution_y=res; sc.render.resolution_percentage=100
    path=OUT/f'{name}.jpg'; sc.render.filepath=str(path); bpy.ops.render.render(write_still=True)
    (OUT/f'{name}.jpg.b64.txt').write_text(base64.b64encode(path.read_bytes()).decode())
    print('RENDER9',name,path.stat().st_size,hashlib.sha256(path.read_bytes()).hexdigest(),flush=True)
def show(names):
    for o in sc.objects: o.hide_render=o.name not in names
if MODE in ('antes','depois'):
    show({body.name,sueter.name,calca.name})
    views=[('01-repouso-frontal','repouso',(0,0,0.92),(0,-1,0),2.05,(480,640)),
      ('02-braco-elevado-frontal','braco_elevado',(0,0,1.0),(0,-1,0),2.3,(480,640)),
      ('03-cotovelo-frontal','cotovelo_flexionado',(0,0,0.92),(0,-1,0),2.05,(480,640)),
      ('04-braco-abaixado-frontal','braco_abaixado',(0,0,0.92),(0,-1,0),2.05,(480,640)),
      ('05-joelho-lateral','joelho_flexionado',(0,0,0.88),(1,0,0),2.05,(480,640)),
      ('06-agachamento-lateral','agachamento',(0,0,0.88),(1,0,0),2.05,(480,640)),
      ('close-axila-abaixado','braco_abaixado',(0.20,0,1.34),(0.3,-1,0.05),0.45,(960,720)),
      ('close-axila-esquerda-abaixado','braco_abaixado',(-0.20,0,1.34),(-0.3,-1,0.05),0.45,(960,720)),
      ('close-cava-elevado','braco_elevado',(0.24,0,1.45),(0.4,-1,0.15),0.6,(960,720))]
    for v,pose,c,d,o,r in views: render(f'cycle0009-{MODE}-{v}',pose,c,d,o,r)
elif MODE in ('guia','guia2'):
    # full guide mesh, neutral material emission, ortho front/side/back + overlay with body (T pose)
    mat=bpy.data.materials.new('R9_guia'); mat.use_nodes=True
    nt=mat.node_tree; nt.nodes.clear()
    em=nt.nodes.new('ShaderNodeEmission'); em.inputs[0].default_value=(0.25,0.5,0.95,1); em.inputs[1].default_value=0.85
    out=nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(em.outputs[0],out.inputs[0])
    guide.data.materials.clear(); guide.data.materials.append(mat)
    show({guide.name})
    if MODE=='guia2':
        show({guide.name,body.name}); render('cycle0009-guia-overlay-corpo-frontal','neutro_T',(0,0,0.92),(0,-1,0),2.05,(720,960))
        show({body.name}); render('cycle0009-corpo-so-frontal','neutro_T',(0,0,0.92),(0,-1,0),2.05,(720,960))
        print('RENDER9_DONE',MODE,flush=True); sys.exit(0)
    render('cycle0009-guia-malha-frontal','neutro_T',(0,0,0.92),(0,-1,0),2.05,(720,960))
    render('cycle0009-guia-malha-lateral','neutro_T',(0,0,0.92),(1,0,0),2.05,(720,960))
    render('cycle0009-guia-malha-costas','neutro_T',(0,0,0.92),(0,1,0),2.05,(720,960))
    show({guide.name,body.name})
    render('cycle0009-guia-overlay-corpo-frontal','neutro_T',(0,0,0.92),(0,-1,0),2.05,(720,960))
    show({body.name})
    render('cycle0009-corpo-so-frontal','neutro_T',(0,0,0.92),(0,-1,0),2.05,(720,960))
print('RENDER9_DONE',MODE,flush=True)
