# SPDX-License-Identifier: MIT
"""V315 Blender UI: safe local subprocess jobs and status, no in-Blender dependencies."""
from __future__ import annotations
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import bpy
from bpy.props import EnumProperty, StringProperty

def _job_dir():
    # Add-on installs may be in read-only Program Files; data kept beside open .blend if saved.
    base = Path(bpy.data.filepath).parent if bpy.data.filepath else Path.home()
    path = base / "GF_V315_JOBS"
    path.mkdir(parents=True, exist_ok=True)
    return path

def _python_executable(scene):
    candidate = Path(__file__).resolve().parents[2] / "runtime_v315" / "Scripts" / "python.exe"
    executable = (scene.gf_external_python or (str(candidate) if candidate.is_file() else "python")).strip()
    if not executable or any(x in executable for x in ("\n", "\r", "\0")):
        raise ValueError("Python path invalid")
    return executable

def _run_engine(scene, engine:str, argv:list, timeout:int=95):
    script = Path(__file__).with_name(engine)
    if not script.is_file():
        raise RuntimeError("Engine source is missing from this installed add-on")
    proc = subprocess.run([_python_executable(scene), str(script), *argv],
                          capture_output=True, text=True, timeout=timeout, shell=False,
                          creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
    if proc.returncode:
        raise RuntimeError((proc.stderr or proc.stdout)[-500:])
    return proc.stdout[-700:]

class GF_OT_web_reconstruct_v315(bpy.types.Operator):
    bl_idname = "garment_forge.web_reconstruct_v315"
    bl_label = "Search Commons + Rebuild Wireframe"
    bl_description = "Find licensed Wikimedia reference and extrude approximate silhouette loops. Not exact 3D."

    def execute(self, context):
        scene=context.scene
        try:
            query=scene.gf_recon_query.strip()
            if len(query)<2 and not scene.gf_recon_front_file:
                raise ValueError("Set query or provide a front image")
            safe=re.sub(r"[^A-Za-z0-9_-]","_",query or "manual")[:44]
            job=_job_dir()/("GF315_"+safe+".reconstruction.json")
            opts=["--query",query or "manual reference","--out",str(job)]
            if scene.gf_recon_front_file:
                opts+=["--front",bpy.path.abspath(scene.gf_recon_front_file)]
            if scene.gf_recon_side_file:
                opts+=["--side",bpy.path.abspath(scene.gf_recon_side_file)]
            if scene.gf_recon_height_m>0: opts+=["--height-m",str(scene.gf_recon_height_m)]
            _run_engine(scene,"gf_internet_engine.py",opts,timeout=80)
            result=bpy.ops.garment_forge.import_reconstruction_job(filepath=str(job))
            if "FINISHED" not in result:
                raise RuntimeError("Job created; Blender wireframe import did not pass")
            scene.gf_recon_last_job=str(job)
            self.report({"WARNING"},"Wireframe aproximado criado; verifique imagens, escala e topologia.")
            return {"FINISHED"}
        except Exception as ex:
            self.report({"ERROR"},"Web reconstruction: "+str(ex)[:210])
            return {"CANCELLED"}

class GF_OT_scan_motion_video_v315(bpy.types.Operator):
    bl_idname = "garment_forge.scan_motion_video_v315"
    bl_label = "Scan Video to MotionTake (external)"
    bl_description = "Analyze local video without blocking Blender; import result in second step."
    filepath:StringProperty(subtype="FILE_PATH")
    filter_glob:StringProperty(default="*.mp4;*.mov;*.mkv;*.avi",options={"HIDDEN"})
    mode:EnumProperty(items=[("POSE","Human pose (MediaPipe)","33-joint detection; model required"),
                             ("RIGID","Object/image motion (OpenCV)","2D feature flow, not skeleton")],
                      default="POSE")

    def invoke(self,context,event):
        context.window_manager.fileselect_add(self)
        return {"RUNNING_MODAL"}

    def execute(self,context):
        try:
            video=Path(bpy.path.abspath(self.filepath))
            if not video.is_file():raise ValueError("Video not found")
            scene=context.scene
            output=_job_dir()/("GF315_"+re.sub(r"[^A-Za-z0-9_-]","_",video.stem)[:50]+"_"+
                               self.mode.lower()+".motion.json")
            logfile=output.with_suffix(".log")
            script=Path(__file__).with_name("gf_motion_engine.py")
            if not script.is_file():raise RuntimeError("Motion engine missing")
            cmd=[_python_executable(scene),str(script),"--video",str(video),"--out",str(output),
                 "--mode",self.mode.lower(),"--sample-every","2"]
            if self.mode=="POSE":
                suggested=Path(__file__).resolve().parents[2] / "runtime_v315" / "models" / "pose_landmarker_lite.task"
                model=bpy.path.abspath(scene.gf_motion_model_file) if scene.gf_motion_model_file else str(suggested)
                if not model or not Path(model).is_file():
                    raise ValueError("Select a local pose_landmarker.task model first")
                cmd+=["--model",model]
            with logfile.open("w",encoding="utf8") as stream:
                proc=subprocess.Popen(cmd,stdin=subprocess.DEVNULL,stdout=stream,stderr=subprocess.STDOUT,
                                      shell=False,creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
            scene.gf_motion_last_job=str(output)
            scene.gf_motion_job_info="STARTED_PID_"+str(proc.pid)
            self.report({"INFO"},"Video analysis started; see GF_V315_JOBS log and import the resulting take.")
            return {"FINISHED"}
        except Exception as ex:
            self.report({"ERROR"},"Video scan: "+str(ex)[:220])
            return {"CANCELLED"}

class GF_OT_import_latest_motion_v315(bpy.types.Operator):
    bl_idname="garment_forge.import_latest_motion_v315"
    bl_label="Import Last Motion Take"
    bl_description="Import completed JSON as Action/NLA on a selected armature or object copy"

    def execute(self,context):
        path=Path(context.scene.gf_motion_last_job)
        if not path.is_file():
            self.report({"ERROR"},"MotionTake file not ready or not found; check analysis log")
            return {"CANCELLED"}
        try:
            data=json.loads(path.read_text(encoding="utf8"))
            if data.get("quality",{}).get("status")=="FAIL":
                raise ValueError("Motion tracking QA FAIL: requires review")
            result=bpy.ops.garment_forge.import_motion_v315(filepath=str(path))
            return {"FINISHED"} if "FINISHED" in result else {"CANCELLED"}
        except Exception as ex:
            self.report({"ERROR"},"Motion import: "+str(ex)[:210])
            return {"CANCELLED"}
