import bpy,json
PC='<PC_HOME>/MWBS-VIDEO-STUDIO/01_PROJETOS/TREINAMENTO_3D_RODADA_01'
bpy.ops.wm.open_mainfile(filepath=PC+'/homem-human-v71-blueprint-fit.blend')
o=bpy.data.objects['GF_homem_roupa_sueter']; old=bpy.data.objects['GF_homem_roupa_sueter_v70_preservado']
for start in range(720,1096,20):
    pts=[o.data.vertices[i].co for i in range(start,min(start+20,1096))]
    c=[round(sum(p[k] for p in pts)/len(pts),3) for k in range(3)]
    print('ANEL',start,c,'x',round(min(p.x for p in pts),3),round(max(p.x for p in pts),3),'z',round(min(p.z for p in pts),3),round(max(p.z for p in pts),3))
print('VERTS_896_955',json.dumps([[i,[round(x,3) for x in o.data.vertices[i].co]] for i in range(896,956)]))
print('RINGS_OK')
