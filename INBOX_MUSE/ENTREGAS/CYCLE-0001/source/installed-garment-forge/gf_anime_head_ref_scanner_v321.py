# SPDX-License-Identifier: MIT
"""External raster reference scanner for GF_V321 anime head wireframe.
Uses existing Garment Forge OpenCV silhouette scanner. References must be
cropped to the HEAD and be views of the SAME character. No 3D truth inferred.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import sys
from pathlib import Path
from gf_internet_engine import read_silhouette

def _sha(file:Path):
    digest=hashlib.sha256()
    with file.open("rb") as stream:
        for chunk in iter(lambda:stream.read(1024*1024),b""):
            digest.update(chunk)
    return digest.hexdigest()

def scan(front:Path,side:Path|None,head_height:float,rows:int=48):
    if not front.is_file():raise FileNotFoundError(front)
    if not 0.20<=head_height<=0.45:raise ValueError("Head height outside bounds")
    if not 25<=rows<=128:raise ValueError("Invalid scanner samples")
    sources={}
    for view,p in [("front",front),("side",side)]:
        if p is None:continue
        if not p.is_file():raise FileNotFoundError(p)
        if p.stat().st_size>16*1024*1024:raise ValueError("Reference image larger than 16MB")
        data=read_silhouette(p,rows)
        if data["fg_ratio"]<.015 or data["fg_ratio"]>.89:
            raise ValueError(view+" segmentation ambiguous; supply head-on-plain-background crop")
        sources[view]={
            "image_sha256":_sha(p),"file_name":p.name,"view":view,
            "bbox_px":data["bbox_px"],"height_px":data["height_px"],
            "foreground_ratio":data["fg_ratio"],
            "samples":[[round(float(x),5),round(float(w),5)] for x,w in data["samples"]]
        }
    return {
      "schema_version":"GF_V321_HEAD_SILHOUETTES_0.1",
      "provenance":"REAL_2D_IMAGE_SILHOUETTES_NOT_PHOTOGRAMMETRY",
      "same_character_front_side":"UNVERIFIED_REQUIRES_VISUAL_QA",
      "units":"measured_from_user_supplied_head_height",
      "target_height_m":head_height,
      "views":sources,
      "qa":{"status":"WARN",
        "limitations":["Only 2D outer silhouette is observed",
                       "No facial depth or landmarks from silhouette alone",
                       "Same character, pose and camera scale must be reviewed",
                       "The actual forehead/eyes/nose/mouth still require multiview QA"]}
    }

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--front",required=True)
    p.add_argument("--side")
    p.add_argument("--height-m",required=True,type=float)
    p.add_argument("--out",required=True)
    p.add_argument("--rows",type=int,default=48)
    a=p.parse_args()
    res=scan(Path(a.front).resolve(),Path(a.side).resolve() if a.side else None,a.height_m,a.rows)
    target=Path(a.out).resolve()
    target.parent.mkdir(parents=True,exist_ok=True)
    target.write_text(json.dumps(res,indent=2,ensure_ascii=False),encoding="utf8")
    print(json.dumps({"status":"HEAD_SILHOUETTES_SCANNED","views":list(res["views"]),"output":str(target),"qa":res["qa"]["status"]}))
if __name__=="__main__":
    try:main()
    except Exception as exc:
        print(json.dumps({"status":"FAILED","error":str(exc)}),file=sys.stderr)
        raise SystemExit(2)
