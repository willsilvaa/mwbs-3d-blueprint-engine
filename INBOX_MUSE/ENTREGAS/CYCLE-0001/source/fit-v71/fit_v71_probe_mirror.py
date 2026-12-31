import bpy, json
from mathutils import kdtree, Vector
PC='<PC_HOME>/MWBS-VIDEO-STUDIO/01_PROJETOS/TREINAMENTO_3D_RODADA_01'
bpy.ops.wm.open_mainfile(filepath=PC+'/homem-human-v71-blueprint-fit.blend')
o=bpy.data.objects['GF_homem_roupa_sueter']; old=bpy.data.objects['GF_homem_roupa_sueter_v70_preservado']
kd=kdtree.KDTree(len(old.data.vertices))
for i,v in enumerate(old.data.vertices): kd.insert(v.co,i)
kd.balance()
rows=[]
for i,v in enumerate(old.data.vertices):
    if -0.36<v.co.x<-0.10 and 1.34<v.co.z<1.58:
        co,idx,d=kd.find(Vector((-v.co.x,v.co.y,v.co.z)))
        rows.append((round(d*1000,2),i,idx,[round(x,3) for x in v.co],[round(x,3) for x in old.data.vertices[idx].co],
                     [round(x,3) for x in o.data.vertices[i].co],[round(x,3) for x in o.data.vertices[idx].co]))
print('ESPELHO_OMBRO_R',json.dumps(sorted(rows,reverse=True)[:30]))
print('MIRROR_PROBE_OK')
