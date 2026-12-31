import bpy, json
PC='<PC_HOME>/MWBS-VIDEO-STUDIO/01_PROJETOS/TREINAMENTO_3D_RODADA_01'
bpy.ops.wm.open_mainfile(filepath=PC+'/homem-human-v69-kit-movimento.blend')
sc=bpy.context.scene
print('SCENE',sc.name,'frame',sc.frame_current,sc.frame_start,sc.frame_end)
for o in sc.objects:
    e=''
    if o.type=='MESH': e=f"v={len(o.data.vertices)} f={len(o.data.polygons)} mods={[(m.name,m.type) for m in o.modifiers]} parent={o.parent.name if o.parent else None}"
    if o.type=='CURVE': e=f"splines={len(o.data.splines)} bevel={o.data.bevel_depth} parent={o.parent.name if o.parent else None}"
    print('OBJ',o.name,o.type,'hide',o.hide_render,e)
print('OPS_GF', [x for x in dir(bpy.ops.garment_forge)] if hasattr(bpy.ops,'garment_forge') else 'SEM')
