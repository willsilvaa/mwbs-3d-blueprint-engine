import bpy, json
PC='<PC_HOME>/MWBS-VIDEO-STUDIO/01_PROJETOS/TREINAMENTO_3D_RODADA_01'
bpy.ops.wm.open_mainfile(filepath=PC+'/homem-human-v71-blueprint-fit.blend')
o=bpy.data.objects['GF_homem_roupa_sueter']; old=bpy.data.objects['GF_homem_roupa_sueter_v70_preservado']
rows=[]
for i,(v,ov) in enumerate(zip(o.data.vertices,old.data.vertices)):
    if -0.36<v.co.x<-0.14 and 1.34<v.co.z<1.58:
        rows.append((round((v.co-ov.co).length*1000,1),i,[round(x,3) for x in v.co],[round(x,3) for x in ov.co]))
print('DESLOCAMENTOS_OMBRO_R',json.dumps(sorted(rows,reverse=True)[:25]))
faces=[]
for p in o.data.polygons:
    c=p.center
    if -0.36<c.x<-0.14 and 1.34<c.z<1.58:
        faces.append((round(p.area*1e6,1),p.index,[round(x,3) for x in c],list(p.vertices)))
print('FACES_OMBRO_R',json.dumps(sorted(faces,reverse=True)[:25]))
print('SPIKE_PROBE_OK')
