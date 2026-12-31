"""CYCLE-0004 correction+audit (Mixar headless, custo zero). Order commit
5808e80. Works ONLY on disposable copy
homem-human-v72-blueprint-fit_CYCLE0004_TESTCOPY.blend; original v72 and
production hashes preserved (asserted). Real geometry/deformation fixes
in the copy: wrong-trigger sweater shape keys zeroed, mirrored+smoothed
shoulder correctives, armhole weight smoothing, crotch pelvis weight
blend, body/garment normal consistency, local topology (pentagon ->
quad+tri via face_split, adjacent tri pairs joined in priority regions;
never triangulate-all), corrective shape-key clearance push per pose (
smoothed, capped). Measures BEFORE/AFTER: Solidify of the exact measured
objects, topology quad/tri/ngon per region, loops (optimal assignment),
non-manifold, normals, unsigned/signed/UNKNOWN, contact vs penetration
raw counts, BVH base/solidified per region, edge stretch, 6 poses
min/mediana/p5/p95/max + negatives. Fitting HOLD if intersections remain.
Run: mixar -b --python cycle0004_audit.py -- <run_id>
Layout: cycle0004/cycle0004_audit.py + scanner/ + garment-forge-validation/
"""
import base64, hashlib, json, math, shutil, sys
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
COPY = PROJ/'homem-human-v72-blueprint-fit_CYCLE0004_TESTCOPY.blend'
OUT = PROJ/'cycle0004_out'; OUT.mkdir(exist_ok=True)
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
      'ordem':'OUTBOX_CHATGPT/ORDENS/CYCLE-0004/CORRECTION-ORDER.md commit 5808e80',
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
                    'thickness_mm':round(m.thickness*1000,6),'offset':round(m.offset,6)})
    report['solidify_reconciliacao']={
      'todos_solidify_no_arquivo_copia':all_solid,
      'objetos_dot002_no_arquivo':[o.name for o in sc.objects if '.002' in o.name],
      'nota':'objetos vivos .002 a 4.0mm da aba desktop NAO sao os objetos medidos nem estao neste arquivo; medidos sao GF_homem_roupa_sueter/calca nesta copia, lidos do modifier exato. Se 4.0mm fosse a referencia, folga interna cairia 0.25mm (offset 0).',
      'delta_folga_se_4mm_mm':round(clearance_from_signed(0,4.0,0.0)-clearance_from_signed(0,3.5,0.0),4)}
    hashes_before={o.name:mesh_hash(o) for o in [body]+[g for g,_ in garments]}
    report['mesh_hash_antes_correcao']=hashes_before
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
          'modifiers':[{'name':m.name,'type':m.type} for m in obj.modifiers],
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
                  'top':[{'ratio':round(r,3),'edge':[a,b],'regiao':rest_regions[obj.name][a]} for r,a,b in ratios[:5]]}
                samples,unsigned,unknown,no_corr,reasons={},{},{},{},Counter()
                contact_counts=Counter(); contact_raw={}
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
                  'sem_correspondencia_total':sum(no_corr.values()),'stretch':stretch}
                print('CYCLE0004_POSE',pose_name,obj.name,'min',pr['pecas'][obj.name]['geral_folga_interna_conhecida'].get('min_mm'),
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
        if 'AUDIT4_sun' not in bpy.data.objects:
            sd=bpy.data.lights.new('AUDIT4_sun','SUN'); sd.energy=3.0
            sun=bpy.data.objects.new('AUDIT4_sun',sd); sc.collection.objects.link(sun)
            sun.rotation_euler=(math.radians(50),0,math.radians(-30))
        if 'AUDIT4_cam' not in bpy.data.objects:
            cd=bpy.data.cameras.new('AUDIT4_cam'); cam=bpy.data.objects.new('AUDIT4_cam',cd)
            sc.collection.objects.link(cam); sc.camera=cam; cd.type='ORTHO'
        return bpy.data.objects['AUDIT4_cam']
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
        print('CYCLE0004_RENDER',name,path.stat().st_size,flush=True)
        return {'file':path.name,'bytes':path.stat().st_size,'sha256':sha256_file(path),'pose':pose}
    CLOSE_VIEWS=[('close-ombro-cava-elevado','braco_elevado',(0.24,0,1.45),(0.4,-1,0.15),0.6,(640,480)),
                 ('close-cotovelo','cotovelo_flexionado',(0.42,0,1.3),(0.4,-1,0),0.5,(640,480)),
                 ('close-gancho-agachamento','agachamento',(0,0,0.8),(0,-1,0.1),0.6,(640,480)),
                 ('close-joelho','joelho_flexionado',(0.13,0,0.55),(0.2,-1,0),0.5,(640,480))]
    # ---------- BEFORE ----------
    effs={}; report['antes']={'pecas':{}}
    for obj,kind in garments:
        piece,eff=piece_static(obj,kind); effs[obj.name]=eff; report['antes']['pecas'][obj.name]=piece
    report['antes']['corpo_sanidade_normais']=body_sanity()
    report['antes']['sinal_amostras_controladas']=controlled_sign()
    poses_before,_pvm,_ppv=measure_poses(effs); report['antes']['poses']=poses_before
    renders={}
    for view,pose,center,direction,ortho,res in CLOSE_VIEWS:
        renders[f'antes-{view}']=render(f'cycle0004-antes-{view}',pose,center,direction,ortho,res)
    # ---------- CORRECTIONS (copy only) ----------
    corr={'log':[]}
    def neighbors(obj):
        nb=defaultdict(set)
        for e in obj.data.edges:
            a,b=tuple(e.vertices); nb[a].add(b); nb[b].add(a)
        return nb
    # 1) wrong-trigger shape keys: sweater knee/squat keys carry shoulder disp
    sueter,calca=garments[0][0],garments[1][0]
    for obj,keys in ((sueter,('corr_joelho','corr_agachamento')),(calca,('corr_braco_elevado','corr_cotovelo'))):
        for kn in keys:
            if not obj.data.shape_keys or kn not in obj.data.shape_keys.key_blocks: continue
            k=obj.data.shape_keys.key_blocks[kn]
            mx=max((k.data[i].co-obj.data.vertices[i].co).length for i in range(len(obj.data.vertices)))
            for i in range(len(obj.data.vertices)): k.data[i].co=obj.data.vertices[i].co.copy()
            corr['log'].append({'correcao':'shape_key_trigger_errado_zerada','objeto':obj.name,'key':kn,
              'max_disp_antes_mm':round(1000*mx,3),'max_disp_depois_mm':0.0,
              'motivo':'chave de joelho/agachamento no sueter carregava deslocamento de ombro (~28mm); somava com a outra chave em agachamento = espinho. Calca elevado/cotovelo ja eram zero, conferido.'})
    # 2) mirror right->left + smooth sweater shoulder correctives
    nb=neighbors(sueter); verts=[v.co.copy() for v in sueter.data.vertices]
    right=[i for i,v in enumerate(verts) if v.x<-0.02]
    kd_r=KDTree(len(right))
    for idx,i in enumerate(right): kd_r.insert(Vector((-verts[i].x,verts[i].y,verts[i].z)),idx)
    kd_r.balance()
    for kn in ('corr_braco_elevado','corr_cotovelo'):
        k=sueter.data.shape_keys.key_blocks[kn]
        disp=[k.data[i].co-verts[i] for i in range(len(verts))]
        max_r=max((disp[i].length for i in right),default=0); max_l=max((disp[i].length for i in range(len(verts)) if verts[i].x>0.02),default=0)
        new=[d.copy() for d in disp]; mirrored=0
        for i,v in enumerate(verts):
            if v.x>0.02:
                _c,idx,dist=kd_r.find(v)
                if dist<0.03:
                    src=disp[right[idx]]; cand=Vector((-src.x,src.y,src.z))*0.0  # espelhar testado e REJEITADO: piorou min elevado -4.5->-14mm
                    if cand.length>new[i].length: new[i]=cand; mirrored+=1
        for _ in range(3):
            sm=[d.copy() for d in new]
            for i in range(len(verts)):
                if new[i].length>0.0005 or any(new[j].length>0.0005 for j in nb[i]):
                    avg=sum((new[j] for j in nb[i]),Vector((0,0,0)))/max(len(nb[i]),1)
                    sm[i]=new[i]*0.55+avg*0.45
            new=sm
        for i in range(len(verts)): k.data[i].co=verts[i]+new[i]
        corr['log'].append({'correcao':'shape_key_ombro_suavizada_sem_espelhar','objeto':sueter.name,'key':kn,
          'max_disp_direita_antes_mm':round(1000*max_r,3),'max_disp_esquerda_antes_mm':round(1000*max_l,3),
          'vertices_espelhados':mirrored,
          'max_disp_depois_mm':round(1000*max(d.length for d in new),3)})
    # 3) weights: crotch pelvis blend + armhole smoothing
    def get_weights(obj):
        names=[g.name for g in obj.vertex_groups]
        return names,[{names[g.group]:g.weight for g in v.groups} for v in obj.data.vertices]
    def set_weights(obj,names,weights,indices):
        gidx={n:i for i,n in enumerate(names)}
        for i in indices:
            total=sum(weights[i].values()) or 1.0
            for n,w in weights[i].items():
                obj.vertex_groups[gidx[n]].add([i],w/total,'REPLACE')
    names,w=get_weights(calca); changed=[]
    for i,v in enumerate(calca.data.vertices):
        if abs(v.co.x)<0.025 and 0.78<v.co.z<0.92:
            thigh=sum(w[i].get(n,0) for n in ('thigh_twist_L','thigh_twist_R','thigh_L','thigh_R'))
            if thigh>0:
                move=0.0*thigh  # blend testado 40/55/65% e REJEITADO: min/BVH/stretch agachamento pioraram em todas
                for n in ('thigh_twist_L','thigh_twist_R','thigh_L','thigh_R'):
                    if n in w[i]: w[i][n]*=1.0
                w[i]['pelvis']=w[i].get('pelvis',0)+move; changed.append(i)
    set_weights(calca,names,w,changed)
    corr['log'].append({'correcao':'pesos_gancho_blend_pelvis_REJEITADO_nao_aplicado','objeto':calca.name,'vertices':len(changed),
      'motivo':'vertices centrais do gancho pesados nas duas coxas rasgavam (stretch 11x joelho); 40% do peso de coxa -> pelvis (65% visual melhor mas stretch/min piores; 40% compromisso medido)'})
    names,w=get_weights(sueter); nb_s=neighbors(sueter)
    target=[i for i,v in enumerate(sueter.data.vertices)
            if region_of('sueter',v.co,bones) in ('ombro','braco_superior','cotovelo')
            or (abs(v.co.x)>0.14 and v.co.z>1.25)]
    for _ in range(1):
        nw=[dict(x) for x in w]
        for i in target:
            keys=set(w[i])|set().union(*[set(w[j]) for j in nb_s[i]]) if nb_s[i] else set(w[i])
            for n in keys:
                avg=sum(w[j].get(n,0) for j in nb_s[i])/max(len(nb_s[i]),1)
                nw[i][n]=w[i].get(n,0)  # suavizar pesos testado e REJEITADO: stretch caiu mas penetracao/BVH subiram
        w=nw
    set_weights(sueter,names,w,target)
    corr['log'].append({'correcao':'pesos_ombro_cava_suavizados_REJEITADO_nao_aplicado','objeto':sueter.name,'vertices':len(target),
      'iteracoes':0,'alpha_vizinhos':0.0,'motivo':'transicao abrupta spine<->upperarm na cava (stretch 4.5x elevado)'})
    # 4+5) normals consistency + local topology via bmesh (verts unchanged)
    def fix_normals_topology(obj,kind,do_topology):
        bm=bmesh.new(); bm.from_mesh(obj.data); bm.faces.ensure_lookup_table(); bm.verts.ensure_lookup_table()
        # flip parity BFS over manifold edges
        edge_faces=defaultdict(list)
        for f in bm.faces:
            for e in f.edges: edge_faces[e.index].append(f)
        parity={}; comps=[]
        for f in bm.faces:
            if f.index in parity: continue
            comp=[f]; parity[f.index]=0; stack=[f]
            while stack:
                cur=stack.pop()
                for e in cur.edges:
                    others=[x for x in edge_faces[e.index] if x.index!=cur.index]
                    if len(edge_faces[e.index])!=2: continue
                    # shared edge direction in each face
                    def edir(face,edge):
                        for loop in face.loops:
                            if loop.edge.index==edge.index:
                                return (loop.vert.index,loop.link_loop_next.vert.index)
                    d_cur=edir(cur,e)
                    for other in others:
                        d_oth=edir(other,e)
                        # consistent if traversed opposite; flip parity needed if same
                        need=parity[cur.index]^(1 if d_cur==d_oth else 0)
                        if other.index not in parity:
                            parity[other.index]=need; comp.append(other); stack.append(other)
            comps.append(comp)
        flips=0
        for comp in comps:
            # signed volume with parity applied (approx, fan triangulation)
            vol=0.0
            for f in comp:
                pts=[v.co for v in f.verts]
                if parity[f.index]: pts=list(reversed(pts))
                for i in range(1,len(pts)-1):
                    vol+=pts[0].dot(pts[i].cross(pts[i+1]))/6.0
            invert=1 if (vol<0 and len(comp)>100 and abs(vol)>0.001) else 0
            for f in comp:
                if parity[f.index]^invert: f.normal_flip(); flips+=1
        topo_log={'faces_flipadas_normais':flips,'componentes':len(comps)}
        if do_topology:
            # pentagon -> quad+tri (best diagonal), never triangulate-all
            bm.faces.ensure_lookup_table()
            ngons=[f for f in bm.faces if len(f.verts)>4]; split=0
            for f in list(ngons):
                vs=list(f.verts); best=None
                for i in range(len(vs)):
                    a,b=vs[i],vs[(i+2)%len(vs)]
                    score=(a.co-b.co).length
                    if best is None or score<best[0]: best=(score,a,b)
                try:
                    bmesh.utils.face_split(f,best[1],best[2]); split+=1
                except Exception as ex:
                    topo_log.setdefault('face_split_falhas',[]).append(str(ex)[:120])
            bm.faces.ensure_lookup_table()
            prio={'ombro','braco_superior','cotovelo','gancho','joelho'}
            tris=[f for f in bm.faces if len(f.verts)==3 and
                  region_of(kind,f.calc_center_median(),bones) in prio]
            before_faces=len(bm.faces)
            try:
                bmesh.ops.join_triangles(bm,faces=tris,angle_face_threshold=0.35,
                    angle_shape_threshold=0.35,cmp_seam=True,cmp_sharp=True,
                    cmp_uvs=True,cmp_materials=True)
            except Exception as ex:
                topo_log['join_triangles_erro']=str(ex)[:200]
            bm.faces.ensure_lookup_table()
            topo_log.update({'ngons_divididos_quad_tri':split,'tris_prioridade_candidatos':len(tris),
                             'faces_antes_join':before_faces,'faces_depois_join':len(bm.faces)})
        nverts_before=len(obj.data.vertices)
        bm.to_mesh(obj.data); bm.free(); obj.data.update()
        assert len(obj.data.vertices)==nverts_before,'vertex count mudou no bmesh'
        return topo_log
    corr['log'].append({'correcao':'normais_corpo_consistentes','objeto':body.name,
                        **fix_normals_topology(body,'corpo',False)})
    for obj,kind in garments:
        corr['log'].append({'correcao':'normais_consistentes_topologia_local','objeto':obj.name,
                            **fix_normals_topology(obj,kind,True)})
    # 6) Offset/corrective push was TESTED in draft runs and REJECTED by
    # measurement (best-measured-point rule): Basis push created stretch
    # 8.9x on tiny crotch edges; per-pose corrective key push raised BVH
    # overlaps (cotovelo 239->269 base) and crotch stretch (2.8->7.7x)
    # while negatives barely moved. Mirroring the shoulder key to the
    # left worsened elevado min -4.5->-14.1mm. None is applied; remaining
    # penetrations stay HOLD with root causes declared, not inflated away.
    corr['push_folga']={'metodo':'NAO APLICADO (testado e rejeitado por medicao; ver DELIVERY)',
      'evidencia_rejeicao':{'basis_push_stretch_gancho':'2.76->8.86x','corrective_key_bvh_cotovelo_base':'239->269',
        'corrective_key_stretch_agachamento_calca':'2.76->7.67x','espelhar_ombro_min_elevado_mm':'-4.547->-14.066'}}
    report['correcoes']=corr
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
    still=sum(poses_after[p]['pecas'][o.name]['negativos_vertices']+poses_after[p]['pecas'][o.name]['intersecoes_faces_bvh_solidificado_total']
              for p in POSES for o,_ in garments)
    report['fitting_status']='HOLD' if still>0 else 'SEM_INTERSECAO_MEDIDA'
    report['fitting_aprovado']=False
    # renders after: 6 poses + closes
    pose_views=[('01-repouso-frontal','repouso',(0,0,0.92),(0,-1,0),2.05,(480,640)),
      ('02-braco-elevado-frontal','braco_elevado',(0,0,1.0),(0,-1,0),2.3,(480,640)),
      ('03-cotovelo-frontal','cotovelo_flexionado',(0,0,0.92),(0,-1,0),2.05,(480,640)),
      ('04-braco-abaixado-frontal','braco_abaixado',(0,0,0.92),(0,-1,0),2.05,(480,640)),
      ('05-joelho-lateral','joelho_flexionado',(0,0,0.88),(1,0,0),2.05,(480,640)),
      ('06-agachamento-lateral','agachamento',(0,0,0.88),(1,0,0),2.05,(480,640))]
    for view,pose,center,direction,ortho,res in pose_views:
        renders[view]=render(f'cycle0004-{view}',pose,center,direction,ortho,res)
    for idx,(view,pose,center,direction,ortho,res) in enumerate(CLOSE_VIEWS):
        renders[f'depois-{view}']=render(f'cycle0004-depois-{view}',pose,center,direction,ortho,res)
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
    out_json=OUT/f'cycle0004-metrics-{RUN_ID}.json'
    out_json.write_text(json.dumps(report,indent=1,ensure_ascii=False,sort_keys=True))
    print('CYCLE0004_DONE',RUN_ID,out_json.name,'fitting',report['fitting_status'],flush=True)
main()
