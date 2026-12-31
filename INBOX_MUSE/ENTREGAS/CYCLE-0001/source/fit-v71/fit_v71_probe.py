# Auditoria v70 (somente leitura): geometria, rig, pesos, distancias.
import bpy, json, os, statistics
from mathutils import Vector
from mathutils.bvhtree import BVHTree
PC='<PC_HOME>/MWBS-VIDEO-STUDIO/01_PROJETOS/TREINAMENTO_3D_RODADA_01'
OUT=PC+'/blueprint-fit-v71'; os.makedirs(OUT,exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=PC+'/homem-human-v70-blueprint.blend')
sc=bpy.context.scene
body=bpy.data.objects['m_la01']; arm=bpy.data.objects['m_la01_skeleton']
clothes=[bpy.data.objects['GF_homem_roupa_sueter'],bpy.data.objects['GF_homem_roupa_calca']]
for o in sc.objects:
    if o.type=='MESH':
        for ps in o.particle_systems:
            try: ps.use_hair_dynamics=False
            except Exception: pass

def mods(o):
    r=[]
    for m in o.modifiers:
        d={'name':m.name,'type':m.type,'show_render':m.show_render}
        for k in ('thickness','offset','object','use_even_offset','use_quality_normals'):
            if hasattr(m,k):
                v=getattr(m,k); d[k]=v.name if hasattr(v,'name') else v
        r.append(d)
    return r
def groups(o):
    counts={}
    for v in o.data.vertices:
        for g in v.groups:
            n=o.vertex_groups[g.group].name
            counts[n]=counts.get(n,0)+1
    return counts
def bbox(pts):
    return {'min':[round(min(p[i] for p in pts),4) for i in range(3)],
            'max':[round(max(p[i] for p in pts),4) for i in range(3)]}
def stats(ds):
    if not ds: return None
    ds=sorted(ds)
    return {'n':len(ds),'min_mm':round(ds[0]*1000,2),'p10_mm':round(ds[len(ds)//10]*1000,2),
            'media_mm':round(statistics.mean(ds)*1000,2),'mediana_mm':round(statistics.median(ds)*1000,2),
            'p90_mm':round(ds[int(len(ds)*0.9)]*1000,2),'max_mm':round(ds[-1]*1000,2),
            'dentro':sum(1 for d in ds if d<0)}
def bvh_of(verts,polys):
    return BVHTree.FromPolygons([tuple(v) for v in verts],[tuple(p) for p in polys])
def signed(bvh,p):
    loc,nrm,idx,d=bvh.find_nearest(p)
    if loc is None: return None
    return d if (p-loc).dot(nrm)>=0 else -d

audit={'arquivo':'homem-human-v70-blueprint.blend','frame_atual':sc.frame_current,
       'frame_range':[sc.frame_start,sc.frame_end],'fps':sc.render.fps,'objetos':{},'rig':{}}
for o in [body,arm]+clothes:
    d={'type':o.type,'parent':o.parent.name if o.parent else None,
       'loc':[round(v,4) for v in o.location],'scale':[round(v,4) for v in o.scale],
       'hide_render':o.hide_render,'modifiers':mods(o),
       'constraints':[c.type for c in o.constraints]}
    if o.type=='MESH':
        d.update({'verts':len(o.data.vertices),'faces':len(o.data.polygons),
                  'bbox_rest':bbox([v.co for v in o.data.vertices]),
                  'grupos':groups(o),'materiais':[s.material.name if s.material else None for s in o.material_slots],
                  'shape_keys':[k.name for k in o.data.shape_keys.key_blocks] if o.data.shape_keys else [],
                  'uv':[u.name for u in o.data.uv_layers]})
    audit['objetos'][o.name]=d
bones=[]
for b in arm.data.bones:
    bones.append({'name':b.name,'parent':b.parent.name if b.parent else None,
                  'head_local':[round(v,3) for v in b.head_local],
                  'tail_local':[round(v,3) for v in b.tail_local],
                  'use_connect':b.use_connect,'use_deform':b.use_deform})
audit['rig']={'bones':bones,'total':len(bones),
              'action':arm.animation_data.action.name if arm.animation_data and arm.animation_data.action else None,
              'pose_constraints':{pb.name:[c.type for c in pb.constraints] for pb in arm.pose.bones if pb.constraints}}
# distancias rest (malha base, sem solidify/armature): roupa x corpo
body_bvh=bvh_of([v.co for v in body.data.vertices],[p.vertices for p in body.data.polygons])
audit['distancia_rest_base']={}
for o in clothes:
    per={}
    all_ds=[]
    for v in o.data.vertices:
        dom=max(v.groups,key=lambda g:g.weight) if v.groups else None
        gname=o.vertex_groups[dom.group].name if dom else 'sem_grupo'
        d=signed(body_bvh,v.co)
        if d is None: continue
        per.setdefault(gname,[]).append(d); all_ds.append(d)
    audit['distancia_rest_base'][o.name]={'geral':stats(all_ds),
        'por_grupo_dominante':{k:stats(v) for k,v in sorted(per.items())}}
# distancias avaliadas frame 156 (com solidify+armature) x corpo avaliado
sc.frame_set(156); bpy.context.view_layer.update()
dg=bpy.context.evaluated_depsgraph_get()
def eval_mesh(o):
    eo=o.evaluated_get(dg); me=eo.to_mesh(); me.calc_loop_triangles()
    vs=[eo.matrix_world@v.co for v in me.vertices]
    tris=[tuple(t.vertices) for t in me.loop_triangles]
    eo.to_mesh_clear(); return vs,tris
bvs,btris=eval_mesh(body); eval_bvh=bvh_of(bvs,btris)
audit['distancia_frame156_avaliada']={}
for o in clothes:
    vs,_=eval_mesh(o)
    ds=[signed(eval_bvh,p) for p in vs]
    audit['distancia_frame156_avaliada'][o.name]=stats([d for d in ds if d is not None])
audit['pose_frame156']={pb.name:[round(v,3) for v in pb.rotation_euler] for pb in arm.pose.bones
                        if any(abs(v)>0.001 for v in pb.rotation_euler)}
sc.frame_set(30); bpy.context.view_layer.update()
audit['pose_frame30']={pb.name:[round(v,3) for v in pb.rotation_euler] for pb in arm.pose.bones
                       if any(abs(v)>0.001 for v in pb.rotation_euler)}
with open(OUT+'/auditoria-v70.json','w') as f: json.dump(audit,f,indent=1,ensure_ascii=False)
print('AUDIT_OK')
for o in clothes:
    print(o.name,'rest',json.dumps(audit['distancia_rest_base'][o.name]['geral']))
    print(o.name,'f156',json.dumps(audit['distancia_frame156_avaliada'][o.name]))
    print(o.name,'mods',json.dumps(audit['objetos'][o.name]['modifiers']))
    print(o.name,'grupos',json.dumps(audit['objetos'][o.name]['grupos']))
print('body verts',len(body.data.vertices),'bbox',json.dumps(audit['objetos'][body.name]['bbox_rest']))
print('bones',len(bones),'action',audit['rig']['action'])
print('pose156',json.dumps(audit['pose_frame156']))
