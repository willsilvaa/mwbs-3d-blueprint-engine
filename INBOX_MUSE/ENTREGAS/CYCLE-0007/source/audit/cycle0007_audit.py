"""CYCLE-0007 correction+audit (Mixar headless, custo zero).
Order: OUTBOX_CHATGPT/ORDENS/CYCLE-0007/CORRECTION-ORDER.md (commits
47c6e3a + c5c595b skin-film + 63c7c3c Smart Cut + 334106e mirror policy);
audit CYCLE-0006 6db1aed (commit auditado 209ed73). Works ONLY on
disposable copy homem-human-v72-blueprint-fit_CYCLE0007_TESTCOPY.blend
from original v72 (SHA asserted before/after); production/protected
skin-film untouched (guide inventoried READ-ONLY, never mutated).
Stage1 reproduces CYCLE-0005, stage2 reproduces CYCLE-0006 masked passes;
that audited state (3 same-part negatives sweater lowered min -0.825mm,
stretch 700-701 2.346x + pants 318-319 2.016x, shell BVH 2922 with 188
deep) is measured/rendered as ANTES. Stage3 (order section C): guarded
localized attempts only where measured - masked correction with higher
same-part target + tighter stretch target, localized weight smoothing
variant, and Solidify crease/clamp/even-offset/quality-normals variant
tests on the evaluated shell (thickness 3.5mm exact + offset 0 kept;
variant kept only if shell deep/total improve). Score guard reverts any
attempt worse than ANTES. No global inflation/smoothing, scanner/gates
not weakened, openings preserved. Clean wireframe closes (thinner wire,
higher res, same camera antes/depois). READY_FOR_AUDIT is delivery only;
fitting HOLD unless every gate passes.
Run: mixar -b --python cycle0007_audit.py -- <run_id>
Layout: cycle0007/cycle0007_audit.py + scanner/ + garment-forge-validation/
"""
import base64, hashlib, json, math, shutil, sys
import numpy as np
from collections import Counter, defaultdict
from pathlib import Path
import bpy, bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE/'scanner'))
sys.path.insert(0, str(HERE/'garment-forge-validation'))
from anatomical_proximity import (METRIC_DEFINITIONS, assert_modifier_matches_json,
    body_normal_sanity, classify_boundary_loops_v2, classify_contact, classify_sign,
    clearance_from_signed, ray_parity_inside, solidify_effective, summarize)
from fitting_validation import validate_fitting
RUN_ID = sys.argv[sys.argv.index('--')+1] if '--' in sys.argv else 'run1'
PROJ = Path.home()/'MWBS-VIDEO-STUDIO'/'01_PROJETOS'/'TREINAMENTO_3D_RODADA_01'
ORIGINAL = PROJ/'homem-human-v72-blueprint-fit.blend'
COPY = PROJ/'homem-human-v72-blueprint-fit_CYCLE0007_TESTCOPY.blend'
OUT = PROJ/'cycle0007_out'; OUT.mkdir(exist_ok=True)
POSES = {
 'repouso': {'upperarm_L':(0,0,-22),'upperarm_R':(0,0,22),'lowerarm_L':(8,0,0),'lowerarm_R':(8,0,0)},
 'braco_elevado': {'upperarm_L':(0,0,80),'upperarm_R':(0,0,-80),'lowerarm_L':(8,0,0),'lowerarm_R':(8,0,0)},
 'cotovelo_flexionado': {'upperarm_L':(0,0,-22),'upperarm_R':(0,0,22),'lowerarm_L':(105,0,0),'lowerarm_R':(105,0,0)},
 'braco_abaixado': {'upperarm_L':(0,0,-58),'upperarm_R':(0,0,58),'lowerarm_L':(8,0,0),'lowerarm_R':(8,0,0)},
 'joelho_flexionado': {'upperarm_L':(0,0,-22),'upperarm_R':(0,0,22),'lowerarm_L':(8,0,0),'lowerarm_R':(8,0,0),'thigh_L':(45,0,0),'calf_L':(-90,0,0)},
 'agachamento': {'upperarm_L':(0,0,-22),'upperarm_R':(0,0,22),'lowerarm_L':(8,0,0),'lowerarm_R':(8,0,0),'thigh_L':(55,0,0),'thigh_R':(55,0,0),'calf_L':(-75,0,0),'calf_R':(-75,0,0),'spine03':(18,0,0)}}
PRIORITY_POSES = ['repouso','braco_elevado','cotovelo_flexionado','joelho_flexionado','agachamento']

def sha256_file(p):
    h=hashlib.sha256()
    with open(p,'rb') as f:
        for c in iter(lambda:f.read(1<<20),b''): h.update(c)
    return h.hexdigest()
def mesh_hash(obj):
    h=hashlib.sha256()
    for v in obj.data.vertices: h.update(('%.6f,%.6f,%.6f;'%tuple(v.co)).encode())
    if obj.data.shape_keys:
        for k in obj.data.shape_keys.key_blocks:
            h.update(k.name.encode())
            for d in k.data: h.update(('%.6f,%.6f,%.6f;'%tuple(d.co)).encode())
    for p in obj.data.polygons: h.update((','.join(str(i) for i in p.vertices)+';').encode())
    # weights (deformation identity)
    for v in obj.data.vertices:
        for g in v.groups: h.update(('%d:%d:%.4f;'%(v.index,g.group,g.weight)).encode())
    return h.hexdigest()
def seg_dist(p,a,b):
    ab=b-a; t=max(0.0,min(1.0,(p-a).dot(ab)/max(ab.length_squared,1e-9)))
    return (p-(a+ab*t)).length,t
def region_of(kind,p,bones):
    side='L' if p.x>=0 else 'R'
    if kind=='sueter':
        if p.z>=1.545 and abs(p.x)<0.115: return 'gola_pescoco'
        sh=bones['upperarm_'+side].head_local; el=bones['lowerarm_'+side].head_local; wr=bones['hand_'+side].head_local
        d_up,t_up=seg_dist(p,sh,el); d_lo,t_lo=seg_dist(p,el,wr)
        if abs(p.x)>0.165 and min(d_up,d_lo)<0.115:
            if d_lo<d_up:
                return 'punho' if t_lo>0.82 else ('cotovelo' if t_lo<0.18 else 'antebraco')
            return 'cotovelo' if t_up>0.82 else 'braco_superior'
        if p.z>=1.415 and abs(p.x)>0.125: return 'ombro'
        if p.z>=1.285: return 'costas' if p.y>0.015 else 'peito'
        if p.z>=1.115: return 'costas' if p.y>0.015 else 'abdomen'
        return 'barra_sueter'
    if p.z>=0.985: return 'cintura_cos'
    if abs(p.x)<0.038 and 0.80<=p.z<0.985: return 'gancho'
    if p.z>=0.865: return 'quadril'
    if p.z>=0.615: return 'coxa'
    if p.z>=0.465: return 'joelho'
    if p.z>=0.205: return 'panturrilha'
    return 'tornozelo_barra'
def body_part(p,bones):
    cand=[]
    groups=[('braco_L',['upperarm_L','lowerarm_L','hand_L']),('braco_R',['upperarm_R','lowerarm_R','hand_R']),
            ('perna_L',['thigh_L','calf_L','foot_L']),('perna_R',['thigh_R','calf_R','foot_R']),
            ('tronco',['pelvis','spine01','spine02','spine03','clavicle_L','clavicle_R']),
            ('cabeca_pescoco',['neck','head'])]
    for name,bs in groups:
        d=min(seg_dist(p,bones[b].head_local,bones[b].tail_local)[0] for b in bs if b in bones)
        cand.append((d,name))
    return min(cand)[1]
def covered_part(kind,region,p):
    side='L' if p.x>=0 else 'R'
    if kind=='sueter':
        if region in ('braco_superior','cotovelo','antebraco','punho','ombro'): return 'braco_'+side
        if region=='gola_pescoco': return 'cabeca_pescoco'
        return 'tronco'
    if region in ('coxa','joelho','panturrilha','tornozelo_barra'): return 'perna_'+side
    return 'tronco'
def edge_face_map(mesh):
    counts={}; edge_faces={}
    for poly in mesh.polygons:
        vs=list(poly.vertices)
        for a,b in zip(vs,vs[1:]+vs[:1]):
            k=tuple(sorted((a,b))); counts[k]=counts.get(k,0)+1; edge_faces.setdefault(k,[]).append(poly.index)
    return counts,edge_faces
def ordered_loop(adj,start):
    order,prev,cur=[start],None,start
    for _ in range(len(adj)+2):
        nxt=[n for n in adj[cur] if n!=prev]
        if not nxt: break
        prev,cur=cur,nxt[0]
        if cur==start: break
        order.append(cur)
    return order
def topology(obj,kind,bones):
    mesh=obj.data; counts,edge_faces=edge_face_map(mesh)
    boundary=[e for e,c in counts.items() if c==1]
    loose=[e for e in mesh.edges if tuple(sorted(e.vertices)) not in counts]
    nonman=[e for e,c in counts.items() if c>2]
    adj={}
    for a,b in boundary: adj.setdefault(a,[]).append(b); adj.setdefault(b,[]).append(a)
    seen=set(); loops=[]
    for start in adj:
        if start in seen: continue
        stack,comp=[start],[]
        while stack:
            v=stack.pop()
            if v in seen: continue
            seen.add(v); comp.append(v); stack.extend(adj[v])
        order=ordered_loop(adj,comp[0]); pts=[mesh.vertices[i].co for i in order]
        centroid=[sum(p[i] for p in pts)/len(pts) for i in range(3)]
        n=Vector((0,0,0))
        for a,b in zip(pts,pts[1:]+pts[:1]):
            n.x+=(a.y-b.y)*(a.z+b.z); n.y+=(a.z-b.z)*(a.x+b.x); n.z+=(a.x-b.x)*(a.y+b.y)
        loops.append({'edges':sum(1 for a,b in boundary if a in set(comp)),'vertices':len(comp),
            'centroid':[round(c,4) for c in centroid],
            'bbox_size_m':[round(max(p[i] for p in pts)-min(p[i] for p in pts),4) for i in range(3)],
            'normal':[round(x,4) for x in (n.normalized() if n.length else Vector((0,0,1)))],
            'perimetro_m':round(sum((b-a).length for a,b in zip(pts,pts[1:]+pts[:1])),4)})
    opposite=sum(1 for faces in edge_faces.values() if len(faces)==2 and
                 mesh.polygons[faces[0]].normal.dot(mesh.polygons[faces[1]].normal)<0)
    # winding inconsistency: shared edge traversed same direction by both faces
    edge_dirs={}
    for poly in mesh.polygons:
        vs=list(poly.vertices)
        for a,b in zip(vs,vs[1:]+vs[:1]): edge_dirs.setdefault(tuple(sorted((a,b))),[]).append((a,b))
    winding_bad=sum(1 for ds in edge_dirs.values() if len(ds)==2 and ds[0]==ds[1])
    by_size=Counter(len(p.vertices) for p in mesh.polygons)
    quad_r,tris_r,ngon_r=Counter(),Counter(),Counter()
    for p in mesh.polygons:
        r=region_of(kind,p.center,bones)
        (quad_r if len(p.vertices)==4 else tris_r if len(p.vertices)==3 else ngon_r)[r]+=1
    return {'vertices':len(mesh.vertices),'faces':len(mesh.polygons),
        'quads':by_size.get(4,0),'tris':by_size.get(3,0),'ngons':sum(v for k,v in by_size.items() if k>4),
        'ngon_vertex_counts':{str(k):v for k,v in sorted(by_size.items()) if k>4},
        'topologia_quad_integral':by_size.get(3,0)==0 and all(k<=4 for k in by_size),
        'quads_por_regiao':dict(sorted(quad_r.items())),'tris_por_regiao':dict(sorted(tris_r.items())),
        'ngons_por_regiao':dict(sorted(ngon_r.items())),
        'boundary_edges_1face':len(boundary),'loose_edges_0faces':len(loose),
        'non_manifold_edges_3plus_faces':len(nonman),
        'opposite_normal_adjacent_pairs_dot_lt_0':opposite,'winding_inconsistent_edges':winding_bad,
        'boundary_loops_raw':sorted(loops,key=lambda l:-l['edges'])}
def landmarks_for(kind,bones,height_m):
    s=height_m/1.83
    def head(n): return list(bones[n].head_local)
    def direction(a,b):
        d=Vector(head(b))-Vector(head(a)); return list(d.normalized()) if d.length else [0,0,1]
    if kind=='sueter':
        neck,pelvis=head('neck'),head('pelvis')
        return {'gola':{'position':[neck[0],neck[1],neck[2]-0.02],'normal':[0,0,1],'expected_diagonal_m':0.21*s,'expected_bbox_aspect':[0.16,0.14,0.03],'fonte':'bone neck head -2cm z'},
         'punho_L':{'position':list(Vector(head('hand_L'))-Vector(direction('lowerarm_L','hand_L'))*0.03),'normal':direction('lowerarm_L','hand_L'),'expected_diagonal_m':0.12*s,'expected_bbox_aspect':[0.09,0.08,0.03],'fonte':'bone hand_L head'},
         'punho_R':{'position':list(Vector(head('hand_R'))-Vector(direction('lowerarm_R','hand_R'))*0.03),'normal':direction('lowerarm_R','hand_R'),'expected_diagonal_m':0.12*s,'expected_bbox_aspect':[0.09,0.08,0.03],'fonte':'bone hand_R head'},
         'barra_sueter':{'position':[pelvis[0],pelvis[1],pelvis[2]+0.13],'normal':[0,0,1],'expected_diagonal_m':0.44*s,'expected_bbox_aspect':[0.34,0.24,0.03],'fonte':'bone pelvis head +13cm z'}}
    pelvis=head('pelvis')
    return {'cintura_cos':{'position':[pelvis[0],pelvis[1],pelvis[2]+0.11],'normal':[0,0,1],'expected_diagonal_m':0.44*s,'expected_bbox_aspect':[0.34,0.24,0.03],'fonte':'bone pelvis head +11cm z'},
     'barra_perna_L':{'position':list(Vector(head('foot_L'))+Vector((0,0,0.02))),'normal':direction('calf_L','foot_L'),'expected_diagonal_m':0.21*s,'expected_bbox_aspect':[0.15,0.13,0.03],'fonte':'bone foot_L head +2cm z'},
     'barra_perna_R':{'position':list(Vector(head('foot_R'))+Vector((0,0,0.02))),'normal':direction('calf_R','foot_R'),'expected_diagonal_m':0.21*s,'expected_bbox_aspect':[0.15,0.13,0.03],'fonte':'bone foot_R head +2cm z'}}
def evaluated_mesh(obj):
    dg=bpy.context.evaluated_depsgraph_get(); ev=obj.evaluated_get(dg); mesh=ev.to_mesh()
    verts=[Vector(v.co) for v in mesh.vertices]; polys=[tuple(p.vertices) for p in mesh.polygons]
    normals=[Vector(p.normal) for p in mesh.polygons]; ev.to_mesh_clear()
    return verts,polys,normals
def ray_hit_count(bvh,origin,direction):
    count,org=0,Vector(origin)
    for _ in range(64):
        loc,_n,_i,_d=bvh.ray_cast(org,direction)
        if loc is None: break
        count+=1; org=loc+Vector(direction)*1e-4
    return count

def main():
    report={'run_id':RUN_ID,'metric_definitions':METRIC_DEFINITIONS,
      'ordem':'OUTBOX_CHATGPT/ORDENS/CYCLE-0005/CORRECTION-ORDER.md commit 77a3842; auditoria CYCLE-0004 f1fee32',
      'status_entrega':'PENDENTE','fitting_aprovado':False}
    assert ORIGINAL.is_file()
    report['original_file']=ORIGINAL.name
    report['original_sha256_before']=sha256_file(ORIGINAL)
    report['original_size_bytes']=ORIGINAL.stat().st_size
    shutil.copy2(ORIGINAL,COPY)
    report['test_copy_file']=COPY.name
    report['test_copy_sha256_as_copied']=sha256_file(COPY)
    report['copy_identical_to_original_as_copied']=(report['test_copy_sha256_as_copied']==report['original_sha256_before'])
    bpy.ops.wm.open_mainfile(filepath=str(COPY))
    sc=bpy.context.scene
    report['active_file_headless']=Path(bpy.data.filepath).name
    report['scene_no_arquivo']=sc.name
    report['units']={'system':sc.unit_settings.system,'scale_length':sc.unit_settings.scale_length,'length_unit':sc.unit_settings.length_unit}
    report['mixar_blender_version']=bpy.app.version_string
    report['frame_no_arquivo']=sc.frame_current
    report['objetos_no_arquivo']=[{'name':o.name,'type':o.type} for o in sc.objects]
    body=bpy.data.objects['m_la01']; arm=bpy.data.objects['m_la01_skeleton']
    garments=[(bpy.data.objects['GF_homem_roupa_sueter'],'sueter'),(bpy.data.objects['GF_homem_roupa_calca'],'calca')]
    bones=arm.data.bones
    if arm.animation_data: arm.animation_data.action=None
    # Solidify reconciliation: exact measured objects vs every solidify in file
    all_solid=[]
    for o in sc.objects:
        if o.type!='MESH': continue
        for m in o.modifiers:
            if m.type=='SOLIDIFY':
                all_solid.append({'objeto':o.name,'mesh_datablock':o.data.name,'modifier':m.name,
                    'thickness_m_repr':repr(m.thickness),'thickness_m_exato':m.thickness,
                    'thickness_mm_exato':m.thickness*1000.0,'thickness_mm':round(m.thickness*1000,6),
                    'offset_repr':repr(m.offset),'offset_exato':m.offset,'offset':round(m.offset,6),
                    'thickness_m_arredondado_3_casas_detalhes_genericos':round(m.thickness,3),
                    'nota_arredondamento':'get_object_details generico arredonda metros a 3 casas: 0.0035 -> 0.004; valor vivo exato e thickness_m_repr'})
    report['solidify_reconciliacao']={
      'todos_solidify_no_arquivo_copia':all_solid,
      'objetos_dot002_no_arquivo':[o.name for o in sc.objects if '.002' in o.name],
      'nota':'objetos vivos .002 a 4.0mm da aba desktop NAO sao os objetos medidos nem estao neste arquivo; medidos sao GF_homem_roupa_sueter/calca nesta copia, lidos do modifier exato. Se 4.0mm fosse a referencia, folga interna cairia 0.25mm (offset 0).',
      'delta_folga_se_4mm_mm':round(clearance_from_signed(0,4.0,0.0)-clearance_from_signed(0,3.5,0.0),4)}
    hashes_before={o.name:mesh_hash(o) for o in [body]+[g for g,_ in garments]}
    report['mesh_hash_antes_correcao']=hashes_before
    # ---- B1 read-only discovery: protected skin-film guide (never mutated) ----
    def guide_discovery():
        g=bpy.data.objects.get('BODY_WIREFRAME_GUIDE')
        if g is None: return {'presente':False,'nota':'BODY_WIREFRAME_GUIDE ausente neste arquivo'}
        info={'presente':True,'objeto':g.name,'tipo':g.type,'datablock':g.data.name if hasattr(g.data,'name') else None,
          'hide_select':bool(g.hide_select),'hide_viewport':bool(g.hide_viewport),'hide_render':bool(g.hide_render),
          'display_type':g.display_type,'show_wire':bool(g.show_wire),'show_all_edges':bool(getattr(g,'show_all_edges',False)),
          'location':[round(x,5) for x in g.location],'scale':[round(x,5) for x in g.scale],
          'rotation_euler':[round(x,5) for x in g.rotation_euler],
          'modifiers':[{'name':m.name,'type':m.type} for m in g.modifiers],
          'custom_properties':{k:str(g[k])[:200] for k in g.keys()},
          'parent':g.parent.name if g.parent else None,
          'collections':[c.name for c in g.users_collection]}
        if g.type=='MESH':
            me=g.data
            info.update({'vertices':len(me.vertices),'edges':len(me.edges),'faces':len(me.polygons),
              'shape_keys':[k.name for k in me.shape_keys.key_blocks] if me.shape_keys else [],
              'vertex_groups':[vg.name for vg in g.vertex_groups],
              'materials':[m.name if m else None for m in me.materials]})
            vs=[g.matrix_world@v.co for v in me.vertices]
            info['bbox_min_m']=[round(min(v[i] for v in vs),4) for i in range(3)]
            info['bbox_max_m']=[round(max(v[i] for v in vs),4) for i in range(3)]
            info['bbox_size_m']=[round(info['bbox_max_m'][i]-info['bbox_min_m'][i],4) for i in range(3)]
            h=hashlib.sha256()
            for v in me.vertices: h.update(('%.6f,%.6f,%.6f;'%tuple(v.co)).encode())
            info['mesh_verts_sha256']=h.hexdigest()
            # sampled signed distance guide verts -> body surface (rest, armature only)
            saved={m.name:m.show_viewport for m in body.modifiers}
            for m in body.modifiers:
                if m.type!='ARMATURE': m.show_viewport=False
            bpy.context.view_layer.update()
            dg=bpy.context.evaluated_depsgraph_get(); ev=body.evaluated_get(dg); bm=ev.to_mesh()
            bvh=BVHTree.FromPolygons([tuple(v.co) for v in bm.vertices],[tuple(p.vertices) for p in bm.polygons])
            ev.to_mesh_clear()
            for m in body.modifiers: m.show_viewport=saved[m.name]
            bpy.context.view_layer.update()
            step=max(1,len(vs)//3000); dists=[]
            for v in vs[::step]:
                loc,nrm,_fi,dist=bvh.find_nearest(v)
                if loc is not None: dists.append(float((v-loc).dot(nrm))*1000.0)
            dists.sort()
            if dists:
                info['distancia_assinada_amostrada_ao_corpo_mm']={'amostras':len(dists),'passo':step,
                  'min':round(dists[0],3),'p5':round(dists[len(dists)//20],3),
                  'mediana':round(dists[len(dists)//2],3),'p95':round(dists[19*len(dists)//20],3),
                  'max':round(dists[-1],3),
                  'nota':'distancia do filme a superficie do corpo em repouso; filme sobre a pele deve ficar ~0mm; valores grandes = filme nao coincide com este corpo/pose'}
        return info
    report['skin_film_guide_descoberta_readonly']=guide_discovery()
    report['corpo_baseline']={'objeto':body.name,'vertices':len(body.data.vertices),'faces':len(body.data.polygons),
      'edges':len(body.data.edges),'mesh_hash':hashes_before[body.name],
      'nota':'baseline preservado; corpo nao reparado neste ciclo (ordem B6.5.3)'}
    bverts=[v.co for v in body.data.vertices]
    bbox_min=[min(v[i] for v in bverts) for i in range(3)]
    bbox_max=[max(v[i] for v in bverts) for i in range(3)]
    bbox_size=[bbox_max[i]-bbox_min[i] for i in range(3)]; height_m=bbox_size[2]
    report['corpo']={'objeto':body.name,'vertices':len(bverts),'faces':len(body.data.polygons),
      'bbox_min_m':[round(x,4) for x in bbox_min],'bbox_size_m':[round(x,4) for x in bbox_size],'altura_m':round(height_m,4)}
    body_face_part=[body_part(p.center,bones) for p in body.data.polygons]
    body_counts,_ef=edge_face_map(body.data)
    boundary_pairs=[e for e,c in body_counts.items() if c==1]

    def body_sanity():
        counts,ef=edge_face_map(body.data)
        opp=sum(1 for f in ef.values() if len(f)==2 and body.data.polygons[f[0]].normal.dot(body.data.polygons[f[1]].normal)<0)
        centroid=sum((v.co for v in body.data.vertices),Vector((0,0,0)))/len(body.data.vertices)
        inward=sum(1 for p in body.data.polygons if p.normal.dot(p.center-centroid)<0)
        return body_normal_sanity(list(counts.values()),opp,len(body.data.polygons),inward)
    def controlled_sign():
        bv=[v.co.copy() for v in body.data.vertices]
        bvh=BVHTree.FromPolygons([tuple(v) for v in bv],[tuple(p.vertices) for p in body.data.polygons])
        segs=[(bv[a],bv[b]) for a,b in boundary_pairs]
        kd=KDTree(len(segs))
        for i,(a,b) in enumerate(segs): kd.insert((a+b)/2,i)
        kd.balance()
        dirs=[Vector(d) for d in ((1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1))]
        out={}
        for off in (20.0,-20.0,3.0):
            agree=dis=unk=total=0; reasons=Counter()
            for fi in range(0,len(body.data.polygons),37):
                poly=body.data.polygons[fi]; p=poly.center+poly.normal*(off/1000.0)
                loc,nrm,_i,dist=bvh.find_nearest(p)
                if loc is None: continue
                delta=p-loc; dot=delta.normalized().dot(nrm) if delta.length else 0.0
                db=min(seg_dist(p,segs[i][0],segs[i][1])[0] for _c,i,_d in kd.find_n(p,8))*1000
                parity=ray_parity_inside([ray_hit_count(bvh,p,d) for d in dirs])
                label,reason=classify_sign(dist*1000,dot,db,parity)
                total+=1; reasons[reason]+=1
                exp='OUTSIDE' if off>0 else 'INSIDE'
                if label=='UNKNOWN': unk+=1
                elif label==exp: agree+=1
                else: dis+=1
            out[f'offset_{off:+.0f}mm']={'amostras':total,'concorda':agree,'discorda':dis,'unknown':unk,'motivos':dict(reasons)}
        return out
    def piece_static(obj,kind):
        solid=next(m for m in obj.modifiers if m.type=='SOLIDIFY')
        eff=solidify_effective(solid.thickness,solid.offset)
        topo=topology(obj,kind,bones); loops_raw=topo.pop('boundary_loops_raw')
        landmarks=landmarks_for(kind,bones,height_m)
        loops,missing=classify_boundary_loops_v2(loops_raw,landmarks,bbox_min,bbox_size,height_m)
        topo['boundary_loops']=loops; topo['landmarks_rig']=landmarks
        topo['boundary_intentional_edges']=sum(l['edges'] for l in loops if l['intencional'])
        topo['boundary_unknown_review_edges']=sum(l['edges'] for l in loops if not l['intencional'])
        topo['expected_openings_missing']=missing
        piece={'kind':kind,'objeto_medido':obj.name,'mesh_datablock':obj.data.name,
          'modifiers':[{'name':m.name,'type':m.type,
             **({'thickness_m_repr':repr(m.thickness),'thickness_mm_exato':m.thickness*1000.0,
                 'offset_repr':repr(m.offset)} if m.type=='SOLIDIFY' else {})} for m in obj.modifiers],
          'solidify_efetivo':eff,'espessura_tecido_mm':eff['thickness_mm'],
          'shape_keys':[{'name':k.name,'max_disp_mm':round(1000*max(((k.data[i].co-obj.data.vertices[i].co).length for i in range(len(obj.data.vertices))),default=0),3)} for k in obj.data.shape_keys.key_blocks] if obj.data.shape_keys else [],
          'topologia':topo}
        assert_modifier_matches_json(piece,solid.thickness,solid.offset)
        piece['json_confere_com_modifier_exato']=True
        return piece,eff
    def set_pose(pose_name):
        for pb in arm.pose.bones:
            pb.rotation_mode='XYZ'; pb.rotation_euler=(0,0,0); pb.location=(0,0,0); pb.scale=(1,1,1)
        for bone,deg in POSES[pose_name].items():
            arm.pose.bones[bone].rotation_euler=tuple(math.radians(d) for d in deg)
        bpy.context.view_layer.update()
    def measure_poses(effs,light=False):
        # body armature-only surface for measurement (copy only, restored)
        saved={}
        for m in body.modifiers:
            saved[m.name]=m.show_viewport
            if m.type!='ARMATURE': m.show_viewport=False
        rest_regions={}; rest_covered={}; face_regions={}
        for obj,kind in garments:
            rest_regions[obj.name]=[region_of(kind,v.co,bones) for v in obj.data.vertices]
            rest_covered[obj.name]=[covered_part(kind,rest_regions[obj.name][i],v.co) for i,v in enumerate(obj.data.vertices)]
            face_regions[obj.name]=[region_of(kind,p.center,bones) for p in obj.data.polygons]
        poses={}; per_vertex_min={}; per_pose_vertex={}
        for pose_name in POSES:
            set_pose(pose_name)
            bv,bp,_bn=evaluated_mesh(body)
            body_bvh=BVHTree.FromPolygons([tuple(v) for v in bv],[tuple(p) for p in bp])
            segs=[(bv[a],bv[b]) for a,b in boundary_pairs]
            kd=KDTree(len(segs))
            for i,(a,b) in enumerate(segs): kd.insert((a+b)/2,i)
            kd.balance()
            pr={'bones_graus':{k:list(v) for k,v in POSES[pose_name].items()},'shape_keys_efetivos':{},'pecas':{}}
            for obj,kind in garments:
                eff=effs[obj.name]
                if obj.data.shape_keys:
                    pr['shape_keys_efetivos'][obj.name]={k.name:round(k.value,4) for k in obj.data.shape_keys.key_blocks if k.name!='Basis'}
                solid=next(m for m in obj.modifiers if m.type=='SOLIDIFY')
                solid.show_viewport=False; bpy.context.view_layer.update()
                gv,gp,_gn=evaluated_mesh(obj)
                solid.show_viewport=True; bpy.context.view_layer.update()
                sv,sp,_sn=evaluated_mesh(obj)
                garment_bvh=BVHTree.FromPolygons([tuple(v) for v in gv],[tuple(p) for p in gp])
                shell_bvh=BVHTree.FromPolygons([tuple(v) for v in sv],[tuple(p) for p in sp])
                # stretch (base evaluated vs rest)
                ratios=[]
                for e in obj.data.edges:
                    a,b=tuple(e.vertices); rl=(obj.data.vertices[a].co-obj.data.vertices[b].co).length
                    if rl>1e-5: ratios.append(((gv[a]-gv[b]).length/rl,a,b))
                ratios.sort(reverse=True)
                stretch={'max_ratio':round(ratios[0][0],3) if ratios else None,
                  'edges_ratio_gt2':sum(1 for r,_,_ in ratios if r>2),'edges_ratio_gt3':sum(1 for r,_,_ in ratios if r>3),
                  'top':[{'ratio':round(r,3),'edge':[a,b],'regiao':rest_regions[obj.name][a]} for r,a,b in ratios[:5]],
                  'outliers_gt2_individuais':[{'ratio':round(r,3),'edge':[a,b],'regiao':rest_regions[obj.name][a],
                    'rest_len_mm':round(1000*(obj.data.vertices[a].co-obj.data.vertices[b].co).length,2),
                    'eval_len_mm':round(1000*(gv[a]-gv[b]).length,2)} for r,a,b in ratios if r>2]}
                samples,unsigned,unknown,no_corr,reasons={},{},{},{},Counter()
                contact_counts=Counter(); contact_raw={}; individual_negatives=[]
                min_boundary=None
                for vi,p in enumerate(gv):
                    region=rest_regions[obj.name][vi] if vi<len(rest_regions[obj.name]) else 'desconhecida'
                    loc,nrm,fidx,dist=body_bvh.find_nearest(p)
                    if loc is None or dist>0.10:
                        no_corr[region]=no_corr.get(region,0)+1; continue
                    delta=p-loc; dot=delta.normalized().dot(nrm) if delta.length else 0.0
                    db=min(seg_dist(p,segs[i][0],segs[i][1])[0] for _c,i,_d in kd.find_n(p,8))*1000
                    min_boundary=db if min_boundary is None else min(min_boundary,db)
                    label,reason=classify_sign(dist*1000,dot,db)
                    unsigned.setdefault(region,[]).append(dist*1000)
                    if label=='UNKNOWN':
                        unknown[region]=unknown.get(region,0)+1; reasons[reason]+=1; continue
                    signed=dist*1000 if label=='OUTSIDE' else -dist*1000
                    inner=clearance_from_signed(signed,eff['thickness_mm'],eff['offset'])
                    samples.setdefault(region,[]).append(inner)
                    part=body_face_part[fidx] if fidx is not None and fidx<len(body_face_part) else 'desconhecida'
                    same=(part==rest_covered[obj.name][vi])
                    cls=classify_contact(inner,same)
                    contact_counts[cls]+=1
                    if inner<0:
                        key=f'{region}|{part}|{"mesma_parte" if same else "parte_diferente"}|{cls}'
                        e=contact_raw.setdefault(key,{'n':0,'min_mm':inner}); e['n']+=1; e['min_mm']=min(e['min_mm'],inner)
                        individual_negatives.append({'vertice':vi,'regiao':region,'parte_corpo':part,
                          'mesma_parte':same,'classificacao':cls,'folga_interna_mm':round(inner,3)})
                    per_pose_vertex.setdefault(pose_name,{}).setdefault(obj.name,{})[vi]=(inner,same,region)
                    if pose_name in PRIORITY_POSES:
                        cur=per_vertex_min.setdefault(obj.name,{}).get(vi)
                        if cur is None or inner<cur[0]:
                            per_vertex_min[obj.name][vi]=(inner,pose_name,same,region)
                validation=validate_fitting(samples,eff['thickness_mm'],eff['offset'],unknown)
                for region,stats in validation['regioes'].items():
                    stats['sem_correspondencia']=no_corr.get(region,0)
                    stats['distancia_nao_assinada']=summarize(unsigned.get(region,[]))
                all_inner=[x for xs in samples.values() for x in xs]
                all_unsigned=[x for xs in unsigned.values() for x in xs]
                # BVH overlap per garment region x body part (base + shell)
                def overlap_by_region(pairs,face_region_list,verts_for_shell=None):
                    cnt=Counter()
                    kd_base=None
                    if verts_for_shell is not None:
                        kd_base=KDTree(len(gv))
                        for i,v in enumerate(gv): kd_base.insert(v,i)
                        kd_base.balance()
                    for gf,bf in pairs:
                        if verts_for_shell is not None:
                            # shell face centroid -> nearest base vertex region
                            cen=sum((verts_for_shell[i] for i in sp[gf]),Vector((0,0,0)))/max(len(sp[gf]),1)
                            _c,vi,_d=kd_base.find(cen); region=rest_regions[obj.name][vi]
                        else:
                            region=face_region_list[gf] if gf<len(face_region_list) else 'desconhecida'
                        part=body_face_part[bf] if bf<len(body_face_part) else 'desconhecida'
                        cnt[f'{region}|{part}']+=1
                    return dict(sorted(cnt.items()))
                base_pairs=[] if light else garment_bvh.overlap(body_bvh)
                shell_pairs=[] if light else shell_bvh.overlap(body_bvh)
                def classify_pairs(pairs,verts,polys):
                    # depth = deepest signed vertex penetration of the garment/shell
                    # face vs body surface (nearest face normal sign; body is open,
                    # 1554 boundary edges, so this is evidence, not an oracle)
                    kd_r=KDTree(len(gv))
                    for i,v in enumerate(gv): kd_r.insert(v,i)
                    kd_r.balance()
                    by_class=Counter(); by_region_part_class=Counter(); examples=[]
                    max_depth=0.0
                    for gf,bf in pairs:
                        fverts=[verts[i] for i in polys[gf]]
                        signed=[]
                        for p in fverts:
                            loc,nrm,_fi,dist=body_bvh.find_nearest(p)
                            signed.append((float((p-loc).dot(nrm)) if dist<=0.25 else dist)*1000.0 if loc is not None else 0.0)  # vertice >250mm da superficie = fora (spike de solidify nao conta como dentro)
                        depth=max(0.0,-min(signed)) if signed else 0.0
                        max_depth=max(max_depth,depth)
                        if depth>1.0: cls='genuina_profunda_gt1mm'
                        elif depth>0.1: cls='genuina_rasa_contato_dobra_0.1a1mm'
                        else: cls='adjacente_contato_sem_vertice_dentro_le0.1mm'
                        cen=sum(fverts,Vector((0,0,0)))/max(len(fverts),1)
                        _c,vi,_d=kd_r.find(cen); region=rest_regions[obj.name][vi]
                        part=body_face_part[bf] if bf<len(body_face_part) else 'desconhecida'
                        same=(part==rest_covered[obj.name][vi])
                        by_class[cls]+=1
                        by_region_part_class[f'{region}|{part}|{"mesma_parte" if same else "parte_diferente"}|{cls}']+=1
                        examples.append({'face':gf,'regiao':region,'parte_corpo':part,'mesma_parte':same,
                          'classe':cls,'profundidade_vertice_mm':round(depth,3),
                          'signed_vertices_mm':[round(x,3) for x in signed]})
                    examples.sort(key=lambda e:-e['profundidade_vertice_mm'])
                    return {'total_pares':len(pairs),'por_classe':dict(sorted(by_class.items())),
                      'por_regiao_parte_classe':dict(sorted(by_region_part_class.items())),
                      'profundidade_maxima_vertice_mm':round(max_depth,3),
                      'exemplos_mais_profundos':examples[:10],
                      'regra':'genuina_profunda: vertice da casca >1mm dentro do corpo; genuina_rasa: 0.1-1mm (dobra/contato real); adjacente: nenhum vertice >0.1mm dentro, face cruza em dobra concava/rim (contato adjacente, nao penetracao de vertice)'}
                shell_class=classify_pairs(shell_pairs,sv,sp)
                base_class=classify_pairs(base_pairs,gv,gp)
                pr['pecas'][obj.name]={
                  'scanner':validation,
                  'geral_folga_interna_conhecida':summarize(all_inner),
                  'geral_distancia_nao_assinada':summarize(all_unsigned),
                  'negativos_vertices':sum(1 for v in all_inner if v<0),
                  'sinal_unknown_total':sum(unknown.values()),'sinal_unknown_motivos':dict(reasons),
                  'distancia_minima_borda_corpo_mm':round(min_boundary,3) if min_boundary is not None else None,
                  'contato_vs_penetracao':{'regra':'CONTATO_ESPERADO so parte diferente e profundidade>=-3mm; PENETRACAO mesma parte ou <-3mm; raw abaixo',
                    'contagens':dict(contact_counts),
                    'raw_negativos_regiao_parte':{k:{'n':v['n'],'min_mm':round(v['min_mm'],3)} for k,v in sorted(contact_raw.items())}},
                  'intersecoes_faces_bvh_base_total':len(base_pairs),
                  'intersecoes_faces_bvh_base_por_regiao_parte':overlap_by_region(base_pairs,face_regions[obj.name]),
                  'intersecoes_faces_bvh_solidificado_total':len(shell_pairs),
                  'intersecoes_faces_bvh_solidificado_por_regiao_parte':overlap_by_region(shell_pairs,None,sv),
                  'classificacao_casca_solidificada':shell_class,
                  'classificacao_base':base_class,
                  'sem_correspondencia_total':sum(no_corr.values()),'stretch':stretch,
                  'negativos_individuais':sorted(individual_negatives,key=lambda x:x['folga_interna_mm'])}
                print('CYCLE0007_POSE',pose_name,obj.name,'min',pr['pecas'][obj.name]['geral_folga_interna_conhecida'].get('min_mm'),
                      'mediana',pr['pecas'][obj.name]['geral_folga_interna_conhecida'].get('mediana_mm'),
                      'neg',pr['pecas'][obj.name]['negativos_vertices'],'bvh',len(base_pairs),len(shell_pairs),
                      'stretch_max',stretch['max_ratio'],flush=True)
            poses[pose_name]=pr
        for m in body.modifiers: m.show_viewport=saved[m.name]
        return poses,per_vertex_min,per_pose_vertex
    # render setup (copy only)
    audit_names={body.name}|{g.name for g,_ in garments}
    def setup_render():
        for o in sc.objects: o.hide_render=o.name not in audit_names
        arm.hide_render=True; sc.render.engine='CYCLES'; sc.cycles.samples=8; sc.cycles.device='CPU'
        sc.cycles.use_denoising=True; sc.render.image_settings.file_format='JPEG'; sc.render.image_settings.quality=88
        world=sc.world or bpy.data.worlds.new('World'); sc.world=world; world.use_nodes=True
        bg=world.node_tree.nodes.get('Background')
        if bg: bg.inputs[0].default_value=(0.62,0.64,0.67,1); bg.inputs[1].default_value=0.6
        if 'AUDIT7_sun' not in bpy.data.objects:
            sd=bpy.data.lights.new('AUDIT7_sun','SUN'); sd.energy=3.0
            sun=bpy.data.objects.new('AUDIT7_sun',sd); sc.collection.objects.link(sun)
            sun.rotation_euler=(math.radians(50),0,math.radians(-30))
        if 'AUDIT7_cam' not in bpy.data.objects:
            cd=bpy.data.cameras.new('AUDIT7_cam'); cam=bpy.data.objects.new('AUDIT7_cam',cd)
            sc.collection.objects.link(cam); sc.camera=cam; cd.type='ORTHO'
        return bpy.data.objects['AUDIT7_cam']
    cam=setup_render()
    def render(name,pose,center,direction,ortho,res=(480,640)):
        set_pose(pose)
        loc=Vector(center)+Vector(direction)*4.0; cam.location=loc
        cam.rotation_euler=(Vector(center)-loc).to_track_quat('-Z','Y').to_euler()
        cam.data.ortho_scale=ortho; sc.render.resolution_x,sc.render.resolution_y=res
        sc.render.resolution_percentage=100
        path=OUT/f'{name}.jpg'; sc.render.filepath=str(path)
        bpy.ops.render.render(write_still=True)
        (OUT/f'{name}.jpg.b64.txt').write_text(base64.b64encode(path.read_bytes()).decode())
        print('CYCLE0007_RENDER',name,path.stat().st_size,flush=True)
        return {'file':path.name,'bytes':path.stat().st_size,'sha256':sha256_file(path),'pose':pose}
    CLOSE_VIEWS=[('close-ombro-cava-elevado','braco_elevado',(0.24,0,1.45),(0.4,-1,0.15),0.6,(960,720)),
                 ('close-cotovelo','cotovelo_flexionado',(0.42,0,1.3),(0.4,-1,0),0.5,(960,720)),
                 ('close-gancho-agachamento','agachamento',(0,0,0.8),(0,-1,0.1),0.6,(960,720)),
                 ('close-joelho','joelho_flexionado',(0.13,0,0.55),(0.2,-1,0),0.5,(960,720)),
                 ('close-abaixado-cava','braco_abaixado',(0.24,0,1.25),(0.4,-1,0.1),0.65,(960,720)),
                 ('close-axila-abaixado','braco_abaixado',(0.20,0,1.34),(0.3,-1,0.05),0.45,(960,720))]
    POSE_VIEWS=[('01-repouso-frontal','repouso',(0,0,0.92),(0,-1,0),2.05,(480,640)),
      ('02-braco-elevado-frontal','braco_elevado',(0,0,1.0),(0,-1,0),2.3,(480,640)),
      ('03-cotovelo-frontal','cotovelo_flexionado',(0,0,0.92),(0,-1,0),2.05,(480,640)),
      ('04-braco-abaixado-frontal','braco_abaixado',(0,0,0.92),(0,-1,0),2.05,(480,640)),
      ('05-joelho-lateral','joelho_flexionado',(0,0,0.88),(1,0,0),2.05,(480,640)),
      ('06-agachamento-lateral','agachamento',(0,0,0.88),(1,0,0),2.05,(480,640))]
    def render_wireframe(name,pose,center,direction,ortho,res):
        # temporary wireframe copies (armature+wireframe, dark emissive) over shaded originals; removed after
        temps=[]
        mat=bpy.data.materials.get('AUDIT7_wire') or bpy.data.materials.new('AUDIT7_wire')
        mat.use_nodes=True
        bsdf=mat.node_tree.nodes.get('Principled BSDF')
        if bsdf:
            bsdf.inputs['Base Color'].default_value=(0.05,0.08,0.12,1)
            if 'Emission Color' in bsdf.inputs: bsdf.inputs['Emission Color'].default_value=(0.35,0.45,0.5,1)
        for obj,_kind in garments:
            dup=obj.copy(); dup.data=obj.data.copy(); dup.name='AUDIT7_wire_'+obj.name
            sc.collection.objects.link(dup); temps.append(dup)
            for m in list(dup.modifiers):
                if m.type!='ARMATURE': dup.modifiers.remove(m)
            wm=dup.modifiers.new('AUDIT7_wireframe','WIREFRAME'); wm.thickness=0.0007; wm.use_replace=True
            dup.data.materials.clear(); dup.data.materials.append(mat)
            dup.hide_render=False
        out=render(name,pose,center,direction,ortho,res)
        for dup in temps:
            mesh=dup.data; bpy.data.objects.remove(dup); bpy.data.meshes.remove(mesh)
        return out
    # ---------- ORIGINAL v72 (static only) ----------
    effs={}; report['original_v72']={'pecas':{}}
    for obj,kind in garments:
        piece,eff=piece_static(obj,kind); effs[obj.name]=eff; report['original_v72']['pecas'][obj.name]=piece
    report['original_v72']['corpo_sanidade_normais']=body_sanity()
    # ---------- STAGE 1: reproduce CYCLE-0005 corrections on the copy ----------
    # (baseline = audited defect state, measured/rendered as ANTES below)
    corr={'log':[],'parametros':{
      'weight_smooth_sueter':'10 iter alpha 0.35, mascara ombro/braco/cotovelo/antebraco ou |x|>0.11,z>1.18',
      'weight_smooth_calca':'8 iter alpha 0.30, mascara gancho/quadril/joelho/coxa',
      'pelvis_boost_gancho':0.45,'solver_iters':220,
      'solver_target_base_mesma_parte_mm':5.0,'solver_target_base_cross_part_mm':2.25,
      'solver_stretch_target':1.55,'solver_disp_smooth':'alpha 0.12 x1/iter',
      'nota_targets':'base = superficie base da peca; folga interna = base -1.75mm (Solidify exato 3.5mm offset 0)'}}
    sueter,calca=garments[0][0],garments[1][0]
    def evaluated_np(obj,solidify=False):
        saved={}
        for m in obj.modifiers:
            saved[m.name]=m.show_viewport
            if m.type=='SOLIDIFY': m.show_viewport=solidify
            if obj is body and m.type!='ARMATURE': m.show_viewport=False
        bpy.context.view_layer.update()
        dg=bpy.context.evaluated_depsgraph_get(); ev=obj.evaluated_get(dg); mesh=ev.to_mesh()
        verts=np.array([tuple(v.co) for v in mesh.vertices]); polys=[tuple(p.vertices) for p in mesh.polygons]
        ev.to_mesh_clear()
        for m in obj.modifiers: m.show_viewport=saved[m.name]
        bpy.context.view_layer.update()
        return verts,polys
    # 1) wrong-trigger shape keys zeroed (root cause shoulder spike, cycle0004)
    for obj,keys in ((sueter,('corr_joelho','corr_agachamento')),(calca,('corr_braco_elevado','corr_cotovelo'))):
        for kn in keys:
            k=obj.data.shape_keys.key_blocks[kn]
            mx=max((k.data[i].co-obj.data.vertices[i].co).length for i in range(len(obj.data.vertices)))
            for i in range(len(obj.data.vertices)): k.data[i].co=obj.data.vertices[i].co.copy()
            corr['log'].append({'correcao':'shape_key_trigger_errado_zerada','objeto':obj.name,'key':kn,
              'max_disp_antes_mm':round(1000*mx,3),'max_disp_depois_mm':0.0})
    # 2) local topology: pentagon->quad+tri, join tris priority regions (quad-dominant)
    def topo_fix(obj,kind):
        bm=bmesh.new(); bm.from_mesh(obj.data); bm.faces.ensure_lookup_table()
        ngons=[f for f in bm.faces if len(f.verts)>4]; split=0
        for f in list(ngons):
            vs=list(f.verts); best=None
            for i in range(len(vs)):
                a,b=vs[i],vs[(i+2)%len(vs)]; sc=(a.co-b.co).length
                if best is None or sc<best[0]: best=(sc,a,b)
            try: bmesh.utils.face_split(f,best[1],best[2]); split+=1
            except Exception as ex: corr['log'].append({'correcao':'face_split_falha','objeto':obj.name,'erro':str(ex)[:120]})
        bm.faces.ensure_lookup_table()
        prio={'ombro','braco_superior','cotovelo','gancho','joelho'}
        tris=[f for f in bm.faces if len(f.verts)==3 and region_of(kind,f.calc_center_median(),bones) in prio]
        before=len(bm.faces)
        try:
            bmesh.ops.join_triangles(bm,faces=tris,angle_face_threshold=0.35,angle_shape_threshold=0.35,
                cmp_seam=True,cmp_sharp=True,cmp_uvs=True,cmp_materials=True)
        except Exception as ex:
            corr['log'].append({'correcao':'join_triangles_erro','objeto':obj.name,'erro':str(ex)[:200]})
        bm.faces.ensure_lookup_table()
        sizes=Counter(len(f.verts) for f in bm.faces)
        corr['log'].append({'correcao':'topologia_local_pentagono_quad_tri_join_tris','objeto':obj.name,
          'ngons_divididos':split,'faces_antes_join':before,'faces_depois':len(bm.faces),
          'face_sizes':{str(k):v for k,v in sorted(sizes.items())}})
        bm.to_mesh(obj.data); bm.free(); obj.data.update()
    topo_fix(sueter,'sueter'); topo_fix(calca,'calca')
    # 3) pants center-seam weld (gancho rebuild): seam verts only, 4mm
    def weld_seam(obj):
        bm=bmesh.new(); bm.from_mesh(obj.data); bm.verts.ensure_lookup_table()
        sel=[v for v in bm.verts if abs(v.co.x)<0.012 and 0.70<v.co.z<1.0]
        before_v,before_f=len(bm.verts),len(bm.faces)
        bmesh.ops.remove_doubles(bm,verts=sel,dist=0.0018)
        bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table()
        sizes=Counter(len(f.verts) for f in bm.faces)
        corr['log'].append({'correcao':'gancho_weld_costura_central','objeto':obj.name,
          'verts_selecionados_costura':len(sel),'verts_antes':before_v,'verts_depois':len(bm.verts),
          'faces_antes':before_f,'faces_depois':len(bm.faces),
          'face_sizes':{str(k):v for k,v in sorted(sizes.items())},
          'nota':'pares espelhados da costura central soldados a 1.8mm (4mm criava 1 aresta non-manifold com 4 faces no gancho, medido; 1.8mm mantem 0); tris locais justificadas no gancho'})
        bm.to_mesh(obj.data); bm.free(); obj.data.update()
    weld_seam(calca)
    # 4) weights: mirror equalize + pelvis boost + Laplacian smoothing + seam-identical
    def get_w(obj):
        names=[g.name for g in obj.vertex_groups]
        W=np.zeros((len(obj.data.vertices),len(names)))
        for v in obj.data.vertices:
            for g in v.groups: W[v.index,g.group]=g.weight
        return names,W
    def set_w(obj,names,W):
        W=np.clip(W,0,None); s=W.sum(axis=1,keepdims=True); s[s==0]=1; W=W/s
        for gi,name in enumerate(names):
            vg=obj.vertex_groups[name]
            for i in range(len(W)): vg.add([i],float(W[i,gi]),'REPLACE')
        return W
    def neighbors_of(obj):
        nb=[[] for _ in obj.data.vertices]
        for e in obj.data.edges:
            a,b=tuple(e.vertices); nb[a].append(b); nb[b].append(a)
        return nb
    def smooth_weights(obj,mask,iters,alpha,label):
        names,W=get_w(obj); nb=neighbors_of(obj)
        for _ in range(iters):
            NW=W.copy()
            for i in range(len(W)):
                if mask[i] and nb[i]: NW[i]=W[i]*(1-alpha)+W[nb[i]].mean(axis=0)*alpha
            W=NW
        set_w(obj,names,W)
        corr['log'].append({'correcao':'pesos_suavizados_laplaciano','objeto':obj.name,'banda':label,
          'vertices':int(mask.sum()),'iteracoes':iters,'alpha':alpha})
    def mirror_equalize_pants():
        names,W=get_w(calca); verts=np.array([tuple(v.co) for v in calca.data.vertices])
        swap={n:(n[:-1]+('R' if n.endswith('L') else 'L') if n.endswith(('_L','_R')) else n) for n in names}
        kd=KDTree(len(verts))
        for i,v in enumerate(verts): kd.insert(Vector((-v[0],v[1],v[2])),i)
        kd.balance(); pairs=0; done=set()
        for i,v in enumerate(verts):
            if abs(v[0])>0.02 or i in done: continue
            _c,j,d=kd.find(Vector(v))
            if j!=i and d<0.004:
                Wj_swap=np.array([W[j,names.index(swap[n])] if swap[n] in names else 0 for n in names])
                Wi_new=(W[i]+Wj_swap)/2
                W[j]=np.array([Wi_new[names.index(swap[n])] if swap[n] in names else 0 for n in names])
                W[i]=Wi_new; done.add(i); done.add(j); pairs+=1
        return names,W,verts,pairs
    names,W,verts,pairs=mirror_equalize_pants()
    pi=names.index('pelvis'); boosted=0
    for i,v in enumerate(verts):
        if abs(v[0])<0.02 and 0.76<v[2]<0.96:
            move=0.0
            for n in ('thigh_twist_L','thigh_twist_R','thigh_L','thigh_R'):
                gi=names.index(n); m=0.45*W[i,gi]; W[i,gi]-=m; move+=m
            W[i,pi]+=move; boosted+=1
    set_w(calca,names,W)
    corr['log'].append({'correcao':'pesos_gancho_pares_espelhados_pelvis','objeto':calca.name,
      'pares_igualados':pairs,'vertices_pelvis_boost_45pct':boosted})
    sv=np.array([tuple(v.co) for v in sueter.data.vertices])
    smask=np.array([region_of('sueter',Vector(v),bones) in ('ombro','braco_superior','cotovelo','antebraco')
                    or (abs(v[0])>0.11 and v[2]>1.18) for v in sv])
    smooth_weights(sueter,smask,10,0.35,'cava_ombro_cotovelo')
    cv=np.array([tuple(v.co) for v in calca.data.vertices])
    cmask=np.array([region_of('calca',Vector(v),bones) in ('gancho','quadril','joelho','coxa') for v in cv])
    smooth_weights(calca,cmask,8,0.30,'gancho_quadril_joelho_coxa')
    names,W,verts,pairs2=mirror_equalize_pants()
    seam_verts=0
    for i,v in enumerate(verts):
        if abs(v[0])<0.012 and 0.70<v[2]<1.0:
            seam_verts+=1
            for n in names:
                if n.endswith('_L') and (n[:-1]+'R') in names:
                    a,b=names.index(n),names.index(n[:-1]+'R'); m=(W[i,a]+W[i,b])/2; W[i,a]=m; W[i,b]=m
    set_w(calca,names,W)
    corr['log'].append({'correcao':'pesos_costura_identicos_LR','objeto':calca.name,
      'pares_reigualados_pos_suavizacao':pairs2,'vertices_costura_LR_iguais':seam_verts,
      'nota':'costura central move como peca unica (sem rasgar 11x no joelho)'})
    # 5) NEW corr_braco_abaixado key+driver (abaixado had no corrective)
    def add_abaixado(obj):
        kb=obj.shape_key_add(name='corr_braco_abaixado',from_mix=False)
        for i in range(len(obj.data.vertices)): kb.data[i].co=obj.data.vertices[i].co.copy()
        fc=kb.driver_add('value'); drv=fc.driver; drv.type='SCRIPTED'
        drv.expression='max(0.0,min(1.0,((-(a+0.384))+(b-0.384))/2/0.628))'
        for var,bone in (('a','upperarm_L'),('b','upperarm_R')):
            v=drv.variables.new(); v.name=var; v.type='SINGLE_PROP'
            t=v.targets[0]; t.id=arm; t.data_path=f'pose.bones["{bone}"].rotation_euler[2]'
        corr['log'].append({'correcao':'shape_key_nova_corr_braco_abaixado_driver','objeto':obj.name,
          'driver':drv.expression,'nota':'0 em repouso/elevado, 1 em abaixado (-58/+58 graus)'})
    add_abaixado(sueter); add_abaixado(calca)
    # 6) symmetrize existing sweater shoulder correctives (mirror average)
    def symmetrize_disp(obj,keyname):
        k=obj.data.shape_keys.key_blocks[keyname]
        R=np.array([tuple(v.co) for v in obj.data.vertices])
        D=np.array([tuple(k.data[i].co)-R[i] for i in range(len(R))])
        kd=KDTree(len(R))
        for i,v in enumerate(R): kd.insert(Vector((-v[0],v[1],v[2])),i)
        kd.balance(); ND=D.copy(); matched=0
        for i,v in enumerate(R):
            _c,j,d=kd.find(Vector(v))
            if d<0.01:
                ND[i]=(D[i]+np.array([-D[j,0],D[j,1],D[j,2]]))/2; matched+=1
        for i in range(len(R)): k.data[i].co=Vector(R[i]+ND[i])
        corr['log'].append({'correcao':'shape_key_ombro_simetrizada','objeto':obj.name,'key':keyname,
          'vertices_pareados':matched,'max_disp_mm':round(1000*float(np.linalg.norm(ND,axis=1).max()),2)})
    symmetrize_disp(sueter,'corr_braco_elevado'); symmetrize_disp(sueter,'corr_cotovelo')
    # 7) Garment solver machinery (analytic armature Jacobian, exact)
    class GarmentSolver:
        def __init__(self,obj,kind):
            self.obj=obj; self.kind=kind
            self.R=np.array([tuple(v.co) for v in obj.data.vertices])
            self.names,self.W=get_w(obj)
            self.edges=np.array([tuple(e.vertices) for e in obj.data.edges])
            self.rest_len=np.linalg.norm(self.R[self.edges[:,0]]-self.R[self.edges[:,1]],axis=1)
            self.nb=neighbors_of(obj)
            self.regions=[region_of(kind,Vector(v),bones) for v in self.R]
            self.covered=[covered_part(kind,self.regions[i],Vector(self.R[i])) for i in range(len(self.R))]
            kd=KDTree(len(self.R))
            for i,v in enumerate(self.R): kd.insert(Vector((-v[0],v[1],v[2])),i)
            kd.balance(); self.sym_pairs=[]; seen=set()
            for i,v in enumerate(self.R):
                if i in seen: continue
                if kind=='calca' and abs(v[0])>0.02: continue
                _c,j,d=kd.find(Vector(v))
                if j!=i and d<0.01 and j not in seen:
                    self.sym_pairs.append((i,j)); seen.add(i); seen.add(j)
            self.face_idx=[list(poly.vertices) for poly in obj.data.polygons]
            self.face_region=[region_of(kind,poly.center,bones) for poly in obj.data.polygons]
            self.face_covered=[covered_part(kind,self.face_region[i],obj.data.polygons[i].center)
                               for i in range(len(self.face_idx))]
            self.disp={}
            for k in obj.data.shape_keys.key_blocks[1:]:
                self.disp[k.name]=np.array([tuple(k.data[i].co)-self.R[i] for i in range(len(self.R))])
            self._mats_cache={}
        def bone_mats(self):
            mats={}
            for n in self.names:
                if n in bones:
                    M=arm.pose.bones[n].matrix @ bones[n].matrix_local.inverted()
                    mats[n]=np.array(M)
            return mats
        def eval_pos(self,pose_values,cache_mats=None):
            mats=cache_mats or self.bone_mats()
            total=sum(pose_values.get(k,0)*d for k,d in self.disp.items())
            P=np.zeros_like(self.R); J=np.zeros((len(self.R),3,3)); src=self.R+total
            for gi,n in enumerate(self.names):
                if n not in mats: continue
                w=self.W[:,gi][:,None]
                if w.max()==0: continue
                M=mats[n]; P+=w*(src@M[:3,:3].T+M[:3,3]); J+=w[:,:,None]*M[:3,:3][None]
            return P,J
        def write_keys(self):
            for name,D in self.disp.items():
                k=self.obj.data.shape_keys.key_blocks[name]
                for i in range(len(self.R)): k.data[i].co=Vector(self.R[i]+D[i])
    def key_values(obj):
        bpy.context.view_layer.update()
        return {k.name:k.value for k in obj.data.shape_keys.key_blocks[1:]}
    # 8) Basis ease at repouso (evaluated-based, keys shifted by same delta)
    def basis_push(obj,kind,iters=60,target=0.0045):
        # analytic (evaluated-based variant tested: stuck armpit verts 371/372/910/1267
        # do not respond, delta exploded to 26mm - rejected by measurement)
        set_pose('repouso'); bv,bp=evaluated_np(body)
        bvh=BVHTree.FromPolygons([tuple(v) for v in bv],[tuple(p) for p in bp])
        gtmp=GarmentSolver(obj,kind); vals={k:0.0 for k in gtmp.disp}
        _P,J=gtmp.eval_pos(vals); Jinv=np.linalg.pinv(J,rcond=0.08)
        delta=np.zeros_like(gtmp.R); P=_P.copy(); viol_final=0; worst_final=None
        for it in range(iters):
            D=np.zeros_like(P); viol=0; worst=9.0
            for i,p in enumerate(P):
                loc,nrm,fidx,dist=bvh.find_nearest(Vector(p))
                if loc is None or dist>0.10: continue
                signed=float((Vector(p)-loc).dot(nrm)); worst=min(worst,signed)
                if signed<target: D[i]+=np.array(nrm)*min(target-signed,0.008); viol+=1
            viol_final,worst_final=viol,worst
            inc=np.einsum('nij,nj->ni',Jinv,D)
            _n=np.linalg.norm(delta+inc,axis=1); inc*=np.minimum(1,0.008/np.maximum(_n,1e-9))[:,None]
            delta=delta+inc; P=P+np.einsum('nij,nj->ni',J,inc)
            avg=np.array([delta[gtmp.nb[i]].mean(axis=0) if gtmp.nb[i] else delta[i] for i in range(len(delta))])
            newdelta=delta*0.85+avg*0.15
            P=P+np.einsum('nij,nj->ni',J,newdelta-delta); delta=newdelta
        for i,v in enumerate(obj.data.vertices): v.co=Vector(gtmp.R[i]+delta[i])
        if obj.data.shape_keys:
            # Basis key data must sync with mesh verts, else evaluated uses stale Basis
            basis=obj.data.shape_keys.key_blocks[0]
            for i in range(len(delta)): basis.data[i].co=Vector(gtmp.R[i]+delta[i])
            for k in obj.data.shape_keys.key_blocks[1:]:
                for i in range(len(delta)): k.data[i].co=Vector(np.array(k.data[i].co)+delta[i])
        obj.data.update()
        corr['log'].append({'correcao':'basis_ease_repouso_analitico','objeto':obj.name,'iteracoes':iters,
          'target_base_mm':target*1000,'violacoes_ultima_iter':viol_final,
          'pior_signed_ultima_iter_mm':round(1000*worst_final,2) if worst_final is not None else None,
          'max_delta_mm':round(1000*float(np.linalg.norm(delta,axis=1).max()),2),
          'mean_delta_mm':round(1000*float(np.linalg.norm(delta,axis=1).mean()),2),
          'nota':'verts cava 371/372/910/1267 nao respondem (Jacobiano quase singular); negativos restantes listados individualmente no JSON'})
    basis_push(sueter,'sueter'); basis_push(calca,'calca')
    G_s=GarmentSolver(sueter,'sueter'); G_c=GarmentSolver(calca,'calca')
    # analytic vs evaluated verification (elevado)
    set_pose('braco_elevado'); _vals=key_values(sueter)
    _P,_J=G_s.eval_pos(_vals); _ev,_=evaluated_np(sueter)
    corr['solver_jacobiano_erro_max_mm']=round(1000*float(np.linalg.norm(_P-_ev,axis=1).max()),3)
    # 9) corrective solver per pose
    def solve(g,pose_key_map,iters=220,target_same=0.005,target_cross=0.00225,stretch_target=1.55,
              region_boost=None,face_target_same=None,face_target_cross=None,stretch_gain=1.0,smooth_alpha=0.12,delta_cap=None,step_cap=0.012):
        g._disp0={k:d.copy() for k,d in g.disp.items()}
        _face_regions=set(region_boost or ())|{'abdomen','peito','costas','barra_sueter','cintura_cos'}
        face_sel=[i for i,r in enumerate(g.face_region) if r in _face_regions]
        cache={}
        for pose,keys in pose_key_map:
            if pose in cache: continue
            set_pose(pose); vals=key_values(g.obj)
            bv,bp=evaluated_np(body)
            bvh=BVHTree.FromPolygons([tuple(v) for v in bv],[tuple(p) for p in bp])
            g._mats_cache[pose]=g.bone_mats()
            _P,J=g.eval_pos(vals,cache_mats=g._mats_cache[pose])
            cache[pose]=(vals,bvh,np.linalg.pinv(J,rcond=0.08))
        hist=[]
        for it in range(iters):
            for pose,keys in pose_key_map:
                vals,bvh,Jinv=cache[pose]
                P,_J=g.eval_pos(vals,cache_mats=g._mats_cache[pose])
                D=np.zeros_like(P); viol=0; clear_mask=np.zeros(len(P),bool)
                for i,p in enumerate(P):
                    loc,nrm,fidx,dist=bvh.find_nearest(Vector(p))
                    if loc is None or dist>0.10: continue
                    signed=float((Vector(p)-loc).dot(nrm))
                    part=body_face_part[fidx] if fidx is not None and fidx<len(body_face_part) else '?'
                    target=target_same if part==g.covered[i] else target_cross
                    if region_boost and g.regions[i] in region_boost:
                        bs,bc=region_boost[g.regions[i]]
                        target=bs if part==g.covered[i] else bc
                    if signed<target:
                        D[i]+=np.array(nrm)*min(target-signed,0.014); viol+=1; clear_mask[i]=True
                if face_target_same is not None:
                    # face-center clearance: attacks face-level (BVH) intersections
                    # where long faces dip into concave folds between vertices;
                    # restricted to defect + adjacent regions (measured BVH regions)
                    for fi in face_sel:
                        idx=g.face_idx[fi]; cen=P[idx].mean(axis=0)
                        loc,nrm,fidx,dist=bvh.find_nearest(Vector(cen))
                        if loc is None or dist>0.10: continue
                        signed=float((Vector(cen)-loc).dot(nrm))
                        part=body_face_part[fidx] if fidx is not None and fidx<len(body_face_part) else '?'
                        ft=face_target_same if part==g.face_covered[fi] else face_target_cross
                        if signed<ft:
                            push=np.array(nrm)*min(ft-signed,0.006)*0.5
                            for vi2 in idx: D[vi2]+=push/len(idx)
                            viol+=1
                a,b=g.edges[:,0],g.edges[:,1]
                vec=P[b]-P[a]; ln=np.linalg.norm(vec,axis=1); ratio=ln/np.maximum(g.rest_len,1e-6)
                over=ratio>stretch_target
                if over.any():
                    k=np.zeros(len(ln))
                    k[over]=0.5*(1-stretch_target/ratio[over])*0.55*(1.3 if g.kind=='calca' else 1.0)*stretch_gain
                    delta_e=vec*k[:,None]; Ds=np.zeros_like(P)
                    np.add.at(Ds,a,delta_e); np.add.at(Ds,b,-delta_e)
                    Ds[clear_mask]*=(0.35 if stretch_gain>1.0 else 0.0); D+=Ds; viol+=int(over.sum())
                under=ratio<0.42
                if under.any():
                    k=np.zeros(len(ln)); k[under]=0.5*(0.55/ratio[under]-1)*0.4
                    delta_e=vec*np.clip(k,0,0.4)[:,None]; Ds=np.zeros_like(P)
                    np.add.at(Ds,a,-delta_e); np.add.at(Ds,b,delta_e)
                    Ds[clear_mask]=0; D+=Ds
                if it in (0,iters-1): hist.append({'pose':pose,'iter':it,'violacoes':viol})
                inc=np.einsum('nij,nj->ni',Jinv,D)
                nrm=np.linalg.norm(inc,axis=1); cap=np.minimum(1,0.012/np.maximum(nrm,1e-9)); inc*=cap[:,None]
                vs=np.array([vals.get(k,0) for k in keys]); denom=float((vs*vs).sum()) or 1
                for ki,key in enumerate(keys):
                    if vs[ki]<=0.01: continue
                    g.disp[key]+=inc*(vs[ki]/denom)
            for key in set(k for _p,ks in pose_key_map for k in ks):
                Dsp=g.disp[key]
                avg=np.array([Dsp[g.nb[i]].mean(axis=0) if g.nb[i] else Dsp[i] for i in range(len(Dsp))])
                Dsp=Dsp*(1-smooth_alpha)+avg*smooth_alpha
                for i,j in g.sym_pairs:
                    if g.kind=='calca':
                        avg2=(Dsp[i]+Dsp[j])/2; Dsp[i]=avg2; Dsp[j]=avg2
                    else:
                        avg2=(Dsp[i]+np.array([-Dsp[j,0],Dsp[j,1],Dsp[j,2]]))/2
                        Dsp[i]=avg2; Dsp[j]=np.array([-avg2[0],avg2[1],avg2[2]])
                nrm=np.linalg.norm(Dsp,axis=1); cap=np.minimum(1,0.075/np.maximum(nrm,1e-9))
                g.disp[key]=Dsp*cap[:,None]
        corr['log'].append({'correcao':'solver_corretivo_por_pose','objeto':g.obj.name,'iteracoes':iters,
          'poses_keys':[[p,ks] for p,ks in pose_key_map],'historico_violacoes':hist,
          'max_disp_final_mm':{k:round(1000*float(np.linalg.norm(d,axis=1).max()),1) for k,d in g.disp.items()}})
        print('CYCLE0007_SOLVED',g.obj.name,flush=True)
    solve(G_s,[('braco_elevado',['corr_braco_elevado']),('cotovelo_flexionado',['corr_cotovelo']),
               ('braco_abaixado',['corr_braco_abaixado']),('agachamento',['corr_agachamento']),
               ('joelho_flexionado',['corr_agachamento'])])
    G_s.write_keys()
    solve(G_c,[('joelho_flexionado',['corr_joelho','corr_agachamento']),
               ('agachamento',['corr_joelho','corr_agachamento']),
               ('agachamento',['corr_joelho','corr_agachamento']),
               ('braco_abaixado',['corr_braco_abaixado'])])
    G_c.write_keys()
    corr['rejeitado_medicao']={
      'subdividir_arestas_longas_sueter':'279 arestas >55mm sao aneis normais; subdivisao explodiu basis (repouso min -37mm) - rejeitado',
      'push_basis_generico_cycle0004':'stretch gancho 2.76->8.86x - nao aplicado',
      'espelhar_ombro_sem_solver_cycle0004':'min elevado -4.5->-14.1mm - substituido por simetrizacao+solver'}
    report['correcoes_baseline_cycle0005_reproduzidas']=corr
    report['mesh_hash_baseline_antes_cycle0007']={o.name:mesh_hash(o) for o in [body]+[g for g,_ in garments]}
    # ---------- ANTES = baseline CYCLE-0005 defect state ----------
    report['baseline_cycle0005_reproduzido']={'nota':'estado CYCLE-0005 reproduzido (score apenas); ANTES oficial do CYCLE-0007 e o estado CYCLE-0006 reproduzido abaixo'}
    poses_before,_pvm,_ppv=measure_poses(effs,light=True)
    renders={}
    # ---------- STAGE 2: CYCLE-0006 localized corrections ----------
    corr6={'log':[],'parametros':{
      'metodo':'correcao mascarada incremental: delta de shape key SO em vertices medidos defeituosos (negativos/folga<0.5mm ou pontas de aresta stretch>1.8) + anel de vizinhos, projecao a superficie real do corpo via Jacobiano analitico, passo fracionario, cap de delta total; disp baseline fora da mascara intacto (suavizar o campo inteiro destruia o ajuste do CYCLE-0005)',
      'tentativa_A':'mascarado frac 0.5, 40 iter, cap delta 6mm, alvo base mesma-parte 3.0mm/cross 2.25mm (interna 1.25/0.5), stretch alvo 1.8',
      'tentativa_B_se_A_pior':'restaura baseline + weight smooth leve localizado (sueter 4x0.20 ombro/braco_superior; calca 4x0.20 gancho/coxa + costura LR) + mascarado frac 0.3 cap 4mm',
      'guarda':'score = negativos + 5*mesma_parte + 10*profundos(<-3) + stretch_gt2 (light, 6 poses); tentativa pior que baseline revertida e declarada; sem inflar global, gates intactos',
      'rejeitado_medicao':'exploratorio 420iter boost6.5/4.0+face3.0/2.2+smooth14x0.30+basis5.5 divergiu (disp cap75mm, min abaixado -6.518); solver global 300iter boost5.5/2.75 score154 e sem-face score172 vs baseline99 (suavizacao do campo disp inteiro destroi ajuste baseline) - ambos revertidos pela guarda'}}
    _corr_ref=corr
    corr=corr6
    def snapshot_state():
        snap={}
        for obj,_k in garments:
            names,W=get_w(obj)
            snap[obj.name]={'names':names,'W':W.copy(),
              'verts':np.array([tuple(v.co) for v in obj.data.vertices]),
              'keys':{k.name:np.array([tuple(d.co) for d in k.data]) for k in obj.data.shape_keys.key_blocks}}
        return snap
    def restore_state(snap):
        for obj,_k in garments:
            st=snap[obj.name]; set_w(obj,st['names'],st['W'].copy())
            for i,v in enumerate(obj.data.vertices): v.co=Vector(st['verts'][i])
            for k in obj.data.shape_keys.key_blocks:
                for i in range(len(st['keys'][k.name])): k.data[i].co=Vector(st['keys'][k.name][i])
            obj.data.update()
    def score_poses(poses):
        total=0; detail={}
        for pose in POSES:
            for obj,_k in garments:
                pc=poses[pose]['pecas'][obj.name]; negs=pc['negativos_individuais']
                same=sum(1 for n in negs if n['mesma_parte'])
                deep=sum(1 for n in negs if n['folga_interna_mm']<-3)
                sc=len(negs)+5*same+10*deep+pc['stretch']['edges_ratio_gt2']
                total+=sc; detail[f'{pose}|{obj.name}']={'score':sc,'neg':len(negs),'mesma_parte':same,
                  'profundos':deep,'stretch_gt2':pc['stretch']['edges_ratio_gt2'],
                  'min_mm':pc['geral_folga_interna_conhecida'].get('min_mm')}
        return total,detail
    baseline_score,baseline_detail=score_poses(poses_before)
    corr6['score_baseline_antes']=baseline_score; corr6['score_baseline_detalhe']=baseline_detail
    snap0=snapshot_state()
    def masked_correct(g,pose_key_map,iters=40,frac=0.5,cap_total=0.006,label='',target_same=0.0030,target_cross=0.00225,stretch_target=1.8,defect_thresh=0.00225):
        cache={}
        for pose,keys in pose_key_map:
            if pose in cache: continue
            set_pose(pose); vals=key_values(g.obj)
            bv,bp=evaluated_np(body)
            bvh=BVHTree.FromPolygons([tuple(v) for v in bv],[tuple(p) for p in bp])
            mats=g.bone_mats(); _P,J=g.eval_pos(vals,cache_mats=mats)
            cache[pose]=(vals,bvh,mats,np.linalg.pinv(J,rcond=0.08))
        # mask from measured defects at baseline state
        mask=np.zeros(len(g.R),bool); defect_verts=set()
        for pose,keys in pose_key_map:
            vals,bvh,mats,Jinv=cache[pose]
            P,_J=g.eval_pos(vals,cache_mats=mats)
            for i,p in enumerate(P):
                loc,nrm,fidx,dist=bvh.find_nearest(Vector(p))
                if loc is None or dist>0.10: continue
                signed=float((Vector(p)-loc).dot(nrm))
                if signed<defect_thresh: defect_verts.add(i)
            a,b=g.edges[:,0],g.edges[:,1]
            vec=P[b]-P[a]; ratio=np.linalg.norm(vec,axis=1)/np.maximum(g.rest_len,1e-6)
            for e in np.where(ratio>stretch_target)[0]:
                defect_verts.add(int(a[e])); defect_verts.add(int(b[e]))
        for i in defect_verts:
            mask[i]=True
            for j in g.nb[i]: mask[j]=True
        disp0={k:d.copy() for k,d in g.disp.items()}
        hist=[]
        for it in range(iters):
            for pose,keys in pose_key_map:
                vals,bvh,mats,Jinv=cache[pose]
                P,_J=g.eval_pos(vals,cache_mats=mats)
                D=np.zeros_like(P); viol=0
                idxs=np.where(mask)[0]
                for i in idxs:
                    p=P[i]; loc,nrm,fidx,dist=bvh.find_nearest(Vector(p))
                    if loc is None or dist>0.10: continue
                    signed=float((Vector(p)-loc).dot(nrm))
                    part=body_face_part[fidx] if fidx is not None and fidx<len(body_face_part) else '?'
                    target=target_same if part==g.covered[i] else target_cross
                    if signed<target:
                        D[i]+=np.array(nrm)*min(target-signed,0.004)*frac; viol+=1
                a,b=g.edges[:,0],g.edges[:,1]
                vec=P[b]-P[a]; ln=np.linalg.norm(vec,axis=1); ratio=ln/np.maximum(g.rest_len,1e-6)
                over=np.where(ratio>stretch_target)[0]
                for e in over:
                    k=0.5*(1-stretch_target/ratio[e])*0.35*frac
                    de=vec[e]*k
                    if mask[a[e]]: D[a[e]]+=de
                    if mask[b[e]]: D[b[e]]-=de
                if it in (0,iters-1): hist.append({'pose':pose,'iter':it,'violacoes_mascara':viol,'stretch_gt1.8':int(len(over))})
                inc=np.einsum('nij,nj->ni',Jinv,D)
                inc[~mask]=0
                nrm=np.linalg.norm(inc,axis=1); inc*=np.minimum(1,0.0015/np.maximum(nrm,1e-9))[:,None]
                vs=np.array([vals.get(k,0) for k in keys]); denom=float((vs*vs).sum()) or 1
                for ki,key in enumerate(keys):
                    if vs[ki]<=0.01: continue
                    g.disp[key]+=inc*(vs[ki]/denom)
            # smooth only the delta within mask; baseline disp outside untouched
            for key in set(k for _p,ks in pose_key_map for k in ks):
                delta=g.disp[key]-disp0[key]
                avg=np.array([delta[g.nb[i]].mean(axis=0) if g.nb[i] else delta[i] for i in range(len(delta))])
                newdelta=delta.copy(); newdelta[mask]=delta[mask]*0.8+avg[mask]*0.2
                dn=np.linalg.norm(newdelta,axis=1)
                newdelta*=np.minimum(1,cap_total/np.maximum(dn,1e-9))[:,None]
                newdelta[~mask]=0
                g.disp[key]=disp0[key]+newdelta
        corr6['log'].append({'correcao':'solver_mascarado_localizado','objeto':g.obj.name,'rotulo':label,
          'vertices_defeito':len(defect_verts),'vertices_mascara_com_anel':int(mask.sum()),
          'iteracoes':iters,'frac':frac,'cap_delta_mm':cap_total*1000,'historico':hist,
          'max_delta_mm':{k:round(1000*float(np.linalg.norm(g.disp[k]-disp0[k],axis=1).max()),2) for k in disp0}})
        print('CYCLE0007_MASKED',g.obj.name,label,'mask',int(mask.sum()),flush=True)
    def run_masked(frac,cap_total,label,**kw):
        G_s6=GarmentSolver(sueter,'sueter'); G_c6=GarmentSolver(calca,'calca')
        set_pose('braco_elevado'); _vals6=key_values(sueter)
        _P6,_J6=G_s6.eval_pos(_vals6); _ev6,_=evaluated_np(sueter)
        corr6['solver_jacobiano_erro_max_mm']=round(1000*float(np.linalg.norm(_P6-_ev6,axis=1).max()),3)
        masked_correct(G_s6,[('braco_elevado',['corr_braco_elevado']),('cotovelo_flexionado',['corr_cotovelo']),
                   ('braco_abaixado',['corr_braco_abaixado']),('agachamento',['corr_agachamento']),
                   ('joelho_flexionado',['corr_agachamento'])],frac=frac,cap_total=cap_total,label=label,**kw)
        G_s6.write_keys()
        masked_correct(G_c6,[('joelho_flexionado',['corr_joelho','corr_agachamento']),
                   ('agachamento',['corr_joelho','corr_agachamento']),
                   ('braco_abaixado',['corr_braco_abaixado'])],frac=frac,cap_total=cap_total,label=label,**kw)
        G_c6.write_keys()
    # Attempt A: masked correction only
    run_masked(0.5,0.006,'A')
    poses_a,_,_=measure_poses(effs,light=True)
    score_a,detail_a=score_poses(poses_a)
    corr6['tentativa_A']={'score':score_a,'detalhe':detail_a,'aceita':score_a<baseline_score}
    print('CYCLE0007_ATTEMPT_A score',score_a,'baseline',baseline_score,flush=True)
    # extra masked passes while score keeps improving (mask recomputed each pass)
    best_score=score_a
    for pass_n in (2,3,4,5,6,7,8):
        if best_score>=baseline_score: break
        snap_pass=snapshot_state()
        run_masked(0.5,0.006,f'A{pass_n}')
        poses_p,_,_=measure_poses(effs,light=True)
        score_p,detail_p=score_poses(poses_p)
        corr6[f'tentativa_A{pass_n}']={'score':score_p,'detalhe':detail_p,'aceita':score_p<best_score}
        print(f'CYCLE0007_ATTEMPT_A{pass_n} score',score_p,'best',best_score,flush=True)
        if score_p<best_score: best_score=score_p
        else:
            restore_state(snap_pass)
            corr6['log'].append({'correcao':f'tentativa_A{pass_n}_revertida_sem_melhora','score':score_p,'melhor_score':best_score})
            break
    if score_a>=baseline_score:
        restore_state(snap0)
        corr6['log'].append({'correcao':'tentativa_A_revertida_pior_que_baseline','score_A':score_a,'score_baseline':baseline_score})
        # Attempt B: mild localized weight smoothing + gentler masked correction
        sv=np.array([tuple(v.co) for v in sueter.data.vertices])
        smask6=np.array([region_of('sueter',Vector(v),bones) in ('ombro','braco_superior') for v in sv])
        smooth_weights(sueter,smask6,4,0.20,'cava_axila_braco_superior_leve_cycle0007')
        cv=np.array([tuple(v.co) for v in calca.data.vertices])
        cmask6=np.array([region_of('calca',Vector(v),bones) in ('gancho','coxa') for v in cv])
        smooth_weights(calca,cmask6,4,0.20,'gancho_coxa_leve_cycle0007')
        names,W,verts,pairs6=mirror_equalize_pants()
        seam6=0
        for i,v in enumerate(verts):
            if abs(v[0])<0.012 and 0.70<v[2]<1.0:
                seam6+=1
                for n in names:
                    if n.endswith('_L') and (n[:-1]+'R') in names:
                        a2,b2=names.index(n),names.index(n[:-1]+'R'); m=(W[i,a2]+W[i,b2])/2; W[i,a2]=m; W[i,b2]=m
        set_w(calca,names,W)
        corr6['log'].append({'correcao':'pesos_costura_reigualados_pos_smooth_leve','objeto':calca.name,
          'pares_espelhados':pairs6,'vertices_costura_LR_iguais':seam6})
        run_masked(0.3,0.004,'B')
        poses_b,_,_=measure_poses(effs,light=True)
        score_b,detail_b=score_poses(poses_b)
        corr6['tentativa_B']={'score':score_b,'detalhe':detail_b,'aceita':score_b<baseline_score}
        print('CYCLE0007_ATTEMPT_B score',score_b,'baseline',baseline_score,flush=True)
        if score_b>=baseline_score:
            restore_state(snap0)
            corr6['log'].append({'correcao':'tentativa_B_revertida_pior_que_baseline','score_B':score_b,'score_baseline':baseline_score})
    corr=_corr_ref
    report['correcoes_reproducao_cycle0006']=corr6
    # ---------- ANTES = audited CYCLE-0006 state reproduced ----------
    report['mesh_hash_antes_cycle0007']={o.name:mesh_hash(o) for o in [body]+[g for g,_ in garments]}
    report['antes']={'pecas':{},'nota':'estado CYCLE-0006 auditado (209ed73/6db1aed) reproduzido na copia CYCLE0007: 3 negativos mesma-parte sueter abaixado min -0.825mm, stretch 700-701 2.346x e calca 318-319 2.016x, casca BVH 2922 (188 profundas)'}
    for obj,kind in garments:
        piece,eff=piece_static(obj,kind); report['antes']['pecas'][obj.name]=piece
    report['antes']['corpo_sanidade_normais']=body_sanity()
    report['antes']['sinal_amostras_controladas']=controlled_sign()
    poses_before,_pvm,_ppv=measure_poses(effs); report['antes']['poses']=poses_before
    for view,pose,center,direction,ortho,res in POSE_VIEWS:
        renders[f'antes-{view}']=render(f'cycle0007-antes-{view}',pose,center,direction,ortho,res)
    for view,pose,center,direction,ortho,res in CLOSE_VIEWS:
        renders[f'antes-{view}-wireframe']=render_wireframe(f'cycle0007-antes-{view}-wireframe',pose,center,direction,ortho,res)
    # ---------- STAGE 3: CYCLE-0007 section C guarded attempts ----------
    corr7={'log':[],'parametros':{
      'metodo':'tentativas localizadas com guarda de score vs ANTES (CYCLE-0006 reproduzido); pior revertida e declarada; sem inflar global, sem suavizacao global, scanner/gates intactos, Solidify 3.5mm exato offset 0 mantido',
      'A7':'mascarado frac0.5 cap6mm iters60 alvo base mesma-parte 3.5mm/cross 2.25mm stretch alvo 1.7, passes enquanto score melhora',
      'B7_se_A7_sem_melhora':'weight smooth localizado leve (sueter ombro/braco_superior 2x0.15; calca quadril/coxa 2x0.15) + mascarado frac0.35 cap4mm alvo mesma-parte 3.25mm stretch 1.75',
      'solidify_variantes':'crease/clamp/even_offset/quality_normals testadas na casca avaliada (BVH total+profundas 6 poses); variante mantida so se melhorar sem mudar thickness/offset; senao baseline restaurado e declarado'}}
    antes_score,antes_detail=score_poses(poses_before)
    corr7['score_antes_cycle0006']=antes_score; corr7['score_antes_detalhe']=antes_detail
    snap_antes=snapshot_state()
    def shell_totals(poses):
        tot=deep=shallow=base=0
        for pose in POSES:
            for obj,_k in garments:
                pc=poses[pose]['pecas'][obj.name]
                tot+=pc['intersecoes_faces_bvh_solidificado_total']; base+=pc['intersecoes_faces_bvh_base_total']
                cls=pc['classificacao_casca_solidificada']['por_classe']
                deep+=cls.get('genuina_profunda_gt1mm',0); shallow+=cls.get('genuina_rasa_contato_dobra_0.1a1mm',0)
        return {'bvh_solidificado_total':tot,'bvh_base_total':base,'casca_profunda_gt1mm':deep,'casca_rasa_0.1a1mm':shallow}
    corr7['casca_antes']=shell_totals(poses_before)
    # Attempt A7
    run_masked(0.5,0.006,'A7',iters=60,target_same=0.0035,stretch_target=1.7,defect_thresh=0.00275)
    poses_a7,_,_=measure_poses(effs,light=True)
    score_a7,detail_a7=score_poses(poses_a7)
    corr7['tentativa_A7']={'score':score_a7,'detalhe':detail_a7,'aceita':score_a7<antes_score}
    print('CYCLE0007_ATTEMPT_A7 score',score_a7,'antes',antes_score,flush=True)
    best7=score_a7
    for pass_n in (2,3,4,5,6):
        if best7>=antes_score: break
        snap_p=snapshot_state()
        run_masked(0.5,0.006,f'A7_{pass_n}',iters=60,target_same=0.0035,stretch_target=1.7,defect_thresh=0.00275)
        poses_p,_,_=measure_poses(effs,light=True)
        score_p,detail_p=score_poses(poses_p)
        corr7[f'tentativa_A7_{pass_n}']={'score':score_p,'detalhe':detail_p,'aceita':score_p<best7}
        print(f'CYCLE0007_ATTEMPT_A7_{pass_n} score',score_p,'best',best7,flush=True)
        if score_p<best7: best7=score_p
        else:
            restore_state(snap_p)
            corr7['log'].append({'correcao':f'tentativa_A7_{pass_n}_revertida_sem_melhora','score':score_p,'melhor_score':best7})
            break
    # Candidate C7 from ANTES: gentler, to avoid worsening worst min (A7 trade-off)
    def worst_min(poses):
        return min(poses[pose]['pecas'][obj.name]['geral_folga_interna_conhecida'].get('min_mm') or 0
                   for pose in POSES for obj,_k in garments)
    def composite(score,poses):
        return score + 5.0*max(0.0, worst_min(poses_before)-worst_min(poses))
    if score_a7<antes_score:
        snap_a7=snapshot_state()
        comp_a7=composite(best7,poses_a7)
        restore_state(snap_antes)
        run_masked(0.35,0.004,'C7',iters=60,target_same=0.00325,stretch_target=1.75,defect_thresh=0.0025)
        poses_c7,_,_=measure_poses(effs,light=True)
        score_c7,detail_c7=score_poses(poses_c7)
        comp_c7=composite(score_c7,poses_c7)
        corr7['tentativa_C7']={'score':score_c7,'detalhe':detail_c7,'composto':round(comp_c7,3),
          'pior_min_mm':worst_min(poses_c7),'composto_A7':round(comp_a7,3),'pior_min_A7_mm':worst_min(poses_a7),
          'nota':'candidato gentil desde ANTES; vencedor por composto = score + 5*penalidade pior-min vs ANTES'}
        print('CYCLE0007_ATTEMPT_C7 score',score_c7,'composto',round(comp_c7,3),'A7 composto',round(comp_a7,3),flush=True)
        if comp_c7<comp_a7:
            corr7['candidato_vencedor']='C7'
        else:
            restore_state(snap_a7)
            corr7['candidato_vencedor']='A7'
    if score_a7>=antes_score:
        restore_state(snap_antes)
        corr7['log'].append({'correcao':'tentativa_A7_revertida_sem_melhora_vs_antes','score_A7':score_a7,'score_antes':antes_score})
        # Attempt B7: localized weight smoothing + gentler masked
        sv=np.array([tuple(v.co) for v in sueter.data.vertices])
        smask7=np.array([region_of('sueter',Vector(v),bones) in ('ombro','braco_superior') for v in sv])
        smooth_weights(sueter,smask7,2,0.15,'ombro_braco_superior_leve_cycle0007')
        cv=np.array([tuple(v.co) for v in calca.data.vertices])
        cmask7=np.array([region_of('calca',Vector(v),bones) in ('quadril','coxa') for v in cv])
        smooth_weights(calca,cmask7,2,0.15,'quadril_coxa_leve_cycle0007')
        run_masked(0.35,0.004,'B7',iters=60,target_same=0.00325,stretch_target=1.75,defect_thresh=0.0025)
        poses_b7,_,_=measure_poses(effs,light=True)
        score_b7,detail_b7=score_poses(poses_b7)
        corr7['tentativa_B7']={'score':score_b7,'detalhe':detail_b7,'aceita':score_b7<antes_score}
        print('CYCLE0007_ATTEMPT_B7 score',score_b7,'antes',antes_score,flush=True)
        if score_b7>=antes_score:
            restore_state(snap_antes)
            corr7['log'].append({'correcao':'tentativa_B7_revertida_sem_melhora_vs_antes','score_B7':score_b7,'score_antes':antes_score})
    # Solidify variant tests on evaluated shell (thickness/offset untouched)
    sol_mods={}
    for obj,_k in garments:
        m=next(mm for mm in obj.modifiers if mm.type=='SOLIDIFY')
        sol_mods[obj.name]=m
    prop_names=['thickness','offset','use_even_offset','use_quality_normals','offset_clamp','crease_inner','crease_outer','crease_rim','use_rim','solidify_mode']
    def sol_snapshot():
        return {n:{p:getattr(m,p) for p in prop_names if hasattr(m,p)} for n,m in sol_mods.items()}
    def sol_restore(snap):
        for n,props in snap.items():
            for p,v in props.items(): setattr(sol_mods[n],p,v)
        bpy.context.view_layer.update()
    sol_base=sol_snapshot()
    corr7['solidify_baseline_props']={n:{p:(repr(v) if isinstance(v,float) else v) for p,v in props.items()} for n,props in sol_base.items()}
    variants=[
      ('crease_inner_outer_0.5',{'crease_inner':0.5,'crease_outer':0.5}),
      ('offset_clamp_0.5',{'offset_clamp':0.5}),
      ('even_offset_off_quality_normals_on',{'use_even_offset':False,'use_quality_normals':True}),
    ]
    corr7['solidify_variantes_testadas']=[]
    best_variant=None
    # baseline shell at current (post stage3 geometry) state
    poses_cur,_,_=measure_poses(effs)
    base_shell=shell_totals(poses_cur)
    corr7['casca_baseline_pos_geometria']=base_shell
    for vname,vprops in variants:
        applied={}
        for n,m in sol_mods.items():
            for p,v in vprops.items():
                if hasattr(m,p): setattr(m,p,v); applied[p]=v
        bpy.context.view_layer.update()
        poses_v,_,_=measure_poses(effs)
        sh=shell_totals(poses_v)
        thick_ok=all(abs(sol_mods[n].thickness-sol_base[n]['thickness'])<1e-9 and abs(sol_mods[n].offset-sol_base[n]['offset'])<1e-9 for n in sol_mods)
        entry={'variante':vname,'props_aplicadas':applied,'casca':sh,'thickness_offset_intactos':bool(thick_ok),
               'melhora_vs_baseline':bool(thick_ok and sh['casca_profunda_gt1mm']<base_shell['casca_profunda_gt1mm'] and sh['bvh_solidificado_total']<=base_shell['bvh_solidificado_total'])}
        corr7['solidify_variantes_testadas'].append(entry)
        print('CYCLE0007_SOLIDIFY_VARIANT',vname,sh,flush=True)
        sol_restore(sol_base)
        if entry['melhora_vs_baseline'] and (best_variant is None or sh['casca_profunda_gt1mm']<best_variant[1]['casca_profunda_gt1mm']):
            best_variant=(vname,sh,vprops)
    if best_variant:
        for n,m in sol_mods.items():
            for p,v in best_variant[2].items():
                if hasattr(m,p): setattr(m,p,v)
        bpy.context.view_layer.update()
        corr7['solidify_variante_mantida']={'variante':best_variant[0],'casca':best_variant[1],
          'nota':'mantida por medicao: profundas e total BVH melhoram, thickness 3.5mm exato e offset 0 intactos'}
    else:
        sol_restore(sol_base)
        corr7['solidify_variante_mantida']=None
        corr7['log'].append({'correcao':'nenhuma_variante_solidify_melhorou_baseline_restaurado',
          'nota':'crease/clamp/even-offset/quality-normals testadas e rejeitadas por medicao; spikes de miter persistem, declarados'})
    report['correcoes_cycle0007']=corr7
    # ---------- AFTER ----------
    report['depois']={'pecas':{}}
    for obj,kind in garments:
        piece,eff=piece_static(obj,kind); report['depois']['pecas'][obj.name]=piece
    report['depois']['corpo_sanidade_normais']=body_sanity()
    report['depois']['sinal_amostras_controladas']=controlled_sign()
    poses_after,_,_=measure_poses(effs); report['depois']['poses']=poses_after
    # summary antes/depois per pose/piece
    resumo={}
    for pose in POSES:
        resumo[pose]={}
        for obj,_k in garments:
            a=poses_before[pose]['pecas'][obj.name]; d=poses_after[pose]['pecas'][obj.name]
            resumo[pose][obj.name]={
              'antes':{'min_mm':a['geral_folga_interna_conhecida'].get('min_mm'),'p5_mm':a['geral_folga_interna_conhecida'].get('p5_mm'),
                'mediana_mm':a['geral_folga_interna_conhecida'].get('mediana_mm'),'p95_mm':a['geral_folga_interna_conhecida'].get('p95_mm'),
                'max_mm':a['geral_folga_interna_conhecida'].get('max_mm'),'negativos':a['negativos_vertices'],
                'unknown':a['sinal_unknown_total'],'bvh_base':a['intersecoes_faces_bvh_base_total'],
                'bvh_solidificado':a['intersecoes_faces_bvh_solidificado_total'],'stretch_max':a['stretch']['max_ratio'],
                'contato':a['contato_vs_penetracao']['contagens']},
              'depois':{'min_mm':d['geral_folga_interna_conhecida'].get('min_mm'),'p5_mm':d['geral_folga_interna_conhecida'].get('p5_mm'),
                'mediana_mm':d['geral_folga_interna_conhecida'].get('mediana_mm'),'p95_mm':d['geral_folga_interna_conhecida'].get('p95_mm'),
                'max_mm':d['geral_folga_interna_conhecida'].get('max_mm'),'negativos':d['negativos_vertices'],
                'unknown':d['sinal_unknown_total'],'bvh_base':d['intersecoes_faces_bvh_base_total'],
                'bvh_solidificado':d['intersecoes_faces_bvh_solidificado_total'],'stretch_max':d['stretch']['max_ratio'],
                'contato':d['contato_vs_penetracao']['contagens']}}
    report['resumo_antes_depois']=resumo
    gates={'por_pose_peca':{},'profundos_lt_menos3_total':0,'negativos_mesma_parte_total':0,
           'contato_raso_cross_part_total':0,'stretch_gt2_total':0,'bvh_solidificado_total':0,
           'casca_por_classe_total':{},'bvh_base_total':0}
    for p in POSES:
        gates['por_pose_peca'][p]={}
        for o,_k in garments:
            pc=poses_after[p]['pecas'][o.name]; negs=pc['negativos_individuais']
            deep=[n for n in negs if n['folga_interna_mm']<-3]
            same=[n for n in negs if n['mesma_parte']]
            cross_shallow=[n for n in negs if not n['mesma_parte'] and n['folga_interna_mm']>=-3]
            gates['por_pose_peca'][p][o.name]={
              'min_mm':pc['geral_folga_interna_conhecida'].get('min_mm'),'negativos':len(negs),
              'profundos_lt_menos3':len(deep),'negativos_mesma_parte':len(same),
              'contato_raso_cross_part_individual':cross_shallow,
              'stretch_max':pc['stretch']['max_ratio'],'stretch_gt2':pc['stretch']['edges_ratio_gt2'],
              'stretch_outliers_gt2':pc['stretch']['outliers_gt2_individuais'],
              'negativos_cross_part_total':len([n for n in negs if not n['mesma_parte']]),
              'bvh_base':pc['intersecoes_faces_bvh_base_total'],
              'bvh_solidificado':pc['intersecoes_faces_bvh_solidificado_total'],
              'casca_por_classe':pc['classificacao_casca_solidificada']['por_classe'],
              'casca_profundidade_maxima_mm':pc['classificacao_casca_solidificada']['profundidade_maxima_vertice_mm'],
              'unknown':pc['sinal_unknown_total']}
            gates['profundos_lt_menos3_total']+=len(deep)
            gates['negativos_mesma_parte_total']+=len(same)
            gates['contato_raso_cross_part_total']+=len(cross_shallow)
            gates['stretch_gt2_total']+=pc['stretch']['edges_ratio_gt2']
            gates['bvh_solidificado_total']+=pc['intersecoes_faces_bvh_solidificado_total']
            gates['bvh_base_total']+=pc['intersecoes_faces_bvh_base_total']
            for cls,n in pc['classificacao_casca_solidificada']['por_classe'].items():
                gates['casca_por_classe_total'][cls]=gates['casca_por_classe_total'].get(cls,0)+n
    gates['criterios']={'zero_profundo':gates['profundos_lt_menos3_total']==0,
      'zero_negativo_mesma_parte':gates['negativos_mesma_parte_total']==0,
      'zero_stretch_gt2':gates['stretch_gt2_total']==0,
      'zero_bvh_solidificado':gates['bvh_solidificado_total']==0}
    report['gates_depois']=gates
    all_pass=all(gates['criterios'].values())
    report['fitting_status']='APROVADO' if all_pass else 'HOLD'
    report['fitting_aprovado']=bool(all_pass)
    # renders after: 6 poses + closes
    for view,pose,center,direction,ortho,res in POSE_VIEWS:
        renders[f'depois-{view}']=render(f'cycle0007-depois-{view}',pose,center,direction,ortho,res)
    for view,pose,center,direction,ortho,res in CLOSE_VIEWS:
        renders[f'depois-{view}-wireframe']=render_wireframe(f'cycle0007-depois-{view}-wireframe',pose,center,direction,ortho,res)
    report['renders']=renders
    # restore visibility-ish, pose repouso for live opening, save copy only
    set_pose('repouso')
    hashes_after={o.name:mesh_hash(o) for o in [body]+[g for g,_ in garments]}
    report['mesh_hash_depois_correcao_copia']=hashes_after
    report['mesh_hash_mudou_na_copia']={n:hashes_before[n]!=hashes_after[n] for n in hashes_before}
    bpy.ops.wm.save_mainfile(filepath=str(COPY))
    report['test_copy_sha256_saved']=sha256_file(COPY)
    report['original_sha256_final']=sha256_file(ORIGINAL)
    report['original_preserved_final']=(report['original_sha256_final']==report['original_sha256_before'])
    assert report['original_preserved_final'],'ORIGINAL MUDOU'
    out_json=OUT/f'cycle0007-metrics-{RUN_ID}.json'
    out_json.write_text(json.dumps(report,indent=1,ensure_ascii=False,sort_keys=True))
    print('CYCLE0007_DONE',RUN_ID,out_json.name,'fitting',report['fitting_status'],flush=True)
main()
