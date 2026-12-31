# SPDX-License-Identifier: MIT
"""V314: safe motion-take-to-Action Blender adapter.
The video pose detector, tracking, 3D solver, and retarget remain NOT IMPLEMENTED.
Input must already contain explicit armature-local quaternion animation by bone.
"""
import json
import math
import os
import re
import bpy
from bpy_extras.io_utils import ImportHelper
from bpy.props import StringProperty
from mathutils import Quaternion

MAX_TAKE_BYTES = 8 * 1024 * 1024

def parse_motion_take(filepath):
    if os.path.getsize(filepath) > MAX_TAKE_BYTES:
        raise ValueError("Motion take maior que 8 MB")
    with open(filepath, "r", encoding="utf-8-sig") as stream:
        data = json.load(stream)
    if not isinstance(data, dict):
        raise ValueError("Take deve ser objeto JSON")
    for k in ("schema_version", "take_id", "source", "coordinate_system", "frames", "quality"):
        if k not in data:
            raise ValueError("Campo ausente: " + k)
    source = data["source"]
    if not isinstance(source, dict) or not re.fullmatch(r"[a-fA-F0-9]{64}", str(source.get("sha256", ""))):
        raise ValueError("Hash SHA-256 do vídeo ausente ou inválido")
    quality = data["quality"]
    if not isinstance(quality, dict):
        raise ValueError("quality inválido")
    animation = data.get("animation")
    if not isinstance(animation, dict) or not isinstance(animation.get("bones"), dict) or not animation["bones"]:
        raise ValueError("A detecção de vídeo ainda não foi implementada: animation.bones ausente")
    all_bones = {}
    for bone_name, keys in animation["bones"].items():
        if not isinstance(bone_name, str) or not isinstance(keys, list) or not 1 <= len(keys) <= 10000:
            raise ValueError("Nome do osso ou quantidade de keyframes inválida")
        filtered = []
        prev_t = -1.0
        for k in keys:
            if not isinstance(k, dict):
                raise ValueError("Keyframe inválido")
            t = float(k.get("timestamp_sec", -1))
            q = k.get("rotation_quaternion")
            if t <= prev_t or not math.isfinite(t) or t < 0 or t > 14400:
                raise ValueError("Timestamps não crescentes ou inválidos")
            if not isinstance(q, list) or len(q) != 4:
                raise ValueError("rotation_quaternion deve ser [w,x,y,z]")
            rot = [float(v) for v in q]
            if not all(math.isfinite(v) for v in rot) or sum(v*v for v in rot) < 1e-10:
                raise ValueError("Quaternion inválido")
            filtered.append((t, Quaternion(rot).normalized()))
            prev_t = t
        all_bones[bone_name] = filtered
    if len(all_bones) > 240:
        raise ValueError("Excesso de ossos")
    return data, all_bones

class GF_OT_import_motion_take(bpy.types.Operator, ImportHelper):
    """Create isolated armature preview from previously analyzed motion JSON"""
    bl_idname = "garment_forge.import_motion_take"
    bl_label = "Motion take JSON to Action (preview)"
    bl_options = {"REGISTER", "UNDO"}
    filename_ext = ".json"
    filter_glob: StringProperty(default="*.json", options={"HIDDEN"})

    def execute(self, context):
        preview = None
        try:
            original = context.active_object
            if original is None or original.type != "ARMATURE":
                raise ValueError("Selecione um armature como destino (a origem será preservada)")
            data, bones = parse_motion_take(self.filepath)
            missing = [name for name in bones if name not in original.pose.bones]
            if missing:
                raise ValueError("O rig não contém os ossos: " + ", ".join(missing[:5]))
            preview = original.copy()
            preview.data = original.data.copy()
            preview.name = "GF_MOTION_PREVIEW_" + str(data["take_id"])[:40]
            context.collection.objects.link(preview)
            # Preserve original rig object, hierarchy and animation; do not touch it.
            if preview.animation_data:
                preview.animation_data_clear()
            fps = context.scene.render.fps / context.scene.render.fps_base
            for bone_name, samples in bones.items():
                bone = preview.pose.bones[bone_name]
                bone.rotation_mode = "QUATERNION"
                previous = None
                for timestamp, quat in samples:
                    value = quat.copy()
                    if previous is not None and previous.dot(value) < 0:
                        value.negate()
                    bone.rotation_quaternion = value
                    bone.keyframe_insert(data_path="rotation_quaternion",
                                         frame=1.0+timestamp*fps,
                                         group=bone_name)
                    previous = value
            ad = preview.animation_data
            action = ad.action if ad else None
            if action is None:
                raise ValueError("O Blender não criou Action")
            action.name = "GF_MOTION_" + str(data["take_id"])[:45]
            action_slot = getattr(ad, "action_slot", None)
            track = ad.nla_tracks.new()
            track.name = "GF_MOTION_PREVIEW_NLA"
            strip = track.strips.new(action.name, 1, action)
            if action_slot is not None and hasattr(strip, "action_slot"):
                strip.action_slot = action_slot
            ad.action = None
            preview["gf_motion_source_sha256"] = data["source"]["sha256"]
            preview["gf_motion_take_id"] = str(data["take_id"])
            preview["gf_motion_qa"] = "HOLD_REVIEW_FROM_UPSTREAM_" + str(data["quality"].get("status", "NOT_RUN"))
            preview["gf_motion_source"] = "Imported rotations JSON; video analysis NOT IMPLEMENTED"
            self.report({"WARNING"}, "Action/NLA em cópia do rig. Revisão visual e QA obrigatórios.")
            return {"FINISHED"}
        except Exception as ex:
            if preview is not None and preview.name in bpy.data.objects:
                # Remove incomplete preview only, never the source armature.
                data_copy = preview.data
                bpy.data.objects.remove(preview, do_unlink=True)
                if data_copy.users == 0:
                    bpy.data.armatures.remove(data_copy)
            self.report({"ERROR"}, "Motion take: " + str(ex)[:220])
            return {"CANCELLED"}
