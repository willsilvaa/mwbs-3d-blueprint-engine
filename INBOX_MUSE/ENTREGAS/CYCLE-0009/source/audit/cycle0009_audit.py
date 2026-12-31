"""CYCLE-0009 gates B/C audit (Mixar headless, custo zero).
Order: OUTBOX_CHATGPT/ORDENS/CYCLE-0007/CORRECTION-ORDER.md (commits
47c6e3a + c5c595b skin-film + 63c7c3c Smart Cut + 334106e mirror policy);
audit CYCLE-0006 6db1aed (commit auditado 209ed73). Works ONLY on
disposable copy homem-human-v72-blueprint-fit_CYCLE0009_TESTCOPY.blend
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
Layout: cycle0009/cycle0009_audit.py + scanner/ + garment-forge-validation/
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
CYCLE7_COPY = PROJ/'homem-human-v72-blueprint-fit_CYCLE0007_TESTCOPY.blend'
CYCLE8_COPY = PROJ/'homem-human-v72-blueprint-fit_CYCLE0008_TESTCOPY.blend'
COPY = PROJ/'homem-human-v72-blueprint-fit_CYCLE0009_TESTCOPY.blend'
OUT = PROJ/'cycle0009_out'; OUT.mkdir(exist_ok=True)
POSES = {
 'repouso': {'upperarm_L':(0,0,-22),'upperarm_R':(0,0,22),'lowerarm_L':(8,0,0),'lowerarm_R':(8,0,0)},
 'braco_elevado': {'upperarm_L':(0,0,80),'upperarm_R':(0,0,-80),'lowerarm_L':(8,0,0),'lowerarm_R':(8,0,0)},
 'cotovelo_flexionado': {'upperarm_L':(0,0,-22),'upperarm_R':(0,0,22),'lowerarm_L':(105,0,0),'lowerarm_R':(105,0,0)},
 'braco_abaixado': {'upperarm_L':(0,0,-58),'upperarm_R':(0,0,58),'lowerarm_L':(8,0,0),'lowerarm_R':(8,0,0)},
 'joelho_flexionado': {'upperarm_L':(0,0,-22),'upperarm_R':(0,0,22),'lowerarm_L':(8,0,0),'lowerarm_R':(8,0,0),'thigh_L':(45,0,0),'calf_L':(-90,0,0)},
 'agachamento': {'upperarm_L':(0,0,-22),'upperarm_R':(0,0,22),'lowerarm_L':(8,0,0),'lowerarm_R':(8,0,0),'thigh_L':(55,0,0),'thigh_R':(55,0,0),'calf_L':(-75,0,0),'calf_R':(-75,0,0),'spine03':(18,0,0)}}
POSES['neutro_T']={}
POSES['tronco_inclinacao']={'upperarm_L':(0,0,-22),'upperarm_R':(0,0,22),'spine02':(0,0,12),'spine03':(10,0,12)}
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
      'ordem':'OUTBOX_CHATGPT/ORDENS/CYCLE-0009/CORRECTION-ORDER.md head 92d3011090a7334efbf290b3680929ff288720ea; ordem 71789cf147ef+d6d7e812598b; anterior CYCLE-0008 fe379c126b16',
      'status_entrega':'PENDENTE','fitting_aprovado':False,
      'coordinate_frame':'world, Z-up, metres; evaluated depsgraph unless stated base mesh',
      'tolerancias_predeclaradas_gateC':{'pior_min_nao_piorar_mm':0.05,'casca_profunda_nao_aumentar':0,
        'stretch_gt2_nao_aumentar':0,'negativos_mesma_parte_nao_aumentar':0,
        'composto':'score + 5*penalidade_pior_min + 2*casca_profunda + 0.01*bvh_solidificado'}}
    assert ORIGINAL.is_file() and CYCLE7_COPY.is_file() and CYCLE8_COPY.is_file()
    report['original_file']=ORIGINAL.name
    report['original_sha256_before']=sha256_file(ORIGINAL)
    report['cycle0007_copy_file']=CYCLE7_COPY.name
    report['cycle0007_copy_sha256_before']=sha256_file(CYCLE7_COPY)
    report['cycle0008_copy_file']=CYCLE8_COPY.name
    report['cycle0008_copy_sha256_before']=sha256_file(CYCLE8_COPY)
    assert report['cycle0008_copy_sha256_before']=='e01131283360f3aa48bdbc76ba2691d02eeba76f34f6fd29daf3376aef55addc', report['cycle0008_copy_sha256_before']
    shutil.copy2(CYCLE8_COPY,COPY)
    report['test_copy_file']=COPY.name
    report['test_copy_sha256_as_copied']=sha256_file(COPY)
    report['copy_identical_to_cycle0008_as_copied']=(report['test_copy_sha256_as_copied']==report['cycle0008_copy_sha256_before'])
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
    sueter,calca=garments[0][0],garments[1][0]
    bones=arm.data.bones
    if arm.animation_data: arm.animation_data.action=None
    corr={'log':[]}; corr6=corr
    hashes_before={o.name:mesh_hash(o) for o in [body]+[g for g,_ in garments]}
    guide_obj=bpy.data.objects.get('BODY_WIREFRAME_GUIDE')
    if guide_obj is not None:
        _h=hashlib.sha256()
        for _v in guide_obj.data.vertices: _h.update(('%.6f,%.6f,%.6f;'%tuple(_v.co)).encode())
        hashes_before[guide_obj.name]=_h.hexdigest()
    report['mesh_hash_antes_cycle0009']=hashes_before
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
                print('CYCLE0009_POSE',pose_name,obj.name,'min',pr['pecas'][obj.name]['geral_folga_interna_conhecida'].get('min_mm'),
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
        arm.hide_render=True; sc.render.engine='CYCLES'; sc.cycles.samples=8; sc.cycles.device='CPU'; sc.cycles.use_denoising=True; sc.render.image_settings.file_format='JPEG'; sc.render.image_settings.quality=88
        world=sc.world or bpy.data.worlds.new('World'); sc.world=world; world.use_nodes=True
        bg=world.node_tree.nodes.get('Background')
        if bg: bg.inputs[0].default_value=(0.62,0.64,0.67,1); bg.inputs[1].default_value=0.6
        if 'AUDIT8_sun' not in bpy.data.objects:
            sd=bpy.data.lights.new('AUDIT8_sun','SUN'); sd.energy=3.0
            sun=bpy.data.objects.new('AUDIT8_sun',sd); sc.collection.objects.link(sun)
            sun.rotation_euler=(math.radians(50),0,math.radians(-30))
        if 'AUDIT8_cam' not in bpy.data.objects:
            cd=bpy.data.cameras.new('AUDIT8_cam'); cam=bpy.data.objects.new('AUDIT8_cam',cd)
            sc.collection.objects.link(cam); sc.camera=cam; cd.type='ORTHO'
        return bpy.data.objects['AUDIT8_cam']
    cam=setup_render()
    def render(name,pose,center,direction,ortho,res=(480,640)):
        set_pose(pose)
        loc=Vector(center)+Vector(direction)*4.0; cam.location=loc
        cam.rotation_euler=(Vector(center)-loc).to_track_quat('-Z','Y').to_euler()
        cam.data.ortho_scale=ortho; sc.render.resolution_x,sc.render.resolution_y=res
        sc.render.resolution_percentage=100
        # renders em processo separado (render9.py): render no mesmo processo apos
        # sweep/topologia do guia crashou C++/Vulkan 4x medido; metricas nao se perdem
        print('CYCLE0009_RENDER_DEFERRED',name,pose,flush=True)
        return {'file':name+'.jpg','bytes':0,'sha256':'DEFERRED_SEPARATE_PROCESS','pose':pose,
                'center':list(center),'direction':list(direction),'ortho':ortho,'res':list(res)}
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
        mat=bpy.data.materials.get('AUDIT8_wire') or bpy.data.materials.new('AUDIT8_wire')
        mat.use_nodes=True
        bsdf=mat.node_tree.nodes.get('Principled BSDF')
        if bsdf:
            bsdf.inputs['Base Color'].default_value=(0.05,0.08,0.12,1)
            if 'Emission Color' in bsdf.inputs: bsdf.inputs['Emission Color'].default_value=(0.35,0.45,0.5,1)
        for obj,_kind in garments:
            dup=obj.copy(); dup.data=obj.data.copy(); dup.name='AUDIT8_wire_'+obj.name
            sc.collection.objects.link(dup); temps.append(dup)
            for m in list(dup.modifiers):
                if m.type!='ARMATURE': dup.modifiers.remove(m)
            wm=dup.modifiers.new('AUDIT8_wireframe','WIREFRAME'); wm.thickness=0.0007; wm.use_replace=True
            dup.data.materials.clear(); dup.data.materials.append(mat)
            dup.hide_render=False
        out=render(name,pose,center,direction,ortho,res)
        for dup in temps:
            mesh=dup.data; bpy.data.objects.remove(dup); bpy.data.meshes.remove(mesh)
        return out
    # ---------- ORIGINAL v72 (static only) ----------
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
        print('CYCLE0009_MASKED',g.obj.name,label,'mask',int(mask.sum()),flush=True)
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
    def shell_totals(poses):
        tot=deep=shallow=base=0
        for pose in POSES:
            for obj,_k in garments:
                pc=poses[pose]['pecas'][obj.name]
                tot+=pc['intersecoes_faces_bvh_solidificado_total']; base+=pc['intersecoes_faces_bvh_base_total']
                cls=pc['classificacao_casca_solidificada']['por_classe']
                deep+=cls.get('genuina_profunda_gt1mm',0); shallow+=cls.get('genuina_rasa_contato_dobra_0.1a1mm',0)
        return {'bvh_solidificado_total':tot,'bvh_base_total':base,'casca_profunda_gt1mm':deep,'casca_rasa_0.1a1mm':shallow}
    def worst_min(poses):
        return min(poses[pose]['pecas'][obj.name]['geral_folga_interna_conhecida'].get('min_mm') or 0
                   for pose in POSES for obj,_k in garments)

    # ================= GATE B: skin-film/body correspondence =================
    def obj_identity(o):
        return {'name':o.name,'type':o.type,'datablock':o.data.name if hasattr(o.data,'name') else None,
          'parent':o.parent.name if o.parent else None,
          'collections':[c.name for c in o.users_collection],
          'location':[round(x,6) for x in o.location],'scale':[round(x,6) for x in o.scale],
          'rotation_euler':[round(x,6) for x in o.rotation_euler],
          'matrix_world':[[round(x,6) for x in row] for row in o.matrix_world],
          'hide_select':bool(o.hide_select),'hide_viewport':bool(o.hide_viewport),'hide_render':bool(o.hide_render),
          'display_type':o.display_type,
          'modifiers':[{'name':m.name,'type':m.type,
             **({'object':m.object.name if getattr(m,'object',None) else None} if m.type=='ARMATURE' else {})} for m in o.modifiers],
          'custom_properties':{k:str(o[k])[:200] for k in o.keys()}}
    def mesh_identity(o):
        me=o.data
        return {'vertices':len(me.vertices),'edges':len(me.edges),'faces':len(me.polygons),
          'shape_keys':[k.name for k in me.shape_keys.key_blocks] if me.shape_keys else [],
          'vertex_groups':[vg.name for vg in o.vertex_groups],
          'materials':[m.name if m else None for m in me.materials]}
    def pct(vals):
        if not vals: return {'n':0}
        s=sorted(vals); n=len(s)
        def q(f): return round(s[min(n-1,max(0,int(f*n)))],3)
        return {'n':n,'min':round(s[0],3),'p1':q(0.01),'p5':q(0.05),'mediana':q(0.5),'p95':q(0.95),'max':round(s[-1],3),
                'negativos':sum(1 for x in s if x<0),'profundidade_max_neg_mm':round(-s[0],3) if s[0]<0 else 0.0}
    def guide_region(p):
        if p.z>=1.62: return 'cabeca_pescoco'
        if abs(p.x)>0.30: return 'braco_L' if p.x>0 else 'braco_R'
        if p.z>=1.05: return 'tronco_superior'
        if p.z>=0.75: return 'quadril_gancho'
        return 'perna_L' if p.x>=0 else 'perna_R'
    def surface_distances(points,pose):
        set_pose(pose)
        saved={m.name:m.show_viewport for m in body.modifiers}
        for m in body.modifiers:
            if m.type!='ARMATURE': m.show_viewport=False
        bpy.context.view_layer.update()
        bv,bp,_bn=evaluated_mesh(body)
        for m in body.modifiers: m.show_viewport=saved[m.name]
        bpy.context.view_layer.update()
        bvh=BVHTree.FromPolygons([tuple(v) for v in bv],[tuple(p) for p in bp])
        segs=[(bv[a],bv[b]) for a,b in boundary_pairs]
        kd=KDTree(len(segs))
        for i,(a,b) in enumerate(segs): kd.insert((a+b)/2,i)
        kd.balance()
        signed=[]; unsigned=[]; by_region={}; unknown=0; unmatched=0
        for p in points:
            loc,nrm,fidx,dist=bvh.find_nearest(p)
            if loc is None: unmatched+=1; continue
            db=min(seg_dist(p,segs[i][0],segs[i][1])[0] for _c,i,_d in kd.find_n(p,8))*1000
            s=float((p-loc).dot(nrm))*1000.0
            unsigned.append(dist*1000.0)
            if db<5.0:
                unknown+=1; continue
            signed.append(s)
            by_region.setdefault(guide_region(p),[]).append(s)
        return {'pose':pose,'amostras':len(points),'signed_mm':pct(signed),'unsigned_mm':pct(unsigned),
                'unknown_perto_borda_lt5mm':unknown,'unmatched':unmatched,
                'por_regiao_signed_mm':{k:pct(v) for k,v in sorted(by_region.items())},
                'confianca':'signed reduzida: corpo aberto/non-manifold, normais inconsistentes; unknown perto de borda excluido do signed'}
    gate_b={'status':'HOLD'}
    renders={}
    if guide_obj is None:
        gate_b['erro']='BODY_WIREFRAME_GUIDE ausente'
    else:
        g=guide_obj
        def render_visibility(name,visible,pose='repouso',direction=(0,-1,0),ortho=2.05):
            for o in sc.objects: o.hide_render=o.name not in visible
            return render(name,pose,(0,0,0.92),direction,ortho,(480,640))
        gate_b['render_corpo_cycles']='NOT RUN: Cycles OOM/textura packed (medido 0008); evidência 0009 Cycles setup 0008 + clareamento pos-processo declarado nas imagens publicadas (Workbench headless crashou Vulkan; exposure/sun alterados crasharam C++ no render, medido) + heatmap'
        setup_render()
        gate_b['guia']=obj_identity(g); gate_b['guia'].update(mesh_identity(g))
        gate_b['corpo']=obj_identity(body); gate_b['corpo'].update(mesh_identity(body))
        gate_b['armature']=obj_identity(arm)
        gv_world=[g.matrix_world@v.co for v in g.data.vertices]
        gate_b['guia_bbox_size_m']=[round(max(v[i] for v in gv_world)-min(v[i] for v in gv_world),4) for i in range(3)]
        gate_b['vertex_groups_comuns']=sorted(set(gate_b['guia']['vertex_groups'])&set(gate_b['corpo']['vertex_groups']))
        gate_b['vertex_groups_so_guia']=sorted(set(gate_b['guia']['vertex_groups'])-set(gate_b['corpo']['vertex_groups']))
        gate_b['vertex_groups_so_corpo']=sorted(set(gate_b['corpo']['vertex_groups'])-set(gate_b['guia']['vertex_groups']))
        gate_b['correspondencia_vertices']='SEM mapeamento estavel declarado: contagens diferem (guia subdividido), proximidade nao e correspondencia'
        step=max(1,len(gv_world)//3000)
        sample=gv_world[::step]
        gate_b['amostragem']={'passo':step,'amostras':len(sample)}
        gate_b['guia_como_esta']={pose:surface_distances(sample,pose) for pose in ('neutro_T','repouso','braco_abaixado','braco_elevado')}
        # read-only mapping test: analytic skinning of SAMPLED guide verts
        # with guide vertex-group weights + same rig bone matrices.
        # (Evaluating armature on the full 276k guide OOM-crashes headless
        # Mixar - measured; sampled analytic skinning is the same math.)
        gnames=[vg.name for vg in g.vertex_groups]
        sample_idx=list(range(0,len(g.data.vertices),step))
        sample_weights=[]
        for vi in sample_idx:
            ws=[(gnames[gr.group],gr.weight) for gr in g.data.vertices[vi].groups if gr.weight>0]
            sample_weights.append(ws)
        def mapped_sample(pose):
            set_pose(pose); bpy.context.view_layer.update()
            mats={}
            for n in gnames:
                if n in bones:
                    mats[n]=arm.pose.bones[n].matrix @ bones[n].matrix_local.inverted()
            out=[]
            for vi,ws in zip(sample_idx,sample_weights):
                v=g.data.vertices[vi].co; acc=Vector((0,0,0)); wsum=0.0
                for n,w in ws:
                    if n in mats:
                        acc+=w*(mats[n]@v); wsum+=w
                out.append(acc/wsum if wsum>0 else Vector(v))
            return out
        mapped={}
        for pose in ('neutro_T','repouso','braco_abaixado','braco_elevado','cotovelo_flexionado'):
            dv=mapped_sample(pose)
            mapped[pose]=surface_distances(dv,pose)
            mapped[pose]['bbox_size_m']=[round(max(v[i] for v in dv)-min(v[i] for v in dv),4) for i in range(3)]
        gate_b['teste_mapeamento_copia_descartavel_armature']={
          'metodo':'skinning analitico amostrado (pesos vertex-groups do guia + bone matrices do mesmo rig); guia original intocado; avaliacao armature completa 276k crashou OOM headless (medido, declarado)',
          'resultados':mapped}

        # ---- CYCLE-0009 B2: offset sweep along guide vertex normals (disposable sampled adapter) ----
        # vertex normals from faces (consistent orientation check included)
        _vn=[Vector((0,0,0)) for _ in g.data.vertices]
        _flip=0; _adj=0
        for _poly in g.data.polygons:
            for _vi in _poly.vertices: _vn[_vi]+=_poly.normal
        for _i in range(len(_vn)):
            if _vn[_i].length: _vn[_i].normalize()
        _counts,_ef=edge_face_map(g.data)
        for _e,_faces in _ef.items():
            if len(_faces)==2:
                _adj+=1
                if g.data.polygons[_faces[0]].normal.dot(g.data.polygons[_faces[1]].normal)<0: _flip+=1
        gate_b['guia_topologia']={'vertices':len(g.data.vertices),'faces':len(g.data.polygons),
          'boundary_edges':sum(1 for c in _counts.values() if c==1),
          'nonmanifold_edges':sum(1 for c in _counts.values() if c>2),
          'arestas_adjacentes_normais_opostas':_flip,'arestas_adjacentes_total':_adj}
        def mapped_offset(pose,off_mm):
            set_pose(pose); bpy.context.view_layer.update()
            mats={n:(arm.pose.bones[n].matrix @ bones[n].matrix_local.inverted()) for n in gnames if n in bones}
            out=[]
            for vi,ws in zip(sample_idx,sample_weights):
                v=g.data.vertices[vi].co+_vn[vi]*(off_mm/1000.0); acc=Vector((0,0,0)); wsum=0.0
                for n,w in ws:
                    if n in mats: acc+=w*(mats[n]@v); wsum+=w
                out.append(acc/wsum if wsum>0 else Vector(v))
            return out
        gate_b['criterios_predeclarados_sweep']={'offsets_mm':[0.0,0.5,1.0,2.0,3.0],
          'poses':['neutro_T','repouso','braco_abaixado','braco_elevado','cotovelo_flexionado'],
          'pass':'em todas poses: p1>=0mm, negativos<=1% amostras, mediana<=3.5mm, sem regiao mediana<0',
          'nota':'candidatos de teste, nao valores finais aprovados; scaling/shrinkwrap generico rejeitado'}
        sweep={}
        for off in (0.0,0.5,1.0,2.0,3.0):
            per={}
            for pose in ('neutro_T','repouso','braco_abaixado','braco_elevado','cotovelo_flexionado'):
                pts=mapped_offset(pose,off); per[pose]=surface_distances(pts,pose)
            ok=all((per[po]['signed_mm'].get('p1',-99)>=0 and per[po]['signed_mm'].get('negativos',999)<=0.01*max(per[po]['signed_mm'].get('n',1),1)
                    and per[po]['signed_mm'].get('mediana',99)<=3.5
                    and all(r.get('mediana',-1)>=0 for r in per[po]['por_regiao_signed_mm'].values())) for po in per)
            sweep[str(off)]={'poses':per,'pass_criterios':bool(ok),
              'pior_p1_mm':min(per[po]['signed_mm'].get('p1',0) for po in per),
              'pior_min_mm':min(per[po]['signed_mm'].get('min',0) for po in per),
              'max_negativos':max(per[po]['signed_mm'].get('negativos',0) for po in per)}
            print('CYCLE0009_SWEEP',off,sweep[str(off)]['pior_p1_mm'],sweep[str(off)]['pior_min_mm'],ok,flush=True)
        gate_b['sweep_offset_normal']=sweep
        _passing=[float(k) for k,v in sweep.items() if v['pass_criterios']]
        gate_b['candidato_selecionado_mm']=min(_passing) if _passing else None
        gate_b['status']='PASS' if _passing else 'HOLD'
        del _vn,_counts,_ef; import gc as _gc; _gc.collect()

        set_pose('repouso'); bpy.context.view_layer.update()
        dv=mapped_sample('repouso')
        saved={m.name:m.show_viewport for m in body.modifiers}
        for m in body.modifiers:
            if m.type!='ARMATURE': m.show_viewport=False
        bpy.context.view_layer.update(); bv,bp,_bn=evaluated_mesh(body)
        for m in body.modifiers: m.show_viewport=saved[m.name]
        bpy.context.view_layer.update()
        bvh=BVHTree.FromPolygons([tuple(v) for v in bv],[tuple(p) for p in bp])
        # heatmap as orthographic scatter PNG from sampled signed distances
        # (measurement image, labelled; avoids material crash on 276k mesh)
        import struct,zlib
        def write_png(path,w,h,rgb):
            raw=b''.join(b'\x00'+rgb[y*w*3:(y+1)*w*3] for y in range(h))
            def chunk(tag,data):
                c=struct.pack('>I',len(data))+tag+data
                return c+struct.pack('>I',zlib.crc32(tag+data)&0xffffffff)
            png=b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',w,h,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(raw))+chunk(b'IEND',b'')
            path.write_bytes(png)
        samples=[]
        for pnt in dv:
            loc,nrm,_fi,dist=bvh.find_nearest(pnt)
            s=float((pnt-loc).dot(nrm))*1000.0 if loc is not None else 0.0
            samples.append((pnt,s))
        for view,ax,ay,flip in (('frontal',0,2,False),('lateral',1,2,False),('costas',0,2,True)):
            W,H=720,960; img=bytearray([245,245,245]*(W*H))
            xs=[p[ax] for p,_s in samples]; ys=[p[ay] for p,_s in samples]
            x0,x1,y0,y1=min(xs),max(xs),min(ys),max(ys)
            for pnt,s in samples:
                u=(pnt[ax]-x0)/max(x1-x0,1e-9); v=(pnt[ay]-y0)/max(y1-y0,1e-9)
                if flip: u=1-u
                px=int(u*(W-8))+4; py=H-1-(int(v*(H-8))+4)
                col=(230,30,20) if s<-1 else ((20,190,60) if abs(s)<=1 else (30,80,230))
                for dy in (0,1):
                    for dx in (0,1):
                        xx,yy=min(W-1,px+dx),min(H-1,py+dy); o=(yy*W+xx)*3
                        img[o:o+3]=bytes(col)
            hp=OUT/f'cycle0009-guia-heatmap-{view}.png'; write_png(hp,W,H,bytes(img))
            (OUT/f'cycle0009-guia-heatmap-{view}.png.b64.txt').write_text(base64.b64encode(hp.read_bytes()).decode())
            renders[f'guia-heatmap-{view}']={'file':hp.name,'bytes':hp.stat().st_size,'sha256':sha256_file(hp),'pose':'repouso','tipo':'scatter ortografico signed-distance (medicao)'}
        gate_b['heatmap_legenda']='vermelho signed<-1mm (dentro), verde |signed|<=1mm, azul signed>+1mm (fora); copia mapeada repouso, scatter ortografico amostrado'
        # guide-only + overlay as orthographic scatter (276k mesh Cycles render OOMs headless; declared)
        body_sample=[Vector(v) for v in bv[::6]]
        for view,ax,ay,flip in (('frontal',0,2,False),('lateral',1,2,False),('costas',0,2,True)):
            for kind,layers in (('guia-so',[(sample,(90,90,90))]),('guia-overlay',[(body_sample,(190,160,130)),(sample,(30,80,230))])):
                if kind=='guia-so' and view!='frontal': continue
                W,H=480,640; img=bytearray([235,235,235]*(W*H))
                allpts=[p for pts,_c in layers for p in pts]
                xs=[p[ax] for p in allpts]; ys=[p[ay] for p in allpts]
                x0,x1,y0,y1=min(xs),max(xs),min(ys),max(ys)
                for pts,col in layers:
                    for pnt in pts:
                        u=(pnt[ax]-x0)/max(x1-x0,1e-9); v=(pnt[ay]-y0)/max(y1-y0,1e-9)
                        if flip: u=1-u
                        px=int(u*(W-8))+4; py=H-1-(int(v*(H-8))+4)
                        o=(py*W+px)*3; img[o:o+3]=bytes(col)
                hp=OUT/f'cycle0009-{kind}-{view}.png'; write_png(hp,W,H,bytes(img))
                (OUT/f'cycle0009-{kind}-{view}.png.b64.txt').write_text(base64.b64encode(hp.read_bytes()).decode())
                renders[f'{kind}-{view}']={'file':hp.name,'bytes':hp.stat().st_size,'sha256':sha256_file(hp),'pose':'repouso','tipo':'scatter ortografico (guia 276k nao renderizado em Cycles headless: OOM declarado)'}
        g.hide_render=True
        del dv,samples,body_sample,gv_world,sample,sample_idx,sample_weights
        import gc; gc.collect()
        setup_render()
        med=mapped['repouso']['signed_mm'].get('mediana')
        gate_b['decisao']=('mapeamento via mesmo rig na copia descartavel: mediana signed repouso %s mm; '
          'guia original sem armature modifier esta em T-pose independente. Uso para projecao Smart Cut '
          'continua HOLD ate auditor aprovar adaptador nao-destrutivo e correspondencia regional estavel.'%med)
        report['gate_b_skin_film']=gate_b
    print('CYCLE0009_GATE_B',gate_b.get('status'),flush=True)
    # ================= GATE C: fitting baseline + 2 candidates =================
    effs={}
    report['antes']={'pecas':{},'nota':'baseline = estado CYCLE-0008 salvo, reproduzido na copia fresca CYCLE0009'}
    for obj,kind in garments:
        piece,eff=piece_static(obj,kind); effs[obj.name]=eff; report['antes']['pecas'][obj.name]=piece
    report['antes']['corpo_sanidade_normais']=body_sanity()
    report['antes']['sinal_amostras_controladas']=controlled_sign()
    def self_intersections(poses_unused=None):
        out={}
        for pose in POSES:
            set_pose(pose); out[pose]={}
            for obj,kind in garments:
                solid=next(m for m in obj.modifiers if m.type=='SOLIDIFY')
                solid.show_viewport=False; bpy.context.view_layer.update()
                gv,gp,_gn=evaluated_mesh(obj)
                solid.show_viewport=True; bpy.context.view_layer.update()
                bvh=BVHTree.FromPolygons([tuple(v) for v in gv],[tuple(p) for p in gp])
                pairs=bvh.overlap(bvh)
                nonadj=[(a,b) for a,b in pairs if a<b and not set(gp[a])&set(gp[b])]
                out[pose][obj.name]={'pares_bvh_self_total':len(pairs),'nao_adjacentes':len(nonadj),
                                     'exemplos':[list(p) for p in nonadj[:10]]}
        return out
    poses_before,_,_=measure_poses(effs); report['antes']['poses']=poses_before
    report['antes']['auto_intersecao_base']=self_intersections()
    for view,pose,center,direction,ortho,res in POSE_VIEWS:
        renders[f'antes-{view}']=render(f'cycle0009-antes-{view}',pose,center,direction,ortho,res)
    for view,pose,center,direction,ortho,res in CLOSE_VIEWS:
        if 'axila' in view or 'abaixado-cava' in view:
            renders[f'antes-{view}-wireframe']=render_wireframe(f'cycle0009-antes-{view}-wireframe',pose,center,direction,ortho,res)
    base_score,base_detail=score_poses(poses_before)
    base_shell=shell_totals(poses_before); base_worst=worst_min(poses_before)
    def protected(poses):
        same=stretch2=0
        for pose in POSES:
            for obj,_k in garments:
                pc=poses[pose]['pecas'][obj.name]
                same+=sum(1 for n in pc['negativos_individuais'] if n['mesma_parte'])
                stretch2+=pc['stretch']['edges_ratio_gt2']
        return {'mesma_parte':same,'stretch_gt2':stretch2,'pior_min_mm':worst_min(poses),
                'casca':shell_totals(poses),'score':score_poses(poses)[0]}
    base_prot=protected(poses_before)
    def composite_of(prot):
        return prot['score']+5.0*max(0.0,base_worst-prot['pior_min_mm'])+2.0*prot['casca']['casca_profunda_gt1mm']+0.01*prot['casca']['bvh_solidificado_total']
    def accept_check(prot):
        tol=report['tolerancias_predeclaradas_gateC']
        checks={'pior_min_ok':prot['pior_min_mm']>=base_worst-tol['pior_min_nao_piorar_mm'],
          'casca_profunda_ok':prot['casca']['casca_profunda_gt1mm']<=base_prot['casca']['casca_profunda_gt1mm'],
          'stretch_gt2_ok':prot['stretch_gt2']<=base_prot['stretch_gt2'],
          'mesma_parte_ok':prot['mesma_parte']<=base_prot['mesma_parte'],
          'composto_melhor':composite_of(prot)<composite_of(base_prot)}
        return checks,all(checks.values())

    # ---- CYCLE-0009 C2 helpers: panel ease / underarm transition (disposable copy only) ----
    def panel_ease_cava(obj,amp_mm=2.0):
        # ease de painel: desloca basis+keys ao longo da normal de repouso, perfil gaussiano
        # centrado na cava/axila (landmarks dos bones), sem escultura anatomica pontual
        me=obj.data; vn=[Vector((0,0,0)) for _ in me.vertices]
        for poly in me.polygons:
            for vi in poly.vertices: vn[vi]+=poly.normal
        for i in range(len(vn)):
            if vn[i].length: vn[i].normalize()
        centers=[bones['upperarm_L'].head_local,bones['upperarm_R'].head_local]
        deltas=[]
        for i,v in enumerate(me.vertices):
            d=min((v.co-c).length for c in centers)
            w=math.exp(-(d/0.11)**2) if region_of('sueter',v.co,bones) in ('ombro','braco_superior','peito','costas') else 0.0
            deltas.append(vn[i]*(amp_mm/1000.0*w))
        for i,v in enumerate(me.vertices): v.co=v.co+deltas[i]
        if me.shape_keys:
            for k in me.shape_keys.key_blocks[1:]:
                for i in range(len(me.vertices)): k.data[i].co=k.data[i].co+deltas[i]
        me.update()
        return {'amp_mm':amp_mm,'vertices_movidos':sum(1 for d in deltas if d.length>1e-6),
                'max_delta_mm':round(1000*max(d.length for d in deltas),3)}
    def underarm_transition_rebuild(obj,iters=8,alpha=0.35):
        # rebuild da transicao underarm: relaxamento laplaciano restrito a banda cava/axila
        # (basis+keys com mesmo delta) + rebalanceamento de pesos upperarm<->tronco na banda
        me=obj.data; nb=neighbors_of(obj)
        band=np.array([region_of('sueter',v.co,bones) in ('ombro','braco_superior') and abs(v.co.x)>0.10 for v in me.vertices])
        R=np.array([tuple(v.co) for v in me.vertices]); orig=R.copy()
        for _ in range(iters):
            avg=np.array([R[nb[i]].mean(axis=0) if nb[i] else R[i] for i in range(len(R))])
            R[band]=R[band]*(1-alpha)+avg[band]*alpha
        delta=R-orig
        for i,v in enumerate(me.vertices): v.co=Vector(R[i])
        if me.shape_keys:
            for k in me.shape_keys.key_blocks[1:]:
                for i in range(len(me.vertices)): k.data[i].co=k.data[i].co+Vector(delta[i])
        me.update()
        names,W=get_w(obj)
        for side in ('L','R'):
            ua='upperarm_'+side
            if ua in names:
                gi=names.index(ua)
                for i in range(len(W)):
                    if band[i] and ((side=='L')==(orig[i][0]>=0)):
                        W[i,gi]*=0.82
        set_w(obj,names,W)
        return {'banda_vertices':int(band.sum()),'iteracoes':iters,'alpha':alpha,
                'max_delta_mm':round(1000*float(np.linalg.norm(delta,axis=1).max()),3),
                'pesos':'upperarm x0.82 na banda, renormalizado'}

    snap_base=snapshot_state()
    candidates={}
    # Candidate A: masked, higher same-part target, gentler frac
    ease_a=panel_ease_cava(sueter,2.0)
    run_masked(0.35,0.004,'C9A',iters=60,target_same=0.00375,target_cross=0.0025,stretch_target=1.65,defect_thresh=0.003)
    poses_a,_,_=measure_poses(effs); prot_a=protected(poses_a); chk_a,acc_a=accept_check(prot_a)
    candidates['C9A_ease_painel_cava_2mm_mais_mascarado']={'protegidos':prot_a,'checks':chk_a,'aceito':acc_a,
      'composto':round(composite_of(prot_a),3),'ease':ease_a,'log':corr['log'][-2:]}
    print('CYCLE0009_CAND_A',prot_a,chk_a,flush=True)
    snap_a=snapshot_state() if acc_a else None
    restore_state(snap_base)
    # Candidate B: localized weight smoothing axilla/arm + gentler masked
    rebuild_b=underarm_transition_rebuild(sueter)
    ease_b=panel_ease_cava(sueter,1.0)
    run_masked(0.25,0.003,'C9B',iters=60,target_same=0.0035,target_cross=0.0025,stretch_target=1.7,defect_thresh=0.00275)
    poses_b,_,_=measure_poses(effs); prot_b=protected(poses_b); chk_b,acc_b=accept_check(prot_b)
    candidates['C9B_rebuild_transicao_underarm_ease1mm_mais_mascarado']={'protegidos':prot_b,'checks':chk_b,'aceito':acc_b,
      'composto':round(composite_of(prot_b),3),'rebuild':rebuild_b,'ease':ease_b,'log':corr['log'][-4:]}
    print('CYCLE0009_CAND_B',prot_b,chk_b,flush=True)
    # choose best accepted, else restore baseline (rejected preserved above)
    winner=None
    if acc_a and acc_b:
        winner='C9A' if composite_of(prot_a)<=composite_of(prot_b) else 'C9B'
    elif acc_a: winner='C9A'
    elif acc_b: winner='C9B'
    if winner=='C9A':
        restore_state(snap_a)
    elif winner is None:
        restore_state(snap_base)
    # if winner C9B current state already B
    report['gate_c_fitting']={'baseline_protegidos':base_prot,'baseline_composto':round(composite_of(base_prot),3),
      'candidatos':candidates,'vencedor':winner,
      'nota':'candidato so mantido se todas tolerancias predeclaradas passarem e composto melhorar; senao baseline restaurado'}
    report['depois']={'pecas':{}}
    for obj,kind in garments:
        piece,eff=piece_static(obj,kind); report['depois']['pecas'][obj.name]=piece
    report['depois']['corpo_sanidade_normais']=body_sanity()
    poses_after,_,_=measure_poses(effs); report['depois']['poses']=poses_after
    report['depois']['auto_intersecao_base']=self_intersections()
    resumo={}
    for pose in POSES:
        resumo[pose]={}
        for obj,_k in garments:
            a=poses_before[pose]['pecas'][obj.name]; d=poses_after[pose]['pecas'][obj.name]
            resumo[pose][obj.name]={
              'antes':{'min_mm':a['geral_folga_interna_conhecida'].get('min_mm'),'negativos':a['negativos_vertices'],
                'bvh_base':a['intersecoes_faces_bvh_base_total'],'bvh_solidificado':a['intersecoes_faces_bvh_solidificado_total'],
                'stretch_max':a['stretch']['max_ratio'],'unknown':a['sinal_unknown_total']},
              'depois':{'min_mm':d['geral_folga_interna_conhecida'].get('min_mm'),'negativos':d['negativos_vertices'],
                'bvh_base':d['intersecoes_faces_bvh_base_total'],'bvh_solidificado':d['intersecoes_faces_bvh_solidificado_total'],
                'stretch_max':d['stretch']['max_ratio'],'unknown':d['sinal_unknown_total']}}
    report['resumo_antes_depois']=resumo
    gates={'por_pose_peca':{},'profundos_lt_menos3_total':0,'negativos_mesma_parte_total':0,
           'stretch_gt2_total':0,'bvh_solidificado_total':0,'bvh_base_total':0,'casca_por_classe_total':{}}
    for p in POSES:
        gates['por_pose_peca'][p]={}
        for o,_k in garments:
            pc=poses_after[p]['pecas'][o.name]; negs=pc['negativos_individuais']
            deep=[n for n in negs if n['folga_interna_mm']<-3]
            same=[n for n in negs if n['mesma_parte']]
            gates['por_pose_peca'][p][o.name]={'min_mm':pc['geral_folga_interna_conhecida'].get('min_mm'),
              'negativos':len(negs),'profundos_lt_menos3':len(deep),'negativos_mesma_parte':len(same),
              'negativos_individuais':negs,'stretch_max':pc['stretch']['max_ratio'],
              'stretch_gt2':pc['stretch']['edges_ratio_gt2'],'stretch_outliers_gt2':pc['stretch']['outliers_gt2_individuais'],
              'bvh_base':pc['intersecoes_faces_bvh_base_total'],'bvh_solidificado':pc['intersecoes_faces_bvh_solidificado_total'],
              'casca_por_classe':pc['classificacao_casca_solidificada']['por_classe'],'unknown':pc['sinal_unknown_total']}
            gates['profundos_lt_menos3_total']+=len(deep); gates['negativos_mesma_parte_total']+=len(same)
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
    for view,pose,center,direction,ortho,res in POSE_VIEWS:
        renders[f'depois-{view}']=render(f'cycle0009-depois-{view}',pose,center,direction,ortho,res)
    for view,pose,center,direction,ortho,res in CLOSE_VIEWS:
        if 'axila' in view or 'abaixado-cava' in view:
            renders[f'depois-{view}-wireframe']=render_wireframe(f'cycle0009-depois-{view}-wireframe',pose,center,direction,ortho,res)
    report['renders']=renders
    set_pose('repouso')
    hashes_after={o.name:mesh_hash(o) for o in [body]+[g for g,_ in garments]}
    if guide_obj is not None:
        _h=hashlib.sha256()
        for _v in guide_obj.data.vertices: _h.update(('%.6f,%.6f,%.6f;'%tuple(_v.co)).encode())
        hashes_after[guide_obj.name]=_h.hexdigest()
    report['mesh_hash_depois_copia']=hashes_after
    report['mesh_hash_mudou_na_copia']={n:hashes_before.get(n)!=hashes_after.get(n) for n in hashes_after}
    report['corpo_e_guia_intactos']=(not report['mesh_hash_mudou_na_copia'].get(body.name,True)
                                      and not report['mesh_hash_mudou_na_copia'].get('BODY_WIREFRAME_GUIDE',True))
    bpy.ops.wm.save_mainfile(filepath=str(COPY))
    report['test_copy_sha256_saved']=sha256_file(COPY)
    report['original_sha256_final']=sha256_file(ORIGINAL)
    report['cycle0007_copy_sha256_final']=sha256_file(CYCLE7_COPY)
    report['cycle0008_copy_sha256_final']=sha256_file(CYCLE8_COPY)
    report['cycle0008_preserved_final']=(report['cycle0008_copy_sha256_final']==report['cycle0008_copy_sha256_before'])
    report['original_preserved_final']=(report['original_sha256_final']==report['original_sha256_before'])
    report['cycle0007_preserved_final']=(report['cycle0007_copy_sha256_final']==report['cycle0007_copy_sha256_before'])
    assert report['original_preserved_final'] and report['cycle0007_preserved_final'] and report['cycle0008_preserved_final'],'ORIGINAL/CYCLE7/CYCLE8 MUDOU'
    out_json=OUT/f'cycle0009-metrics-{RUN_ID}.json'
    out_json.write_text(json.dumps(report,indent=1,ensure_ascii=False,sort_keys=True))
    print('CYCLE0009_DONE',RUN_ID,out_json.name,'fitting',report['fitting_status'],'winner',winner,flush=True)
main()
