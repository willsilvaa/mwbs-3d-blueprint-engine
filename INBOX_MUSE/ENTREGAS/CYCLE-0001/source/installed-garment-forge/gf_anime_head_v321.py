# SPDX-License-Identifier: MIT
"""Garment Forge V321: MB-Lab scanned neck -> anime head wireframe -> connected extrusion.
The neck scan is measured from MB-Lab. Head outlines are PARAMETRIC until
licensed frontal and profile anime reference images are provided/calibrated.
Not a reconstruction of uninspected video frames or a final face rig.
"""
from __future__ import annotations
import bpy
import bmesh
import math
import json
from mathutils import Vector
from bpy.props import FloatProperty
from pathlib import Path
from .gf_tools_ui_v315 import _run_engine

CUT_Z = 1.452
SCAN_TEXT = "GF_V321_HEAD_WIREFRAME_JOB_JSON"
SCAN_OBJ = "GF_V321_HEAD_SCANNER_WIREFRAME"
COLL_NAME = "GF_V321_SCANNED_HEAD_AND_NECK"
N = 30
# section at normalized head-height, halfwidth, halfdepth, y-center.
PROFILE = (
    (0.032,.062,.060,-.032),(0.070,.076,.077,-.039),
    (0.116,.093,.092,-.040),(0.180,.109,.105,-.041),
    (0.250,.116,.113,-.042),(0.320,.123,.118,-.043),
    (0.395,.127,.121,-.044),(0.470,.131,.123,-.044),
    (0.535,.134,.125,-.042),(0.598,.135,.125,-.041),
    (0.663,.134,.122,-.040),(0.725,.130,.118,-.038),
    (0.785,.121,.112,-.036),(0.832,.111,.102,-.035),
    (0.875,.098,.091,-.034),(0.913,.080,.076,-.033),
    (0.944,.057,.055,-.031),(0.972,.029,.029,-.030),
    (0.990,.006,.007,-.029)
)

def _source(scene):
    if not scene.name.startswith("GF_V320_") and not scene.name.startswith("GF_V321_"):
        raise ValueError("Use an isolated GF_V320/GF_V321 staging scene")
    base=bpy.data.objects.get("f_af01")
    rig=bpy.data.objects.get("f_af01_skeleton")
    if not base or not rig or base.type!="MESH" or rig.type!="ARMATURE":
        raise ValueError("MB-Lab source body and skeleton not found")
    if base.parent!=rig or "head" not in base.vertex_groups:
        raise ValueError("The MB-Lab source body/rig linkage is missing")
    return base,rig

def _bisect_boundary(bm,cut):
    bmesh.ops.bisect_plane(bm,geom=list(bm.verts)+list(bm.edges)+list(bm.faces),
                          dist=.000001,plane_co=(0,0,cut),plane_no=(0,0,1),
                          clear_outer=True,clear_inner=False)
    edges=[e for e in bm.edges if e.is_boundary and
           all(abs(v.co.z-cut)<.00015 for v in e.verts)]
    if not 20<=len(edges)<=100:raise ValueError("Neck scan loop edge count invalid: "+str(len(edges)))
    adj={}
    for e in edges:
        a,b=e.verts
        adj.setdefault(a,[]).append(b)
        adj.setdefault(b,[]).append(a)
    if len(adj)!=len(edges) or any(len(q)!=2 for q in adj.values()):
        raise ValueError("Neck scan is not one clean closed ring")
    first=min(adj,key=lambda v:(v.co.x,v.co.y))
    ring=[first];previous=None;current=first
    for i in range(len(adj)-1):
        candidates=[q for q in adj[current] if q!=previous]
        nxt=candidates[0]
        if nxt in ring:raise ValueError("Neck boundary loops or self-intersects")
        ring.append(nxt);previous,current=current,nxt
    if first not in adj[current]:raise ValueError("Neck contour not cyclic")
    area=sum(ring[i].co.x*ring[(i+1)%len(ring)].co.y -
             ring[(i+1)%len(ring)].co.x*ring[i].co.y for i in range(len(ring)))
    if area<0:ring.reverse()
    return ring

def _profile_from_sources(neck,head_height,references=None,cut=CUT_Z):
    xs=[p[0] for p in neck];ys=[p[1] for p in neck]
    center=Vector(((max(xs)+min(xs))/2,(max(ys)+min(ys))/2,cut))
    rx=max(xs)-center.x;ry=max(ys)-center.y
    if not .035<rx<.09 or not .025<ry<.08:
        raise ValueError("MB-Lab scanned neck radius is outside expected anatomy")
    # The angular coordinates, seam orientation, and vertex count come from
    # the actual neck edge loop, not a generic premade 3D head mesh.
    angles=[math.atan2((p[1]-center.y)/ry,(p[0]-center.x)/rx) for p in neck]
    loops=[]
    for k,(h,wx,dy,cy) in enumerate(PROFILE):
        if references:
            views=references.get("views") or {}
            f=views.get("front")
            side=views.get("side")
            blend=max(0.,min(1.,(h-.015)/.27))
            if f:
                idx=min(len(f["samples"])-1,max(0,round(h*(len(f["samples"])-1))))
                width=f["samples"][idx][1]*(head_height/f["height_px"])
                if .016<width<.23: wx=(1-blend)*wx+blend*width
            if side:
                idx=min(len(side["samples"])-1,max(0,round(h*(len(side["samples"])-1))))
                depth=side["samples"][idx][1]*(head_height/side["height_px"])
                centerline=side["samples"][idx][0]*(head_height/side["height_px"])
                if .015<depth<.20: dy=(1-blend)*dy+blend*depth
                if abs(centerline)<.15:cy=(1-blend)*cy+blend*(-.042+centerline)
        z=cut+h*head_height
        segment=[]
        for a in angles:
            x=wx*math.cos(a);y=cy+dy*math.sin(a)
            if math.sin(a)<-.4:
                front=-math.sin(a)
                # Nose and mouth are deformations of the head skin, not cubes.
                nose=math.exp(-((x/.033)**2+((h-.38)/.078)**2))*0.014
                lips=math.exp(-((x/.051)**2+((h-.208)/.046)**2))*0.004
                brow=math.exp(-(((abs(x)-.053)/.026)**2+((h-.52)/.035)**2))*0.003
                eye_socket=math.exp(-(((abs(x)-.052)/.034)**2+((h-.465)/.043)**2))*0.006
                y+=front*(-nose-lips-brow+eye_socket)
            segment.append([round(x,7),round(y,7),round(z,7)])
        loops.append(segment)
    if not 20<=len(neck)<=100:raise ValueError("Unexpected MB-Lab neck scan resolution")
    return loops,center,angles

def _landmark_guides(loops,height,cut=CUT_Z):
    def surface(x,h):
        idx=min(range(len(PROFILE)),key=lambda j:abs(PROFILE[j][0]-h))
        (_,rx,ry,cy)=PROFILE[idx]
        front=cy-ry*math.sqrt(max(.06,1-(x/rx)**2))
        return float(front-.003)
    features={}
    for side,name in ((-1,"left"),(1,"right")):
        cx=side*.052
        points=[]
        for i in range(17):
            a=i*math.tau/16
            x=cx+.033*math.cos(a)
            h=.466+.040*math.sin(a)
            points.append([x,surface(x,h)-.003,cut+h*height])
        features["anime_eye_"+name]=points
        brow=[]
        for i in range(9):
            x=cx+(i-4)*.009
            h=.535+.015*(1-abs(i-4)/4)
            brow.append([x,surface(x,h)-.003,cut+h*height])
        features["eyebrow_"+name]=brow
    features["nose_bridge"]=[[0,surface(0,h)-.013*(1-abs(h-.4)/.25),cut+h*height]
                           for h in (.34,.39,.43,.47,.52)]
    features["mouth_line"]=[[x,surface(x,.224)-.003,cut+(.223+.010*math.cos(x/.052*math.pi))*height]
                           for x in (-.051,-.035,-.017,0,.017,.035,.051)]
    features["anime_hairline"]=[[p[0]*1.02,p[1]-.001,p[2]+.003]
                                for p in loops[12]]
    return features

def _scan_body_and_build_job(scene):
    base,rig=_source(scene)
    neck_bone=rig.data.bones.get("neck")
    if neck_bone is None:raise ValueError("MB-Lab does not contain neck bone")
    cut=round(float(neck_bone.head_local.z+(neck_bone.tail_local.z-neck_bone.head_local.z)*.328),6)
    bm=bmesh.new();bm.from_mesh(base.data)
    try:
        boundary=_bisect_boundary(bm,cut)
        neck=[list(map(float,v.co)) for v in boundary]
    finally:bm.free()
    measured_height=max(v.co.z for v in base.data.vertices)
    height=float(scene.gf_v321_head_height)
    if not .23<=height<=.37:raise ValueError("Anime head height outside QA bounds")
    references=None
    front_path=(scene.gf_v321_front_image or "").strip()
    side_path=(scene.gf_v321_side_image or "").strip()
    if side_path and not front_path:
        raise ValueError("Supply a front head image before the optional side image")
    if front_path:
        root=Path(bpy.data.filepath).parent if bpy.data.filepath else Path.home()
        outfile=root/"GF_V321_JOBS"/"anime_head_silhouette_scan_v321.json"
        argv=["--front",bpy.path.abspath(front_path),
              "--out",str(outfile),"--height-m",str(height)]
        if side_path:argv+=["--side",bpy.path.abspath(side_path)]
        _run_engine(scene,"gf_anime_head_ref_scanner_v321.py",argv,timeout=85)
        references=json.loads(outfile.read_text(encoding="utf8"))
    loops,center,angles=_profile_from_sources(neck,height,references,cut)
    features=_landmark_guides(loops,height,cut)
    job={
     "schema_version":"0.2.1",
     "job_id":"GF_V321_NECKSCAN_ANIME_HEAD",
     "method":"MB-Lab measured neck loop + parametric anime multi-contour wireframe",
     "reference_video":"https://youtube.com/watch?v=4bWhzdTMAkE",
     "reference_video_frames_analyzed":False,
     "head_reference_source":"FRONT_SIDE_SILHOUETTE_WITH_MBLAB_NECK" if references else "PARAMETRIC_NOT_IMAGE_SCANNED",
     "image_scan":references,
     "frontend_and_profile_images":None,
     "cut_plane_z_m":cut,"head_height_m":height,"measured_body_height_m":measured_height,
     "neck_ring":neck,
     "head_rings":loops,
     "anatomical_landmarks":features,
     "vertex_count_per_ring":len(neck),
     "qa":{"state":"WIREFRAME_READY",
           "provenance":"MB-Lab neck OBSERVED; head outer silhouettes OBSERVED/APPROX" if references else "MB-Lab neck OBSERVED; anime skull contours INFERRED",
           "face_mesh":"NOT_BUILT_YET",
           "visual_match_reference":"HOLD",
           "limits":["YouTube video not decoded","No calibrated anime front/side views",
                     "Eyes/mouth/hair not full rigged animation"]}}
    return job

def _scanner_mesh(scene,job):
    if bpy.data.objects.get(SCAN_OBJ):raise ValueError("Scanner wireframe already exists")
    coll=bpy.data.collections.get(COLL_NAME)
    if coll is None:
        coll=bpy.data.collections.new(COLL_NAME)
        scene.collection.children.link(coll)
    loops=[job["neck_ring"]]+job["head_rings"]
    verts=[tuple(p) for loop in loops for p in loop]
    edges=[]
    n=job["vertex_count_per_ring"]
    for section in range(len(loops)):
        for j in range(n):
            edges.append((section*n+j,section*n+(j+1)%n))
            if section:
                edges.append(((section-1)*n+j,section*n+j))
    # Real wireframe guides for eyes, brows, nose, mouth, hairline.
    for feature,points in job["anatomical_landmarks"].items():
        start=len(verts)
        verts.extend([tuple(p) for p in points])
        for j in range(len(points)-1):edges.append((start+j,start+j+1))
        if feature.startswith("anime_eye"):edges.append((start+len(points)-1,start))
    mesh=bpy.data.meshes.new("GF_V321_WIRE_SCAN_GUIDES_MESH")
    mesh.from_pydata(verts,edges,[]);mesh.update()
    ob=bpy.data.objects.new(SCAN_OBJ,mesh)
    coll.objects.link(ob)
    ob.display_type="WIRE";ob.show_in_front=True
    ob.color=(.03,.90,.79,1)
    ob["GF_V321_PROVENANCE"]=job["qa"]["provenance"]
    ob["GF_V321_STAGE"]="FIRST scanner; no modeled head until Build is called"
    return ob

def scan(context):
    scene=context.scene
    if bpy.data.texts.get(SCAN_TEXT):
        raise ValueError("Existing scanner data; change scene or remove old preview intentionally")
    job=_scan_body_and_build_job(scene)
    guide=_scanner_mesh(scene,job)
    text=bpy.data.texts.new(SCAN_TEXT)
    text.write(json.dumps(job,ensure_ascii=False,indent=2))
    scene["GF_V321_SCAN_TEXT_NAME"]=SCAN_TEXT
    return job,guide

def _clone_source(src,rig,coll):
    copyrig=rig.copy();copyrig.data=rig.data.copy()
    copyrig.name="GF_V321_ANIME_ARMATURE"
    coll.objects.link(copyrig)
    if copyrig.animation_data:copyrig.animation_data_clear()
    body=src.copy();body.data=src.data.copy()
    body.name="GF_V321_BODY_NECK_HEAD_ONEPIECE"
    coll.objects.link(body)
    body.parent=copyrig
    body.matrix_parent_inverse=src.matrix_parent_inverse.copy()
    body.matrix_basis=src.matrix_basis.copy()
    for mod in body.modifiers:
        if mod.type=="ARMATURE" and mod.object==rig:
            mod.object=copyrig
    return body,copyrig

def build(context):
    scene=context.scene
    src,rig=_source(scene)
    txt=bpy.data.texts.get(SCAN_TEXT)
    if not txt:raise ValueError("First run Scan Head Wireframe")
    job=json.loads(txt.as_string())
    if job.get("head_reference_source") not in ("PARAMETRIC_NOT_IMAGE_SCANNED","FRONT_SIDE_SILHOUETTE_WITH_MBLAB_NECK"): 
        raise ValueError("Unrecognized scanner source")
    if bpy.data.objects.get("GF_V321_BODY_NECK_HEAD_ONEPIECE"):
        raise ValueError("This scene already has a V321 reconstruction")
    coll=bpy.data.collections.get(COLL_NAME)
    if not coll:raise ValueError("Scanner collection missing")
    body,copyrig=_clone_source(src,rig,coll)
    try:
        mesh=body.data
        skin=bpy.data.materials.get("GF_V321_ANIME_SKIN_PREVIEW_PBR")
        if skin is None:
            skin=bpy.data.materials.new("GF_V321_ANIME_SKIN_PREVIEW_PBR")
            skin.use_nodes=True
            bs=next(n for n in skin.node_tree.nodes if n.type=="BSDF_PRINCIPLED")
            bs.inputs["Base Color"].default_value=(.72,.47,.40,1)
            bs.inputs["Roughness"].default_value=.50
        skin_index=len(mesh.materials)
        mesh.materials.append(skin)
        bm=bmesh.new();bm.from_mesh(mesh)
        try:
            boundary=_bisect_boundary(bm,job["cut_plane_z_m"])
            scan=job["neck_ring"]
            choices=list(boundary)
            ordered=[]
            for p in scan:
                if not choices:raise ValueError("Boundary matching incomplete")
                near=min(choices,key=lambda v:(v.co-Vector(p)).length_squared)
                if (near.co-Vector(p)).length>.0004:
                    raise ValueError("Scanned neck vertices no longer match source mesh")
                choices.remove(near);ordered.append(near)
            deform=bm.verts.layers.deform.verify()
            head_gid=body.vertex_groups["head"].index
            neck_gid=body.vertex_groups["neck"].index
            head_height=job["head_height_m"]
            uv=bm.loops.layers.uv.get("GF_V321_HEAD_GUIDE_UV")
            if uv is None:uv=bm.loops.layers.uv.new("GF_V321_HEAD_GUIDE_UV")
            prev=ordered
            section_count=0
            n=len(ordered)
            for k,section in enumerate(job["head_rings"]):
                next_ring=[]
                t=(k+1)/len(job["head_rings"])
                for p in section:
                    v=bm.verts.new(tuple(p))
                    v[deform][head_gid]=min(1.,.28+t*1.8)
                    if t<.3:v[deform][neck_gid]=max(0.,.6*(1-t/.3))
                    next_ring.append(v)
                for j in range(len(ordered)):
                    f=bm.faces.new((prev[j],prev[(j+1)%len(prev)],
                                    next_ring[(j+1)%len(next_ring)],next_ring[j]))
                    f.material_index=skin_index
                    # Correct UV seam at loop N-1 -> 0.
                    for loop,u,vcoord in zip(f.loops,(j/n,(j+1)/n,(j+1)/n,j/n),
                                             ((k)/len(job["head_rings"]),)*2+
                                             ((k+1)/len(job["head_rings"]),)*2):
                        loop[uv].uv=(u,vcoord)
                    section_count+=1
                prev=next_ring
            cap=bm.faces.new(tuple(prev))
            cap.material_index=skin_index
            for li in cap.loops:
                li[uv].uv=(.5+li.vert.co.x/.05*.45,
                            .5+li.vert.co.y/.06*.45)
            bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
            loose=[v for v in bm.verts if not v.link_edges]
            deg=[f for f in bm.faces if f.calc_area()<1e-11]
            # Outer face shell has no raw cut boundary after a fully stitched head.
            open_edges=[e for e in bm.edges if e.is_boundary]
            if open_edges or loose or deg:
                raise ValueError("Topology QA failed: %d boundaries/%d loose/%d degenerate"%
                                 (len(open_edges),len(loose),len(deg)))
            bm.to_mesh(mesh)
        finally:bm.free()
        mesh.update()
        body["GF_V321_WIRE_SCAN_SOURCE"]=SCAN_TEXT
        body["GF_V321_STITCHED_HEAD_FACES"]=section_count+1
        body["GF_V321_FACE_STATE"]="PARAMETRIC_BLOCKOUT_FROM_MEASURED_NECK_AND_WIRE_GUIDES"
        body["GF_V321_REFERENCE_STATUS"]="NO_CALIBRATED_FRONT_SIDE_REFERENCE_AVAILABLE"
        body["GF_V321_UV_STATUS"]="HEAD_GUIDE_UV_SEPARATE_FROM_ORIGINAL_BODY; ATLAS_PENDING"
        body["GF_V321_EXPORT_GATE"]="HOLD"
        return body,copyrig
    except:
        data=body.data
        bpy.data.objects.remove(body,do_unlink=True)
        if data.users==0:bpy.data.meshes.remove(data)
        armdata=copyrig.data
        bpy.data.objects.remove(copyrig,do_unlink=True)
        if armdata.users==0:bpy.data.armatures.remove(armdata)
        raise

class GF_OT_anime_wireframe_scan_v321(bpy.types.Operator):
    bl_idname="garment_forge.anime_wireframe_scan_v321"
    bl_label="1 • Scan Anime Head Wireframe"
    bl_options={"REGISTER","UNDO"}
    def execute(self,context):
        try:
            job,guide=scan(context)
            self.report({"INFO"},"Scanned MB-Lab neck %d verts; generated %d anime wireframe loops"%(len(job["neck_ring"]),len(job["head_rings"])))
            return {"FINISHED"}
        except Exception as exc:
            self.report({"ERROR"},"Anime wire scan: "+str(exc)[:200])
            return {"CANCELLED"}

class GF_OT_anime_build_from_wireframe_v321(bpy.types.Operator):
    bl_idname="garment_forge.anime_build_from_wireframe_v321"
    bl_label="2 • Extrude Head from Scanned Wireframe"
    bl_options={"REGISTER","UNDO"}
    def execute(self,context):
        try:
            body,rig=build(context)
            self.report({"WARNING"},"Body/head connected from neck: %d verts. Eyes, hair and expressions need further QA."%len(body.data.vertices))
            return {"FINISHED"}
        except Exception as exc:
            self.report({"ERROR"},"Anime head extrusion: "+str(exc)[:200])
            return {"CANCELLED"}
