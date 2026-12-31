# SPDX-License-Identifier: MIT
"""Garment Forge V315 Motion Scanner: video -> measured 2D rigid track or estimated 3D body pose.
Requires Python, OpenCV, NumPy. Human body mode additionally needs MediaPipe PoseLandmarker
and a verified local .task model. Outputs versioned MotionTake JSON, not guaranteed 3D truth.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import math
import sys
from pathlib import Path
import cv2
import numpy as np

LANDMARK_NAMES=[
"nose","left_eye_inner","left_eye","left_eye_outer","right_eye_inner","right_eye","right_eye_outer",
"left_ear","right_ear","mouth_left","mouth_right","left_shoulder","right_shoulder","left_elbow",
"right_elbow","left_wrist","right_wrist","left_pinky","right_pinky","left_index","right_index",
"left_thumb","right_thumb","left_hip","right_hip","left_knee","right_knee","left_ankle",
"right_ankle","left_heel","right_heel","left_foot_index","right_foot_index"]
BONES={
"GF_UpperArm_L":("left_shoulder","left_elbow"),
"GF_Forearm_L":("left_elbow","left_wrist"),
"GF_UpperArm_R":("right_shoulder","right_elbow"),
"GF_Forearm_R":("right_elbow","right_wrist"),
"GF_Thigh_L":("left_hip","left_knee"),
"GF_Shin_L":("left_knee","left_ankle"),
"GF_Thigh_R":("right_hip","right_knee"),
"GF_Shin_R":("right_knee","right_ankle"),
"GF_Spine":("left_hip","left_shoulder"),
}
MAX_VIDEO_BYTES=1024*1024*1024

def sha256_stream(file:Path):
    sha=hashlib.sha256()
    with file.open("rb") as stream:
        for chunk in iter(lambda:stream.read(1024*1024),b""):
            sha.update(chunk)
    return sha.hexdigest()

def quat_between(a,b):
    a=np.array(a,dtype=np.float64);b=np.array(b,dtype=np.float64)
    na=np.linalg.norm(a); nb=np.linalg.norm(b)
    if na<1e-8 or nb<1e-8:return None
    a/=na;b/=nb
    dot=float(np.clip(a@b,-1.,1.))
    if dot < -0.99999:
        aux=np.array([1.,0.,0.]) if abs(a[0])<0.85 else np.array([0.,1.,0.])
        axis=np.cross(a,aux);axis/=np.linalg.norm(axis)
        return [0.,float(axis[0]),float(axis[1]),float(axis[2])]
    cross=np.cross(a,b)
    q=np.array([1.+dot,cross[0],cross[1],cross[2]],dtype=float);q/=np.linalg.norm(q)
    return [float(x) for x in q]

def rotate_world_to_blender(p):
    # MediaPipe pose world x right, y down, z depth relative: Blender x right / z up.
    return np.array([float(p.x),-float(p.z),-float(p.y)],dtype=np.float64)

def safe_time(cap,idx,fps,last):
    timestamp=float(cap.get(cv2.CAP_PROP_POS_MSEC))/1000.
    if not math.isfinite(timestamp) or timestamp <= last or (idx>0 and timestamp==0.):
        timestamp=idx/fps
    if timestamp <=last:timestamp=last+max(1/fps,0.001)
    return timestamp

def run(video_file:Path,model_file:Path|None,mode:str,max_frames:int=1800,sample_every:int=2):
    if not video_file.is_file() or not 0<video_file.stat().st_size<=MAX_VIDEO_BYTES:
        raise ValueError("Missing or oversized video")
    cap=cv2.VideoCapture(str(video_file))
    if not cap.isOpened():raise ValueError("OpenCV cannot decode video")
    width=int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height=int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    fps=float(cap.get(cv2.CAP_PROP_FPS))
    if not math.isfinite(fps) or fps<0.25 or fps>240:raise ValueError("Invalid/unknown FPS")
    if width<32 or height<32:raise ValueError("Video dimensions too small")
    raw_sha=sha256_stream(video_file)
    source={"sha256":raw_sha,"width":width,"height":height,"fps_nominal":fps,
            "timestamps_sec":[],"camera_fixed":True}
    frames=[];bone_data={k:[] for k in BONES}
    root_samples=[];warnings=[]
    base_directions={}
    last_t=-1.0;idx=-1;seen=0
    prev_gray=None;prev_points=None
    dx_sum=0.;dy_sum=0.;angle_sum=0.
    landmarker=None;mp=None
    if mode=="pose":
        if model_file is None or not model_file.is_file():
            raise FileNotFoundError("Pose mode needs a local verified pose_landmarker.task model")
        try:import mediapipe as mp
        except ImportError as e:raise RuntimeError("MediaPipe not installed in separate Python environment") from e
        options=mp.tasks.vision.PoseLandmarkerOptions(
            base_options=mp.tasks.BaseOptions(model_asset_path=str(model_file)),
            running_mode=mp.tasks.vision.RunningMode.VIDEO,
            num_poses=1,
            min_pose_detection_confidence=0.5,
            min_pose_presence_confidence=0.5,
            min_tracking_confidence=0.5)
        landmarker=mp.tasks.vision.PoseLandmarker.create_from_options(options)
    try:
        while True:
            ok,frame=cap.read()
            if not ok:break
            idx+=1
            if idx % sample_every:continue
            if len(frames)>=max_frames: warnings.append("Frame limit reached");break
            t=safe_time(cap,idx,fps,last_t);last_t=t
            source["timestamps_sec"].append(round(t,6))
            entry={"index":len(frames),"timestamp_sec":round(t,6),"person_id":None,"keypoints":[]}
            if mode=="rigid":
                gray=cv2.cvtColor(frame,cv2.COLOR_BGR2GRAY)
                gray=cv2.GaussianBlur(gray,(5,5),0)
                if prev_gray is None:
                    prev_gray=gray
                    prev_points=cv2.goodFeaturesToTrack(gray,maxCorners=130,qualityLevel=0.01,minDistance=7)
                    quality=0.
                else:
                    quality=0.
                    if prev_points is not None and len(prev_points)>=6:
                        nxt,valid,_=cv2.calcOpticalFlowPyrLK(prev_gray,gray,prev_points,None)
                        if nxt is not None and valid is not None:
                            old_pts=prev_points[valid.reshape(-1)==1].reshape(-1,2)
                            new_pts=nxt[valid.reshape(-1)==1].reshape(-1,2)
                            if len(old_pts)>=6:
                                matrix,inliers=cv2.estimateAffinePartial2D(old_pts,new_pts,method=cv2.RANSAC,ransacReprojThreshold=3.5)
                                if matrix is not None and inliers is not None and int(inliers.sum())>=5:
                                    dx_sum+=float(matrix[0,2]);dy_sum+=float(matrix[1,2])
                                    angle_sum+=math.atan2(float(matrix[1,0]),float(matrix[0,0]))
                                    quality=float(inliers.sum()/len(inliers))
                    prev_gray=gray
                    prev_points=cv2.goodFeaturesToTrack(gray,maxCorners=130,qualityLevel=0.01,minDistance=7)
                entry["person_id"]="rigid_feature_region"
                # Normalized image-plane movement; no recovered true 3D depth.
                rot=[math.cos(angle_sum/2),0.,0.,math.sin(angle_sum/2)]
                root_samples.append({"timestamp_sec":round(t,6),"location":[round(dx_sum/max(width,height),6),round(-dy_sum/max(width,height),6),0.],
                                     "rotation_quaternion":[round(x,6) for x in rot],"confidence":round(quality,4)})
            else:
                rgb=cv2.cvtColor(frame,cv2.COLOR_BGR2RGB)
                mpimage=mp.Image(image_format=mp.ImageFormat.SRGB,data=np.ascontiguousarray(rgb))
                result=landmarker.detect_for_video(mpimage,int(round(t*1000)))
                if result.pose_landmarks:
                    seen+=1
                    entry["person_id"]="person_0"
                    image_pose=result.pose_landmarks[0]
                    world_pose=result.pose_world_landmarks[0] if result.pose_world_landmarks else None
                    world={}
                    for k,lm in enumerate(image_pose):
                        name=LANDMARK_NAMES[k]
                        vis=float(getattr(lm,"visibility",1.0) or 0.)
                        state="OBSERVED" if vis>=0.55 else "OCCLUDED"
                        if world_pose and k<len(world_pose):
                            world[name]=rotate_world_to_blender(world_pose[k])
                        entry["keypoints"].append({"name":name,"x":float(lm.x),"y":float(lm.y),
                          "z":float(lm.z),"confidence":round(float(np.clip(vis,0,1)),4),"state":state})
                    for bone_name,(a,b) in BONES.items():
                        if a not in world or b not in world:continue
                        ai=LANDMARK_NAMES.index(a);bi=LANDMARK_NAMES.index(b)
                        ca=float(getattr(image_pose[ai],"visibility",1.) or 0.)
                        cb=float(getattr(image_pose[bi],"visibility",1.) or 0.)
                        if min(ca,cb)<0.55:continue
                        v=world[b]-world[a]
                        if np.linalg.norm(v)<0.02:continue
                        if bone_name not in base_directions:
                            base_directions[bone_name]=v.copy()
                        q=quat_between(base_directions[bone_name],v)
                        if q is not None:
                            bone_data[bone_name].append({"timestamp_sec":round(t,6),"rotation_quaternion":[round(x,7) for x in q],
                              "confidence":round(min(ca,cb),4)})
                else:entry["person_id"]=None
            frames.append(entry)
    finally:
        cap.release()
        if landmarker is not None:landmarker.close()
    if not frames:raise ValueError("No decoded frames")
    data={"schema_version":"0.1.0","take_id":"GF315_"+raw_sha[:14],
          "source":source,
          "coordinate_system":{"world_up":"Z","units":"normalized","depth_status":"estimated" if mode=="pose" else "unknown"},
          "frames":frames,
          "target_rig":None,"solver":{"method":"mediapipe-world-landmark-delta" if mode=="pose" else "opencv-lk-ransac-2d","sample_every":sample_every},
          "animation":{"bones":{k:v for k,v in bone_data.items() if len(v)>1} if mode=="pose" else {},
                       "root_motion":root_samples,
                       "animation_space":"estimated camera-aligned armature global delta" if mode=="pose" else "normalized image plane"},
          "quality":{"status":"WARN","metrics":{"total_frames":len(frames),"detected_frames":seen if mode=="pose" else sum(s["confidence"]>0.4 for s in root_samples),
                        "mean_motion_confidence":round(float(np.mean([s["confidence"] for s in root_samples])),4) if root_samples else 0.0},
                     "warnings":warnings+["Monocular view is not metric 3D", "Visual QA, tracking stability and retarget mapping required"]}}
    if mode=="pose" and (seen < max(2,len(frames)//4) or not data["animation"]["bones"]):
        data["quality"]["status"]="FAIL"
        data["quality"]["warnings"].append("Insufficient visible pose tracking")
    if mode=="rigid" and len(root_samples)<3:
        data["quality"]["status"]="FAIL"
    return data

def cli(argv=None):
    ap=argparse.ArgumentParser()
    ap.add_argument("--video",required=True)
    ap.add_argument("--out",required=True)
    ap.add_argument("--mode",choices=["pose","rigid"],default="pose")
    ap.add_argument("--model")
    ap.add_argument("--sample-every",type=int,default=2)
    ap.add_argument("--max-frames",type=int,default=1800)
    args=ap.parse_args(argv)
    if not 1<=args.sample_every<=20 or not 3<=args.max_frames<=6000:
        raise ValueError("Invalid sampling limits")
    result=run(Path(args.video).resolve(),Path(args.model).resolve() if args.model else None,
               args.mode,args.max_frames,args.sample_every)
    out=Path(args.out).resolve();out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf8")
    print(json.dumps({"status":"MOTION_TAKE_SAVED","quality":result["quality"]["status"],
       "frames":len(result["frames"]),"bones":len(result["animation"]["bones"]),
       "root_motion":len(result["animation"]["root_motion"]),"output":str(out)}))
if __name__=="__main__":
    try:cli()
    except Exception as ex:
        print(json.dumps({"status":"FAILED","error":str(ex)}),file=sys.stderr);raise SystemExit(2)
