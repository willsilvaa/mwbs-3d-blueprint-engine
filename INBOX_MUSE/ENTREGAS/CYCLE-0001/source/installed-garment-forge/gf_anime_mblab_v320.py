# SPDX-License-Identifier: MIT
"""Garment Forge V320 — MB-Lab anatomy + Anime Procedural Intelligence.
Staging-only, non-destructive.  Does not claim a finished game-ready character.
"""
from __future__ import annotations

import bpy
import math
import json
from mathutils import Vector

from .gf_anime_core_v320.character.spec import default_character_spec, validate_character_spec
from .gf_anime_core_v320.geometry.proportions import derive_dimensions
from .gf_anime_core_v320.planning.character_plan import build_character_plan


def _get_base(context):
    ob=context.active_object
    if not ob or ob.type!="MESH" or "head" not in ob.vertex_groups:
        raise ValueError("Select the original MB-Lab body mesh with a 'head' vertex group")
    arm=ob.parent
    if not arm or arm.type!="ARMATURE" or "head" not in arm.data.bones:
        raise ValueError("The selected MB-Lab mesh must be parented to its original armature")
    if ob.name.startswith("GF_V320_"):
        raise ValueError("Select the MB-Lab ORIGINAL, not an already stylized copy")
    if len(ob.data.vertices)<4000 or len(ob.vertex_groups)<20:
        raise ValueError("Selected mesh is not a verified MB-Lab anatomical base")
    if not context.scene.name.startswith("GF_V320_"):
        raise ValueError("Use a dedicated GF_V320 staging scene; source production scenes are protected")
    return ob,arm


def _material_for(source,kind):
    palette={
        "skin": ((0.73,0.48,0.40,1),.54,0),
        "sclera":((.90,.94,.97,1),.19,0),
        "iris":((.05,.30,.50,1),.23,0),
        "pupil":((.006,.016,.022,1),.12,0),
        "lash":((.025,.025,.035,1),.82,0),
        "teeth":((.92,.91,.86,1),.30,0),
        "tongue":((.50,.17,.21,1),.63,0),
        "nail":((.74,.54,.48,1),.45,0),
        "generic":((.60,.60,.63,1),.56,0),
        "cornea":((.81,.90,.98,1),.13,0)
    }
    colors,rough,met=palette[kind]
    m=bpy.data.materials.new("GF_V320_PREVIEW_"+source.name.replace(" ","_")[:42])
    m.use_nodes=True
    bs=next(n for n in m.node_tree.nodes if n.type=="BSDF_PRINCIPLED")
    bs.inputs["Base Color"].default_value=colors
    bs.inputs["Roughness"].default_value=rough
    bs.inputs["Metallic"].default_value=met
    if kind=="cornea":
        bs.inputs["Alpha"].default_value=.16
        bs.inputs["Transmission Weight"].default_value=.36
    m["GF_V320_STATUS"]="PREVIEW_FALLBACK_TO_AVOID_MISSING_MBLAB_TEXTURES"
    return m


def _remap_materials(body):
    mats=[]
    for material in list(body.data.materials):
        name=material.name.lower() if material else ""
        if "eyelash" in name:kind="lash"
        elif "cornea" in name:kind="cornea"
        elif "pupil" in name:kind="pupil"
        elif "iris" in name:kind="iris"
        elif "human_eyes" in name:kind="sclera"
        elif "skin" in name:kind="skin"
        elif "teeth" in name:kind="teeth"
        elif "tongue" in name:kind="tongue"
        elif "nail" in name:kind="nail"
        else:kind="generic"
        mats.append(_material_for(material,kind))
    for index,m in enumerate(mats):
        body.data.materials[index]=m
    return len(mats)


def _scan_eye_material_vertices(body):
    eye_materials=set()
    for i,material in enumerate(body.data.materials):
        n=material.name.lower() if material else ""
        if any(k in n for k in ("iris","cornea","pupil","eyelash","human_eyes")):
            eye_materials.add(i)
    # Material names are preview remapped, so original indices are also carried in metadata.
    if not eye_materials:
        eye_materials={0,2,3,4,5}
    return {idx for face in body.data.polygons if face.material_index in eye_materials
                for idx in face.vertices}


def _make_key(body,name):
    if body.data.shape_keys is None:
        body.shape_key_add(name="Basis",from_mix=False)
    key=body.shape_key_add(name=name,from_mix=False)
    key.value=1.0
    return key


def _mesh_copy(base,armature,coll):
    newrig=armature.copy()
    newrig.data=armature.data.copy()
    newrig.name="GF_V320_ANIME_MBLAB_RIG"
    coll.objects.link(newrig)
    if newrig.animation_data:
        newrig.animation_data_clear()
    newbody=base.copy()
    newbody.data=base.data.copy()
    newbody.name="GF_V320_ANIME_MBLAB_BODY"
    coll.objects.link(newbody)
    newbody.parent=newrig
    newbody.matrix_parent_inverse=base.matrix_parent_inverse.copy()
    newbody.matrix_basis=base.matrix_basis.copy()
    for mod in newbody.modifiers:
        if mod.type=="ARMATURE" and getattr(mod,"object",None)==armature:
            mod.object=newrig
        # Preserve armature and weight topology; turn off corrective/displace
        # only on preview copy if MB-Lab source requires missing texture/shape data.
        if mod.type=="DISPLACE":
            mod.show_viewport=False
            mod.show_render=False
    newbody["GF_V320_SOURCE_OBJECT"]=base.name
    newbody["GF_V320_SOURCE_ARMATURE"]=armature.name
    newbody["GF_V320_PRESERVE_ORIGINAL"]=True
    return newbody,newrig


def _apply_anime_keys(body,arm,head_ratio,eyes_ratio,jaw_ratio):
    head_group=body.vertex_groups["head"].index
    neck=arm.data.bones.get("neck")
    skull=arm.data.bones.get("head")
    if not neck or not skull:raise ValueError("MB-Lab lacks head/neck bone landmarks")
    neckz=float(neck.tail_local.z)
    skull_top=float(skull.tail_local.z)
    pivot=Vector((float(skull.head_local.x),float(skull.head_local.y),neckz))
    eye_vert=set()
    indexset=set()
    for i,material in enumerate(body.data.materials):
        n=material.name.lower()
        if any(k in n for k in ("iris","cornea","pupil","lash","sclera","human_eyes")):indexset.add(i)
    for poly in body.data.polygons:
        if poly.material_index in indexset:eye_vert.update(poly.vertices)
    eye_l=[body.data.vertices[i].co for i in eye_vert if body.data.vertices[i].co.x<0]
    eye_r=[body.data.vertices[i].co for i in eye_vert if body.data.vertices[i].co.x>=0]
    if not eye_l or not eye_r:raise ValueError("MB-Lab eye/material regions not recognized")
    eyes={}
    for side,pts in ((-1,eye_l),(1,eye_r)):
        eyes[side]=Vector(tuple(sum(p[i] for p in pts)/len(pts) for i in range(3)))
    khead=_make_key(body,"GF_ANIME_HEAD_PROPORTION")
    keyes=_make_key(body,"GF_ANIME_EYE_PROPORTION")
    kjaw=_make_key(body,"GF_ANIME_JAW_TAPER")
    head_affected=eye_affected=jaw_affected=0
    for v in body.data.vertices:
        p=v.co.copy()
        w=0.0
        for g in v.groups:
            if g.group==head_group:
                w=g.weight
                break
        w=max(0.0,min(w,1.0))
        if w>0:
            delta=p-pivot
            khead.data[v.index].co=Vector((pivot.x+delta.x*(1.0+(head_ratio-1)*w),
              pivot.y+delta.y*(1.0+.63*(head_ratio-1)*w),
              pivot.z+delta.z*(1.0+1.1*(head_ratio-1)*w)))
            head_affected+=1
            if p.z<skull_top:
                strength=w*max(0.0,min((skull_top-p.z)/.17,1.0))
                kjaw.data[v.index].co=Vector((p.x*(1.0-jaw_ratio*strength),p.y,p.z))
                jaw_affected+=1
        if v.index in eye_vert:
            ctr=eyes[-1 if p.x<0 else 1]
            q=p-ctr
            keyes.data[v.index].co=Vector((ctr.x+q.x*eyes_ratio,
                ctr.y+q.y*(1.0+.3*(eyes_ratio-1)),
                ctr.z+q.z*eyes_ratio))
            eye_affected+=1
    for key in (khead,keyes,kjaw):key.value=1.0
    return dict(head_vertices=head_affected,eye_vertices=eye_affected,
                jaw_vertices=jaw_affected,bone_neck_z=neckz,eye_landmarks={
                "L":tuple(eyes[-1]),"R":tuple(eyes[1])})


def _hair_cap(body,coll):
    # Separate removable module is mechanically and stylistically legitimate.
    # Elliptical extrusion with shared vertices, not loose disconnected spheres.
    vs=[]
    N=40
    rings=[(1.626,.094,.101,-.040),(1.657,.105,.114,-.040),
           (1.700,.102,.109,-.038),(1.735,.073,.084,-.035),
           (1.756,.007,.012,-.032)]
    for z,rx,ry,cy in rings:
        for i in range(N):
            a=math.tau*i/N
            vs.append((rx*math.cos(a),cy+ry*math.sin(a),z))
    faces=[]
    for j in range(len(rings)-1):
        for i in range(N):
            faces.append((j*N+i,j*N+(i+1)%N,(j+1)*N+(i+1)%N,(j+1)*N+i))
    faces.append(tuple(reversed(range(N))))
    faces.append(tuple((len(rings)-1)*N+i for i in range(N)))
    mesh=bpy.data.meshes.new("GF_V320_ANIME_HAIR_CAP_LOFT")
    mesh.from_pydata(vs,[],faces)
    mesh.update()
    for poly in mesh.polygons:
        poly.use_smooth=(len(poly.vertices)==4)
    uv=mesh.uv_layers.new(name="GF_ANIME_HAIR_UV")
    for poly in mesh.polygons:
        for li in poly.loop_indices:
            vertex=mesh.vertices[mesh.loops[li].vertex_index].co
            u=(math.atan2(vertex.y+.04,vertex.x)/math.tau)%1.0
            v=(vertex.z-1.626)/(.130)
            uv.data[li].uv=(u,max(0.0,min(1.0,v)))
    mat=bpy.data.materials.new("GF_V320_ANIME_HAIR_PBR_VIOLET")
    mat.use_nodes=True
    bs=next(n for n in mat.node_tree.nodes if n.type=="BSDF_PRINCIPLED")
    bs.inputs["Base Color"].default_value=(.075,.028,.145,1)
    bs.inputs["Roughness"].default_value=.36
    mesh.materials.append(mat)
    obj=bpy.data.objects.new("GF_V320_ANIME_HAIR_CAP",mesh)
    coll.objects.link(obj)
    obj.parent=body.parent
    world=obj.matrix_world.copy()
    obj.parent_type="BONE"
    obj.parent_bone="head"
    obj.matrix_world=world
    smooth=obj.modifiers.new("GF_V320_SMOOTH_CAP_PREVIEW","SUBSURF")
    smooth.levels=1
    smooth.render_levels=1
    obj["GF_V320_STATUS"]="STYLIZED_BONE_BOUND_HAIR_CAP; BANGS_AND_GROOM_PENDING"
    return obj


def _stylize(context):
    src,arm=_get_base(context)
    props=context.scene
    spec=default_character_spec()
    spec["proportions"]["height"]=1.69
    spec["proportions"]["head_to_body_ratio"]=float(props.gf_anime_head_ratio)
    validate_character_spec(spec)
    dims=derive_dimensions(spec)
    plan=build_character_plan(spec)
    coll=bpy.data.collections.new("GF_V320_ANIME_MBLAB_PREVIEW")
    context.scene.collection.children.link(coll)
    body,rig=_mesh_copy(src,arm,coll)
    try:
        count=_remap_materials(body)
        head_gid=body.vertex_groups["head"].index
        head_zs=[v.co.z for v in body.data.vertices if any(g.group==head_gid and g.weight>=.45 for g in v.groups)]
        if len(head_zs)<50:raise ValueError("MB-Lab head region insufficient for measured proportions")
        observed=max(head_zs)-min(head_zs)
        effective=max(float(props.gf_anime_head_scale),min(1.4,float(dims["head_height"])/observed))
        metrics=_apply_anime_keys(body,rig,effective,
                                  float(props.gf_anime_eye_scale),
                                  float(props.gf_anime_jaw_narrow))
        hair=_hair_cap(body,coll) if props.gf_anime_make_hair else None
    except Exception:
        for ob in list(coll.objects):
            data=ob.data
            bpy.data.objects.remove(ob,do_unlink=True)
            if data and data.users==0:
                if isinstance(data,bpy.types.Mesh):bpy.data.meshes.remove(data)
                elif isinstance(data,bpy.types.Armature):bpy.data.armatures.remove(data)
        bpy.data.collections.remove(coll)
        raise
    body["GF_V320_MODULE"]="ANIME_PROCEDURAL_INTELLIGENCE"
    body["GF_V320_STATUS"]="STYLIZED_MBLAB_PREVIEW_NOT_FINAL"
    body["GF_V320_DIMENSIONS_ESTIMATE"]=json.dumps(dims)
    body["GF_V320_BUILD_PLAN"]=json.dumps(plan)
    body["GF_V320_QA_METRICS"]=json.dumps(metrics)
    body["GF_V320_SHADER_SLOTS"]=count
    body["GF_V320_OBSERVED_HEAD_HEIGHT"]=observed
    body["GF_V320_TARGET_HEAD_HEIGHT"]=dims["head_height"]
    body["GF_V320_EFFECTIVE_HEAD_SCALE"]=effective
    body["GF_V320_STAGING_NO_UNITY_EXPORT"]=True
    context.view_layer.objects.active=body
    bpy.ops.object.select_all(action="DESELECT")
    body.select_set(True)
    return body,rig,hair,metrics


class GF_OT_anime_mblab_init_v320(bpy.types.Operator):
    bl_idname="garment_forge.anime_mblab_init_v320"
    bl_label="Create MB-Lab Base (Staging)"
    bl_description="Initialize MB-Lab anatomy inside a GF_V320 isolated scene, without touching production assets"
    bl_options={"REGISTER","UNDO"}
    def execute(self,context):
        try:
            if not context.scene.name.startswith("GF_V320_"):
                raise ValueError("Create/switch to a GF_V320 staging scene before generating")
            if "MBLab" not in context.preferences.addons:
                raise ValueError("MB-Lab is not enabled")
            if any(o.type=="MESH" and "head" in o.vertex_groups for o in context.scene.objects):
                raise ValueError("Staging scene already has an MB-Lab body; select it to stylize")
            before=set(o.name for o in context.scene.objects)
            result=bpy.ops.mbast.init_character()
            if "FINISHED" not in result:raise ValueError("MB-Lab did not finish initializing")
            new=[o for o in context.scene.objects if o.name not in before and o.type=="MESH"]
            if len(new)!=1 or "head" not in new[0].vertex_groups:
                raise ValueError("New MB-Lab body was not uniquely identified")
            bpy.ops.object.select_all(action="DESELECT")
            context.view_layer.objects.active=new[0];new[0].select_set(True)
            self.report({"INFO"},"MB-Lab body generated in staging; select Anime Stylize Copy")
            return {"FINISHED"}
        except Exception as e:
            self.report({"ERROR"},"MB-Lab init: "+str(e)[:200]);return {"CANCELLED"}


class GF_OT_anime_mblab_stylize_v320(bpy.types.Operator):
    bl_idname="garment_forge.anime_mblab_stylize_v320"
    bl_label="Stylize MB-Lab Anime (Copy)"
    bl_description="Make a separate anime body/rig copy with shape keys and procedural hair from selected MB-Lab source"
    bl_options={"REGISTER","UNDO"}
    def execute(self,context):
        try:
            body,rig,hair,metrics=_stylize(context)
            self.report({"WARNING"},"Anime staging generated: %d head, %d eye verts. Visual/rig QA pending."%
                        (metrics["head_vertices"],metrics["eye_vertices"]))
            return {"FINISHED"}
        except Exception as e:
            self.report({"ERROR"},"GF Anime V320: "+str(e)[:220]);return {"CANCELLED"}
