# SPDX-License-Identifier: MIT
"""Garment Forge V315: MotionTake -> independent preview Action/NLA.
Allows measured 2D rigid tracks or estimated body-bone rotations.
Never modifies the original object, mesh datablock or rig.
"""
from __future__ import annotations
import json
import math
import os
from pathlib import Path
import bpy
from bpy.props import StringProperty
from bpy_extras.io_utils import ImportHelper
from mathutils import Quaternion, Vector

ALIASES = {
"GF_UpperArm_L":["upper_arm.L","LeftArm","LeftUpperArm","mixamorig:LeftArm","upperarm_l","L_UpperArm"],
"GF_Forearm_L":["forearm.L","LeftForeArm","LeftLowerArm","mixamorig:LeftForeArm","lowerarm_l"],
"GF_UpperArm_R":["upper_arm.R","RightArm","RightUpperArm","mixamorig:RightArm","upperarm_r","R_UpperArm"],
"GF_Forearm_R":["forearm.R","RightForeArm","RightLowerArm","mixamorig:RightForeArm","lowerarm_r"],
"GF_Thigh_L":["thigh.L","LeftUpLeg","LeftUpperLeg","mixamorig:LeftUpLeg"],
"GF_Shin_L":["shin.L","LeftLeg","LeftLowerLeg","mixamorig:LeftLeg"],
"GF_Thigh_R":["thigh.R","RightUpLeg","RightUpperLeg","mixamorig:RightUpLeg"],
"GF_Shin_R":["shin.R","RightLeg","RightLowerLeg","mixamorig:RightLeg"],
"GF_Spine":["spine","Spine","mixamorig:Spine","spine.001"],
}
MAX_BYTES = 16*1024*1024

def read_take(file):
    if os.path.getsize(file)>MAX_BYTES:raise ValueError("MotionTake JSON exceeds 16 MB")
    with open(file,encoding="utf-8-sig") as stream: data=json.load(stream)
    for f in ("schema_version","take_id","source","coordinate_system","frames","quality"):
        if f not in data:raise ValueError("Missing MotionTake property: "+f)
    if data["quality"].get("status")=="FAIL":
        raise ValueError("Source motion QA FAIL; review tracking before importing")
    animation=data.get("animation") or {}
    bones=animation.get("bones") or {}
    roots=animation.get("root_motion") or []
    if not bones and not roots:raise ValueError("No animation samples")
    if len(data.get("frames",[]))>6000:raise ValueError("Too many frames")
    return data,bones,roots

def _match_bone(name,armature):
    if name in armature.pose.bones:return name
    normalized={k.replace(":","").replace("_","").replace(".","").lower():k for k in armature.pose.bones.keys()}
    for candidate in ALIASES.get(name,[]):
        if candidate in armature.pose.bones:return candidate
        key=candidate.replace(":","").replace("_","").replace(".","").lower()
        if key in normalized:return normalized[key]
    return None

def _set_nla(obj,title):
    ad=obj.animation_data
    if not ad or not ad.action:raise ValueError("No Action generated")
    action=ad.action
    action.name=title
    slot=getattr(ad,"action_slot",None)
    track=ad.nla_tracks.new();track.name="GF_V315_MOTION_PREVIEW_NLA"
    strip=track.strips.new(title,1,action)
    if slot is not None and hasattr(strip,"action_slot"):strip.action_slot=slot
    ad.action=None
    return action

class GF_OT_import_motion_v315(bpy.types.Operator,ImportHelper):
    bl_idname="garment_forge.import_motion_v315"
    bl_label="Import MotionTake as Preview Action"
    bl_options={"REGISTER","UNDO"}
    filename_ext=".json"
    filter_glob:StringProperty(default="*.json",options={"HIDDEN"})
    def execute(self,context):
        preview=None
        try:
            original=context.active_object
            if original is None:raise ValueError("Select a mesh, empty or armature as animation target")
            data,bones,roots=read_take(self.filepath)
            use_bones=original.type=="ARMATURE" and bool(bones)
            if original.type not in ("MESH","EMPTY","ARMATURE"):
                raise ValueError("Unsupported target type")
            matches={src:_match_bone(src,original) for src in bones} if use_bones else {}
            mapped={src:dst for src,dst in matches.items() if dst}
            if use_bones and len(mapped)<2:
                raise ValueError("Armature bone names do not match the MotionTake; provide a compatible rig")
            if not use_bones and not roots:
                raise ValueError("Only a rig can import skeleton motion")
            preview=original.copy()
            if use_bones:preview.data=original.data.copy()
            preview.name="GF_V315_MOTION_PREVIEW_"+str(data["take_id"])[:32]
            context.collection.objects.link(preview)
            if preview.animation_data:preview.animation_data_clear()
            fps=context.scene.render.fps/context.scene.render.fps_base
            if use_bones:
                for src,dst in mapped.items():
                    bone=preview.pose.bones[dst]
                    bone.rotation_mode="QUATERNION"
                    rest=bone.bone.matrix_local.to_quaternion()
                    for sample in bones[src]:
                        ts=float(sample["timestamp_sec"])
                        rot=sample["rotation_quaternion"]
                        if not math.isfinite(ts) or not all(math.isfinite(float(v)) for v in rot):continue
                        if float(sample.get("confidence",1.0))<0.55:continue
                        q=Quaternion(rot).normalized()
                        # The source rotation describes bone direction delta in camera-aligned
                        # armature space; approximate retarget, not anatomically validated IK.
                        bone.rotation_quaternion=(rest.inverted() @ q @ rest).normalized()
                        bone.keyframe_insert(data_path="rotation_quaternion",frame=1+ts*fps,group=dst)
            else:
                preview.rotation_mode="QUATERNION"
                origin=preview.location.copy()
                scale=float(context.scene.gf_motion_scale)
                if not 0.001<=scale<=100:raise ValueError("Scene motion scale out of bounds")
                for sample in roots:
                    ts=float(sample["timestamp_sec"])
                    if not math.isfinite(ts):continue
                    loc=sample["location"]
                    rot=sample["rotation_quaternion"]
                    if len(loc)!=3 or len(rot)!=4:continue
                    if not all(math.isfinite(float(a)) for a in (*loc,*rot)):continue
                    preview.location=origin+Vector([float(x)*scale for x in loc])
                    preview.rotation_quaternion=Quaternion(rot).normalized()
                    preview.keyframe_insert(data_path="location",frame=1+ts*fps,group="GF_ROOT_MOTION")
                    preview.keyframe_insert(data_path="rotation_quaternion",frame=1+ts*fps,group="GF_ROOT_MOTION")
            action=_set_nla(preview,"GF_V315_"+str(data["take_id"])[:44])
            preview["gf_v315_source_video_sha"]=str(data["source"].get("sha256",""))
            preview["gf_v315_qa"]="HOLD_VISUAL_REVIEW_"+str(data["quality"]["status"])
            preview["gf_v315_retarget"]="camera_space_estimate" if use_bones else "normalized_image_plane"
            preview["gf_v315_bones_mapped"]=len(mapped)
            preview["gf_v315_action"]=action.name
            self.report({"WARNING"},"Motion preview Action/NLA created; visually validate all key poses and contact.")
            return {"FINISHED"}
        except Exception as ex:
            if preview and preview.name in bpy.data.objects:
                data_copy=preview.data if preview.type=="ARMATURE" else None
                bpy.data.objects.remove(preview,do_unlink=True)
                if data_copy and data_copy.users==0:bpy.data.armatures.remove(data_copy)
            self.report({"ERROR"},"GF Motion V315: "+str(ex)[:220])
            return {"CANCELLED"}
